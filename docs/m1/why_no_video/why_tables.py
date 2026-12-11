#!/usr/bin/env python3
"""WHY NO VIDEO (the execution owner's order of 10 Dec 2026 23:50 ET, items 1-3): every recorded check answer, from
the records only (nothing is asked, nothing is paid), for
  period A = builds 179-183 (the seals of 2 Dec; build 183's seal is the pin rendered as 186 and 186b) and the 2 Dec
             blind clips-alone pre-checks (docs/m1/inputs/medley_*.json);
  period B = builds 196-204 (their screens and seals, the editor's calls) and the hand route's three choices
             (203 and 204 with their pre-checks, the third choice's hook bar of 23:35 ET).
One row per answer -> why_obs.json; the tables -> why_tables.md (both beside this file).
  python3 -B why_tables.py"""
import ast
import glob
import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

OUT = "/home/ultron/pp_m1_out"
REPO = "/home/ultron/worktrees/pp-m1"
HERE = os.path.dirname(os.path.abspath(__file__))
HAND = f"{OUT}/inputs/hand_20261210"
ET = timezone(timedelta(hours=-5))

SEALS_A = [("179", "seal_20261202T222942Z"), ("180", "seal_20261202T225200Z"), ("181", "seal_20261202T225944Z"),
           ("182", "seal_20261202T232941Z"), ("183", "seal_20261202T233731Z")]
PRE_A = [("2 Dec pre-check", f"{REPO}/docs/m1/inputs/medley_{n}.json") for n in ("first", "second", "third")]
SEALS_B_HAND = [("203", "seal_20261210T133527Z"), ("203", "seal_20261210T140230Z"),
                ("204", "seal_20261211T022011Z"), ("204", "seal_20261211T023907Z")]
PRE_B = [("203 pre-check", f"{HAND}/{n}") for n in ("blind_main.json", "blind_second.json", "blind_A3.json",
                                                    "blind_RESERVE.json")] + \
        [("204 pre-check", f"{HAND}/tonight/{n}") for n in ("hooks_204.json", "hooks_204_more.json",
                                                           "blind_204_main.json", "blind_204_reserve.json")] + \
        [("third choice pre-check", f"{HAND}/tonight/b205/hooks_205.json")]

OPENER_CHECKS = ("lock pre-check", "second listen", "cuttable", "step A judged alone", "out edge", "visual 9:16",
                 "exclusion", "hook bar")
SUPPORT_CHECKS = ("lock pre-check", "second listen", "cuttable", "step A (support)", "out edge", "visual 9:16",
                  "exclusion")

rows = []
texts, chans = {}, {}


def base(mid):
    return str(mid or "").split("~")[0]


def et_of(stamp):
    """A folder's UTC stamp (20261211T022011Z) -> its ET time string."""
    try:
        t = datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone(ET)
        return t.strftime("%d %b %H:%M ET")
    except ValueError:
        return ""


def add(period, build, src, cut, role, check, verdict, codes=None, **extra):
    rows.append(dict(period=period, build=build, src=src, cut=base(cut), role=role, check=check, verdict=verdict,
                     codes=list(codes or []), **extra))


def note_text(mid, spec=None, channel=None):
    m = base(mid)
    if spec and spec.get("text") and m not in texts:
        texts[m] = spec["text"]
    if channel and m not in chans:
        chans[m] = channel


