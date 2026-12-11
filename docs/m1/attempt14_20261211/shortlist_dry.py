#!/usr/bin/env python3
"""Attempt 14's short list, dry (the execution owner's order of 11 Dec 2026 11:15 ET, item 1): for each window's
enumeration (enumerate_dry.py), the episode's OWN free filters and ranking exactly as m1/launch.launch_episode and
_screen_short_list run them (refused = recorded refusals, the delivered stories, recorded verdicts, recorded evidence;
editor.ranked_candidates; episode.choice_of), and for every clip of every short-listed line-up (picks and alternates)
what the records already hold: BANKED (docs/m1/bank/BANK.json, in which roles), REFUSED (the registry the episode
builds: the check, its scope, in this role after this predecessor), the checks recorded PASSED (episode's evidence), or
NEVER ASKED. Nothing is asked of any vendor.
  shortlist_dry.py ENUM_DIR OUT_JSON OUT_MD [W ...]"""
import json, os, sys, time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
REPO = "/home/ultron/worktrees/pp-m1"
sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean"), REPO]
os.chdir(REPO)
from m1 import launch as ML          # noqa: E402
from m1 import editor as ED          # noqa: E402
LO, EP = ML.LO, ML.EP
ET = ZoneInfo("America/New_York")
# the checks the bank asks of ONE clip in each role (m1/tools/bank.py; cheapest first). What is left after these is
# pair-dependent: the lock in the line-up's roles, step A after the predecessor, the blind verdict, the seal's lines.
SINGLE = {"opener": ("lock", "cuttable", "out_edge", "hook", "step_a", "visual", "exclusion"),
          "clip": ("lock", "cuttable", "out_edge", "visual", "exclusion")}

enum, outj, outm = sys.argv[1:4]
ws = [float(x) for x in sys.argv[4:]] or list(EP.WINDOWS)
pins = json.load(open(os.path.join(enum, "pins.json")))["pins"]
bank = json.load(open(os.path.join(REPO, "docs/m1/bank/BANK.json")))
banked, brefused = bank.get("banked") or {}, bank.get("refused") or {}
refused = {"keys": [], "notes": [], "moments": EP.recorded_refusals(), "delivered": EP.delivered_stories(pins),
           "verdicts": EP.recorded_verdicts(), "evidence": EP.recorded_evidence()}       # as launch_episode builds it
idx = ED.refused_index(refused)
ev = refused["evidence"]


def base(x):
    return str(x).split("~")[0]


def record(cut, role, pred_cut, cuts):
    """What the records hold for this exact cut in this role (after pred_cut's words for a supporting clip)."""
    c = cuts.get(cut) or {"id": cut}
    pred = ED.words_sha((cuts.get(pred_cut) or {}).get("text")) if pred_cut else None
    rows = ev.get(cut) or []
    passed = sorted({r["check"] for r in rows if r.get("verdict") == "PASS"
                     and not (r["check"] == "hook" and role != "opener")
                     and not (r["check"] == "step_a" and r.get("after") and (role == "opener" or r["after"] != pred_cut))})
    failed = sorted({r["check"] for r in rows if r.get("verdict") == "FAIL"})
    e = idx.get(cut) or {}
    why = []
    if ED.is_refused(c, idx, "opener" if role == "opener" else "clip", pred):
        hits = list(e.get("any") or []) + (list(e.get("opener") or []) if role == "opener" else []) + \
            (list((e.get("after") or {}).get(pred) or []) if pred else [])
        why = [f"{h.get('check')} ({h.get('scope') or 'any'}): {str(h.get('why'))[:150]}" for h in hits[:2]]
    b = banked.get(cut) or banked.get(base(cut))
    br = brefused.get(cut) or brefused.get(base(cut))
    need = [k for k in SINGLE[role] if k not in passed]
    if why:
        state = "REFUSED"
    elif b and (("hook" in b.get("roles", [])) if role == "opener" else ("clip" in b.get("roles", []))):
        state = "BANKED"
    elif not need:
        state = "ALL SINGLE CHECKS PASSED ON RECORD"
    elif rows or b or br:
        state = "PARTLY ASKED"
    else:
        state = "NEVER ASKED"
    return {"cut": cut, "role": role, "channel": c.get("channel"), "seconds": c.get("s"), "words": c.get("text"),
            "video": c.get("video"), "start": c.get("start"), "end": c.get("end"), "age_h": c.get("age_h"),
            "state": state, "refused_by": why, "passed": passed, "failed_on_record": failed,
            "single_checks_missing": need if state not in ("REFUSED", "BANKED") else [],
            "bank": ({"roles": b.get("roles"), "run": b.get("run")} if b else
                     {"refused": True, "check": (br or {}).get("check") or (br or {}).get("stage"),
                      "why": str((br or {}).get("why"))[:160]} if br else None)}


report = {"at": datetime.now(timezone.utc).isoformat(), "pins": pins, "windows": [],
          "registry": {"refusals": len(refused["moments"]), "evidence_cuts": len(ev),
                       "delivered_stories": len(refused["delivered"]), "banked": len(banked)}}
