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
import functools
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
MAX_TOKENS, DEADLINE_S = 6000, 420              # the execution owner, 9 Dec 2026 20:40 ET (item 2, option (b)):
#   the router reserves a call's upper bound before sending it; at 16000 gpt-6.1-sol's bound was $2.70 and build 197's
#   24 h call was refused at $2.34 of room. Its answers on record used 1,244-2,347 output tokens, reasoning included
#   (13 calls, builds 190-197); the fallback's own floor (gemini-2.5-pro min_out 8000) is unchanged
ATTEMPTS = ((7, EDITOR_CHAIN), (11, EDITOR_CHAIN), (7, FALLBACK_ONLY))   # another seed, then the fallback alone, only
#   while no answer was usable (an answer that cannot be read or holds no usable choice)
PER_STORY, MAX_STORIES, ALTS_SHOWN, ALTS_WANTED, MAX_CHOICES = 4, 8, 4, 2, 3
CAPTION_MAX = 280
JOINS = ("hook -> clip_01", "clip_01 -> clip_02")      # m1/seal_manifest.JOIN_NAMES of a three-clip line-up


@functools.lru_cache(maxsize=65536)
def words_sha(text):
    """The words a supporting clip is heard after, as a refusal in context is keyed (the execution owner, 9 Dec 2026
    22:50 ET, A.2: "the exact cut, role, predecessor word hash, rule version and reason"): sha256 of the text's canon
    tokens, 16 hex. None when there are no words: unknown words are never matched, so a pair with them stays unmeasured,
    never refused."""
    t = str(text or "").strip()
    if not t:
        return None
    try:
        import canon
    except ImportError:
        sys.path.insert(0, os.path.join(REPO, "pipeline"))
        import canon
    return hashlib.sha256(" ".join(canon.canon_tokens(t)).encode()).hexdigest()[:16]


def refused_index(exclude, role=None):
    """The episode's refusals (m1/episode.py: every cut a check refused with an answer, recorded in an earlier seal or
    in this run) -> {exact cut id: {"any": [entry], "opener": [entry], "after": {predecessor words sha: [entry]}}}.
    THE EXECUTION OWNER, 9 Dec 2026 22:50 ET (the audit's finding A.2; it supersedes the 3 Dec (A) rule that also left
    out the refused cut's source moment and every overlapping span): a refusal refuses the EXACT cut only, in the
    scope its check judged: "any" (a refusal that holds in every role after any words: NOT_OWN_SINCERE, RETRACTION, a
    lock hold, the out edge, cuttability, the visual check, a step-A code other than a referent or a condition), "opener"
    (the hook's own checks; step A asked ALONE that failed only on a referent or a condition outside the clip), "after"
    (step A asked after a predecessor that failed only on a referent or a condition: refused after THOSE words only, so
    a support refused after A is unmeasured after C). An "after" refusal whose predecessor words are not known is no
    refusal at all (unmeasured). role: kept for the callers' old signature; the role is asked in is_refused."""
    out = {}
    for x in (exclude or {}).get("moments") or []:
        cut = x.get("cut")
        if not cut:
            continue
        e = out.setdefault(cut, {"any": [], "opener": [], "after": {}})
        sc = x.get("scope") or "any"
        if sc == "opener":
            e["opener"].append(x)
        elif sc == "after":
            if x.get("pred"):
                e["after"].setdefault(x["pred"], []).append(x)
        else:
            e["any"].append(x)
    return out


def is_refused(c, idx, role="clip", pred=None):
    """Is this exact cut refused in this role, after these words (pred: words_sha of the clip before it; None for an
    opener or unknown words)? A.2: the exact cut only (never its source moment or an overlapping span); "any" in every
    role; "opener" as an opener only; "after" as a supporting clip after the same words only."""
    e = (idx or {}).get((c or {}).get("id")) if isinstance(idx, dict) else None
    if not e:
        return False
    if e["any"]:
        return True
    if role == "opener":
        return bool(e["opener"])
    return pred is not None and pred in e["after"]


def overlaps(c, spans):
    if c.get("start") is None or c.get("end") is None:
        return False
    a, b = float(c["start"]), float(c["end"])
    return any(a < y and x < b for x, y in spans.get(c.get("video"), ()))


def same_moment(c, d):
    """Two cuts of one source moment, or overlapping spans of one video: never each other's alternate (3 Dec, B: "an
    alternate that is the same moment with a longer span is not an alternate")."""
    if (c.get("source") or c["id"]) == (d.get("source") or d["id"]):
        return True
    if c.get("video") != d.get("video") or d.get("start") is None or d.get("end") is None:
        return False
    return overlaps(c, {d["video"]: [(float(d["start"]), float(d["end"]))]})


