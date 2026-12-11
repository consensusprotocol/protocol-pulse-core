#!/usr/bin/env python3
"""THE BANK's candidates, FREE (the execution owner's order of 11 Dec 2026 03:00 ET, item 1), from a pool read
(docs/m1/hand_20261210/pool_now.py) -> CANDS.json for m1/tools/bank.py, in asking order.
- SKIPPED: the channels whose 9:16 crop failed (the order's list); every cut already in BANK.json (banked or refused);
  a cut with a refusal on record that no ruling since has changed (the lock, CUTTABLE, the out edge, the exclusion, the
  visual's ruling 93; for the opener role also the hook bar and step A judged alone under the owner's ruling A); a cut
  the free rules refuse in both roles; a cut too old to reach a render (older than --max-age-h now).
- ROLES: an opener when free to open and 4-20 s; a support when free to support and at least --min-support-s.
- ORDER (--order crop, the default): channels with a clean ruling-93 record first (crops passed on record, none
  refused), then channels with no crop record, then the rest; within each, the cuts with the most recorded passes
  first (their answers are served unpaid), then the newest.
- ORDER (--order fresh, THE BANKER's: the execution owner's order of 11 Dec 2026 12:55 ET, R1: "newest first, stories
  first, best evidence first"): a cut some story holds first (the episode builds its line-ups from stories only), then
  a channel without a crop refusal on record, then (when --stock-channels names the channels the bank already holds
  and the stock lacks channels) a channel the bank does not hold yet, then the newest, then the most recorded passes.
- SPREAD: at most --per-channel cuts a channel, --per-video a video, one a moment in each role; --openers openers,
  --supports supports; at most --max in all (0: no limit). Every cut already "expired" in BANK.json is known too.
  python3 -B m1/tools/bank_select.py POOL.json OUT.json [--bank docs/m1/bank/BANK.json] [--order fresh --max 8]"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CROP_FAILED = ("bitcoin magazine", "coindesk", "bloomberg", "yahoo finance", "what bitcoin did", "scott melker")
RULING_A_AT = "20261211T055500Z"         # the owner's ruling A (11 Dec 2026 00:55 ET): opener step-A refusals before it
#   are asked again (episode._scoped); a record folder's stamp at or after it stands


def skipped_channel(ch):
    return any(str(ch or "").lower().startswith(x) for x in CROP_FAILED)


def _ts(at):
    from datetime import datetime
    try:
        return datetime.fromisoformat(str(at).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def fresh_key(c, crop_group, passes, stock_channels=None):
    """THE BANKER's order (R1, 12:55 ET): in a story first, then no crop refusal on record, then (stock_channels given:
    the stock lacks channels) a channel the bank does not hold, then the newest, then the most recorded passes."""
    return (0 if c.get("stories") else 1, 1 if crop_group == 2 else 0,
            1 if stock_channels is not None and c.get("channel") in stock_channels else 0,
            -_ts(c.get("published_at")), -passes)


def stamp(at):
    return str(at or "").split("_", 1)[-1]


def refusals(ev):
    """A cut's evidence -> (refused in every role: why or None, refused as an opener: why or None)."""
    every = opener = None
    for check, rows in (ev or {}).items():
        for r in rows or []:
            if r.get("verdict") != "FAIL":
                continue
            if check in ("lock", "cuttable", "out_edge", "exclusion", "visual"):
                every = every or f"{check} at {r.get('at')}: {str(r.get('why') or '')[:100]}"
            elif check == "hook":
                opener = opener or f"the hook bar at {r.get('at')}"
            elif check == "step_a" and not r.get("after") and stamp(r.get("at")) >= RULING_A_AT:
                opener = opener or f"step A alone at {r.get('at')}"
    return every, opener


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pool")
    ap.add_argument("out")
    ap.add_argument("--bank", default=os.path.join(REPO, "docs", "m1", "bank", "BANK.json"))
    ap.add_argument("--openers", type=int, default=12)
    ap.add_argument("--supports", type=int, default=30)
    ap.add_argument("--per-channel", type=int, default=6)
    ap.add_argument("--per-video", type=int, default=3)
    ap.add_argument("--min-support-s", type=float, default=11.0)
    ap.add_argument("--max-age-h", type=float, default=64.0)
    ap.add_argument("--order", choices=("crop", "fresh"), default="crop")
    ap.add_argument("--max", type=int, default=0, help="at most this many candidates in all (0: no limit)")
    ap.add_argument("--stock-channels", default=None, help="fresh: the channels the bank holds, comma-separated, when "
                    "the stock lacks channels (a channel it does not hold goes first)")
    a = ap.parse_args(argv)
    pool = json.load(open(a.pool))
    try:
        b = json.load(open(a.bank))
        known = set(b.get("banked") or {}) | set(b.get("refused") or {}) | set(b.get("expired") or {})
    except (OSError, ValueError):
        known = set()
    crop = defaultdict(lambda: [0, 0])
    for c in pool["cuts"]:
        for v in (c.get("evidence") or {}).get("visual") or []:
            crop[c["channel"]][0 if v.get("verdict") == "PASS" else 1] += 1

    def group(ch):
        p, r = crop.get(ch, (0, 0))
        return 0 if p and not r else 1 if not p and not r else 2
    why_out = Counter()
    picks = []
    for c in pool["cuts"]:
        s, age = float(c.get("s") or 0), float(c.get("age_h") or 1e9)
        if skipped_channel(c.get("channel")):
            why_out["a channel whose crop failed"] += 1
            continue
        if c["id"] in known:
            why_out["already in the bank"] += 1
            continue
        if age > a.max_age_h:
            why_out[f"older than {a.max_age_h:g} h"] += 1
            continue
        every, opener_no = refusals(c.get("evidence"))
        if every:
            why_out["a refusal on record"] += 1
            continue
        roles = []
        if not c.get("hook_why") and 4.0 <= s <= 20.0 and not opener_no:
            roles.append("hook")
        if not c.get("clip_why") and s >= a.min_support_s:
            roles.append("clip")
        if not roles:
            why_out["no role (free rules, length or a recorded opener refusal)"] += 1
            continue
        passes = sum(1 for rows in (c.get("evidence") or {}).values() for r in rows or [] if r.get("verdict") == "PASS")
        picks.append((group(c["channel"]), -passes, age, c, roles))
    if a.order == "fresh":
        held = None if a.stock_channels is None else {x.strip() for x in a.stock_channels.split(",") if x.strip()}
        picks.sort(key=lambda x: fresh_key(x[3], x[0], -x[1], held))
    else:
        picks.sort(key=lambda x: (x[0], x[1], x[2]))
    per_ch, per_vid, per_mom = Counter(), Counter(), set()
    n_open = n_sup = 0
    out = []
    for g, negp, age, c, roles in picks:
        if a.max and len(out) >= a.max:
            break
        mom = (c.get("spec") or {}).get("moment_id") or c["id"]
        if per_ch[c["channel"]] >= a.per_channel or per_vid[c["video"]] >= a.per_video:
            continue
        want = [r for r in roles if (r == "hook" and n_open < a.openers) or (r == "clip" and n_sup < a.supports)]
        want = [r for r in want if (mom, r) not in per_mom]
        if not want:
            continue
        n_open += "hook" in want
        n_sup += "clip" in want
        per_ch[c["channel"]] += 1
        per_vid[c["video"]] += 1
        per_mom.update((mom, r) for r in want)
        out.append({"id": c["id"], "spec": c.get("spec") or {"moment_id": c["id"], "text": c["text"]},
                    "channel": c["channel"], "video": c["video"], "published_at": c.get("published_at"),
                    "age_h": c.get("age_h"), "s": c.get("s"), "roles": want, "crop_group": g,
                    "recorded_passes": -negp, "text": c["text"], "stories": [x.get("story") for x in
                                                                               c.get("stories") or []]})
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False)
    print(f"pool {pool.get('clock', '')[:16]}Z: {len(pool['cuts'])} cuts; left out: {dict(why_out)}")
    print(f"{len(out)} candidates ({n_open} as openers, {n_sup} as supports) on {len(per_ch)} channels -> {a.out}")
    for x in out:
        print(f"  {'/'.join(x['roles']):10} {x['channel'][:22]:22} {x['id'][:8]} {x['s']:5} s {x['age_h']:5} h "
              f"passes {x['recorded_passes']} crop {x['crop_group']}: {x['text'][:90]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
