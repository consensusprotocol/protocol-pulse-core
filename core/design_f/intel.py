"""The intelligence pages. No handler waits for a network call: values come from files our own jobs write, from the database,
or from the last background read (net.cached). What is missing stays empty; nothing here has a default that looks like a value."""
import json
import logging
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlencode

from flask import redirect, render_template, request
from sqlalchemy import text

from . import ROOT, net
from .filters import ET, card, dayname

_DATA = ROOT / 'data'


def _part(name, fn, empty=None):
    """One section's data. A section that fails shows its own empty state; it never takes the page down."""
    try:
        return fn()
    except Exception:
        logging.exception('intelligence pages: %s unavailable', name)
        return empty


def _file(name):
    """A file one of our jobs writes: (its content, the time it was written in ms); (None, 0) when there is none."""
    try:
        path = _DATA / name
        return json.loads(path.read_text()), int(path.stat().st_mtime * 1000)
    except (OSError, ValueError):
        return None, 0


def _news(match, limit=6):
    """The newest articles whose title matches an FTS5 expression."""
    import models
    ids = [r[0] for r in models.db.session.execute(text(
        'SELECT articles.id FROM articles JOIN articles_fts ON articles.id = articles_fts.rowid WHERE articles_fts MATCH :w '
        'AND articles.published = 1 ORDER BY articles.created_at DESC LIMIT :n'), {'w': 'title : (' + match + ')', 'n': limit})]
    rows = {a.id: a for a in models.Article.query.filter(models.Article.id.in_(ids)).all()}
    return [card(rows[i], 160) for i in ids if i in rows]


# ---- /live ----
def live():
    from . import readings
    return render_template('live_terminal.html', net_seed=net.seed(), ln=_part('lightning', readings.lightning))


def to_live():
    return redirect('/live', code=302)


# ---- political money: the Federal Election Commission's own totals ----
_FEC = 'https://api.open.fec.gov/v1'
_PACS = {'C00835959': 'Fairshake', 'C00836221': 'Defend American Jobs', 'C00848440': 'Protect Progress'}
_CAPITALS = {'II', 'III', 'IV', 'AH', 'PAC', 'USA', 'US', 'CCI', 'DBA', 'D/B/A', 'BA'}


def _words(s):
    """The records are in capitals: 'RIPPLE LABS INC.' becomes 'Ripple Labs Inc.'; a word without vowels stays as it is (MNNC)."""
    out = (w if w.strip('.,()') in _CAPITALS or not re.search('[AEIOUY]|^(LTD|JR|SR)', w) else re.sub(r'\bMc([a-z])', lambda m: 'Mc' + m[1].upper(), w.title()) for w in s.split())
    return ' '.join(out).replace('.Com', '.com')


def _person(name):
    """'GILBERT, OLIVER G. III' becomes 'Oliver G. Gilbert III'."""
    last, _, rest = name.partition(',')
    rest = [w for w in rest.replace(',', ' ').split() if w.strip('.') not in ('DR', 'REP', 'SEN', 'HON', 'MR', 'MRS', 'MS')]
    tail = [w for w in rest if w.strip('.') in ('JR', 'SR', 'II', 'III', 'IV')]
    return _words(' '.join([w for w in rest if w not in tail] + [last] + tail))