def assign_alternates(options, want=ALTS_WANTED):
    """Build 194: a cut is a candidate in ONE slot only. options: per slot, its alternates in preference order (the
    editor's first, then the listed) -> per slot up to `want` alternates, no cut in two slots, every slot one at least
    (a small search: the first workable choice of each slot in slot order), the rest added in slot order; or None when
    no slot-by-slot distinct choice exists (a manifest without alternates is refused before any paid step)."""
    n, first = len(options), [None] * len(options)

    def solve(i, used):
        if i == n:
            return True
        for x in options[i]:
            if x not in used:
                first[i] = x
                if solve(i + 1, used | {x}):
                    return True
        return False
    if not solve(0, frozenset()):
        return None
    out, used = [[x] for x in first], set(first)
    for i in range(n):
        for x in options[i]:
            if len(out[i]) < want and x not in used:
                out[i].append(x)
                used.add(x)
    return out


def _epoch(iso):
    try:
        return datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def ranked_candidates(lu, exclude=None, per_story=PER_STORY, max_stories=MAX_STORIES, need_alternates=True):
    """The enumeration (ranked by m1/lineups.py) -> (candidates, cuts, sets, rankpos, without_alternates). A candidate
    is one opener with one set of supporting clips (its first enumerated order) whose EVERY slot has an alternate from
    another moment (the owner: a manifest without alternates is refused before any paid step; such line-ups are
    counted, never shown); per story at most per_story, distinct openers first. need_alternates=False: THE BANK ROUTE
    (the execution owner, 11 Dec 2026 17:50 ET, item 2: "for the bank route an alternate is not required (every clip
    already passed every per-clip check; a failed pair check simply moves on to the next bank line-up)"): a line-up
    with no slot-by-slot alternate is still counted in without_alternates, and shown too. Left out: refused line-up keys, every
    line-up holding a cut refused in its role after the clip before it (refused_index, A.2: the exact cut), every line-up
    outside exclude["only"] when it is given (D, 9 Dec 2026 22:50 ET: the screen's survivors), and every line-up of a
    story this acceptance already delivered (assignment Phase 3: each episode on a different current story; the
    pool's story id, exclude["delivered"] entries marked "acceptance"). Stories in order of their
    size in the pool, then their recency (the execution owner, 3 Dec, D: size and recency shown, never a rule). sets
    holds every enumerated key: alternates are computed over all of them, shown or not. THE CROSS-STORY LINE-UPS (Job 2,
    the execution owner, 10 Dec 2026 07:50 ET: "cross candidates compete INSIDE PER_STORY and MAX_STORIES, never on
    top"): m1/lineups.py puts them under one story key of their own (lineups.CROSS, a stories entry marked "cross"),
    so the group counts as ONE story of max_stories and shows at most per_story line-ups, ordered, ranked and given
    alternates like any other story; its alternates are kept related (related_only), and a cross-story line-up that
    draws on a story this acceptance already delivered is left out like that story's own line-ups. ITS PLACE (the
    execution owner, 10 Dec 2026 10:40 ET: "the CROSS group must only ADD, never displace"): after EVERY one-story story,
    whatever its evidence, so it fills only a story slot the one-story stories leave free under max_stories, never one
    beyond it (the short list and the request never grow); the one-story stories, their order and their line-ups are
    what they would be without it."""
    exclude = exclude or {}
    if exclude.get("survivors") is not None:              # D: the screen's survivors, as screened
        return survivor_candidates(lu, exclude["survivors"], exclude)
    rel = cross_related(lu)                               # Job 2: {cross story key: {opener: {related supports}}}
    keys_ex = {(k[0], k[1], frozenset(k[2])) for k in exclude.get("keys") or []}
    only = {(k[0], k[1], frozenset(k[2])) for k in exclude.get("only") or []}   # D: the screen's survivors only
    idx = refused_index(exclude)
    series = {x.get("story_id") for x in exclude.get("delivered") or [] if x.get("acceptance") and x.get("story_id")}
    sets, cuts, rankpos, by_story, order = set(), {}, {}, {}, []
    for x in lu["lineups"]:
        key = (x["story"], x["ids"][0], frozenset(x["ids"][1:]))
        sets.add(key)
        for c in x["clips"]:
            cuts.setdefault(c["id"], dict(c, story=x["story"], headline=x["headline"]))
            rankpos.setdefault(c["id"], len(rankpos))
        if key in keys_ex or x["story"] in series or lineup_refused(x["clips"], idx) or (only and key not in only) or \
                (x.get("cross") and series & set(x["cross"].get("stories") or ())):
            continue                                      # series: a story this acceptance already delivered
        if x["story"] not in by_story:
            by_story[x["story"]] = {}
            order.append(x["story"])
        by_story[x["story"]].setdefault(key, x)
    stats = lu.get("stories") or {}
    ev = exclude.get("evidence") or {}
    score = {k: evidence_score([k[1], *x["ids"][1:]], ev) for st in by_story for k, x in by_story[st].items()} \
        if ev else {}
    best = {st: max((score.get(k, 0) for k in by_story[st]), default=0) for st in by_story}
    order.sort(key=lambda st: (st in rel,                 # 10 Dec 10:40 ET: a cross-story group after every one-story
                               #   story (it fills only a slot they leave free)
                               -best.get(st, 0),          # (2), 9 Dec 23:30 ET: a story with recorded passes first
                               -int((stats.get(st) or {}).get("moments_in_pool") or 0),
                               -_epoch((stats.get(st) or {}).get("generated_at"))))
    index = set_index(sets)                               # once: never a scan of every key for every line-up
    out, without = [], 0
    for s in order:
        if len({c["story"] for c in out}) >= max_stories:
            break
        ok = []
        for k, x in sorted(by_story[s].items(), key=lambda kx: (bool(kx[1].get("short_flag")),  # the walk (10 Dec
                                                                 -score.get(kx[0], 0))):  # 02:05 ET): a line-up under
            #   36.7 s of clips seals only with no closing line (the owner's 2 Dec rule as the seal applies it), so it
            #   comes after the ones that can carry one; (2): recorded passes first
            al = alternates(sets, rankpos, s, k[1], list(x["ids"][1:]), cuts, idx, index=index)
            if s in rel:                                  # Job 2: a cross-story line-up's alternates stay related
                al = related_only(al, k[1], rel[s])
            if assign_alternates([al["opener"], *[al[y] for y in x["ids"][1:]]]) is not None:
                ok.append((k, x, al))
            else:
                without += 1
                if not need_alternates:                   # the bank route (17:50 ET): no alternate needed
                    ok.append((k, x, al))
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
                        "no_line_ok": x["no_line_ok"], "rank": x["rank"], "alts": al,
                        "evidence": score.get(k, 0), "short_flag": bool(x.get("short_flag")),
                        **({"cross": x["cross"]} if x.get("cross") else {})})
    return out, cuts, sets, rankpos, without


