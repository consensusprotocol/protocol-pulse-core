#!/usr/bin/env python3
"""Free: each named cut as the pool read holds it (channel, video, seconds, age, its free rules in both roles) and a
compact summary of every recorded verdict on the exact cut (check -> PASS/FAIL counts, with the role or predecessor
where the record names one).   python3 -B evid.py POOL.json ID8 [ID8 ...]   (8-char prefixes are enough)"""
import json
import sys
from collections import Counter

pool = json.load(open(sys.argv[1]))
print(f"pool clock {pool['clock']}, window {pool['window_h']} h, margin {pool['margin_h']} h")
cuts = pool["cuts"]
for want in sys.argv[2:]:
    hits = [c for c in cuts if c["id"].startswith(want)]
    if not hits:
        print(f"{want}: NOT IN THE POOL")
        continue
    for c in hits:
        print(f"{c['id'][:8]} {c['channel']} {c['video']} {c['s']} s age {c['age_h']} h "
              f"open:{'free' if not c['hook_why'] else 'NO ' + str(c['hook_why'])[:90]} "
              f"play:{'free' if not c['clip_why'] else 'NO ' + str(c['clip_why'])[:90]} ts:{c.get('time_sensitive')}")
        print(f"    \"{c['text'][:300]}\"")
        ev = c.get("evidence") or {}
        for k, vs in ev.items():
            cnt = Counter()
            for v in vs if isinstance(vs, list) else [vs]:
                if not isinstance(v, dict):
                    cnt[str(v)[:40]] += 1
                    continue
                role = v.get("role") or ("after " + str(v.get("after"))[:8] if v.get("after") else "")
                cnt[f"{v.get('verdict')}{(' ' + role) if role else ''}"
                    f"{(' ' + str(v.get('why') or v.get('classes') or '')[:60]) if v.get('verdict') not in ('PASS', True) else ''}"] += 1
            print(f"    {k}: " + "; ".join(f"{n}x {s}" for s, n in cnt.most_common(6)))
