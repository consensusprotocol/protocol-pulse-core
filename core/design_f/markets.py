"""Charts, mining, sentiment, nodes, large transactions, solo miners, outlook, sovereign money.

Every reading comes from a free public source, is read in the background (net.cached) and carries the time it was read. A page
never waits for one: without a reading it says so and shows nothing in its place. Price, blocks, fees, difficulty, hashrate and
mempool are read by the visitor's browser (pp-net.js). docs/integration/pages/markets.md lists each number and its source."""
import json
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from itertools import groupby
from statistics import StatisticsError, correlation

from flask import render_template, request

from . import ROOT, net, readings
from .filters import card, dayname, stamp

MP = net.BASE + '/api/v1'
HOUR, DAY = 3600, 86400
EPOCH = date(1970, 1, 1)
RANGES = ((1, '1 day'), (7, '1 week'), (30, '1 month'), (90, '3 months'), (365, '1 year'), (1461, '4 years'), (0, 'All'))


def _page(template, **data):
    return render_template(template, pp_net=net.seed(), **data)


def _day(n):
    d = EPOCH + timedelta(days=int(n))
    return f'{d:%b} {d.day}, {d.year}'


def _utc(t):
    return datetime.fromtimestamp(t, timezone.utc)


def _ms(entry):
    return int(entry['at'] * 1000) if entry else 0


# ---- readings ----
def _hours():
    """Hourly prices of the last 60 days, [[time, USD], ...]."""
    rows = sorted([int(p['time']), round(p['USD'])] for p in net.fetch(MP + '/historical-price?currency=USD')['prices'] if p['USD'] > 0)
    rows = [r for r in rows if r[0] > rows[-1][0] - 60 * DAY]
    net.need(len(rows) > 1200 and rows[-1][0] > time.time() - 6 * HOUR)
    return rows


