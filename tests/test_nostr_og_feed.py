#!/usr/bin/env python3
"""Behavioural tests: NIP-05 resolver, OG feed worker, and the attribution chain
worker cache -> nostr_signal_service -> nostr_radar_bridge -> article source.

Offline: every socket that is not loopback is refused for the whole module.
Run: python3 -B -m pytest tests/test_nostr_og_feed.py -q
"""
import hashlib
import http.server
import json
import socket
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from coincurve import PrivateKey, PublicKeyXOnly

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import services.nostr_feed_worker as w  # noqa: E402
import services.nostr_nip05_resolver as r  # noqa: E402
import services.nostr_signal_service as sigsvc  # noqa: E402


# ── network guard: loopback only ───────────────────────────────────────────
class NetBlocked(BaseException):
    pass


_LOOPBACK = ("127.0.0.1", "::1", "localhost")
_saved = {}


def _host_of(address):
    return address[0] if isinstance(address, tuple) else address


def setUpModule():
    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex
    real_getaddrinfo = socket.getaddrinfo

    def connect(self, address):
        if _host_of(address) not in _LOOPBACK:
            raise NetBlocked(f"network blocked in tests: connect {address!r}")
        return real_connect(self, address)

    def connect_ex(self, address):
        if _host_of(address) not in _LOOPBACK:
            raise NetBlocked(f"network blocked in tests: connect_ex {address!r}")
        return real_connect_ex(self, address)

    def getaddrinfo(host, *a, **k):
        if host not in _LOOPBACK:
            raise NetBlocked(f"network blocked in tests: getaddrinfo {host!r}")
        return real_getaddrinfo(host, *a, **k)

    def loopback_only(name, real):
        def _f(*a, **k):
            target = a[0] if a else None
            if name == "getnameinfo" and isinstance(target, tuple):
                target = target[0]
            if target not in _LOOPBACK:
                raise NetBlocked(f"network blocked in tests: {name} {target!r}")
            return real(*a, **k)
        return _f

    patches = {(socket.socket, "connect"): connect, (socket.socket, "connect_ex"): connect_ex,
               (socket, "getaddrinfo"): getaddrinfo}
    for name in ("gethostbyname", "gethostbyname_ex", "gethostbyaddr", "getnameinfo"):
        patches[(socket, name)] = loopback_only(name, getattr(socket, name))
    for (obj, name), fn in patches.items():
        _saved[(obj, name)] = getattr(obj, name)
        setattr(obj, name, fn)


def tearDownModule():
    for (obj, name), fn in _saved.items():
        setattr(obj, name, fn)


# ── signed test events ─────────────────────────────────────────────────────
def keypair(seed: int):
    secret = hashlib.sha256(f"pp-test-key-{seed}".encode()).digest()
    return PrivateKey(secret), PublicKeyXOnly.from_secret(secret).format().hex()


def signed_note(priv, pubkey, content, tags=None, created_at=None, kind=1):
    ev = {"pubkey": pubkey, "created_at": int(time.time()) - 3600 if created_at is None else created_at,
          "kind": kind, "tags": tags or [], "content": content}
    serial = json.dumps([0, ev["pubkey"], ev["created_at"], ev["kind"], ev["tags"], ev["content"]],
                        separators=(",", ":"), ensure_ascii=False)
    ev["id"] = hashlib.sha256(serial.encode("utf-8")).hexdigest()
    ev["sig"] = priv.sign_schnorr(bytes.fromhex(ev["id"])).hex()
    return ev


def reset_worker():
    w._events_cache.clear()
    w._relay_status.clear()
    w._relay_event_times.clear()
    w._worker_started = False


OG_A_PRIV, OG_A = keypair(1)
OTHER_PRIV, OTHER = keypair(2)
NOTE_TEXT = "Bitcoin mempool fees fell below 2 sat/vB today, a rare window to consolidate UTXOs into cold storage."


