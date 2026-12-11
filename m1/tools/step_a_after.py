#!/usr/bin/env python3
"""STEP A ON EACH SUPPORT AFTER ITS PREDECESSOR (the execution owner's order of 11 Dec 2026 03:00 ET, item 2: "pay only
the pair-dependent checks: step A after the predecessor for each join"), asked EXACTLY as the seal asks it
(m1/seal_manifest.Run, the line-up's round): each clip on the words the render's lock adopted for it (package.heard,
ruling 163 (2): under its id + HEARD, on the audio's words), then each supporting clip with the clip before it, as
heard, as its preceding words (seal_manifest.preceding), through package.prescreen's first family with the hand route's
editor (the manifests' anthropic/claude), so the seal's identical ask is served from the router's record unpaid. The
lock answers are READ from file (pipeline/lock_precheck.answer: PP_LOCK_PRECHECK_RESULTS, the run's), never asked: a
clip with no pass or adoption on file in its line-up role is reported and nothing of that line-up is asked. Paid on
the day's one ledger in the build stage's environment (the caller sets the cap). Cuts from BANK.json's banked specs
(8-character prefixes are enough).
  python3 -B m1/tools/step_a_after.py OUT.json OPENER,SUPPORT,SUPPORT [...] [--bank docs/m1/bank/BANK.json]"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]
from m1 import seal_manifest as SM  # noqa: E402

PK = SM.PK
EDITOR = ("anthropic", "claude")       # the hand route's editor (every verdict avoids it), as the manifests name it


def heard_lineup(ms, answer=None):
    """The line-up as the seal's round sees it after the render's lock -> (moments, None) or (None, why not):
    each segment's answer read in its line-up role (the first the hook's), decided as the seal decides it
    (lock_precheck.decide), and an adopted clip replaced by package.heard's (its words, its own id). Any segment
    without a pass or an adoption on file stops the line-up (the seal would ask the lock or advance it)."""
    import lock_precheck as LP
    answer = answer or LP.answer
    rows = [dict(s, **LP.decide(s, answer(s))) for s in LP.segments_of(ms)]
    bad = [f"{m['moment_id'][:8]} ({s['role']}): {r['verdict']}: {r.get('why')}"
           for m, s, r in zip(ms, LP.segments_of(ms), rows) if r["verdict"] not in ("pass", "adopt")]
    if bad:
        return None, "no lock pass or adoption on file: " + "; ".join(bad)
    out = []
    for m, r in zip(ms, rows):
        cm = PK.heard(m, r) if r["verdict"] == "adopt" else None
        out.append(cm if cm is not None else m)
    return out, None


def asks(heard):
    """Each supporting clip with the clip before it (as heard) as its preceding words, as the seal asks it."""
    return [dict(m, preceding=SM.preceding(heard[i - 1])) for i, m in enumerate(heard) if i > 0]


def main(argv=None):
    import eligibility as E
    import ledger_build as LB
    import package_pin as PPN
    import proof_ledger as PLD
    import proof_saved_runs as PS
    import spend_ceiling as SC
    os.chdir(REPO)
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("lineups", nargs="+", help="OPENER,SUPPORT,SUPPORT (banked cut ids or their prefixes)")
    ap.add_argument("--bank", default=os.path.join(REPO, "docs", "m1", "bank", "BANK.json"))
    a = ap.parse_args(argv)
    bank = json.load(open(a.bank)).get("banked") or {}

    def spec(x):
        hits = [k for k in bank if k.startswith(x)]
        if len(hits) != 1:
            raise SystemExit(f"REFUSED: {x} names {len(hits)} banked cuts (one is needed; never an unbanked clip)")
        return bank[hits[0]]["spec"]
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
    for lu in a.lineups:
        ids = lu.split(",")
        ms = [SM.resolve(spec(x), by, sources, ctx) for x in ids]
        bad = [f"{x}: {m}" for x, m in zip(ids, ms) if not isinstance(m, dict)]
        if bad:
            out.append({"lineup": lu, "decision": "NOT RESOLVED", "error": bad})
            print(f"{lu}: NOT RESOLVED: {bad}", flush=True)
            continue
        heard, why = heard_lineup(ms)
        if heard is None:
            out.append({"lineup": lu, "decision": "NOT ASKED", "error": why})
            print(f"{lu}: NOT ASKED: {why}", flush=True)
            continue
        for m in asks(heard):
            s0 = SC.spent(SC.read(L))
            a_by, fails, _, _ = PK.prescreen(router, [m], sources, ctx, {EDITOR[0]}, {EDITOR[1]}, store=None,
                                             log=lambda *_: None, cache=None, kind="step_a_first",
                                             **PK.first_bounds(router))
            v, f = a_by.get(m["moment_id"]), fails.get(m["moment_id"])
            decision = "PASS" if v is not None and not f else "NO ANSWER" if v is None or PK.is_held(f) else "REFUSED"
            cost = round(SC.spent(SC.read(L)) - s0, 6)
            ch = (sources.get(m.get("source_key")) or None)
            out.append({"lineup": lu, "after": m["preceding"].get("of"), "cut": m["moment_id"],
                        "heard": bool(m.get("heard")), "after_words": m["preceding"].get("text"),
                        "channel": getattr(ch, "channel_name", None), "decision": decision, "fails": f,
                        "rule": SM.step_a_rule(m), "backend": (v or {}).get("backend"), "verdict": v, "usd": cost})
            print(f"{lu}: {m['preceding'].get('of', '')[:8]} -> {m['moment_id'][:8]}{' (heard)' if m.get('heard') else ''}"
                  f": {decision}; codes {f}; proposition {str((v or {}).get('proposition'))[:160]!r}; ${cost:.4f}",
                  flush=True)
            json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    d1 = SC.read(L)
    print(f"ledger after: spent ${SC.spent(d1):.6f} (these asks ${SC.spent(d1) - SC.spent(d0):.6f})", flush=True)
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
