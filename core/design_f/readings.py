"""Market readings: the newest value, the last 90 days of the same reading, and how unusual today is.

Sources, all free public data:
  recorder  data/sovereign_context/latest.json and history.jsonl, written every five minutes by
            services/sovereign_context_engine.py (Deribit, Coin Metrics, Blockchair, Yahoo Finance)
  direct    Alternative.me (fear and greed) and mempool.space (price since 2010, Lightning), read in the background

The recorder also holds values that must not be shown as measurements, and this module does not use them:
  on_chain.nvt_ratio, on_chain.tx_volume_usd_7d   computed from a market value and a price typed into the code
  on_chain.accumulation_score, indices.*          rest on those two and on neutral 50s for inputs nobody supplies
  pro_metrics.ssr                                 uses a typed-in stablecoin total when CoinGecko does not answer
  polymarket.*                                    padded with eight typed-in questions and odds
  fear_greed                                      says 50 when the source fails (read directly here instead)
  btc.change_7d                                   always 0
  btc.dominance                                   alternates between two sources that differ by about 3 points
  lightning                                       mirrors of mempool.space answer with records of very different age
"""
import bisect
import json
import logging
import math
import re
import time
from datetime import datetime, timedelta, timezone

from . import ROOT, net
from .filters import ET

_DIR = ROOT / 'data' / 'sovereign_context'
DAYS = 90
FRESH = 15 * 60  # the recorder runs every five minutes and keeps a source's answer for up to fifteen

#        key        path in the record                     label                       format   unit   scale source and page
FIELDS = (
    ('dvol', ('options', 'dvol'), 'Expected volatility', '{:.1f}', '%', 1, 'Deribit DVOL', 'https://www.deribit.com/statistics/BTC/volatility-index',
     'What option prices imply for the next 30 days, as a yearly rate.'),
    ('pcr', ('options', 'put_call_ratio'), 'Put/call ratio', '{:.2f}', '', 1, 'Deribit', 'https://www.deribit.com/statistics/BTC/options-open-interest',
     'Open puts for every open call. Higher means more protection against a fall.'),
    ('funding', ('futures', 'funding_rate'), 'Funding rate, 8 hours', '{:+.4f}', '%', 100, 'Deribit', 'https://www.deribit.com/statistics/BTC/perpetual-funding',
     'Above zero, holders of perpetual futures pay those who sold them.'),
    ('oi', ('futures', 'open_interest_usd'), 'Open futures', '${:.2f}', 'billion', 1e-9, 'Deribit', 'https://www.deribit.com/statistics/BTC/futures-open-interest',
     'Value of the futures contracts open on Deribit.'),
    ('addr', ('on_chain', 'active_addresses_7d'), 'Active addresses a day', '{:,.0f}', '', 1, 'Coin Metrics', 'https://charts.coinmetrics.io/crypto-data/',
     'Average of the last seven days.'),
    ('cdd', ('on_chain', 'coin_days_destroyed_7d'), 'Coin days destroyed, 24 h', '{:,.1f}', 'million', 1e-6, 'Blockchair', 'https://blockchair.com/bitcoin',
     'Rises when coins that sat still for a long time move.'),
    ('gold', ('macro', 'gold_price'), 'Gold', '${:,.0f}', 'an ounce', 1, 'Yahoo Finance', 'https://finance.yahoo.com/quote/GC=F/', 'Front-month futures.'),
    ('sp500', ('macro', 'sp500'), 'S&P 500', '{:,.0f}', '', 1, 'Yahoo Finance', 'https://finance.yahoo.com/quote/ES=F/', 'Front-month futures.'),
    ('us10y', ('macro', 'ten_year_yield'), 'US 10-year yield', '{:.2f}', '%', 1, 'Yahoo Finance', 'https://finance.yahoo.com/quote/%5ETNX/', 'Yield on ten-year Treasury notes.'),
    ('dxy', ('macro', 'dxy'), 'US dollar index', '{:.1f}', '', 1, 'Yahoo Finance', 'https://finance.yahoo.com/quote/DX-Y.NYB/', 'The dollar against six currencies.'),
)
ORDER = (('Mood', ('fng',)), ('Options', ('dvol', 'pcr')), ('Futures', ('funding', 'oi')), ('On the chain', ('addr', 'cdd')), ('Outside Bitcoin', ('gold', 'sp500', 'us10y', 'dxy')))

