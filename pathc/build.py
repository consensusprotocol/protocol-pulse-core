"""pathc/build.py: PATH C (story-first), the entry point. One story -> one director plan -> the plan's clips verified
-> repaired at most twice -> a package for the renderer, or an abstention. Every rejected clip is logged with its
exact reason, and the build ends in ONE outcome line in the existing outcomes format (tests/package/outcomes.py).

  python3 -B -m pathc.build --pool <inputs.json> --stories <stories file> --out <new folder>
                            [--director local|recorded:<reply.json>] [--verifier recorded|none] [--build-no N]

Stages (the outcome's "stage"): pool (the story) -> director (the plan, its schema) -> plan gate (the deterministic
checks, free) -> clips (second listen, context x 2 families, out-edge, the opener's hook bar) -> lock (per line-up)
-> package (coherence, redundancy, support, attribution, value, the straight cuts) -> lines (bridges, the closing
line, their voice) -> seal. REPAIR replaces a failed clip from its slot's alternates and re-runs that clip's checks
and the package check: ROUNDS rounds for the whole package, shared; then the build abstains. The closing line has its
own CLOSING_REPAIRS rewrites (as today): still failing, there is no line and the delivery says so."""
import argparse
import json
import os
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("pipeline", os.path.join("tests", "package"), os.path.join("tests", "select_by_id"), ""):
    if os.path.join(REPO, _p) not in sys.path:
        sys.path.insert(0, os.path.join(REPO, _p))

from pathc import checks as CK  # noqa: E402
from pathc import plan as PL  # noqa: E402
from pathc import transitions as TR  # noqa: E402
from pathc import verify as V  # noqa: E402

ROUNDS = 2
CLOSING_REPAIRS = 2
NO_LINE_FLAG = "No closing line: our writers did not produce one that adds value."   # package.NO_LINE_FLAG
NO_ROOM_FLAG = "No closing line: the one host line this video has room for was needed for context."
ET = ZoneInfo("America/New_York")
STAGES = ("pool", "director", "plan gate", "clips", "lock", "package", "lines", "seal")
NOTE_STAGE = {"pool": "pool", "menu": "menu", "director": "director plan", "plan gate": "line-ups", "clips": "step A",
              "lock": "lock pre-check", "package": "seal", "lines": "writes", "seal": "seal"}


class Abstain(Exception):
    def __init__(self, stage, why, status=V.FAIL, slot=None):
        super().__init__(f"{stage}: {why}")
        self.stage, self.why, self.status, self.slot = stage, why, status, slot


def _line_seconds(verifier, slot, text, voiced):
    """(seconds with pre-roll, basis, tts record). voiced: the tts answer already had, or None."""
    if voiced is not None and voiced.get("ok") and voiced.get("seconds") is not None:
        s, b = CK.vo_seconds(text, voiced["seconds"])
    else:
        s, b = CK.vo_seconds(text)
    return s, b


def assemble(plan, sources, meta, verifier, now, delivered, registry, writer_family, log=print, rules=None):
    """-> (package, record). Raises Abstain with the deciding stage, reason and status (FAIL / UNMEASURED), carrying
    the record so far (e.rec): every rejected clip with its reason, every repair round, every check asked.
    rules: the edition's {"min_channels", "clips_floor", "window_h"} (STEP 9, form.edition); None: the old rules."""
    rec = {"gate": None, "rounds": [], "rejected": [], "verify": {}, "lock": {}, "package_checks": [],
           "transitions": [], "closing": {"attempts": []}, "yield": {s: {"entered": 0, "refused": 0} for s in STAGES}}
    try:
        return _assemble(rec, plan, sources, meta, verifier, now, delivered, registry, writer_family, log,
                         rules or {})
    except Abstain as e:
        e.rec = rec
        raise


