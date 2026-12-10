#!/usr/bin/env python3
"""m1/tools/fair_replay.py: THE FAIR REPLAY (the execution owner, 9 Dec 2026 22:50 ET, E: "Separate exploration from
scored replay ... freeze every chooser input at decision time ... keep production's limits ... never substitute a
stand-in chooser silently, never turn an infrastructure outcome or a missing file into a refusal; count real choices,
stand-ins and unknowns separately. Then run BASELINE (the mode as of ff8e400b) and CANDIDATE (after A-D) on the same
time-frozen windows with the network blocked").

A SCORED replay of what each mode hands its chooser, free and offline (no model, no socket, no file written outside
--out). Two steps, so each mode runs on its OWN code:
  shortlists --code-root ROOT --spec SPEC --out FILE
      run under one tree (the baseline's worktree at ff8e400b, or the candidate's): for every window of SPEC, its
      recorded enumeration (m1/lineups.py's own JSON, never rebuilt here; a window the episode never reached is
      UNKNOWN, never empty), the episode's refusals as that tree reads them, FROZEN at the window's decision clock (the
      enumeration's own clock: a seal or screen folder clocked later is never read), and that tree's
      editor.ranked_candidates: the short list its chooser (the baseline's editor; the candidate's screen, then its
      editor) is handed, with production's caps (PER_STORY, MAX_STORIES; nothing patched).
  score --baseline FILE --candidate FILE --out DIR [--anchor NAME=OPENER,SUPPORT,SUPPORT]
      every short-listed line-up LABELLED from every recorded paid answer (labels may be recorded later: they score a
      frozen list, never choose it): per cut and check, in its role and after its actual predecessor (the scope of
      A.2): COMPLETE (every check on record and passed), PARTIAL (none refused, some unknown: the unknowns counted by
      check), REFUSED (a check refused it in that role). Per window: the short list's size; whether it preserves at
      least one complete, coherent line-up; the line-ups recovered (in the candidate's list, not the baseline's) and
      lost; unknowns by cause; the seconds each list took. The chooser itself is not replayed: the candidate's editor
      is asked a new question (the survivors only) with no recorded answer, so its choice is UNKNOWN here, never a
      stand-in.
SPEC (JSON): [{"name", "lineups" | "baseline_lineups" + "candidate_lineups" (paths), "known_from" (the recorded
enumeration a rebuilt one is kept drift-free against), "note"}]."""
import argparse
import glob
import json
import os
import sys
import time
from collections import Counter


def frozen_refusals(EP, clock):
    """The episode's recorded refusals as the running tree reads them, from folders clocked BEFORE `clock` only."""
    from datetime import datetime
    cut = datetime.fromisoformat(str(clock).replace("Z", "+00:00"))
    out = []
    for d in sorted(glob.glob(os.path.join(EP.SEAL_ROOT, "seal_*")) + glob.glob(os.path.join(EP.SEAL_ROOT, "screen_*"))):
        try:
            with open(os.path.join(d, "M1_RECORD.json")) as f:
                now = json.load(f).get("now")
            t = datetime.fromisoformat(str(now).replace("Z", "+00:00"))
        except (OSError, ValueError, TypeError):
            continue
        if t < datetime.fromisoformat(EP.RULES_SINCE) or t >= cut:
            continue
        out += EP.refusals_of(d)
    return out


POOL_COUNTS = ("moments_in_pool", "cuts", "can_open", "can_play")