HALVINGS = ((2012, 1354116278), (2016, 1468082773), (2020, 1589225023), (2024, 1713571767))  # block times of 210,000 / 420,000 / 630,000 / 840,000


def _num(record, path):
    for k in path:
        record = record.get(k) if isinstance(record, dict) else None
    ok = isinstance(record, (int, float)) and not isinstance(record, bool) and math.isfinite(record)
    return float(record) if ok and record != 0 else None


def _time(line):
    i = line.find(b'"timestamp": "')
    return line[i + 14:i + 33].decode('ascii', 'replace') if i >= 0 else ''


def _last_before(f, size, day):
    """The last record before a day (ISO text), by bisection: the file is hundreds of megabytes and is never read whole."""
    lo, hi, best = 0, size, b''
    while hi - lo > 16384:
        mid = (lo + hi) // 2
        f.seek(mid)
        f.readline()
        line = f.readline()
        t = _time(line)
        if not t or t >= day:
            hi = mid
        else:
            lo, best = mid, line
    f.seek(lo)
    if lo:
        f.readline()
    for line in iter(f.readline, b''):
        t = _time(line)
        if t >= day:
            break
        best = line if t else best
    return best


_days = {'day': None, 'rows': {}}


def _recorded(now):
    """{key: [(ISO day, value), ...]} for the last 90 finished days, one reading a day (the last one before midnight UTC)."""
    today = now.strftime('%Y-%m-%d')
    if _days['day'] == today:
        return _days['rows']
    rows = {f[0]: [] for f in FIELDS}
    try:
        path = _DIR / 'history.jsonl'
        size = path.stat().st_size
        with path.open('rb') as f:
            for back in range(DAYS, 0, -1):
                day = (now - timedelta(days=back)).strftime('%Y-%m-%d')
                line = _last_before(f, size, (now - timedelta(days=back - 1)).strftime('%Y-%m-%d'))
                if not line or not _time(line).startswith(day):
                    continue  # nothing recorded on that day: leave the gap
                record = json.loads(line)
                for key, where, *_ in FIELDS:
                    value = _num(record, where)
                    if value is not None:
                        rows[key].append((day, value))
    except (OSError, ValueError):
        logging.exception('readings: history unavailable')
    _days.update(day=today, rows=rows)
    return rows


def _fng():
    out = []
    for d in net.fetch('https://api.alternative.me/fng/?limit=91')['data']:
        out.append([int(d['timestamp']), int(d['value']), str(d['value_classification'])[:20]])
    net.need(out)
    return sorted(out)