def seal_folder(period, build, name):
    d = f"{OUT}/{name}"
    r = json.load(open(f"{d}/M1_RECORD.json"))
    run = r.get("run") or {}
    src = f"{name} ({et_of(name.split('_')[1])})"
    cands = run.get("candidates") or {}
    # the line-ups the seal tried (opener first), for roles of line-up-level records
    lineups = [x.get("ids") or [] for x in run.get("lineups") or []]
    for key, c in cands.items():
        slot = int(key.split(".")[0])
        role = "opener" if slot == 0 else "support"
        mid = c.get("moment_id") or (c.get("spec") or {}).get("moment_id")
        note_text(mid, c.get("spec"), (c.get("spec") or {}).get("channel"))
        if c.get("resolved") is False:
            add(period, build, src, mid, role, "free filters", "FAIL", ["not in the pool at the window"])
        if c.get("free"):
            add(period, build, src, mid, role, "free filters", "FAIL", [str(c["free"])[:120]])
        ch = c.get("checks") or {}
        a = ch.get("step_a_first")
        if a is not None:
            after = base(a.get("after")) or None
            if "after" not in a:                       # 2 Dec: every clip judged alone (the support form came 8 Dec)
                chk = "step A judged alone"
            else:
                chk = "step A judged alone" if (role == "opener" or after is None) else "step A (support)"
            if role == "support" and chk == "step A judged alone":
                chk = "step A (support)"               # a supporting clip's step A, whatever its form (alone on 2 Dec)
            v = "UNANSWERED" if not a.get("backend") else ("FAIL" if a.get("fails") else "PASS")
            add(period, build, src, mid, role, chk, v, a.get("fails"), after=after,
                form=("alone" if after is None else "after"), backend=a.get("backend"), rule=a.get("rule"))
        sl = ch.get("second_listen")
        if sl:
            v = "UNANSWERED" if (sl.get("error") or sl.get("ok") is None) else ("PASS" if sl.get("ok") else "FAIL")
            dis = [k for k, x in (sl.get("disagree") or {}).items() if x]
            add(period, build, src, mid, role, "second listen", v, dis, why=str(sl.get("error") or "")[:120])
        if ch.get("cuttable") is not None:
            add(period, build, src, mid, role, "cuttable", "PASS" if ch["cuttable"] is True else "FAIL",
                ["not CUTTABLE"] if ch["cuttable"] is not True else [])
        oe = ch.get("out_edge")
        if oe:
            if oe.get("refused"):
                add(period, build, src, mid, role, "out edge", "FAIL", ["ruling 162 (1): runs on past its last word"],
                    why=str(list(oe["refused"].values())[0])[:200])
            elif oe.get("complete"):
                add(period, build, src, mid, role, "out edge", "PASS")
            else:
                add(period, build, src, mid, role, "out edge", "UNANSWERED")
        ex = ch.get("exclusion")
        if ex:
            if ex.get("verdict") == "keep":
                add(period, build, src, mid, role, "exclusion", "PASS")
            elif ex.get("verdict"):
                add(period, build, src, mid, role, "exclusion", "FAIL", [str(ex.get("verdict"))], why=ex.get("why"))
            else:
                add(period, build, src, mid, role, "exclusion", "UNANSWERED")
        vi = ch.get("visual")
        if vi:
            if vi.get("block"):
                kinds = sorted({str(f.get("kind")) for f in vi.get("flags") or []}) or ["block"]
                add(period, build, src, mid, role, "visual 9:16", "FAIL", ["ruling 93: " + "/".join(kinds)],
                    why=str(vi["block"])[:200])
            elif vi.get("measured"):
                add(period, build, src, mid, role, "visual 9:16", "PASS")
            else:
                add(period, build, src, mid, role, "visual 9:16", "UNANSWERED", why=str(vi.get("why"))[:120])
        hk = ch.get("hook")
        if hk:
            own, on = hk.get("own") or {}, hk.get("onset") or {}
            if on.get("measured") and on.get("pass") is False:
                add(period, build, src, mid, role, "hook bar", "FAIL", ["onset: " + str(on.get("why"))[:60]])
            if own.get("passes") is not None:
                add(period, build, src, mid, role, "hook bar", "PASS" if own["passes"] else "FAIL",
                    [] if own["passes"] else [str(own.get("short"))],
                    triple=[own.get("scroll"), own.get("alone"), own.get("setup")])
            elif not (on.get("measured") and on.get("pass") is False):
                add(period, build, src, mid, role, "hook bar", "UNANSWERED")
    for lk in run.get("lock") or []:
        ids = lk.get("lineup") or []
        segs = lk.get("segments") or []
        if not segs:
            for i, mid in enumerate(ids):
                add(period, build, src, mid, "opener" if i == 0 else "support", "lock pre-check", "UNANSWERED",
                    why=str(lk.get("error"))[:120])
        for i, (mid, sg) in enumerate(zip(ids, segs)):
            role = "opener" if i == 0 else "support"
            v = sg.get("verdict")
            if v in ("pass", "adopt"):
                add(period, build, src, mid, role, "lock pre-check", "PASS", outcome=sg.get("outcome"))
            elif v == "hold":
                why = str(sg.get("why") or "")
                code = ("ruling 162 (1): out edge mid-sentence" if "162 (1)" in why else
                        "ruling 143 (3): material word not adjudicated" if "143 (3)" in why else
                        "ruling 72/84: the two recognisers differ on a material word" if "72/84" in why else
                        "approved text edges not found" if "edges not found" in why else why[:60])
                add(period, build, src, mid, role, "lock pre-check", "FAIL", [code], why=why[:200])
            else:
                add(period, build, src, mid, role, "lock pre-check", "UNANSWERED", why=str(sg.get("why"))[:120])
    sf = run.get("second_family") or {}
    last = lineups[-1] if lineups else []
    for verdict, part in (("PASS", sf.get("pass") or {}), ("FAIL", sf.get("fail") or {})):
        for mid, x in part.items():
            m = base(mid)
            role = "opener" if last and m == base(last[0]) else "support"
            ruled = m in {base(k) for k in (sf.get("owner_ruling") or {})}
            codes = [] if verdict == "PASS" else ([str(x)[:80]] if not isinstance(x, dict) else
                                                  [str(x.get("codes") or x.get("fails") or x)[:80]])
            add(period, build, src, m, role, "step A second family (line-up)", verdict, codes,
                owner_ruling=ruled)
    med = run.get("medley")
    if med:
        floors = (med.get("floors") or {}).get("clip", 3)
        low = [k for k, n in (med.get("clips") or {}).items() if isinstance(n, (int, float)) and n < floors]
        v = "UNANSWERED" if (med.get("error") or not med.get("measured")) else ("FAIL" if low else "PASS")
        add(period, build, src, "+".join(base(x)[:8] for x in last), "line-up", "blind clips-alone verdict", v,
            [f"{k} rated under {floors}" for k in low] + [f"join flagged: {j}" for j in med.get("flagged") or []],
            clips=med.get("clips"), through_line=med.get("through_line"))
    for t in run.get("lines") or []:
        cheap = [v.get("rule") for v in t.get("cheap") or []]
        fails = []
        if cheap:
            fails += [f"cheap: {x}" for x in cheap]
        for k in ("value", "fidelity", "context", "coherence"):
            x = t.get(k)
            if isinstance(x, dict) and x.get("ok") is False:
                det = ""
                if k == "fidelity":
                    det = "/".join(sorted({str(v.get("rule")) for v in x.get("violations") or []}))
                fails.append(f"{k}{(': ' + det) if det else ''}")
        asked = bool(cheap) or any(isinstance(t.get(k), dict) for k in ("value", "fidelity", "context", "coherence"))
        v = "FAIL" if fails else ("PASS" if asked else "UNANSWERED")
        add(period, build, src, f"try {t.get('try')}", "closing line", "closing line", v, fails,
            closing=t.get("closing"), runtime=t.get("runtime"))
    res = r.get("result") or {}
    add(period, build, src, "-", "seal", "seal outcome", res.get("outcome"), [res.get("stage")],
        why=str(res.get("why"))[:300])