def _assemble(rec, plan, sources, meta, verifier, now, delivered, registry, writer_family, log, rules):
    order = plan["order"]
    pk_kw = {"min_channels": rules.get("min_channels"), "clips_floor": rules.get("clips_floor", True)}
    cands = {s: [plan["slots"][s]["clip"]] + list(plan["slots"][s]["alternates"]) for s in order}
    idx = {s: 0 for s in order}
    state = [t["state"] for t in plan["transitions"]]
    was = [None] * len(state)
    vos = [t["vo"] for t in plan["transitions"]]
    names = CK.channel_names(registry)
    clip_cache, line_cache, tts_cache = {}, {}, {}
    rounds = [0]

    def reject(slot, stage, why):
        rec["rejected"].append({"slot": slot, "candidate": idx[slot], "ref": cands[slot][idx[slot]], "stage": stage,
                                "why": why})
        log(f"  REJECTED {slot}#{idx[slot]} at {stage}: {why}")

    def spend(what, stage, status):
        if rounds[0] >= ROUNDS:
            raise Abstain(stage, f"the shared repair allowance ({ROUNDS} rounds) is spent; wanted: {what}", status)
        rounds[0] += 1
        rec["rounds"].append({"round": rounds[0], "stage": stage, "repair": what})
        log(f"  REPAIR round {rounds[0]} at {stage}: {what}")

    def advance(slots, stage, status):
        slots = list(dict.fromkeys(slots))
        if rounds[0] >= ROUNDS:
            raise Abstain(stage, f"the shared repair allowance ({ROUNDS} rounds) is spent; failing: {slots}", status,
                          slots[0])
        for s in slots:
            if idx[s] + 1 >= len(cands[s]):
                raise Abstain(stage, f"{s}: no alternate left", status, s)
        for s in slots:
            idx[s] += 1
            for i in range(len(state)):                        # a replaced clip after a bridge: the planned line was
                if order[i + 1] == s and state[i] == TR.REQUIRED:    # written for the clip it replaces
                    was[i], state[i] = state[i], TR.DIRECT
        rounds[0] += 1
        rec["rounds"].append({"round": rounds[0], "stage": stage, "replaced": {s: idx[s] for s in slots}})
        log(f"  REPAIR round {rounds[0]} at {stage}: {', '.join(f'{s} -> alternate {idx[s]}' for s in slots)}")

    closing = {"text": plan["closing_line"], "repairs": 0}
    rewritten = set()
    while True:
        # A. deterministic, free: the plan-quality gate on the first pass
        resolved, faults = {}, []
        for s in order:
            try:
                c = PL.resolve(cands[s][idx[s]], sources, meta)
            except PL.Refused as e:
                faults.append(CK.fail("RESOLVE_" + e.code, s, e.why))
                continue
            f = CK.clip_rules(s, c, now, delivered, window_h=rules.get("window_h"))
            faults += f
            if not f:
                resolved[s] = c
        play = [(s, resolved[s]) for s in order if s in resolved]
        bridge_faults = {}
        for i, stt in enumerate(state):
            if stt in (TR.OPTIONAL, TR.REQUIRED) and vos[i]:
                a, b = resolved.get(order[i]), resolved.get(order[i + 1])
                f = CK.line_rules(f"bridge_{i + 1}", vos[i], [x["text"] for x in (a, b) if x], names)
                if i == 0:
                    f.append(CK.fail("V_NOT_RENDERABLE", "bridge_1", "the renderer plays no host line between the "
                                                                    "opener and the first supporting clip"))
                if a is not None and not CK.E.ends_statement(a["last_word"]):
                    f.append(CK.fail("V_AFTER_QUESTION", f"bridge_{i + 1}", "a bridge only after a clip that ends on a "
                                                                            "statement (R3)"))
                if f:
                    bridge_faults[i] = f
        cl_faults = CK.line_rules("closing", closing["text"], [c["text"] for _, c in play], names) \
            if closing["text"] else []
        lines = [{"slot": f"bridge_{i + 1}", "text": vos[i], **dict(zip(("seconds", "basis"),
                                                                        CK.vo_seconds(vos[i])))}
                 for i, stt in enumerate(state) if stt in (TR.OPTIONAL, TR.REQUIRED) and vos[i] and i not in bridge_faults]
        if closing["text"] and not cl_faults:
            lines.append({"slot": "closing", "text": closing["text"],
                          **dict(zip(("seconds", "basis"), CK.vo_seconds(closing["text"])))})
        so = CK.signoff_text([c["channel"] for _, c in play])
        lines.append({"slot": "signoff", "text": so, **dict(zip(("seconds", "basis"), CK.vo_seconds(so)))})
        runtime = CK.runtime_of(play, lines)
        pk_faults = CK.package_rules(play, lines, runtime, **pk_kw) if len(play) == len(order) else []
        if rec["gate"] is None:
            allf = faults + [x for f in bridge_faults.values() for x in f] + cl_faults + pk_faults
            rec["gate"] = {"status": V.PASS if not allf else V.FAIL, "faults": allf, "runtime": runtime}
            log(f"  PLAN GATE: {rec['gate']['status']}" + (f" ({len(allf)} fault(s))" if allf else ""))
        rec["yield"]["plan gate"]["entered"] += len(order)
        bad = list(dict.fromkeys(f["slot"] for f in faults))
        for s in bad:
            reject(s, "plan gate", [f for f in faults if f["slot"] == s])
        rec["yield"]["plan gate"]["refused"] += len(bad)
        if bad:
            advance(bad, "plan gate", V.FAIL)
            continue
        req_bad = [i for i in bridge_faults if state[i] == TR.REQUIRED]
        if req_bad:                                            # a REQUIRED line that breaks its rules: repair it
            i = req_bad[0]
            after_q = any(f["check"] == "V_AFTER_QUESTION" for f in bridge_faults[i])
            if i not in rewritten and not after_q:
                spend(f"rewrite of the required line {i + 1}", "lines", V.FAIL)
                rewritten.add(i)
                new = verifier.rewrite(f"bridge_{i + 1}", vos[i], bridge_faults[i], play)
                rec["transitions"].append({"i": i, "rewrite": {"why": bridge_faults[i], "got": new}})
                if new:
                    vos[i] = new
                    continue
            advance([order[i] if after_q else order[i + 1]], "lines", V.FAIL)
            continue
        if pk_faults:
            dup = next((f for f in pk_faults if f["check"] in ("P_OVERLAP",)), None)
            if dup:
                advance([dup["slot"]], "plan gate", V.FAIL)
                continue
            if any(f["check"] == "P_CHANNELS" for f in pk_faults):
                seen, rep = set(), None
                for s, c in play:
                    if c["channel_id"] in seen:
                        rep = rep or s
                    seen.add(c["channel_id"])
                advance([rep or order[-1]], "plan gate", V.FAIL)
                continue
            over = runtime["total"] > CK.RUNTIME_MAX_S or any(f["check"] == "P_VO_SHARE" for f in pk_faults)
            sup = [(s, c) for s, c in play if s != "opener"] or play       # STEP 9: an opener-only edition
            pick = max(sup, key=lambda x: x[1]["duration"]) if over else min(sup, key=lambda x: x[1]["duration"])
            advance([pick[0]], "plan gate", V.FAIL)
            continue
        # B. the plan's clips, each asked once per candidate
        failed = []
        for s, c in play:
            key = (s, idx[s])
            if key not in clip_cache:
                clip_cache[key] = verifier.clip(s, c)
                rec["yield"]["clips"]["entered"] += 1
            v = clip_cache[key]
            rec["verify"][f"{s}#{idx[s]}"] = v
            if v["status"] != V.PASS:
                failed.append((s, v))
        for s, v in failed:
            reject(s, "clips", {k: x for k, x in v["checks"].items() if x["status"] != V.PASS})
        rec["yield"]["clips"]["refused"] += len(failed)
        if failed:
            advance([s for s, _ in failed], "clips", V.UNMEASURED if all(v["status"] == V.UNMEASURED for _, v in failed)
                    else V.FAIL)
            continue
        lk_key = " ".join(f"{s}#{idx[s]}" for s, _ in play)
        if lk_key not in rec["lock"]:
            rec["lock"][lk_key] = verifier.lock(play)
            rec["yield"]["lock"]["entered"] += len(play)
        lk = rec["lock"][lk_key]
        lfail = [s for s, _ in play if lk.get(s, {}).get("status") != V.PASS]
        for s in lfail:
            reject(s, "lock", lk.get(s))
        rec["yield"]["lock"]["refused"] += len(lfail)
        if lfail:
            advance(lfail, "lock", V.UNMEASURED if all(lk.get(s, {}).get("status") == V.UNMEASURED for s in lfail)
                    else V.FAIL)
            continue
        # C. host lines: their model checks and their voice (asked once per text)
        line_ok, line_why = {}, {}
        for i, stt in enumerate(state):
            if stt not in (TR.OPTIONAL, TR.REQUIRED):
                continue
            if not vos[i] or i in bridge_faults:
                line_ok[i], line_why[i] = False, f"line rules: {bridge_faults.get(i) or 'no line'}"
                continue
            adj = [resolved[order[i]], resolved[order[i + 1]]]
            if vos[i] not in line_cache:
                line_cache[vos[i]] = verifier.line(f"bridge_{i + 1}", vos[i], adj, writer_family)
            if vos[i] not in tts_cache:
                tts_cache[vos[i]] = verifier.tts(f"bridge_{i + 1}", vos[i])
            lv, tv = line_cache[vos[i]], tts_cache[vos[i]]
            line_ok[i] = lv["status"] == V.PASS and bool(tv.get("ok"))
            line_why[i] = (f"line check {lv['status']}: {lv.get('why')}" if lv["status"] != V.PASS
                           else f"voice: {tv.get('why')}" if not tv.get("ok") else "")
        # D. the package check, with the lines as they would play; again without any failed optional line
        def pkg_view(drop):
            return {"play": [(c, vos[i] if i < len(state) and state[i] in (TR.OPTIONAL, TR.REQUIRED) and
                              line_ok.get(i) and i not in drop else None) for i, (s, c) in enumerate(play)],
                    "closing": closing["text"]}
        pv = verifier.package(pkg_view(set()))
        rec["package_checks"].append({"variant": "as planned", **pv})
        rec["yield"]["package"]["entered"] += 1
        joins = dict(pv.get("joins") or {})
        need_direct = [i for i, stt in enumerate(state) if stt == TR.DIRECT or
                       (stt == TR.OPTIONAL and not line_ok.get(i))]
        if any(i + 1 not in joins for i in need_direct) and pv["status"] != V.UNMEASURED:
            pv2 = verifier.package(pkg_view(set(range(len(state)))))
            rec["package_checks"].append({"variant": "without the failed optional lines", **pv2})
            for k, x in (pv2.get("joins") or {}).items():
                joins.setdefault(k, x)
        decisions = []
        for i, stt in enumerate(state):
            d = TR.decide(stt, line_ok.get(i, False), line_why.get(i, ""), joins.get(i + 1))
            decisions.append(dict(d, i=i, planned=plan["transitions"][i]["state"], state=stt, was=was[i],
                                  vo=vos[i] if d["plays"] == "BRIDGE" else None))
        rec["transitions"].append({"decisions": decisions})
        if pv["status"] != V.PASS:
            rec["yield"]["package"]["refused"] += 1
            cul = pv.get("culprit")
            if pv["status"] == V.FAIL and isinstance(cul, int) and 1 <= cul <= len(play):
                reject(play[cul - 1][0], "package", pv.get("why"))
                advance([play[cul - 1][0]], "package", V.FAIL)
                continue
            raise Abstain("package", pv.get("why") or "the package check did not pass", pv["status"])
        bad_t = [d for d in decisions if d["action"] in ("repair", "abstain")]
        if bad_t:
            d = bad_t[0]
            if d["action"] == "abstain":
                raise Abstain("lines", d["why"], d["status"])
            i = d["i"]
            if d["state"] == TR.REQUIRED and i not in rewritten:
                spend(f"rewrite of the required line {i + 1}", "lines", d["status"])
                rewritten.add(i)
                new = verifier.rewrite(f"bridge_{i + 1}", vos[i], d["why"], play)
                rec["transitions"].append({"i": i, "rewrite": {"why": d["why"], "got": new}})
                if new:
                    vos[i] = new
                    line_cache.pop(new, None)
                    continue
            reject(order[i + 1], "lines", d["why"])
            advance([order[i + 1]], "lines", d["status"])
            continue
        # E. the closing line: attempt always, two rewrites, else no line (and the delivery says so)
        kept = None
        while closing["text"]:
            t = closing["text"]
            rf = CK.line_rules("closing", t, [c["text"] for _, c in play], names)
            lv = verifier.line("closing", t, [c for _, c in play], writer_family) if not rf else \
                {"status": V.FAIL, "why": rf}
            tv = verifier.tts("closing", t) if lv["status"] == V.PASS else {"ok": False, "why": "not voiced"}
            rec["closing"]["attempts"].append({"text": t, "rules": rf, "check": lv, "voice": tv})
            if lv["status"] == V.PASS and tv.get("ok"):
                kept = (t, tv)
                break
            if closing["repairs"] >= CLOSING_REPAIRS:
                break
            closing["repairs"] += 1
            closing["text"] = verifier.rewrite("closing", t, lv.get("why") or tv.get("why"), play)
        rec["closing"].update(kept=kept[0] if kept else None, flag=None if kept else NO_LINE_FLAG)
        # the renderer's R4 (edl_rules.rule_r4): one host line per change of channel between the supporting clips,
        # the closing line counting as one. A REQUIRED line keeps its room; then the closing line (attempt always);
        # an OPTIONAL line yields first, and only once its straight cut is verified followable.
        sup = [c["channel_id"] for _, c in play[1:]]
        room = max(sum(1 for x, y in zip(sup, sup[1:]) if x != y), 1)
        rec["r4_room"] = room
        while sum(1 for d in decisions if d["plays"] == "BRIDGE") + (1 if kept else 0) > room:
            opt = [d for d in decisions if d["plays"] == "BRIDGE" and d["state"] == TR.OPTIONAL]
            dropped = False
            for d in opt:
                pv4 = verifier.package(pkg_view({d["i"]}))
                rec["package_checks"].append({"variant": f"without the optional line {d['i'] + 1} (R4 room)", **pv4})
                if (pv4.get("joins") or {}).get(d["i"] + 1) == V.PASS:
                    d.update(plays=TR.DIRECT, action="omit", vo=None,
                             why=f"optional line omitted: the renderer has room for {room} host line(s) here (R4); "
                                 f"the straight cut is verified followable")
                    dropped = True
                    break
            if dropped:
                continue
            if kept and any(d["plays"] == "BRIDGE" and d["state"] == TR.REQUIRED for d in decisions):
                rec["closing"].update(kept=None, flag=NO_ROOM_FLAG, yielded=kept[0])
                kept = None
                continue
            raise Abstain("seal", f"the renderer has room for {room} host line(s) here (R4: one per change of channel "
                                  f"between supporting clips) and the lines that must play need more", V.FAIL)
        # F. the runtime as it will play: measured where a voice was had, estimated otherwise
        final_lines = []
        for d in decisions:
            if d["plays"] == "BRIDGE":
                tv = tts_cache.get(d["vo"]) or {}
                sec, basis = _line_seconds(verifier, f"bridge_{d['i'] + 1}", d["vo"], tv)
                final_lines.append({"slot": f"bridge_{d['i'] + 1}", "text": d["vo"], "seconds": sec, "basis": basis,
                                    "required": d["state"] == TR.REQUIRED})
        if kept:
            sec, basis = _line_seconds(verifier, "closing", kept[0], kept[1])
            final_lines.append({"slot": "closing", "text": kept[0], "seconds": sec, "basis": basis})
        sec, basis = CK.vo_seconds(so)
        final_lines.append({"slot": "signoff", "text": so, "seconds": sec, "basis": basis})
        runtime = CK.runtime_of(play, final_lines)
        pf = CK.package_rules(play, final_lines, runtime, **pk_kw)
        budget = ("P_RUNTIME", "P_VO_SHARE")
        if pf and all(f["check"] in budget for f in pf):         # over budget with the MEASURED voice: drop optional
            opt = sorted((d for d in decisions if d["plays"] == "BRIDGE" and d["state"] == TR.OPTIONAL),
                         key=lambda d: -next(x["seconds"] for x in final_lines if x["text"] == d["vo"]))
            for d in opt:                                        # lines, longest first, each only once its straight
                pv3 = verifier.package(pkg_view({d["i"]}))       # cut is verified followable
                rec["package_checks"].append({"variant": f"without the optional line {d['i'] + 1} (runtime)", **pv3})
                if (pv3.get("joins") or {}).get(d["i"] + 1) != V.PASS:
                    continue
                final_lines = [x for x in final_lines if x["text"] != d["vo"]]
                d.update(plays=TR.DIRECT, action="omit", vo=None,
                         why=f"optional line omitted: the runtime with the measured voice was {runtime['total']} s; "
                             f"the straight cut is verified followable")
                runtime = CK.runtime_of(play, final_lines)
                pf = CK.package_rules(play, final_lines, runtime, **pk_kw)
                if not pf:
                    break
        if pf:
            raise Abstain("seal", "; ".join(f["why"] for f in pf), V.FAIL)
        package = {"order": [s for s, _ in play], "play": [{"slot": s, "purpose": plan["slots"][s]["purpose"],
                                                            "candidate": idx[s], "clip": c} for s, c in play],
                   "transitions": decisions, "lines": final_lines, "closing": rec["closing"], "runtime": runtime,
                   "development": plan["development"], "why_it_matters": plan["why_it_matters"],
                   "formats": ["16x9", "9x16"]}
        return package, rec