def cross_related(lu):
    """Job 2: the enumeration's cross-story groups (m1/lineups.py: a stories entry marked "cross", its "related" map:
    each kept opener and the supporting clips its condition relates to it) -> {story key: {opener: {support ids}}}."""
    return {sid: {o: set(v or ()) for o, v in (st.get("related") or {}).items()}
            for sid, st in (lu.get("stories") or {}).items() if isinstance(st, dict) and st.get("cross")}


def related_only(al, hook, related):
    """Job 2: a cross-story line-up's alternates, kept related. An opener alternate already makes an enumerated
    cross-story line-up with the picks (each pick is related to it); a supporting slot keeps only the alternates
    related to EVERY opener candidate (the pick and each opener alternate: related[opener], m1/lineups.py's condition),
    so whichever candidates play, every opener-to-support pair meets the condition -> the alternates, filtered."""
    ok = None
    for o in [hook, *(al.get("opener") or [])]:
        ok = set(related.get(o) or ()) if ok is None else ok & set(related.get(o) or ())
    return {k: (list(v) if k == "opener" else [y for y in v if y in (ok or set())]) for k, v in al.items()}


def _merged(screened, enumerated, picks):
    """A survivor slot's alternates: the screened ones first, then the enumeration's, never a pick, each once."""
    out = []
    for y in list(screened or []) + list(enumerated or []):
        if y not in out and y not in picks:
            out.append(y)
    return out