def _fec():
    """Totals as the FEC adds them up. Its list of single payments holds each one twice (a 24-hour notice, then the report),
    so nothing here is summed from that list; donors come from the report's line for contributions, without memo entries."""
    day = datetime.now(timezone.utc) - timedelta(days=120)
    cycle = day.year + day.year % 2  # a new two-year period counts once there are some reports in it
    key = os.environ.get('OPENFEC_API_KEY') or 'DEMO_KEY'

    def get(path, **q):
        return net.fetch(f'{_FEC}{path}?{urlencode({**q, "api_key": key}, doseq=True)}')['results']
    named = get('/committees/', q=['bitcoin', 'crypto', 'blockchain'], cycle=cycle, per_page=80, committee_type=['N', 'O', 'Q', 'V', 'W'])
    totals = {t['committee_id']: t for t in get('/totals/pac-party/', cycle=cycle, per_page=100,
                                                committee_id=list(dict.fromkeys([*_PACS, *(c['committee_id'] for c in named)])))}
    races = get('/schedules/schedule_e/by_candidate/', committee_id=list(_PACS), cycle=cycle, election_full='false', per_page=14, sort='-total')
    gifts = {}
    for g in get('/schedules/schedule_a/', committee_id='C00835959', two_year_transaction_period=cycle, line_number='F3X-11AI',
                 per_page=60, sort='-contribution_receipt_amount'):
        if g['entity_type'] == 'ORG' and g['memo_code'] != 'X':
            gifts[g['contributor_name']] = gifts.get(g['contributor_name'], 0) + g['contribution_receipt_amount']
    main = totals['C00835959']
    out = {'from': main['coverage_start_date'][:10], 'to': main['coverage_end_date'][:10], 'raised': main['receipts'],
           'sent': main['transfers_to_affiliated_committee'], 'cash': main['last_cash_on_hand_end_period'],
           'campaigns': sum(totals[i]['independent_expenditures'] or 0 for i in _PACS),  # all three, or no reading at all
           'races': [{'name': _person(r['candidate_name']), 'state': r['candidate_id'][2:4], 'against': r['support_oppose_indicator'] == 'O',
                      'by': _PACS[r['committee_id']], 'usd': r['total']} for r in races if r['candidate_name'] and r['candidate_id'] and r['total'] > 0][:10],
           'donors': [[_words(n), usd] for n, usd in sorted(gifts.items(), key=lambda g: -g[1])[:5]],
           'others': [[i, _words(t['committee_name']), t['receipts'], t['disbursements']]
                      for i, t in sorted(totals.items(), key=lambda t: -t[1]['receipts']) if i not in _PACS and t['receipts'] > 0]}
    if not (out['races'] and out['raised']) or None in (out['sent'], out['cash']):
        raise ValueError('FEC totals incomplete')
    return out


# ---- filings at the SEC: what our job finds every six hours with the SEC's text search ----
_FIRM = re.compile(r'\b(LLC|L\.?P|Inc|Corp|Ltda?|PLC|AG|S\.?p\.?A|S\.?A|Fund|Capital|Partners|Group|Trust|Bank|Holdings|Financial|Management|Advis\w+|Invest\w+|Wealth)\b', re.I)


def _filed(r):
    return bool(isinstance(r, dict) and r.get('entity') and r.get('filing_date'))


def _filings():
    held, funds = {}, {}
    rows, at = _file('edgar_cache/edgar_13f_btc.json')
    for r in filter(_filed, rows or []):  # firms only, one line each: a filer that catches up on old quarters files several reports at once
        if r.get('accession') and _FIRM.search(r['entity']) and r.get('period', '') > held.get(r['entity'], {}).get('period', ''):
            held[r['entity']] = r
    forms, at_d = _file('edgar_cache/edgar_formd_btc.json')
    for r in filter(_filed, forms or []):
        funds.setdefault(' '.join(r['entity'].split()), r)

    def newest(found):
        return [{'name': _words(n) if n.isupper() else n, 'filed': r['filing_date'], 'period': r.get('period')}
                for n, r in sorted(found.items(), key=lambda x: x[1]['filing_date'], reverse=True)[:8]]
    return {'at': min(at, at_d) if held and funds else at or at_d, 'held': newest(held), 'funds': newest(funds)}


# ---- our network monitor (services/sentinel.py) ----
_KINDS = {
    'pool': ('One pool finds many blocks', 'One mining pool found more than 4 of the last 10 blocks.'),
    'large': ('Large transaction', 'A new transaction of more than 100 BTC, counting every output, change included.'),
    'pace': ('Unusual pace of blocks', 'The last 10 blocks came less than 5 or more than 15 minutes apart on average. Logged only together with another alert.'),
    'hash': ('Hashrate estimate drops', 'The three-day hashrate estimate is more than 15% lower than a day earlier.'),
    'queue': ('Queue and fees both high', 'More than 180,000 transactions wait and the next block costs more than 80 sat/vB. Logged only together with another alert.'),
}
_SAID = (
    ('large', re.compile(r'Whale transaction detected: ([\d.]+) BTC'), lambda m: f'{float(m[1]):,.0f} BTC in one transaction'),
    ('pool', re.compile(r'Hashrate concentration: (?!Unknown)(.{2,40}) at (\d+)% of last 10 blocks'), lambda m: f'{m[1]} found {int(m[2]) // 10} of the last 10 blocks'),
    ('pace', re.compile(r'Block timing anomaly: avg ([\d.]+)s/block'), lambda m: f'A block every {float(m[1]) / 60:.1f} minutes, averaged over 10'),
    ('hash', re.compile(r'Hashrate cliff: ([\d.]+)% drop'), lambda m: f'Hashrate estimate {float(m[1]):.0f}% lower than a day earlier'),
    ('queue', re.compile(r'(\d+) unconfirmed txs, next-block fee ([\d.]+)'), lambda m: f'{int(m[1]):,} transactions waiting, next block {float(m[2]):.0f} sat/vB'),
)