# ── NIP-05 resolver ───────────────────────────────────────────────────────
class FakeResponse:
    def __init__(self, body: bytes):
        self.body = body

    def read(self, n=-1):
        return self.body if n is None or n < 0 else self.body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    def __init__(self, outcome):
        self.outcome, self.urls = outcome, []

    def open(self, req, timeout=None):
        url = req.full_url if hasattr(req, "full_url") else req
        self.urls.append(url)
        if isinstance(self.outcome, BaseException):
            raise self.outcome
        return FakeResponse(self.outcome)


def http_error(code):
    return urllib.error.HTTPError("https://example.com/.well-known/nostr.json", code, "x", {}, None)


class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = Path(self.tmp.name) / "nostr_nip05_cache.json"
        self.p_cache = mock.patch.object(r, "CACHE_PATH", self.cache)
        self.p_cache.start()

    def tearDown(self):
        self.p_cache.stop()
        self.tmp.cleanup()

    def resolve_with(self, outcome, ident="Bob@Example.com", **kw):
        opener = FakeOpener(outcome)
        with mock.patch.object(r, "_OPENER", opener):
            return r.resolve_nip05(ident, **kw), opener

    def recorded(self, key="bob@example.com"):
        return json.loads(self.cache.read_text())[key]

    def test_listed_name_resolves_by_the_nip05_url_and_is_recorded(self):
        pk, opener = self.resolve_with(json.dumps({"names": {"bob": OG_A}}).encode())
        self.assertEqual(pk, OG_A)
        self.assertEqual(opener.urls, ["https://example.com/.well-known/nostr.json?name=bob"])
        self.assertEqual(self.recorded()["status"], "ok")
        self.assertEqual(self.recorded()["pubkey"], OG_A)

    def test_fresh_answer_is_reused_without_a_request(self):
        self.resolve_with(json.dumps({"names": {"bob": OG_A}}).encode())
        pk, opener = self.resolve_with(http_error(500))
        self.assertEqual(pk, OG_A)
        self.assertEqual(opener.urls, [])

    def test_name_not_listed_and_404_are_absent(self):
        pk, _ = self.resolve_with(json.dumps({"names": {"alice": OG_A}}).encode())
        self.assertIsNone(pk)
        self.assertEqual(self.recorded()["status"], "absent")
        pk, _ = self.resolve_with(http_error(404), ident="carol@example.com")
        self.assertIsNone(pk)
        self.assertEqual(self.recorded("carol@example.com")["status"], "absent")

    def test_redirect_fails_the_lookup_and_keeps_the_last_answer_on_record(self):
        self.resolve_with(json.dumps({"names": {"bob": OG_A}}).encode())
        pk, _ = self.resolve_with(http_error(301), use_cache=False)
        self.assertIsNone(pk)
        entry = self.recorded()
        self.assertEqual(entry.get("last_error"), "error:redirect_301")
        self.assertEqual(entry.get("pubkey"), OG_A)

    def test_non_hex_and_uppercase_keys_are_refused(self):
        for value in ("npub1sg6plzptd64u62a878hep2kev88swjh3tw00gjsfl8f237lmu63q0uf63m", OG_A.upper(), OG_A[:-1]):
            pk, _ = self.resolve_with(json.dumps({"names": {"bob": value}}).encode(), use_cache=False)
            self.assertIsNone(pk, value)
            self.assertEqual(self.recorded()["status"], "error:not_hex")

    def test_unwritable_cache_does_not_lose_the_answer(self):
        with mock.patch.object(r, "_save_cache", side_effect=OSError("disk full")):
            try:
                pk, _ = self.resolve_with(json.dumps({"names": {"bob": OG_A}}).encode())
            except OSError as e:
                self.fail(f"resolve_nip05 raised instead of returning the answer: {e!r}")
        self.assertEqual(pk, OG_A)

    def test_malformed_identifier_makes_no_request(self):
        for ident in ("a@b@c", "bob", "bad name@example.com", "bob@localhost", None):
            pk, opener = self.resolve_with(json.dumps({"names": {"bob": OG_A}}).encode(), ident=ident)
            self.assertIsNone(pk)
            self.assertEqual(opener.urls, [], ident)

    def test_real_opener_never_follows_a_redirect(self):
        hits = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                hits.append(self.path)
                if self.path.startswith("/.well-known/"):
                    self.send_response(302)
                    self.send_header("Location", "/elsewhere")
                    self.end_headers()
                else:
                    body = json.dumps({"names": {"bob": OTHER}}).encode()
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

            def log_message(self, *a):
                pass

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{srv.server_address[1]}/.well-known/nostr.json?name=bob"
        try:
            # control: a default opener follows it, so the server can tell the difference
            urllib.request.build_opener().open(url, timeout=5).read()
            self.assertEqual(hits, ["/.well-known/nostr.json?name=bob", "/elsewhere"])
            hits.clear()
            with self.assertRaises(urllib.error.HTTPError) as cm:
                r._OPENER.open(url, timeout=5)
            self.assertEqual(cm.exception.code, 302)
            self.assertEqual(hits, ["/.well-known/nostr.json?name=bob"])
        finally:
            srv.shutdown()
            srv.server_close()