def survivor_candidates(lu, survivors, exclude=None):
    """D (the execution owner, 9 Dec 2026 22:50 ET: "the editor's one call on what survives"): the line-ups the screen
    passed before the editor was asked (launch._screen_short_list: every pick PASSED; a slot may hold a cut of the
    story's playable ones put in by the fillers, which no enumerated line-up holds) as the editor's candidates, each
    with the alternates the screen kept for it -> ranked_candidates' tuple (candidates, cuts, sets, rankpos, 0); a
    survivor of a story this acceptance already delivered, or holding a cut unknown to the enumeration, is left out."""
    exclude = exclude or {}
    series = {x.get("story_id") for x in exclude.get("delivered") or [] if x.get("acceptance") and x.get("story_id")}
    cuts, rankpos = {}, {}
    for x in lu.get("lineups") or []:
        for c in x["clips"]:
            cuts.setdefault(c["id"], dict(c, story=x["story"], headline=x["headline"]))
            rankpos.setdefault(c["id"], len(rankpos))
    for sid, st in (lu.get("stories") or {}).items():
        for c in st.get("playable") or []:
            cuts.setdefault(c["id"], dict(c, story=sid, headline=st.get("headline")))
            rankpos.setdefault(c["id"], len(rankpos))
    sets = {(x["story"], x["ids"][0], frozenset(x["ids"][1:])) for x in lu.get("lineups") or []}
    index, idx = set_index(sets), refused_index(exclude)
    rel = cross_related(lu)
    out = []
    for ch in survivors:
        ids = [s_["pick"] for s_ in ch["slots"]]
        if ch.get("story") in series or not ids or any(x not in cuts for x in ids):
            continue
        # build 200 (10 Dec 2026): the screen refuses the alternates it fails, so a survivor can come with none, and
        # the editor's rule (a slot without an alternate is refused before any paid step) refused its every answer:
        # each slot keeps its screened alternates first, then the enumeration's (alternates(): never a cut refused in
        # that role after the clip before it, never the pick's own moment), as the editor-first order always offered
        enum = alternates(sets, rankpos, ch["story"], ids[0], ids[1:], cuts, idx, index=index)
        alts = {"opener": _merged(ch["slots"][0].get("alternates"), enum.get("opener"), ids)}
        for s_ in ch["slots"][1:]:
            alts[s_["pick"]] = _merged(s_.get("alternates"), enum.get(s_["pick"]), ids)
        if ch["story"] in rel:                            # Job 2: a cross-story survivor's alternates stay related
            alts = related_only(alts, ids[0], rel[ch["story"]])
        out.append({"n": len(out) + 1, "story": ch["story"], "headline": ch.get("headline") or cuts[ids[0]].get("headline"),
                    "hook": ids[0], "support": ids[1:], "seconds": round(sum(float(cuts[x].get("s") or 0) for x in ids), 2),
                    "oldest_h": max(float(cuts[x].get("age_h") or 0) for x in ids), "no_line_ok": False, "rank": 0,
                    "alts": alts, "screened": True})
    return out, cuts, set(), rankpos, 0


def evidence_score(ids, evidence):
    """THE RANKING'S EVIDENCE (the execution owner, 9 Dec 2026 23:30 ET, (2): "a line-up with recorded passing evidence
    reaches the short list"): per cut of the line-up (ids, opener first), the checks recorded as PASSED for that exact
    cut in its role (the hook bar for the opener only; step A alone for the opener, alone or after this line-up's own
    predecessor for a supporting clip), counted once each -> int. It orders; it never removes (removal is the
    registry's, A.2). evidence: episode.recorded_evidence."""
    score = 0
    for i, x in enumerate(ids):
        got = set()
        for r in (evidence or {}).get(x) or []:
            if r.get("verdict") != "PASS":
                continue
            c = r.get("check")
            if c == "hook" and i:
                continue
            if c == "step_a" and r.get("after") and (i == 0 or r["after"] != ids[i - 1]):
                continue
            got.add(c)
        score += len(got)
    return score


CONTROL_RATE, CONTROL_MAX = 0.07, 40     # (3), the execution owner, 9 Dec 2026 22:50 ET (F): 5-10 % of the line-ups
#   the short list left out, frozen before any label, the probabilities recorded


def control_sample(lu, exclude, cands, seed, rate=CONTROL_RATE, cap=CONTROL_MAX):
    """THE CONTROLS (F: "sample 5-10 percent of low-ranked candidates across score bands, channels and roles, draw
    frozen before labels, sampling probabilities recorded, so lost viable clips can be estimated"): every line-up the
    registry leaves standing (A.2) that the short list (cands) does not show, in strata of evidence band (0, 1-4, 5+),
    opener channel and story; each drawn by a hash of (seed, its key) below its stratum's probability (rate, or one in
    the stratum's size when that is more: a small stratum still has a draw), so the draw is the same whenever it is
    asked and never depends on a label. -> [{key, story, ids, band, channel, p}] (at most cap, the lowest hashes first:
    their probabilities stay as drawn). Labels come later and only from recorded answers (no paid label is asked)."""
    exclude = exclude or {}
    idx, ev = refused_index(exclude), exclude.get("evidence") or {}
    keys_ex = {(k[0], k[1], frozenset(k[2])) for k in exclude.get("keys") or []}
    shown = {(c["story"], c["hook"], frozenset(c["support"])) for c in cands}
    pop, seen = {}, set()
    for x in lu.get("lineups") or []:
        key = (x["story"], x["ids"][0], frozenset(x["ids"][1:]))
        if key in seen or key in shown or key in keys_ex or lineup_refused(x["clips"], idx):
            continue
        seen.add(key)
        sc = evidence_score(x["ids"], ev)
        band = "0" if sc == 0 else "1-4" if sc < 5 else "5+"
        pop.setdefault((band, x["clips"][0].get("channel"), x["story"]), []).append((key, x, band))
    drawn = []
    for stratum, items in pop.items():
        p = min(1.0, max(rate, 1.0 / len(items)))
        for key, x, band in items:
            h = int(hashlib.sha256(json.dumps([seed, key[0], key[1], sorted(key[2])]).encode()).hexdigest()[:12], 16)
            u = h / float(16 ** 12)
            if u < p:
                drawn.append((u, {"key": [key[0], key[1], sorted(key[2])], "story": x["story"], "ids": x["ids"],
                                  "band": band, "channel": x["clips"][0].get("channel"), "p": round(p, 6)}))
    drawn.sort(key=lambda t: t[0])
    return [d for _, d in drawn[:cap]]


