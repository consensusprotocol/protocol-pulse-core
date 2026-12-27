"""Network data for the first paint: what this server last read from mempool.space, never waited for.

seed() returns at once. Values older than their interval are refreshed by one background thread, so a page never waits
for mempool.space and a burst of visitors makes at most one read per interval. Every value carries polled_at (our check
time); the source's own time stays inside the data. The browser then refreshes from mempool.space itself (pp-system.js)
and applies the LIVE / STALE / UNAVAILABLE rules to both.
"""
import json
import logging
import threading
import time
import urllib.request

from . import ROOT

BASE = 'https://mempool.space'
_EVERY = {'price': 60, 'price24': 1800, 'blocks': 45, 'fees': 60, 'diff': 300, 'hash': 1800, 'mempool': 60}
_PATH = {'price': '/api/v1/prices', 'blocks': '/api/v1/blocks', 'fees': '/api/v1/fees/recommended',
         'diff': '/api/v1/difficulty-adjustment', 'hash': '/api/v1/mining/hashrate/1m', 'mempool': '/api/mempool'}
_DROP_AFTER = 6 * 3600  # an old reading is worse than an honest "loading"
_USABLE = {'price': lambda d: d['USD'] > 0, 'price24': lambda d: d['prices'][0]['USD'] > 0, 'fees': lambda d: d['fastestFee'] > 0,
           'blocks': lambda d: len(d) > 1 and all(b['height'] > 0 and b['timestamp'] > 0 for b in d), 'diff': lambda d: d['remainingBlocks'] >= 0,
           'hash': lambda d: d['currentHashrate'] > 0, 'mempool': lambda d: d['count'] >= 0}

_lock = threading.Lock()
_data = {}
_next = {}
_busy = False


def need(ok):
    """A reader refuses an answer that a page could not show: the last good reading stays, with its own time."""
    if not ok:
        raise ValueError('incomplete answer')


def _trim(key, d):
    """Only the fields the page uses, in the source's own shape."""
    if key == 'blocks':
        return [{'height': b['height'], 'timestamp': b['timestamp'], 'tx_count': b['tx_count'],
                 'extras': {'medianFee': (b.get('extras') or {}).get('medianFee'),
                            'pool': {'name': ((b.get('extras') or {}).get('pool') or {}).get('name')}}} for b in d[:15]]
    if key == 'hash':
        return {'currentHashrate': d['currentHashrate'],
                'hashrates': [{'timestamp': h['timestamp'], 'avgHashrate': h['avgHashrate']} for h in d.get('hashrates', [])[-31:]]}
    if key == 'mempool':
        return {'count': d['count'], 'vsize': d['vsize']}
    if key == 'price':
        return {'time': d['time'], 'USD': d['USD']}
    if key == 'price24':
        return {'prices': [{'time': p['time'], 'USD': p['USD']} for p in d['prices'][:1]]}
    return d


def _get(key):
    path = _PATH.get(key) or f'/api/v1/historical-price?currency=USD&timestamp={int(time.time()) - 86400}'
    req = urllib.request.Request(BASE + path, headers={'User-Agent': 'website/1.0', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=8) as r:
        value = _trim(key, json.loads(r.read(400_000)))
    need(_USABLE[key](value))
    return value


def _refresh(keys):
    global _busy
    try:
        for key in keys:
            try:
                value = {'data': _get(key), 'polled_at': int(time.time() * 1000)}
                with _lock:
                    _data[key] = value
            except Exception as e:  # keep the last reading; its own time shows how old it is
                logging.info('net seed %s: %s', key, type(e).__name__)
            _next[key] = time.time() + _EVERY[key]
    finally:
        _busy = False


def seed():
    global _busy
    now = time.time()
    due = [k for k in _EVERY if _next.get(k, 0) <= now]
    if due:
        with _lock:
            start, _busy = not _busy, True
        if start:
            threading.Thread(target=_refresh, args=(due,), daemon=True, name='net-seed').start()
    with _lock:
        return {k: v for k, v in _data.items() if now * 1000 - v['polled_at'] < _DROP_AFTER * 1000}


# ---- slower data (price history, fear and greed): the last value read, kept on disk so a restart does not lose it ----
_CACHE = ROOT / 'data' / 'cache'
_slow = {}
_reading = set()
_retry = {}


def fetch(url, limit=2_000_000, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'website/1.0', 'Accept': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read(limit))


def _read_slow(key, read):
    try:
        entry = {'at': time.time(), 'value': read()}
        _slow[key] = entry
        _CACHE.mkdir(parents=True, exist_ok=True)
        tmp = _CACHE / f'.{key}.tmp'
        tmp.write_text(json.dumps(entry, separators=(',', ':')))
        tmp.replace(_CACHE / f'{key}.json')
    except Exception as e:  # keep the last value; its time shows how old it is
        logging.info('slow read %s: %s', key, type(e).__name__)
        _retry[key] = time.time() + 300
    finally:
        with _lock:
            _reading.discard(key)


def cached(key, read, every, keep):
    """The last value of read() as {'at': seconds, 'value': ...}, or None when it is older than `keep` seconds or was never
    read. Never waits: a value older than `every` seconds is read again by one background thread."""
    now = time.time()
    entry = _slow.get(key)
    if entry is None:
        try:
            entry = _slow[key] = json.loads((_CACHE / f'{key}.json').read_text())
        except (OSError, ValueError):
            entry = None
    if (entry is None or now - entry['at'] > every) and _retry.get(key, 0) <= now:
        with _lock:
            start = key not in _reading
            _reading.add(key)
        if start:
            threading.Thread(target=_read_slow, args=(key, read), daemon=True, name='read-' + key).start()
    return entry if entry and now - entry['at'] < keep else None