# ── feed worker ───────────────────────────────────────────────────────────
class FakeWS:
    def __init__(self, frames):
        self.frames, self.sent, self.closed = list(frames), [], False
        self.sock = types.SimpleNamespace(settimeout=lambda t: None)

    def send(self, s):
        self.sent.append(s)

    def recv(self):
        return self.frames.pop(0) if self.frames else ""

    def close(self):
        self.closed = True


class StopLoop(BaseException):
    pass


class WorkerTests(unittest.TestCase):
    def setUp(self):
        reset_worker()

    def tearDown(self):
        reset_worker()

    def test_authenticity_check_refuses_any_altered_field(self):
        ev = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT)
        self.assertTrue(w._event_is_authentic(ev))
        altered = [
            dict(ev, content=ev["content"] + "!"),                  # words changed by a relay
            dict(ev, pubkey=OTHER),                                  # claimed by another key
            dict(ev, sig=ev["sig"][:-2] + ("00" if ev["sig"][-2:] != "00" else "01")),
            dict(ev, created_at=str(ev["created_at"])),
            dict(ev, tags=[["t", "bitcoin"]]),
        ]
        forged = signed_note(OTHER_PRIV, OTHER, NOTE_TEXT)
        altered.append(dict(forged, pubkey=OG_A))                    # someone else's signature
        for bad in altered:
            self.assertFalse(w._event_is_authentic(bad), {k: bad[k] for k in ("pubkey", "created_at")})

    def test_only_authentic_top_level_notes_by_roster_authors_are_cached(self):
        authors = frozenset({OG_A})
        top = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT)
        quote = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT + " (quoted)", tags=[["q", "ab" * 32]])
        offered = {
            "top": top,
            "quote": quote,
            "reply_marked": signed_note(OG_A_PRIV, OG_A, "Agreed, this is the right call for sure.", tags=[["e", "cd" * 32, "", "root"]]),
            "reply_positional": signed_note(OG_A_PRIV, OG_A, "Agreed, this is the right call for sure!", tags=[["e", "cd" * 32]]),
            "not_roster": signed_note(OTHER_PRIV, OTHER, NOTE_TEXT),
            "forged": dict(signed_note(OG_A_PRIV, OG_A, NOTE_TEXT + " v2"), content="Sell everything now."),
            "kind_0": signed_note(OG_A_PRIV, OG_A, "{}", kind=0),
        }
        accepted = {name for name, ev in offered.items() if w._accept_event("wss://relay.test", ev, authors)}
        self.assertEqual(accepted, {"top", "quote"})
        self.assertEqual({e["id"] for e in w.get_cached_events()}, {top["id"], quote["id"]})

    def test_full_cache_keeps_the_newest_notes(self):
        for i in range(1, w.CACHE_SIZE + 1):
            self.assertTrue(w._record_event("wss://relay.test", {"id": f"n{i}", "created_at": 1000 + i}))
        self.assertFalse(w._record_event("wss://relay.test", {"id": "older", "created_at": 1000}))
        self.assertTrue(w._record_event("wss://relay.test", {"id": "newest", "created_at": 5000}))
        ids = {e["id"] for e in w.get_cached_events(limit=100)}
        self.assertEqual(len(ids), w.CACHE_SIZE)
        self.assertIn("newest", ids)
        self.assertNotIn("n1", ids)
        self.assertNotIn("older", ids)
        # an evicted note re-sent on a reconnect does not push a newer one out
        self.assertFalse(w._record_event("wss://relay.test", {"id": "n1", "created_at": 1001}))
        self.assertIn("n2", {e["id"] for e in w.get_cached_events(limit=100)})

    def test_relay_loop_subscribes_by_author_and_caches_only_the_valid_note(self):
        top = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT)
        reply = signed_note(OG_A_PRIV, OG_A, "Agreed, this is the right call for sure.", tags=[["e", "cd" * 32, "", "reply"]])
        stranger = signed_note(OTHER_PRIV, OTHER, NOTE_TEXT)
        frames = [json.dumps(["EVENT", w.SUB_ID, ev]) for ev in (top, reply, stranger)]
        frames += [json.dumps(["EOSE", w.SUB_ID]), json.dumps(["NOTICE", "hello"]), "not json"]
        ws = FakeWS(frames)
        fake_websocket = types.SimpleNamespace(create_connection=lambda *a, **k: ws, WebSocket=object)

        def stop(_s):
            raise StopLoop()

        with mock.patch.dict(sys.modules, {"websocket": fake_websocket}), \
                mock.patch.object(w, "time", types.SimpleNamespace(time=time.time, sleep=stop)):
            with self.assertRaises(StopLoop):
                w._connect_relay("wss://relay.test", [OG_A])

        self.assertEqual(len(ws.sent), 1)
        req = json.loads(ws.sent[0])
        self.assertEqual(req[0], "REQ")
        flt = req[2]
        self.assertEqual(flt["authors"], [OG_A])
        self.assertEqual(flt["kinds"], [1])
        self.assertNotIn("#t", flt)
        self.assertAlmostEqual(flt["since"], int(time.time()) - w.SINCE_S, delta=5)
        self.assertTrue(ws.closed)
        self.assertEqual([e["id"] for e in w.get_cached_events()], [top["id"]])
        self.assertEqual(w._relay_status["wss://relay.test"]["events_session"], 1)

    def test_get_stats_reads_relay_status_under_the_lock(self):
        held = []

        class Watched(dict):
            def values(inner):
                held.append(w._lock.locked())
                return super().values()

        with mock.patch.object(w, "_relay_status", Watched({"wss://relay.test": {"connected": True}})):
            stats = w.get_stats()
        self.assertEqual(stats["relays_connected"], 1)
        self.assertEqual(held, [True], "relay status was read without holding _lock")

    def test_roster_pubkeys_are_the_subscription_authors(self):
        stub = types.SimpleNamespace(OG_ROSTER=[
            {"id": "a", "pubkey": OG_A}, {"id": "b"}, {"id": "c", "pubkey": None},
            {"id": "d", "pubkey": OTHER.upper()}, {"id": "e", "pubkey": "npub1xyz"}, {"id": "f", "pubkey": OG_A},
        ])
        with mock.patch.dict(sys.modules, {"services.nostr_signal_service": stub}):
            self.assertEqual(w._og_authors(), [OG_A])

    def test_start_worker_starts_nothing_without_keys_or_signature_checks(self):
        started = []

        class T:
            def __init__(self, target=None, args=(), **k):
                self.args = args

            def start(self):
                started.append(self.args)

        with mock.patch.object(w.threading, "Thread", T):
            with mock.patch.object(w, "_og_authors", return_value=[]):
                w.start_worker()
            self.assertEqual(started, [])
            self.assertFalse(w._worker_started)
            with mock.patch.object(w, "PublicKeyXOnly", None), mock.patch.object(w, "_og_authors", return_value=[OG_A]):
                w.start_worker()
            self.assertEqual(started, [])
            self.assertFalse(w._worker_started)
            with mock.patch.object(w, "_og_authors", return_value=[OG_A]):
                w.start_worker()
            self.assertEqual(started, [(relay["url"], [OG_A]) for relay in w.DEFAULT_RELAYS])
            self.assertTrue(w._worker_started)


