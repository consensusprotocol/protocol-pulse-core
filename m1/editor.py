#!/usr/bin/env python3
"""m1/editor.py: THE EPISODE'S EDITOR (the owner, PBX 3 Dec 2026 00:59 ET: "The system must independently select a
compelling story, construct a coherent editorial sequence ..."). ONE model call reads the line-ups m1/lineups.py
enumerated (free) and answers with up to three ranked choices (a line-up, its play order, alternates for every slot, the
closing line and two rewrites, the title, the caption, why) or an abstention with its reason. Software then checks each
choice against the enumeration (every alternate must make a line-up the enumerator accepted), puts the caption in the
owner's paste-ready form, and writes the choices in m1/write_manifest.py's form. A choice with no alternate for some slot
is refused HERE, before any paid step of the seal.
The editor (the execution owner, 3 Dec 01:45 ET, for the editor's choice only: "use the strongest OpenAI model the
builder's router already supports as the editor, with google:gemini-2.5-pro as the fallback if the OpenAI call fails"):
openai:gpt-6.1-sol first, then google:gemini-2.5-pro, through the builder's router and the spend day's one ledger
(PBX replenished the OpenAI balance at 01:42 ET; the owner: "gemini makes far less clever editorial choices"; the
Anthropic API stays unused). Which one answered is recorded on the choices and becomes the manifest's editor, which
every verdict avoids (Grok stays free to judge: the hook rating and the blind clips-alone verdict are Grok's alone,
rulings 115, 117).
  python3 -B m1/editor.py --lineups L.json --out CHOICES.json [--exclude EXCLUDE.json] [--deadline-at EPOCH]
      [--prompt-only]"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
EDITOR_CHAIN = ("openai:gpt-6.1-sol", "google:gemini-2.5-pro")     # the first that answers is the editor
FALLBACK_ONLY = EDITOR_CHAIN[1:]
EDITORS = {"openai:gpt-6.1-sol": {"by": "GPT-6.1 Sol (openai:gpt-6.1-sol), the episode's editor: one model call "
                                        "(m1/editor.py)", "vendor": "openai", "family": "gpt"},
           "google:gemini-2.5-pro": {"by": "Gemini 2.5 Pro (google:gemini-2.5-pro), the episode's editor (the fallback "
                                           "when the OpenAI call fails): one model call (m1/editor.py)",
                                     "vendor": "google", "family": "gemini"}}
ROLE, KIND = "angle_write", "m1_editor"           # the writer's role (its chain is replaced by the editor chain)
MAX_TOKENS, DEADLINE_S = 16000, 420
ATTEMPTS = ((7, EDITOR_CHAIN), (11, EDITOR_CHAIN), (7, FALLBACK_ONLY))   # another seed, then the fallback alone, only
#   while no answer was usable (an answer that cannot be read or holds no usable choice)
PER_STORY, MAX_STORIES, ALTS_SHOWN, MAX_CHOICES = 4, 6, 4, 3
CAPTION_MAX = 280


def ranked_candidates(lu, exclude=(), per_story=PER_STORY, max_stories=MAX_STORIES):
    """The enumeration (ranked by m1/lineups.py) -> (candidates, cuts, sets, rankpos, without_alternates). A candidate
    is one opener with one set of supporting clips (its first enumerated order) whose EVERY slot has an alternate (the
    owner: a manifest without alternates is refused before any paid step; such line-ups are counted, never shown); per
    story at most per_story, distinct openers first; excluded (story, opener, frozenset(support)) keys are left out.
    sets holds every enumerated key: alternates are computed over all of them, shown or not."""
    sets, cuts, rankpos, by_story, order = set(), {}, {}, {}, []
    for x in lu["lineups"]:
        key = (x["story"], x["ids"][0], frozenset(x["ids"][1:]))
        sets.add(key)
        for c in x["clips"]:
            cuts.setdefault(c["id"], dict(c, story=x["story"], headline=x["headline"]))
            rankpos.setdefault(c["id"], len(rankpos))
        if key in exclude:
            continue
        if x["story"] not in by_story:
            by_story[x["story"]] = {}
            order.append(x["story"])
        by_story[x["story"]].setdefault(key, x)
    out, without = [], 0
    for s in order:
        if len({c["story"] for c in out}) >= max_stories:
            break
        ok = []
        for k, x in by_story[s].items():
            al = alternates(sets, rankpos, s, k[1], list(x["ids"][1:]))
            if all(al.values()):
                ok.append((k, x, al))
            else:
                without += 1
        seen_h, pick = set(), []
        for item in ok:                                   # distinct openers first, then the rest in rank order
            if item[0][1] not in seen_h and len(pick) < per_story:
                pick.append(item)
                seen_h.add(item[0][1])
        for item in ok:
            if item not in pick and len(pick) < per_story:
                pick.append(item)
        for k, x, al in pick:
            out.append({"n": len(out) + 1, "story": s, "headline": x["headline"], "hook": x["ids"][0],
                        "support": list(x["ids"][1:]), "seconds": x["seconds"], "oldest_h": x["oldest_h"],
                        "no_line_ok": x["no_line_ok"], "rank": x["rank"], "alts": al})
    return out, cuts, sets, rankpos, without


def alternates(sets, rankpos, story, hook, support):
    """Per slot, the cuts that replace that slot alone and still make an enumerated line-up (channels, videos and the
    clips' seconds as the enumerator ruled), best rank first -> {"opener": [...], <support id>: [...]}."""
    sup = frozenset(support)
    out = {"opener": sorted({h for s, h, r in sets if s == story and r == sup and h != hook}, key=rankpos.get)}
    for c in support:
        others = sup - {c}
        out[c] = sorted({y for s, h, r in sets if s == story and h == hook and others <= r and len(r) == len(sup)
                         for y in r - others if y != c}, key=rankpos.get)
    return out


def caption_form(text):
    """The owner's paste-ready caption (PBX 3 Dec 2026): normal capitalization, no colons, no semicolons, no dashes,
    no bullets, one unbroken line per paragraph. -> (text, [repairs made]). Repairs are mechanical and recorded."""
    rep = []
    paras = [p for p in re.split(r"\n\s*\n", (text or "").strip()) if p.strip()]
    fixed = []
    for p in paras:
        lines = [ln.strip() for ln in p.splitlines() if ln.strip()]
        if len(lines) > 1:
            rep.append("lines of one paragraph joined")
        out = []
        for ln in lines:
            m = re.match(r"^(?:[-*•‣◦⁃]|\d+[.)])\s+", ln)
            if m:
                rep.append("a bullet removed")
                ln = ln[m.end():]
            out.append(ln)
        p = " ".join(out)
        for pat, sub, what in ((r"\s*[‒–—―]\s*", ", ", "a dash"), (r"\s+-+\s+", ", ", "a dash"),
                               (r"(?<=\w)-(?=\w)", " ", "a hyphen"), (r"\s*;\s*", ", ", "a semicolon"),
                               (r"\s*:\s*", ", ", "a colon"), (r"\s*-+\s*", " ", "a dash")):
            p2 = re.sub(pat, sub, p)
            if p2 != p:
                rep.append(f"{what} replaced")
                p = p2
        p = re.sub(r"\s{2,}", " ", p).strip()
        if p and (p == p.lower() or p == p.upper()):
            rep.append("capitalization normalized")
            p = p.lower()
            p = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), p)
            p = re.sub(r"\bi\b", "I", p)
            p = re.sub(r"\bbitcoin\b", "Bitcoin", p)
        fixed.append(p)
    return "\n\n".join(fixed), sorted(set(rep))


