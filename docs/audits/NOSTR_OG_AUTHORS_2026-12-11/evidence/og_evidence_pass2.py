#!/usr/bin/env python3
"""Second evidence pass: more relays, the identifiers the profiles themselves claim, and a 7-day
note-frequency measurement (to size the worker's `since` window).

usage: python3 -B og_evidence_pass2.py <worktree> <evidence.json> <out.json>
"""
import json
import sys
import time

import websocket

WT, EVID, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, WT)
sys.path.insert(0, "/tmp/claude-1000/s/706884811730/scratchpad")
from services.nostr_nip05_resolver import resolve_nip05  # noqa: E402

# reuse the checked helpers from pass 1 without running its main body
src = open("/tmp/claude-1000/s/706884811730/scratchpad/resolve_og_pubkeys.py").read()
helpers = src.split("# ---- 1. NIP-05 forward lookups")[0].split("WT, OUT = sys.argv[1], sys.argv[2]")[1]
helpers = helpers.split("from services.nostr_signal_service import OG_ROSTER")[1]
ns = {"json": json, "time": time, "websocket": websocket, "hashlib": __import__("hashlib"),
      "PublicKeyXOnly": __import__("coincurve").PublicKeyXOnly, "sys": sys}
exec(helpers, ns)
query, is_reply = ns["query"], ns["is_reply"]

ev = json.load(open(EVID))
rows = [r for r in ev["rows"] if r["pubkey"]]
keys = sorted({r["pubkey"] for r in rows})
NOW = int(time.time())

print("== identifiers the profiles claim (forward lookup now)")
claimed = {}
for r in rows:
    c = r.get("kind0_nip05") or ""
    if c and c != r["nip05"].lower():
        pk = resolve_nip05(c, use_cache=False)
        claimed[r["id"]] = {"claimed": c, "resolves_to": pk, "same_key": pk == r["pubkey"]}
        print(f"  {r['id']:11s} profile claims {c!r:26s} -> {pk}  same_key={pk == r['pubkey']}")

print("== relays")
RELAYS = ["wss://relay.damus.io", "wss://nos.lol", "wss://purplepag.es", "wss://relay.snort.social", "wss://relay.primal.net"]
filters = [{"kinds": [0], "authors": keys, "limit": 500},
           {"kinds": [3], "authors": keys, "limit": 500},
           {"kinds": [1], "authors": keys, "since": NOW - 7 * 86400, "limit": 2000}]
events, per_relay = {}, {}
for relay in RELAYS:
    got, bad, complete = query(relay, filters, wait_s=40)
    per_relay[relay] = {"valid": len(got), "invalid": bad, "all_eose": complete}
    print(f"  {relay}: {len(got)} valid, {bad} invalid, all EOSE={complete}")
    events.update(got)

def newest(kind, pk):
    c = [e for e in events.values() if e["kind"] == kind and e["pubkey"] == pk]
    return max(c, key=lambda e: e["created_at"]) if c else None

print("== per key: newest kind-0 across relays, followers among the 7, note frequency")
follows = {pk: {t[1] for t in ((newest(3, pk) or {}).get("tags") or []) if isinstance(t, list) and len(t) >= 2 and t[0] == "p"} for pk in keys}
res = {"claimed": claimed, "per_relay": per_relay, "keys": {}}
for r in rows:
    pk = r["pubkey"]
    k0 = newest(0, pk)
    meta = {}
    try:
        meta = json.loads(k0["content"]) if k0 else {}
    except Exception:
        pass
    notes = [e for e in events.values() if e["kind"] == 1 and e["pubkey"] == pk]
    top = [e for e in notes if not is_reply(e)]
    ages_h = sorted(round((NOW - e["created_at"]) / 3600, 1) for e in top)
    fb = sorted(o["id"] for o in rows if o["pubkey"] != pk and pk in follows.get(o["pubkey"], set()))
    res["keys"][r["id"]] = {"kind0_nip05": str(meta.get("nip05") or ""), "kind0_name": str(meta.get("display_name") or meta.get("name") or ""),
                            "followed_by": fb, "notes_7d": len(notes), "top_level_7d": len(top), "top_level_ages_h": ages_h[:15]}
    print(f"  {r['id']:11s} k0.nip05={str(meta.get('nip05') or '')!r:28s} k0.name={str(meta.get('display_name') or meta.get('name') or '')[:20]!r:22s} "
          f"followed_by={fb}  notes7d={len(notes)} top7d={len(top)} newest_top_h={ages_h[:6]}")
all_notes = [e for e in events.values() if e["kind"] == 1]
print(f"== 7d kind-1: {len(all_notes)} notes, {sum(1 for e in all_notes if is_reply(e))} replies, "
      f"{sum(1 for e in all_notes if not is_reply(e))} top-level")
json.dump(res, open(OUT, "w"), indent=2)
print("wrote", OUT)
