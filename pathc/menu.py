"""pathc/menu.py: STEP 7 (1)+(3), the CANDIDATE MENU, built by software before the director is asked.

From the story's in-pool moments, deterministically:
- each moment's sentences are grown, whole sentences at a time, into ONE span of MIN_S-MAX_S seconds (R5): forward
  first, then backward. It never starts in a window's first sentence (which may begin before the window) and never
  ends in an unfinished one: pathc/plan.resolve, the assembly's own resolver, must accept it with no snapping;
- identical spans are kept once; the survivors get stable ids C01, C02, ... in (channel, video, start) order;
- HARD rules remove a candidate, and each removal is counted by its reason:
  - the 12 h rule (C_AGE) and never reused (C_REUSE);
  - sponsor words (C_SPONSOR), or a recorded step-A view "ad_read" on its moment (a known ad marker);
  - reading someone's words with no author named (C_ATTRIBUTION);
  - a recorded, CURRENT (visual-4) picture ruling that blocks it (visual_pin.layout_block: not eligible in any role);
- the FREE FLAGS the director sees: names Bitcoin or not, opens on a conjunction or a reply word, ends on a question,
  "picture checked" when a current visual record passed;
- OPENER-ELIGIBLE (the binding opener rules, pre-filtered): names Bitcoin (O_KEYWORD), the opening-word rule
  (stand_alone.opener "hook"; a third-person pronoun with no scorer verdict fails closed), and ends on a statement
  (O_STATEMENT, R1). Supporting clips get the supporting rules only.
No model is asked."""
import json
import os

import eligibility as E
import stand_alone as SA

from pathc import checks as CK
from pathc import plan as PL

MIN_S, MAX_S = CK.CLIP_MIN_S, CK.CLIP_MAX_S      # R5: 8-25 s


def _ref(src_id, src, k0, k1):
    return {"source_id": src_id, "w0": src.sentences[k0][0], "w1": src.sentences[k1][1]}


def _try(src_id, sources, meta, k0, k1):
    """A whole-sentence span -> the resolved clip, or None (refused, snapped, or outside R5)."""
    src = sources[src_id]
    try:
        c = PL.resolve(_ref(src_id, src, k0, k1), sources, meta)
    except PL.Refused:
        return None
    if c["snapped"]:
        return None
    return c if MIN_S <= c["duration"] <= MAX_S else None


def grow(m, sources, meta):
    """The moment's ONE candidate span: its own sentences, then forward one sentence at a time, then backward."""
    sid = m.get("source_key")
    if sid not in sources or sid not in meta:
        return None, "its window is not loaded"
    n = len(sources[sid].sentences)
    try:
        k0, k1 = int(m["sentences"][0]), int(m["sentences"][1])
    except (KeyError, TypeError, ValueError, IndexError):
        return None, "no sentence indexes"
    if not (0 <= k0 <= k1 < n):
        return None, "sentence indexes outside its window"
    for a, b in ([(k0, e) for e in range(k1, n)] + [(s, k1) for s in range(k0 - 1, -1, -1)] +
                 [(k0, e) for e in range(k1 - 1, k0 - 1, -1)]):
        c = _try(sid, sources, meta, a, b)
        if c is not None:
            return c, None
    return None, f"no whole-sentence span of {MIN_S:.0f}-{MAX_S:.0f} s around it"