STANDARD = """TASK
You are the editor of Pulse Check, a short daily Bitcoin news video for the owner's channel. A video plays three clips of
other creators' own words back to back: an opener that makes a viewer stay, then two supporting clips, then (optionally)
one closing line spoken in the owner's cloned voice, then the credits. Software has already enumerated every line-up the
current pool allows (each clip at most 20 seconds, one clip a channel and a video, never a clip already delivered, the
clips' seconds fit the length). Your job is the editorial choice.

TONE
Factual and confident. Judge only from the words given here. Never invent facts, numbers, names or roles. If you are
unsure a line-up is good enough, say so in "why".

THE OWNER'S STANDARD (the owner's own words)
- "Select a compelling story, construct a coherent editorial sequence."
- "Prefer three independent channels."
- "Every second must earn its place. Duration is an editorial preference, not an arbitrary obstacle."
- "Use ordinary editorial judgment for legitimate conditional assertions and contextual disagreements. Do not compromise
  factual accuracy, attribution or the speaker's intended meaning."
- "An abstention is permissible when genuinely suitable material is unavailable."

WHAT THE AUTOMATED CHECKS AFTER YOU TEST (choose what will pass them)
1. The opener heard alone, with no context: a complete, striking thought a viewer understands at once, said as the
   speaker's own view (not reading out or mocking someone else's view, not a bare question).
2. Each clip alone: a complete thought, the speaker's own position, not an ad read or a sponsor mention.
3. The clips heard together blind, with no narration: one through-line a viewer can follow from the opener to the last
   clip; each clip adds something new; the order makes sense.
4. The title, the caption and the closing line say only what the clips support: no number, name, quote, role or claim
   the clips do not state; no person or show named as saying something unless that person or show speaks in a clip (it
   is safest to state the idea itself); a clip that hedges keeps its hedge; never five or more words in a row copied
   from a clip (use the clips' meaning and vocabulary in your own sentence).
5. The closing line: ONE sentence of 8 to 20 words in the host's voice that gives the viewer the takeaway the clips
   together support, adding something rather than restating a clip. Give it and two rewrites (also 8 to 20 words each);
   the first that passes the checks is voiced, and if none passes the video plays without a closing line.

THE CAPTION (the owner pastes it as written)
- Normal capitalization (sentence case; Bitcoin capitalized as a name).
- No colons, no semicolons, no dashes or hyphens of any kind, no bullets, no emoji, no hashtags.
- One or two short paragraphs, each a single unbroken line; at most 280 characters in all.
THE TITLE: at most 60 characters, normal capitalization, a plain statement of what the clips together say."""

