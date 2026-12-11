#!/usr/bin/env python3
"""STEP A ON AN OPENER, ASKED FIRST (paid, about a cent a cut): step A's first family asked fresh (an empty cache) on each
named cut alone, exactly as the seal asks an opener (m1/seal_manifest.ask_clip: package.prescreen), then the owner's
ruling A applied (m1/owner_rulings.opener_by_ruling_a). For the hand route's choice before a seal; the seal asks again.
Paid on the day's one ledger in the build stage's environment (the caller sets the cap).
  python3 -B m1/tools/step_a_opener.py SPECS.json OUT.json ID [ID ...]   (8-character prefixes are enough)"""
import json
import os
import sys
import tempfile
import time
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "select_by_id"),
                os.path.join(REPO, "tests", "moments"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]
os.chdir(REPO)
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402
import package as PK  # noqa: E402
import package_pin as PPN  # noqa: E402
import proof_ledger as PLD  # noqa: E402
import proof_saved_runs as PS  # noqa: E402
import spend_ceiling as SC  # noqa: E402
import context_integrity as CI  # noqa: E402
from m1 import owner_rulings as OR  # noqa: E402
from m1 import seal_manifest as SM  # noqa: E402



def main():
    specs, out_path = json.load(open(sys.argv[1])), sys.argv[2]
    TABLE = {i + 1: next(k for k in specs if k.startswith(x)) for i, x in enumerate(sys.argv[3:])}
    now = datetime.now(timezone.utc)
    w = PPN.window_h()
    ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
    rows, _ = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=w,
                      expiry_h=w if w != PPN.WINDOW_H else None)
    wp, wpr = LB.word_pass_index(LB.WORD_PASS)
    moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                          ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                          word_pass_refused=wpr.get("refused") or [])
    by = {m["moment_id"]: m for m in moments}
    router = PLD.build_router("heimdall_first", None, None)
    router.deadline_at = time.time() + 1800
    L = SC.ledger_path()
    d0 = SC.read(L)
    print(f"ruling {OR.RULING_A_ID}; ledger {L}: spent ${SC.spent(d0):.6f}, stop {d0.get('stop')}; window {w:g} h",
          flush=True)
    cache = os.path.join(tempfile.mkdtemp(prefix="step_a_opener_"), "STEP_A_CACHE.json")   # empty: every answer new
    out = []
    for n, cid in sorted(TABLE.items()):
        m = SM.resolve(specs[cid], by, sources, ctx) if cid in specs else f"{cid}: no spec on record"
        if not isinstance(m, dict):
            print(f"#{n} {cid[:8]}: NOT RESOLVED: {m}", flush=True)
            out.append({"n": n, "cut": cid, "error": str(m)})
            continue
        s0 = SC.spent(SC.read(L))
        a_by, fails, _, _ = PK.prescreen(router, [m], sources, ctx, {"anthropic"}, {"claude"}, store=None,
                                         log=lambda *_: None, cache=cache, kind="step_a_first",
                                         **PK.first_bounds(router))
        a, f = a_by.get(m["moment_id"]), fails.get(m["moment_id"])
        got = OR.opener_by_ruling_a(m, a) if (isinstance(a, dict) and f) else None
        decision = ("PASS (plain)" if a is not None and not f else
                    "PASS BY RULING A" if got else
                    "NO ANSWER" if a is None or PK.is_held(f) else "REFUSED")
        outs = [r.get("word") for r in (a or {}).get("referents") or [] if CI.referent_outside(r)]
        ocs = [c.get("text") for c in (a or {}).get("conditions") or [] if c.get("inside") is not True]
        cost = round(SC.spent(SC.read(L)) - s0, 6)
        rec = {"n": n, "cut": cid, "text": m.get("text"), "channel": m.get("channel_name"), "fails": f,
               "decision": decision, "why": got[0] if got else None, "outside_referents": outs,
               "outside_conditions": ocs, "verdict": a, "usd": cost}
        out.append(rec)
        print(f"#{n:2d} {cid[:8]} {m.get('channel_name')}: {decision}; view {(a or {}).get('view')}; codes {f}; "
              f"outside {outs} {ocs}; proposition {str((a or {}).get('proposition'))[:160]!r}; "
              f"${cost:.4f}", flush=True)
        json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False, default=str)
    d1 = SC.read(L)
    print(f"ledger after: spent ${SC.spent(d1):.6f} (these asks ${SC.spent(d1) - SC.spent(d0):.6f})", flush=True)
    json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