def lineup_refused(clips, idx):
    """A.2: a line-up (its cuts in play order) holds a refused cut: the opener in the opener's role, each supporting
    clip after the words of the clip before it."""
    return any(is_refused(c, idx, "opener" if i == 0 else "clip", None if i == 0 else words_sha(clips[i - 1].get("text")))
               for i, c in enumerate(clips))


def set_index(sets):
    """The enumerated line-up keys {(story, opener, support set)} indexed for alternates() -> ({(story, support set):
    {openers}}, {(story, opener): [support sets]}). Build 196: the 48 h editor spent 13 min 04 s of its 15 building
    its prompt, alternates() scanning all 135,246 keys three times for every line-up of a story; the same keys are
    now read through this index, built once."""
    by_sup, by_hook = {}, {}
    for s, h, r in sets:
        by_sup.setdefault((s, r), set()).add(h)
        by_hook.setdefault((s, h), []).append(r)
    return by_sup, by_hook


def replacements(index, story, hook, support):
    """The cuts that replace one slot of the enumerated line-up (story, hook, support) alone and still make an
    enumerated line-up, read through set_index(sets) -> {"opener": {ids}, <support id>: {ids}}, before alternates()
    filters and orders them."""
    by_sup, by_hook = index
    sup = frozenset(support)
    out = {"opener": by_sup.get((story, sup), set()) - {hook}}
    for c in support:
        others = sup - {c}
        out[c] = {y for r in by_hook.get((story, hook), ()) if others <= r and len(r) == len(sup)
                  for y in r - others if y != c}
    return out


