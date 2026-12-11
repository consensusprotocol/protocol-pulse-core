#!/usr/bin/env python3
"""THE PROOF OF THE OWNER'S RULING A (the execution owner's order of 11 Dec 2026 01:05 ET): step A asked AGAIN, fresh (an
empty cache: no recorded answer reused), on the 13 openers of docs/m1/WHY_NO_VIDEO_2026-12-10.md's table, each alone as
the seal asks an opener (m1/seal_manifest.ask_clip: package.prescreen, step A's first family), then the ruling applied
(m1/owner_rulings.opener_by_ruling_a). Paid on the day's one ledger in the build stage's environment (the caller sets the
cap: at most $0.30 of the day's room). Its specs: the records' own (SPECS.json, cut id -> spec).
  python3 -B m1/tools/ruling_a_proof.py SPECS.json OUT.json"""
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

# the table's numbers (WHY_NO_VIDEO, "Step A judged alone: the 13 openers it refused since 9 Dec 00:00 ET")
TABLE = {1: "348248330c20750f189a", 2: "c9581ed03c09f1a9a718", 3: "0a6fbfcc7b01c783c69f", 4: "5716f33cb0dd41ea3c5c",
         5: "2ffac6dd1f9de1dd381f", 6: "96f29542cb159be4254e", 7: "5613a5677fd8dd69573f", 8: "2c5c3b2bcdb09d8fcf22",
         9: "4e280eac43f4c90b5ae8", 10: "6a6998c39ab66ff67646", 11: "d271376d7411093c9a4c", 12: "365a954321672117a850",
         13: "2ad871589a4c8177ff26"}
MUST_PASS, MUST_REFUSE = {13}, {1, 2, 4, 5, 6, 8, 10, 11}


def main():
    specs, out_path = json.load(open(sys.argv[1])), sys.argv[2]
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
    cache = os.path.join(tempfile.mkdtemp(prefix="ruling_a_proof_"), "STEP_A_CACHE.json")   # empty: every answer new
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
        need = "must pass" if n in MUST_PASS else "must stay refused" if n in MUST_REFUSE else "as it falls"
        print(f"#{n:2d} {cid[:8]} {m.get('channel_name')}: {decision} ({need}); codes {f}; outside {outs} {ocs}; "
              f"${cost:.4f}", flush=True)
        json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False, default=str)
    d1 = SC.read(L)
    ok_pass = all(x.get("decision") in ("PASS BY RULING A", "PASS (plain)") for x in out if x["n"] in MUST_PASS)
    ok_ref = [x["n"] for x in out if x["n"] in MUST_REFUSE and x.get("decision") != "REFUSED"]
    print(f"ledger after: spent ${SC.spent(d1):.6f} (this proof ${SC.spent(d1) - SC.spent(d0):.6f}); "
          f"#13 passes: {ok_pass}; must-refuse cases not refused: {ok_ref or 'none'}", flush=True)
    json.dump(out, open(out_path, "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