INSTRUCTIONS = """INSTRUCTIONS
1. Read every story's cuts and line-ups below.
2. Decide whether any line-up makes a compelling, coherent video under the owner's standard.
3. Rank up to three choices, best first. Make the second and third different line-ups (from a different story when one
   is as good), so a refusal by the checks can fall back to them.
4. For each choice give: the line-up number; the play order of its two supporting clips (their labels); for EVERY slot
   (the opener and each supporting clip) one or two alternates taken from that slot's listed alternates, best first (an
   alternate replaces only its own slot if the checks refuse the pick); the closing line and two rewrites; the title;
   the caption; and why (two or three sentences: the story, the through-line, why this order).
5. If no line-up is good enough, abstain and say why.

OUTPUT: one JSON object only, no other text. Either
{"decision": "choose", "choices": [{"lineup": 3, "order": ["B4", "B7"], "alternates": {"opener": ["B2"], "B4": ["B9"],
 "B7": ["B8", "B3"]}, "closing": ["...", "...", "..."], "title": "...", "caption": "...", "why": "..."}]}
or
{"decision": "abstain", "why": "..."}

REMINDER: choose only listed line-ups and listed alternates (by label); give every slot at least one alternate when any
is listed; the caption has no colons, semicolons, dashes, hyphens or bullets; never state anything the clips do not say."""