def alternates(sets, rankpos, story, hook, support, cuts=None, idx=None, index=None, idx_open=None):  # noqa: ARG001
    """Per slot, the cuts that replace that slot alone and still make an enumerated line-up (channels, videos and the
    clips' seconds as the enumerator ruled): never a refused cut, never the pick's own moment or an overlapping span
    of it (the execution owner, 3 Dec, B: another span of one moment is no alternate), one cut a moment (its
    best-ranked), a channel other than the pick's first, then by rank, and one a channel before a second from any
    channel -> {"opener": [...], <support id>: [...]}. index: set_index(sets), when the caller built it once. A.2:
    an opener's alternates are judged as openers, a supporting slot's after the words of the line-up's clip before
    that slot (idx_open: no longer used; kept for the callers' signature)."""
    cuts, idx = cuts or {}, idx or {}
    order = [hook, *support]

    def keep(ys, pick, role):
        p = cuts.get(pick) or {"id": pick}
        j = order.index(pick) if pick in order else 0
        pred = None if role == "opener" or j == 0 else words_sha((cuts.get(order[j - 1]) or {}).get("text"))
        good = [y for y in ys if not cuts or (y in cuts and not is_refused(cuts[y], idx, role, pred) and
                                              not same_moment(cuts[y], p))]
        good.sort(key=lambda y: ((cuts.get(y) or {}).get("channel") == p.get("channel") if cuts else False,
                                 rankpos.get(y, 10 ** 9)))
        seen, out = set(), []
        for y in good:
            src = (cuts.get(y) or {}).get("source") or y
            if src not in seen:
                seen.add(src)
                out.append(y)
        first, more, chans = [], [], set()                # then one a channel before a second from any channel
        for y in out:
            ch = (cuts.get(y) or {}).get("channel")
            (more if ch in chans else first).append(y)
            chans.add(ch)
        return first + more
    raw = replacements(index or set_index(sets), story, hook, support)
    return {k: keep(ys, hook, "opener") if k == "opener" else keep(ys, k, "clip") for k, ys in raw.items()}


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
   speaker's own claim (not reading out or mocking someone else's view, not a host's question). A conditional
   assertion ("if X, then Y") is a legitimate claim (the owner's ruling, 2 Dec 2026 18:25 ET).
2. Each clip alone: a complete thought, the speaker's own position, not an ad read or a sponsor mention.
3. The clips heard together blind, with no narration: one current story with a through-line a stranger can follow
   from the opener to the last clip; each supporting clip adds something, never repeats; the order makes sense. A
   host bridge line in the owner's voice plays only at a join the blind check finds a viewer cannot follow.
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
THE TITLE: at most 60 characters, normal capitalization, a plain statement of what the clips together say.

THE POOL BELOW: each story shows how much of the current pool it fills (moments, channels, line-ups) and how recent its
story file is. Moments the checks already refused are left out, every span of them too."""

INSTRUCTIONS = """INSTRUCTIONS
1. Read every story's cuts and line-ups below.
2. Decide whether any line-up makes a compelling, coherent video under the owner's standard.
3. Rank up to three choices, best first. Make the second and third different line-ups (from a different story when one
   is as good), so a refusal by the checks can fall back to them.
4. For each choice give: the line-up number; the play order of its two supporting clips (their labels); for EVERY slot
   (the opener and each supporting clip) TWO alternates taken from that slot's listed alternates when two are listed,
   best first (each listed alternate is a different moment; prefer one from a channel other than the pick's; an
   alternate replaces only its own slot if the checks refuse the pick, so the title, caption and closing line should
   stay true when an alternate plays); the closing line and two rewrites; the title; the caption; why (two or three
   sentences: the story, the through-line, why this order); and, only if a join needs one, ONE host bridge line in the
   owner's voice (at most 20 words) at "hook -> clip_01" or "clip_01 -> clip_02", with why.
5. If no line-up is good enough, abstain and say why.

OUTPUT: one JSON object only, no other text. Either
{"decision": "choose", "choices": [{"lineup": 3, "order": ["B4", "B7"], "alternates": {"opener": ["B2", "B5"],
 "B4": ["B9", "B11"], "B7": ["B8", "B3"]}, "closing": ["...", "...", "..."], "title": "...", "caption": "...",
 "why": "...", "bridge": null}]}
or
{"decision": "abstain", "why": "..."}
(a bridge, when one is needed: "bridge": {"join": "clip_01 -> clip_02", "text": "...", "why": "..."})

REMINDER: choose only listed line-ups and listed alternates (by label); give every slot two alternates when two are
listed; the caption has no colons, semicolons, dashes, hyphens or bullets; never state anything the clips do not say."""


def refused_lines(exclude, limit=30):
    """The prompt's record of what was refused (the execution owner, 3 Dec, A: the editor is told, with the reason):
    one line an exact cut and scope (A.2), then the refused line-ups' notes."""
    seen, out = set(), []
    for x in (exclude or {}).get("moments") or []:
        k = (x.get("cut"), x.get("scope"), x.get("pred"))
        if k in seen:
            continue
        seen.add(k)
        sc = x.get("scope")
        out.append(f"{x.get('channel') or 'a channel'}: \"{str(x.get('text') or '')[:150]}\" refused "
                   + ("AS AN OPENER ONLY " if sc == "opener" else
                      f"ONLY AFTER \"{str(x.get('pred_text') or '')[:80]}\" " if sc == "after" else "")
                   + f"at {x.get('check') or 'a check'}: {str(x.get('why') or '')[:180]}")
    return out[:limit], list((exclude or {}).get("notes") or [])[-10:]


def prompt_of(lu, cands, cuts, rankpos, exclude=None):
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
        st = (lu.get("stories") or {}).get(s) or {}
        size = (f"in the pool: {st.get('moments_in_pool')} moments from {st.get('channels_in_pool')} channels, "
                f"{st.get('lineups')} line-ups land the runtime; its story file is "
                f"{max(0.0, (_epoch(lu['clock']) - _epoch(st.get('generated_at'))) / 3600):.1f} h older than this read"
                if st.get("generated_at") else "its size in the pool not recorded")
        if st.get("cross"):                        # Job 2: the cross-story group's own size, truthfully
            size = (f"its line-ups use {st.get('moments_in_pool')} moments of the pool from {st.get('channels_in_pool')} "
                    f"channels, drawn from {len(st.get('stories') or [])} stories; {st.get('lineups')} cross-story "
                    f"line-ups land the runtime" + (f"; the newest story file they draw on is "
                                                    f"{max(0.0, (_epoch(lu['clock']) - _epoch(st['generated_at'])) / 3600):.1f}"
                                                    f" h older than this read" if st.get("generated_at") else ""))
        parts += ["", f"STORY {letter}: {cs[0]['headline']} ({size})",
                  "  Cuts (label: channel, video, age, seconds, words; then what the checks already answered for it, "
                  "when they have: on record):"]
        notes = (exclude or {}).get("verdicts") or {}
        for cid in sorted({x for x in need}, key=lambda x: (int(by_cut[x][1:]), by_cut[x])):   # one order every run
            c = cuts[cid]
            parts.append(f"  [{by_cut[cid]}] {c['channel']}, video {c['video']}, {c['age_h']} h old, {c['s']} s: "
                         f"\"{c['text']}\"" + (f" [on record: {'; '.join(notes[cid])}]" if notes.get(cid) else ""))
        parts.append("  Line-ups (number: opener, then the two supporting clips; seconds of clips; the video's length "
                     "with no closing line, about):")
        for c in cs:
            a = alts[c["n"]]
            alt_s = "; ".join([f"opener: {', '.join(by_cut[x] for x in a['opener']) or 'none'}"] +
                              [f"for {by_cut[k]}: {', '.join(by_cut[x] for x in a[k]) or 'none'}" for k in c["support"]])
            parts.append(f"  #{c['n']}: {by_cut[c['hook']]}, then {' and '.join(by_cut[x] for x in c['support'])} "
                         f"({c['seconds']} s of clips, about {c['seconds'] + tail:.0f} s with no closing line); "
                         f"alternates {alt_s}")
            if st.get("cross"):                    # Job 2: the editor is told it is cross-story, and why
                parts.append("  " + cross_note(c, by_cut, lu, cuts))
    done = (exclude or {}).get("delivered") or []
    if done:
        parts += ["", "ALREADY DELIVERED TO THE OWNER (most recent first; a different current story is usually worth "
                      "more when one has passing material):"]
        parts += [f"- {x.get('at')}: \"{x.get('title')}\"" + (f" ({str(x.get('caption'))[:140]})" if x.get("caption")
                                                               else "")
                  + (f" [THIS ACCEPTANCE, episode {x.get('episode_no')}]" if x.get("acceptance") else "") for x in done]
        if any(x.get("acceptance") for x in done):
            parts += ["The owner's acceptance needs each of its episodes on a different current story: the line-ups of a "
                      "story marked THIS ACCEPTANCE are left out above. Never choose a line-up that tells the same news "
                      "as one of them under another headline; abstain when no other story has passing material."]
    moments, notes = refused_lines(exclude)
    if moments:
        parts += ["", "MOMENTS THE CHECKS ALREADY REFUSED (left out of every line-up above, every span of them too):"]
        parts += [f"- {x}" for x in moments]
    if notes:
        parts += ["", "LINE-UPS ALREADY REFUSED IN THIS EPISODE:"]
        parts += [f"- {x}" for x in notes]
    parts += ["", INSTRUCTIONS]
    return "\n".join(parts), labels, {n: {k: [by_cut[x] for x in v] for k, v in a.items()} for n, a in alts.items()}


CROSS_STORIES_SHOWN, CROSS_TERMS_SHOWN = 3, 6    # Job 2: a cross-story line-up's line names at most this many stories
#   (then how many more) and at most this many shared words a supporting clip


def cross_note(c, by_cut, lu, cuts):
    """Job 2 (the execution owner, 10 Dec 2026 07:50 ET: "The editor is told which line-ups are cross-story and why they
    belong together"): one line under a cross-story line-up of the prompt: the stories its clips come from, where its
    opener comes from (a story, or no story and the stories of the moments beside it in its own video), the words each
    supporting clip shares with the opener (m1/lineups.py's relatedness condition, read from the enumeration's "related"
    record), and how far apart they were published."""
    stories = lu.get("stories") or {}
    grp = stories.get(c["story"]) or {}
    rel = (grp.get("related") or {}).get(c["hook"]) or {}
    where = lambda y: (grp.get("cut_stories") or {}).get(y) or cuts.get(y) or {}   # noqa: E731  (the group's own
    #   record first: a cut's record in `cuts` may be a one-story line-up's, which names no stories)
    h = where(c["hook"])
    head = lambda z: (stories.get(z) or {}).get("headline") or z          # noqa: E731
    sids = []
    for x in [list(h.get("stories") or []), *[list(where(y).get("stories") or []) for y in c["support"]]]:
        sids += [z for z in x if z not in sids]
    named = "; ".join(f'"{head(z)}"' for z in sids[:CROSS_STORIES_SHOWN]) + (
        f" and {len(sids) - CROSS_STORIES_SHOWN} more" if len(sids) > CROSS_STORIES_SHOWN else "")
    beside = list(h.get("passage") or [])
    opener = ("its opener is in " + ("one of them" if len(h["stories"]) == 1 else f"{len(h['stories'])} of them")
              if h.get("stories") else "its opener is in no story" + (
                  f" (the moments beside it in its own video are in \"{head(beside[0])}\"" +
                  (f" and {len(beside) - 1} more)" if len(beside) > 1 else ")") if beside else ""))
    shares = "; ".join(f"{by_cut[y]} shares \"{', '.join(((rel.get(y) or {}).get('terms') or [])[:CROSS_TERMS_SHOWN])}\""
                       for y in c["support"])
    hours = [(rel.get(y) or {}).get("h") for y in c["support"]]
    span = (f"every clip was published within {max(hours):.1f} h of the opener" if hours and None not in hours else
            "their publication hours not recorded")
    return (f"#{c['n']} is CROSS-STORY: no one story holds all its clips. Its clips come from {named}; {opener}. "
            f"With the opener, {shares}; {span}.")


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
    keys = [("opener", next(k for k, v in labels.items() if v == c["hook"]))] + [(lab, lab) for lab in order]
    options, givens = [], []
    for slot_key, pick_label in keys:
        listed = alts[c["n"]]["opener" if slot_key == "opener" else labels[slot_key]]
        want = [str(x) for x in (given.get(slot_key) or given.get(labels.get(slot_key, ""), []) or [])
                if str(x) in listed]
        options.append(list(dict.fromkeys(want + list(listed))))    # the editor's (listed) first, then the listed
        givens.append(set(want))
    got = assign_alternates(options)                    # build 194: no cut in two slots
    if got is None:
        return None, (f"line-up #{c['n']}: no alternate for every slot without one cut in two slots (refused before "
                      f"any paid step)")
    slots = []
    for (slot_key, pick_label), alt, gv in zip(keys, got, givens):
        added = [x for x in alt if x not in gv]
        if added:
            filled.append(f"slot {slot_key}: {len(added)} alternate(s) chosen by software ({', '.join(added)})")
        slots.append({"pick": labels[pick_label], "alternates": [labels[x] for x in alt]})
    closing = [str(x).strip() for x in (ch.get("closing") or []) if str(x).strip()][:3]
    title = str(ch.get("title") or "").strip()
    if not closing or not title or not str(ch.get("caption") or "").strip():
        return None, f"line-up #{c['n']}: the closing line, the title or the caption is missing"
    caption, repairs = caption_form(str(ch["caption"]))
    bridges, br = {}, ch.get("bridge")
    if isinstance(br, dict) and str(br.get("text") or "").strip():
        try:
            from config import BRIDGE_WORD_CAP as cap         # the builder's config (pipeline/ on the path)
        except ImportError:
            cap = 20
        t, w, j = str(br["text"]).strip(), str(br.get("why") or "").strip(), str(br.get("join") or "")
        if j in JOINS and w and len(t.split()) <= cap:
            bridges[j] = {"text": t, "why": w}
        else:
            filled.append(f"the bridge line was dropped (join {j!r}, {len(t.split())} words, why "
                          f"{'given' if w else 'missing'}): it must sit at {' or '.join(JOINS)}, at most {cap} words")
    return {"story": c["story"], "headline": c["headline"], "candidate": c["n"], "slots": slots, "bridges": bridges,
            "closing": closing, "title": title, "caption": caption, "caption_as_written": str(ch["caption"]),
            "caption_repairs": repairs, "why": str(ch.get("why") or "").strip() or "(no reason given)",
            "window_h": window_h, "editor": editor, "filled_by_software": filled}, None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lineups", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--exclude", default=None, help="JSON (m1/episode.py): {\"keys\": [[story, opener, [support "
                    "ids]]], \"notes\": [], \"moments\": [{cut, source, video, start, end, channel, text, check, why}]}")
    ap.add_argument("--deadline-at", type=float, default=None)
    ap.add_argument("--prompt-only", action="store_true", help="write the prompt beside --out; no call")
    a = ap.parse_args(argv)
    with open(a.lineups) as f:
        lu = json.load(f)
    ex = {"keys": [], "notes": [], "moments": []}
    if a.exclude and os.path.exists(a.exclude):
        with open(a.exclude) as f:
            ex = json.load(f)
    cands, cuts, sets, rankpos, without = ranked_candidates(lu, ex)
    rec = {"schema": "pp.m1.choices/1", "lineups": os.path.abspath(a.lineups), "window_h": lu["window_h"],
           "clock": lu["clock"], "editor_chain": list(EDITOR_CHAIN), "answered_by": None, "candidates": len(cands),
           "excluded": {"lineups": len(ex.get("keys") or []), "moments": len({x.get("source") or x.get("cut")
                                                                                for x in ex.get("moments") or []})},
           "without_alternates": without, "decision": None, "choices": [], "refused": [], "calls": []}
    if not cands:
        rec.update(decision="abstain", no_call=True, why=f"no line-up with an alternate for every slot in the "
                   f"enumeration ({without} without one; refused: {rec['excluded']})")
        _write(a.out, rec)
        print(f"EDITOR: no line-up to judge: abstain (no call); {a.out}")
        return 0
    prompt, labels, alts = prompt_of(lu, cands, cuts, rankpos, ex)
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