def drift_free(lu, rec):
    """A window's enumeration rebuilt at its frozen clock, kept to what the decision could have seen (the execution
    owner, 9 Dec 2026 23:30 ET: "rebuild each window's enumeration at its frozen clock"; the ledger's adapter selects
    rows by their own time, so a rebuild can hold moments ingested later): a story whose pool counts (moments, cuts,
    openers, playable clips) equal the recorded enumeration's keeps every rebuilt line-up; a story that drifted keeps
    only the line-ups whose cuts all appear in the recorded enumeration; a story the record never had is dropped.
    A CROSS-STORY line-up (Job 2; m1/lineups.py's group marked "cross", which a record made before it never has) is kept
    when the decision could have seen each of its cuts (seen_cut): one the record holds, one of a story that did not
    drift, or one of a moment no story holds that was mined at or before the window's clock; the group's record keeps
    its seen playable cuts and its seen openers' related ones -> (the kept enumeration, {kept, dropped, drifted
    stories, cross kept and dropped})."""
    known = {c["id"] for x in rec["lineups"] for c in x["clips"]} | \
        {c["id"] for st in (rec.get("stories") or {}).values() for c in st.get("playable") or []}
    rs = rec.get("stories") or {}
    same = {sid for sid, st in (lu.get("stories") or {}).items() if sid in rs and
            all(st.get(k) == rs[sid].get(k) for k in POOL_COUNTS)}
    cross = {sid for sid, st in (lu.get("stories") or {}).items() if isinstance(st, dict) and st.get("cross")}
    seen = lambda c: seen_cut(c, known, same, lu.get("clock"))   # noqa: E731
    kept, dropped, xk, xd = [], 0, 0, 0
    for x in lu["lineups"]:
        if x["story"] in cross:
            ok = all(seen(c) for c in x["clips"])
            xk, xd = xk + ok, xd + (not ok)
        else:
            ok = x["story"] in same or (x["story"] in rs and all(c["id"] in known for c in x["clips"]))
        if ok:
            kept.append(x)
        else:
            dropped += 1
    stories = {k: v for k, v in (lu.get("stories") or {}).items() if k in rs}
    for k in cross:
        st = lu["stories"][k]
        play = [c for c in st.get("playable") or [] if seen(c)]
        ok_ids = {c["id"] for c in play}
        ops = {c["id"] for x in kept if x["story"] == k for c in x["clips"][:1]}
        stories[k] = dict(st, playable=play, related={o: {y: v for y, v in r.items() if y in ok_ids}
                                                      for o, r in (st.get("related") or {}).items() if o in ops})
    out = dict(lu, lineups=kept, stories=stories)
    return out, {"kept": len(kept), "dropped": dropped,
                 "drifted_stories": sorted(k for k in (lu.get("stories") or {}) if k not in same and k not in cross),
                 "cross_kept": xk, "cross_dropped": xd}


def seen_cut(c, known, same, clock):
    """Job 2: could the decision at `clock` have seen this cross-story line-up's cut? One the recorded enumeration holds;
    one of a moment a story holds whose pool counts did not drift; one of a moment no story holds (c["stories"] empty:
    the record lists no such cut) mined at or before the clock (c["mined_at"], the miner's own record)."""
    from datetime import datetime
    if c["id"] in known or any(z in same for z in c.get("stories") or ()):
        return True
    if c.get("stories") or not c.get("mined_at") or not clock:
        return False
    try:
        return datetime.fromisoformat(str(c["mined_at"]).replace("Z", "+00:00")) <= \
            datetime.fromisoformat(str(clock).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return False


def shortlists(a):
    root = os.path.abspath(a.code_root)
    sys.path[:0] = [root, os.path.join(root, "pipeline"), os.path.join(root, "tests", "package"),
                    os.path.join(root, "tests", "package", "lean")]
    os.chdir(root)
    from m1 import editor as ED
    from m1 import episode as EP
    spec = json.load(open(a.spec))
    out = {"code_root": root, "windows": []}
    for w in spec:
        t0 = time.time()
        path = w.get(f"{a.role}_lineups") or w.get("lineups")
        row = {"name": w["name"], "note": w.get("note"), "lineups": path}
        if not path or not os.path.exists(path):
            row.update(status="UNKNOWN", why="no recorded enumeration (the episode never reached this window)")
            out["windows"].append(row)
            continue
        lu = json.load(open(path))
        if a.role == "candidate" and w.get("known_from") and os.path.exists(w["known_from"]):
            lu, row["drift"] = drift_free(lu, json.load(open(w["known_from"])))
        refusals = frozen_refusals(EP, lu["clock"])
        ev = EP.recorded_evidence(until=lu["clock"]) if hasattr(EP, "recorded_evidence") else {}   # the ranking's
        ex = {"keys": [], "notes": [], "moments": refusals, "delivered": [], "verdicts": {}, "evidence": ev}   # (2)
        cands, cuts, sets, rankpos, without = ED.ranked_candidates(lu, ex)
        row.update(status="EMPTY" if not lu["lineups"] else "LISTED", clock=lu["clock"],
                   enumerated=len({(x["story"], x["ids"][0], frozenset(x["ids"][1:])) for x in lu["lineups"]}),
                   refusals_frozen=len(refusals), without_alternates=without,
                   evidence_cuts=len(ev),
                   controls=ED.control_sample(lu, ex, cands, seed=lu["clock"]) if hasattr(ED, "control_sample") else [],
                   short_list=[{"n": c["n"], "story": c["story"], "headline": c["headline"], "hook": c["hook"],
                                "support": c["support"], "alts": c["alts"], "evidence": c.get("evidence"),
                                "short_flag": c.get("short_flag")} for c in cands],
                   cuts={k: {x: v.get(x) for x in ("channel", "video", "start", "end", "s", "text", "source")}
                         for k, v in cuts.items() if any(k == c["hook"] or k in c["support"] or
                                                          any(k in y for y in c["alts"].values()) for c in cands)},
                   seconds=round(time.time() - t0, 1))
        out["windows"].append(row)
        print(f"{w['name']}: {row['status']}, {row.get('enumerated')} enumerated, {len(row.get('short_list') or [])} "
              f"short-listed, {row.get('refusals_frozen')} refusals frozen, {row['seconds']} s", flush=True)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=1)
    return 0


