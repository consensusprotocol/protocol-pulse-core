#!/usr/bin/env python3
"""Live dry run of the Nostr OG article-source path from a code tree: real relays, no LLM call, no DB
write in the tree.  worker -> get_feed -> bridge -> RealNewsArticleGenerator._nostr_og_source.

usage: python3 -B dry_run_window.py <code_tree> <wait_seconds> <window_hours>

The production window is 24 h (worker SINCE_S and _nostr_og_source's hours=24). With window_hours > 24
both are widened IN THIS PROCESS ONLY, to show the same path on the newest real notes when none is
younger than 24 h. Prints identifiers, ages and the first 160 characters of the chosen note.
"""
import logging
import sys
import time
from pathlib import Path

TREE, WAIT, HOURS = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
sys.path.insert(0, TREE)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", stream=sys.stdout)

import services.nostr_feed_worker as w  # noqa: E402
import services.nostr_signal_service as sigsvc  # noqa: E402
import services.article_automation as aa  # noqa: E402
import services.nostr_radar_bridge as bridge  # noqa: E402

for mod in (w, sigsvc, aa, bridge):
    assert mod.__file__.startswith(TREE), mod.__file__
sigsvc.DB_PATH = Path(__file__).resolve().parent / "dry_run_nostr_signal.db"

if HOURS != 24:
    w.SINCE_S = HOURS * 3600
    aa.get_nostr_topic = lambda min_score=40.0, hours=24: bridge.get_article_priority_topic(min_score=min_score, hours=HOURS)
print(f"WINDOW {HOURS} h (production: 24 h); worker SINCE_S={w.SINCE_S}")

w.start_worker()
time.sleep(WAIT)
print("STATS", {k: v for k, v in w.get_stats().items() if k != "top_hashtags"})
for s in w.get_relay_status():
    print("RELAY", s["url"], "connected=", s["connected"], "events_session=", s["events_session"], "error=", s["error"])

cached = w.get_cached_events()
roster = {og["pubkey"]: og for og in sigsvc.OG_ROSTER if og.get("pubkey")}
now = time.time()
print(f"CACHED {len(cached)} notes; authors: {sorted({roster[e['pubkey']]['id'] for e in cached})}; "
      f"replies: {sum(1 for e in cached if w._is_reply(e))}; all authentic: {all(w._event_is_authentic(e) for e in cached)}")
for e in cached:
    print(f"  NOTE {roster[e['pubkey']]['id']:10s} age_h={(now - e['created_at']) / 3600:6.1f} id={e['id'][:16]}... via {e['_relay']}")

gen = object.__new__(aa.RealNewsArticleGenerator)  # no __init__: no OpenAI client, no app DB
gen.used_urls = set()
source = gen._nostr_og_source()
print("SOURCE", {k: source[k] for k in ("source", "url", "tier", "score")} if source else None)
if source:
    eid = source["url"].rsplit("/", 1)[1]
    ev = next(e for e in cached if e["id"] == eid)
    og = roster[ev["pubkey"]]
    print(f"EVENT pubkey_is_roster_key_of={og['id']} ({og['name']}) kind={ev['kind']} reply={w._is_reply(ev)} "
          f"age_h={(now - ev['created_at']) / 3600:.1f} authentic={w._event_is_authentic(ev)}")
    print("TEXT", repr(ev["content"][:160]))