def prompt_of(lu, cands, cuts, rankpos, refused_notes):
    """-> (prompt, labels {label: cut id}, alts {n: {slot: [labels]}})."""
    labels, by_cut = {}, {}
    stories = []
    for c in cands:
        if c["story"] not in stories:
            stories.append(c["story"])
    parts = [STANDARD, "", f"THE POOL (read {lu['clock'][:16]} UTC; clips at most {lu['window_h']:g} hours old)"]
    tail = float(lu["tail_s"])                     # m1/lineups.py's package.FINAL_TAIL_S (credits, outro, edges)
    alts = {}
    for i, s in enumerate(stories):
        letter = chr(ord("A") + i)
        cs = [c for c in cands if c["story"] == s]
        need = []
        for c in cs:
            alts[c["n"]] = {k: v[:ALTS_SHOWN] for k, v in c["alts"].items()}
            need += [c["hook"], *c["support"], *[y for v in alts[c["n"]].values() for y in v]]
        for cid in sorted(set(need), key=rankpos.get):
            if cid not in by_cut:
                lab = f"{letter}{len([v for v in by_cut.values() if v.startswith(letter)]) + 1}"
                by_cut[cid] = lab
                labels[lab] = cid
        parts += ["", f"STORY {letter}: {cs[0]['headline']}", "  Cuts (label: channel, video, age, seconds, words):"]
        for cid in sorted({x for x in need}, key=lambda x: int(by_cut[x][1:])):
            c = cuts[cid]
            parts.append(f"  [{by_cut[cid]}] {c['channel']}, video {c['video']}, {c['age_h']} h old, {c['s']} s: "
                         f"\"{c['text']}\"")
        parts.append("  Line-ups (number: opener, then the two supporting clips; seconds of clips; the video's length "
                     "with no closing line, about):")
        for c in cs:
            a = alts[c["n"]]
            alt_s = "; ".join([f"opener: {', '.join(by_cut[x] for x in a['opener']) or 'none'}"] +
                              [f"for {by_cut[k]}: {', '.join(by_cut[x] for x in a[k]) or 'none'}" for k in c["support"]])
            parts.append(f"  #{c['n']}: {by_cut[c['hook']]}, then {' and '.join(by_cut[x] for x in c['support'])} "
                         f"({c['seconds']} s of clips, about {c['seconds'] + tail:.0f} s with no closing line); "
                         f"alternates {alt_s}")
    if refused_notes:
        parts += ["", "ALREADY REFUSED BY THE CHECKS IN THIS RUN (do not choose these line-ups again):"]
        parts += [f"- {x}" for x in refused_notes]
    parts += ["", INSTRUCTIONS]
    return "\n".join(parts), labels, {n: {k: [by_cut[x] for x in v] for k, v in a.items()} for n, a in alts.items()}


def parse_answer(text):
    """The model's JSON object (code fences and text around it tolerated) -> dict. Raises ValueError."""
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        raise ValueError("no JSON object in the answer")
    d = json.loads(t[i:j + 1])
    if not isinstance(d, dict) or d.get("decision") not in ("choose", "abstain"):
        raise ValueError("decision must be 'choose' or 'abstain'")
    return d