# ── the labels: every recorded answer, per exact cut ──

UNCONDITIONAL_LOCK = ("hold",)
CONTEXTUAL = {"REFERENT_OUTSIDE", "CONDITION_OUTSIDE"}


def base(mid):
    return str(mid or "").split("~")[0]


def evidence(seal_root):
    """{cut: {check: [(verdict, detail)]}} from every seal and screen folder, any time (labels score a frozen list)."""
    ev = {}

    def put(cut, check, verdict, **d):
        if cut:
            ev.setdefault(base(cut), {}).setdefault(check, []).append(dict(d, verdict=verdict))
    for d in sorted(glob.glob(os.path.join(seal_root, "seal_*")) + glob.glob(os.path.join(seal_root, "screen_*"))):
        name = os.path.basename(d)
        try:
            rec = json.load(open(os.path.join(d, "M1_RECORD.json")))
        except (OSError, ValueError):
            rec = {}
        run = rec.get("run") or {}
        for lk in run.get("lock") or []:
            for mid, sg in zip(lk.get("lineup") or [], lk.get("segments") or []):
                v = sg.get("verdict")
                if v in ("pass", "adopt"):
                    put(mid, "lock", "PASS", at=name)
                elif v == "hold":
                    put(mid, "lock", "FAIL", at=name, why=str(sg.get("why"))[:160])
        for key, c in (run.get("candidates") or {}).items():
            mid, ch = c.get("moment_id"), c.get("checks") or {}
            a = ch.get("step_a_first") or {}
            if a.get("backend"):
                put(mid, "step_a", "FAIL" if a.get("fails") else "PASS", at=name, after=base(a.get("after")) or None,
                    codes=list(a.get("fails") or []))
            if ch.get("cuttable") is not None:
                put(mid, "cuttable", "PASS" if ch.get("cuttable") is True else "FAIL", at=name)
            oe = ch.get("out_edge") or {}
            if oe:
                put(mid, "out_edge", "FAIL" if oe.get("refused") else "PASS", at=name)
            exn = ch.get("exclusion") or {}
            if exn.get("verdict"):
                put(mid, "exclusion", "PASS" if exn["verdict"] == "keep" else "FAIL", at=name)
            vi = ch.get("visual") or {}
            if vi.get("measured") or vi.get("block"):
                put(mid, "visual", "FAIL" if vi.get("block") else "PASS", at=name, why=str(vi.get("block"))[:160])
            own = (ch.get("hook") or {}).get("own") or {}
            if own.get("passes") is not None:
                put(mid, "hook", "PASS" if own["passes"] else "FAIL", at=name)
        try:
            scr = json.load(open(os.path.join(d, "SCREEN.json"))).get("candidates") or {}
        except (OSError, ValueError):
            scr = {}
        for x in scr.values():
            mid = x.get("moment_id")
            if x.get("lock") in ("pass", "adopt"):
                put(mid, "lock", "PASS", at=name)
            if x.get("status") == "FAIL" and x.get("stage") == "lock":
                put(mid, "lock", "FAIL", at=name, why=str(x.get("why"))[:160])
            if x.get("step_a_backend") or x.get("stage") == "step A, first family" and x.get("status") == "FAIL":
                codes = []
                if x.get("status") == "FAIL":
                    import ast
                    try:
                        codes = [str(y) for y in ast.literal_eval(str(x.get("why")))]
                    except (ValueError, SyntaxError):
                        codes = [str(x.get("why"))]
                put(mid, "step_a", "FAIL" if codes else "PASS", at=name, after=base(x.get("step_a_after")) or None,
                    codes=codes)
            sl = x.get("second_listen") or {}
            if sl.get("cuttable") is not None:
                put(mid, "cuttable", "PASS" if sl.get("ok") and sl.get("cuttable") is True else "FAIL", at=name)
    return ev