class _Replayed:
    """A recorded conversation's replies, in order (a replay: no model)."""
    def __init__(self, replies):
        self.replies = list(replies)

    def ask_messages(self, messages, max_tokens, seed=7):
        if not self.replies:
            raise RuntimeError("the recording has no more replies")
        return self.replies.pop(0)


def source_meta(moments, sources):
    """{source_id: {video_id, channel_id, channel, published_at}} for every loaded window."""
    meta = {}
    for m in moments:
        sk = m.get("source_key")
        if sk in sources and sk not in meta:
            meta[sk] = {"video_id": sources[sk].video_id, "channel_id": m.get("channel_id"),
                        "channel": sources[sk].channel_name or m.get("channel_name"),
                        "published_at": m.get("published_at")}
    return meta


def plain_words(plan, menu):
    """The plan as a person reads it: each clip's id, channel, seconds and full words; each join's state and line;
    the closing line."""
    out = [f"development: {plan['development']}", f"why it matters: {plan['why_it_matters']}"]
    by_id = menu["by_id"]
    for i, s in enumerate(plan["order"]):
        c = by_id[plan["ids"][s]]
        if i:
            t = plan["transitions"][i - 1]
            out.append(f"join {i}: {t['state']}" + (f" - \"{t['vo']}\"" if t["vo"] else ""))
        alts = ", ".join(plan["alternate_ids"].get(s) or []) or "none"
        out.append(f"{s}: {c['id']} {c['channel']} {c['duration']:.1f} s - \"{c['text']}\" (alternates: {alts})")
    out.append(f"closing line: \"{plan['closing_line']}\"")
    return out