def _alerts():
    """The monitor's log (its newest 500 entries), newest first, in plain words. It repeats an alert while the cause lasts:
    repeats of the same words within an hour are one event here, with the time it was first and last seen."""
    db = sqlite3.connect(f'file:{_DATA / "sentinel_alerts.db"}?mode=ro', uri=True, timeout=2)
    try:
        rows = db.execute('SELECT message, data_json, created_at FROM alerts ORDER BY created_at DESC LIMIT 500').fetchall()
    finally:
        db.close()
    out, open_ = [], {}
    for message, data, t in rows:
        for kind, pattern, say in _SAID:
            m = pattern.match(message)
            if m:
                break
        else:
            continue
        words, last = say(m), open_.get(kind)
        if kind != 'large' and last and last['text'] == words and last['first'] - t < 3600:
            last['first'], last['times'] = t, last['times'] + 1
            continue
        tx = json.loads(data or '{}').get('txid', '') if kind == 'large' else ''
        open_[kind] = {'kind': kind, 'title': _KINDS[kind][0], 'text': words, 'tx': tx if re.fullmatch(r'[0-9a-f]{64}', tx) else '',
                       'last': t, 'first': t, 'times': 1}
        out.append(open_[kind])
    for a in out:
        a['when'], a['since'] = datetime.fromtimestamp(a['last'], ET), datetime.fromtimestamp(a['first'], ET)
    return out


def _monitor_at(alerts=()):
    """The monitor's last sign of life: its state file (written every few seconds while it runs) or its newest alert; 0 without either."""
    at = max((a['last'] for a in alerts), default=0)
    try:
        at = max(at, Path('/tmp/sentinel_state.json').stat().st_mtime)
    except OSError:
        pass
    return int(at * 1000)


# ---- /panopticon ----
_POLICY = ('sec OR cftc OR congress OR senate OR senators OR lawmakers OR regulators OR regulation OR treasury OR "white house" '
           'OR "justice department" OR court OR sanctions OR surveillance OR cbdc OR ban OR tax OR legislation OR "clarity act"')


def panopticon():
    from blueprints.panopticon import _is_commander
    alerts = _part('alerts', _alerts, [])
    return render_template('panopticon.html', fec=_part('FEC', lambda: net.cached('fec', _fec, every=12 * 3600, keep=30 * 86400)),
                           sec=_part('SEC filings', _filings, {}), alerts=alerts[:5], monitor_at=_monitor_at(alerts),
                           news=_part('policy news', lambda: _news(_POLICY), []), commander=_is_commander())


# ---- /intelligence-v2: what our readings, our reporting and our monitor say today ----
_TOPICS = (
    ('Law and regulation', _POLICY),
    ('Funds and companies buying', 'etf OR etfs OR blackrock OR grayscale OR bitwise OR metaplanet OR inflows OR outflows OR "treasury company"'),
    ('Security and quantum computing', 'quantum OR hack OR hackers OR hacked OR exploit OR breach OR vulnerability OR stolen'),
    ('Mining and energy', 'mining OR miner OR miners OR hashrate OR energy'),
    ('Stablecoins and payments', 'stablecoin OR stablecoins OR tether OR usdc OR payments'),
    ('Artificial intelligence', 'ai OR openai OR anthropic OR nvidia'),
    ('Rates and the economy', 'fed OR "federal reserve" OR inflation OR "interest rates" OR jobs OR dollar OR gold'),
    ('Lightning and self-custody', 'lightning OR "self custody" OR wallet OR wallets OR multisig'),
)
_NAMES = ('Anthropic', 'Binance', 'Bitwise', 'BlackRock', 'CFTC', 'China', 'Coinbase', 'Congress', 'Ethereum', 'Federal Reserve', 'Goldman Sachs',
          'Grayscale', 'Hong Kong', 'Iran', 'Japan', 'JPMorgan', 'Kalshi', 'Kraken', 'Lummis', 'Metaplanet', 'Musk', 'Nvidia', 'OpenAI', 'Polymarket',
          'Robinhood', 'Satoshi', 'Saylor', 'SEC', 'Senate', 'Solana', 'Tether', 'Trump', 'Zcash')


def _coverage():
    """How many of our reports used a topic's or a name's words, in the week up to the newest report and in the week before it."""
    import models
    end, reports = models.db.session.execute(text('SELECT max(created_at), count(*) FROM articles WHERE published = 1')).fetchone()
    return _counted(end, reports) if end else None