def screen_folder(period, build, name):
    d = f"{OUT}/{name}"
    src = f"{name} ({et_of(name.split('_')[1])})"
    try:
        r = json.load(open(f"{d}/M1_RECORD.json"))
        for c in ((r.get("run") or {}).get("candidates") or {}).values():
            note_text(c.get("moment_id"), c.get("spec"), (c.get("spec") or {}).get("channel"))
    except (OSError, ValueError):
        pass
    try:
        scr = json.load(open(f"{d}/SCREEN.json")).get("candidates") or {}
    except (OSError, ValueError):                      # build 199's second screen: cut off before it wrote answers
        add(period, build, src, "-", "screen", "screen outcome", "UNANSWERED", ["no SCREEN.json: no answers written"])
        return
    for key, x in scr.items():
        slot = int(key.split(".")[0])
        role = "opener" if slot == 0 else "support"
        mid = x.get("moment_id")
        note_text(mid, None, x.get("channel"))
        st, stage, why = x.get("status"), x.get("stage"), str(x.get("why") or "")
        # the lock pre-check
        if x.get("lock") in ("pass", "adopt"):
            add(period, build, src, mid, role, "lock pre-check", "PASS")
        elif stage == "lock":
            if st == "FAIL":
                code = ("ruling 162 (1): out edge mid-sentence" if "162 (1)" in why else
                        "ruling 143 (3): material word not adjudicated" if "143 (3)" in why else
                        "ruling 72/84: the two recognisers differ on a material word" if "72/84" in why else
                        "approved text edges not found" if "edges not found" in why else why[:60])
                add(period, build, src, mid, role, "lock pre-check", "FAIL", [code], why=why[:200])
            else:
                add(period, build, src, mid, role, "lock pre-check", "UNANSWERED", why=why[:200])
        # step A, first family
        after = base(x.get("step_a_after")) or None
        chk = "step A judged alone" if role == "opener" else "step A (support)"
        if x.get("step_a_backend"):
            add(period, build, src, mid, role, chk, "PASS", after=after,
                form="alone" if after is None else "after", backend=x.get("step_a_backend"), rule=x.get("step_a_rule"))
        elif stage == "step A, first family":
            if st == "FAIL":
                try:
                    codes = [str(y) for y in ast.literal_eval(why[why.index("["):why.rindex("]") + 1])]
                except (ValueError, SyntaxError):
                    codes = [why[:60]]
                add(period, build, src, mid, role, chk, "FAIL", codes, after=after,
                    form="alone" if after is None else "after")
            else:
                add(period, build, src, mid, role, chk, "UNANSWERED", why=why[:120])
        # the second listen and cuttability
        sl = x.get("second_listen") or {}
        if sl:
            if sl.get("error") or sl.get("ok") is None:
                add(period, build, src, mid, role, "second listen", "UNANSWERED", why=str(sl.get("error"))[:120])
            else:
                add(period, build, src, mid, role, "second listen", "PASS" if sl.get("ok") else "FAIL")
                if sl.get("cuttable") is not None:
                    add(period, build, src, mid, role, "cuttable", "PASS" if sl["cuttable"] is True else "FAIL",
                        [] if sl["cuttable"] is True else ["not CUTTABLE"])
        if x.get("out_edge") == "PASS":
            add(period, build, src, mid, role, "out edge", "PASS")
        elif stage == "the out edge" and st == "FAIL":
            add(period, build, src, mid, role, "out edge", "FAIL", ["ruling 162 (1): runs on past its last word"],
                why=why[:200])
        if x.get("visual") == "PASS":
            add(period, build, src, mid, role, "visual 9:16", "PASS")
        elif stage == "the visual check":
            if st == "FAIL":
                kinds = sorted({str(f.get("kind")) for f in (x.get("visual_record") or {}).get("flags") or []})
                add(period, build, src, mid, role, "visual 9:16", "FAIL",
                    ["ruling 93: " + ("/".join(kinds) or "block")], why=why[:200])
            else:
                add(period, build, src, mid, role, "visual 9:16", "UNANSWERED", why=why[:120])


