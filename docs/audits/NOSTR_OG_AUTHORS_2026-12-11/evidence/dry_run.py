#!/usr/bin/env python3
"""Live dry run of the article source path from a code tree, with no LLM call and no DB write
in the tree: worker (real relays) -> get_feed -> bridge -> RealNewsArticleGenerator._nostr_og_source.

usage: python3 -B dry_run.py <code_tree> <wait_seconds>
"""
import logging
import sys
import time
from pathlib import Path

TREE, WAIT = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, TREE)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", stream=sys.stdout)

import services.nostr_feed_worker as w  # noqa: E402
import services.nostr_signal_service as sigsvc  # noqa: E402

sigsvc.DB_PATH = Path("/tmp/claude-1000/s/706884811730/scratchpad/dry_run_nostr_signal.db")
assert w.__file__.startswith(TREE) and sigsvc.__file__.startswith(TREE), (w.__file__, sigsvc.__file__)

w.start_worker()
time.sleep(WAIT)
print("STATS", w.get_stats())
for s in w.get_relay_status():
    print("RELAY", s["url"], "connected=", s["connected"], "events_session=", s["events_session"], "error=", s["error"])

cached = w.get_cached_events()
roster = {og["pubkey"]: og for og in sigsvc.OG_ROSTER if og.get("pubkey")}
print(f"CACHED {len(cached)} notes; authors: {sorted({roster[e['pubkey']]['id'] for e in cached})}; "
      f"replies: {sum(1 for e in cached if w._is_reply(e))}; all authentic: {all(w._event_is_authentic(e) for e in cached)}")

from services.article_automation import RealNewsArticleGenerator  # noqa: E402

gen = object.__new__(RealNewsArticleGenerator)  # no __init__: no OpenAI client, no app DB
gen.used_urls = set()
source = gen._nostr_og_source()
print("SOURCE", {k: source[k] for k in ("source", "url", "tier", "score")} if source else None)
if source:
    eid = source["url"].rsplit("/", 1)[1]
    ev = next(e for e in cached if e["id"] == eid)
    og = roster[ev["pubkey"]]
    print(f"EVENT id={eid} pubkey_is_roster_key_of={og['id']} ({og['name']}) kind={ev['kind']} reply={w._is_reply(ev)} "
          f"age_h={(time.time() - ev['created_at']) / 3600:.1f} authentic={w._event_is_authentic(ev)}")
    print("TEXT", repr(ev["content"][:160]))