@lru_cache(maxsize=2)
def _counted(end, reports):
    """43 searches: done once, and again when a report is added or taken away."""
    import models
    run = models.db.session.execute

    def weeks(match=None):
        source = 'articles JOIN articles_fts ON articles.id = articles_fts.rowid WHERE articles_fts MATCH :m AND' if match else 'articles WHERE'
        r = run(text(f"SELECT count(*) FILTER (WHERE articles.created_at > datetime(:e, '-7 days')), count(*) FROM {source} articles.published = 1 "
                     "AND articles.created_at > datetime(:e, '-14 days')"), {'e': end, **({'m': match} if match else {})}).fetchone()
        return {'now': r[0], 'before': r[1] - r[0]}
    topics = [{'name': n, **weeks('title : (' + m + ')')} for n, m in _TOPICS]
    names = [{'name': n, **weeks('{title summary} : "' + n + '"')} for n in _NAMES]
    order = lambda r: (-r['now'], -r['before'], r['name'])  # noqa: E731
    return {'end': end, 'all': weeks(), 'topics': sorted(topics, key=order), 'names': [n for n in sorted(names, key=order) if n['now']][:8]}


def overview():
    from . import readings
    import routes_helpers
    import models
    alerts = _part('alerts', _alerts, [])
    latest = _part('latest reports', lambda: routes_helpers.public_articles().order_by(models.Article.created_at.desc()).limit(5).all(), [])
    return render_template('intelligence_page.html', d=_part('readings', readings.desk), cover=_part('coverage', _coverage),
                           latest=[card(a, 160) for a in latest], alerts=alerts[:3], monitor_at=_monitor_at(alerts))


def landing():
    """The first reading of each of the first four groups, as the terminal shows them now."""
    from . import readings
    import routes_helpers
    d, first = _part('readings', readings.desk, {}), {}
    for r in d.get('items', ()):
        first.setdefault(r['kind'], r)
    return render_template('intelligence_landing.html', d=d, shown=list(first.values())[:4], sources=sorted({r['source'] for r in d.get('items', ())}),
                           alerts=_part('alerts', _alerts, []), reports=_part('reports', lambda: routes_helpers.public_articles().count(), 0))


# ---- /intelligence/alerts, stats, scenarios, backtest, api ----
_HOUR, _DAY = 3600, 86400


def _price(rows, t):
    """The price at a time, on the straight line between the readings around it; None outside them."""
    from . import readings
    return readings._at(rows, t)


def _kinds(alerts):
    out = []
    for kind, (title, rule) in _KINDS.items():
        found = [a for a in alerts if a['kind'] == kind]
        out.append({'kind': kind, 'title': title, 'rule': rule, 'events': len(found), 'alerts': sum(a['times'] for a in found), 'last': found[0]['when'] if found else None})
    return out


def _tab_alerts():
    from blueprints.panopticon import _is_commander
    alerts, full = _part('alerts', _alerts, []), _is_commander()
    return {'alerts': alerts if full else alerts[:5], 'full': full, 'total': len(alerts), 'since': alerts[-1]['since'] if alerts else None,
            'kinds': _kinds(alerts), 'monitor_at': _monitor_at(alerts)}


def _tab_stats():
    alerts = _part('alerts', _alerts, [])
    days = {}
    for a in alerts:
        days.setdefault(a['since'].date(), 0)
        days[a['since'].date()] += 1
    if days:
        first, last = min(days), max(days)
        days = [(first + timedelta(days=i), days.get(first + timedelta(days=i), 0)) for i in range((last - first).days + 1)]
    return {'kinds': _kinds(alerts), 'days': days or [], 'top': max((n for _, n in days or []), default=0), 'total': len(alerts), 'monitor_at': _monitor_at(alerts)}


def _tab_backtest():
    """The price 24 hours after each event, next to the price 24 hours after any hour of the same days."""
    from . import markets
    alerts, entry = _part('alerts', _alerts, []), markets.reading('price_hours')
    if not (alerts and entry):
        return {'rows': [], 'at': 0}
    prices = entry['value']
    first, last = max(min(a['first'] for a in alerts), prices[0][0]), prices[-1][0] - _DAY
    if last <= first:
        return {'rows': [], 'at': 0}

    def after(times):
        moves = [_price(prices, t + _DAY) / _price(prices, t) - 1 for t in times if prices[0][0] < t < last]
        return {'n': len(moves), 'mean': sum(moves) / len(moves) * 100, 'up': sum(m > 0 for m in moves) / len(moves) * 100,
                'size': sum(map(abs, moves)) / len(moves) * 100} if moves else None
    rows = [{'title': k['title'], **(after([a['first'] for a in alerts if a['kind'] == k['kind']]) or {'n': 0})} for k in _kinds(alerts)]
    base = after([t for t, _ in prices if t >= first])
    far = max((r for r in rows if r['n'] and base), key=lambda r: abs(r['mean'] - base['mean']), default=None)
    return {'any': base, 'rows': rows, 'far': far, 'days': round((last - first) / _DAY), 'at': int(entry['at'] * 1000),
            'from': datetime.fromtimestamp(first, ET), 'to': datetime.fromtimestamp(last, ET)}


