#!/usr/bin/env python3
"""m1/fidelity.py: STEP 4, THE FIDELITY GUARD (the owner, 2 Dec 2026). After the render and BEFORE any delivery: the
render's own records must show the plan the manifest verified, unchanged. Compared, from the render's run folder:
  - PINNED_DECISION.json: the pin it rendered is byte for byte the pin the driver sealed;
  - edl.json: the clips' videos in the plan's order, each at the plan's source span (the pin's coordinates), each saying
    the plan's words (canonical tokens: canon.canon_tokens, the one canonical form; the render may re-anchor the words
    in time, never change them); the host lines: the intro and every line after a clip, word for word at their places;
    the title and the caption;
  - cuts_final.json: the clips in order, each cut expecting the plan's first and last words;
  - vo_audio/VO_MANIFEST.json: each voiced host line is the plan's line;
  - qa/concat_manifest_<fmt>.json, BOTH formats: the parts in the plan's order (hook, the intro, the clips with the line
    after each where the plan has one, then the sign-off card and the outro), each clip's first and last word, each host
    line's text; the two formats identical.
Any difference: FAILED "downstream replaced the plan", and nothing is delivered.
Recorded, not judged (the owner: "leave both, record what they did"): the sign-off the render wrote again (vo.py:125-154)
against the sealed signoff_expected; the render's own editorial review (run_fresh.stage_review) and gate; any word the
render's lock adopted from the audio.
  python3 -B m1/fidelity.py --plan M1_PLAN.json --pin MOMENTS_PIN_M1.json --run-dir RUN [--out FIDELITY.json]
  -> exit 0 PASS, 1 FAILED (the differences printed)."""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
if os.path.join(REPO, "pipeline") not in sys.path:
    sys.path.insert(0, os.path.join(REPO, "pipeline"))
import canon  # noqa: E402

FAILED = "downstream replaced the plan"
FORMATS = ("16x9", "9x16")


def toks(text):
    return canon.canon_tokens(text or "")


def edge(text, last=False):
    t = toks(text)
    return (t[-1] if last else t[0]) if t else None


