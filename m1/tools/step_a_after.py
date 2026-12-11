#!/usr/bin/env python3
"""STEP A ON THE LINE-UP, BOTH FAMILIES (the execution owner's order of 11 Dec 2026 03:00 ET, item 2: "pay only
the pair-dependent checks: step A after the predecessor for each join"; build 207 showed the second family is one of
them: seal_step_a), asked EXACTLY as the seal asks it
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


def second_raw(cache_path, a_first, mid):
    """The second family's own verdict on this clip as second_screen recorded it in the step-A cache (the verdict off
    the first verdict's back-end), or None: seal_manifest.Run.second_raw on this tool's cache."""
    try:
        with open(cache_path) as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        return None
    first = (a_first.get(mid) or {}).get("backend")
    for key, by_backend in d.items():
        if str(key).split(":")[0] == mid and isinstance(by_backend, dict):
            for backend, v in by_backend.items():
                if backend != first and isinstance(v, dict):
                    return dict(v, backend=v.get("backend") or backend)
    return None


def decision(a, f):
    return "PASS" if a is not None and not f else "NO ANSWER" if a is None or PK.is_held(f) else "REFUSED"


def seal_step_a(router, heard, sources, ctx, cache_path, log=lambda *_: None):
    """STEP A ON THE LINE-UP AS THE SEAL ASKS IT, BOTH FAMILIES (BUILD 207, 11 Dec 05:40 ET: the seal reused every
    answer paid before it, then refused clip 2 at "step A, second family", which this tool had not asked):
    1. the FIRST family on each clip (seal_manifest.Run.ask_clip): the opener alone, under the owner's ruling A
       (seal_manifest.opener_ruling_a); each support after the clip before it, as heard (asks);
    2. only when every clip passed the first: the SECOND family on the whole line-up in ONE batch
       (Run.lineup_checks: package.second_screen(..., batch=len(line-up))), then the owner's two rulings exactly
       where the seal applies them (seal_manifest.conditional_by_ruling on a lone NOT_OWN_SINCERE;
       seal_manifest.opener_ruling_a on the opener when every code is the ruling's).
    -> {"first": [row per clip], "second": [row per clip] or None (not asked), "decision": PASS | REFUSED | NO ANSWER}."""
    lineup = [heard[0]] + asks(heard)
    a_first, first = {}, []
    for i, m in enumerate(lineup):
        mid = m["moment_id"]
        a_by, fails, _, _ = PK.prescreen(router, [m], sources, ctx, {EDITOR[0]}, {EDITOR[1]}, store=None, log=log,
                                         cache=cache_path, kind="step_a_first", **PK.first_bounds(router))
        a, f, ruled = a_by.get(mid), fails.get(mid), None
        if i == 0 and a is not None:
            a, f, ruled = SM.opener_ruling_a(m, a, f)
        if a is not None and list(f or []) == ["RETRACTION"]:   # the execution owner's narrow ruling on 63d4eb7f,
            got = SM.owner_rulings().by_ruling_63d4(m, a)         # as the seal's ask_clip applies it (any role)
            if got:
                ruled, (a, f) = {"why": got[0], "ruling": SM.owner_rulings().RULING_63D4_ID}, (got[1], [])
        first.append({"cut": mid, "after": (m.get("preceding") or {}).get("of"), "decision": decision(a, f),
                      "fails": f, "ruled": ruled, "backend": (a or {}).get("backend"),
                      "proposition": (a or {}).get("proposition")})
        if a is not None and not f:
            a_first[mid] = a
    if len(a_first) < len(lineup):                     # the seal replaces the clip before any second family
        worst = "REFUSED" if any(r["decision"] == "REFUSED" for r in first) else "NO ANSWER"
        return {"first": first, "second": None, "decision": worst}
    two, f2 = PK.second_screen(router, {m["moment_id"]: m for m in lineup}, a_first, sources, ctx, log=log,
                               cache=cache_path, batch=len(lineup))
    ruled2 = {}
    for m in lineup:                                   # THE OWNER'S RULING (2 Dec 18:25 ET), as the seal applies it
        mid = m["moment_id"]
        if mid in two or list(f2.get(mid) or []) != ["NOT_OWN_SINCERE"]:
            continue
        second = second_raw(cache_path, a_first, mid)
        why = SM.conditional_by_ruling(m, a_first.get(mid), second)
        if why:
            two[mid] = [a_first[mid], dict(second, owner_ruling=why)]
            ruled2[mid] = {"why": why, "refused_by": f2.pop(mid)}
    for m in lineup:                                   # THE EXECUTION OWNER'S NARROW RULING ON 63d4eb7f, as the seal
        mid = m["moment_id"]                           # applies it in the second family
        if mid in two or list(f2.get(mid) or []) != ["RETRACTION"] or not isinstance(a_first.get(mid), dict):
            continue
        got = SM.owner_rulings().by_ruling_63d4(m, second_raw(cache_path, a_first, mid))
        if got:
            two[mid] = [a_first[mid], got[1]]
            ruled2[mid] = {"why": got[0], "ruling": SM.owner_rulings().RULING_63D4_ID, "refused_by": f2.pop(mid)}
    mid0 = lineup[0]["moment_id"]                      # THE OWNER'S RULING A on the opener, as the seal applies it
    if mid0 not in two and f2.get(mid0) and not set(f2[mid0]) - SM.owner_rulings().CODES:
        second = second_raw(cache_path, a_first, mid0)
        second2, _f, ruled = SM.opener_ruling_a(lineup[0], second, list(f2[mid0]))
        if ruled and isinstance(a_first.get(mid0), dict):
            two[mid0] = [a_first[mid0], second2]
            ruled2[mid0] = dict(ruled, refused_by=f2.pop(mid0))
    rows = []
    for m in lineup:
        mid = m["moment_id"]
        got = two.get(mid)
        rows.append({"cut": mid, "decision": "PASS" if got else ("NO ANSWER" if PK.is_held(f2.get(mid)) else "REFUSED"),
                     "fails": f2.get(mid), "ruled": ruled2.get(mid),
                     "backend": (got[1] or {}).get("backend") if got else None})
    bad = [r["decision"] for r in rows if r["decision"] != "PASS"]
    return {"first": first, "second": rows,
            "decision": "PASS" if not bad else "REFUSED" if "REFUSED" in bad else "NO ANSWER"}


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
        s0 = SC.spent(SC.read(L))
        cache_path = f"{os.path.splitext(a.out)[0]}.step_a_cache.{len(out)}.json"    # this line-up's own (no other
        r = seal_step_a(router, heard, sources, ctx, cache_path)                       # context answers for it)
        cost = round(SC.spent(SC.read(L)) - s0, 6)
        out.append(dict(r, lineup=lu, usd=cost,
                        after_words={m["moment_id"]: m["preceding"].get("text") for m in asks(heard)}))
        for row in r["first"]:
            print(f"{lu}: first family  {str(row['after'] or '(alone)')[:8]:8} -> {row['cut'][:8]}: {row['decision']}; "
                  f"codes {row['fails']}{'; by ' + str(row['ruled'].get('why'))[:70] if row['ruled'] else ''}; "
                  f"{str(row['proposition'])[:120]!r}",
                  flush=True)
        for row in r["second"] or []:
            print(f"{lu}: second family {row['cut'][:8]}: {row['decision']}; codes {row['fails']}"
                  f"{'; by ruling ' + str(row['ruled'].get('why'))[:80] if row['ruled'] else ''}; {row['backend']}",
                  flush=True)
        print(f"{lu}: STEP A, BOTH FAMILIES AS THE SEAL ASKS THEM: {r['decision']}"
              f"{'' if r['second'] is not None else ' (the second family not asked: the first refused)'}; "
              f"${cost:.4f}", flush=True)
        json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    d1 = SC.read(L)
    print(f"ledger after: spent ${SC.spent(d1):.6f} (these asks ${SC.spent(d1) - SC.spent(d0):.6f})", flush=True)
    json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
