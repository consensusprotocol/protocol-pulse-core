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

BASE = 'https://mempool.space'
_EVERY = {'price': 60, 'price24': 1800, 'blocks': 45, 'fees': 60, 'diff': 300, 'hash': 1800, 'mempool': 60}
_PATH = {'price': '/api/v1/prices', 'blocks': '/api/v1/blocks', 'fees': '/api/v1/fees/recommended',
         'diff': '/api/v1/difficulty-adjustment', 'hash': '/api/v1/mining/hashrate/1m', 'mempool': '/api/mempool'}
_DROP_AFTER = 6 * 3600  # an old reading is worse than an honest "loading"

_lock = threading.Lock()
_data = {}
_next = {}
_busy = False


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
        return _trim(key, json.loads(r.read(400_000)))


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