def precheck(period, build, path):
    xs = json.load(open(path))
    src = os.path.basename(path)
    for x in xs:
        if "rating" in x or "own" in x:                # the hook bar (hooks_first.py)
            own = x.get("own") or {}
            note_text(x.get("id"), {"text": x.get("text")})
            if own.get("passes") is None:
                add(period, build, src, x.get("id"), "opener", "hook bar", "UNANSWERED")
            else:
                add(period, build, src, x.get("id"), "opener", "hook bar", "PASS" if own["passes"] else "FAIL",
                    [] if own["passes"] else [str(own.get("short"))],
                    triple=[own.get("scroll"), own.get("alone"), own.get("setup")])
        elif "verdict" in x and "ids" in x:            # the blind clips-alone verdict (clips_alone_first.py)
            v = x.get("verdict") or {}
            floors = (v.get("floors") or {}).get("clip", 3)
            low = [k for k, n in (v.get("clips") or {}).items() if isinstance(n, (int, float)) and n < floors]
            ok = "UNANSWERED" if (v.get("error") or not v.get("measured")) else ("PASS" if x.get("passes") else "FAIL")
            add(period, build, src, "+".join(base(i)[:8] for i in x["ids"]), "line-up", "blind clips-alone verdict",
                ok, [f"{k} rated under {floors}" for k in low] + [f"join flagged: {j}" for j in v.get("flagged") or []],
                clips=v.get("clips"), through_line=v.get("through_line"), seconds=x.get("seconds"),
                candidate=x.get("candidate"))