# ── attribution chain: cache -> signal -> bridge -> article source ─────────
class AttributionChainTests(unittest.TestCase):
    def setUp(self):
        reset_worker()
        self.tmp = tempfile.TemporaryDirectory()
        roster = [{"id": "og_a", "name": "Test OG A", "tier": 1, "nip05": "a@example.com",
                   "pubkey": OG_A, "specialty": []},
                  {"id": "og_nokey", "name": "Test OG NoKey", "tier": 1, "nip05": "n@example.com", "specialty": []}]
        self.patches = [mock.patch.object(sigsvc, "OG_ROSTER", roster),
                        mock.patch.object(sigsvc, "DB_PATH", Path(self.tmp.name) / "nostr_signal.db")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()
        reset_worker()

    def test_note_is_attributed_to_the_key_holder_and_cited_by_event_id(self):
        top = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT)
        stranger = signed_note(OTHER_PRIV, OTHER, NOTE_TEXT + " Also: hashrate is up.")
        self.assertTrue(w._record_event("wss://relay.test", top))
        self.assertTrue(w._record_event("wss://relay.test", stranger))

        by_id = {s["id"]: s for s in sigsvc.get_live_signals_from_feed_worker(limit=30)}
        self.assertEqual(by_id[top["id"]]["og_name"], "Test OG A")
        self.assertEqual(by_id[top["id"]]["classification"], "ALPHA")
        self.assertEqual(by_id[stranger["id"]]["og_name"], "anon")
        self.assertNotEqual(by_id[stranger["id"]]["classification"], "ALPHA")

        from services.article_automation import RealNewsArticleGenerator
        gen = object.__new__(RealNewsArticleGenerator)  # skip __init__: no OpenAI client, no DB
        gen.used_urls = set()
        source = gen._nostr_og_source()
        self.assertIsNotNone(source)
        self.assertEqual(source["source"], "Nostr OG: Test OG A")
        self.assertEqual(source["url"], f"https://primal.net/e/{top['id']}")
        gen.used_urls = {source["url"]}
        self.assertIsNone(gen._nostr_og_source())

    def test_note_inside_the_lookback_is_asked_for_and_used_and_one_past_it_is_neither(self):
        # One window for both ends: what the relays are asked for (the REQ's since) and what the
        # article source accepts. A worker window wider than the article's would fetch notes that
        # are never used; a narrower one would never fetch notes the article would use.
        from services.article_automation import RealNewsArticleGenerator
        now = int(time.time())
        lookback_s = w.NOSTR_OG_LOOKBACK_HOURS * 3600
        since = json.loads(w._build_req([OG_A], now=now))[2]["since"]
        gen = object.__new__(RealNewsArticleGenerator)  # skip __init__: no OpenAI client, no DB
        gen.used_urls = set()

        inside = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT, created_at=now - lookback_s + 3600)
        self.assertGreaterEqual(inside["created_at"], since)  # the relays are asked for it
        self.assertTrue(w._record_event("wss://relay.test", inside))
        source = gen._nostr_og_source()
        self.assertIsNotNone(source)
        self.assertEqual(source["url"], f"https://primal.net/e/{inside['id']}")

        reset_worker()
        past = signed_note(OG_A_PRIV, OG_A, NOTE_TEXT, created_at=now - lookback_s - 3600)
        self.assertLess(past["created_at"], since)  # not asked for
        self.assertTrue(w._record_event("wss://relay.test", past))  # and not used, even if a relay sends it
        self.assertIsNone(gen._nostr_og_source())


if __name__ == "__main__":
    unittest.main()
