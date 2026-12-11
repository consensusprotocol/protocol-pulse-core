#!/usr/bin/env python3
"""LINE-UPS ONLY FROM THE BANK, FREE (the execution owner's order of 11 Dec 2026 03:00 ET, item 2): every play order of
a banked opener and two banked supports on three channels and three videos, with 36.7 s (the owner's ruling B) to 49.6 s
of clips (a closing line of 8 words still lands the 70 s top), each clip still inside the window at the render's clock
by --render-by-h from now. The editor chooses ONE point among them; this lists, it never chooses.
  python3 -B m1/tools/bank_lineups.py [--bank docs/m1/bank/BANK.json] [--render-by-h 2.0] [--opener ID] [--top 40]"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from itertools import permutations

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
LO_S, HI_S = 36.7, 49.6


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", default=os.path.join(REPO, "docs", "m1", "bank", "BANK.json"))
    ap.add_argument("--render-by-h", type=float, default=2.0)
    ap.add_argument("--opener", default=None)
    ap.add_argument("--top", type=int, default=40)
    a = ap.parse_args(argv)
    banked = json.load(open(a.bank)).get("banked") or {}
    by = datetime.now(timezone.utc) + timedelta(hours=a.render_by_h)
    live = {k: v for k, v in banked.items()
            if v.get("expires_at") and datetime.fromisoformat(v["expires_at"]) > by}
    gone = sorted(set(banked) - set(live))
    openers = [k for k, v in live.items() if "hook" in v["roles"] and (not a.opener or k.startswith(a.opener))]
    supports = [k for k, v in live.items() if "clip" in v["roles"]]
    out = []
    for o in openers:
        for s1, s2 in permutations(supports, 2):
            ids = (o, s1, s2)
            if len({live[x]["channel"] for x in ids}) < 3 or len({live[x]["video"] for x in ids}) < 3:
                continue
            secs = round(sum(float(live[x]["seconds"]) for x in ids), 2)
            if LO_S <= secs <= HI_S:
                out.append((secs, ids))
    print(f"bank: {len(banked)} banked, {len(live)} still in the window at the render by +{a.render_by_h:g} h "
          f"({len(openers)} openers, {len(supports)} supports); left out as expiring: {[g[:8] for g in gone]}")
    print(f"{len(out)} play orders of 3 channels, {LO_S}-{HI_S} s:")
    for secs, ids in sorted(out, key=lambda x: -x[0])[:a.top]:
        print(f"  {secs:5.2f} s  " + "  ->  ".join(f"{live[x]['channel']} {x[:8]} ({live[x]['seconds']} s)" for x in ids))
    print("\nthe banked clips' words:")
    for k, v in sorted(live.items(), key=lambda kv: ("hook" not in kv[1]["roles"], kv[1]["channel"])):
        print(f"  {'/'.join(v['roles']):9} {v['channel'][:20]:20} {k[:8]} {v['seconds']:5} s, expires "
              f"{v['expires_at'][:16]}: {str(v.get('words'))[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