NEEDED = ("lock", "step_a", "cuttable", "out_edge", "exclusion", "visual")


def label(ids, ev):
    """A line-up of exact cuts (opener first) -> ("COMPLETE" | "PARTIAL" | "REFUSED", reasons, unknown checks)."""
    refused, unknown = [], []
    for i, x in enumerate(ids):
        e = ev.get(x) or {}
        prev = ids[i - 1] if i else None
        for check in NEEDED + (("hook",) if i == 0 else ()):
            rows = e.get(check) or []
            if check == "step_a":
                rows = [r for r in rows if (not r.get("after")) if i == 0] if i == 0 else \
                    [r for r in rows if not r.get("after") or r.get("after") == prev]
                hard = [r for r in e.get("step_a") or [] if r["verdict"] == "FAIL" and
                        not set(r.get("codes") or []) <= CONTEXTUAL]       # unconditional codes refuse in any role
                if hard:
                    refused.append(f"{x[:8]} step A {hard[0].get('codes')}")
                    continue
                fails = [r for r in rows if r["verdict"] == "FAIL"]
                if fails:
                    refused.append(f"{x[:8]} step A {fails[0].get('codes')} " + ("alone" if i == 0 else f"after {prev[:8]}"))
                elif not any(r["verdict"] == "PASS" for r in rows):
                    unknown.append(check)
                continue
            if any(r["verdict"] == "FAIL" for r in rows):
                refused.append(f"{x[:8]} {check}")
            elif not any(r["verdict"] == "PASS" for r in rows):
                unknown.append(check)
    if refused:
        return "REFUSED", refused, unknown
    return ("COMPLETE" if not unknown else "PARTIAL"), [], unknown