def outcome_line(run, build_no, story, result, dollars=0.0, seconds=None, detail=None):
    """ONE line in the existing outcomes format (tests/package/outcomes.py), side "builder", path "C"."""
    import outcomes as O
    kind, stage, gate = result["outcome"], result["stage"], result.get("gate") or ""
    y = [{"stage": s, **(result.get("yield") or {}).get(s, {"entered": 0, "refused": 0})} for s in STAGES]
    return {"time": datetime.now(ET).isoformat(timespec="seconds"), "build": build_no, "run": run,
            "story": story.get("headline") if story else None, "story_id": story.get("story_id") if story else None,
            "side": "builder", "path": "C", "dollars": round(float(dollars), 4), "pin": None, "backfilled": False,
            "note": O.plain_note(kind, NOTE_STAGE.get(stage, stage), gate), "yield": y, "outcome": kind,
            "stage": stage, "gate": gate[:300], "clip": result.get("clip"), "model": result.get("model"),
            "detail": (detail or result.get("why") or "")[:1200], "seconds": seconds}


def classify(exc):
    """An abstention -> (outcome, stage): an answered refusal is HARD_REJECTED, no answer is INDETERMINATE."""
    return ("INDETERMINATE" if exc.status == V.UNMEASURED else "HARD_REJECTED"), exc.stage


