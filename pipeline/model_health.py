"""pipeline/model_health.py — per-model health tracking for the shadow harness.

C1: Rolling window of last 20 calls per backend in health.jsonl.
C2: Key probe support.
Consumed by the shadow harness only. Never writes to production health state.
"""
import json
import os
import datetime
import collections

SHADOW_OUT = os.environ.get("PP_SHADOW_OUT", "/home/ultron/pp_shadow_out")
HEALTH_PATH = os.path.join(SHADOW_OUT, "health.jsonl")
WINDOW_SIZE = 20
UNHEALTHY_THRESHOLD = 0.80
UNHEALTHY_MIN_N = 10


def _now_et():
    utc = datetime.datetime.now(datetime.timezone.utc)
    et = utc - datetime.timedelta(hours=5)
    return et.strftime("%Y-%m-%dT%H:%M:%S ET")


def record_call(backend, status, latency_ms, path=None):
    """Append a call result to health.jsonl.

    status: ok_json | empty | malformed | timeout | http_<code>
    """
    p = path or HEALTH_PATH
    os.makedirs(os.path.dirname(p), exist_ok=True)
    row = {
        "ts_et": _now_et(),
        "backend": backend,
        "status": status,
        "latency_ms": round(latency_ms, 1),
    }
    with open(p, "a") as f:
        f.write(json.dumps(row) + "\n")


def load_health(path=None):
    """Load all health rows."""
    p = path or HEALTH_PATH
    if not os.path.exists(p):
        return []
    rows = []
    with open(p) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _backend_window(backend, path=None):
    """Get the last WINDOW_SIZE rows for a backend."""
    rows = load_health(path)
    mine = [r for r in rows if r.get("backend") == backend]
    return mine[-WINDOW_SIZE:]


def non_empty_json_rate(backend, path=None):
    """Non-empty JSON rate over the rolling window for a backend.

    Returns (rate, n) where n is the number of calls in the window.
    """
    window = _backend_window(backend, path)
    n = len(window)
    if n == 0:
        return 1.0, 0
    ok = sum(1 for r in window if r.get("status") == "ok_json")
    return ok / n, n


def unhealthy(backend, path=None):
    """True when the non-empty-JSON rate over the window is < 0.80 with n >= 10.

    The harness drops an unhealthy backend from the pair and says so in the
    report; it never widens the fleet health bit.
    """
    rate, n = non_empty_json_rate(backend, path)
    if n < UNHEALTHY_MIN_N:
        return False
    return rate < UNHEALTHY_THRESHOLD


def backend_stats(backend, path=None):
    """Return stats dict for a backend: rate, n, median_latency, unhealthy."""
    window = _backend_window(backend, path)
    n = len(window)
    if n == 0:
        return {"rate": 1.0, "n": 0, "median_latency_ms": 0, "unhealthy": False}
    ok = sum(1 for r in window if r.get("status") == "ok_json")
    rate = ok / n
    latencies = sorted(r.get("latency_ms", 0) for r in window)
    mid = n // 2
    median_lat = latencies[mid] if n % 2 else (latencies[mid - 1] + latencies[mid]) / 2
    return {
        "rate": round(rate, 4),
        "n": n,
        "median_latency_ms": round(median_lat, 1),
        "unhealthy": n >= UNHEALTHY_MIN_N and rate < UNHEALTHY_THRESHOLD,
    }


def all_backend_stats(path=None):
    """Return stats for every backend seen in health.jsonl."""
    rows = load_health(path)
    backends = sorted(set(r.get("backend", "") for r in rows))
    return {b: backend_stats(b, path) for b in backends if b}
