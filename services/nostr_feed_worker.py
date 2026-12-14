"""
Nostr Feed Worker — OG roster notes
===================================
Background threads (one per relay) that subscribe to the kind-1 notes of the OG roster's
pubkeys (services.nostr_signal_service.OG_ROSTER entries that carry a hex "pubkey") and keep
the newest top-level notes in memory. nostr_signal_service turns them into signals, and the
article automation uses the best one as an article source attributed to that OG.

What is cached, and why:
- Only roster authors. The REQ filter is {"kinds": [1], "authors": [...]}, and an event a relay
  sends from any other key is dropped.
- Only authentic events. The id must be the NIP-01 hash of the event and the sig a valid BIP-340
  signature of it by the event's pubkey, so no relay can put words in an OG's mouth. Without
  coincurve nothing can be checked, and the worker does not start.
- Only top-level notes. NIP-10 replies (an "e" tag marked "root" or "reply", or an unmarked
  positional one) are dropped: out of their thread a reply is a fragment.
- The newest CACHE_SIZE notes by created_at. An older note never evicts a newer one.

Architecture:
- One thread per relay using websocket-client (synchronous, thread-safe)
- In-memory buffer of the newest notes (thread-lock protected)
- Relay health tracking: connected, latency, events/min, last event time
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from collections import deque
from datetime import datetime
from typing import Any, Dict, FrozenSet, List, Optional

try:
    from coincurve import PublicKeyXOnly  # BIP-340 Schnorr verification
except ImportError:  # checked in start_worker
    PublicKeyXOnly = None

logger = logging.getLogger(__name__)

# How old a note may be, in hours, for both the REQ sent to relays (SINCE_S) and the article
# source (article_automation._nostr_og_source passes it to get_nostr_topic). One value for both:
# a note the article source accepts must also be asked for.
# 72 h, not 24 h: the keyed OGs post a few top-level notes a week (8 in the 7 days to 2026-12-14,
# all by Lopp and Jeff Booth). At 24 h the relays sent 0 events at 09:17 ET on 2026-12-14, and at
# 72 h they sent 10.
NOSTR_OG_LOOKBACK_HOURS = 72

# ── Default relay list ─────────────────────────────────────────────────────
DEFAULT_RELAYS: List[Dict[str, Any]] = [
    {
        "url": "wss://relay.damus.io",
        "name": "Damus",
        "description": "Largest public relay — most coverage",
        "nips": ["NIP-01", "NIP-02", "NIP-04", "NIP-09", "NIP-11"],
    },
    {
        "url": "wss://nos.lol",
        "name": "nos.lol",
        "description": "Fast, well-maintained public relay",
        "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11"],
    },
    {
        "url": "wss://relay.nostr.band",
        "name": "Nostr Band",
        "description": "Aggregation + search relay",
        "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11", "NIP-50"],
    },
    {
        "url": "wss://relay.primal.net",
        "name": "Primal",
        "description": "High-performance Nostr relay by Primal",
        "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11"],
    },
]

SUB_ID = "pp_og_feed"
SINCE_S = NOSTR_OG_LOOKBACK_HOURS * 3600
REQ_LIMIT = 100
CACHE_SIZE = 50

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX128 = re.compile(r"[0-9a-f]{128}")

# ── In-memory state (thread-safe) ─────────────────────────────────────────
_lock = threading.Lock()
_events_cache: deque = deque(maxlen=CACHE_SIZE)  # newest notes; _record_event decides what leaves
_relay_status: Dict[str, Dict] = {}       # per-relay health

# Track events per minute per relay
_relay_event_times: Dict[str, deque] = {}  # relay_url → deque of timestamps

# Startup flag
_worker_started = False


def _now_ts() -> float:
    return time.time()


def _init_relay_status(url: str) -> None:
    with _lock:
        if url not in _relay_status:
            _relay_status[url] = {
                "url": url,
                "connected": False,
                "events_session": 0,
                "latency_ms": None,
                "last_event_at": None,
                "events_per_min": 0.0,
                "error": None,
            }
        if url not in _relay_event_times:
            _relay_event_times[url] = deque(maxlen=120)  # 2-minute window


def _og_authors() -> List[str]:
    """Hex pubkeys of the OG_ROSTER entries that have one.

    Imported here, not at module top: nostr_signal_service imports this module.
    """
    from services.nostr_signal_service import OG_ROSTER

    return sorted({
        og["pubkey"] for og in OG_ROSTER
        if isinstance(og.get("pubkey"), str) and _HEX64.fullmatch(og["pubkey"])
    })


def _build_req(authors: List[str], now: Optional[float] = None) -> str:
    """The one subscription: kind-1 notes by these authors from the last SINCE_S seconds."""
    since_ts = int(_now_ts() if now is None else now) - SINCE_S
    return json.dumps(["REQ", SUB_ID, {
        "kinds": [1],
        "authors": list(authors),
        "since": since_ts,
        "limit": REQ_LIMIT,
    }])


def _event_is_authentic(event: Dict) -> bool:
    """NIP-01: id is the sha256 of [0, pubkey, created_at, kind, tags, content] serialised
    without whitespace (UTF-8), and sig is the BIP-340 signature of id by pubkey."""
    if PublicKeyXOnly is None:
        return False
    try:
        pubkey, event_id, sig = event["pubkey"], event["id"], event["sig"]
        created_at, kind, tags, content = event["created_at"], event["kind"], event["tags"], event["content"]
        if not (isinstance(pubkey, str) and _HEX64.fullmatch(pubkey)
                and isinstance(event_id, str) and _HEX64.fullmatch(event_id)
                and isinstance(sig, str) and _HEX128.fullmatch(sig)):
            return False
        if type(created_at) is not int or type(kind) is not int:
            return False
        if not isinstance(tags, list) or not isinstance(content, str):
            return False
        serial = json.dumps([0, pubkey, created_at, kind, tags, content],
                            separators=(",", ":"), ensure_ascii=False)
        if hashlib.sha256(serial.encode("utf-8")).hexdigest() != event_id:
            return False
        return PublicKeyXOnly(bytes.fromhex(pubkey)).verify(bytes.fromhex(sig), bytes.fromhex(event_id))
    except Exception:
        return False


def _is_reply(event: Dict) -> bool:
    """NIP-10: an "e" tag marked "root" or "reply", or an unmarked (positional) one, makes a reply.
    Quotes ("q" tags) and "e" tags with any other marker do not."""
    for tag in event.get("tags") or []:
        if isinstance(tag, list) and len(tag) >= 2 and tag[0] == "e":
            marker = tag[3] if len(tag) >= 4 else ""
            if marker in ("", "root", "reply"):
                return True
    return False


def _record_event(relay_url: str, event: Dict) -> bool:
    """Add a checked note to the cache and update relay stats; True if it was added.

    When the cache is full the oldest note (by created_at) makes room, and a note no newer
    than every cached one is not added, so re-sent old notes never push out new ones.
    """
    now = _now_ts()
    with _lock:
        # Deduplicate by event id
        event_id = event.get("id", "")
        if any(e.get("id") == event_id for e in _events_cache):
            return False
        if len(_events_cache) >= CACHE_SIZE:
            oldest = min(_events_cache, key=lambda e: e.get("created_at", 0))
            if event.get("created_at", 0) <= oldest.get("created_at", 0):
                return False
            _events_cache.remove(oldest)

        # Enrich event
        event["_relay"] = relay_url
        event["_cached_at"] = now
        _events_cache.appendleft(event)

        # Update relay stats
        if relay_url in _relay_status:
            _relay_status[relay_url]["events_session"] += 1
            _relay_status[relay_url]["last_event_at"] = datetime.utcnow().isoformat()

        # Track event timestamps for events/min calculation
        if relay_url in _relay_event_times:
            _relay_event_times[relay_url].append(now)
    return True


def _accept_event(relay_url: str, event: Any, authors: FrozenSet[str]) -> bool:
    """Cache one relay EVENT payload if it is an authentic top-level kind-1 note by a roster author."""
    if not isinstance(event, dict) or event.get("kind") != 1:
        return False
    if event.get("pubkey") not in authors or _is_reply(event):
        return False
    if not _event_is_authentic(event):
        logger.warning("Nostr relay %s sent an event that fails its id/signature check: dropped", relay_url)
        return False
    return _record_event(relay_url, event)


def _calc_events_per_min(relay_url: str) -> float:
    """Sliding window events/minute for a relay."""
    cutoff = _now_ts() - 60.0
    with _lock:
        times = _relay_event_times.get(relay_url, deque())
        recent = sum(1 for t in times if t >= cutoff)
    return float(recent)


def _connect_relay(relay_url: str, authors: List[str]) -> None:
    """Maintain a persistent WebSocket connection to a single relay."""
    try:
        import websocket  # websocket-client
    except ImportError:
        logger.warning("websocket-client not installed — relay worker disabled")
        return

    _init_relay_status(relay_url)
    author_set = frozenset(authors)

    while True:
        connect_start = _now_ts()
        ws: Optional[websocket.WebSocket] = None
        try:
            ws = websocket.create_connection(
                relay_url,
                timeout=15,
                enable_multithread=True,
            )
            latency = round((_now_ts() - connect_start) * 1000, 1)

            with _lock:
                _relay_status[relay_url]["connected"] = True
                _relay_status[relay_url]["latency_ms"] = latency
                _relay_status[relay_url]["error"] = None

            logger.info("Nostr relay connected: %s (%.0fms)", relay_url, latency)

            # Subscribe: kind-1 notes by the OG roster's pubkeys, last SINCE_S seconds
            ws.send(_build_req(authors))

            # Read loop
            ws.sock.settimeout(30)
            while True:
                try:
                    raw = ws.recv()
                    if not raw:
                        break
                    msg = json.loads(raw)
                    if not isinstance(msg, list) or len(msg) < 2:
                        continue
                    msg_type = msg[0]
                    if msg_type == "EVENT" and len(msg) >= 3:
                        _accept_event(relay_url, msg[2], author_set)
                    elif msg_type == "EOSE":
                        logger.debug("Nostr EOSE from %s — caught up to now", relay_url)
                    elif msg_type == "NOTICE":
                        logger.debug("Nostr NOTICE from %s: %s", relay_url, msg[1])
                    elif msg_type == "CLOSED":
                        logger.warning("Nostr relay %s closed the subscription: %s",
                                       relay_url, msg[2] if len(msg) > 2 else "")

                except Exception as recv_err:
                    logger.debug("Nostr recv error from %s: %s", relay_url, recv_err)
                    break

        except Exception as conn_err:
            logger.warning("Nostr relay %s connection failed: %s", relay_url, conn_err)
            with _lock:
                _relay_status[relay_url]["connected"] = False
                _relay_status[relay_url]["error"] = str(conn_err)[:120]
        finally:
            if ws:
                try:
                    ws.close()
                except Exception:
                    pass
            with _lock:
                if relay_url in _relay_status:
                    _relay_status[relay_url]["connected"] = False

        # Reconnect backoff: 30s
        time.sleep(30)


def start_worker() -> None:
    """Launch one daemon thread per relay. Call once on startup.

    Starts nothing (and says why) when coincurve is missing or no roster entry has a pubkey.
    """
    global _worker_started
    if _worker_started:
        return
    if PublicKeyXOnly is None:
        logger.error("Nostr feed worker NOT started: coincurve is missing, so OG notes cannot be signature-checked")
        return
    try:
        authors = _og_authors()
    except Exception as e:
        logger.error("Nostr feed worker NOT started: OG roster unavailable: %s", e)
        return
    if not authors:
        logger.warning("Nostr feed worker NOT started: no OG_ROSTER entry has a hex pubkey")
        return
    _worker_started = True

    for relay in DEFAULT_RELAYS:
        url = relay["url"]
        t = threading.Thread(
            target=_connect_relay,
            args=(url, authors),
            daemon=True,
            name=f"nostr-relay-{url.split('//')[1].split('/')[0]}",
        )
        t.start()
        logger.info("Nostr relay worker started: %s (%d OG authors)", url, len(authors))


def get_cached_events(limit: int = 50) -> List[Dict]:
    """Return cached events sorted by created_at descending."""
    with _lock:
        events = list(_events_cache)

    # Sort by created_at desc (most recent first)
    events.sort(key=lambda e: e.get("created_at", 0), reverse=True)
    return events[:limit]


def get_relay_status() -> List[Dict]:
    """Return current relay health for all tracked relays."""
    result = []
    with _lock:
        statuses = dict(_relay_status)

    for relay in DEFAULT_RELAYS:
        url = relay["url"]
        status = statuses.get(url, {})
        epm = _calc_events_per_min(url)

        result.append({
            "url": url,
            "name": relay["name"],
            "description": relay["description"],
            "nips": relay["nips"],
            "connected": status.get("connected", False),
            "latency_ms": status.get("latency_ms"),
            "events_session": status.get("events_session", 0),
            "events_per_min": round(epm, 1),
            "last_event_at": status.get("last_event_at"),
            "error": status.get("error"),
        })

    return result


def get_stats() -> Dict:
    """Return aggregate stats across all relays."""
    with _lock:
        total_events = len(_events_cache)
        all_events = list(_events_cache)
        # under the lock: a relay thread starting up adds its key to _relay_status
        connected_count = sum(
            1 for s in _relay_status.values() if s.get("connected")
        )

    # Count unique pubkeys seen
    pubkeys = {e.get("pubkey", "") for e in all_events if e.get("pubkey")}

    # Count hashtags
    tag_counts: Dict[str, int] = {}
    for event in all_events:
        for tag in event.get("tags", []):
            if tag and tag[0] == "t" and len(tag) > 1:
                t_val = tag[1].lower()
                if t_val not in ("bitcoin", "btc"):  # the common tags say nothing
                    tag_counts[t_val] = tag_counts.get(t_val, 0) + 1

    top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]

    return {
        "events_cached": total_events,
        "relays_connected": connected_count,
        "relays_total": len(DEFAULT_RELAYS),
        "unique_pubkeys": len(pubkeys),
        "top_hashtags": [{"tag": t, "count": c} for t, c in top_tags],
        "worker_started": _worker_started,
    }