for w in ws:
    lu = json.load(open(os.path.join(enum, f"lineups_w{w:g}.json")))
    wr = {"window_h": w, "clock": lu.get("clock"), "lineups": len({(x["story"], frozenset(x["ids"])) for x in lu["lineups"]}),
          "lineups_every_order": len(lu["lineups"]), "stories": len({x["story"] for x in lu["lineups"]}), "short_list": []}
    report["windows"].append(wr)
    if not lu["lineups"]:
        continue
    t = time.time()
    cands, cuts, _sets, _rank, without = ED.ranked_candidates(lu, refused)
    wr["ranking_s"] = round(time.time() - t, 1)
    wr["without_alternates"] = without
    for c in cands:
        pre = EP.choice_of(c, w)
        row = {"n": c["n"], "story": c["story"], "headline": c["headline"], "evidence": c.get("evidence"),
               "seconds": c["seconds"], "short_flag": c.get("short_flag"), "cross": bool(c.get("cross")),
               "slots": []}
        ids = [c["hook"], *c["support"]]
        for i, x in enumerate(ids):
            slot = {"pick": record(x, "opener" if i == 0 else "clip", ids[i - 1] if i else None, cuts),
                    "alternates": []}
            alts = (pre or {}).get("slots", [{}] * len(ids))[i].get("alternates", []) if pre else []
            for a in alts:
                slot["alternates"].append(record(a, "opener" if i == 0 else "clip", ids[i - 1] if i else None, cuts))
            row["slots"].append(slot)
        picks = [s["pick"] for s in row["slots"]]
        row["picks_all_banked"] = all(p["state"] == "BANKED" for p in picks)
        row["picks_need_only_pair_checks"] = all(p["state"] in ("BANKED", "ALL SINGLE CHECKS PASSED ON RECORD")
                                                 for p in picks)
        row["picks_refused"] = [p["cut"] for p in picks if p["state"] == "REFUSED"]
        row["never_asked"] = [p["cut"] for s in row["slots"] for p in [s["pick"], *s["alternates"]]
                              if p["state"] == "NEVER ASKED"]
        wr["short_list"].append(row)
json.dump(report, open(outj, "w"), indent=1, default=str)

L = []
now = datetime.now(ET).strftime("%H:%M ET %d %b")
L.append(f"# Attempt 14's short list, dry ({now})\n")
L.append(f"The episode's own enumeration (m1/lineups.py, its arguments and environment) and its own free filters and "
         f"ranking (editor.ranked_candidates over the registry launch_episode builds: {report['registry']['refusals']} "
         f"recorded refusals, evidence on {report['registry']['evidence_cuts']} cuts, "
         f"{report['registry']['delivered_stories']} delivered stories; the bank: {report['registry']['banked']} "
         f"banked). Nothing was asked of any vendor.\n")
for wr in report["windows"]:
    sl = wr["short_list"]
    L.append(f"## {wr['window_h']:g} h (clock {wr['clock']}): {wr['lineups']} line-ups ({wr['lineups_every_order']} in "
             f"every order), {wr['stories']} stories; short list {len(sl)}")
    if not sl:
        L.append("")
        continue
    L.append(f"- entirely banked: {sum(r['picks_all_banked'] for r in sl)}; need only pair checks (every pick banked "
             f"or every single-clip check passed on record): {sum(r['picks_need_only_pair_checks'] for r in sl)}; a pick "
             f"refused on record: {sum(bool(r['picks_refused']) for r in sl)}; line-ups without alternates (counted, "
             f"never shown): {wr.get('without_alternates')}\n")
    for r in sl:
        L.append(f"### #{r['n']} {r['headline'][:90]} ({r['story'][:22]}{', CROSS' if r['cross'] else ''}); "
                 f"{r['seconds']:.1f} s{' (short)' if r['short_flag'] else ''}; evidence {r['evidence']}")
        for i, s in enumerate(r["slots"]):
            p = s["pick"]
            lab = "opener" if i == 0 else f"clip_{i:02d}"
            def one(p):
                extra = (f"; refused by {p['refused_by'][0]}" if p["refused_by"] else
                         f"; missing {', '.join(p['single_checks_missing'])}" if p["single_checks_missing"] else "")
                return (f"{p['cut'][:8]} {p['channel']} {float(p['seconds'] or 0):.1f} s: {p['state']}{extra}"
                        f" — \"{str(p['words'])[:150]}\"")
            L.append(f"- {lab}: {one(p)}")
            for a in s["alternates"]:
                L.append(f"  - alternate {one(a)}")
        L.append("")
open(outm, "w").write("\n".join(L) + "\n")
for wr in report["windows"]:
    sl = wr["short_list"]
    print(f"{wr['window_h']:g} h: {wr['lineups']} line-ups, {wr['stories']} stories, short list {len(sl)}; entirely "
          f"banked {sum(r['picks_all_banked'] for r in sl)}; only pair checks {sum(r['picks_need_only_pair_checks'] for r in sl)}; "
          f"a pick refused {sum(bool(r['picks_refused']) for r in sl)}")