def editor_calls(build, epdir):
    for f in sorted(glob.glob(f"{epdir}/choices_w*.json")):
        if "_choice" in os.path.basename(f):
            continue
        try:
            c = json.load(open(f))
        except (OSError, ValueError):
            continue
        dec = c.get("decision")
        w = c.get("window_h")
        if dec is None and not c.get("calls"):
            continue
        n_ref = len(c.get("refused") or [])
        if dec == "abstain":
            add("B", build, os.path.basename(f), f"{w:g} h", "editor", "editor declined", "FAIL", ["abstained"],
                why=str(c.get("why"))[:600], candidates=c.get("candidates"))
        elif dec == "choose":
            v = "FAIL" if (n_ref and not c.get("choices")) else "PASS"
            add("B", build, os.path.basename(f), f"{w:g} h", "editor", "editor declined", v,
                ([f"{n_ref} choice(s) refused by its own rules"] if n_ref else []),
                why=str(c.get("why") or "")[:300], candidates=c.get("candidates"))
        else:
            add("B", build, os.path.basename(f), f"{w:g} h", "editor", "editor declined", "UNANSWERED",
                [str(dec)], why=str(c.get("why") or c.get("error") or "")[:300])


def main():
    for b, s in SEALS_A:
        seal_folder("A", b, s)
    for b, p in PRE_A:
        precheck("A", b, p)
    for f in sorted(glob.glob(f"{OUT}/episodes/episode_b*/EPISODE.json")):
        e = json.load(open(f))
        b = e.get("build_no")
        if not isinstance(b, int) or not 196 <= b <= 202:
            continue
        for s in e.get("screens") or []:
            screen_folder("B", str(b), os.path.basename(s["dir"]))
        for s in e.get("seals") or []:
            nm = os.path.basename(s.get("dir") or s.get("seal_dir") or "")
            if not nm:                                    # older records name the build id only
                continue
            seal_folder("B", str(b), nm)
        editor_calls(str(b), os.path.dirname(f))
    # seals the episode records name only by build id (196-198, 201): from data/builds/outcomes.jsonl
    have = {r["src"].split(" ")[0] for r in rows}
    for line in open(f"{REPO}/data/builds/outcomes.jsonl"):
        if not line.strip():
            continue
        o = json.loads(line)
        if isinstance(o.get("build"), int) and 196 <= o["build"] <= 204 and o.get("run") and o["run"] not in have:
            seal_folder("B", str(o["build"]), o["run"])
            have.add(o["run"])
    for b, p in PRE_B:
        precheck("B", b, p)
    # texts and channels of every cut from the pool reads too
    for p in (f"{HAND}/pool_72_2324.json", f"{HAND}/pool_72_2016.json", f"{HAND}/pool_72_1055.json",
              f"{HAND}/pool_72.json"):
        try:
            for c in json.load(open(p))["cuts"]:
                texts.setdefault(c["id"], c["text"])
                chans.setdefault(c["id"], c["channel"])
        except (OSError, ValueError, KeyError):
            pass
    json.dump({"rows": rows, "texts": texts, "channels": chans}, open(f"{HERE}/why_obs.json", "w"), indent=0,
              ensure_ascii=False)
    print(f"{len(rows)} answers: period A {sum(r['period'] == 'A' for r in rows)}, "
          f"period B {sum(r['period'] == 'B' for r in rows)}")


if __name__ == "__main__":
    main()
