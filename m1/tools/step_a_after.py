#!/usr/bin/env python3
"""STEP A ON A SUPPORT AFTER ITS PREDECESSOR (the execution owner's order of 11 Dec 2026 03:00 ET, item 2: "pay only the
pair-dependent checks: step A after the predecessor for each join"): step A's first family on each named support with
the clip before it as its preceding words, exactly as the seal asks a supporting clip (m1/seal_manifest.ask_clip:
package.prescreen with m["preceding"] = seal_manifest.preceding(prev); the editor the hand route's), so the seal's
identical ask is served from the router's record unpaid. Paid on the day's one ledger in the build stage's
environment (the caller sets the cap). Cuts by BANK.json's specs (8-character prefixes are enough).
  python3 -B m1/tools/step_a_after.py OUT.json PREV:CUT [PREV:CUT ...] [--bank docs/m1/bank/BANK.json]"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]
os.chdir(REPO)
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402
import package as PK  # noqa: E402
import package_pin as PPN  # noqa: E402
import proof_ledger as PLD  # noqa: E402
import proof_saved_runs as PS  # noqa: E402
import spend_ceiling as SC  # noqa: E402
from m1 import seal_manifest as SM  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("pairs", nargs="+")
    ap.add_argument("--bank", default=os.path.join(REPO, "docs", "m1", "bank", "BANK.json"))
    a = ap.parse_args(argv)
    bank = json.load(open(a.bank)).get("banked") or {}
    spec = lambda x: next(v["spec"] for k, v in bank.items() if k.startswith(x))        # noqa: E731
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
    print(f"ledger {L}: spent ${SC.spent(d0):.6f}, stop {d0.get('stop')}; window {w:g} h", flush=True)
    out = []
    for pair in a.pairs:
        p_id, c_id = pair.split(":")
        prev, m = SM.resolve(spec(p_id), by, sources, ctx), SM.resolve(spec(c_id), by, sources, ctx)
        if not isinstance(prev, dict) or not isinstance(m, dict):
            out.append({"pair": pair, "error": str(prev if not isinstance(prev, dict) else m)})
            print(f"{pair}: NOT RESOLVED: {out[-1]['error']}", flush=True)
            continue
        m = dict(m, preceding=SM.preceding(prev))
        s0 = SC.spent(SC.read(L))
        a_by, fails, _, _ = PK.prescreen(router, [m], sources, ctx, {SM_EDITOR[0]}, {SM_EDITOR[1]}, store=None,
                                         log=lambda *_: None, cache=None, kind="step_a_first",
                                         **PK.first_bounds(router))
        v, f = a_by.get(m["moment_id"]), fails.get(m["moment_id"])
        decision = "PASS" if v is not None and not f else "NO ANSWER" if v is None or PK.is_held(f) else "REFUSED"
        cost = round(SC.spent(SC.read(L)) - s0, 6)
        out.append({"pair": pair, "prev": prev["moment_id"], "cut": m["moment_id"], "channel": m.get("channel_name"),
                    "after_channel": prev.get("channel_name"), "decision": decision, "fails": f,
                    "rule": SM.step_a_rule(m), "backend": (v or {}).get("backend"), "verdict": v, "usd": cost})
        print(f"{pair} {prev.get('channel_name')} -> {m.get('channel_name')}: {decision}; codes {f}; "
              f"proposition {str((v or {}).get('proposition'))[:160]!r}; ${cost:.4f}", flush=True)
        json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    d1 = SC.read(L)
    print(f"ledger after: spent ${SC.spent(d1):.6f} (these asks ${SC.spent(d1) - SC.spent(d0):.6f})", flush=True)
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    return 0


SM_EDITOR = ("anthropic", "claude")          # the hand route's editor (every verdict avoids it), as the manifests name it

if __name__ == "__main__":
    sys.exit(main())