def _fallback(record, allow_paid):
    """The paid fallback director, wired and never called here: refused in this assignment, launcher-only otherwise."""
    from pathc import director as D
    try:
        D.PaidDirector(router=None, allow_paid=allow_paid)
        record["director"]["fallback"] = ("not called: the paid fallback director needs the live router, which this "
                                          "entry point does not build (launcher-only)")
    except PermissionError as pe:
        record["director"]["fallback"] = f"not called: {pe}"


def direct(story, p, srcs, now, out, director, caches, bdir, record, result, log, allow_paid=False, registry=None,
           model_factory=None):
    """STEP 7: the story's candidate menu (pathc.menu), the director's slot form with its ONE corrective round
    (pathc.form), and the plan. -> (plan, menu, meta, registry), or Abstain:
    - the menu holds fewer than 3 channels or no opener-eligible candidate: "pool" (no video can be planned from it);
    - a malformed form (an id not on the menu, an unknown state or shape): "director", UNMEASURED (a failed call);
    - a form that still fails its deterministic checks after the one correction: "director", FAIL.
    director: "local" (gemma3:27b under the GPU0 lease) or "recorded:<a file holding {"replies": [...]}>".
    model_factory(log=...) builds the local model client (tests stub it); its lease and placement evidence is
    recorded on every path, a failed plan included."""
    import hashlib
    from pathc import director as D
    from pathc import form as F
    from pathc import menu as MN
    from pathc import pool as POOL
    meta = source_meta(p["moments"], srcs)
    by_mid = {m["moment_id"]: m for m in p["moments"]}
    in_pool = [by_mid[x] for x in story.get("moment_ids") or [] if x in by_mid]
    views, pictures = MN.load_recorded(bdir, caches, p["moments"])
    menu = MN.build_menu(in_pool, srcs, meta, now, p["delivered"], views, pictures)
    mtext = MN.menu_text(menu)
    chans = len({c["channel_id"] for c in menu["candidates"]})
    record.update(story=story["story_id"], menu={
        "size": len(menu["candidates"]), "opener_ids": menu["opener_ids"], "channels": chans,
        "removed": menu["removed"], "dropped": menu["dropped"], "in_pool_moments": len(in_pool),
        "candidates": [{k: c[k] for k in ("id", "channel", "video_id", "start", "end", "duration", "flags",
                                          "opener_ok", "opener_why", "text", "moment_id")}
                       for c in menu["candidates"]]})
    with open(os.path.join(out, "MENU.txt"), "w") as f:
        f.write(mtext + "\n\nOPENER IDS: " + ", ".join(menu["opener_ids"]) + "\n")
    log(f"  menu: {len(menu['candidates'])} candidate(s) on {chans} channel(s), {len(menu['opener_ids'])} "
        f"opener-eligible; removed {json.dumps(menu['removed'])}")
    if chans < POOL.MIN_CHANNELS or not menu["opener_ids"]:
        raise Abstain("pool", f"the menu has {chans} channel(s) and {len(menu['opener_ids'])} opener-eligible "
                              f"candidate(s): no video can be planned from it", V.FAIL)
    prompt = F.prompt(story, menu, now)
    record["prompt_sha256"] = hashlib.sha256(prompt.encode()).hexdigest()
    with open(os.path.join(out, "DIRECTOR_PROMPT.txt"), "w") as f:
        f.write(prompt)
    log(f"  director (menu form): prompt {len(prompt)} chars")
    result["yield"]["director"]["entered"] = 1
    registry = POOL.registry() if registry is None else registry

    def check(pl):
        return F.plan_check(pl, menu, now, p["delivered"], registry)
    try:
        if director.startswith("recorded:"):
            with open(director.split(":", 1)[1]) as f:
                replies = json.load(f)["replies"]
            plan, dinfo = F.MenuDirector(_Replayed(replies)).plan(prompt, menu, check)
        else:
            if model_factory is None:
                from pathc.local_model import LocalModel as model_factory
            lm = model_factory(log=log)
            try:
                with lm.session():
                    plan, dinfo = F.MenuDirector(lm).plan(prompt, menu, check)
            finally:                                # the lease and placement evidence, on a failed plan too
                record["local_model"] = {"evidence": lm.evidence, "calls": lm.calls, "cache_hits": lm.hits}
    except F.FormInvalid as e:
        record["director"] = {"status": "PLAN FAILURE (a malformed form)", "faults": e.faults,
                              "rounds": getattr(e, "rec", None)}
        result["yield"]["director"]["refused"] = 1
        _fallback(record, allow_paid)
        raise Abstain("director", "the director's form is not valid (law L-l: a failed call, never a default): "
                                  + "; ".join(e.faults)[:400], V.UNMEASURED)
    except D.PlanInvalid as e:
        record["director"] = {"status": "PLAN FAILURE (the corrected form still fails its checks)",
                              "faults": e.faults, "rounds": getattr(e, "rec", None)}
        result["yield"]["director"]["refused"] = 1
        _fallback(record, allow_paid)
        raise Abstain("director", "; ".join(e.faults)[:400], V.FAIL)
    record["plain"] = plain_words(plan, menu)
    log("  PLAN (plain words):\n" + "\n".join("    " + x for x in record["plain"]))
    record["director"] = {"status": "VALID", "plan": plan, "calls": dinfo["calls"], "replies": dinfo["replies"],
                          "faults": dinfo["faults"]}
    with open(os.path.join(out, "PLAN.json"), "w") as f:
        json.dump(plan, f, indent=1)
    return plan, menu, meta, registry