def score(a):
    sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))]
    b, c = json.load(open(a.baseline)), json.load(open(a.candidate))
    ev = evidence(a.seal_root)
    anchors = {}
    for x in a.anchor or []:
        name, ids = x.split("=", 1)
        anchors[name] = ids.split(",")
    rows = []
    for wb, wc in zip(b["windows"], c["windows"]):
        assert wb["name"] == wc["name"]
        row = {"name": wb["name"], "note": wb.get("note"), "status": wc["status"], "why": wc.get("why"),
               "clock": wc.get("clock"), "enumerated": wc.get("enumerated"), "enumerated_b": wb.get("enumerated")}
        for tag, w in (("baseline", wb), ("candidate", wc)):
            lst = w.get("short_list") or []
            labelled = []
            for x in lst:
                ids = [x["hook"], *x["support"]]
                st, why, unk = label(ids, ev)
                labelled.append({"key": [x["story"], x["hook"], sorted(x["support"])], "ids": ids, "label": st,
                                 "refused": why, "unknown": unk})
            row[tag] = {"size": len(lst), "refusals_frozen": w.get("refusals_frozen"), "seconds": w.get("seconds"),
                        "without_alternates": w.get("without_alternates"),
                        "labels": dict(Counter(y["label"] for y in labelled)),
                        "complete": any(y["label"] == "COMPLETE" for y in labelled),
                        "complete_or_partial": any(y["label"] != "REFUSED" for y in labelled),
                        "unknown_by_cause": dict(Counter(u for y in labelled for u in y["unknown"])),
                        "line_ups": labelled}
        ctl = []
        for x in wc.get("controls") or []:
            st, why, unk = label(x["ids"], ev)
            ctl.append(dict(x, label=st, unknown=unk))
        row["controls"] = {"drawn": len(ctl), "labels": dict(Counter(x["label"] for x in ctl)),
                           "lost_viable_estimate": round(sum(1 / x["p"] for x in ctl if x["label"] != "REFUSED"), 1),
                           "lost_complete_estimate": round(sum(1 / x["p"] for x in ctl if x["label"] == "COMPLETE"), 1),
                           "drawn_line_ups": ctl}
        row["drift"] = wc.get("drift")
        kb = {json.dumps(y["key"]): y for y in row["baseline"]["line_ups"]}
        kc = {json.dumps(y["key"]): y for y in row["candidate"]["line_ups"]}
        row["recovered"] = [kc[k] for k in kc if k not in kb and kc[k]["label"] != "REFUSED"]
        row["lost"] = [kb[k] for k in kb if k not in kc and kb[k]["label"] != "REFUSED"]
        row["anchors"] = {}
        for name, ids in anchors.items():
            if name == wc["name"]:
                key = json.dumps([None, ids[0], sorted(ids[1:])])[5:]
                inb = [y for y in row["baseline"]["line_ups"] if json.dumps(y["key"])[json.dumps(y["key"]).index(","):]
                       == key]
                inc = [y for y in row["candidate"]["line_ups"] if json.dumps(y["key"])[json.dumps(y["key"]).index(","):]
                       == key]
                row["anchors"][name] = {"ids": ids, "in_baseline": bool(inb), "in_candidate": bool(inc),
                                        "label": label(ids, ev)[0], "refused": label(ids, ev)[1],
                                        "unknown": label(ids, ev)[2]}
        rows.append(row)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "FAIR_REPLAY.json"), "w") as f:
        json.dump({"baseline": b["code_root"], "candidate": c["code_root"], "windows": rows}, f, indent=1)
    L = ["# The fair replay: baseline vs candidate on time-frozen windows (written by m1/tools/fair_replay.py)", "",
         f"Baseline code: {b['code_root']}; candidate code: {c['code_root']}. Every chooser input frozen at the "
         f"window's decision clock; production's caps; labels from every recorded answer (later ones score, never "
         f"choose). The chooser is not replayed (the candidate's editor question has no recorded answer: UNKNOWN).", "",
         "| window | status | enumerated b / c | baseline list (complete/partial/refused) | candidate list (complete/partial/refused) | "
         "complete kept: base / cand | recovered | lost | controls drawn (labels; lost viable est.) | drift dropped | seconds b / c |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == "UNKNOWN":
            L.append(f"| {r['name']} | UNKNOWN | - | - | - | - | - | - | {r['why']} | - |")
            continue
        fb, fc = r["baseline"], r["candidate"]
        cx = r.get("controls") or {}
        L.append(f"| {r['name']} | {r['status']} | {r.get('enumerated_b')} / {r['enumerated']} | {fb['size']} "
                 f"({fb['labels'].get('COMPLETE', 0)}/{fb['labels'].get('PARTIAL', 0)}/{fb['labels'].get('REFUSED', 0)}) | "
                 f"{fc['size']} ({fc['labels'].get('COMPLETE', 0)}/{fc['labels'].get('PARTIAL', 0)}/"
                 f"{fc['labels'].get('REFUSED', 0)}) | {fb['complete']} / {fc['complete']} | {len(r['recovered'])} | "
                 f"{len(r['lost'])} | {cx.get('drawn')} ({cx.get('labels')}; {cx.get('lost_viable_estimate')}) | "
                 f"{(r.get('drift') or {}).get('dropped')} | {fb['seconds']} / {fc['seconds']} |")
    for r in rows:
        for name, an in r.get("anchors", {}).items():
            L += ["", f"ANCHOR {name} ({r['name']}): {an['ids']}: in the baseline's list {an['in_baseline']}, in the "
                      f"candidate's list {an['in_candidate']}; its label {an['label']} {an['refused']} "
                      f"(unknown: {an['unknown']})"]
    for r in rows:
        if r.get("recovered") or r.get("lost"):
            L += ["", f"## {r['name']}: recovered and lost"]
            L += [f"- RECOVERED {y['key']}: {y['label']} (unknown {y['unknown']})" for y in r["recovered"]]
            L += [f"- LOST {y['key']}: {y['label']} (unknown {y['unknown']})" for y in r["lost"]]
    with open(os.path.join(a.out, "FAIR_REPLAY.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("shortlists")
    s1.add_argument("--code-root", required=True)
    s1.add_argument("--spec", required=True)
    s1.add_argument("--out", required=True)
    s1.add_argument("--role", choices=("baseline", "candidate"), default="candidate",
                    help="which enumeration of a window to read (<role>_lineups, else lineups); the candidate's is "
                         "kept drift-free against known_from")
    s2 = sub.add_parser("score")
    s2.add_argument("--baseline", required=True)
    s2.add_argument("--candidate", required=True)
    s2.add_argument("--out", required=True)
    s2.add_argument("--seal-root", default="/home/ultron/pp_m1_out")
    s2.add_argument("--anchor", action="append")
    a = ap.parse_args(argv)
    return shortlists(a) if a.cmd == "shortlists" else score(a)


if __name__ == "__main__":
    sys.exit(main())