def _prices():
    """[[time, USD], ...] since August 2010. Up to January 2023 the daily averages of Blockchain.com (a finished history, kept in
    price_history.json; mempool.space has only weekly prices for those years), then mempool.space: one a day, hourly at the end."""
    old = json.loads((ROOT / 'core' / 'design_f' / 'price_history.json').read_text())
    until = old['start'] + len(old['usd']) * old['step']
    rows = [(old['start'] + i * old['step'] + old['step'] // 2, usd) for i, usd in enumerate(old['usd'])]
    rows += sorted((int(p['time']), p['USD']) for p in net.fetch(net.BASE + '/api/v1/historical-price?currency=USD')['prices'] if p['USD'] > 0 and p['time'] >= until)
    recent, out, day = rows[-1][0] - 10 * 86400, [], None
    high = max(rows, key=lambda r: r[1])
    for t, usd in rows:
        if t > recent or t // 86400 != day:
            out.append([t, usd])
        day = t // 86400
    if len(out) < 5000 or rows[-1][0] < time.time() - 86400:
        raise ValueError('price history incomplete')
    return {'rows': out, 'high': list(high)}


def _lightning():
    """mempool.space's mirrors answer with records of very different age: ask a few times, keep the newest, refuse an old one."""
    best = None
    for _ in range(8):
        d = net.fetch(net.BASE + '/api/v1/lightning/statistics/latest', 20_000)['latest']
        if best is None or d['added'] > best['added']:
            best = d
        if datetime.fromisoformat(best['added'].replace('Z', '+00:00')) > datetime.now(timezone.utc) - timedelta(days=3):
            return {'added': best['added'][:10], 'btc': round(best['total_capacity'] / 1e8), 'channels': best['channel_count'], 'nodes': best['node_count']}
        time.sleep(1)
    raise ValueError('no fresh record')


def _at(rows, t):
    """The price at a time, on the straight line between the two readings around it."""
    i = bisect.bisect_left(rows, [t, 0])
    if i == 0 or i >= len(rows):
        return None
    (t0, a), (t1, b) = rows[i - 1], rows[i]
    return a + (b - a) * (t - t0) / (t1 - t0)


def prices():
    """What the price chart and the halving chart need, or None until the history has been read once."""
    entry = net.cached('price_history', _prices, every=6 * 3600, keep=3 * 86400)
    if not entry:
        return None
    rows, high = entry['value']['rows'], entry['value']['high']
    end = rows[-1][0]
    line, last = [], None
    for t, usd in rows:  # daily for the last year, weekly before that
        if t > end - 400 * 86400:
            if t // 86400 != last:
                line.append([t // 86400, round(usd)])
        elif t // 604800 != last and t > 1325376000:
            line.append([t // 86400, round(usd, 2) if usd < 100 else round(usd)])
        last = t // 86400 if t > end - 400 * 86400 else t // 604800
    cycles = []
    for i, (year, start) in enumerate(HALVINGS):
        base, stop = _at(rows, start), HALVINGS[i + 1][1] if i + 1 < len(HALVINGS) else end
        points = [(d, _at(rows, start + d * 86400)) for d in range(0, int((stop - start) / 86400), 7)]
        cycles.append({'year': year, 'base': round(base, 2), 'start': start, 'points': [[d, float(f'{v / base:.3g}')] for d, v in points if v]})
    return {'at': int(entry['at'] * 1000), 'line': line, 'cycles': cycles, 'high': {'usd': high[1], 'at': high[0]},
            'ago': {n: _at(rows, time.time() - n * 86400) for n in (7, 30, 365)}, 'day': int((time.time() - HALVINGS[-1][1]) / 86400)}


def lightning():
    entry = net.cached('lightning', _lightning, every=12 * 3600, keep=5 * 86400)
    return entry and entry['value']


def _spark(values, w=120, h=32, pad=3):
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1
    step = w / (len(values) - 1)
    pts = [(round(i * step, 1), round(h - pad - (v - lo) / span * (h - 2 * pad), 1)) for i, v in enumerate(values)]
    return 'M' + 'L'.join(f'{x:g} {y:g}' for x, y in pts), pts[-1]


def _reading(key, label, text, unit, note, source, url, at, series, now_value, fmt):
    """series: [(ISO day, value)] in display units, oldest first; now_value is compared with it."""
    out = {'key': key, 'label': label, 'text': text, 'unit': unit, 'note': note, 'source': source, 'url': url, 'at': int(at * 1000)}
    if len(series) >= 60:
        values = [v for _, v in series]
        below, above, n = sum(v < now_value for v in values), sum(v > now_value for v in values), len(values)
        lo, hi = min(series, key=lambda s: s[1]), max(series, key=lambda s: s[1])
        path, dot = _spark(values + [now_value])
        high = below >= above
        after = {'%': '%', 'million': ' million', 'billion': ' billion'}.get(unit, '')
        out.update(path=path, dot=dot, span=f'{fmt.format(lo[1])} to {fmt.format(hi[1])}{after}', n=n, days=max(below, above), side='higher' if high else 'lower',
                   rare=max(below, above) / n >= .9, share=max(below, above) / n)
    return out


def desk(now=None):
    """{'at', 'max', 'items': [reading, ...], 'rare': [...], 'compared', 'corr', 'events'} from the newest record."""
    now = now or datetime.now(timezone.utc)
    try:
        record = json.loads((_DIR / 'latest.json').read_text())
        at = datetime.fromisoformat(record['timestamp']).timestamp()
    except (OSError, ValueError, KeyError):
        record, at = {}, 0
    if now.timestamp() - at > 12 * FRESH:  # older than three hours: say nothing rather than show it as today's
        record = {}
    history, by = _recorded(now), {}
    for key, where, label, fmt, unit, scale, source, url, note in FIELDS:
        value = _num(record, where)
        if value is not None:
            by[key] = _reading(key, label, fmt.format(value * scale), unit, note, source, url, at, [(d, v * scale) for d, v in history.get(key, ())], value * scale, fmt)
    entry = net.cached('fear_greed', _fng, every=3600, keep=2 * 86400)
    if entry:
        rows = entry['value']
        t, value, word = rows[-1]
        by['fng'] = _reading('fng', 'Fear and greed', str(value), word.lower(), 'From 0, extreme fear, to 100, extreme greed. Published once a day.', 'Alternative.me',
                             'https://alternative.me/crypto/fear-and-greed-index/', t, [(datetime.fromtimestamp(x[0], timezone.utc).strftime('%Y-%m-%d'), x[1]) for x in rows[:-1]], value, '{:.0f}')
        by['fng']['daily'] = True
    usd, gold = _num(record, ('btc', 'price')), _num(record, ('macro', 'gold_price'))
    if usd and gold and 'gold' in by:
        by['gold']['note'] = f'Front-month futures. One bitcoin buys {usd / gold:.1f} ounces.'
    items = [{**by[k], 'kind': title} for title, keys in ORDER for k in keys if k in by]
    # the recorder stores the S&P 500 correlation with its sign turned round, under a name that says dollar index
    gold_c, sp_c = _num(record, ('macro', 'btc_vs_gold_30d_corr')), _num(record, ('macro', 'btc_vs_dxy_30d_corr'))
    return {'at': int(at * 1000) if record else 0, 'max': FRESH * 1000, 'items': items,
            'rare': sorted((r for r in by.values() if r.get('rare')), key=lambda r: -r['share']), 'compared': sum('n' in r for r in by.values()),
            'corr': {'gold': gold_c, 'sp500': -sp_c if sp_c is not None else None}, 'events': _events(record)}


_EVENT = (
    (re.compile(r'Whale transaction detected: ([\d.]+) BTC unconfirmed (\w{6,64})'),
     lambda m: (f'{float(m[1]):,.0f} BTC in one unconfirmed transaction', f'transaction {m[2]}…')),
    (re.compile(r'Hashrate concentration: ([\w .&\-/]{2,40}) at (\d+)% of last 10 blocks'), lambda m: (f'{m[1]} found {int(m[2]) // 10} of the last 10 blocks', 'mining pools')),
    (re.compile(r'Block timing anomaly: avg ([\d.]+)s/block over last 10 blocks'),
     lambda m: (f'One block every {float(m[1]) / 60:.1f} minutes, averaged over 10 blocks', 'the target is 10 minutes')),
)


def _events(record):
    """The newest alerts of our own network monitor (services/sentinel.py), in plain words. An unknown kind is left out."""
    out = []
    for a in record.get('whale_alerts') or []:
        for pattern, words in _EVENT:
            m = pattern.match(str(a.get('message', '')))
            if m and isinstance(a.get('created_at'), (int, float)):
                t = datetime.fromtimestamp(a['created_at'], ET)
                text, detail = words(m)
                out.append({'text': text, 'detail': detail, 'iso': t.isoformat(), 'stamp': f'{t:%b} {t.day}, {t:%H:%M} ET'})
                break
    return out
