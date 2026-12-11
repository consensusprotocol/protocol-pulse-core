#!/usr/bin/env python3
"""FREE: the cuts of a new pool read (pool_now.py's output) that come from moments NOT in a base read and pass the free
filters as an OPENER, each with its channel's 9:16 crop record (every visual verdict on that channel's cuts in the
new read's evidence) and its words; then a SPECS file for hooks_first.py (the paid hook bar, step (1) of the order of
11 Dec 01:05 ET). Sentence parts of one moment are listed together, the whole moment first.
  python3 -B fresh_openers.py NEW_POOL.json BASE_POOL.json OUT_SPECS.json [MAX_S=20]"""
import json
import sys
from collections import defaultdict

new, base, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
max_s = float(sys.argv[4]) if len(sys.argv) > 4 else 20.0
mom = lambda c: (c.get("spec") or {}).get("moment_id") or c["id"]          # noqa: E731
old = {mom(c) for c in base["cuts"]}
crop = defaultdict(lambda: [0, 0])                     # channel -> [passed, refused] visual verdicts on record
for c in new["cuts"]:
    for v in (c.get("evidence") or {}).get("visual") or []:
        crop[c["channel"]][0 if v.get("verdict") == "PASS" else 1] += 1
fresh = [c for c in new["cuts"] if mom(c) not in old]
ops = [c for c in fresh if not c["hook_why"] and 4.0 <= float(c["s"] or 0) <= max_s]
print(f"new read {new['clock'][:16]}Z: {new['moments']} moments; {len({mom(c) for c in fresh})} new moments, "
      f"{len(fresh)} new cuts, {len(ops)} free to open ({len({mom(c) for c in ops})} moments)")
by = defaultdict(list)
for c in ops:
    by[mom(c)].append(c)
specs = {}
for m_, cs in sorted(by.items(), key=lambda kv: min(x["age_h"] for x in kv[1])):
    cs.sort(key=lambda x: -float(x["s"]))
    ch = cs[0]["channel"]
    p, r = crop[ch]
    print(f"\n{ch} (crop on record: {p} passed, {r} refused) video {cs[0]['video']} {cs[0]['age_h']} h:")
    for c in cs:
        print(f"   {c['id'][:8]} {c['s']:5} s  {c['text'][:200]}")
        specs[c["id"]] = c.get("spec") or {"moment_id": c["id"], "text": c["text"]}
json.dump(specs, open(out, "w"), indent=1, ensure_ascii=False)
print(f"\n{len(specs)} specs -> {out}")