def check_choice(ch, cands, labels, alts, window_h, editor):
    """One answered choice -> (the write_manifest choice, None) or (None, why refused). Alternates: only the listed
    ones count; a slot the editor left without one takes the best listed one (recorded); a slot with none listed at all
    refuses the choice before any paid step (the owner: a manifest without alternates is refused)."""
    by_n = {c["n"]: c for c in cands}
    try:
        c = by_n[int(ch.get("lineup"))]
    except (TypeError, ValueError, KeyError):
        return None, f"line-up {ch.get('lineup')!r} is not one of the listed line-ups"
    sup_labels = {next(k for k, v in labels.items() if v == x) for x in c["support"]}
    order = [str(x) for x in (ch.get("order") or [])]
    if set(order) != sup_labels or len(order) != len(sup_labels):
        order = [next(k for k, v in labels.items() if v == x) for x in c["support"]]
        filled = ["the play order was not the line-up's clips: the enumerated order kept"]
    else:
        filled = []
    given = ch.get("alternates") if isinstance(ch.get("alternates"), dict) else {}
    slots = []
    for slot_key, pick_label in [("opener", next(k for k, v in labels.items() if v == c["hook"]))] + \
            [(lab, lab) for lab in order]:
        listed = alts[c["n"]]["opener" if slot_key == "opener" else labels[slot_key]]
        want = [str(x) for x in (given.get(slot_key) or given.get(labels.get(slot_key, ""), []) or [])]
        keep = [x for x in want if x in listed][:2]
        if not keep and listed:
            keep = listed[:1]
            filled.append(f"slot {slot_key}: no listed alternate given, the best listed one taken ({keep[0]})")
        if not keep:
            return None, f"line-up #{c['n']}: slot {slot_key} has no alternate in the enumeration (refused before " \
                         f"any paid step)"
        slots.append({"pick": labels[pick_label], "alternates": [labels[x] for x in keep]})
    closing = [str(x).strip() for x in (ch.get("closing") or []) if str(x).strip()][:3]
    title = str(ch.get("title") or "").strip()
    if not closing or not title or not str(ch.get("caption") or "").strip():
        return None, f"line-up #{c['n']}: the closing line, the title or the caption is missing"
    caption, repairs = caption_form(str(ch["caption"]))
    return {"story": c["story"], "headline": c["headline"], "candidate": c["n"], "slots": slots, "bridges": {},
            "closing": closing, "title": title, "caption": caption, "caption_as_written": str(ch["caption"]),
            "caption_repairs": repairs, "why": str(ch.get("why") or "").strip() or "(no reason given)",
            "window_h": window_h, "editor": editor, "filled_by_software": filled}, None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lineups", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude", default=None, help="JSON: {\"keys\": [[story, opener, [support ids]]], \"notes\": []}")
    ap.add_argument("--deadline-at", type=float, default=None)
    ap.add_argument("--prompt-only", action="store_true", help="write the prompt beside --out; no call")
    a = ap.parse_args(argv)
    with open(a.lineups) as f:
        lu = json.load(f)
    ex = {"keys": [], "notes": []}
    if a.exclude and os.path.exists(a.exclude):
        with open(a.exclude) as f:
            ex = json.load(f)
    exclude = {(k[0], k[1], frozenset(k[2])) for k in ex.get("keys") or []}
    cands, cuts, sets, rankpos, without = ranked_candidates(lu, exclude)
    rec = {"schema": "pp.m1.choices/1", "lineups": os.path.abspath(a.lineups), "window_h": lu["window_h"],
           "clock": lu["clock"], "editor_chain": list(EDITOR_CHAIN), "answered_by": None, "candidates": len(cands),
           "excluded": len(exclude), "without_alternates": without, "decision": None, "choices": [], "refused": [], "calls": []}
    if not cands:
        rec.update(decision="abstain", no_call=True, why=f"no line-up with an alternate for every slot in the "
                   f"enumeration ({without} without one; {len(exclude)} refused in this run)")
        _write(a.out, rec)
        print(f"EDITOR: no line-up to judge: abstain (no call); {a.out}")
        return 0
    prompt, labels, alts = prompt_of(lu, cands, cuts, rankpos, ex.get("notes") or [])
    rec["prompt_sha256"] = hashlib.sha256(prompt.encode()).hexdigest()
    with open(a.out + ".prompt.txt", "w", encoding="utf-8") as f:
        f.write(prompt)
    if a.prompt_only:
        print(f"EDITOR: prompt only ({len(prompt)} characters, {len(cands)} line-ups): {a.out}.prompt.txt")
        return 0
    sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                    os.path.join(REPO, "tests", "package", "lean")]
    import proof_ledger as PLD
    if a.deadline_at is not None:
        PLD.arm_deadline(a.deadline_at)
    router = PLD.build_router("heimdall_first", None, None)
    router.deadline_at = a.deadline_at
    answer = None
    for seed, chain in ATTEMPTS:
        if rec["answered_by"] in FALLBACK_ONLY and chain == FALLBACK_ONLY:
            break                                    # the fallback already answered: no third ask of it
        t = time.time()
        try:
            r = router.call(ROLE, prompt, max_tokens=MAX_TOKENS, seed=seed, deadline_s=DEADLINE_S, kind=KIND,
                            _names=list(chain))
        except Exception as e:                       # noqa: BLE001 (no answer: the stage fails; the launcher decides)
            rec["calls"].append({"seed": seed, "chain": list(chain), "error": f"{type(e).__name__}: {str(e)[:400]}",
                                 "seconds": round(time.time() - t, 1)})
            if answer is None and not any(c.get("backend") for c in rec["calls"]):
                rec["error"] = rec["calls"][-1]["error"]
                _write(a.out, rec)
                print(f"EDITOR: NO ANSWER: {rec['error']}")
                return 3
            continue
        tried = [list(x) for x in (getattr(r, "tried", None) or []) if isinstance(x, (list, tuple))]
        call = {"seed": seed, "chain": list(chain), "backend": r.backend, "usd": getattr(r, "usd", None),
                "seconds": round(time.time() - t, 1), "recorded": getattr(r, "record_path", None),
                "served_from_recording": bool(getattr(r, "cached", False)),
                "before_it": [{"backend": x[0], "why": str(x[1])[:300]} for x in tried if len(x) > 1]}
        rec["calls"].append(call)
        rec["answered_by"] = r.backend
        with open(f"{a.out}.answer{len(rec['calls'])}.txt", "w", encoding="utf-8") as f:
            f.write(r.text or "")
        try:
            answer = parse_answer(r.text)
        except (ValueError, json.JSONDecodeError) as e:
            call["unusable"] = f"{type(e).__name__}: {e}"
            answer = None
            continue
        if answer["decision"] == "abstain":
            break
        editor = EDITORS.get(r.backend) or {"by": f"{r.backend}, the episode's editor (m1/editor.py)",
                                            "vendor": r.vendor, "family": getattr(r, "family", None) or r.vendor}
        got = [check_choice(ch, cands, labels, alts, lu["window_h"], editor) for ch in (answer.get("choices") or [])
               if isinstance(ch, dict)][:MAX_CHOICES]
        rec["choices"] = [x for x, _ in got if x]
        rec["refused"] = [w for _, w in got if w]
        if rec["choices"]:
            break
        call["unusable"] = f"no usable choice: {rec['refused']}"
        answer = None
    usable = next((c for c in reversed(rec["calls"]) if c.get("backend") and not c.get("unusable")), None)
    rec["editor_note"] = (f"{usable['backend']} answered" + (
        f" (the fallback: {'; '.join(x['backend'] + ' ' + x['why'] for x in usable['before_it'])})"
        if usable.get("before_it") else "")) if usable else None
    if answer is None or (answer["decision"] == "choose" and not rec["choices"]):
        rec["decision"] = "unusable"
        rec["why"] = "; ".join(c.get("unusable", "") for c in rec["calls"])
        _write(a.out, rec)
        print(f"EDITOR: UNUSABLE ANSWER: {rec['why'][:400]}")
        return 4
    rec["decision"] = answer["decision"]
    if answer["decision"] == "abstain":
        rec["why"] = str(answer.get("why") or "").strip() or "(no reason given)"
    _write(a.out, rec)
    for i, ch in enumerate(rec["choices"]):
        _write(f"{os.path.splitext(a.out)[0]}_choice{i + 1}.json", ch)
    usd = sum(float(c.get("usd") or 0) for c in rec["calls"])
    print(f"EDITOR: {rec['decision'].upper()}: {len(rec['choices'])} choice(s), {len(rec['refused'])} refused; "
          f"${usd:.4f}; {a.out}" + (f"; why: {rec['why'][:300]}" if rec["decision"] == "abstain" else ""))
    return 0


def _write(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False)
    os.replace(tmp, path)


if __name__ == "__main__":
    sys.exit(main())