def load(run_dir, rel):
    try:
        with open(os.path.join(run_dir, rel), encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as e:
        return None, f"{rel}: {type(e).__name__}: {str(e)[:160]}"


def expected_parts(plan):
    """The play order the plan asks for, as the renderers label it (render16.py:316-354, render_vertical.py:901-951):
    hook, vo_intro (when there is an intro), clip_01, vo_bridge_NN after the clip it follows (NN: the line's place among
    the lines after clips), ..., shoutout, outro -> [(label, kind, text or segment)]."""
    segs, lines = plan["segments"], plan["lines"]
    out = [("hook", "clip", segs[0])]
    if lines.get("intro"):
        out.append(("vo_intro", "vo", lines["intro"]))
    after = {b["after_clip"]: (i + 1, b["text"]) for i, b in enumerate(lines.get("bridges") or [])}
    for k, s in enumerate(segs[1:], 1):
        out.append((f"clip_{k:02d}", "clip", s))
        if k in after:
            out.append((f"vo_bridge_{after[k][0]:02d}", "vo", after[k][1]))
    return out + [("shoutout", "card", None), ("outro", "card", None)]


def check(plan, pin, run_dir, pin_bytes=None):
    """-> {"pass", "differences": [why], "recorded": {...}}. Every file it needs must be there: a missing record is a
    difference (no proof the plan played is never a pass)."""
    diffs, rec = [], {}
    segs = plan["segments"]
    dec, why = load(run_dir, "PINNED_DECISION.json")
    if dec is None:
        diffs.append(why)
    else:
        if pin_bytes is not None and dec.get("pin_sha256") != hashlib.sha256(pin_bytes).hexdigest():
            diffs.append("PINNED_DECISION: the render read other bytes than the sealed pin")
        if dec.get("pin") != pin:
            diffs.append("PINNED_DECISION: the pin the render decided on is not the sealed pin")
        rec["recency_at_render"] = dec.get("recency")
    want_sha = ((pin or {}).get("moments_package") or {}).get("package_sha256")
    edl, why = load(run_dir, "edl.json")
    if edl is None:
        diffs.append(why)
    else:
        if edl.get("moments_package_sha256") != want_sha:
            diffs.append(f"edl.json: package {str(edl.get('moments_package_sha256'))[:16]} is not the sealed "
                         f"{str(want_sha)[:16]}")
        got = [edl.get("hook") or {}] + list(edl.get("clips") or [])
        if len(got) != len(segs):
            diffs.append(f"edl.json: {len(got)} clips, the plan has {len(segs)}")
        for i, (g, s) in enumerate(zip(got, segs)):
            lb = s["label"]
            if g.get("video_id") != s["video_id"]:
                diffs.append(f"edl.json {lb}: video {g.get('video_id')} is not the plan's {s['video_id']}")
            p = g.get("pinned") or {}
            if (round(float(p.get("input_start", -1)), 3), round(float(p.get("input_end", -1)), 3)) != \
                    (round(s["start"], 3), round(s["end"], 3)):
                diffs.append(f"edl.json {lb}: span {p.get('input_start')}-{p.get('input_end')} is not the plan's "
                             f"{s['start']}-{s['end']}")
            if i and g.get("index") != i:
                diffs.append(f"edl.json {lb}: index {g.get('index')} is not {i}")
            if toks(g.get("text")) != toks(s["text"]):
                diffs.append(f"edl.json {lb}: the words are not the plan's ({g.get('text')!r})")
            lk = g.get("selection_lock")
            if not isinstance(lk, dict):
                diffs.append(f"edl.json {lb}: no selection lock (no proof of the words that play)")
                lk = {}
            for key, what in (("selected_text", "selected"), ("text", "will play")):
                if lk and toks(lk.get(key)) != toks(s["text"]):   # pinned.adjudicate_lock: "text" is what is cut
                    diffs.append(f"edl.json {lb}: the words the render's lock {what} are not the plan's "
                                 f"({lk.get(key)!r})")
            if lk.get("adjudication") or lk.get("transcript_corrected"):
                rec.setdefault("lock_adjudications", {})[lb] = {k: lk.get(k) for k in ("adjudication",
                                                                                      "transcript_corrected")}
        vo = edl.get("vo") or {}
        if (vo.get("intro") or None) != (plan["lines"].get("intro") or None):
            diffs.append(f"edl.json: the intro {vo.get('intro')!r} is not the plan's {plan['lines'].get('intro')!r}")
        gb = [(b.get("text"), b.get("after_clip")) for b in vo.get("bridges") or []]
        pb = [(b["text"], b["after_clip"]) for b in plan["lines"].get("bridges") or []]
        if gb != pb:
            diffs.append(f"edl.json: the lines after clips {gb} are not the plan's {pb}")
        for k in ("title", "caption"):
            if edl.get(k) != plan.get(k):
                diffs.append(f"edl.json: the {k} {edl.get(k)!r} is not the plan's {plan.get(k)!r}")
    cuts, why = load(run_dir, "cuts_final.json")
    if cuts is None:
        diffs.append(why)
    else:
        if [c.get("video_id") for c in cuts] != [s["video_id"] for s in segs] or \
                [c.get("clip_id") for c in cuts] != [s["label"] for s in segs]:
            diffs.append(f"cuts_final.json: {[(c.get('clip_id'), c.get('video_id')) for c in cuts]} is not the plan's "
                         f"order")
        for c, s in zip(cuts, segs):
            if toks(c.get("first_word_expected"))[:1] != [edge(s["text"])] or \
                    toks(c.get("last_word_expected"))[-1:] != [edge(s["text"], True)]:
                diffs.append(f"cuts_final.json {s['label']}: cut for {c.get('first_word_expected')!r}..."
                             f"{c.get('last_word_expected')!r}, the plan's words run {edge(s['text'])!r}..."
                             f"{edge(s['text'], True)!r}")
    vm, why = load(run_dir, os.path.join("vo_audio", "VO_MANIFEST.json"))
    if vm is None:
        diffs.append(why)
    else:
        want = ({"intro": plan["lines"]["intro"]} if plan["lines"].get("intro") else {})
        want.update({f"bridge_{i + 1:02d}": b["text"] for i, b in enumerate(plan["lines"].get("bridges") or [])})
        have = {k: (v or {}).get("text") for k, v in vm.items() if k != "signoff"}
        if have != want:
            diffs.append(f"VO_MANIFEST: the voiced lines {have} are not the plan's {want}")
        rec["signoff"] = {"spoken_script": (vm.get("signoff") or {}).get("text"),
                          "sealed_expected": plan.get("signoff_expected"),
                          "same": (vm.get("signoff") or {}).get("text") == plan.get("signoff_expected"),
                          "note": "the render writes the sign-off again from the credited channels (vo.py:125-154); "
                                  "its own G20 checks the names spoken: recorded here, not judged"}
    parts = expected_parts(plan)
    seen = {}
    formats = list(FORMATS)
    if isinstance(edl, dict) and isinstance(edl.get("formats"), list):
        formats = edl["formats"]
    if formats != list(FORMATS):
        diffs.append(f"the render released {formats}, not both formats")
    for fmt in FORMATS:
        man, why = load(run_dir, os.path.join("qa", f"concat_manifest_{fmt}.json"))
        if man is None:
            diffs.append(why)
            continue
        got = man.get("segments") or []
        labels = [x.get("label") for x in got]
        if labels != [p[0] for p in parts]:
            diffs.append(f"concat_manifest_{fmt}: parts {labels}, the plan plays {[p[0] for p in parts]}")
        for x, (lb, kind, what) in zip(got, parts):
            if kind == "clip" and (toks(x.get("first_word"))[:1] != [edge(what["text"])] or
                                   toks(x.get("last_word"))[-1:] != [edge(what["text"], True)]):
                diffs.append(f"concat_manifest_{fmt} {lb}: plays {x.get('first_word')!r}...{x.get('last_word')!r}, the "
                             f"plan's words run {edge(what['text'])!r}...{edge(what['text'], True)!r}")
            if kind == "vo" and x.get("text") != what:
                diffs.append(f"concat_manifest_{fmt} {lb}: the line {x.get('text')!r} is not the plan's {what!r}")
        seen[fmt] = [(x.get("label"), x.get("first_word"), x.get("last_word"), x.get("text")) for x in got]
        rec[f"timeline_{fmt}"] = [{k: x.get(k) for k in ("label", "start", "end")} for x in got]
    if len(seen) == 2 and seen["16x9"] != seen["9x16"]:
        diffs.append("the two formats do not play the same parts")
    rv, _ = load(run_dir, "EDITORIAL_REVIEW.json")
    gt, _ = load(run_dir, "EDITORIAL_GATE.json")
    rec["render_review"] = {"review": {k: (rv or {}).get(k) for k in ("reviewed_by", "review_type", "inconclusive",
                                                                     "external_model_used")},
                            "gate_verdict": (gt or {}).get("verdict"),
                            "note": "run_fresh.stage_review runs on pinned runs too (run_fresh.py:691-711, 2033-2041); "
                                    "its gate only flags (run_fresh.py:793-797): recorded here, not judged"}
    return {"pass": not diffs, "verdict": "PASS" if not diffs else f"FAILED: {FAILED}", "differences": diffs,
            "recorded": rec}


REVISABLE = ("cut_in", "cut_duration", "fade_in_ms", "lead_in_pad_s", "pause_in", "valley_in", "hook_lead", "revised",
             "revision_timing")      # the record of how the revised opener's pad keeps its frames (replay._keep_frames,
#                                      m1-release bf54d15f3); build 189's guard refused for it alone, 3 Dec 00:37 ET


def _sha(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def against(ref_dir, run_dir, revised=("hook",)):
    """A REVISION against the run it revises (owner PBX, 2 Dec 2026, 186b: "clips, order, words and host line identical
    to build 186; only the in-point of the opener, branding and outro differ"). From both runs' own records: the pin;
    the EDL (the revised clips' re-measured 9:16 layout aside); every cut (a revised clip's in point, fade, pad and their
    record aside; its out point too must match); the VO manifest and every voice stem byte for byte; both formats'
    parts in order with each talking head's first and last word. -> {pass, verdict, differences, revised}."""
    diffs, out = [], {}
    a, e1 = load(ref_dir, "PINNED_DECISION.json")
    b, e2 = load(run_dir, "PINNED_DECISION.json")
    diffs += [x for x in (e1, e2) if x]
    if a and b and a.get("pin_sha256") != b.get("pin_sha256"):
        diffs.append(f"the pin differs: {a.get('pin_sha256')} vs {b.get('pin_sha256')}")
    ea, e1 = load(ref_dir, "edl.json")
    eb, e2 = load(run_dir, "edl.json")
    diffs += [x for x in (e1, e2) if x]
    if ea and eb:
        def strip(edl):
            edl = json.loads(json.dumps(edl))
            for lab, seg in [("hook", edl.get("hook") or {})] + [(f"clip_{c.get('index', 0):02d}", c)
                                                                for c in edl.get("clips") or []]:
                if lab in revised:
                    seg.pop("vertical_layout", None)
            return edl
        if strip(ea) != strip(eb):
            keys = sorted(k for k in set(ea) | set(eb) if strip(ea).get(k) != strip(eb).get(k))
            diffs.append(f"the EDL differs beyond the revised clips' 9:16 layout: {keys}")
    ca, e1 = load(ref_dir, "cuts_final.json")
    cb, e2 = load(run_dir, "cuts_final.json")
    diffs += [x for x in (e1, e2) if x]
    if ca and cb:
        A, B = {c["clip_id"]: c for c in ca}, {c["clip_id"]: c for c in cb}
        if list(A) != list(B):
            diffs.append(f"the cut table's clips differ: {list(A)} vs {list(B)}")
        for cid in A:
            x, y = A[cid], B.get(cid) or {}
            skip = REVISABLE if cid in revised else ()
            bad = sorted(k for k in set(x) | set(y) if k not in skip and x.get(k) != y.get(k))
            if bad:
                diffs.append(f"{cid}: the cut differs in {bad}")
            if cid in revised and x.get("cut_in") != y.get("cut_in"):
                out[cid] = {k: [x.get(k), y.get(k)] for k in ("cut_in", "fade_in_ms", "lead_in_pad_s")}
    va, e1 = load(ref_dir, "vo_audio/VO_MANIFEST.json")
    vb, e2 = load(run_dir, "vo_audio/VO_MANIFEST.json")
    diffs += [x for x in (e1, e2) if x]
    if va and vb:
        if va != vb:
            diffs.append("the VO manifest differs (host line texts, voice, stems)")
        for k, v in va.items():
            if isinstance(v, dict) and v.get("stem_wav"):
                pa, pb = (os.path.join(d, "vo_audio", v["stem_wav"]) for d in (ref_dir, run_dir))
                if not (os.path.exists(pa) and os.path.exists(pb)) or _sha(pa) != _sha(pb):
                    diffs.append(f"the voice stem {v['stem_wav']} is not byte-identical")
    for fmt in ("16x9", "9x16"):
        ma, e1 = load(ref_dir, f"qa/concat_manifest_{fmt}.json")
        mb, e2 = load(run_dir, f"qa/concat_manifest_{fmt}.json")
        diffs += [x for x in (e1, e2) if x]
        if ma and mb:
            sa = [(g.get("label"), g.get("type"), g.get("first_word"), g.get("last_word")) for g in ma["segments"]]
            sb = [(g.get("label"), g.get("type"), g.get("first_word"), g.get("last_word")) for g in mb["segments"]]
            if sa != sb:
                diffs.append(f"{fmt}: the parts, their order or their edge words differ: {sa} vs {sb}")
    return {"pass": not diffs, "verdict": "PASS" if not diffs else f"FAILED: {FAILED}", "differences": diffs,
            "revised": out, "of": ref_dir}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--plan", required=True)
    ap.add_argument("--pin", required=True)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--against", default=None, help="a REVISION: the run it revises (against())")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    with open(a.pin, "rb") as f:
        raw = f.read()
    res = check(plan, json.loads(raw), a.run_dir, pin_bytes=raw)
    if a.against:
        res["against"] = against(a.against, a.run_dir)
        res["differences"] += res["against"]["differences"]
        res["pass"] = res["pass"] and res["against"]["pass"]
        res["verdict"] = "PASS" if res["pass"] else f"FAILED: {FAILED}"
    if a.out:
        with open(a.out, "w") as f:
            json.dump(res, f, indent=1, ensure_ascii=False)
    print(res["verdict"])
    for d in res["differences"]:
        print("  - " + d)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