def _hashrate():
    """Three years: hashrate as a seven-day average (a single day is mostly luck) and difficulty as steps."""
    d = net.fetch(MP + '/mining/hashrate/3y')
    days = sorted((h['timestamp'] // DAY, h['avgHashrate'] / 1e18) for h in d['hashrates'])
    average = [[days[i][0], round(sum(v for _, v in days[i - 6:i + 1]) / 7, 1)] for i in range(6, len(days))]
    steps = []
    for a in sorted(d['difficulty'], key=lambda a: a['time']):
        t, level = round(a['time'] / DAY, 2), round(a['difficulty'] / 1e12, 2)
        steps += ([[t, steps[-1][1]]] if steps else []) + [[t, level]]
    steps.append([round(time.time() / DAY, 2), steps[-1][1]])
    net.need(len(average) > 1000)
    return {'hash': average, 'diff': steps, 'changed': steps[-2][0]}


def _pools():
    d = net.fetch(MP + '/mining/pools/1w')
    net.need(d['blockCount'] > 0 and sum(p['blockCount'] > 0 for p in d['pools']) > 3)
    return {'blocks': d['blockCount'], 'pools': [[p['name'], p['blockCount']] for p in sorted(d['pools'], key=lambda p: -p['blockCount'])]}


def _mood():
    """A year of the fear and greed index, [[day, value, word], ...], oldest first."""
    rows = sorted([int(d['timestamp']) // DAY, int(d['value']), str(d['value_classification'])[:20]]
                  for d in net.fetch('https://api.alternative.me/fng/?limit=366')['data'])
    net.need(len(rows) > 300)
    return rows


def _rewards():
    d = net.fetch(MP + '/mining/reward-stats/144')
    net.need(int(d['totalReward']) > 0)
    return {'reward': int(d['totalReward']) / 1e8, 'fees': int(d['totalFee']) / 1e8, 'last': d['endBlock']}


def _software(agent):
    core = re.match(r'/Satoshi:(\d+)\.', agent)
    if 'knots' in agent.lower():
        return 'Bitcoin Knots'
    if not core:
        return 'Other software'
    return 'Bitcoin Core ' + (core[1] if int(core[1]) >= 28 else '27 and older')


_asked = []


def _nodes():
    """BTC Nodes, where bitnodes.io now forwards. It allows ten requests a day: this makes two every six hours, and after a
    failure it never makes more than the ten."""
    now = time.time()
    _asked[:] = [t for t in _asked if t > now - DAY]
    if len(_asked) > 4 or (_asked and _asked[-1] > now - HOUR / 2):
        raise ValueError('waiting before asking again')
    _asked.append(now)
    base = 'https://btcnodes.io/api/v1/snapshots/'
    past = sorted([s['timestamp'], s['total_nodes']] for s in net.fetch(base + '?limit=100')['results'] if s['total_nodes'])
    usual = sorted(n for _, n in past)[len(past) // 2]
    whole = [p for p in past if p[1] > .8 * usual]  # a count that was cut short is not a fall in the number of nodes
    d = net.fetch(base + 'latest/', 9_000_000, 60)
    meta = d['metadata']
    net.need(d['nodes'] and d['total_nodes'] > 0 and sum(meta['networks'].values()) > 0 and meta['node_modes']['full'] + meta['node_modes']['pruned'] > 0)
    return {'time': d['timestamp'], 'total': d['total_nodes'], 'past': whole, 'cut': len(past) - len(whole), 'networks': meta['networks'],
            'full': meta['node_modes']['full'], 'pruned': meta['node_modes']['pruned'], 'software': Counter(_software(n[1]) for n in d['nodes'].values()).most_common()}


LARGE = 100  # BTC
_blocks = {}  # block id -> its large transactions; a block never changes, so each is read once


def _large():
    """Transactions of 100 BTC or more in the last twelve blocks: [id, BTC paid out, fee in sats, sats per vB]."""
    newest = net.fetch(MP + '/blocks')[:12]
    net.need(newest)
    for b in newest:
        if b['id'] not in _blocks:
            txs = net.fetch(f"{MP}/block/{b['id']}/summary", 12_000_000, 40)[1:]  # the first one is the miner's reward
            _blocks[b['id']] = [[t['txid'], round(t['value'] / 1e8, 2), t['fee'], round(t['fee'] / t['vsize'], 1)] for t in txs if t['value'] >= LARGE * 1e8]
    for old in set(_blocks) - {b['id'] for b in newest}:
        del _blocks[old]
    return [{'height': b['height'], 'time': b['timestamp'], 'count': b['tx_count'], 'large': _blocks[b['id']]} for b in newest]


_SOLO = {'solock': 'Solo CKPool', 'publicpool': 'Public Pool', 'braiinssolo': 'Braiins Solo', 'futurebitapollosolo': 'FutureBit Apollo'}


def _solo():
    """Blocks that carry the mark of a solo mining service."""
    counts = {p['slug']: p['blockCount'] for p in net.fetch(MP + '/mining/pools/all')['pools']}
    rows = [[b['height'], b['timestamp'], name, round(b['extras']['reward'] / 1e8, 3), b['tx_count']]
            for slug, name in _SOLO.items() for b in net.fetch(f'{MP}/mining/pool/{slug}/blocks')]
    net.need(rows)
    year = time.time() - 365 * DAY
    return {'services': [[name, counts.get(slug, 0)] for slug, name in _SOLO.items()], 'year': sum(r[1] > year for r in rows),
            'rows': sorted(rows, reverse=True)[:25]}


def reading(key):
    """The last reading as {'at', 'value'} or None: (reader, read again after, given up after)."""
    read, every, keep = {
        'price_hours': (_hours, HOUR, DAY), 'hashrate_3y': (_hashrate, 6 * HOUR, 3 * DAY), 'pools_week': (_pools, HOUR // 2, DAY),
        'mood_year': (_mood, HOUR, 2 * DAY), 'rewards_day': (_rewards, HOUR // 4, 6 * HOUR), 'node_count': (_nodes, 6 * HOUR, 2 * DAY),
        'large_tx': (_large, 240, 6 * HOUR), 'solo_blocks': (_solo, 3 * HOUR, 3 * DAY)}[key]
    return net.cached(key, read, every, keep)


# ---- charts: the JSON pp-chart.js draws, the table beside it, where it comes from and when it was read ----
def _monthly(points, text, n=12):
    """The first value of each of the last n months, newest first."""
    first = {}
    for x, v in points:
        first.setdefault((EPOCH + timedelta(days=int(x))).strftime('%Y-%m'), (int(x), v))
    return [(_day(x), text(v)) for _, (x, v) in sorted(first.items(), reverse=True)[:n]]


def _line(name, points, **more):
    return dict({'x': 'date', 'series': [{'name': name, 'hue': 'mark', 'p': points}]}, **more)


def _price_chart():
    p, hours = readings.prices(), reading('price_hours')
    tail = [[round(t / DAY, 3), usd] for t, usd in hours['value'] if t > hours['value'][-1][0] - 31 * DAY] if hours else []
    line = sorted(p['line'] + [[round(p['high']['at'] / DAY, 3), p['high']['usd']]]) if p else []  # the weekly points miss the record high
    points = [r for r in line if not tail or r[0] < tail[0][0]] + tail
    if len(points) < 2:
        return None
    span = points[-1][0] - points[0][0]  # right after a start there may be only one of the two histories: no range longer than what is there
    return {'title': 'Price', 'data': _line('Bitcoin price', points, y='usd', area=True, live='price'), 'rows': _monthly(points, lambda v: f'${v:,.0f}'),
            'ranges': [r for r in RANGES if r[0] <= span * 1.1], 'on': 365 if span > 330 else 30, 'part': not (tail and line),
            'label': 'Bitcoin price in US dollars over the chosen time range', 'source': 'mempool.space', 'url': 'https://mempool.space',
            'note': 'Hourly for the last month, daily for the last year, weekly before that. History before 2023: Blockchain.com daily averages.'}


def _hash_chart(kind):
    entry = reading('hashrate_3y')
    if not entry:
        return None
    points, common = entry['value'][kind], {'at': _ms(entry), 'max': DAY * 1000, 'days': 365, 'source': 'mempool.space', 'url': 'https://mempool.space/graphs/mining/hashrate-difficulty'}
    if kind == 'hash':
        return dict(common, title='Hashrate', data=_line('Hashrate', points, y='num', unit='EH/s', area=True), rows=_monthly(points, lambda v: f'{v:,.0f} EH/s'),
                    label='Bitcoin network hashrate as a seven-day average',
                    note='An estimate: nobody can measure hashrate directly. It is worked out from how fast blocks are found; the line is a seven-day average.')
    return dict(common, title='Difficulty', data=_line('Difficulty', points, y='num', unit='T', dec=1), rows=_monthly(points, lambda v: f'{v:,.1f} T'),
                label='Bitcoin mining difficulty, which changes every 2,016 blocks', note='T is trillion. The network sets a new difficulty every 2,016 blocks, about two weeks, so that blocks keep coming every ten minutes.')


def _mood_chart():
    entry = reading('mood_year')
    if not entry:
        return None
    points = [[d, v] for d, v, _ in entry['value']]
    return {'title': 'Fear and greed', 'data': _line('Index', points, y='num', lo=0, hi=100, refs=[{'y': 50, 'label': 'neutral, 50'}]), 'rows': _monthly(points, str),
            'label': 'Fear and greed index, from 0 (extreme fear) to 100 (extreme greed)', 'at': points[-1][0] * DAY * 1000, 'max': 26 * HOUR * 1000, 'days': 90, 'when': 'published ' + stamp(_utc(points[-1][0] * DAY)),
            'source': 'Alternative.me', 'url': 'https://alternative.me/crypto/fear-and-greed-index/', 'note': 'Published once a day. The days of the chart are in UTC, as at the source.'}


def _pool_shares(top=8):
    entry = reading('pools_week')
    if not entry:
        return None
    d = entry['value']
    rows = [(name, n, 100 * n / d['blocks']) for name, n in d['pools'] if name != 'Unknown'][:top]
    rest = d['blocks'] - sum(n for _, n, _ in rows)
    return {'title': 'Who finds the blocks', 'at': _ms(entry), 'max': 3 * HOUR * 1000, 'rows': rows, 'rest': (rest, 100 * rest / d['blocks']), 'blocks': d['blocks'],
            'three': sum(r[2] for r in rows[:3]), 'source': 'mempool.space', 'url': 'https://mempool.space/graphs/mining/pools'}


def charts():
    return _page('charts.html', price=_price_chart(), hashrate=_hash_chart('hash'), difficulty=_hash_chart('diff'), mood=_mood_chart(), pools=_pool_shares())


def charts_embed(chart_id):
    draw = {'price': _price_chart, 'hashrate': lambda: _hash_chart('hash'), 'mempool': lambda: {'title': 'Transactions waiting, by fee', 'source': 'mempool.space', 'url': 'https://mempool.space'},
            'pools': _pool_shares, 'fear-greed': _mood_chart}.get(chart_id)
    if not draw:
        return 'Invalid chart', 400
    days = request.args.get('days', type=int) or {'price': 7, 'fear-greed': 90}.get(chart_id, 365)
    return _page('charts_embed.html', chart_id=chart_id, c=draw(), days=max(1, min(days, 365)))


# ---- pages ----
def _follows(mood, days):
    """How closely the index goes with the price change of the days before it (negative) or after it: a correlation."""
    p = readings.prices()
    price = {int(d): usd for d, usd in p['line']} if p else {}
    pairs = [(v, price[max(d, d + days)] / price[min(d, d + days)]) for d, v, _ in mood if d in price and d + days in price]
    try:
        return correlation(*zip(*pairs)) if len(pairs) > 250 else None
    except StatisticsError:  # one of the two never changed
        return None


def sentiment():
    entry = reading('mood_year')
    now = None
    if entry:
        rows = entry['value']
        by = {d: (v, w) for d, v, w in rows}
        last = rows[-1][0]
        year = [r for r in rows if r[0] > last - 365]
        words = Counter(w for _, _, w in year)
        lower = sum(v < rows[-1][1] for _, v, _ in year[:-1])
        run = max((len(list(days)), word) for word, days in groupby(w for _, _, w in year))
        now = {'value': rows[-1][1], 'word': rows[-1][2], 'at': stamp(_utc(last * DAY)), 'before': [(name, by.get(last - n)) for name, n in (('Yesterday', 1), ('A week ago', 7), ('A month ago', 30), ('A year ago', 365))],
               'words': [(w, words[w], 100 * words[w] / len(year)) for w in ('Extreme Fear', 'Fear', 'Neutral', 'Greed', 'Extreme Greed')], 'n': len(year),
               'lower': lower, 'higher': sum(v > rows[-1][1] for _, v, _ in year[:-1]), 'run': run, 'follows': _follows(year, -60), 'leads': _follows(year, 30)}
    return _page('sentiment_dashboard.html', now=now, chart=_mood_chart())


def nodes():
    entry = reading('node_count')
    if not entry:
        return _page('nodes.html', d=None, chart=None)
    d, total = entry['value'], entry['value']['total']
    points = [[round(t / DAY, 3), n] for t, n in d['past']]
    day = min(d['past'], key=lambda p: abs(p[0] - (d['time'] - DAY)))
    names = (('tor', 'Tor'), ('ipv4', 'IPv4'), ('i2p', 'I2P'), ('ipv6', 'IPv6'), ('cjdns', 'CJDNS'))
    hidden = sum(d['networks'].get(k, 0) for k in ('tor', 'i2p', 'cjdns'))
    counted = sum(d['networks'].values())
    return _page('nodes.html', chart=_line('Reachable nodes', points, y='num', gap=.15), rows=[(_utc(t), n) for t, n in d['past'][::-6]],
                 d={'total': total, 'at': d['time'] * 1000, 'max': 9 * HOUR * 1000, 'cut': d['cut'], 'change': total - day[1] if abs(day[0] - (d['time'] - DAY)) < 2 * HOUR else None,
                    'networks': [(name, d['networks'].get(k, 0), 100 * d['networks'].get(k, 0) / counted) for k, name in names if d['networks'].get(k)], 'hidden': 100 * hidden / counted,
                    'software': [(name, n, 100 * n / total) for name, n in d['software']], 'full': d['full'], 'pruned': d['pruned'], 'full_share': 100 * d['full'] / (d['full'] + d['pruned'])})


def large_transactions():
    entry = reading('large_tx')
    d = None
    if entry:
        blocks = entry['value']
        found = sorted((dict(id=t[0], btc=t[1], fee=t[2], rate=t[3], height=b['height'], time=_utc(b['time']), again=0) for b in blocks for t in b['large']), key=lambda r: -r['btc'])
        rows = []
        for r in found:  # amounts within 0.02% of each other are most likely the same coins moving on: one row
            if rows and rows[-1]['next'] - r['btc'] <= .0002 * r['btc']:
                rows[-1].update(next=r['btc'], again=rows[-1]['again'] + 1)
            else:
                rows.append(dict(r, next=r['btc']))
        d = {'at': _ms(entry), 'rows': rows[:25], 'found': len(found), 'checked': sum(b['count'] for b in blocks), 'since': _utc(blocks[-1]['time']), 'first': blocks[-1]['height'], 'last': blocks[0]['height'], 'blocks': len(blocks)}
    return _page('whale_watcher.html', d=d, large=LARGE)


def mining():
    import models
    import routes_helpers
    from sqlalchemy import or_
    title = models.Article.title
    reports = routes_helpers.public_articles().filter(or_(title.ilike('%mining%'), title.ilike('%miner%'), title.ilike('%hashrate%'))).order_by(models.Article.created_at.desc()).limit(4).all()
    entry = reading('rewards_day')
    return _page('mining_hub.html', hashrate=_hash_chart('hash'), pools=_pool_shares(), rewards=dict(entry['value'], at=_ms(entry)) if entry else None, reports=[card(a, 160) for a in reports])


def mining_risk():
    from services import mining_risk_service
    config = json.loads((ROOT / 'core' / 'config' / 'mining_locations.json').read_text())
    weights = config['risk_weights']
    return _page('mining_risk.html', places=mining_risk_service.get_regions_with_risk(), dated=_day((date.fromisoformat(config['last_updated']) - EPOCH).days),
                 weights=[round(100 * weights[k]) for k in ('political', 'economic', 'operational')])


def outlook():
    """The next block, adjustment and halving, and how far the price really moved in seven days over the last year."""
    p = readings.prices()
    week = None
    if p:
        price = {int(d): usd for d, usd in p['line']}
        last = max(price)
        moves = sorted((price[d] / price[d - 7] - 1) * 100 for d in range(last - 364, last + 1) if d in price and d - 7 in price)
        if len(moves) > 300:
            week = {'n': len(moves), 'low': moves[len(moves) // 10], 'high': moves[-1 - len(moves) // 10], 'worst': moves[0], 'best': moves[-1], 'mid': moves[len(moves) // 2]}
    return _page('predictive_hud.html', week=week)


def solo():
    entry = reading('solo_blocks')
    d = None
    if entry:
        d = dict(entry['value'], at=_ms(entry), max=6 * HOUR * 1000)
        d['total'] = sum(n for _, n in d['services'])
        d['rows'] = [r + [dayname(r[1])] for r in d['rows']]
    return _page('solo_slayers.html', d=d)


# US consumer prices, all items, all cities (series CUUR0000SA0, 1982-84 = 100): average of each year's monthly figures, 1913 to 2025,
# then the newest month. October 2025 was never published. Bureau of Labor Statistics, https://api.bls.gov/, read December 27, 2026.
CPI_FROM = 1913
CPI = (9.883, 10.017, 10.108, 10.883, 12.825, 15.042, 17.333, 20.042, 17.85, 16.75, 17.05, 17.125, 17.542, 17.7, 17.358, 17.158, 17.158, 16.7,
       15.208, 13.642, 12.933, 13.383, 13.725, 13.867, 14.383, 14.092, 13.908, 14.008, 14.725, 16.333, 17.308, 17.592, 17.992, 19.517, 22.325,
       24.042, 23.808, 24.067, 25.958, 26.55, 26.767, 26.85, 26.775, 27.183, 28.092, 28.858, 29.15, 29.575, 29.892, 30.25, 30.625, 31.017, 31.508,
       32.458, 33.358, 34.783, 36.683, 38.825, 40.492, 41.817, 44.4, 49.308, 53.817, 56.908, 60.608, 65.233, 72.575, 82.408, 90.925, 96.5, 99.6,
       103.883, 107.567, 109.608, 113.625, 118.258, 123.967, 130.658, 136.192, 140.317, 144.458, 148.225, 152.383, 156.85, 160.517, 163.008,
       166.575, 172.2, 177.067, 179.875, 183.958, 188.883, 195.292, 201.592, 207.342, 215.303, 214.537, 218.055, 224.939, 229.594, 232.957,
       236.736, 237.017, 240.007, 245.12, 251.107, 255.657, 258.811, 270.97, 292.655, 304.702, 313.689, 321.943)
CPI_NOW = ('November 2026', 336.040)
# Median price of new houses sold in the US, third quarter of each year. US Census Bureau and HUD, through FRED (MSPUS), as of October 27, 2026.
HOUSES = ((2012, 248800), (2014, 281000), (2016, 303800), (2018, 330900), (2020, 327900), (2022, 438000), (2024, 415300), (2026, 393300))


def sovereign_money():
    p = readings.prices()
    line = p['line'] if p else []

    def average(year, months):
        a, b = (date(year, months[0], 1) - EPOCH).days, (date(year + months[1] // 12, months[1] % 12 + 1, 1) - EPOCH).days
        usd = [v for d, v in line if a <= d < b]
        return sum(usd) / len(usd) if usd else None

    now = CPI_NOW[1]
    cents = [[(date(CPI_FROM + i, 7, 1) - EPOCH).days, round(100 * CPI[0] / v, 1)] for i, v in enumerate(CPI)] + [[(date(2026, 11, 15) - EPOCH).days, round(100 * CPI[0] / now, 1)]]
    houses = [(year, usd, average(year, (7, 9))) for year, usd in HOUSES]
    years = {CPI_FROM + i: v for i, v in enumerate(CPI)}
    return _page('sovereign_money.html', chart=_line('A 1913 dollar', cents, y='num', unit='cents', dec=1, area=True, lo=0, hi=110), cents=100 * CPI[0] / now, times=now / CPI[0], month=CPI_NOW[0],
                 decades=[(y, 100 * CPI[0] / years[y]) for y in (1913, 1920, 1933, 1950, 1971, 1980, 1990, 2000, 2010, 2020, 2025)], houses=houses, high=p['high'] if p else None,
                 calc={'now': now, 'cpi': years, 'btc': {y: round(v, 2) for y in range(2012, 2026) for v in [average(y, (1, 12))] if v}})


def wall():
    hours = reading('price_hours')
    week = [[round(t / DAY, 3), usd] for t, usd in hours['value'][-168:]] if hours else None
    return _page('bitcoin_wall.html', chart=_line('Bitcoin price', week, y='usd', area=True, live='price', days=7, gap=.25) if week else None)