def main(argv=None):
    from pathc import pool as POOL
    import eligibility as E
    import outcomes as O
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool", required=True)
    ap.add_argument("--stories", required=True)
    ap.add_argument("--out", required=True, help="a NEW folder: the plan, the record, the outcome line")
    ap.add_argument("--director", default="local", help="local | recorded:<file holding the director's raw reply>")
    ap.add_argument("--verifier", default="recorded", choices=("recorded",))
    ap.add_argument("--build-dir", help="the recorded build folder (default: the pool's folder)")
    ap.add_argument("--caches", default=None, help="the folder of STEP_A_CACHE / OUT_EDGE_CACHE / HOOK_CACHE")
    ap.add_argument("--lock-results", default="/home/ultron/protocol_pulse/data/lock_precheck/results")
    ap.add_argument("--build-no", type=int)
    ap.add_argument("--allow-paid-director", action="store_true",
                    help="the paid fallback director when the local one fails the plan gate; REFUSED in this assignment")
    a = ap.parse_args(argv)
    if os.path.exists(a.out) and os.listdir(a.out):
        print(f"REFUSED: {a.out} is not empty", file=sys.stderr)
        return 2
    os.makedirs(a.out, exist_ok=True)
    logf = open(os.path.join(a.out, "pathc.log"), "a")

    def log(s):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()
    t0 = time.time()
    p = POOL.load_pool(a.pool)
    now, run = p["now"], os.path.basename(os.path.dirname(os.path.abspath(a.pool)))
    ctx = E.Context(now, POOL.registry())
    srcs, why_src = POOL.window_sources(p["moments"], ctx)
    stories, srec = POOL.read_stories(a.stories, p["moments"])
    story, rows = POOL.pick_story(stories, p["moments"], srcs, now, p["delivered"])
    log(f"=== PATH C {run} (build clock {now.isoformat()}): {len(p['moments'])} moments, {len(srcs)} windows loaded; "
        f"stories {len(stories)} from {a.stories}")
    for r in rows:
        log(f"  story {r['story_id']} '{r.get('headline')}': {r['usable']} usable, {r['channels']} channel(s), "
            f"{r['seconds']} s" + (" CHOSEN" if r.get("chosen") else f" ({r.get('why')})"))
    only3 = sum(1 for r in rows if r["channels"] < POOL.MIN_CHANNELS and r["seconds"] >= POOL.MIN_CLIP_S)
    log(f"  stories that fail ONLY the 3-channel rule: {only3} of {len(rows)}")
    record = {"run": run, "now": now.isoformat(), "stories": rows, "sources_not_loaded": why_src, "stories_file": srec,
              "stories_failing_only_the_3_channel_rule": only3}
    result = {"yield": {s: {"entered": 0, "refused": 0} for s in STAGES}}
    result["yield"]["pool"] = {"entered": len(stories), "refused": len(stories) - (1 if story else 0)}
    try:
        if story is None:
            raise Abstain("pool", "no story has usable moments from 3 channels and 30 s", V.FAIL)
        caches = a.caches or os.path.dirname(os.path.dirname(os.path.abspath(a.pool)))
        bdir = a.build_dir or os.path.dirname(os.path.abspath(a.pool))
        plan, menu, meta, registry = direct(story, p, srcs, now, a.out, a.director, caches, bdir, record, result, log,
                                            allow_paid=a.allow_paid_director)
        writer_family = "gemma"
        ver = V.Recorded(p["moments"], os.path.join(bdir, "step_a.json"), os.path.join(caches, "STEP_A_CACHE.json"),
                         os.path.join(caches, "OUT_EDGE_CACHE.json"), os.path.join(caches, "HOOK_CACHE.json"),
                         a.lock_results, srcs)
        pkg, rec = assemble(plan, srcs, meta, ver, now, p["delivered"], registry, writer_family, log)
        record.update(assembly=rec, package=pkg)
        result.update(outcome="SEALED", stage="seal", gate="every check passed", yield_=rec["yield"])
    except Abstain as e:
        kind, stage = ("NO_ELIGIBLE_STORY", "pool") if e.stage == "pool" else classify(e)
        result.update(outcome=kind, stage=stage, gate=e.why, why=e.why, clip=e.slot)
        if getattr(e, "rec", None) is not None:
            record["assembly"] = e.rec
            result["yield"].update({k: v for k, v in e.rec["yield"].items() if k not in ("pool", "director")})
        log(f"ABSTAIN {kind} at {stage}: {e.why}")
    finally:
        record["seconds"] = round(time.time() - t0, 1)
    y = result.pop("yield_", None)
    if y:
        result["yield"].update(y)
    line = outcome_line(run, a.build_no or p.get("build_no"), story, result, 0.0, {"total": record["seconds"]})
    record["outcome"] = line
    with open(os.path.join(a.out, "RECORD.json"), "w") as f:
        json.dump(record, f, indent=1, default=str)
    O.write_once(line, os.path.join(a.out, "outcomes.jsonl"))
    log(f"OUTCOME {line['outcome']} at {line['stage']}: {line['note']}")
    logf.close()
    return 0
