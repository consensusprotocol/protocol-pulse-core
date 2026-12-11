#!/usr/bin/env python3
"""What the evening's pool snapshot holds that the 10:55 ET one did not (free): every new moment's cuts on the night's
topic (quantum / freezing coins), with their free rules in both roles, age, seconds and stories; then the picks and
alternates of tonight's drafts as the new snapshot reads them (still there, still free in their role, age).
  python3 -B new_since.py OLD_POOL.json NEW_POOL.json MAIN_DRAFT.json RESERVE_DRAFT.json"""
import json
import re
import sys

OLD, NEW, MAIN, RES = sys.argv[1:5]
TOPIC = re.compile(r"quantum|qubit|cubit|freez|frozen|satoshi.?s coins|post.?quantum|bip.?360|bip.?361|ecdsa|"
                   r"elliptic|shor|signature scheme|lost coins|sunset", re.I)
o = json.load(open(OLD))
n = json.load(open(NEW))
old_m = {(c.get("spec") or {}).get("moment_id") or c["id"] for c in o["cuts"]}
print(f"old clock {o['clock']}: {o['moments']} moments, {len(o['cuts'])} cuts")
print(f"new clock {n['clock']}: {n['moments']} moments, {len(n['cuts'])} cuts")
new_cuts = [c for c in n["cuts"] if ((c.get("spec") or {}).get("moment_id") or c["id"]) not in old_m]
new_m = {(c.get("spec") or {}).get("moment_id") or c["id"] for c in new_cuts}
print(f"NEW MOMENTS: {len(new_m)} ({len(new_cuts)} cuts); on the topic:")
seen = set()
for c in sorted(new_cuts, key=lambda c: (c["channel"], c["video"], str((c.get("spec") or {}).get("k")))):
    if not TOPIC.search(c["text"] or ""):
        continue
    mid = (c.get("spec") or {}).get("moment_id") or c["id"]
    tag = "" if mid in seen else " [new moment]"
    seen.add(mid)
    print(f"  {c['id'][:8]} m{mid[:8]} {c['channel']} k={(c.get('spec') or {}).get('k')} {c['s']} s age {c['age_h']} h"
          f" open:{'ok' if not c['hook_why'] else 'no'} play:{'ok' if not c['clip_why'] else 'no'}"
          f" stories:{[s['headline'][:40] for s in c['stories']][:2]}{tag}")
    print(f"      {c['text'][:400]}")
    if c["hook_why"]:
        print(f"      hook_why: {str(c['hook_why'])[:160]}")
    if c["clip_why"]:
        print(f"      clip_why: {str(c['clip_why'])[:160]}")
by = {c["id"]: c for c in n["cuts"]}
for name, path in (("MAIN", MAIN), ("RESERVE", RES)):
    d = json.load(open(path))
    print(f"\n{name} ({path}) at the new clock:")
    for i, s in enumerate(d["slots"]):
        for role, cid in [("pick", s["pick"])] + [("alt", a) for a in s["alternates"]]:
            c = by.get(cid)
            need = "hook" if i == 0 else "clip"
            if c is None:
                print(f"  slot {i} {role} {cid[:8]}: NOT IN THE NEW SNAPSHOT")
                continue
            why = c["hook_why"] if need == "hook" else c["clip_why"]
            print(f"  slot {i} {role} {cid[:8]} {c['channel']} {c['s']} s age {c['age_h']} h {need}:"
                  f" {'free' if not why else 'REFUSED ' + str(why)[:140]}"
                  f" evidence:{json.dumps(c.get('evidence') or {})[:160]}")
