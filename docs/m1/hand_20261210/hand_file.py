#!/usr/bin/env python3
"""The hand route's line-up file from one pool snapshot (free): the named cuts as one hand story's playable records, in
the format m1/write_manifest.py reads (cuts_of: stories[story].playable), at the snapshot's own clock, so every age and
second in the manifest is read from the data at that clock, never typed. Refuses a cut the snapshot does not hold, or
one whose free rules refuse it in the role it is named for (an opener's hook_why, a supporting clip's clip_why).
  python3 -B hand_file.py POOL.json OUT_LINEUPS.json OUT_SPECS.json STORY_ID "HEADLINE" --open ID ... --play ID ..."""
import argparse
import json
import sys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pool")
    ap.add_argument("out_lineups")
    ap.add_argument("out_specs")
    ap.add_argument("story")
    ap.add_argument("headline")
    ap.add_argument("--open", nargs="+", default=[], help="cuts named as openers (their hook_why must be empty)")
    ap.add_argument("--play", nargs="+", default=[], help="cuts named as supporting clips (their clip_why must be empty)")
    ap.add_argument("--window-h", type=float, default=48.0)
    a = ap.parse_args(argv)
    j = json.load(open(a.pool))
    by = {c["id"]: c for c in j["cuts"]}
    bad, recs, specs = [], {}, {}
    for role, ids in (("hook", a.open), ("clip", a.play)):
        for i in ids:
            c = by.get(i)
            if c is None:
                bad.append(f"{i}: not in the snapshot")
                continue
            why = c["hook_why"] if role == "hook" else c["clip_why"]
            if why:
                bad.append(f"{i} ({role}): {why}")
                continue
            if c["age_h"] is None or float(c["age_h"]) > a.window_h:
                bad.append(f"{i}: {c['age_h']} h old at the snapshot, over {a.window_h:g} h")
                continue
            spec = dict(c.get("spec") or {"moment_id": c["id"], "text": c["text"]})
            recs[i] = {"id": c["id"], "source": c.get("source") or c["id"], "channel": c["channel"],
                       "video": c["video"], "start": c["start"], "end": c["end"], "age_h": c["age_h"], "s": c["s"],
                       "text": c["text"], "spec": spec}
            specs[i] = spec
    if bad:
        print("REFUSED:\n  " + "\n  ".join(bad))
        return 2
    out = {"clock": j["clock"], "window_h": a.window_h, "tail_s": 14.3,
           "stories": {a.story: {"headline": a.headline, "playable": list(recs.values()),
                                 "note": "THE HAND ROUTE (10 Dec 2026): the session's hand choice across the whole "
                                         "pool; the cuts' own stories: see the manifest's why"}},
           "lineups": []}
    json.dump(out, open(a.out_lineups, "w"), indent=1, ensure_ascii=False)
    json.dump(specs, open(a.out_specs, "w"), indent=1, ensure_ascii=False)
    print(f"{len(recs)} cuts at the snapshot's clock {j['clock']}: " +
          ", ".join(f"{i[:8]} {r['channel']} {r['s']} s {r['age_h']} h" for i, r in recs.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