def _tab_scenarios():
    """What the price had done 7, 30, 90 and 365 days after every day of the last 4 and 12 years. Frequencies, not a forecast."""
    import math
    from . import readings
    entry = net.cached('price_history', readings._prices, every=6 * _HOUR, keep=3 * _DAY)
    if not entry:
        return {'now': None, 'at': 0}
    day = {int(t) // _DAY: usd for t, usd in entry['value']['rows']}  # the last reading of each day (UTC)
    last = max(day)
    now, spans = day[last], {}
    for years in (4, 12):
        spans[years] = []
        for ahead in (7, 30, 90, 365):
            moves = sorted(day[d + ahead] / usd - 1 for d, usd in day.items() if d >= last - years * 365.25 and d + ahead in day)

            def at(share):
                return moves[round(share * (len(moves) - 1))]
            spans[years].append({'days': ahead, 'n': len(moves), 'up': sum(m > 0 for m in moves) / len(moves) * 100, 'low': at(.05), 'q1': at(.25), 'mid': at(.5),
                                 'q3': at(.75), 'high': at(.95), 'fell20': sum(m <= -.2 for m in moves) / len(moves) * 100,
                                 'fell50': sum(m <= -.5 for m in moves) / len(moves) * 100, 'rose20': sum(m >= .2 for m in moves) / len(moves) * 100,
                                 'doubled': sum(m >= 1 for m in moves) / len(moves) * 100})
    edge = [math.log(1 + s[k]) for s in spans[4] for k in ('low', 'high')]

    def place(move):
        return round((math.log(1 + move) - min(edge)) / (max(edge) - min(edge)) * 100, 2)
    for s in spans[4]:
        s['at'] = {k: place(s[k]) for k in ('low', 'q1', 'mid', 'q3', 'high')}
    return {'now': now, 'zero': place(0), 'spans': spans, 'at': int(entry['at'] * 1000)}


def _tab_api():
    """Three lines of the open data file as it answers now."""
    data, _ = _file('signals.json')
    keys = ('btc_price', 'recommended_fees', 'updated_at')
    return {'sample': [(k, json.dumps(data[k])) for k in keys if k in data] if isinstance(data, dict) else []}


def alert_stats():
    """/intelligence/alerts/stats, by the old handler's rule: the figures for members, what /intelligence/demo shows for everybody else."""
    from blueprints.intelligence import _has_access
    return tab('stats' if _has_access() else 'alerts')


def tab(name, **_):
    data = {'alerts': _tab_alerts, 'stats': _tab_stats, 'backtest': _tab_backtest, 'scenarios': _tab_scenarios, 'api': _tab_api}[name]()
    return render_template('intelligence_terminal.html', tab=name, **data)


# ---- /briefing: today's figures as sentences, by fixed rules; and /sarah-briefing ----
_SEEN = {'large': '{} large transaction{s}', 'pool': '{} case{s} of one pool finding more than four of ten blocks', 'pace': '{} case{s} of unusually fast or slow blocks',
         'hash': '{} drop{s} of the hashrate estimate', 'queue': '{} case{s} of a long queue with high fees'}


def _move(now, then, since):
    change = (now / then - 1) * 100
    return f"about as much as {since}" if abs(change) < .05 else f"{abs(change):.1f}% {'more' if change > 0 else 'less'} than {since}"


def _today(alerts):
    """[(title, [sentence, ...]), ...], when the oldest figure of now was read, and whether a feed was missing. A sentence without
    its figure is left out."""
    from . import readings
    seed, desk, history, out, at = net.seed(), readings.desk(), readings.prices(), [], []

    def feed(name):
        entry = seed.get(name)
        if entry and name != 'price24':  # the price of a day ago does not age
            at.append(entry['polled_at'])
        return entry and entry['data']
    price, day = feed('price'), feed('price24')
    if price:
        now, ago = price['USD'], (history or {}).get('ago', {})
        moves = [_move(now, then, since) for then, since in ((day and day['prices'][0]['USD'], 'a day ago'), (ago.get(7), 'a week ago'), (ago.get(30), 'a month ago')) if then]
        lines = [f'One bitcoin costs ${now:,}.' + (f" That is {', '.join(moves[:-1])}{' and ' if moves[1:] else ''}{moves[-1]}." if moves else '')]
        if history and now < history['high']['usd']:
            lines.append(f"It is {(1 - now / history['high']['usd']) * 100:.0f}% below its high of ${history['high']['usd']:,} from {dayname(history['high']['at'])}.")
        out.append(('The price', lines))
    if desk['compared']:
        at.append(desk['at'])
        odd = [f"{r['label']}: {r['text']}{'' if r['unit'] == '%' else ' '}{r['unit']}".strip() + f", {r['side']} than on {r['days']} of the last {r['n']} days." for r in desk['rare'][:3]]
        mood = next((f"Fear and greed stands at {r['text']} of 100, {r['unit']}." for r in desk['items'] if r['key'] == 'fng'), None)
        out.append(('The market', [x for x in (mood, 'Far outside their usual range:' if odd else 'No reading we compare is far outside its last 90 days.', *odd) if x]))
    blocks, fees, queue, diff = feed('blocks'), feed('fees'), feed('mempool'), feed('diff')
    lines = []
    if blocks:
        b, pool = blocks[0], blocks[0]['extras']['pool']['name']
        lines.append(f"The newest block is {b['height']:,}, found {f'by {pool} ' if pool else ''}at {datetime.fromtimestamp(b['timestamp'], ET):%H:%M} ET.")
    if fees and queue:
        lines.append(f"{queue['count']:,} transactions wait. {fees['fastestFee']} sat/vB gets one into the next block, {fees['hourFee']} within the hour.")
    if diff:
        t = datetime.fromtimestamp(diff['estimatedRetargetDate'] / 1000, ET)
        lines.append(f"The difficulty changes around {t:%b} {t.day}, by an estimated {diff['difficultyChange']:+.1f}%. The last change was {diff['previousRetarget']:+.1f}%.")
    since = datetime.now(ET).timestamp() - _DAY
    seen = [a for a in alerts if a['last'] >= since]
    if seen:
        kinds = [_SEEN[k].format(n, s='' if n == 1 else 's') for k in _SEEN for n in [sum(a['kind'] == k for a in seen)] if n]
        top = max((int(a['text'].split()[0].replace(',', '')) for a in seen if a['kind'] == 'large'), default=0)
        lines.append(f"In the last 24 hours our monitor noted {', '.join(kinds[:-1])}{' and ' if kinds[1:] else ''}{kinds[-1]}." + (f' The largest moved {top:,} BTC, change included.' if top else ''))
    if lines:
        out.append(('The network', lines))
    return out, min(at, default=0), not (price and blocks and fees and queue and diff and desk['compared'])


def _recorded(limit, offset=0):
    """Published recordings. Read by hand: the model asks for columns that the table does not have."""
    import models
    rows = models.db.session.execute(text('SELECT title, summary, video_url, briefing_type, generated_at FROM market_briefings WHERE published = 1 AND video_url IS NOT NULL '
                                          'ORDER BY generated_at DESC LIMIT :n OFFSET :o'), {'n': limit, 'o': offset}).mappings()
    return [r for r in rows if re.match(r'https?://|/[^/]', r['video_url'])]


def _rehearsal(archive):
    """The private Morning Brief rehearsal (staging only) keeps its own view."""
    import brief_preview
    import models
    return brief_preview.view(models, archive=archive) if brief_preview.enabled() else None


def briefing():
    import models
    import routes_helpers
    rehearsal = _rehearsal(False)
    if rehearsal:
        return rehearsal
    alerts = _part('alerts', _alerts, [])
    today, at, missing = _part('today', lambda: _today(alerts), ([], 0, True))
    latest = _part('latest reports', lambda: routes_helpers.public_articles().order_by(models.Article.created_at.desc()).limit(5).all(), [])
    return render_template('market_briefing.html', today=today, at=at, missing=missing, latest=[card(a, 160) for a in latest], recorded=_part('recordings', lambda: _recorded(3), []))


def briefing_archive():
    rehearsal = _rehearsal(True)
    if rehearsal:
        return rehearsal
    page = max(1, min(request.args.get('page', 1, type=int), 1000))
    rows = _part('recordings', lambda: _recorded(13, (page - 1) * 12), [])
    return render_template('market_briefing.html', archive=True, recorded=rows[:12], page=page, more=len(rows) > 12)


def sarah():
    """Sarah is a character: briefing_engine asks an AI model for her words, briefing_service for a computer-made face and voice."""
    import models
    rows = _part('Sarah briefs', lambda: models.SarahBrief.query.order_by(models.SarahBrief.brief_date.desc()).limit(8).all(), [])
    briefs = [{'date': b.brief_date.isoformat(), 'report': card(b.article, 200) if b.article and b.article.published else None,
               'posts': [{'text': t, 'source': getattr(b, f'signal_{n}_source'), 'url': u if (u or '').startswith(('https://', 'http://')) else None}
                         for n in (1, 2, 3) for t, u in [(getattr(b, f'signal_{n}_title'), getattr(b, f'signal_{n}_url'))] if t]} for b in rows]
    return render_template('sarah_briefing.html', briefs=briefs)


# ---- /dossier: a short history of money ----
_AUGUST_1971 = 40.8  # US consumer price index of that month: the same series, read on the same day, as markets.CPI


def _issued(height):
    """Bitcoin issued up to this block by the protocol's rule: 50 for each block, halved every 210,000 blocks."""
    total, reward, left = 0, 50.0, height + 1
    while left > 0:
        total += min(left, 210_000) * reward
        left, reward = left - 210_000, reward / 2
    return total


def _coins():
    blocks = net.seed().get('blocks')
    if not blocks:  # the first minute after a start
        return None
    height = blocks['data'][0]['height']
    issued, reward = _issued(height), 50 / 2 ** (height // 210_000)
    return {'height': height, 'issued': issued / 1e6, 'share': issued / 21e4, 'halvings': height // 210_000, 'reward': f'{reward:g}', 'growth': 52_560 * reward / issued * 100}


def _falls(since):
    """Every fall of more than half from a record price before the next record: (share lost, month of the record, month of the low)."""
    from . import readings
    entry = net.cached('price_history', readings._prices, every=6 * _HOUR, keep=3 * _DAY)
    if not entry:
        return []
    rows = entry['value']['rows']
    out, high, low = [], rows[0], rows[0]
    for r in rows[1:] + [[0, float('inf')]]:
        if r[1] > high[1]:
            if low[1] < high[1] / 2 and high[0] >= since:
                out.append((100 - 100 * low[1] / high[1], *(f'{datetime.fromtimestamp(r[0], timezone.utc):%B %Y}' for r in (high, low))))
            high = low = r
        elif r[1] < low[1]:
            low = r
    return out


def dossier():
    from . import markets
    month, index = markets.CPI_NOW
    today = datetime.now(ET).date()
    return render_template('dossier.html', month=month, cents=100 * _AUGUST_1971 / index, times=index / _AUGUST_1971, shut=today.year - 1971 - ((today.month, today.day) < (8, 15)),
                           coins=_part('coins issued', _coins), falls=_part('falls of the price', lambda: _falls(1293840000)))


def to_dossier():
    return redirect('/dossier', code=302)


# ---- /ai-tracker ----
# Days on which a report named AI as the reason for a fall of at least 7%: (day, title, what happened, (source, address), (bitcoin at 00:00 UTC, its
# change that day in %), ((symbol, name, change that day in %), ...)). Shares: our sums from closing prices (Yahoo Finance), which agree with the
# reports. Bitcoin: Coinbase's daily candles. Read on December 27, 2026.
_AI_DAYS = (
    ('2026-10-29', 'Google’s AI answers cost it advertising', 'Alphabet’s revenue was lower than expected. A senior executive said that part of the reason for weak search advertising was Google’s own AI Mode, which shows fewer ads.',
     ('NBC New York', 'https://www.nbcnewyork.com/news/national-international/alphabet-google-stock-ai-advertising/6564812/'), (81249.32, -4.3), (('GOOGL', 'Alphabet', -12.6),)),
    ('2026-02-23', 'Claude Code for old COBOL programs', 'Anthropic wrote that its AI can help companies modernize programs in COBOL, an old language that runs on IBM systems. It was IBM’s biggest fall in one day since October 2000.',
     ('Reuters in The Star', 'https://www.thestar.com.my/tech/tech-news/2026/02/24/ibm-posts-steepest-daily-drop-since-2000-after-anthropic-says-ai-can-modernize-cobol'), (67616.01, -4.4), (('IBM', 'IBM', -13.1),)),
    ('2026-02-20', 'An AI that looks for security holes', 'Anthropic presented Claude Code Security, a tool that reads program code, finds weak points and suggests repairs. It was a preview for some of its customers.',
     ('SiliconANGLE', 'https://siliconangle.com/2026/02/20/cybersecurity-stocks-drop-anthropic-debuts-claude-code-security/'), (66972.49, 1.5), (('NET', 'Cloudflare', -8.0), ('CRWD', 'CrowdStrike', -7.9))),
    ('2026-02-12', 'AI for freight brokers', 'Analysts at Barclays named two triggers: a post on X about freight software built with AI in six weeks, and a press release by Algorhythm Holdings about its freight platform.',
     ('FreightWaves', 'https://www.freightwaves.com/news/logistics-stock-selloff-thursday-brings-assurances-of-calm'), (67032.71, -1.2), (('RXO', 'RXO', -20.5), ('LSTR', 'Landstar', -15.6), ('CHRW', 'C.H. Robinson', -14.5))),
    ('2026-02-10', 'AI for tax planning', 'Altruist, a technology company, presented an AI tool that helps financial advisors work out tax strategies for their clients.',
     ('Bloomberg at WealthManagement.com', 'https://www.wealthmanagement.com/equities/wealth-manager-stocks-sink-as-investors-flee-ai-s-next-casualty'),
     (70101.98, -1.9), (('RJF', 'Raymond James', -8.7), ('LPLA', 'LPL Financial', -8.3), ('SCHW', 'Charles Schwab', -7.4))),
    ('2026-02-03', 'Claude in the legal department', 'A few days before, Anthropic had released plug-ins for its Claude Cowork agent, one of them for legal work. Investors sold companies that provide legal data and documents.',
     ('Reuters in The Star', 'https://www.thestar.com.my/tech/tech-news/2026/02/04/anthropic039s-new-ai-tools-deepen-selloff-in-data-analytics-and-software-stocks-investors-say'),
     (78666.84, -3.8), (('LZ', 'LegalZoom', -19.7), ('TRI', 'Thomson Reuters', -15.7), ('RELX', 'RELX', -14.1))),
    ('2025-01-27', 'DeepSeek’s cheap model', 'The Chinese lab DeepSeek said it had built its language model for less than $6 million, on slower chips. Nvidia lost close to $600 billion of market value, more than any US company before it in one day.',
     ('CNBC at NBC New York', 'https://www.nbcnewyork.com/news/business/money-report/nvidia-sheds-almost-600-billion-in-market-cap-biggest-one-day-loss-in-u-s-history/6123481/'), (102565.28, -0.5), (('NVDA', 'Nvidia', -17.0),)),
    ('2023-05-02', 'Students ask ChatGPT', 'Chegg sells help with homework. Its chief executive told investors that ChatGPT was slowing the growth in new customers.',
     ('Associated Press at KTLA', 'https://ktla.com/news/technology/ap-technology/cheggs-stock-plunges-on-fears-of-competition-from-chatgpt/amp/'), (28077.44, 2.2), (('CHGG', 'Chegg', -48.4),)),
)


def _midnight(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp())


def _shares():
    """{symbol: change in % from the last close before its day to the newest close}, and the day of that close. Both prices come from one
    answer, so a later share split cannot distort the change."""
    out, newest = {}, 0
    for day, *_, shares in _AI_DAYS:
        start = _midnight(day)
        for symbol, _, _ in shares:
            d = net.fetch(f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={start - 8 * _DAY}&period2={int(time.time())}&interval=1d')['chart']['result'][0]
            closes = [(t, c) for t, c in zip(d['timestamp'], d['indicators']['quote'][0]['close']) if c]
            out[symbol] = round((closes[-1][1] / [c for t, c in closes if t < start][-1] - 1) * 100, 1)
            newest = max(newest, closes[-1][0])
            time.sleep(1)
    return {'until': out, 'day': newest}


def ai_tracker():
    entry = net.cached('ai_shares', _shares, every=_DAY, keep=30 * _DAY)
    now, price = entry['value'] if entry else {'until': {}, 'day': 0}, net.seed().get('price')
    days = [{'day': day, 'title': title, 'said': said, 'source': source, 'shares': [(name, change, now['until'].get(symbol)) for symbol, name, change in shares],
             'btc': (move, (price['data']['USD'] / opened - 1) * 100 if price else None)} for day, title, said, source, (opened, move), shares in _AI_DAYS]
    known = [until for d in days for _, _, until in d['shares'] if until is not None]
    return render_template('disruption_tracker.html', days=days, close=now['day'], priced=datetime.fromtimestamp(price['polled_at'] / 1000, ET).date() if price else None, known=len(known), above=sum(v > 0 for v in known), fell=sum(d['btc'][0] < 0 for d in days),
                           news=_part('reports on AI', lambda: _news('ai OR openai OR anthropic OR nvidia OR chatgpt OR deepseek'), []))