def recorded_views(step_a_path):
    """{moment_id: the first recorded step-A verdict} from a build's step_a.json (keys 'mid:rules')."""
    try:
        with open(step_a_path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        return {}
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            mid = parent(k.split(":")[0])
            if mid not in out or v.get("view") == "ad_read":       # a variant's ad read marks its parent (fail closed)
                out[mid] = v
    return out


def recorded_pictures(visual_path, moments):
    """[(video_id, start, end, block reason or None)] from a VISUAL_CACHE, CURRENT-version records only."""
    import visual_pin as VP
    try:
        with open(visual_path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError, TypeError):
        return []
    vid = {m["moment_id"]: m["video_id"] for m in moments}
    out = []
    for k, rec in d.items():
        parts = k.split(":")
        if len(parts) < 3 or not isinstance(rec, dict) or rec.get("version") != VP.VERSION or not rec.get("measured"):
            continue
        v = vid.get(parent(parts[0]))                             # a '~trim' / '~heard' variant: its parent's video
        try:
            a, b = (float(x) for x in parts[1].split("-"))
        except ValueError:
            continue
        if v:
            out.append((v, a, b, VP.layout_block(VP.current(rec))))
    return out


def parent(mid):
    """A variant moment id ('<id>~trim', '<id>~heard') -> its parent moment's id."""
    return str(mid).split("~")[0]


def opener_ok(c, now, delivered=()):
    """The binding opener rules themselves (checks.clip_rules for the opener slot, its O_* checks), never a copy."""
    why = [f["why"] for f in CK.clip_rules("opener", c, now, delivered) if f["check"].startswith("O_")]
    return not why, why


def build_menu(moments, sources, meta, now, delivered=(), views=None, pictures=None, window_h=None):
    """-> {"candidates": [...], "opener_ids": [...], "removed": {reason: count}, "dropped": [(moment, why)]}.
    moments: the story's IN-POOL moments (stale and delivered included, so the rules' removals are counted)."""
    views, pictures = views or {}, pictures or []
    removed, dropped, cands, seen = {}, [], [], set()

    def drop(m, why, key):
        removed[key] = removed.get(key, 0) + 1
        dropped.append({"moment_id": m.get("moment_id"), "why": why})

    for m in moments:
        c, why = grow(m, sources, meta)
        if c is None:
            drop(m, why, "no 8-25 s whole-sentence span")
            continue
        span = (c["source_id"], c["w0"], c["w1"])
        if span in seen:
            removed["the same span as another moment's"] = removed.get("the same span as another moment's", 0) + 1
            continue
        seen.add(span)
        fails = CK.clip_rules("support", c, now, delivered, window_h=window_h)
        codes = {f["check"] for f in fails}
        a = views.get(m.get("moment_id")) or {}
        if "C_AGE" in codes:
            drop(m, "older than 12 h at the build", "the 12 h rule (C_AGE)")
            continue
        if "C_REUSE" in codes:
            drop(m, "overlaps a delivered span", "never reused (C_REUSE)")
            continue
        if "C_SPONSOR" in codes or a.get("view") == "ad_read":
            drop(m, "sponsor words" if "C_SPONSOR" in codes else "its moment's recorded step A reads an ad",
                 "a known ad marker")
            continue
        if "C_ATTRIBUTION" in codes:
            drop(m, "reads someone's words, no author named", "attribution (C_ATTRIBUTION)")
            continue
        pic = [r for r in pictures if r[0] == c["video_id"] and r[1] < c["end"] and c["start"] < r[2]]
        blocks = [r[3] for r in pic if r[3]]
        if blocks:
            drop(m, f"recorded picture ruling: {blocks[0][:120]}", "a recorded picture ruling")
            continue
        flags = []
        flags.append("names Bitcoin" if SA.BITCOIN.search(c["text"]) else "does not name Bitcoin")
        first = (SA._words(c["text"]) or [""])[0]
        if first in SA.CONJUNCTIONS or first in SA.REPLY_FRAGMENTS:
            flags.append(f"opens on '{first}'")
        if not E.ends_statement(c["last_word"]):
            flags.append("ends on a question")
        if any(r[1] <= c["start"] and c["end"] <= r[2] for r in pic):     # an OK ruling covering the whole span
            flags.append("picture checked")
        ok, why_not = opener_ok(c, now, delivered)
        cands.append(dict(c, moment_id=m.get("moment_id"), flags=flags, opener_ok=ok, opener_why=why_not))
    cands.sort(key=lambda x: (str(x["channel"]).lower(), x["video_id"], x["start"]))
    for i, c in enumerate(cands, 1):
        c["id"] = f"C{i:02d}"
    return {"candidates": cands, "by_id": {c["id"]: c for c in cands},
            "opener_ids": [c["id"] for c in cands if c["opener_ok"]], "removed": removed, "dropped": dropped}


def menu_text(menu):
    """The menu as the director reads it: one line a candidate."""
    lines = []
    for c in menu["candidates"]:
        lines.append(f"{c['id']} | {c['channel']} | {c['duration']:.1f} s | {'; '.join(c['flags'])} | {c['text']}")
    return "\n".join(lines)


def load_recorded(build_dir, caches_dir, moments):
    """The free recorded inputs to the flags: the build's step-A views and the current visual records."""
    return (recorded_views(os.path.join(build_dir, "step_a.json")),
            recorded_pictures(os.path.join(caches_dir, "VISUAL_CACHE.json"), moments))
