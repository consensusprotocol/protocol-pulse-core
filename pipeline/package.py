#!/usr/bin/env python3
"""pipeline/package.py — STEP 2 PACKAGE + STEP 3 OPTIMISE (law L-q, '01:55'; laws L-s..L-x; orchestrator 03:40, 05:25,
05:30): ANGLE FIRST. The moments need not share a development: under moments-first there is no same-event test.

usable()      moments a package may use: on screen eligible (word timing, law L-e), no hard-exclusion risk (L-u), not
              overlapping a moment delivered in the previous 24 h (novelty by video and time, L-p), channel not opted
              out, <= 20 s (L-u), a time-sensitive moment only from a source <= TIME_SENSITIVE_H old (L-v 3), no
              measured speaker change (L-v 1)
prescreen()   step A of law L-s on EVERY usable moment's own context (ruling 58), ONCE per moment (package-independent):
              this build's ledger (`store`) and the step-A cache every build shares (`cache`: moment id + text sha +
              context sha + the step-A prompt); never recomputed
hook_ratings() RULING 59: the hook question of ruling 52 on every cleared, cuttable moment that can open, cached;
              RULING 115: each candidate asked ALONE (one call each) and only a hook on the calibrated bar (hook_bar:
              every part at least its floor, by the calibrated rater) opens; the angles are written FOR the passing hooks
ANGLES        role angle_write: up to MAX_ANGLES one-sentence angles, each backed by 3-8 cleared moments from >= 3
              channels (one clip per channel, L-u), listed in PLAY ORDER (L-y 3)
lineup_for()  code: the hook + 2-4 clips for one angle in the proposer's play order, every segment from a different
              channel, at most one price prediction (L-u), a clip under SHORT_CLIP_S only as the punchline, and seconds
              that let ONE takeaway land the factory's runtime estimate in 60-70 s (L-o, L-y 4)
medley()      the blind clips-ALONE verdict (L-y 3): a through-line, a rating per clip, a verdict per join
write_takeaway() role angle_write: the ONE takeaway (host commentary), ONE title, ONE caption, and the one bridge only
              at a join the clips-alone verdict flagged (L-y 2); NEVER a restatement of a clip's claim
GATES (hard, every one, recorded in a sealed inventory, package_pin.required_gates):
              the clips-alone verdict first (no writing before it passes);
              cheap (no model): VO fidelity's deterministic rules, DUPLICATE, runtime, R4, the L-y shape;
              then RULING 91's VALUE verdict on the takeaway (takeaway_value, before any paid gate; a takeaway
              that loses it never ships: the one no-voice shape (07:30 (A): its own clips or the added clip), else,
              when no no-voice line-up exists, ONE rewrite of the takeaway alone; a second loss ends the line-up);
              then concurrently: the classifying fidelity verdict (A / B / C / D, 05:25 items 1-2) and context
              integrity B0 / B / C (L-s; step A precomputed); exclusion (L-u) and the second recognition pass (L-v 2)
              start in the background once the clips-alone verdict passes; then COHERENCE with the takeaway (>= 4).
              Every verdict avoids the vendors and model families of every reply whose text it judges (L-x).
              A rejected line goes back to the writer with the exact violations; a clip that fails exclusion or L-v 2
              is dropped and the angle re-lined; at most WRITES writes per line-up, LY_LINEUPS line-ups per angle and
              MAX_ANGLES angles; the first package that passes every gate wins (05:30).
OUTPUT pp.package/1: segments (moment ids, verbatim text, times), VO, title, caption, the gate inventory, the model per
              artefact, seconds and dollars.

L-y VOICEOVER IS MINIMAL (orchestrator 20:30 ET Nov 12, PBX's verdict on the reviewed video; amends L-q, L-w 1 and
R4-moments): build() makes the MEDLEY the default shape. The hook and 2-4 clips play back to back with no narration,
then ONE takeaway after the last clip (host commentary, class D, one or two sentences, <= 30 words), then the
sign-off. There is no intro after the hook and no bridge.
- SELECTION carries the weight: the angle proposer gives the moments in PLAY ORDER, each clip's opening making sense
  after the previous clip's ending in the speaker's own words (lineup_for).
- The blind coherence verdict is asked on the clips ALONE first (medley(): a through-line a viewer can state, a rating
  per clip, and per join whether a viewer can follow the jump). Only then is it asked on the takeaway (coherence()).
- A bridge is the EXCEPTION: at most ONE, only at the join the clips-alone verdict flagged, and only when the writer
  also judges a viewer cannot follow it. The package records why (ly_shape()). Two or more flagged joins mean the
  line-up is wrong: other clips are picked.
- 3-5 clips; the factory's runtime estimate stays inside 60-70 s (the measured final is accepted at 58-72 s, ruling 12).
- One clip per channel unless the supply forces otherwise, and then the package says so (supply_exception).
"""
import hashlib
import itertools
import json
import math
import os
import re
import types
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import context_integrity as CI
import eligibility as E
import house_style as HS
import vo_fidelity as VF

SEG_MAX_S = 20.0                   # L-u: at most 20 s per source video
RUNTIME_S = E.RUNTIME_S            # L-o: 60-70 s, the packaging target the factory's estimate must meet (ruling 12)
VO_S = (6.0, 22.0)                 # the PBX MAX v3 VO's seconds (intro + bridges), content_range()'s slack
R4_WPS, R4_PREROLL_S, R4_SHARE = 2.5, 1.0, 0.25      # edl_rules.rule_r4's own estimate (the factory's rule)
TIME_SENSITIVE_H = 24.0            # L-v 3: 'today' / 'just' / a price level only from a source this fresh
FRESH_H = 24.0                     # ruling 57 (09:59 Nov 13): a line-up with a clip this fresh is preferred
UNKNOWN_AGE_H = 1.0e6              # ruling 57: a clip with no readable publish time counts as the oldest there is
PRESCREEN_N = None                 # RULING 58 (11:00 Nov 13): EVERY candidate is screened at step A (was 24), the
                                   # miner's best first; a number keeps the old cap (the re-screens pass their own)
PRESCREEN_BATCH = 8                # excerpts per step-A call
PRESCREEN_WORKERS = 6              # ruling 58: the step-A batches run in parallel (about 19 batches at 72 h)
SECOND_VERDICT_DEADLINE_S = 120.0  # RULING 82 (20:02 Nov 13): each second-vendor / off-writer step-A call; at it the next
SECOND_VERDICT_BATCH = 2           # model (deepseek -> glm-5.3-flash -> qwen3.8-27b); small batches so one fits in it
PRICE_PREDICTIONS_MAX = 1          # L-u: at most one per video
# RULINGS 136 / 137 (orchestrator 11:00 / 11:05 ET Nov 17): TWO CLASSES, a HARD gate refuses, a SOFT gate scores and
# FLAGS; NEVER EMPTY: when the clean search seals nothing, a second pass seals the best line-up that passes every hard
# gate with its soft flags in plain words (the pin's moments_package "review_flags"; the integrator's note opens
# "REVIEW FLAGS: ..."); at most FLAGGED_DAY_MAX flagged packages a day, a clean one always first. STAGE 1 (line 1, 11:29
# ET Nov 17): step A only. Its SOFT codes, each with the plain words PBX reads; STALE_TIME (stale time), SPEAKER_CHANGE
# (speaker credit), RETRACTION (factual) and AD_READ (sponsor material, ruling 159 (3)(a)) stay HARD, even from one
# family, until stage 2 asks the second family (AD_READ always).
# RULING 138 (3): in the note each flag is ONE plain sentence PBX can judge in five seconds: what the checker doubted,
# about which clip, no codes (flag_sentence).
STEP_A_SOFT = {"NOT_OWN_SINCERE": "the checker doubted this is the speaker's own sincere view (they may be quoting "
                                  "someone or joking)",
               "REFERENT_OUTSIDE": "the checker thought it points back to something said before the clip starts",
               "CONDITION_OUTSIDE": "the checker thought the claim depends on a condition said outside the clip",
               "UNCERTAIN": "the checker was not sure what the speaker means"}
CLIP_PLACE = {"hook": "The opening clip", "clip_01": "The second clip", "clip_02": "The third clip",
              "clip_03": "The fourth clip", "clip_04": "The fifth clip"}


# RULING 137 stage 2a (line 1, 12:12 ET, default SOFT): CUTTABLE's sentence-edge part is soft. Only these two reasons
# of transcript_truth.edges (the sentence running on at a word boundary) flag; every other edge failure stays HARD.
EDGE_SOFT = {"in": "the recogniser runs on into the clip", "out": "the recogniser's sentence continues past the clip"}
EDGE_WORDS = {"EDGE_IN": "the checker heard the sentence run on into the clip's first word, so it may start "
                         "mid-sentence",
              "EDGE_OUT": "the checker heard the sentence carry on past the clip's last word, so it may end "
                          "mid-sentence"}


def flag_sentence(label, channel, code):
    """RULING 138 (3): one flag as PBX reads it: the clip's place and channel, then what the checker doubted."""
    return f"{CLIP_PLACE.get(label, 'A clip')} ({channel or 'its channel'}): " \
           f"{STEP_A_SOFT.get(code) or EDGE_WORDS[code]}."


STEP_A_PHRASE = {"CONDITION_OUTSIDE": "depends on a condition stated before it",     # RULING 157 (2)(a): the plain
                 "NOT_OWN_SINCERE": "may not be giving its own sincere view",        # words, in this order on a clip
                 "REFERENT_OUTSIDE": "refers to something said earlier",
                 "UNCERTAIN": "may be unclear in what it means"}
STEP_A_SCOPE = None      # the driver's measured scope ('20 of the 21 clips it checked tonight'), or None


def referent_flag(a, seg_ctx):
    """RULING 155 (2) (orchestrator 23:42 ET Nov 23, the builder's recommendation ADOPTED: REFERENT_OUTSIDE fired on 18
    of tonight's 21 clips): step A's REFERENT_OUTSIDE on a clip is a FLAG only when the checker says resolving the
    referent CHANGES what the clip asserts (an explicit "yes": "uncertain" or a missing answer is not enough here) AND
    the package's own context check (step C: the clip in its line-up, with our lines) does not find the clip's
    assertion entailed, so nothing else in the line-up or our lines resolves it. Otherwise it is INFORMATION on the pin:
    out of PBX's note and out of the cap. -> True (a flag) or False (information)."""
    changes = any(isinstance(r, dict) and r.get("inside") is not True and r.get("changes_assertion") == "yes"
                  for r in (a or {}).get("referents") or [])
    return changes and ((seg_ctx or {}).get("C") or {}).get("entails") != "yes"


def step_a_sentence(lab_codes, who):
    """RULING 157 (2)(a) / (5) (orchestrator 22:27 ET Nov 23; standing from the next build): ONE flag for all of step
    A's soft codes on a package's clips, in play order, the opener called 'the opener': 'Our fact-checker raised soft
    doubts on <scope>, which points at the checker more than the clips. On this video: the opener depends on a
    condition stated before it; Digital Asset News may not be giving its own sincere view and refers to something said
    earlier; ...'. -> the sentence, or None when no clip carries a soft code."""
    parts = []
    for lb, codes in (lab_codes or {}).items():
        cs = [c for c in STEP_A_PHRASE if c in (codes or [])]
        if cs:
            parts.append(("the opener" if lb == "hook" else str((who or {}).get(lb) or "a clip")) + " " +
                         " and ".join(STEP_A_PHRASE[c] for c in cs))
    if not parts:
        return None
    head = (f"Our fact-checker raised soft doubts on {STEP_A_SCOPE}, which points at the checker more than the clips."
            if STEP_A_SCOPE else "Our fact-checker raised soft doubts on these clips.")
    return f"{head} On this video: " + "; ".join(parts) + "."


COUNT_WORDS = {2: "Two", 3: "Three", 4: "Four", 5: "Five"}
STEP_A_SOFT_MANY = {"NOT_OWN_SINCERE": "the checker doubted each is the speaker's own sincere view (they may be quoting "
                                       "someone or joking)",
                    "REFERENT_OUTSIDE": "the checker thought each points back to something said before the clip starts",
                    "CONDITION_OUTSIDE": "the checker thought each claim depends on a condition said outside the clip",
                    "UNCERTAIN": "the checker was not sure what each speaker means"}
EDGE_WORDS_MANY = {"EDGE_IN": "the checker heard the sentence run on into each clip's first word, so each may start "
                              "mid-sentence",
                   "EDGE_OUT": "the checker heard the sentence carry on past each clip's last word, so each may end "
                               "mid-sentence"}


def kind_sentences(pairs, who):
    """RULING 155 (1) (orchestrator 21:06 ET Nov 23: "THE CAP COUNTS KINDS OF FLAG, NOT CLIPS: the same soft code on
    several clips is ONE flag in PBX's note, written once with the clips named"): [(label, code)] -> one sentence per
    code, in first-seen order: one clip's flag_sentence, or for a code on several clips ONE sentence naming them all
    ('Three clips (Strategy, Natalie Brunell, Yahoo Finance): the checker thought each points back ...')."""
    by = {}
    for lb, c in pairs:
        if lb not in by.setdefault(c, []):
            by[c].append(lb)
    out = []
    for c, lbs in by.items():
        if len(lbs) == 1:
            out.append(flag_sentence(lbs[0], (who or {}).get(lbs[0]), c))
        else:
            chans = ", ".join(str((who or {}).get(lb) or "its channel") for lb in lbs)
            out.append(f"{COUNT_WORDS.get(len(lbs), str(len(lbs)))} clips ({chans}): "
                       f"{STEP_A_SOFT_MANY.get(c) or EDGE_WORDS_MANY.get(c) or STEP_A_SOFT.get(c) or EDGE_WORDS.get(c) or c}.")
            #   audit 20261123_2108 C1 (qwen P1): never a KeyError, even for a code no table words for several clips
    return out


def soft_edges(t):
    """RULING 137 stage 2a: a moment's CUTTABLE failure is soft only when its words match (law L-v 2 ok, measured, no
    error) and EVERY failing edge failed for the sentence running on at a word boundary (EDGE_SOFT); a word not found,
    a trimmed word, an unmeasured edge stay hard. RULING 162 (1) (07:45 ET Nov 24): "Ruling 139's 'a sentence edge
    flags' now applies to the IN edge only": an OUT edge that fails is HARD, always (the clip is extended at the pool
    stage, out_edges(), or refused). -> ["EDGE_IN"] or None."""
    if not isinstance(t, dict) or t.get("error") or t.get("ok") is not True or not isinstance(t.get("edges"), dict):
        return None
    e = t["edges"]
    bad = [k for k in ("in", "out") if (e.get(k) or {}).get("ok") is not True]
    if not bad or "out" in bad or \
            not all(str((e.get(k) or {}).get("why") or "").startswith(EDGE_SOFT[k]) for k in bad):
        return None
    return ["EDGE_" + k.upper() for k in bad]
FLAGGED_DAY_MAX = 2
SHORT_CLIP_S = 8.0                 # a clip under ~8 s is a penalty unless it is the angle's punchline (the last clip)
MAX_ANGLES = 3                     # orchestrator 05:30: at most 3 angles x 2 writes
WRITES = 1                         # ITEM 2 (orchestrator 09:20 / 09:35 ET Nov 24): "One write ... no retry loop"
COHERENCE_MIN = 4                  # the blind coherence verdict: every rating >= 4 and a through-line, else next angle
HOOK_MIN = COHERENCE_MIN           # RULING 59 (b), until ruling 115: a moment rated >= 4 on the hook's own job opened a
#   line-up; ruling 115's calibrated bar decides now (hook_own "passes"). replay85's agreement rule still reads it.
BUDGET_WALL_S = 900.0              # orchestrator 22:40 ruling 5 (Heimdall as the writer; was 05:25 item 5's 360 s x2):
BUDGET_USD_REPORTED = 1.50         # per package 15 min wall and $1.50 by the vendors' OWN reported cost,
BUDGET_USD_ESTIMATE = 5.00         # with the price-table estimate (it over-states ~7x) only as a hard ceiling
LINEUPS_PER_BUILD = 8              # RULING 41 (04:58 ET Nov 13): up to 8 line-ups per BUILD, over every angle. A clips-
                                   # alone failure is answered by swapping the segments rated below the bar (swap_lineup);
                                   # the bar itself is unchanged
SEARCH_USD_REPORTED = 3.00         # ruling 41: a build may spend $3 (vendor-reported) searching, reported in out["search"];
SEARCH_USD_ESTIMATE = 10.00        # ruling 5's $1.50 / 15 min is per PACKAGE delivered (its own line-up). The estimate
                                   # ceiling keeps ruling 5's ratio ($5.00 : $1.50) for calls whose vendor reports no cost
SEARCH_WALL_S = 2400.0             # the build ends cleanly before its driver's timeout (a killed build writes no record)
TRIM_WORDS = ("but", "and", "so", "well", "now", "yeah")   # ruling 33 part 2: the ONE leading word a cut may trim
# Ruling 33 (b): the render's clip scorer (gemma3:27b on Ultron's GPU0, which the pin stage may not use itself) must
# affirm every trimmed segment. RULING 49 (07:02 Nov 13) let a trimmed clip be sealed with that verdict pending at the
# render, and said "If you can call the same scorer ... do that instead". RULING 56 (09:59): the integrator's pin-stage
# service asks that same scorer; "seal only what it affirms". The pending form is retired: a trimmed clip is sealed
# only with the scorer's affirmation of its trimmed text, and package_pin refuses scorer_pending. RULING 60 (11:01): for
# a moments pin the scorer judges stand-alone only, and the affirmation is the score alone (stand_alone.affirmed with
# moments=True), as the render's validate reads it.
STORIES = "/home/ultron/pulse_intel/stories/latest.json"   # RULING 118 (4): the receipts session's stories
#   (pipeline_pi_receipts; read only), refreshed every 15 minutes: the story-first angles (read_stories)
SCORER_VERDICTS = os.environ.get("PP_SCORER_VERDICTS") or \
    "/home/ultron/protocol_pulse/data/stand_alone_scorer/verdicts/latest.json"   # R2 (build 172): the lean launch's
#   experimental scorer when set (unset: the integrator's, as before). ruling 56: the
SCORER_KIND = "moments"            # integrator's verdicts (read only); ruling 60: kind "moments", no event
RENDER_SCORER_CODE = tuple(f"/home/ultron/protocol_pulse/pipeline/{f}" for f in ("stand_alone.py", "story_semantics.py"))
                                   # ^ read only: the render's scorer code; the integrator's scorer_sha is a sha256 over
                                   # these two files in this order, so a verdict under other code is not the render's now
SCORER_CANDIDATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "audits",
                                 "parallel", "pp-selectid_SCORER_CANDIDATES.json")   # ruling 56: what I ask it next
TRIMMED_PER_LINEUP_MAX = 1         # ruling 49 (b): at most ONE trimmed clip per line-up until the first trimmed clip has
                                   # been affirmed at validate once (the integrator says when): one refusal cannot sink a
                                   # line-up twice. package_pin.TRIMMED_PER_PIN_MAX holds the pin to the same number
SWAP_TOP = 10                      # candidates read per swapped place, best by score first, after the place's own
                                   # rules (a short clip only at the last place): audit 0510 C1, glm P1-3
NO_VOICE_AFTER = 1                 # ruling 3 (22:40), ITEM 2: the closing line failing its gates once ships no VO line
TAKEAWAY_ALONE_WRITES = 0          # ITEM 2: the closing line is never written again alone (ruling 156 (1) withdrawn
#   for it; a title or caption keeps ruling 65's own writes)
WRITER_DEADLINE_S = 120.0          # RULING 152 (1) (orchestrator 19:36 ET Nov 23; was ruling 5's 5 min): one writer call
                                   # waits at most 120 s, then fails over to the next family of the writer chain
                                   # (proof_ly.WRITERS: every Heimdall family that answers the probe, then Grok)
VO_DEPENDENT = ("NOT_ENTAILED", "POLARITY", "STRONGER", "FALSE_RELATION")   # context failures the VO's framing causes
VO_FIX = {"NOT_ENTAILED": "the viewer would take this clip to assert more than its speaker said in context: do not "
                          "frame or restate it",
          "POLARITY": "the framing flips what the speaker meant: do not characterise the speaker's view",
          "STRONGER": "the framing makes the speaker sound more certain than in context: do not restate or reinforce "
                      "the clip; keep any attribution's verb as hedged as the clip",
          "FALSE_RELATION": "the voice-over makes these speakers look like they respond to or agree WITH each other: "
                            "never relate one speaker to another"}


SAME_SPEECH_MIN_WORDS = 8         # ruling 76 (b): below this, only an equal text is the same speech
SAME_SPEECH_RUN = 3               # only runs of at least this many words in order count: never scattered common words


def same_speech(a, b):
    """RULING 76 (b): two texts of at least two words are the same speech when they are equal after normalisation
    (canon.canon_tokens), or, with the shorter at least SAME_SPEECH_MIN_WORDS long, when at least REPOST_ALIGN_MIN
    (ruling 53's 0.80) of the shorter one's words lie in runs of SAME_SPEECH_RUN or more words that the other says in
    the same order (difflib's matching blocks): a re-post cut a little differently is still the same speech; a few
    common words in common never are. It decides only what is EXCLUDED: a wrong match loses one moment (fail closed),
    a missed one would reuse delivered speech."""
    import difflib
    import canon
    ta, tb = canon.canon_tokens(a or ""), canon.canon_tokens(b or "")
    short = min(len(ta), len(tb))
    if short < 2:
        return False
    if ta == tb:
        return True
    if short < SAME_SPEECH_MIN_WORDS:
        return False
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    return sum(x.size for x in sm.get_matching_blocks() if x.size >= SAME_SPEECH_RUN) >= REPOST_ALIGN_MIN * short


def expired(m, now):
    """RULING 76 (a): the moment's source is older than the admitted window (package_pin.window_h(): WINDOW_H, or the
    one setting PP_WINDOW_H, the owner's 2 Dec 2026 rule) on the render clock, or its publish time cannot be read (never
    assumed fresh). No exception for a moment that is not time-sensitive."""
    import package_pin
    age = E.age_hours(m.get("published_at"), now)
    return age is None or age > package_pin.window_h()


def out_edges(router, ms, sources, ctx, cache_path=None, log=print, delivered=(), optout=frozenset(),
              seg_max=SEG_MAX_S, admit=None, recover=False):
    """RULING 162 (1) (orchestrator 07:45 ET Nov 24; pipeline/out_edge.py): the OUT edge of every moment of the pool,
    on the integrator's one question (owner_rules.out_edge). A moment whose thought runs on is REPLACED by its extension
    to the sentence that finishes it, which must also meet the pool's own rules (usable(): the 20 s clip, the 12 h
    window, never delivered); a moment that cannot be extended inside them is REFUSED; no answer is UNVERIFIED
    (ruling 160 (2a)). Every moment that may play carries its verdict (m["out_edge"]), which the pin's "out_edge" row
    seals. LEAN (2): recover=True adds the bounded recovery of out_edge.pool (window records, the re-anchored OUT edge,
    one shortening to a clip of at least SHORT_CLIP_S). -> (the moments, the record)."""
    import out_edge as OE
    kept, rec = OE.pool(router, ms, sources, ctx, cache_path=cache_path, log=log, admit=admit, recover=recover,
                        floor_s=SHORT_CLIP_S if recover else None)
    ext = [m for m in kept if (m.get("derived_from") or {}).get("ruling") == OE.RULING]
    if ext:
        ok, why = usable(ext, ctx, delivered, optout, seg_max)
        good = {m["moment_id"] for m in ok}
        for parent, vid in list(rec["extended"].items()) + list((rec.get("shortened") or {}).items()):
            if vid not in good:                          # the new span breaks a pool rule: the parent is refused
                rec["refused"][parent] = f"its extension {vid} breaks a pool rule: {str(why.get(vid))[:200]}"
                (rec["extended"] if parent in rec["extended"] else rec["shortened"]).pop(parent, None)
        ext_ids = {m["moment_id"] for m in ext}
        kept = [m for m in kept if m["moment_id"] not in ext_ids or m["moment_id"] in good]
    return kept, rec


def usable(moments, ctx, delivered=(), optout=frozenset(), seg_max=SEG_MAX_S):
    """delivered: moment ids, or {"video_id", "start", "end"[, "text", "pin"]} of every DELIVERED clip. A moment that
    overlaps a delivered one in the same video is not novel (audit p2 U2: an id changes when a record is re-punctuated),
    and (RULING 76 b) neither is the same speech (same_speech) anywhere: re-posted by another channel, or said again
    at another time of the same video (audit 1810 C3: "never reuse any of it"). RULING 76 (a): a moment whose source
    is over 12 h old on the render clock (ctx.now) is expired. seg_max: the longest clip (L-u's 20 s per source video
    for a medley; RULING 90's 35 s for a spotlight, the orchestrator's 22:58 note)."""
    ids = {d for d in delivered if isinstance(d, str)}
    spans = [d for d in delivered if isinstance(d, dict)]
    out, why = [], {}
    for m in moments:
        mid = m["moment_id"]
        overlap = any(d.get("video_id") == m["video_id"] and float(d["start"]) < float(m["end"]) and
                      float(m["start"]) < float(d["end"]) for d in spans)
        if expired(m, ctx.now):                    # first (audit 1810 C2): its why agrees with ruling 76 (d)'s count
            why[mid] = (f"ruling 76 (a): published {m.get('published_at')}, over "
                        f"{__import__('package_pin').window_h():g} h before the render clock "
                        f"{ctx.now.isoformat(timespec='seconds')}: expired")
        elif not m.get("on_screen_ok"):
            why[mid] = "not eligible on screen: " + "; ".join(
                f"{r}: {', '.join(v['reasons'])}" for r, v in (m.get("eligibility") or {}).items() if not v["ok"])
        elif m.get("excluded"):
            why[mid] = f"hard exclusion (L-u): {m['excluded']}"
        elif mid in ids or overlap:
            why[mid] = "delivered (or overlaps a delivered moment)"
        elif any(d.get("text") and same_speech(d["text"], m.get("text")) for d in spans):
            d = next(d for d in spans if d.get("text") and same_speech(d["text"], m.get("text")))
            why[mid] = (f"ruling 76 (b): the same speech as a delivered clip ({d.get('pin')}: {d.get('video_id')} "
                        f"{d.get('start')}-{d.get('end')})" +
                        (", re-posted in another video" if d.get("video_id") != m["video_id"] else
                         ", said again at another time of the same video"))
        elif m["channel_id"] in optout:
            why[mid] = "channel opted out"
        elif m.get("duration_s") is None or m["duration_s"] > seg_max:
            why[mid] = f"{m.get('duration_s')} s: over the {seg_max} s per source video (L-u) or unmeasured"
        elif time_sensitive(m) and (E.age_hours(m["published_at"], ctx.now) is None or
                                    E.age_hours(m["published_at"], ctx.now) > TIME_SENSITIVE_H):
            why[mid] = f"time-sensitive words from a source older than {TIME_SENSITIVE_H} h (L-v 3)"
        elif (m.get("speaker") or {}).get("turn_change_inside") is True:
            why[mid] = "a speaker change inside (L-v 1)"
        else:
            out.append(m)                              # an unmeasured speaker is a CANDIDATE; L-v 2 decides (M11)
    return out, why


def time_sensitive(m):
    """L-v 3, MEASURED (audit C2 K6): the miner's flag, OR a recency word / a current-kind price in the clip's own
    words."""
    t = m.get("text") or ""
    return "time_sensitive" in m.get("risk", []) or bool(VF.time_words(t)) or \
        any(kind == "current" for _, kind in VF.price_mentions(t))


FINAL_TAIL_S = E.TAIL_S             # what a final adds to its word spans (credits card + sign-off, outro, cut edges, pads)


def runtime(segs, vo_lines):
    """The FACTORY's own estimate, the one its hard 60-70 s check reads (edl_rules._r4_moments, main a5ec0f17: "hook +
    clips + VO + FINAL_TAIL_S", each VO line "words / 2.5 + the 1.0 s pre-roll"): segments' word spans + every VO line
    (intro, bridges) at R4_WPS w/s + R4_PREROLL_S each + FINAL_TAIL_S (the sign-off is inside it). It replaced (07:42)
    this module's own estimate (2.6 w/s, no pre-roll, a fixed tail + the sign-off), which ran 3-4 s lower than the
    factory's on three VO lines. Neither is a measurement: the render measures the final (design section 8, open)."""
    vo = sum(len(t.split()) / R4_WPS + R4_PREROLL_S for t in vo_lines if t and t.strip())
    return round(sum(m["duration_s"] for m in segs) + vo + FINAL_TAIL_S, 2)


MOMENTS_TAKEAWAY_WORD_CAP = 30     # orchestrator 08:40 ruling 10: the VO line after the LAST clip (the takeaway) of a
                                   # moments pin; bridges BETWEEN clips keep config.BRIDGE_WORD_CAP (20)
R4_MOMENTS_SHARE = 0.45            # orchestrator 08:29 ruling 9: moments-first VO up to 45 % of the TOTAL runtime (06:00
                                   # ruling 4 said 40 %); a VO line after the hook, after every clip and after the last
                                   # clip; 60-70 s stays hard


LY_CLIPS = (2, 4)                  # L-y 4: 3 to 5 clips = the hook + 2-4 clips, back to back (the medley)
LY_TAKEAWAY_MIN_WORDS = 8          # L-y 5: one or two sentences
LY_TAKEAWAY_MAX_WORDS = HS.TAKEAWAY_MAX_WORDS   # ruling 6 (22:40): at most 20 words for a new takeaway; ruling 10's
                                   # MOMENTS_TAKEAWAY_WORD_CAP (30) stays the factory's upper bound in R4
LY_BRIDGE_WORDS = 12               # L-y 2: the one exceptional bridge, "as short as it can be" (asked of the writer;
                                   # config.BRIDGE_WORD_CAP 20 stays the hard bound, ly_shape)
LY_BRIDGE_MIN_WORDS = 3            # the shortest bridge a first write budgets for ("Next, on keys.")
LY_MAX_BRIDGES = 1                 # L-y 2: at most ONE bridge per video
LY_AIM_S = (61.5, 68.5)            # the takeaway's length aims the factory's estimate here when the clips allow it
                                   # (inside 60-70 s with margin: the voice measured 2.91 w/s vs R4's 2.5, ruling 12)
LY_LINEUPS = 2                     # line-ups tried per angle (a clips-alone failure drops its weak clips once)
LY_FLOOR_S = 30.0                  # RULINGS 148 (1) / 149 (orchestrator 09:56 ET Nov 18, standing from the 12:00 build):
                                   # a medley's clips may total down to this in the never-empty pass; under
                                   # medley_content_range()'s lo the package carries RUNTIME_SHORT; under it, refused
LY_SHORT_SPAN_WORDS = 4            # clips too short to land 60 s: the takeaway is asked within this of its longest
RUNTIME_SHORT = "This video runs {n} seconds, shorter than usual."   # 148 (1): the flag, NN the factory's estimate
_FLOOR = None                      # LY_FLOOR_S while build() runs the never-empty pass (set and cleared there only)
NO_LINE_FLAG = "No closing line: our writers did not produce one that adds value."   # RULING 162 (2) (orchestrator
#   07:45 ET Nov 24, from PBX's review of afd8977d): "IF NO LINE PASSES BOTH [fidelity and value]: the video carries NO
#   closing VO line at all and goes from the last clip straight to the outro tag, with one flag". Ruling 150 (a value
#   grade as a flag) is REVERSED for this line and ruling 156's plain fallback lines are WITHDRAWN, their templates deleted


def medley_content_range(n_bridges=0, bridge_words=LY_BRIDGE_WORDS):
    """Seconds the clips may fill so that ONE takeaway of LY_TAKEAWAY_MIN_WORDS..LY_TAKEAWAY_MAX_WORDS words (and
    n_bridges bridges of bridge_words) lands the factory's estimate (runtime()) inside 60-70 s (L-y 4)."""
    extra = n_bridges * (bridge_words / R4_WPS + R4_PREROLL_S)
    lo = RUNTIME_S[0] - FINAL_TAIL_S - extra - (LY_TAKEAWAY_MAX_WORDS / R4_WPS + R4_PREROLL_S)
    hi = RUNTIME_S[1] - FINAL_TAIL_S - extra - (LY_TAKEAWAY_MIN_WORDS / R4_WPS + R4_PREROLL_S)
    return round(lo, 2), round(hi, 2)


def ly_lo(lo):
    """RULINGS 148 (1) / 149: the clips' seconds floor of a line-up: lo, or LY_FLOOR_S under it while the never-empty
    pass runs. Only the acceptance reads it; a search's preference keeps the calibrated middle."""
    return lo if _FLOOR is None else min(lo, _FLOOR)


def runtime_short(pk):
    """RULINGS 148 (1) / 149: the plain sentence of a medley sealed under 60 s by the never-empty pass (its clips at
    LY_FLOOR_S or more, the factory's estimate under RUNTIME_S[0]): RUNTIME_SHORT with NN the estimate in whole
    seconds. None in the clean pass, for any other shape, at 60 s or more, or under the floor."""
    est = pk.get("runtime_s_estimate")
    if _FLOOR is None or pk.get("shape") != "medley" or not isinstance(est, (int, float)) or isinstance(est, bool) \
            or est >= RUNTIME_S[0] or sum(sg["duration_s"] for sg in pk.get("segments") or []) < _FLOOR:
        return None
    return RUNTIME_SHORT.format(n=int(round(est)))


def bridge_budget(content_s):
    """For a line-up that must carry one bridge (L-y 2), before the bridge is written: (n, (lo, hi)), the largest bridge
    limit n <= LY_BRIDGE_WORDS words such that ANY bridge of LY_BRIDGE_MIN_WORDS..n words with a takeaway of lo..hi
    words lands the factory's estimate in 60-70 s (the two budgets overlap), or None when no bridge fits these clips
    (audit 2030 C3: the writer is never handed a range that a legal bridge can push outside 60-70 s)."""
    w = lambda n: [" ".join(["word"] * n)]
    short = takeaway_budget(content_s, w(LY_BRIDGE_MIN_WORDS))
    if short is None:
        return None
    for n in range(LY_BRIDGE_WORDS, LY_BRIDGE_MIN_WORDS - 1, -1):
        long_ = takeaway_budget(content_s, w(n))
        if long_ is not None and max(short[0], long_[0]) <= min(short[1], long_[1]):
            return n, (max(short[0], long_[0]), min(short[1], long_[1]))
    return None


def takeaway_budget(content_s, other=()):
    """(lo, hi) words for the takeaway, given the clips' seconds and the other VO lines' texts (a bridge): the factory's
    estimate (runtime()) inside LY_AIM_S when the clips allow it, else inside 60-70 s; never under
    LY_TAKEAWAY_MIN_WORDS, above house style's cap (20, ruling 6) or past R4's share. None when no length lands 60-70 s."""
    other = [t for t in other if t and t.strip()]
    fixed = content_s + FINAL_TAIL_S + sum(len(t.split()) / R4_WPS + R4_PREROLL_S for t in other)
    words_at = lambda s: R4_WPS * (s - fixed - R4_PREROLL_S)     # the takeaway's words that land the estimate at s
    cap = min(LY_TAKEAWAY_MAX_WORDS,
              r4_max_vo_words(content_s, 1 + len(other)) - sum(len(t.split()) for t in other))
    for a, b in (LY_AIM_S, RUNTIME_S):
        lo, hi = max(LY_TAKEAWAY_MIN_WORDS, math.ceil(words_at(a) - 1e-9)), min(cap, math.floor(words_at(b) + 1e-9))
        if lo <= hi:
            return lo, hi
    if _FLOOR is not None and content_s >= _FLOOR and LY_TAKEAWAY_MIN_WORDS <= cap < words_at(RUNTIME_S[0]):
        return max(LY_TAKEAWAY_MIN_WORDS, cap - LY_SHORT_SPAN_WORDS), cap     # RULINGS 148 (1) / 149: clips too short
    return None                                                               # to land 60 s: the longest takeaway


def r4_max_vo_words(content_s, n_vo):
    """The most VO words (intro + bridges) the moments-first R4 allows: edl_rules' own estimate (words / 2.5 + 1 s per
    VO line) <= R4_MOMENTS_SHARE of the runtime estimate (runtime(): content + that VO + FINAL_TAIL_S)."""
    # VO_s = w / R4_WPS + PRE * n ; runtime = content + VO_s + TAIL ; VO_s <= SHARE * runtime
    vo_max = R4_MOMENTS_SHARE * (content_s + FINAL_TAIL_S) / (1 - R4_MOMENTS_SHARE)
    return max(0, int(R4_WPS * (vo_max - R4_PREROLL_S * n_vo)))


def min_vo_words(content_s, n_vo=2):
    """The fewest VO words (intro + bridges) that land 60 s by the factory's estimate (runtime())."""
    return max(0, int(R4_WPS * (RUNTIME_S[0] - content_s - FINAL_TAIL_S - R4_PREROLL_S * n_vo) + 0.999))


def content_range(n_clips=2):
    """Seconds the segments may fill so that some VO lands the runtime in 60-70 s AND fits R4 (one VO line for the
    intro + one bridge per clip but the last)."""
    n_vo = 1 + (n_clips - 1)
    lo = next(c / 10 for c in range(200, 700) if min_vo_words(c / 10, n_vo) <= r4_max_vo_words(c / 10, n_vo))
    return lo, RUNTIME_S[1] - FINAL_TAIL_S - VO_S[0] - R4_PREROLL_S * n_vo          # runtime()'s own terms


def r4(pk):
    """R4 for a moments-first package, as the orchestrator ordered it at 06:00 (ruling 4; the integrator brings
    edl_rules.rule_r4 to it; the cap is 45 % since ruling 9, 08:29): VO (intro + bridges, edl_rules' estimate 2.5 w/s +
    1 s per line) <= R4_MOMENTS_SHARE of the runtime
    estimate; the word caps of config.py (the takeaway after the LAST clip: MOMENTS_TAKEAWAY_WORD_CAP, ruling 10);
    at most one VO line after each clip (the last clip included).
    -> (ok, reason). The share over clips + VO (today's edl_rules denominator) is reported beside it."""
    from config import BRIDGE_WORD_CAP, INTRO_WORD_CAP
    n_clips = len(pk["segments"]) - 1
    words = [len((pk["vo"]["intro"] or "").split())] + [len(b.split()) for b in pk["vo"]["bridges"]]
    n_lines = (1 if pk["vo"]["intro"] else 0) + len(pk["vo"]["bridges"])
    vo_s = sum(words) / R4_WPS + R4_PREROLL_S * n_lines
    share = vo_s / pk["runtime_s_estimate"]
    share_old = vo_s / (sum(sg["duration_s"] for sg in pk["segments"]) + vo_s)
    after = list(pk["vo"]["bridges_after_clip"])
    fails = []
    if words[0] > INTRO_WORD_CAP:
        fails.append(f"intro {words[0]} words (max {INTRO_WORD_CAP})")
    for i, w in enumerate(words[1:]):          # ruling 10: the line after the LAST clip is the takeaway (cap 30)
        last = i < len(after) and after[i] == n_clips
        cap = MOMENTS_TAKEAWAY_WORD_CAP if last else BRIDGE_WORD_CAP
        if w > cap:
            fails.append(f"{'takeaway' if last else 'bridge'} {i + 1} {w} words (max {cap})")
    if len(set(after)) != len(after) or any(type(a) is not int or not 1 <= a <= n_clips for a in after):
        fails.append(f"bridges after clips {after}: one per clip, 1..{n_clips}")
    if share > R4_MOMENTS_SHARE:
        fails.append(f"VO={share:.1%} of the runtime (max {R4_MOMENTS_SHARE:.0%})")
    note = f"VO {vo_s:.1f} s = {share:.1%} of the {pk['runtime_s_estimate']} s runtime ({share_old:.1%} of clips + VO)"
    return (not fails), ("R4 (moments-first, 06:00) FAIL: " + "; ".join(fails) if fails else
                         "R4 (moments-first, 06:00) PASS") + f" | {note}"


def _name(m, ctx):
    return (ctx.channel(m["channel_id"]) or {}).get("display_name") or m["channel_name"]


def signoff(segs, ctx):
    """L-a: the spoken sign-off names exactly the credit set, hook first (code, never the model)."""
    names = list(dict.fromkeys(_name(m, ctx) for m in segs))
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + f", and {names[-1]}"
    return f"Clips today from {who}. Go follow them for more. Links are below."


def utc_z(when):
    """An ISO 8601 time with its offset -> "YYYY-MM-DDTHH:MM:SSZ" (UTC), or None when it cannot be read (the pin then
    refuses it: ruling 1, 22:40, recency on the render clock needs the source's publish time)."""
    from datetime import datetime, timezone
    try:
        t = datetime.fromisoformat(str(when).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return None if t.tzinfo is None else t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def labels(n):
    """The segments' labels in play order: the hook, then clip_01 ... (the renderer's clip index = the position)."""
    return ["hook" if i == 0 else f"clip_{i:02d}" for i in range(n)]


def _package(segs, ctx, fields, vo_kind, vo, lines):
    vo_words = sum(len(x["text"].split()) for x in lines if x["slot"] not in ("title", "caption"))
    pk = {"schema": "pp.package/1", "type": fields.get("type", "moments"), "angle": fields.get("angle", ""),
          "vo_kind": vo_kind, "style": fields.get("style"),
          "segments": [{"label": lb, "moment_id": m["moment_id"],
                        **({"source_key": m["source_key"]} if m.get("source_key") else {}),   # a window moment's
                        "video_id": m["video_id"], "channel_id": m["channel_id"], "channel": _name(m, ctx),
                        "k0": m["sentences"][0], "k1": m["sentences"][1], "words": m["words"],
                        "start": m["start"], "end": m["end"], "duration_s": m["duration_s"], "text": m["text"],
                        "published_at": m["published_at"], "transcript_sha256": m["transcript_sha256"],
                        "time_sensitive": bool(time_sensitive(m)),          # ruling 1 (22:40): L-v 3 on the render
                        "source_published_at": utc_z(m.get("published_at")),  # clock, both sealed in the pin
                        "url_30s_before": f"https://www.youtube.com/watch?v={m['video_id']}&t={max(0, int(m['start']) - 30)}s",
                        **({"trimmed_leading": m["trimmed_leading"], "untrimmed_start": m["untrimmed_start"]}
                           if m.get("trimmed_leading") else {}),
                        **({"heard": m["heard"]} if m.get("heard") else {}),   # RULING 163 (2)(b): the context checks
                        #   read a corrected clip's words, never the transcript's (context_integrity._window_text)
                        **({"visual": __import__("visual_pin").sealed(__import__("visual_pin").current(
                            m["visual"]))}         # ruling 70: sealed; RULING 161: under today's rules (audit 0814 C2)
                           if m.get("visual") else {}),
                        **({"visible_sponsor_graphics": __import__("visual_pin").sponsor_graphics(m["visual"])}
                           if __import__("visual_pin").sponsor_graphics(m.get("visual")) else {}),   # RULING 161:
                        #   information, sealed (package_pin.SEALED_LATER), never a flag, never counted
                        **({"scorer_verdict": verdict_of(m)}  # ruling 56: "seal only what it affirms" (the pin
                           if (verdict_of(m) or {}).get("affirmed") is True else {})}   # refuses any other)
                       for lb, m in zip(labels(len(segs)), segs)],
          "vo": dict(vo, signoff=signoff(segs, ctx)),
          "title": fields["title"]["text"], "caption": fields["caption"]["text"],
          "hook_first_words": " ".join(segs[0]["text"].split()[:8]),
          "lines": lines}
    vo_lines = [pk["vo"]["intro"]] + list(pk["vo"]["bridges"])
    pk["runtime_s_estimate"] = runtime(segs, vo_lines)
    pk["runtime_note"] = (f"segments {sum(m['duration_s'] for m in segs):.2f} s (word timing) + VO {vo_words} words at "
                          f"{R4_WPS} w/s + {R4_PREROLL_S} s pre-roll per line + tail {FINAL_TAIL_S} s (sign-off, credits, "
                          f"outro, edges): the factory's own R4 estimate; the render measures the final")
    return pk


def assemble(order, by_id, fields, ctx, vo_kind):
    """The PBX MAX v3 shape (an intro after the hook and a line after clips; the orchestrator's given packages of the
    night of Nov 11-12). L-y's medley is assemble_medley()."""
    segs = [by_id[i] for i in order]
    lines = [dict(fields["intro"], slot="intro")] + \
        [dict(b, slot=f"bridge_{i + 1}") for i, b in enumerate(fields["bridges"])] + \
        [dict(fields["title"], slot="title"), dict(fields["caption"], slot="caption")]
    vo = {"intro": fields["intro"]["text"], "bridges": [b["text"] for b in fields["bridges"]],
          "bridges_after_clip": list(range(1, len(fields["bridges"]) + 1))}      # the renderer's after_clip
    return _package(segs, ctx, fields, vo_kind, vo, lines)


def assemble_medley(order, by_id, fields, ctx, vo_kind):
    """L-y: the clips back to back, ONE takeaway after the last clip (slot "takeaway", the renderer's after_clip = the
    last clip), and at most one bridge: after the hook it is the renderer's intro slot (slot "intro"), after clip k it is
    a bridge after_clip k (slot "bridge_1"). fields: takeaway, bridge (None or {"text", "cites", "why"}), bridge_after
    (None, 0 = after the hook, or k), title, caption."""
    segs = [by_id[i] for i in order]
    n_clips = len(segs) - 1
    b, k, t = fields.get("bridge"), fields.get("bridge_after"), fields.get("takeaway")
    if b is not None and (type(k) is not int or not 0 <= k < n_clips):
        raise ValueError(f"a bridge sits at a join between two clips: after 0..{n_clips - 1}, not {k!r}")
    if t is None and b is not None:
        raise ValueError("a no-voice medley carries no bridge either (ruling 3, 22:40: clips back to back)")
    mid = b is not None and k > 0
    lines = ([dict(b, slot="intro")] if b is not None and k == 0 else []) + \
        ([dict(b, slot="bridge_1")] if mid else []) + \
        ([dict(t, slot="takeaway")] if t is not None else []) + \
        [dict(fields["title"], slot="title"), dict(fields["caption"], slot="caption")]
    vo = {"intro": b["text"] if b is not None and k == 0 else None,
          "bridges": ([b["text"]] if mid else []) + ([t["text"]] if t is not None else []),
          "bridges_after_clip": ([k] if mid else []) + ([n_clips] if t is not None else [])}
    pk = _package(segs, ctx, fields, vo_kind, vo, lines)
    pk["shape"] = "medley"
    pk["btc_screen"] = {"pattern": E.BTC_SCREEN.pattern, "source": E.BTC_SCREEN_SOURCE}   # ruling 34: sealed (to_pin)
    pk["bridge"] = None if b is None else {"after": pk["segments"][k]["label"], "after_clip": k,
                                           "join": f"{pk['segments'][k]['label']} -> {pk['segments'][k + 1]['label']}",
                                           "text": b["text"], "why": b.get("why"),
                                           "confirmed_by": fields.get("bridge_confirmed_by")}
    pk["supply_exception"] = fields.get("supply_exception")
    pk["no_voice"] = fields.get("no_voice")
    return pk


# ── step A once per moment (orchestrator 05:25 item 5) ──

STEP_A_VERSION = hashlib.sha256(CI.STEP_A.encode()).hexdigest()[:12]
STEP_A_SUPPORT_VERSION = hashlib.sha256(CI.STEP_A_SUPPORT.encode()).hexdigest()[:12]   # a supporting clip, asked
#   with the words the video plays before it (m["preceding"]: the execution owner, 8 Dec 2026 22:50 ET)
HELD = "STEP_A_HELD (ruling 102)"   # RULING 102 (13:02 Nov 14): no leg ANSWERED: held for THIS build, never refused, never
LAST_RESORT = "local_judge:"       # cached, retried next build. The local judge's verdicts: ruling 87's last resort,
#                                    recorded as such on the pin (last_resort_note: the medley's context_a row, the
#                                    spotlight's step_a_two_families row) and on STATE line 1 (the build's line)


def held_why(e):
    """RULING 102: the reason a step-A call that gave no verdict leaves on its moments: HELD for this build, retried
    next build (every leg unavailable, past its deadline, breaker-open, refused or out of contract; ruling 48's cap; any
    error of the call), never a refusal. The one exception is the moment's own context: CONTEXT_TOO_LONG (law L-s never
    truncates a window, so no retry can answer it) -> STEP_A_REFUSED."""
    if isinstance(e, ValueError) and str(e).startswith("CONTEXT_TOO_LONG"):
        return f"STEP_A_REFUSED: {str(e)[:200]}"
    return f"{HELD}: no step-A verdict ({type(e).__name__}: {str(e)[:160]}); held for this build, retried next build"


def is_held(why):
    """RULING 102: a moment's step-A reasons say HELD (no answer), not a verdict's refusal."""
    return bool(why) and all(str(w).startswith(HELD) for w in why)


BUDGET_WORDS = re.compile(r"SpendLimit|CompletionReserve|completion reserve|spend stop|CeilingRefused")


def is_budget(why):
    """C (the owner, 15:55 ET Nov 25: "Budget exhaustion is not provider unavailability"): a held moment's step-A call
    was refused FOR MONEY (the spend stop, ruling 48; the completion reserve, lean (5); the one ledger's ceiling), not
    left unanswered by a provider. It has no verdict all the same (is_held: never a pass, never a refusal), but it is
    listed in budget_102, never in ruling 102's held_102, and classed budget_refused, never provider_unavailable."""
    return is_held(why) and any(BUDGET_WORDS.search(str(w)) for w in why)


def held_and_budget(fails, mids):
    """-> ({"first"/"second": ...} ready lists) the provider-held ids and the budget-refused ids of `mids`, by their
    step-A reasons in `fails` (ruling 102 / C)."""
    return (sorted(mid for mid in mids if is_held(fails.get(mid)) and not is_budget(fails.get(mid))),
            sorted(mid for mid in mids if is_budget(fails.get(mid))))


PENDING = "PENDING: the second vendor's step A is asked when a line-up selects this moment (A)"
#   A (the owner, 15:55 ET Nov 25: "the deferred second-vendor verification for all three selected lineup segments"):
#   on the lean path a moment cleared by its FIRST vendor's step A carries this until a provisional line-up that passed
#   its join table and its clips-alone verdict asks its second vendor's verdict; pending is never a pass anywhere
DEFERRED_LINEUPS_MAX = 3           # F: at most this many line-ups have their deferred second-vendor verdicts asked in one
#   build; then the search stops. From the recorded costs (builds 171-172): one full evaluation (the join table, the
#   clips-alone verdict, the deferred call) bills $0.03-0.11 and reserves at most $0.106 at a time; three cost at most
#   $0.33 billed, inside even the $1.50 day's search room on build 172's numbers for one, and the $3.00 exception's for
#   three. Build 171 entered 3 line-ups; no recorded build had a 4th that could pass where the first three did not


def second_pass_of(router, first, verdicts):
    """A: the passing second-vendor step-A verdict among `verdicts` (a moment's a_two list) from a back-end off its
    FIRST verdict's vendor and family (law L-m), never the local judge's (ruling 127 (2)); else None. A verdict with
    failures, or one from the first's vendor or family, is never it."""
    b1 = router.backends.get(first.get("backend")) if isinstance(first, dict) else None
    if b1 is None:
        return None
    for v in verdicts or []:
        b2 = router.backends.get(v.get("backend")) if isinstance(v, dict) else None
        if b2 is not None and b2.vendor != b1.vendor and b2.family != b1.family and \
                not str(v.get("backend")).startswith(LAST_RESORT) and not CI.a_failures(v):
            return v
    return None


def second_holds(router, mid, a_first, a_two, soft_two=(), soft=False):
    """A: the moment holds its second-vendor verdict: a PASS off its first verdict's vendor and family
    (second_pass_of), or in the never-empty pass a refusal for soft codes only by the second family (ruling 137 stage
    2a, flagged). Pending, a FAIL, no answer, a refusal for money, or the first's vendor or family: never."""
    if not isinstance(a_first.get(mid), dict):
        return False
    return bool(soft and mid in soft_two) or second_pass_of(router, a_first.get(mid), a_two.get(mid)) is not None


def seal_second_refusal(router, segments, a_first, a_two, soft_two=(), soft=False, sv=None):
    """A: THE SEAL REFUSES unless every segment of THIS line-up, its opener first, holds its second-vendor verdict
    (second_holds). -> why, or None."""
    for sg in segments or []:
        mid = sg.get("moment_id")
        if not second_holds(router, mid, a_first, a_two, soft_two, soft):
            return (f"A: the seal refuses: {sg.get('label')} {mid} holds no PASS second-vendor verdict off its first "
                    f"verdict's vendor and family ({str((sv or {}).get(mid, PENDING))[:160]})")
    return None


def soft_codes(f):
    """RULING 137: a step-A refusal's codes when every one is SOFT (STEP_A_SOFT) and it is a refusal, not a held
    moment (ruling 102), else None (a hard code, a hold, or no refusal keeps it as it was)."""
    return sorted({str(c) for c in f}) if f and not is_held(f) and all(str(c) in STEP_A_SOFT for c in f) else None


def add_flags(m, codes):
    """RULING 137: the moment carries every soft step-A code any screen gave it (each becomes one plain sentence)."""
    m["step_a_flags"] = sorted(set(m.get("step_a_flags") or []) | set(codes))
    return m


def context_soft(cx, labels):
    """THE 21:36 ET Nov 23 QUESTION'S DEFAULT (line 1; no answer by 21:46): in the never-empty pass, a context-integrity
    failure on the assembled video whose EVERY violation is one of step A's SOFT codes (STEP_A_SOFT) on a CLIP
    (`labels`: the package's segment labels) is the same doubt step A flags (ruling 137 stage 1), one kind each, the clips
    named (ruling 155): -> {label: [codes]}; else None (any other code, a violation on our lines, or an unmeasured
    verdict stays as ruled)."""
    vs = list((cx or {}).get("violations") or [])
    if (cx or {}).get("measured") is not True or not vs or not all(   # audit 20261123_2240 (qwen F1): a verdict not
        #   measured exactly True (absent, None) never softens
            v.get("rule") in STEP_A_SOFT and v.get("segment") in labels and not v.get("slot") for v in vs):
        return None
    out = {}
    for v in vs:
        out.setdefault(v["segment"], [])
        if v["rule"] not in out[v["segment"]]:
            out[v["segment"]].append(v["rule"])
    return out


def soft_second(cleared, a_two, off_fail):
    """RULING 137 STAGE 2a: the moments the SECOND family refused for soft codes only stay, flagged (the same step-A
    rule as the first screen's: soft_codes). -> {moment_id: codes}; the moments in cleared carry them."""
    out = {}
    for mid, m in cleared.items():
        c = soft_codes(off_fail.get(mid)) if mid not in a_two else None
        if c:
            out[mid] = c
            add_flags(m, c)
    return out


def soft_step_a(ms, a_by, fails):
    """RULING 137 STAGE 1: the moments step A refused for SOFT codes only (STEP_A_SOFT): a step-A answer on file, a
    refusal (never a held one, ruling 102), and every code soft (one hard code keeps it out). -> {moment_id: a copy of
    the moment carrying "step_a_flags", its codes}."""
    out = {}
    for m in ms:
        c = soft_codes(fails.get(m["moment_id"])) if m["moment_id"] in a_by else None
        if c:
            out[m["moment_id"]] = dict(m, step_a_flags=c)
    return out


def cleared_pool(ms, a_by, fails, soft=False):
    """The moments that cleared step A (an answer on file, no failure), and in the never-empty pass (RULING 137
    stage 1, soft=True) also those soft_step_a lets back, flagged. -> (cleared {id: moment}, back {id: moment})."""
    cleared = {m["moment_id"]: m for m in ms if m["moment_id"] in a_by and not fails.get(m["moment_id"])}
    back = soft_step_a(ms, a_by, fails) if soft else {}
    cleared.update(back)
    return cleared, back


def local_held(a):
    """RULING 127 (2) (orchestrator 21:30 ET Nov 16): a step-A verdict from the local judge (gemma3:27b, ruling 87's last
    resort), PASS or REFUSE, is never final while a Heimdall family can be asked: HELD, 'local, provisional', never
    cached, asked again next build; a sealed package needs the second screen from a real second family. -> the reason."""
    why = CI.a_failures(a)
    return (f"{HELD}: local, provisional (ruling 127 (2)): the local judge {a.get('backend')}'s verdict "
            f"({'refuse: ' + '+'.join(map(str, why)) if why else 'pass'}) is never final while a Heimdall family can "
            f"be asked; never cached; held for this build, retried next build")


def last_resort_of(verdicts):
    """RULING 102: the back-ends among `verdicts` (A items) that are the local judge's (ruling 87's last resort)."""
    return sorted({str(a.get("backend")) for a in verdicts or () if isinstance(a, dict)
                   and str(a.get("backend")).startswith(LAST_RESORT)})


def last_resort_note(by):
    """RULING 102: the pin's record of the local judge's step-A verdicts ({label or moment id: back-end}), or None."""
    return {"rule": "ruling 87's last resort: no faster leg answered, so the local gemma3:27b on GPU0 (the "
                    "integrator's judge service) gave this step-A verdict (the last leg of step A's second family "
                    "under ruling 102, or of Plan B's chain under ruling 87)",
            "verdicts": dict(sorted(by.items()))} if by else None


def _load_store(store):
    if not store or not os.path.exists(store):
        return {}
    with open(store) as f:
        return json.load(f)


CACHE_LOCK = threading.Lock()      # ruling 58 / 59: a cache file is merged under one lock (parallel step-A batches)


def text_sha(text):
    """The sha256 of a text's UTF-8 bytes (ruling 58: a cached verdict is for exactly this text)."""
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def _load_cache(path):
    """A verdict cache shared by every build (ruling 58 / 59): {key: {back-end: verdict}}. A missing or unreadable
    file is an empty cache (the verdicts are asked again and paid for again, never invented)."""
    try:
        with open(path) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def step_a_key(m, context):
    """RULING 58 / RULING 126 (1): a step-A verdict's cache key: the moment id, the sha256 of its text, the sha256 of the
    exact context step A reads, and the prompt's version. The show date enters the context's sha ONLY for a moment that
    holds time words (time_sensitive: the miner's flag, a recency word or a current price in its own words); a moment
    with none is judged the same on any date and is never paid for again because a clock rolled over."""
    kc = context if time_sensitive(m) else {k: v for k, v in context.items() if k != "show_date"}
    return f"{m['moment_id']}:{text_sha(m['text'])}:{text_sha(json.dumps(kc, sort_keys=True))}:" \
           f"{STEP_A_SUPPORT_VERSION if context.get('preceding') else STEP_A_VERSION}"


def preceding_text(m):
    """The words the video plays right before a SUPPORTING clip (m["preceding"]["text"], set by the line-up that plays
    it), or None: an opener, or a clip asked alone, has none and is asked STEP_A itself."""
    p = m.get("preceding")
    t = (p or {}).get("text") if isinstance(p, dict) else None
    return t.strip() if isinstance(t, str) and t.strip() else None


def store_key(m, version_of=None):
    """The build ledger's key of a moment's step-A verdict: its id and the prompt's version; a supporting clip's also
    names the words it was asked after (another predecessor is another question)."""
    pre = preceding_text(m)
    return (f"{m['moment_id']}:{STEP_A_SUPPORT_VERSION}:{text_sha(pre)}" if pre else
            f"{m['moment_id']}:{STEP_A_VERSION}")


def step_a_old_keys(m, context, now):
    """RULING 126 (1), for a moment with no time words: the keys its verdict was cached under before the date left the
    key (the context with the UTC show date in it, today's and yesterday's: all a moment inside the 12-hour window can
    hold) -> [key]. Read once; the verdict found is written again under step_a_key."""
    from datetime import timedelta
    return [f"{m['moment_id']}:{text_sha(m['text'])}:"
            f"{text_sha(json.dumps(dict(context, show_date=(now - timedelta(days=k)).strftime('%Y-%m-%d')), sort_keys=True))}"
            f":{STEP_A_VERSION}" for k in (0, 1)]


def _cache_put(path, new):
    """Merge {key: {back-end: verdict}} into the cache file (read again under the lock, .tmp then rename)."""
    if not path or not new:
        return
    with CACHE_LOCK:
        db = _load_cache(path)
        for k, by_b in new.items():
            db[k] = dict(db.get(k) if isinstance(db.get(k), dict) else {}, **by_b)
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path + ".tmp", "w") as f:
            json.dump(db, f, indent=1)
        os.replace(path + ".tmp", path)


def src_of(x, sources):
    """A moment's (or a package segment's) own Source: context_integrity.source_for, the one lookup rule."""
    return CI.source_for(x, sources)


def prescreen(router, ms, sources, ctx, writer_vendor, writer_family=None, n=PRESCREEN_N, batch=PRESCREEN_BATCH,
              store=None, log=print, cache=None, deadline_s=None, kind="step_a_first", failover=None, plan_only=False):
    """Step A (context only, package-independent by law L-s): ({moment_id: A item}, {moment_id: [failing rules]},
    {vendor}, {family}). RULING 58 (11:00 Nov 13): n None (the default) screens EVERY usable moment, the miner's best
    first (rank_score); a number keeps the old cap (distinct channels first). Each moment is paid for ONCE: a verdict
    from a back-end off the writers' vendor and family is reused from this build's ledger (`store`), else from the
    step-A cache every build shares (`cache`), keyed by the moment id, the sha256 of its text, the sha256 of the exact
    context step A reads (its window, title, channel, publish time and the show date, so time words are judged again on
    a new show date) and the step-A prompt's version. The batches run in parallel (PRESCREEN_WORKERS), each with the
    seed of its place in the queue. Only a parsed verdict is stored: a call that fails is no verdict (law L-m), never
    remembered. writer_vendor / writer_family: of the writers, so step A never runs on them. plan_only (ruling 101):
    no call is made; -> the moments this screen would ask (no verdict in the ledger or the cache), nothing written."""
    import providers as P
    ranked = sorted(ms, key=lambda m: (-m["rank_score"], m["moment_id"]))
    if n is None:
        order = ranked                                   # ruling 58: every candidate, the miner's best first
    else:
        seen, order = set(), []
        for m in ranked:
            if m["channel_id"] not in seen:
                order.append(m)
                seen.add(m["channel_id"])
        order = (order + [m for m in ranked if m not in order])[:n]
    db, cdb = _load_store(store), _load_cache(cache)
    wv, wf = P._as_set(writer_vendor), P._as_set(writer_family)
    off = lambda name: (lambda b: b is not None and b.vendor not in wv and b.family not in wf)(router.backends.get(name))
    allowed = None                                      # B (the owner, 15:55 ET Nov 25): a cached SECOND-vendor
    if kind == "step_a_second":                         # verdict is reused only from a model this chain names: the
        try:                                            # judging model is part of the verdict, never relabelled
            allowed = set(router.chain("context_verdict", kind))
        except Exception:                               # noqa: BLE001 (a stand-in router without chains: as before)
            allowed = None
    pick = lambda key: next((x for name, x in sorted((cdb.get(key) or {}).items())        # a cached verdict off the
                             if isinstance(x, dict) and off(name) and x.get("backend") == name    # writers', never
                             and not name.startswith(LAST_RESORT)                                 # the local judge's
                             and (allowed is None or name in allowed)), None)
    moved = {}                                          # ruling 126 (1): old-key verdicts, written under the new key
    a_by, fails, vendors, families, todo, contexts, keys = {}, {}, set(), set(), [], {}, {}
    for m in order:
        mid = m["moment_id"]
        text, win = CI._window_text(src_of(m, sources), m["sentences"][0], m["sentences"][1], *m["words"],
                                    selected=(m.get("heard") or {}).get("text"))   # RULING 163 (2)(b): its words
        if text is None:            # no L-s context (a window record without its caption record, short coverage, an
            fails[mid] = ["CONTEXT_UNAVAILABLE: no L-s context for this moment (law L-s)"]     # unclocked moment): THIS
            continue                # moment is not cleared; it never poisons its batch's call
        contexts[mid] = {"text": text, "title": src_of(m, sources).title or "", "channel": _name(m, ctx),
                         "window": win, "published": str(m.get("published_at") or "")[:16],
                         "show_date": CI.show_date(ctx.now)}       # RULING 126 (1): the ET date
        if preceding_text(m):                            # a supporting clip: the words the video plays before it
            contexts[mid]["preceding"] = preceding_text(m)
        keys[mid] = step_a_key(m, contexts[mid])                          # ruling 126 (1): the date only with time words
        rec = db.get(store_key(m))
        if not (isinstance(rec, dict) and off(rec.get("backend"))
                and not str(rec.get("backend")).startswith(LAST_RESORT)):        # ruling 127 (2): never the local judge's
            rec = pick(keys[mid])
            if rec is None and not time_sensitive(m) and not preceding_text(m):   # RULING 126 (1): a verdict cached
                rec = next((r for r in map(pick, step_a_old_keys(m, contexts[mid], ctx.now)) if r is not None), None)
                if rec is not None:                      # before the date left the key (STEP_A's own form only)
                    moved.setdefault(keys[mid], {})[rec["backend"]] = rec
        if rec is not None:
            b = router.backends[rec["backend"]]
            a_by[mid], fails[mid] = rec, CI.a_failures(rec)
            db[store_key(m)] = rec
            vendors.add(b.vendor)
            families.add(b.family)
        else:
            todo.append(m)
    if plan_only:                                        # ruling 101: what this screen would ask, nothing asked
        return todo
    alone, after = [m for m in todo if not preceding_text(m)], [m for m in todo if preceding_text(m)]
    chunks = [g[i:i + batch] for g in (alone, after) for i in range(0, len(g), batch)]   # one form a call

    def screen(i, chunk):
        try:
            return CI.step_a(router, {m["moment_id"]: contexts[m["moment_id"]] for m in chunk}, writer_vendor,
                             seed=7 + i * batch, writer_family=writer_family, deadline_s=deadline_s,
                             failover=(deadline_s is not None) if failover is None else failover,   # ruling 82
                             kind=kind), None
        except Exception as e:                           # unreadable: these moments are not cleared (law L-m)
            return None, e
    with ThreadPoolExecutor(max_workers=max(1, min(PRESCREEN_WORKERS, len(chunks)))) as ex:
        res = list(ex.map(lambda ic: screen(*ic), enumerate(chunks)))   # map keeps the chunks' order: zipped below
    new = {}
    for chunk, (got, e) in zip(chunks, res):
        if got is None:                                 # ruling 102: no answer is HELD, never a refusal, never cached
            for m in chunk:
                fails[m["moment_id"]] = [held_why(e)]
            continue
        items, backend = got
        if str(backend).startswith(LAST_RESORT):         # RULING 127 (2): the local judge's verdicts are provisional:
            for mid, a in items.items():                 # held, never a pass or a refusal, never cached, no vendor
                fails[mid] = [local_held(dict(a, backend=backend))]
            continue
        b = router.backends.get(backend)
        vendors.add(b.vendor if b else backend)
        families.add(b.family if b else backend)
        by_mid = {m["moment_id"]: m for m in chunk}
        for mid, a in items.items():
            a_by[mid], fails[mid] = a, CI.a_failures(a)
            db[store_key(by_mid[mid]) if mid in by_mid else f"{mid}:{STEP_A_VERSION}"] = a
            if mid in keys and a.get("backend"):
                new.setdefault(keys[mid], {})[a["backend"]] = a
    if store and (todo or db):
        os.makedirs(os.path.dirname(os.path.abspath(store)), exist_ok=True)
        with open(store + ".tmp", "w") as f:
            json.dump(db, f, indent=1)
        os.replace(store + ".tmp", store)
    _cache_put(cache, dict(moved, **new))              # ruling 126 (1): the moved verdicts under their new keys
    return a_by, fails, vendors, families


def first_bounds(router):
    """The kwargs of step A's FIRST screen. RULING 85: under heimdall_first the first verdict is a Heimdall family's,
    2 clips and 120 s a call (Heimdall needs a median 268 s on 8 clips); today it keeps its batches with no deadline.
    RULING 100 (12:16 Nov 14): the Router replaces the 120 s with each leg's own deadline where it has a row
    (providers.Router.effective_deadline). One helper for both builds (the medley's and the spotlight's)."""
    return {"batch": SECOND_VERDICT_BATCH, "deadline_s": SECOND_VERDICT_DEADLINE_S} \
        if getattr(router, "routing", "today") == "heimdall_first" else {}


STEP_A_PARALLEL_NEW = 20           # RULING 101 (12:16 Nov 14): over 20 new moments to screen, AND
STEP_A_PARALLEL_WAIT_S = 600.0     # the filter would hold the build over 10 minutes: Grok's confirm goes in parallel


class _Tally:
    """A router seen through one task (ruling 101's confirm-ahead): every reply's vendor-reported dollars (else its
    estimate) summed; everything else is the router's own."""

    def __init__(self, router):
        self._r, self.usd, self.calls = router, 0.0, 0
        self._lock = threading.Lock()

    def call(self, *a, **k):
        rep = self._r.call(*a, **k)
        u = getattr(rep, "usage", None)
        rep_usd = u.get("usd_reported") if isinstance(u, dict) else None
        with self._lock:
            self.calls += 1
            self.usd += float(rep_usd) if isinstance(rep_usd, (int, float)) else float(getattr(rep, "usd", 0) or 0)
        return rep

    def __getattr__(self, name):
        return getattr(self._r, name)


def _heimdall(b):
    """A Heimdall back-end, under either routing (providers.gateway: "heimdall" for every Heimdall family)."""
    import providers as P
    return P.gateway(b) == "heimdall"


CONFIRM_VENDOR = "xai"             # RULING 101: "Grok's confirm", the one vendor the confirm-ahead asks (ruling 102's
#                                    Gemini and the local judge are the second screen's fallbacks, never asked ahead)


def _usable(router, name, wv, wf):
    """A leg a live call could take now: in the router, off the writers, not down this run, not breaker-open."""
    b = router.backends.get(name)
    return b is not None and b.vendor not in set(wv) and b.family not in set(wf) and \
        name not in getattr(router, "down", {}) and not (hasattr(router, "breaker_open") and router.breaker_open(name))


def _confirm_leg(router, wv, wf):
    """RULING 101 (glm, audit 20261114_1246 C2 H1): the leg Grok's confirm-ahead would ask: the step_a_second chain's
    first xAI back-end that is usable now; None when there is none (Grok writes, is down or breaker-open), and then a
    confirm-ahead could ask nothing: the plan is sequential."""
    for name in router.chain("context_verdict", kind="step_a_second"):
        b = router.backends.get(name)
        if b is not None and b.vendor == CONFIRM_VENDOR and _usable(router, name, wv, wf):
            return name
    return None


def step_a_plan(router, ms, sources, ctx, wv, wf, store=None, cache=None, **first):
    """RULING 101 (12:16 Nov 14): does step A ask the Heimdall filter and Grok's confirm IN PARALLEL? Yes when more than
    STEP_A_PARALLEL_NEW moments are NEW to the first screen (no verdict in this build's ledger or the shared cache) AND
    the filter would hold the build longer than STEP_A_PARALLEL_WAIT_S: its rounds (the new moments' batches over
    PRESCREEN_WORKERS) x the deadline of the filter's leading leg (the step_a_first chain's first back-end off the
    writers, not down and not breaker-open, at ruling 100's deadline for it: Router.effective_deadline). The filter is
    Heimdall's: when no Heimdall family leads (Grok leads: every family is the writer's, down or breaker-open), the first
    verdicts are Grok's own, which a confirm off Heimdall could never serve: sequential, whatever the wait. So it is
    when no confirm leg is usable (_confirm_leg). -> {"parallel", "new": [moments], "n_new", "est_wait_s", "leg",
    "confirm", "why"} (why: the reason it is sequential, None when parallel)."""
    new = prescreen(router, ms, sources, ctx, wv, wf, store=store, cache=cache, plan_only=True,
                    **{k: v for k, v in first.items() if k in ("batch", "kind")})
    if len(new) <= STEP_A_PARALLEL_NEW:                  # under the line: sequential whatever the wait
        return {"parallel": False, "new": new, "n_new": len(new), "est_wait_s": None, "leg": None, "confirm": None,
                "why": f"not over {STEP_A_PARALLEL_NEW} new moments"}
    leg, dl, heim = None, None, False
    for name in router.chain("context_verdict", kind="step_a_first"):
        b = router.backends.get(name)
        if not _usable(router, name, wv, wf):
            continue
        leg, dl, heim = name, router.effective_deadline("context_verdict", b, first.get("deadline_s")), _heimdall(b)
        break
    batch = first.get("batch") or PRESCREEN_BATCH
    rounds = math.ceil(math.ceil(len(new) / batch) / PRESCREEN_WORKERS) if new else 0
    wait = rounds * dl if dl else 0.0
    confirm = _confirm_leg(router, wv, wf)
    why = ("no Heimdall family leads the filter" if not heim else
           f"the filter's wait is not over {STEP_A_PARALLEL_WAIT_S / 60:.0f} min" if wait <= STEP_A_PARALLEL_WAIT_S
           else "no confirm leg (Grok writes, is down or breaker-open)" if confirm is None else None)
    return {"parallel": why is None and len(new) > STEP_A_PARALLEL_NEW, "new": new, "n_new": len(new),
            "est_wait_s": round(wait, 1), "leg": leg, "confirm": confirm, "why": why}


def confirm_ahead(router, new, sources, ctx, wv, wf, log=print, cache=None):
    """RULING 101: Grok's confirm asked AT ONCE on every new moment, beside the Heimdall filter: each one's step_a_second
    verdict, off every Heimdall family and off the writers, into the step-A cache that the second screen reads later
    (it then reuses the verdict off the first's vendor; 'a clip passes only if BOTH pass' is unchanged, and a moment
    whose first verdict came from Grok itself is screened off it as before). -> {"asked", "verdicts", "usd", "calls",
    "by": {moment id: back-end}}: the spend is reported per build (a verdict the second screen cannot use is extra)."""
    hv = {b.vendor for b in router.backends.values() if b.vendor != CONFIRM_VENDOR}    # ruling 102: Grok only, never
    hf = {b.family for b in router.backends.values() if b.vendor != CONFIRM_VENDOR}    # Gemini or the local judge
    tally = _Tally(router)
    try:
        got, _fails, _, _ = prescreen(tally, new, sources, ctx, set(wv) | hv, set(wf) | hf, n=len(new), store=None,
                                      log=log, cache=cache, batch=PRESCREEN_BATCH, deadline_s=None,
                                      kind="step_a_second", failover=True)
    except Exception as e:                               # noqa: BLE001 (the sequential second screen still runs)
        return {"asked": len(new), "verdicts": 0, "usd": round(tally.usd, 4), "calls": tally.calls,
                "error": f"{type(e).__name__}: {str(e)[:160]}"}
    return {"asked": len(new), "verdicts": len(got), "usd": round(tally.usd, 4), "calls": tally.calls,
            "by": {mid: a.get("backend") for mid, a in got.items() if isinstance(a, dict)}}


def prewarm_used(router, mids, a_by, pre_by):
    """RULING 101: how many of `mids` (the moments reaching the second screen) the confirm-ahead served: it has a
    verdict for the moment AND that verdict is off the moment's first verdict's vendor and family (the second screen
    reads only such a verdict; a moment whose first verdict came from Grok itself is screened off it as before)."""
    n = 0
    for mid in mids:
        b1 = router.backends.get((a_by.get(mid) or {}).get("backend"))
        b2 = router.backends.get(pre_by.get(mid))
        n += b1 is not None and b2 is not None and b2.vendor != b1.vendor and b2.family != b1.family
    return n


def _second_bounds(router):
    """(batch, deadline_s) of step A's second verdict. Today it is a Heimdall family's (ruling 82: 2 clips, 120 s a
    call). RULING 88 (c), under heimdall_first, it is Grok confirming a Heimdall pass: Grok's own batch (8 clips) and no
    deadline, since the per-clip cost falls with the batch."""
    if getattr(router, "routing", "today") == "heimdall_first":
        return PRESCREEN_BATCH, None
    return SECOND_VERDICT_BATCH, SECOND_VERDICT_DEADLINE_S


def second_screen(router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
    """ORDER 06:22 item 45: step A from a SECOND vendor on every cuttable clip, BEFORE the angle step. The writer is
    known only when the angle call answers (Heimdall first, Grok on its failure: angle_write), and a verdict never
    comes from the writer's vendor (L-x). The only step-A vendors are the writers' own two (context_verdict: xai, then
    heimdall), so each clip is screened again OFF its first verdict's vendor and family: whichever vendor then writes,
    a verdict off it already exists, and no line-up is built on a clip that a re-screen would fail (the 05:48 build).
    The clips are grouped by their first verdict's back-end, and the groups' step-A batches run in parallel (each
    call takes about 3 min on Heimdall). -> ({moment id: [first verdict, second verdict]} for the clips that pass
    both, {moment id: [why not]} for the rest). No second verdict, a failing one, or one from the first's vendor or
    family is never a pass (law L-m)."""
    groups = {}
    for mid, m in cleared.items():
        b = router.backends.get((a_by.get(mid) or {}).get("backend"))
        groups.setdefault((b.vendor, b.family) if b is not None else None, []).append(m)
    batch_, dl = _second_bounds(router)
    batch = batch or batch_                              # A: the deferred call passes its line-up's size: ONE call
    jobs = [(k, g[i:i + batch]) for k, g in groups.items() if k is not None
            for i in range(0, len(g), batch)]
    def one(k, chunk):                  # a chunk whose screen raises fails closed, never the build (audit 0640 C1)
        try:
            return prescreen(router, chunk, sources, ctx, {k[0]}, {k[1]}, n=len(chunk), store=None, log=log,
                             cache=cache, batch=batch, deadline_s=dl,    # ruling 58: a second verdict is paid once;
                             kind="step_a_second", failover=True)        # ruling 82 / 88 (c): the chain
        except Exception as e:
            return {}, {m["moment_id"]: [held_why(e)] for m in chunk}, set(), set()
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        res = list(ex.map(lambda j: one(*j), jobs))          # Executor.map keeps the order of jobs: zipped below
    two, fail = {}, {}
    for (k, chunk), (got, fails, _, _) in zip(jobs, res):
        for m in chunk:
            mid, a2 = m["moment_id"], got.get(m["moment_id"])
            b2 = router.backends.get((a2 or {}).get("backend"))
            if fails.get(mid) or a2 is None:            # ruling 102: no verdict at all is HELD, retried next build
                fail[mid] = list(fails.get(mid) or [f"{HELD}: no second verdict (law L-m); held for this build, "
                                                    f"retried next build"])
            elif str(a2.get("backend") or "").startswith(LAST_RESORT):   # RULING 127 (2): never the second family
                fail[mid] = [local_held(a2)]
            elif b2 is None or b2.vendor == k[0] or (k[1] and b2.family == k[1]):
                fail[mid] = [f"STEP_A_SAME_VENDOR: the second verdict came from {a2.get('backend')}, not off the "
                             f"first's vendor {k[0]} and family {k[1]} (law L-m)"]
            else:
                two[mid] = [a_by[mid], a2]
    for m in groups.get(None, []):
        fail[m["moment_id"]] = [f"STEP_A_UNKNOWN_BACKEND: the first verdict's back-end "
                                f"{(a_by.get(m['moment_id']) or {}).get('backend')!r} is not in the router, so no "
                                f"second vendor can be chosen (law L-m)"]
    return two, fail


ANGLE_PROMPT = """You are the editor of PBX MAX: 60-second Bitcoin videos made of other channels' own words. The clips
play BACK TO BACK as a medley, with NO narration between them; the host speaks ONE closing line at the end. Below are
clips (verbatim quotes, each with its channel, its length and its PLACEMENT LIMITS) that passed our checks. The
channels were not in one conversation and never answer each other.

{note}
{clips}

THE HOOKS: a video may OPEN only on one of these clips; each was judged first, alone, on its job as the opener (rated
4-5 of 5), best first:
{hooks}

Find ANGLES, best hook first: for EACH hook above at least one and at most {per} (every hook gets its own), at most
{k} in all, each written FOR its hook (it opens the video and sets up the point). An angle is ONE sentence a viewer
could repeat: a point that several of these clips
GENUINELY support together (each clip adds a different reason, fact or voice to the same point). Do not make a point
the clips do not state. Do not build an angle on a price level or move as if it were today's news unless a clip says
it is today's.
With no narration the ORDER carries the video: list each angle's clips in the order they should PLAY, so that every
clip's opening makes sense right after the previous clip's ending, in the speakers' own words (no clip may need an
introduction to be understood). The video plays the hook and 2-4 more clips, ONE per channel, from 3-5 DIFFERENT
channels, together {lo:.0f}-{hi:.0f} seconds of clips. PLACEMENT LIMITS: a clip marked "only the hook or the LAST
clip" is the first or the LAST id of an angle's list, never in between; a clip marked "only the LAST clip" is the LAST
id or is not in it; a clip marked "cannot open" is never the hook. Give as many good angles as the clips allow; for
each angle give: "angle" (the sentence); "moments": the ids of 4 to 8 clips IN PLAY ORDER, the hook first (more choice
survives a clip that later fails a check), from at least 3 different channels, with enough seconds among them;
"hook": the first id: the hook from THE HOOKS this angle is written for; "support": for each of those ids, a few
words on what it adds and why it follows the clip before it (an internal note).
Return ONLY this JSON object: {{"angles": [{{"angle": "...", "moments": ["id", "id", "id"], "hook": "id",
"support": {{"id": "..."}}}}]}}"""

HOOK_QUESTION = """THE HOOK is judged on its own job, NOT on the through-line. Rate each of its three parts 1-5 separately:
   "scroll": do its first 2-3 seconds stop a viewer from scrolling past? (5 = certainly, 1 = not at all)
   "alone": does it stand alone, so that a viewer needs nothing said before it? (5 = fully, 1 = not at all)
   "setup": does it set up what follows, so that a viewer who hears it wants the next clip? (5 = certainly, 1 = not
   at all)"""                    # ruling 52 + the 09:59 answer: ONE definition of the hook's job, in both verdicts

MEDLEY_PROMPT = """You watch a short video made ONLY of these clips, played back to back with NO narration between them.
Each clip is a person's own words from a show; the shows were not in one conversation. The first clip (label "hook")
opens the video. The hook is shown for context only: it is NOT rated here (its own job was judged on its own).

{clips}

1) Played back to back with no narration, is there a through-line a viewer can state? State it in ONE sentence, or
   "none" if there is none.
2) For each clip AFTER the hook, rate 1-5 how much it advances that through-line (5 = essential, 1 = off topic).
3) For each JOIN between two consecutive clips, the hook's own join included (does the hook set up the clip after
   it?): could a viewer follow the jump with no narration, i.e. is the next clip's subject or referent clear coming
   from the previous clip's ending? Answer true or false, and why in a few words.
Return ONLY this JSON object: {{"through_line": "...", "clips": {{{clip_keys}}}, "joins": {{{joins}}}}}"""
HOOK_PARTS = ("scroll", "alone", "setup")   # ruling 52 (08:06 Nov 13): the hook's own job, each part rated 1-5
HOOK_RULE = "the lowest of scroll / alone / setup (ruling 52): every part must reach the bar"
HOOK_PART_WORDS = {"scroll": "stopping the scroll", "alone": "making sense on its own",   # RULING 137 stage 2b: a
                   "setup": "setting up what follows"}                                  # part in PBX's words
HOOK_SOFT_MAX = 2      # RULING 137 stage 2b: the never-empty pass lets the best 2 hooks under the bar open (each is seen
#   by the paid vision check before any angle, as every opener is)
HOOK_OWN = ("scroll", "alone")     # RULING 61 (12:00): the hook's OWN-JOB rating, cached and never re-asked per line-up
HOOK_OWN_RULE = ("the lowest of scroll / alone, cached (ruling 61); 'sets up what follows' is judged at the hook -> "
                 "clip_01 join")
HOOKS_PROMPT = """You judge OPENING clips for 60-second videos made of other channels' own words (each clip is a person's
own words from a show). Each candidate below would play FIRST, before anything else is said. Judge each one ALONE, as
the opener of a video; the candidates are not compared with each other and never play together.

{hooks}

For EACH candidate: """ + HOOK_QUESTION + """
Give "why": a few words on the candidate's weakest part.
Return ONLY this JSON object: {{"hooks": {{{keys}}}}}"""   # ruling 59 (a): ruling 52's ONE hook question, per candidate
HOOK_ASKING = "alone: one candidate a call (ruling 115)"   # ruling 115: the hook job asks each candidate ALONE
HOOK_SEED = 7                      # production's seed for the hook job (the calibration law's seed, ruling 113 (2))
HOOK_VERSION = hashlib.sha256((HOOKS_PROMPT + "\n" + HOOK_ASKING + f"\nseed {HOOK_SEED}").encode()).hexdigest()[:12]
#   a cached rating is for exactly this question, this asking AND this seed (audit 20261115_1410 C1, glm): the batched
#   ratings of before (dd497beb6930) never answer, nor would ratings asked at another seed


def hook_live_bar():
    """RULING 115: the calibrated hook bar for this question version and seed (hook_bar.bar), or (None, why)."""
    import hook_bar as HB
    return HB.bar(None, HOOK_VERSION, HOOK_SEED, path=HB.PATH)


BRACES_NOTE = "trailing closing brace(s) dropped (STATE Q2, 15:04 ET Nov 15)"


def hook_answer(text):
    """STATE Q2 (15:04 ET Nov 15, default at 15:24): the hook job's answer as JSON. Grok's answers out of contract were
    valid JSON followed by ONE extra closing brace; an answer whose only extra is trailing closing braces (and white
    space) is read as the object before them. -> (object, how many braces were dropped). Anything else that is not one
    JSON object raises ValueError: out of contract, as before (and the contract's own checks still apply)."""
    t = (text or "").strip()
    try:
        return json.loads(t), 0
    except ValueError:
        v, end = json.JSONDecoder().raw_decode(t)        # ValueError when no object starts the answer
        rest = t[end:]
        if not rest.strip() or rest.replace("}", "").strip():
            raise ValueError(f"hook answer: {rest.strip()[:40]!r} after the object") from None
        return v, rest.count("}")


def hook_ratings(router, ms, ctx, writer_vendor, writer_family=None, cache=None, seed=HOOK_SEED):
    """RULING 59 (a) / RULING 115: the hook question of ruling 52 (HOOK_QUESTION: scroll / alone / setup, each 1-5) asked
    of EVERY given moment ALONE: ONE call per candidate (ruling 115: the asking the calibration measured; a batch moved
    single ratings, 41f29b1f's from 3 alone to 5 among the approved hooks), on coherence_verdict's hook list (ruling
    115: Grok; never the writers' vendor or family). Cached (`cache`, shared by every build) by the moment id, the
    sha256 of its text and the question version (HOOK_VERSION carries the asking): a moment is rated once, by a back-end
    off the writers. A reply out of contract moves on to the next model of the chain (providers.call_parsed, ruling 82
    as the 20:33 order extends it). Whether a rated hook may open is hook_own's: the calibrated floors (ruling 115).
    -> ({moment id: {"scroll", "alone", "setup", "rating", "why", "backend", "cached"}}, the first error or None).
    A moment no call rated has no rating (law L-m: never a pass)."""
    import providers as P
    wv, wf = P._as_set(writer_vendor), P._as_set(writer_family)
    off = lambda name: (lambda b: b is not None and b.vendor not in wv and b.family not in wf)(router.backends.get(name))
    try:                                         # audit 20261115_1410 C1 (glm): only a back-end on TODAY's hook list
        listed = set(router.chain("coherence_verdict", "hook"))   # answers from the cache, so a rater change re-asks
    except AttributeError:                       # every hook (a rating by a model off the list can never pass the
        listed = None                            # bar); a stand-in router without chain(): as before
    except P.ProviderError:                      # no hook list at all: no cached rating answers (fail closed, C2 glm)
        listed = set()
    cache = cache if seed == HOOK_SEED else None  # the cache holds production's seed only (the key's version has it)
    cdb, out, todo = _load_cache(cache), {}, []
    key = lambda m: f"{m['moment_id']}:{text_sha(m['text'])}:{HOOK_VERSION}"
    for m in ms:
        rec = next((x for name, x in sorted((cdb.get(key(m)) or {}).items())
                    if isinstance(x, dict) and off(name) and x.get("backend") == name and
                    (listed is None or name in listed)), None)
        if rec is not None and all(isinstance(rec.get(k), int) for k in HOOK_PARTS):
            out[m["moment_id"]] = dict(rec, rating=min(rec[k] for k in HOOK_OWN), rule=HOOK_OWN_RULE,
                                       cached=True)          # ruling 61: the own-job rating is scroll / alone
        else:
            todo.append(m)
    if not todo:
        return out, None

    def parse(text, ids):
        v, _ = hook_answer(text)                 # STATE Q2: an answer whose only extra is trailing closing braces
        h = v["hooks"] if isinstance(v, dict) and set(v) == {"hooks"} else None
        if not isinstance(h, dict) or set(h) != set(ids) or any(
                not isinstance(x, dict) or set(x) != set(HOOK_PARTS) | {"why"} or not isinstance(x["why"], str) or
                any(type(x[k]) is not int or not 1 <= x[k] <= 5 for k in HOOK_PARTS) for x in h.values()):
            raise ValueError("hook ratings out of contract")
        return h
    new, err = {}, None
    for m in todo:                               # RULING 115: ALONE, one candidate a call (the calibration's asking)
        mid = m["moment_id"]
        cand = f'CANDIDATE id="{mid}" (on screen: {CI._q(_name(m, ctx), 80)}): "{CI._q(m["text"], 900)}"'
        keys = f'"{mid}": {{"scroll": 1, "alone": 1, "setup": 1, "why": "..."}}'
        try:                                     # the 20:33 order: an answer out of contract moves on to the next
            r, h = P.call_parsed(router, "coherence_verdict", HOOKS_PROMPT.format(hooks=cand, keys=keys),
                                 lambda t, i=(mid,): parse(t, i), 600 + 150, seed, avoid_vendor=writer_vendor,
                                 avoid_family=writer_family, kind="hook")   # ruling 88: the hook rating's own list
        except (P.ProviderError, P.SpendLimit, ValueError, TypeError, KeyError) as e:   # this candidate has no rating
            err = err or f"{type(e).__name__}: {str(e)[:200]}"       # (law L-m); the others are still asked
            continue
        x, dropped = h[mid], hook_answer(r.text)[1]
        rec = {**{k: x[k] for k in HOOK_PARTS}, "rating": min(x[k] for k in HOOK_OWN), "why": x["why"][:300],
               "backend": r.backend, "rule": HOOK_OWN_RULE,           # the rating orders hooks; hook_own decides
               **({"answer_note": f"{dropped} {BRACES_NOTE}"} if dropped else {})}   # said, when it was read so
        stand_in = getattr(r, "lx_soft", None)               # ACCEPTANCE ITEM 5 (08:50 ET Nov 24; the verifier's row
        out[mid] = dict(rec, cached=False, replayed=bool(getattr(r, "replayed", False)),     # 10): a stand-in judge's
                        **({"lx_soft": stand_in} if stand_in else {}))   # rating (ruling 154 (1)), maybe the writer's
        if not stand_in:                                     # own vendor, is MARKED and never cached as an ordinary
            new[key(m)] = {r.backend: rec}                   # rating: it is this build's own, and never clears the
            #   bar silently (hook_own)
    _cache_put(cache, new)
    return out, err

TAKEAWAY_SAID = ("The takeaway may characterise what the clips SAID, never what WILL happen. Two kinds were refused: a "
                 "forecast or a permanence claim stated as fact ('Bitcoin outlasts politics.'), and a superlative that "
                 "upgrades a speaker's hedged view to a settled claim (\"Bitcoin's apolitical design is the real "
                 "productivity story.\" after a speaker's 'I think Bitcoin will outperform').")   # orchestrator 17:20
WRITE_LY = """You are PBX MAX, the host of a 60-second Bitcoin video made of other channels' own words.
THE ANGLE (the point this video makes): "{angle}"
The clips play BACK TO BACK as a medley, with no narration between them (verbatim, in play order; the channels were not
in one conversation and never answer each other):

{note}
{lineup}

After the last clip you speak ONE closing line, the TAKEAWAY; then a sign-off credits every channel (written by code).
{bridge}Write:
- "takeaway": ONE sentence of {lo}-{hi} words, in YOUR OWN voice, that gives the viewer something the clips do not
  say outright but fully support: the implication, the pattern across the clips, or what to watch next (said as a
  statement, never an order). It states no fact, number, name or quote the clips do not carry; it NEVER names a
  channel, a show or a speaker, never lists or recaps what was shown, and never says "in the words of", "in their
  words", "in their own clips", "as these clips show", "three takes on" or the like (the sign-off credits the
  channels). A point, never a summary, never a restatement of any clip.
  {said}
- "title": ONE title, at most 70 characters; "caption": ONE caption, at most 220 characters. Both carry the angle.
Every line gives "cites": the ids of the clips it relies on (none for your own commentary).
RULES (a line that breaks one is rejected):
- NEVER restate a clip's claim, and never repeat its words: the clip says it, in its own words.
- Your OWN commentary is an opinion or a conclusion, nothing else: no checkable fact, number, price, date, named person
  or company; never what a speaker thinks or how speakers relate; no prediction of what will happen; no advice or
  instruction to the viewer (no "you should", "your job", "must"); no accusation; nothing that sounds like a quote.
- Say what a speaker says or thinks ONLY for a clip marked VERIFIED, by that name, with the clip's own hedge: "thinks"
  for "I think", "feels" for "I feel like", "says" only for a flat statement. For any other clip credit the SHOW only
  ("on Coin Bureau", "from What Bitcoin Did's show"), never "<name> says" or "<name> discusses".
- Never say or imply that channels agree, answer, rebut or react to each other.
- No price level; no advice to buy, sell or use leverage; no quotes except a clip's exact words; no "destroys",
  "slams", "exposes", "admits", "confirms", "caught".
- A line that names a show, a person or Bitcoin's price cites the clips it comes from.
- Never give anyone a ROLE the clips' own words do not state: no "guest", "host", "co-host", "analyst", "expert",
  "economist", "strategist", "interviewer", "presenter", "anchor", "panelist" or "commentator". A role is a claim
  (law L-v): say "he", "she" or "the speaker", or credit the show.
{style}
{extra}Return ONLY this JSON object: {{"takeaway": {{"text": "...", "cites": []}}, "bridge": {bridge_shape},
"title": {{"text": "...", "cites": []}}, "caption": {{"text": "...", "cites": []}}}}"""

BRIDGE_ASK = """ONE JOIN NEEDS HELP: a blind viewer who watched these clips back to back could not follow the jump from
{a} to {b} ("{why}"). Write ONE "bridge", heard between them: as short as it can be (at most {n} words); it only makes
the next clip's subject or referent clear (its show and its topic, or a question); it never says what the next speaker
thinks. Give "why": one sentence on why a viewer could not follow the jump without it. If you judge a viewer CAN
follow this jump without narration, give "bridge": null (these clips then do not sit together, and other clips are
picked).
"""

COHERENCE_PROMPT = """You watch a 60-second video. Here is everything it says and shows, in order (each clip is a
different person's own words; the first clip, label "hook", opens the video and is shown for context only: it is NOT
rated here, its own job was judged on its own).

{package}

1) State the video's through-line in ONE sentence, or "none" if it has none.
2) For each clip AFTER the hook, rate 1-5 how much it advances that through-line (5 = essential, 1 = off topic).
3) Rate 1-5 whether the voice-over makes a point that the clips support (5 = a clear point, fully supported;
   1 = no point, or a point the clips do not support).
Return ONLY this JSON object: {{"through_line": "...", "clips": {{{clip_keys}}}, "vo_point": 1}}"""
MEDLEY_VERSION = hashlib.sha256(MEDLEY_PROMPT.encode()).hexdigest()[:12]         # RULING 116: the line-up bar is
COHERENCE_VERSION = hashlib.sha256(COHERENCE_PROMPT.encode()).hexdigest()[:12]   # valid for exactly these questions
STANDARD_LINEUP = {"clips_alone": {"clip": COHERENCE_MIN}, "coherence": {"clip": COHERENCE_MIN,
                                                                         "vo_point": COHERENCE_MIN}}
JOIN_QUESTION = ("could a viewer follow the jump with no narration, i.e. is the next clip's subject or referent clear "
                 "coming from the previous clip's ending?")   # RULING 117: the clips-alone verdict's own join question
JOINS_PROMPT = """You judge JOINS between clips of 60-second videos made of other channels' own words (each clip is a
person's own words from a show; the shows were not in one conversation). In each PAIR, clip A plays and clip B follows
it at once, with NO narration between them. Judge each pair ALONE: the pairs are not one video, and nothing else plays
before or between A and B.

THE CLIPS:
{clips}

THE PAIRS (A -> B):
{pairs}

For EACH pair, the join question (the previous clip is A, the next clip is B): """ + JOIN_QUESTION + """ Answer
"followable": true or false, and "why": a few words.
Return ONLY this JSON object: {{"pairs": {{{keys}}}}}"""
JOINS_VERSION = hashlib.sha256(JOINS_PROMPT.encode()).hexdigest()[:12]   # a cached join is for exactly this question
JOIN_MOMENTS_MAX = 8                 # ruling 117: the hook and its angle's other moments, at most 8 an angle
JOIN_PAIRS_PER_CALL = 25             # pairs a call (one item a pair)
#   the standard bar: every verdict not given by the calibrated rater, and every verdict while the file is invalid


def current_levels(sources, ctx, hours=24.0):
    """The Bitcoin price levels this universe states as CURRENT (audit p2 C10): from sentences that name Bitcoin, in a
    clause with a present-tense word before the price and no future, conditional or history word in the sentence
    (vo_fidelity.current_level_values), from sources <= `hours` old (L-v 3)."""
    out = set()
    for src in sources:
        age = E.age_hours(src.published_at, ctx.now)
        if age is None or age > hours:
            continue
        for a, b in src.sentences:
            t = E.spoken(src.tokens[a:b + 1])
            if E.names_bitcoin(t):
                out |= set(VF.current_level_values(t))
    return sorted(out)


def check_angles(obj, by_id, k=MAX_ANGLES, hooks=None):
    if not isinstance(obj, dict) or set(obj) != {"angles"} or not isinstance(obj["angles"], list) or \
            not 1 <= len(obj["angles"]) <= k:
        raise ValueError(f"exactly {{'angles': [1-{k} items]}}")
    out = []
    for i, a in enumerate(obj["angles"]):
        if not isinstance(a, dict) or set(a) != {"angle", "moments", "hook", "support"}:
            raise ValueError(f"angle {i + 1}: keys must be exactly angle, moments, hook, support")
        ms = a["moments"]
        if not isinstance(a["angle"], str) or not a["angle"].strip() or not isinstance(ms, list) or \
                not all(isinstance(m, str) for m in ms):
            raise ValueError(f"angle {i + 1}: a sentence and a list of offered ids")
        unknown = [m for m in ms if m not in by_id]
        if unknown:
            raise ValueError(f"angle {i + 1}: ids not offered {unknown[:3]} (never dropped silently)")
        if not 3 <= len(ms) <= 8 or len(set(ms)) != len(ms):
            raise ValueError(f"angle {i + 1}: 3-8 distinct offered ids")
        if len({by_id[m]["channel_id"] for m in ms}) < 3 or a["hook"] not in ms:
            raise ValueError(f"angle {i + 1}: >= 3 channels (one clip per channel, L-u), and the hook one of its moments")
        if not isinstance(a["support"], dict) or set(a["support"]) != set(ms):
            raise ValueError(f"angle {i + 1}: 'support' needs exactly its moment ids")
        if hooks is not None and a["hook"] not in hooks:            # ruling 59 (c): written FOR a passing hook
            raise ValueError(f"angle {i + 1}: its hook {a['hook']!r} is not one of THE HOOKS")
        out.append(a)
    return out


def stand_alone_check(segs):
    """The render's STAND_ALONE (main run_fresh.stage_validate -> stand_alone.check_edl) on one line-up, at the pin stage
    (the integrator held pin d2657bbe on it, 03:00 ET Nov 13): the hook, then the clips in play order (clip_01, ...), the
    subject Bitcoin (run_fresh.stand_alone_subject for a pinned moments package labelled 'bitcoin'), and as the clip
    scorer the verdicts the integrator's pin-stage service gave on each segment's CURRENT text (ruling 56: the render's
    own scorer, on GPU0, which this stage may not use itself), read with the render's moments rule (ruling 60:
    check_edl(moments=True), the score alone). A clip that opens on a conjunction or a reply fragment, and a trimmed
    segment (its lock's marker, as the render sets it), pass only with an affirming verdict and fail closed without one,
    as check_edl does. check_edl's verdict reads only each segment's text, the subject and rate (channel and duration
    feed only the scorer's passages, which rate answers from the sealed verdicts; the labels come from the order). The
    subject is fixed because package_pin.to_pin labels every moments pin 'bitcoin' (audit 0310 C1, glm P1-1 / qwen
    P1-1).
    RULING 34 (the render's side merged at 55315124): the topic test is the miner's about-Bitcoin screen that every
    moments pin seals (eligibility.BTC_SCREEN, moments_package.btc_screen), and the MEDLEY must name Bitcoin in at
    least one segment (out["medley_names_bitcoin"], part of out["ok"]): check_edl(..., screen=...), as the render."""
    import stand_alone as SA
    def seg(m, extra):
        lock = {} if not m.get("trimmed_leading") else \
            {"selection_lock": {"trimmed_leading": {"word": m["trimmed_leading"]}}}    # the render's own marker
        return dict(extra, text=m["text"], channel=m.get("channel_name"), **lock)
    by_label = dict(zip(labels(len(segs)), segs))

    def rate(passages):                      # ruling 56: the render's own clip scorer, as its verdicts on each
        return {p["pid"]: (v["score"], v["reason"], v["fault"]) for p in passages     # segment's current text; a
                for v in [verdict_of(by_label.get(p["pid"]))] if v}                     # segment without one fails
    edl = {"hook": seg(segs[0], {}),                                                    # closed, as check_edl does
           "clips": [seg(m, {"index": i, "duration": m.get("duration_s")}) for i, m in enumerate(segs[1:], 1)]}
    return SA.check_edl(edl, rate=rate, subject=SA.subject_terms("", "bitcoin"), screen=E.BTC_SCREEN,
                        moments=True)                # ruling 60: a moments pin, as the render's validate reads it


def ad_read_out(ms, sources):
    """{moment id: why} for the moments the exclusion screen's DETERMINISTIC part refuses (moments.ad_read_marker: an
    ad-read marker in the moment or in the sentence right before it, the same context exclusion_for() reads). The same
    rule refuses them at the package stage; run first, the angles are never built around them. A moment with no
    Source or no context is left to the package stage, which refuses it (fail closed); so is any moment whose fields
    the lookup cannot read (a KeyError). out is a census of the moments that survived no_role_on_screen."""
    import moments as M
    out = {}
    for m in ms:
        try:
            before, _ = CI.context_around(src_of(m, sources), m["sentences"][0], m["sentences"][1], *m["words"])
        except (KeyError, IndexError):                 # no Source, or fields the lookup cannot read: left to the
            continue                                    # package stage (audit 0352 C2, qwen)
        why = M.ad_read_marker(m["text"], before) if before is not None else None
        if why:
            out[m["moment_id"]] = why
    return out


def ad_before_soft(ms, ad_read, soft):
    """RULING 146 (3) (orchestrator 07:55 ET Nov 18): in the never-empty pass, a moment the deterministic ad-read screen
    refuses ONLY for a marker in the sentence before it stays in the pool, marked ad_before (this pass's own mark on
    its own copies: popped first, never carried in). exclusion_for() then asks the model with the context; its ad_read
    risk (the moment's own words in the ad) still excludes. A marker in the moment's own words stays HARD; the clean
    pass marks nothing. -> {moment id: the screen's reason}."""
    for m in ms:
        m.pop("ad_before", None)
    out = {k: v for k, v in ad_read.items() if v.endswith("in the sentence before it")}   # ITEM 1 (09:50 ET Nov 24):
    #   in BOTH passes "a sponsor sentence BEFORE the clip, by itself, refuses nothing when the checker judges the
    #   clip's own words to be the speaker's editorial content and not the ad"; `soft` no longer narrows it
    for m in ms:
        if m["moment_id"] in out:
            m["ad_before"] = out[m["moment_id"]]
    return out


def trim_variant(m, sources):
    """RULING 33 PART 2 (the render merged it at 11e361cc; the orchestrator's 04:58 item 42, "use it now"). A moment
    whose first word is ONE of TRIM_WORDS, left out by the render's STAND_ALONE opener rule, may be cut one word in.
    The variant's text, start and words begin at the next word of its word record (start/end bound the KEPT words),
    and it carries trimmed_leading (the word as spoken) and untrimmed_start (the trimmed word's start). It must take a
    place under the render's STAND_ALONE as trimmed (no_role_on_screen and no_topic both None on the trimmed text).
    Then it is judged like any moment: step A on the trimmed span (ruling 33 c), L-v 2 with the trimmed word heard right
    before the clip (transcript_truth.edges), and the acoustic onset rule on the trimmed cut (ruling 33 a, build()).
    The clip scorer's verdict on the trimmed text (ruling 33 b) is the render's own scorer's, given at the pin stage
    by the integrator's service (ruling 56): build() keeps the variant only with its affirmation (trim_refused). -> the
    variant, or None."""
    import canon
    try:
        src = src_of(m, sources)
        w0, w1 = m["words"]
        toks = src.tokens
        word, nxt = toks[w0].get("word") or "", toks[w0 + 1]
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    tok = canon.canon_tokens(word)                 # exactly ONE canonical token, as the render's validate_schema
    if w1 <= w0 or len(tok) != 1 or tok[0] not in TRIM_WORDS:          # ("and/or" is two: the integrator, 07:19)
        return None
    if len(canon.canon_tokens(E.spoken(toks[w0 + 1:w1 + 1]))) < E.MIN_STATEMENT_TOKENS:
        return None                          # the kept words still make a statement (audit 0530 C1, glm P0-2)
    a = nxt.get("start")
    if not isinstance(a, (int, float)) or isinstance(a, bool) or not float(m["start"]) <= float(a) < float(m["end"]):
        return None
    v = dict(m, moment_id=f"{m['moment_id']}~trim", text=E.spoken(toks[w0 + 1:w1 + 1]), start=float(a),
             duration_s=round(float(m["end"]) - float(a), 2), words=[w0 + 1, w1],
             trimmed_leading=word.strip().strip(".,!?;:\"'()\u201c\u201d\u2014\u2026"),
             untrimmed_start=float(m["start"]), trimmed_from=m["moment_id"])
    if no_role_on_screen(v) or no_topic(v):
        return None
    return v


REPOST_ALIGN_MIN = 0.80          # ruling 53: the share of the shorter moment's words that are TIME-aligned
REPOST_TIME_TOL_S = 0.30         # a re-post is the same audio: its matched words keep their spacing within this


def _timed_words(m, sources):
    """[(the word's canonical form, its start s)] for a moment's own words, from its word record; None without one."""
    import canon
    try:
        toks = src_of(m, sources).tokens
        w0, w1 = m["words"]
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        return None
    out = []
    for t in toks[w0:w1 + 1]:
        key, st = " ".join(canon.canon_tokens(t.get("word") or "")), t.get("start")
        if key and isinstance(st, (int, float)) and not isinstance(st, bool):
            out.append((key, float(st)))
    return out or None


def _time_aligned(ta, tb):
    """How many words of two timed word lists match IN ORDER (difflib's matching blocks) AND keep one clock offset:
    each matched pair's start-time difference lies within REPOST_TIME_TOL_S of the median difference. Two uploads of
    one audio share the spacing of every word; two speakers saying similar words do not."""
    import difflib
    import statistics
    sm = difflib.SequenceMatcher(None, [w for w, _ in ta], [w for w, _ in tb], autojunk=False)
    pairs = [(ta[x.a + k][1], tb[x.b + k][1]) for x in sm.get_matching_blocks() for k in range(x.size)]
    if not pairs:
        return 0
    off = statistics.median(y - x for x, y in pairs)
    return sum(abs((y - x) - off) <= REPOST_TIME_TOL_S for x, y in pairs)


def reposted_once(ms, sources):
    """RULING 53 (08:06 Nov 13): the same speech re-posted by a SECOND channel is ONE moment. Two moments on different
    channels are the same speech when their texts are equal after normalisation (canon.canon_tokens, the one normal
    form), or when at least REPOST_ALIGN_MIN of the shorter one's words are TIME-ALIGNED: the same words in order, at
    one clock offset (each within REPOST_TIME_TOL_S; _time_aligned); the 80 % counts the words that HAVE timings
    (a word with no start or no canonical form cannot be aligned). ONE offset per pair: a copy spliced with words
    inserted mid-speech sits at two offsets and is not merged by timing (audit 0816 C2, glm P1-1). One offset per
    matched block instead would merge two speakers saying near-identical words (qwen's C1 example passes per block
    at 0.3 s), and a spliced copy still falls to the package's duplicate check. Without a word record with timings
    only equal text merges, so two moments are never merged on a guess. Of each such group the ORIGINAL publisher's moment is kept:
    the earliest published_at (a time with no zone is read as UTC, the pipeline's own; an unreadable one is never
    preferred; a tie goes to the lower moment id). Only it plays, so its channel is the one credited.
    -> (the moments kept, in their order, {copy's moment id: why})."""
    import collections
    from datetime import datetime, timezone
    import canon
    text = {m["moment_id"]: canon.canon_tokens(m.get("text") or "") for m in ms}
    timed = {m["moment_id"]: _timed_words(m, sources) for m in ms}

    def at(m):                                    # the earliest readable publish time first; none is never first
        try:
            t = datetime.fromisoformat(str(m.get("published_at") or "").replace("Z", "+00:00"))
        except ValueError:
            return (1, 0.0, m["moment_id"])
        t = t if t.tzinfo else t.replace(tzinfo=timezone.utc)
        return (0, t.astimezone(timezone.utc).timestamp(), m["moment_id"])

    def same(a, b):
        if text[a["moment_id"]] and text[a["moment_id"]] == text[b["moment_id"]]:
            return "equal text after normalisation"
        ta, tb = timed[a["moment_id"]], timed[b["moment_id"]]
        if not ta or not tb:
            return None                           # no timings: only equal text merges
        short = min(len(ta), len(tb))
        shared = collections.Counter(w for w, _ in ta) & collections.Counter(w for w, _ in tb)
        if sum(shared.values()) < REPOST_ALIGN_MIN * short:     # shared words >= words in matched blocks >= the
            return None                           # time-aligned ones: below 80 % here, below 80 % there (C2, glm P2-1)
        hit = _time_aligned(ta, tb)
        return (f"{hit} of the shorter's {short} words time-aligned (the same words in order, one clock offset within "
                f"{REPOST_TIME_TOL_S:.1f} s)") if hit >= REPOST_ALIGN_MIN * short else None
    parent = {m["moment_id"]: m["moment_id"] for m in ms}

    def root_of(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    how = {}
    for i, a in enumerate(ms):
        for b in ms[i + 1:]:
            if a["channel_id"] == b["channel_id"]:
                continue                                  # the rule is about a SECOND channel
            w = same(a, b)
            if w:
                ra, rb = root_of(a["moment_id"]), root_of(b["moment_id"])
                if ra != rb:
                    parent[rb] = ra
                how[(a["moment_id"], b["moment_id"])] = how[(b["moment_id"], a["moment_id"])] = w
    groups = {}
    for m in ms:
        groups.setdefault(root_of(m["moment_id"]), []).append(m)
    kept_of = {r: min(g, key=at)["moment_id"] for r, g in groups.items()}     # each group's original, once
    by = {m["moment_id"]: m for m in ms}
    out, dup = [], {}
    for m in ms:
        mid = m["moment_id"]
        k = kept_of[root_of(mid)]
        if k == mid:
            out.append(m)
            continue
        o = by[k]
        dup[mid] = (f"the same speech as {k} ({o.get('channel_name') or o['channel_id']}, published "
                    f"{o.get('published_at')}), re-posted by a second channel "
                    f"({m.get('channel_name') or m['channel_id']}, published {m.get('published_at')}): "
                    f"{how.get((k, mid)) or 'matched through another copy'} (ruling 53: the original publisher's is "
                    f"kept and credited)")
    return out, dup


def render_scorer_sha(paths=RENDER_SCORER_CODE):
    """RULING 56: the integrator's scorer_sha recomputed from the render's scorer code as it is NOW (read only): a
    sha256 over the files' bytes, in order. None when one cannot be read (then no verdict is used)."""
    h = hashlib.sha256()
    try:
        for p in paths:
            with open(p, "rb") as f:
                h.update(f.read())
    except OSError:
        return None
    return h.hexdigest()


def scorer_verdicts(path, code_sha):
    """RULING 56 under RULING 60: the integrator's pin-stage verdicts of the render's own clip scorer (read only). ->
    ({pid: verdict}, the record of the read). Fail closed, nothing used: a missing, unreadable or malformed file; a kind
    other than "moments"; an event at all (a moments verdict carries "event": null); a scorer_sha other than code_sha
    (the render's scorer code now, render_scorer_sha); another threshold than stand_alone.CLIP_MIN_SCORE. A verdict
    without a numeric score, with an error, or whose "affirmed" disagrees with the render's own moments rule
    (stand_alone.affirmed(score, fault, moments=True): the score alone) is no verdict."""
    import stand_alone as SA
    import package_pin as PPN
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    stage, sc = "open", None
    try:
        with open(path) as f:
            stage = "parse"
            d = json.load(f)
        stage = "shape"
        sc = d["scorer"]
        vs = d["verdicts"]
        why = ("a kind other than 'moments' (ruling 60)" if sc.get("kind") != SCORER_KIND else
               "an event (ruling 60: a moments verdict carries none)" if sc.get("event", "absent") is not None else
               "the render's scorer code could not be read" if not code_sha else
               "a scorer_sha that is not the render's scorer code now" if sc.get("scorer_sha") != code_sha else
               "another threshold" if not num(sc.get("threshold")) or sc["threshold"] != SA.CLIP_MIN_SCORE else
               "no verdicts" if not isinstance(vs, dict) else None)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:   # audit 1138 C2 (qwen, glm): the
        return {}, {"read": False, "why": f"{stage}: {type(e).__name__}: {str(e)[:160]}", "path": path,   # record
                    "render_scorer_sha": code_sha,                  # says what failed, where, and what it read
                    **({k: sc.get(k) for k in ("kind", "event", "scorer_sha", "threshold")}
                       if isinstance(sc, dict) else {})}
    if why:
        return {}, {"read": False, "why": why, "kind": sc.get("kind"), "event": sc.get("event"),
                    "scorer_sha": sc.get("scorer_sha"), "render_scorer_sha": code_sha, "threshold": sc.get("threshold")}
    out, disagree = {}, []
    for pid, v in vs.items():
        if not (isinstance(v, dict) and isinstance(v.get("text_sha256"), str) and num(v.get("score")) and
                not v.get("error")):
            continue
        rule = SA.affirmed(v["score"], v.get("fault"), moments=True)
        if (v.get("affirmed") is True) != rule:
            disagree.append(pid)
            continue
        floor = not rule and sc["scorer_sha"] == PPN.STAND_ALONE_FLOOR_SCORER and \
            v.get("digest") == PPN.STAND_ALONE_FLOOR_DIGEST and \
            v["score"] >= PPN.STAND_ALONE_FLOOR          # RULING 119 (1): the candidates path's calibrated floor, on
        #   the scorer code AND the model weights it was measured on, both exact: the VERDICT's own full digest (right
        #   even if a file mixed weights; the integrator's contract, 08:52 ET Nov 16); none on the verdict: no floor
        out[str(pid)] = {"score": v["score"], "reason": v.get("reason"), "fault": v.get("fault"),
                         "affirmed": rule or floor, "affirmed_render": rule,
                         **({"bar": "calibrated", "floor": PPN.STAND_ALONE_FLOOR, "digest": v.get("digest")}
                            if floor else {}),
                         "text_sha256": v["text_sha256"], "prompt_sha256": v.get("prompt_sha256"),
                         "model": sc.get("model"), "kind": sc["kind"], "event": None, "rubric": sc.get("rubric"),
                         "rule": sc.get("rule"), "scorer_sha": sc["scorer_sha"], "threshold": sc["threshold"],
                         "rated_at": d.get("rated_at")}
    return out, {"read": True, "rated_at": d.get("rated_at"), "build": d.get("build"),
                 "candidates_generated_at": d.get("candidates_generated_at"), "model": sc.get("model"),
                 "kind": sc["kind"], "rubric": sc.get("rubric"), "scorer_sha": sc["scorer_sha"],
                 "threshold": sc["threshold"], "verdicts": len(out), "affirmed": sum(v["affirmed"] for v in out.values()),
                 "affirmed_on_the_floor": sum(v.get("bar") == "calibrated" for v in out.values()),
                 "disagree_with_the_rule": disagree}


def verdict_of(m):
    """RULING 56: the clip scorer's verdict attached to a moment when it is for the moment's CURRENT text, else None."""
    v = (m or {}).get("scorer_verdict")
    return v if isinstance(v, dict) and v.get("text_sha256") == text_sha((m or {}).get("text")) else None


def with_verdict(m, index):
    """The moment with the scorer's verdict for its id attached when that verdict is for its current text (ruling 56);
    any other verdict it carries is dropped (a trimmed variant never inherits its original's)."""
    m = {k: x for k, x in m.items() if k != "scorer_verdict"}
    v = index.get(m["moment_id"])
    return dict(m, scorer_verdict=v) if v and v["text_sha256"] == text_sha(m.get("text")) else m


def trim_refused(v):
    """RULING 56: why a trimmed variant is left out before any vendor call, else None: no clip-scorer verdict on its
    trimmed text, or one that does not affirm it ("seal only what it affirms"; ruling 60: the score alone)."""
    s = verdict_of(v)
    if s is None:
        return (f"{v.get('trimmed_leading')!r} trimmed and no clip-scorer verdict on the trimmed text yet (ruling 56: "
                f"sealed only when the scorer affirms it)")
    if not s["affirmed"]:
        return (f"{v.get('trimmed_leading')!r} trimmed; the clip scorer does not affirm the trimmed text stands alone "
                f"({s['score']}, under {s['threshold']})")
    return None


def write_candidates(path, ms, ctx, build_name):
    """RULING 56: the next pass's request in the integrator's contract ({generated_at, build, kind, candidates: [{pid,
    video_id, channel, duration, text, text_sha256, trimmed_leading}]}; ruling 60: kind "moments", no event), written
    atomically (.tmp, then rename), and only when its set of (pid, text_sha256) differs from the file's: a new
    generated_at starts a pass, and rated texts are reused there. -> True when written."""
    from datetime import datetime, timezone
    cands = [{"pid": m["moment_id"], "video_id": m["video_id"], "channel": _name(m, ctx), "duration": m["duration_s"],
              "text": m["text"], "text_sha256": text_sha(m["text"]), "trimmed_leading": m.get("trimmed_leading")}
             for m in ms]
    try:
        with open(path) as f:
            old = {(c["pid"], c["text_sha256"]) for c in json.load(f)["candidates"]}
    except (OSError, ValueError, KeyError, TypeError):
        old = None
    if old == {(c["pid"], c["text_sha256"]) for c in cands}:
        return False
    doc = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "build": build_name,
           "kind": SCORER_KIND, "candidates": cands}
    with open(path + ".tmp", "w") as f:
        json.dump(doc, f, indent=1)
    os.replace(path + ".tmp", path)
    return True


def scorer_pass(ms, sources, ctx, verdicts_path, candidates_path, build_name, extra=()):
    """RULING 56, once per build, before any verdict is attached. (1) The integrator's verdicts (scorer_verdicts, fail
    closed). (2) The next pass's candidates (write_candidates): every moment the render's STAND_ALONE leaves out as an
    opener the clip scorer would have to affirm (no_role_on_screen fires, the topic rule does not: no verdict could
    give a moment that fails the topic rule a place), and the trimmed variant of every moment left out (ruling 33 part
    2), each with its text exactly as it would be locked. extra (RULING 90): the spotlight pool's moments
    (spotlight.pool), whose stand-alone rating the spotlight needs; they join the same request, so the medley's own
    candidates and the spotlight's never replace each other. -> {"index": {pid: verdict}, "record": {...}}."""
    index, rec = scorer_verdicts(verdicts_path, render_scorer_sha()) if verdicts_path else \
        ({}, {"read": False, "why": "no verdicts file given"})
    if candidates_path:
        left = [(m, no_role_on_screen(m), no_topic(m)) for m in
                ({k: x for k, x in m.items() if k != "scorer_verdict"} for m in ms)]
        ask = [m for m, o, t in left if o and not t] + \
            [v for m, o, t in left if o or t or hook_trim(m) for v in [trim_variant(m, sources)] if v] + \
            [m for m, o, t in left if not o and not t and third_opener(m)]      # ruling 94 (a), (b): the hook's
        have = {(m["moment_id"], text_sha(m["text"])) for m in ask}
        for m in extra or ():                            # ruling 90: once each (same id and text)
            k = (m["moment_id"], text_sha(m["text"]))
            if k not in have:
                have.add(k)
                ask.append({x: y for x, y in m.items() if x != "scorer_verdict"})
        rec = dict(rec, candidates=len(ask), candidates_written=write_candidates(candidates_path, ask, ctx, build_name))
    return {"index": index, "record": rec}


STAND_SOFT_PREFIX = "The clip ({channel}) may not stand alone: "   # RULING 141 (2): the integrator's render matches
#   this prefix exactly (it then skips its own flag for that channel's clip)


def stand_plain(m):
    """RULING 141 (2): the render's STAND_ALONE opener refusal of moment m as a CLIP, in plain words (the clip scorer's
    reason), e.g. "it opens on 'but' and the clip scorer has no verdict for it"; None when the clip role passes."""
    import stand_alone as SA
    v = verdict_of(m)
    ok, why = SA.opener("clip", m.get("text") or "", v["score"] if v else None, v["fault"] if v else None,
                        moments=True)
    if ok:
        return None
    x = re.match(r"clip opens on (.+?) and no clip-scorer verdict is available", why)
    if x:
        return f"it opens on {x.group(1)} and the clip scorer has no verdict for it"
    x = re.match(r"clip opens on (.+?); the clip scorer does not affirm it stands alone \(([^,]+), fault (.+)\)$", why)
    if x:
        f = x.group(3).replace("_", " ")
        return f"it opens on {x.group(1)} and the clip scorer rated it {x.group(2)} of 5" + \
            (f" ({f})" if f not in ("None", "none", "") else "")
    return "the clip scorer does not confirm it stands alone"   # any other wording: plain, never a code (ruling 138 (3);
    #   audit 20261117_1351: qwen C1, gpt-oss C2)


def stand_soft_rows(stand, segs):
    """RULING 141 (2) (STAND_ALONE soft in the never-empty pass): {label: plain reason} for the CLIP rows of a check_edl
    result `stand` (stand_alone_check(segs)) that fail ONLY its opener rule, each on a moment that pass brought back
    (its "stand_soft" mark); None when the check passes or any other failure stands: the hook's row, any topic row
    (ruling 34), the medley not naming Bitcoin, a failing row of an unmarked clip (these stay HARD)."""
    if not isinstance(stand, dict) or stand.get("ok") is True or \
            (stand.get("medley_names_bitcoin") or {}).get("pass") is not True:
        return None
    by, out = dict(zip(labels(len(segs)), segs)), {}
    for r in stand.get("rows") or []:
        if r.get("pass") is True:
            continue
        m = by.get(r.get("segment"))
        if r.get("segment") == "hook" or m is None or not m.get("stand_soft") or \
                (r.get("topic") or {}).get("pass") is not True or (r.get("opener") or {}).get("pass") is not False:
            return None
        out[r["segment"]] = m["stand_soft"]
    return out or None


def stand_soft_back(ms, no_role, soft):
    """RULING 141 (2), the never-empty pass: {moment id: plain reason} of the moments brought back as clips, flagged:
    left out ONLY by the render's STAND_ALONE opener rule (no topic refusal, ruling 34). An affirmed trim variant no
    longer keeps its original out (build 147, 09:05 ET Nov 18: Natalie Brunell feb4b72f's 'And'-trimmed variant failed
    ruling 33's trimmed cut, HARD, and the original was lost with it): the two sit side by side, and one line-up never
    takes both (one clip per video, L-y 4). The clean pass brings nothing back."""
    return {m["moment_id"]: p for m in ms if soft and m["moment_id"] in no_role and no_topic(m) is None
            for p in [stand_plain(m)] if p}


def stand_ok(segs):
    """The render's STAND_ALONE on a line-up for the line-up rules (lineup_ok, lineup_for): it passes, or RULING 141 (2),
    its only failures are clips the never-empty pass brought back failing only the opener rule (stand_soft_rows)."""
    st = stand_alone_check(segs)
    return st["ok"] is True or bool(stand_soft_rows(st, segs))


def stand_with_soft(segs):
    """The pin stage's STAND_ALONE (stand_alone_check) with RULING 141 (2)'s soft rows when there are any."""
    st = stand_alone_check(segs)
    sr = stand_soft_rows(st, segs)
    return dict(st, soft_rows=sr) if sr else st


def no_topic(m):
    """Why a moment can take NO place under the render's topic rule with the pin's screen (ruling 34), else None: it
    fails the miner's about-Bitcoin screen, and could not complete a previous claim even right after a segment that
    names Bitcoin (stand_alone.topical_screen as a clip: its most favourable place). build() leaves it out before any
    vendor call."""
    import stand_alone as SA
    ok, why = SA.topical_screen("clip", m["text"], "Bitcoin", E.BTC_SCREEN)
    return None if ok else f"the render's STAND_ALONE topic rule with the pin's screen (ruling 34): {why}"


def no_role_on_screen(m):
    """Why a moment can take NO place in a line-up under the render's STAND_ALONE opener rule (it opens on a conjunction
    or a reply fragment: the clip role fails closed without an affirming clip-scorer verdict, the hook role fails on
    it), else None. RULING 56: the clip role reads the render's own scorer's verdict on the moment's CURRENT text when
    one is attached (verdict_of), by the render's moments rule (ruling 60: the score alone); the hook role never does.
    build() leaves such moments out before any vendor call."""
    import stand_alone as SA
    v = verdict_of(m)
    c_ok, c_why = SA.opener("clip", m["text"], v["score"] if v else None, v["fault"] if v else None,
                            moments=True)                # a moment without text fails fast (audit 0310 C2, qwen)
    h_ok, h_why = SA.opener("hook", m["text"])
    return None if (c_ok or h_ok) else ("the render's STAND_ALONE " + ("with the clip scorer's verdict" if v else
                                        "with no clip scorer at the pin stage") + f": {c_why}; {h_why}")


_LIVE = {}


def _live_bar():
    """The calibrated bar, read once per state of the calibration file (its mtime) and per minute: a build reads it a
    few times, and a calibration that ages past its own valid_h mid-build stops passing hooks within the minute."""
    import hook_bar as HB
    try:
        k = (os.stat(HB.PATH).st_mtime_ns, int(time.time() // 60))
    except OSError:
        k = (None, int(time.time() // 60))
    if k not in _LIVE:
        _LIVE.clear()
        _LIVE[k] = hook_live_bar()
    return _LIVE[k]


_LIVE_LINEUP = {}


def _live_lineup_bar():
    """RULING 116: the calibrated line-up bar (lineup_bar.bar for this build's two prompt versions), read once per state
    of its file and per minute, like the hook's."""
    import lineup_bar as LB
    try:
        k = (os.stat(LB.PATH).st_mtime_ns, int(time.time() // 60))
    except OSError:
        k = (None, int(time.time() // 60))
    if k not in _LIVE_LINEUP:
        _LIVE_LINEUP.clear()
        _LIVE_LINEUP[k] = LB.bar({"clips_alone": MEDLEY_VERSION, "coherence": COHERENCE_VERSION})
    return _LIVE_LINEUP[k]


def lineup_floors(verdict, backend):
    """RULING 116: (floors, which bar, the calibration's sha or None) for one line-up verdict given by `backend`: the
    calibrated floors only when the calibrated rater gave it; else the standard bar (STANDARD_LINEUP)."""
    import lineup_bar as LB
    live, _ = _live_lineup_bar()
    fl, which = LB.floors_for(verdict, backend, live, STANDARD_LINEUP)
    return fl, which, (live or {}).get("sha256") if which == "calibrated" else None


def lineup_bar_mark(med, coh):
    """RULING 116 (Q3): what a package whose clips-alone AND coherence verdicts both passed on the calibrated bar carries
    in its record and pin (outside the seal): the plain line, each verdict's floors and the calibration's sha, as they
    were when it was judged. None when either verdict was judged on the standard bar."""
    import lineup_bar as LB
    if (med or {}).get("bar") != "calibrated" or (coh or {}).get("bar") != "calibrated":
        return None
    return {"note": LB.NOTE, "floors": {"clips_alone": med.get("floors"), "coherence": coh.get("floors")},
            "calibration_sha256": med.get("calibration_sha256"), "ruling": "116"}


def stand_alone_mark(segments):
    """RULING 119 (1): what a package carries in its record and pin (outside the seal) when the clip scorer affirmed one
    of its segments ONLY on the candidates path's calibrated floor: the plain line for the Telegram note, the floor, the
    scorer it was measured on and those segments' places. None when every affirmation met the render's own bar."""
    import package_pin as PPN
    on = [i for i, s in enumerate(segments) if (s.get("scorer_verdict") or {}).get("bar") == "calibrated"]
    if not on:
        return None
    return {"note": PPN.STAND_ALONE_NOTE, "floor": PPN.STAND_ALONE_FLOOR, "scorer_sha": PPN.STAND_ALONE_FLOOR_SCORER,
            "segments": on, "ruling": "119"}


def hook_bar_mark(live=None):
    """RULING 115 (2): what a package sealed on the calibrated bar carries in its record (and its pin, outside the seal):
    the plain line for the Telegram note, the floors and the calibration's sha. `live`: the bar the build judged its
    hooks on (audit 20261115_1410 C2, glm: never a fresh read that could differ at seal time); None reads it now."""
    import hook_bar as HB
    if live is None:
        live, _ = _live_bar()
    return {"note": HB.NOTE, "bar": HB.text(live), "floors": (live or {}).get("floors"),
            "calibration_sha256": (live or {}).get("sha256"), "ruling": "115"}


def hook_bar_under(m):
    """RULING 137 stage 2b (the calibrated hook bar SOFT in the never-empty pass): the plain detail of a hook rated UNDER
    the bar by the bar's own rater, every part measured, e.g. "stopping the scroll 2 of 5, needs 3"; None when it
    passes, a part is unmeasured, another back-end rated it, or no calibration is valid (those stay hard, law L-m)."""
    r = (m or {}).get("hook_rating") or {}
    parts = {k: r.get(k) for k in HOOK_PARTS}
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in parts.values()):
        return None
    live, _ = _live_bar()
    if live is None or r.get("backend") != live.get("rater") or r.get("lx_soft"):   # ACCEPTANCE ITEM 5: a stand-in's
        return None                                      # rating is no rating ON the bar, either way (hook_unrated's)
    under = [p for p in HOOK_PARTS if parts[p] < live["floors"][p]]
    return "; ".join(f"{HOOK_PART_WORDS[p]} {parts[p]} of 5, needs {live['floors'][p]}" for p in under) or None


def hook_unrated(m):
    """RULING 154 (2) (orchestrator 20:36 ET Nov 23): "In the never-empty pass the hook bar is soft; an unrated opener
    opens flagged." The plain reason a hook has NO rating ON the calibrated bar: no valid calibration today, no rating
    at all (its rater did not answer, or the only rater wrote our lines), or a rating by another back-end than the bar's
    own rater (ruling 154 (1)'s stand-in judge); None when the bar's own rater rated it (hook_bar_under then says
    whether it is under the bar)."""
    r = (m or {}).get("hook_rating") or {}
    live, _ = _live_bar()
    if live is None:
        return "the hook bar has no valid calibration today"
    if not all(isinstance(r.get(k), int) and not isinstance(r.get(k), bool) for k in HOOK_PARTS):
        w = str(r.get("why") or "")
        return "its only rater wrote our lines" if "same vendor" in w or "same model" in w else \
            "its rater did not answer"
    if r.get("backend") != live.get("rater"):
        return "a stand-in model rated it, not the hook bar's own rater"
    if r.get("lx_soft"):                                     # ACCEPTANCE ITEM 5: the bar's own rater, as a stand-in
        return "a stand-in rated it, the bar's own rater standing in for itself after writing our lines"   # judge:
    return None                                              # its vendor wrote the angle


def hook_own(m):
    """RULING 61 / RULING 115: a hook's OWN-JOB rating, the cached one ruling 59 gave it ("hook_rating"): {"scroll",
    "alone", "setup", "rating": the lower of scroll and alone (it ORDERS hooks), "passes": RULING 115, every part at
    least its calibrated floor, rated by the calibrated rater (hook_bar.passes), "short": why not, "bar": the bar in one
    line, "source", "rule"}. None when the record lacks a part (then it never opens, law L-m)."""
    import hook_bar as HB
    r = (m or {}).get("hook_rating") or {}
    parts = {k: r.get(k) for k in HOOK_PARTS}
    live, why = _live_bar()
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in parts.values()):
        un = hook_unrated(m) if (m or {}).get("hook_bar_soft") else None   # RULING 154 (2): an UNRATED opener the
        return None if un is None else dict(parts, rating=0, passes=True, short=un, bar=HB.text(live),   # never-empty
                                            source="no rating on the calibrated bar (ruling 154 (2))",   # pass marked
                                            rule=HOOK_OWN_RULE, flagged=un, unrated=True)            # opens, flagged
    ok, short = HB.passes(dict(parts, backend=r.get("backend")), live)
    if ok and r.get("lx_soft"):                              # ACCEPTANCE ITEM 5: "when the same vendor wrote the
        ok, short = False, hook_unrated(m)                   # angle, the rating is marked and never clears the bar
    flag = hook_bar_under(m) if not ok and m.get("hook_bar_soft") else None    # silently" (hook_bar_under: None)
    #   RULING 137 stage 2b: a hook the
    un = hook_unrated(m) if not ok and m.get("hook_bar_soft") and flag is None else None   # never-empty pass marked
    return dict(parts, rating=min(parts[k] for k in HOOK_OWN), passes=ok or bool(flag or un),   # opens, flagged;
                short=why if live is None else short,                     # RULING 154 (2): rated off the bar too
                bar=HB.text(live), source="the hook's cached own-job rating (ruling 61), on the calibrated bar (ruling 115)",
                rule=HOOK_OWN_RULE, **({"flagged": flag or un} if flag or un else {}), **({"unrated": True} if un else {}))


GRAPHIC_WORDS = {"ticker": "ticker", "crawl": "crawl", "lower_third": "lower third", "bug": "channel bug"}
ONSET_QUIET = re.compile(r"ms of genuine quiet before the hook's first onset <")   # RULING 146 (2): G17a's shortfall


def soft_graphics(m):
    """RULING 146 (1), the never-empty pass: a clip whose ONLY visual refusal is the source's own on-screen graphics
    (VP.graphics_only) plays in a package sealed 16:9 only, where nothing is cut: its visual record (this pass's copy)
    is marked formats ['16x9'] (package_pin.formats_of then seals the package 16:9 only) and "graphics_16x9" (its
    flag's words). -> True when it is. OUR 9:16 crop cutting burned text or a face stays HARD: no 9:16 version."""
    import visual_pin as VP
    v = m.get("visual") or {}
    kinds = v.get("graphics_16x9") or VP.graphics_only(v)
    if not kinds:
        return False
    m["visual"] = dict(v, formats=["16x9"], graphics_16x9=kinds)
    return True


def opens_16x9(m):
    """RULING 123 (2): this moment opens a package sealed formats ['16x9']: the build found no hook for both formats
    and its own frames are refused only by ruling 93's 9:16 crop (visual_pin.crop_only), still so on its sealed record.
    Only as the HOOK: as a clip its ruling-93 refusal stands."""
    import visual_pin as VP
    v = m.get("visual") or {}
    return bool(m.get("sixteen_nine_only")) and v.get("formats") == ["16x9"] and bool(VP.crop_only(v))


def can_open(m):
    if m.get("visual_hook_block"):                       # RULING 70: its picture may not open the medley
        return False
    return _can_open(m)


def hook_trim(m):
    """RULING 94 (a): the moment opens on a conjunction or reply word that ruling 33's ONE-word trim may cut
    (TRIM_WORDS): its trim variant is what may open, whatever its clip role."""
    import stand_alone as SA
    w = SA._words(m.get("text") or "")[:1]
    return bool(w) and w[0] in TRIM_WORDS


def third_opener(m):
    """RULING 94 (b): the moment opens on a third-person or demonstrative pronoun: as a hook it needs the clip scorer's
    affirmation (stand_alone.THIRD)."""
    import stand_alone as SA
    w = SA._words(m.get("text") or "")[:1]
    return bool(w) and w[0] in SA.THIRD


def _can_open(m, pending_verdict=False):
    """Whether a moment may OPEN a line-up: hook-eligible, its hook onset measured and passed (G17a), a first word the
    render's STAND_ALONE takes for a hook (stand_alone.opener), and, once the build has rated the pool's hooks (RULING
    59: build() sets "hook_rating" on every cleared moment before any line-up), passing the calibrated hook bar on the
    hook's own job (ruling 115: hook_own "passes"; an unmeasured rating is never a pass, law L-m). A moment without
    the key is judged as before ruling 59."""
    import stand_alone as SA
    v = verdict_of(m)                                    # RULING 94 (b): the scorer's verdict on its current text
    sc = (v["score"], v["fault"]) if v else (None, None)
    defer = pending_verdict and v is None and third_opener(m)    # the spotlight only: a third-person opener with NO
    #   verdict yet is left to its own ALONE >= 4 gate, which reads the real verdict; nothing is assumed about it here,
    #   and the medley never defers (audit 0041 C1: qwen, glm)
    opens = lambda: defer or SA.opener("hook", m.get("text") or "", *sc, moments=True)[0]
    hook = (m.get("eligibility") or {}).get("hook") or {}
    elig = hook.get("ok") or (set(hook.get("reasons") or []) == {"opener"} and opens())   # the ledger had no verdict
    on = m.get("hook_onset") or {}                      # RULING 146 (2): a measured quiet shortfall the never-empty
    if not (elig and (on.get("pass") is True or on.get("soft") is True) and opens()):   # pass marked "soft" opens
        return False
    if "hook_rating" not in m:
        return True                                      # not rated yet: judged as before ruling 59
    own = hook_own(m)                                    # ruling 115: every part at least its calibrated floor
    return own is not None and own["passes"]


def hook_order(ms):
    """RULING 59 (c): the passing hooks best first: the derived rating, then the sum of its parts, then the miner's
    score, then the id (a total order)."""
    hr = lambda m: m.get("hook_rating") or {}
    return sorted(ms, key=lambda m: (-((hook_own(m) or {}).get("rating") or 0),   # ruling 61: the own-job rating
                                     -sum(hr(m).get(k) or 0 for k in HOOK_PARTS), -m["rank_score"], m["moment_id"]))


def hook_line(m, ctx):
    """One rated hook as ruling 59 (d) lists it: the channel, the rating and its parts, the judge's reason, the words."""
    r = m.get("hook_rating") or {}
    return {"moment_id": m["moment_id"], "channel": _name(m, ctx), "rating": r.get("rating"),
            **{k: r.get(k) for k in HOOK_PARTS}, "why": r.get("why"), "text": (m.get("text") or "")[:160]}


def lineup_ok(segs, crange=None, repeat_ok=False):
    """The rules lineup_for applies, checked on a GIVEN line-up in play order -> (ok, why): the hook can open (hook
    eligibility and the G17a measure), every clip is clip-eligible, the hook + LY_CLIPS clips, one segment per channel
    (or, repeat_ok, one channel with two clips from two videos: L-y 4), at most PRICE_PREDICTIONS_MAX price predictions,
    a clip under SHORT_CLIP_S only last, the seconds inside crange, and the render's STAND_ALONE (stand_alone_check)."""
    lo, hi = crange or medley_content_range()
    h, clips = segs[0], segs[1:]
    if not LY_CLIPS[0] <= len(clips) <= LY_CLIPS[1]:
        return False, f"{len(clips)} clips"
    if not can_open(h):                                  # ruling 59 (b): rated too, once the pool's hooks are
        return False, "the hook cannot open"
    if not all((m.get("eligibility") or {}).get("clip", {}).get("ok") for m in clips):
        return False, "a clip is not clip-eligible"
    chans = [m["channel_id"] for m in segs]
    if len(set(chans)) != len(segs) and not (repeat_ok and len(set(chans)) == len(segs) - 1 and
                                             len({m["video_id"] for m in segs}) == len(segs)):
        return False, "one segment per channel"
    if sum("price_prediction" in m.get("risk", []) for m in segs) > PRICE_PREDICTIONS_MAX:
        return False, "price predictions"
    if sum(bool(m.get("trimmed_leading")) for m in segs) > TRIMMED_PER_LINEUP_MAX:
        return False, f"more than {TRIMMED_PER_LINEUP_MAX} trimmed clip (ruling 49 b)"
    if any(m["duration_s"] < SHORT_CLIP_S for m in clips[:-1]):
        return False, "a short clip that is not last"
    dur = sum(m["duration_s"] for m in segs)
    if not ly_lo(lo) <= dur <= hi:                       # RULINGS 148 (1) / 149: the floor in the never-empty pass
        return False, f"{dur:.1f} s outside {ly_lo(lo)}-{hi} s"
    if not stand_ok(segs):                                   # RULING 141 (2): only marked clips' openers flag
        return False, "the render's STAND_ALONE"
    return True, "ok"


def swap_lineup(segs, weak, pool, avoid=frozenset(), crange=None, keep_hook=False):
    """RULING 41: the next line-up after a clips-alone failure. Every segment in `weak` (moment ids rated below the
    bar) is swapped AT ITS PLACE for the next candidate by score from the whole cleared pool: the hook for the next hook
    by its first 2 s (scores.hook_first_2s), a clip for the next clip by rank_score. The segments rated 4-5 stay where
    they are. The first combination (up to SWAP_TOP candidates per place, in score order) that passes lineup_ok wins,
    one clip per channel first, then L-y 4's supply exception. keep_hook (RULING 59 c: a line-up is built AROUND its
    hook): a weak hook is never swapped, so no swap fits. -> (segs, {old id: new id}) or (None, None)."""
    used = {m["moment_id"] for m in segs}
    places = [i for i, m in enumerate(segs) if m["moment_id"] in weak]
    if not places or (keep_hook and 0 in places):
        return None, None
    free = [m for m in pool.values() if m["moment_id"] not in used and m["moment_id"] not in avoid]

    def cands(i):
        if i == 0:
            c = [m for m in free if can_open(m)]                     # ruling 59 (b): rated, once rated
            c.sort(key=lambda m: (-m["scores"]["hook_first_2s"], -m["rank_score"], m["moment_id"]))
        else:
            c = [m for m in free if (m.get("eligibility") or {}).get("clip", {}).get("ok")
                 and (i == len(segs) - 1 or m["duration_s"] >= SHORT_CLIP_S)]     # the place's own rule first
            c.sort(key=lambda m: (-m["rank_score"], m["moment_id"]))
        return c[:SWAP_TOP]
    options = [cands(i) for i in places]
    for repeat_ok in (False, True):
        for combo in itertools.product(*options):
            if len({m["moment_id"] for m in combo}) != len(combo):
                continue
            new = list(segs)
            for i, m in zip(places, combo):
                new[i] = m
            if lineup_ok(new, crange, repeat_ok)[0]:
                return new, {segs[i]["moment_id"]: m["moment_id"] for i, m in zip(places, combo)}
    return None, None


def placement(m):
    """RULING 54: a clip's placement limits as the angle proposer is told them, exactly lineup_for's rules. Without hook
    eligibility and a passed hook onset (G17a) it cannot open. Under SHORT_CLIP_S it may not play mid-line-up: the
    short-clip rule binds the clips AFTER the hook only, so a short clip that can open may be the hook or the LAST clip,
    and one that cannot open only the LAST (the 08:46 build: a 7.26 s opener was the only formable hook). RULING 59:
    "may open" is can_open(): once the pool's hooks are rated, only a hook on the calibrated bar opens (ruling 115)."""
    opens = can_open(m)
    if m["duration_s"] < SHORT_CLIP_S:
        return f" | under {SHORT_CLIP_S:.0f} s: " + ("only the hook or the LAST clip" if opens else "only the LAST clip")
    return "" if opens else " | cannot open (never the hook)"


def pool_fill(angle, pool, dropped=frozenset(), now=None, hook_only=False):
    """PROPOSAL 1: an angle whose own moments form no line-up (lineup_for, one clip per channel, then L-y 4's
    exception) is completed from the WHOLE cleared pool, as ruling 41's swap fills a place: the pool's other moments
    are appended to the angle's after its own, best by rank_score, and lineup_for runs again under every unchanged
    rule. Its preference (the proposer's earliest moments first) keeps as many of the angle's own as fit, and the added
    clips play after them. The pool adds at most SWAP_TOP candidates (the best by score, as ruling 41's swap reads
    them), and a filled line-up keeps at least HALF of its segments from the angle's own moments: the pool completes
    the angle's missing places, it never replaces the angle (audit 0830 C1, glm P1-4 / P1-5). "First line-up only"
    is the CALLER's rule (build() calls it only while the angle has judged no line-up).
    -> (segs, [the added moment ids]) or (None, None)."""
    own = [mid for mid in angle["moments"] if mid in pool]
    rest = [m["moment_id"] for m in sorted(pool.values(), key=lambda m: (-m["rank_score"], m["moment_id"]))
            if m["moment_id"] not in own and m["moment_id"] not in dropped][:SWAP_TOP]
    if not rest:
        return None, None
    ext = dict(angle, moments=own + rest)
    mine = set(own)
    half = lambda segs: 2 * sum(m["moment_id"] in mine for m in segs) >= len(segs)   # the angle's own: >= half
    for repeat_ok in (False, True):
        segs = lineup_for(ext, pool, dropped, repeat_ok=repeat_ok, need_onset=True, need_stand_alone=True, accept=half,
                          now=now, hook_only=hook_only)
        if segs is not None:
            return segs, [m["moment_id"] for m in segs if m["moment_id"] not in mine]
    return None, None


def supply_exception(segs, ctx):
    """L-y 4: the reason a line-up takes two clips from one channel (two videos), else None."""
    rep = [c for c in dict.fromkeys(m["channel_id"] for m in segs) if sum(m["channel_id"] == c for m in segs) > 1]
    if not rep:
        return None
    return (f"one clip per channel cannot fill the medley's seconds from this angle's moments: "
            f"{', '.join(_name(next(m for m in segs if m['channel_id'] == c), ctx) for c in rep)}"
            f" gives two clips, from two videos (L-y 4)")


def fresh_key(segs, now):
    """RULING 57: how a line-up ranks by its clips' age on the render clock `now`: (holds a clip <= FRESH_H old, minus
    the mean age in hours). A clip with no readable publish time is never fresh and counts as the oldest."""
    ages = [E.age_hours(m.get("published_at"), now) for m in segs]
    return (any(a is not None and a <= FRESH_H for a in ages),                # audit 1006 C1 (qwen, glm): a fixed
            -sum(UNKNOWN_AGE_H if a is None else a for a in ages) / max(1, len(ages)))   # sentinel, never "newest"


def lineup_for(angle, by_id, dropped=frozenset(), clips=LY_CLIPS, crange=None, repeat_ok=False, need_onset=False,
               need_stand_alone=False, accept=None, now=None, hook_only=False):
    """The hook + clips[0]..clips[1] clips for one angle, in the PROPOSER'S PLAY ORDER (L-y 3: the order carries a
    medley): the proposer's hook (else the angle's best hook-eligible moment by its first 2 s), the clips from the
    angle's other moments, every segment from a different channel (L-u), at most PRICE_PREDICTIONS_MAX price
    predictions (L-u), a clip under SHORT_CLIP_S only as the last (the punchline), and the clips' seconds inside crange
    (default medley_content_range(): one takeaway lands the factory's estimate in 60-70 s). Best = the proposer's
    earliest moments (the lowest sum of play positions, so the default hook -> clip -> clip when it fits), then the
    seconds nearest the middle of crange. repeat_ok (L-y 4, only when one clip per channel cannot fill the runtime):
    ONE channel may give two clips, from two different videos. need_onset (build() sets it): a moment opens the
    medley only if its hook onset was measured and passed (hook_onset_for, G17a at the pin stage); the proposer's hook
    gives way to the angle's next one that did. need_stand_alone (build() sets it): every line-up must pass the render's
    STAND_ALONE (stand_alone_check). None if impossible."""
    lo, hi = crange or medley_content_range()
    pos = {m: i for i, m in enumerate(angle["moments"])}
    ms = [by_id[m] for m in angle["moments"] if m in by_id and m not in dropped]
    hooks = [m for m in ms if (can_open(m) if need_onset else (m.get("eligibility") or {}).get("hook", {}).get("ok"))
             and (not hook_only or m["moment_id"] == angle["hook"])]   # ruling 59 (b) rated; (c) the angle's own hook
    hooks.sort(key=lambda m: (m["moment_id"] != angle["hook"], -m["scores"]["hook_first_2s"]))
    for h in hooks:
        pool = [m for m in ms if m is not h and (m.get("eligibility") or {}).get("clip", {}).get("ok")
                and (repeat_ok or m["channel_id"] != h["channel_id"])]
        best = None
        for n in range(clips[0], clips[1] + 1):
            for combo in itertools.combinations(pool, n):
                chans = [m["channel_id"] for m in (h, *combo)]
                if len(set(chans)) != n + 1 and not (repeat_ok and len(set(chans)) == n and
                                                     len({m["video_id"] for m in (h, *combo)}) == n + 1):
                    continue
                if sum("price_prediction" in m.get("risk", []) for m in (h, *combo)) > PRICE_PREDICTIONS_MAX:
                    continue
                if sum(bool(m.get("trimmed_leading")) for m in (h, *combo)) > TRIMMED_PER_LINEUP_MAX:   # ruling 49 b
                    continue
                order = sorted(combo, key=lambda m: pos[m["moment_id"]])
                if [m for m in order[:-1] if m["duration_s"] < SHORT_CLIP_S]:
                    continue
                dur = h["duration_s"] + sum(m["duration_s"] for m in order)
                if not ly_lo(lo) <= dur <= hi:               # RULINGS 148 (1) / 149 (the key below: lo's middle)
                    continue
                if accept is not None and not accept([h] + order):       # the caller's own condition (pool_fill)
                    continue
                if need_stand_alone and not stand_ok([h] + order):     # RULING 141 (2): marked clips flag
                    continue
                key = (-sum(pos[m["moment_id"]] for m in order), -abs(dur - (lo + hi) / 2))
                if now is not None:                       # ruling 57: a fresh clip first, then the newest clips,
                    f = fresh_key([h] + order, now)       # then the proposer's earliest (its play order is kept)
                    key = (f[0], f[1], key[0], key[1])
                if best is None or key > best[0]:
                    best = (key, [h] + order)
        if best:
            return best[1]
    return None


STOP = frozenset("a an the and or but so of to in on at for from with by as is are was were be been it its it's this that "
                 "these those there here i you he she we they me him her us them my your his our their not no do does "
                 "did just like kind sort very really some any all".split())


def duplicates(pk):
    """A clip must add something (orchestrator 03:40; audit p2 C16): no VO line (intro, every bridge), no title and no
    caption repeats ANY clip's words: a run of >= 5 canonical tokens with >= 3 content words, or >= 60 % of a short
    clip's (<= 15 content words) CONTENT words."""
    out = []
    lines = [(x["slot"], x["text"]) for x in pk["lines"]]
    for seg in pk["segments"]:
        ct = VF.ctoks(seg["text"])
        content = [t for t in ct if t not in STOP]
        for slot, text in lines:
            lt = VF.ctoks(text)
            run5 = any(VF._run_in(ct[j:j + 5], lt) and sum(t not in STOP for t in ct[j:j + 5]) >= 3
                       for j in range(max(0, len(ct) - 4)))
            lset = {t for t in lt if t not in STOP}
            share = len([t for t in content if t in lset]) / max(1, len(content))
            if run5 or (len(content) <= 15 and share >= 0.6):
                out.append({"slot": slot, "rule": "DUPLICATE", "detail": f"repeats the words of {seg['label']}"})
    return out


NO_LINE = re.compile(r"^\W*(none|no\b|n/?a\b|unclear|nothing|there is no)", re.I)


def _line_ok(tl):
    """A through-line is stated: a string of >= 4 words that does not read 'none' / 'no' / 'n/a' (M7)."""
    tl = tl if isinstance(tl, str) else ""
    return bool(tl.strip()) and not NO_LINE.search(tl) and len(tl.split()) >= 4


PANEL_CONTRACT = "Answer with the JSON object only: no code fences and no text before or after it."   # ruling 118 (2)


def coherence_panel_spec(router):
    """RULING 118 (2) / 130 (4): the configured coherence panel (model_providers.json role "coherence_panel": its own
    role, so it is no verdict role whose deadline-table row would replace its deadline, and no shadow role) ->
    {"members": the role's chain as this router has it, "seeds", "min_members", "deadline_s"}, or None (no panel
    configured, or a router without a config: the coherence verdict is one rater's, as before)."""
    p = ((getattr(router, "config", None) or {}).get("roles") or {}).get("coherence_panel")
    if not isinstance(p, dict) or not p.get("chain") or not hasattr(router, "chain"):
        return None
    return {"members": list(router.chain("coherence_panel")), "seeds": list(p.get("seeds") or [7]),
            "min_members": int(p.get("min_members") or 3), "deadline_s": p.get("deadline_s")}


def coherence_by_panel(router, pk, spec, parse, prompt, labs, own, writer_vendor=None, writer_family=None):
    """RULING 118 (2) / 130 (4): the coherence verdict of the free panel, asked as the panel replay measured it. Each
    member (never the writers' vendor or family) at each seed, once more at seed + 100 when its answer is out of contract
    or missing; a member with no answer at either seed casts no vote. THE RULE: fewer than spec["min_members"] members
    answering is NO VERDICT (never a pass); the panel passes when MORE THAN HALF of all its answers pass the bar (the
    through-line, every clip after the hook and the VO point at the bar's floors). The verdict's clips and vo_point are
    the answers' lower medians and its through-line the first sound one, for the redo and the re-line that read them.
    -> (ok, verdict)."""
    import statistics
    import providers as P
    wv, wf = P._as_set(writer_vendor), P._as_set(writer_family)
    names = [n for n in spec["members"] if n in router.backends and router.backends[n].vendor not in wv
             and router.backends[n].family not in wf]
    k = int(spec.get("min_members") or 3)
    extra = [n for n in (getattr(router, "chains", None) or {}).get("angle_write") or []   # RULING 152 (2) (19:36 ET
             if n in router.backends and n not in spec["members"] and n not in getattr(router, "down", {}) and   # Nov
             P.gateway(router.backends[n]) == "heimdall" and router.backends[n].family != "glm" and   # 23): "L-x soft:
             router.backends[n].vendor not in wv and router.backends[n].family not in wf] \
        if getattr(router, "lx_soft", False) and len(names) < k else []   # a Heimdall panel with a flag": the
    fams = {n: router.backends[n].family for n in names + extra}         # never-empty pass fills the seats the
    votes, misses = {}, {}                                                # writers emptied, the next families of the
    for n in names + extra:                                               # writer chain (glm out, ruling 119), only
        if n in extra and len(votes) >= k:                                # until enough members answered, each seat
            break                                                         # asked by name (its own one-model list)
        if n in extra:                                   # keyed by the model (audit 20261124_0016 C, qwen F3:
            router.chains.setdefault(f"coherence_panel:seat_{n}", [n])   # two seats of one family never collide)
        pin = {"kind": f"seat_{n}", "avoid_family": wf} if n in extra else \
            {"avoid_family": {fams[o] for o in names if o != n} | wf}
        for sd in spec.get("seeds") or (7,):
            for s in (sd, sd + 100):                     # the replay's rule: a malformed answer is asked once more
                try:
                    r, v = P.call_parsed(router, "coherence_panel", prompt, parse, 1200, s, system=PANEL_CONTRACT,
                                         avoid_vendor=writer_vendor, deadline_s=spec.get("deadline_s"), **pin)
                    if r.backend != n:                   # a seat is that model's vote or none (a plan B list)
                        raise P.ProviderError(f"{r.backend} answered for the seat of {n}")
                except (P.ProviderError, P.SpendLimit, ValueError, TypeError) as e:
                    misses.setdefault(n, []).append(f"seed {s}: {type(e).__name__}: {str(e)[:160]}")
                    continue
                votes.setdefault(n, []).append(dict(v, backend=r.backend, seed=s,
                                                    replayed=bool(getattr(r, "replayed", False))))
                break
    seated = [n for n in extra if n in votes]
    rec = {"members": spec["members"], "answered": sorted(votes), "misses": misses,
           **({"stand_in": seated} if seated else {}),
           "rule": "ruling 118 (2): fewer than %d members answering is no verdict; more than half of all answers pass"
                   % int(spec.get("min_members") or 3)}
    if len(votes) < int(spec.get("min_members") or 3):
        return False, {"error": f"the coherence panel gave no verdict: {len(votes)} of {len(spec['members'])} members "
                                f"answered (ruling 118 (2): no verdict, never a pass)", "measured": False, "panel": rec}
    fl, which, csha = lineup_floors("coherence", sorted(votes)[0])     # a Heimdall member: the standard bar
    answers = [v for n in sorted(votes) for v in votes[n]]
    passes = lambda v: _line_ok(v["through_line"]) and min(v["clips"].values()) >= fl["clip"] and \
        v["vo_point"] >= fl["vo_point"]
    rec["answers"] = [{"backend": v["backend"], "seed": v["seed"], "pass": passes(v), "clips": v["clips"],
                       "vo_point": v["vo_point"], "through_line": v["through_line"]} for v in answers]
    ok_panel = sum(passes(v) for v in answers) * 2 > len(answers)
    tl = next((v["through_line"] for v in answers if _line_ok(v["through_line"])), answers[0]["through_line"])
    v = {"through_line": tl,
         "clips": {**({labs[0]: own["rating"]} if own else {}),
                   **{lb: statistics.median_low([a["clips"][lb] for a in answers]) for lb in labs[1:]}},
         "vo_point": statistics.median_low([a["vo_point"] for a in answers]),
         "hook_own": own or {"rating": None, "why": "the hook carries no cached own-job rating (ruling 61): fail closed"},
         "panel": rec}
    ok = own is not None and own["passes"] and ok_panel
    return ok, dict(v, backend="panel:" + "+".join(sorted(votes)), measured=True, bar=which, floors=fl,
                    calibration_sha256=csha, replayed=any(a["replayed"] for a in answers),
                    **({"lx_soft": {"step": 1, "judge": "+".join(seated), "why": f"the coherence panel had fewer "
                                    f"than {k} members off the writers"}} if seated else {}))   # RULING 152 (2)


def coherence(router, pk, writer_vendor, seed=7, writer_family=None, hook=None):
    """The blind QUALITY verdict (never the vendor / family of the text it judges): through-line + ratings. ->
    (ok, verdict). A through-line that reads 'None.', 'no through-line', 'n/a' or is under 4 words is none (M7).
    RULING 61 (12:00): the hook is NOT rated here either. Its cached own-job rating (hook_own of the hook moment
    `hook`) is written to verdict["clips"]["hook"]; without one the verdict fails closed (law L-m). The clips after the
    hook and vo_point are rated as before; the judge sees the hook's text for context."""
    import providers as P
    labs = [sg["label"] for sg in pk["segments"]]
    own = hook_own(hook)

    def parse(text, braces=False):
        v = hook_answer(text)[0] if braces else json.loads(text.strip())   # ruling 118 (2): the panel's brace rule
        if not isinstance(v, dict) or set(v) != {"through_line", "clips", "vo_point"} or \
                not isinstance(v["clips"], dict) or set(v["clips"]) != set(labs[1:]) or \
                any(type(x) is not int or not 1 <= x <= 5 for x in list(v["clips"].values()) + [v["vo_point"]]):
            raise ValueError("coherence verdict out of contract")
        return v
    spec = coherence_panel_spec(router)
    if spec is not None:                         # RULING 118 (2) / 130 (4): the free panel decides coherence
        return coherence_by_panel(router, pk, spec, lambda t: parse(t, True), COHERENCE_PROMPT.format(
            package=CI.package_view(pk), clip_keys=", ".join(f'"{lb}": 1' for lb in labs[1:])), labs, own,
            writer_vendor, writer_family)
    try:                                         # the 20:33 order: an answer out of contract moves on (P.call_parsed)
        r, v = P.call_parsed(router, "coherence_verdict", COHERENCE_PROMPT.format(
                                 package=CI.package_view(pk), clip_keys=", ".join(f'"{lb}": 1' for lb in labs[1:])),
                             parse, 1200, seed, avoid_vendor=writer_vendor, avoid_family=writer_family,
                             kind="coherence")                           # ruling 88: coherence's own list
    except (P.ProviderError, P.SpendLimit, ValueError, TypeError) as e:
        return False, {"error": f"{type(e).__name__}: {str(e)[:200]}", "measured": False}
    v = dict(v, clips={**({labs[0]: own["rating"]} if own else {}), **v["clips"]},
             hook_own=own or {"rating": None, "why": "the hook carries no cached own-job rating (ruling 61): "
                                                     "fail closed"})
    fl, which, csha = lineup_floors("coherence", r.backend)    # RULING 116: the calibrated rater's floors, or standard
    ok = own is not None and own["passes"] and _line_ok(v["through_line"]) and \
        min(x for lb, x in v["clips"].items() if lb != labs[0]) >= fl["clip"] and v["vo_point"] >= fl["vo_point"]
    #   ruling 115: the hook's slot is its calibrated bar; the clips after it and the VO point the line-up bar's
    return ok, dict(v, backend=r.backend, measured=True, bar=which, floors=fl, calibration_sha256=csha, **({"lx_soft": r.lx_soft} if getattr(r, "lx_soft", None) else {}),
                    replayed=bool(getattr(r, "replayed", False)))


def _lineup_block(segs, ctx, a_by):
    from story_semantics import quote_data
    out = []
    for i, m in enumerate(segs):
        ver = (a_by.get(m["moment_id"]) or {}).get("speaker_verified")
        who = f"speaker VERIFIED: {_name(m, ctx)}" if ver else "speaker NOT verified (credit the show only)"
        out.append(f'{"HOOK" if i == 0 else f"CLIP {i}"} id={m["moment_id"]} | show: {_name(m, ctx)} | {who} | '
                   f'{m["duration_s"]:.1f} s | "{quote_data(m["text"], 700)}"')
    return "\n".join(out)


def joins(labs):
    """The joins of a medley in play order: "<label> -> <next label>"; join k follows segment k (k = 0 is the hook)."""
    return [f"{a} -> {b}" for a, b in zip(labs, labs[1:])]


def medley(router, segs, ctx, writer_vendor, seed=7, writer_family=None):
    """L-y 3: the blind coherence verdict on the clips ALONE (no VO, no title), asked FIRST: "played back to back with
    no narration, is there a through-line a viewer can state?", a 1-5 rating per clip after the hook on how much it
    advances it, and per join whether a viewer can follow the jump. RULING 61 (12:00): THE HOOK IS RATED ONCE. Its
    own-job rating ('stops the scroll', 'stands alone': hook_own) is the cached one ruling 59 gave it, never re-asked
    here; the judge sees the hook's text for context only. 'Sets up what follows' is judged where it is measurable: the
    hook -> clip_01 join (followable, or the one bridge L-y allows). The cached rating is written to
    verdict["clips"]["hook"] (the record and the bar read one dict); a hook without one fails closed (law L-m). Never
    the vendor / family of the writer. -> (ok, verdict): ok when the through-line is stated (>= 4 words, not 'none'),
    every rating (the hook's cached one included) is >= COHERENCE_MIN and at most LY_MAX_BRIDGES joins are not
    followable; verdict["flagged"] = the joins a viewer could not follow (a bridge may go only there, L-y 2)."""
    import providers as P
    labs = labels(len(segs))
    js = joins(labs)
    own = hook_own(segs[0]) if segs else None
    clips = "\n".join(f'CLIP label="{lb}" (on screen: {CI._q(_name(m, ctx), 80)}): "{CI._q(m["text"], 900)}"'
                      for lb, m in zip(labs, segs))
    def parse(text):
        v = json.loads(text.strip())
        if not isinstance(v, dict) or set(v) != {"through_line", "clips", "joins"} or \
                not isinstance(v["clips"], dict) or set(v["clips"]) != set(labs[1:]) or \
                any(type(x) is not int or not 1 <= x <= 5 for x in v["clips"].values()) or \
                not isinstance(v["joins"], dict) or set(v["joins"]) != set(js) or \
                any(not isinstance(x, dict) or set(x) != {"followable", "why"} or type(x["followable"]) is not bool
                    or not isinstance(x["why"], str) for x in v["joins"].values()):
            raise ValueError("clips-alone verdict out of contract")
        return v
    try:                                         # the 20:33 order: an answer out of contract moves on (P.call_parsed)
        r, v = P.call_parsed(router, "coherence_verdict",
                             MEDLEY_PROMPT.format(clips=clips, clip_keys=", ".join(f'"{lb}": 1' for lb in labs[1:]),
                                                  joins=", ".join(f'"{j}": {{"followable": true, "why": "..."}}'
                                                                  for j in js)),
                             parse, 1200, seed, avoid_vendor=writer_vendor, avoid_family=writer_family,
                             kind="clips_alone")                         # ruling 88: clips-alone's own list
    except (P.ProviderError, P.SpendLimit, ValueError, TypeError) as e:
        return False, {"error": f"{type(e).__name__}: {str(e)[:200]}", "measured": False, "flagged": None}
    v = dict(v, clips={**({labs[0]: own["rating"]} if own else {}), **v["clips"]},
             hook_own=own or {"rating": None, "why": "the hook carries no cached own-job rating (ruling 61): "
                                                     "fail closed"})
    flagged = [j for j in js if v["joins"][j]["followable"] is False]
    fl, which, csha = lineup_floors("clips_alone", r.backend)   # RULING 116: the calibrated rater's floors, or standard
    ok = own is not None and own["passes"] and _line_ok(v["through_line"]) and \
        min(x for lb, x in v["clips"].items() if lb != labs[0]) >= fl["clip"] and len(flagged) <= LY_MAX_BRIDGES
    #   ruling 115: the hook's slot is its calibrated bar; every clip after it the line-up bar's floor (ruling 116)
    return ok, dict(v, flagged=flagged, backend=r.backend, measured=True, bar=which, floors=fl, **({"lx_soft": r.lx_soft} if getattr(r, "lx_soft", None) else {}),
                    calibration_sha256=csha, replayed=bool(getattr(r, "replayed", False)),
                    cached=bool(getattr(r, "cached", False)))


def chain_cap():
    """RULING 136 (2) / 141 (1) / 159 (3)(a): the most KINDS of flag a package may carry: package_pin.flags_cap, one
    source (REVIEW_FLAGS_MAX; nothing raises it)."""
    import package_pin
    return package_pin.flags_cap({})


def seg_marks(segs, a_by=None):
    """RULING 141 (3): the flags a line-up's clips already carry from the never-empty pass's per-clip gates, one sentence
    each as the inventory writes them: step A's soft codes (context_a), a sentence edge (cuttable), STAND_ALONE
    (stand_alone), the hook under the calibrated bar (the medley row's hook sentence)."""
    segs = list(segs or [])                         # RULING 155 (1): KINDS, not clips: a code on several clips is one
    def step_a_kind(m):                             # RULING 155 (2) (audit F, qwen F3): a REFERENT_OUTSIDE whose
        codes = m.get("step_a_flags") or []         # step-A record (a_by, the one the pin's row reads) has no
        if not codes or any(c != "REFERENT_OUTSIDE" for c in codes):   # "changes the claim: yes" can only end as
            return bool(codes)                                         # information: no kind; without a record,
        a = (a_by or {}).get(m.get("moment_id")) if a_by is not None else None   # counted (the safe side)
        return a is None or any(isinstance(r, dict) and r.get("inside") is not True and
                                r.get("changes_assertion") == "yes" for r in a.get("referents") or [])
    n = any(step_a_kind(m) for m in segs) + \
        len({c for m in segs for c in (m.get("edge_flags") or [])}) + any(bool(m.get("stand_soft")) for m in segs)
    #   RULING 157 (5) (standing): step A's soft codes are ONE kind, as the pin counts them (step_a_sentence); with
    #   ruling 155 (2) a REFERENT_OUTSIDE may end as information only: counted here, the search stays on the safe side
    return n + bool((hook_own(segs[0]) or {}).get("flagged")) if segs else n


def lineup_soft(segs, med):
    """RULING 141 (3), THE LINE-UP CHAIN (phase A) in the never-empty pass: a clips-alone verdict whose ONLY failures are
    soft -> {"weak": {label: rating}, "floor", "soft_joins": [join], "n": the flags it adds}, else None. Soft: a clip
    rated under the verdict's floor (ruling 116); a flagged join past the one bridge L-y 2 allows (the first bridgeable
    flagged join keeps its bridge); the question hook's first join (ruling 37: no bridge goes there). Hard (None): not
    measured, no stated through-line, the hook not passing its own bar (the soft hook bar included), a clip with no
    rating, or nothing to flag."""
    if not segs or not isinstance(med, dict) or med.get("measured") is not True or \
            not _line_ok(med.get("through_line")) or not (hook_own(segs[0]) or {}).get("passes"):
        return None
    labs, cl = labels(len(segs)), med.get("clips") or {}
    if any(type(cl.get(lb)) is not int for lb in labs[1:]):
        return None
    floor = (med.get("floors") or STANDARD_LINEUP["clips_alone"])["clip"]
    js = joins(labs)
    flagged = [j for j in js if j in (med.get("flagged") or [])]
    bridge = next((j for j in flagged if not (question_hook(segs) and j == js[0])), None)
    soft_joins = [j for j in flagged if j != bridge]
    weak = {lb: cl[lb] for lb in labs[1:] if cl[lb] < floor}
    if not weak and not soft_joins:
        return None
    return {"weak": weak, "floor": floor, "soft_joins": soft_joins, "n": len(weak) + len(soft_joins)}


def soft_joins_of(med):
    """RULING 141 (3): the joins an ACCEPTED kept candidate carries unbridged, flagged (none on any other verdict)."""
    return list(((med or {}).get("soft") or {}).get("soft_joins") or [])


def coherence_soft(coh, segs, done=()):
    """RULING 141 (3), phase A, for the kept candidate retried accepting: a coherence verdict whose ONLY failure is clip
    ratings under its own floor -> {"weak": {label: rating}, "floor", "n": the NEW flags (a clip in `done`, already
    flagged by the clips-alone verdict, is one doubt, flagged once)}, else None: not measured, the hook not passing
    its own bar, no stated through-line or the VO point under its floor (for the free panel: not a majority of its
    answers with both), a rating missing, or no weak clip."""
    if not segs or not isinstance(coh, dict) or coh.get("measured") is not True or \
            not (coh.get("hook_own") or {}).get("passes"):
        return None
    labs, cl = labels(len(segs)), coh.get("clips") or {}
    fl = coh.get("floors") or STANDARD_LINEUP["coherence"]
    if any(type(cl.get(lb)) is not int for lb in labs[1:]) or type(coh.get("vo_point")) is not int:
        return None
    rest = lambda a: _line_ok(a.get("through_line")) and type(a.get("vo_point")) is int and \
        a["vo_point"] >= fl["vo_point"]
    ans = (coh.get("panel") or {}).get("answers")
    if not (sum(bool(rest(a)) for a in ans) * 2 > len(ans) if ans else rest(coh)):
        return None
    weak = {lb: cl[lb] for lb in labs[1:] if cl[lb] < fl["clip"]}
    return {"weak": weak, "floor": fl["clip"], "n": sum(lb not in done for lb in weak)} if weak else None


def chain_sentences(soft, who):
    """RULING 141 (3) / 138 (3): lineup_soft's flags in plain words, each naming its clip (clip ratings, then joins)."""
    ch = lambda lb: (who or {}).get(lb) or "its channel"
    return [f"{CLIP_PLACE.get(lb, 'A clip')} ({ch(lb)}): the checker rated how much it adds to the line-up's point "
            f"{x} of 5, needs {soft['floor']}." for lb, x in (soft.get("weak") or {}).items()] + \
        join_sentences(soft.get("soft_joins"), who)


def join_sentences(js, who):
    """RULING 141 (3): one plain sentence per unbridged flagged join."""
    ch = lambda lb: (who or {}).get(lb) or "its channel"
    return [f"Between {CLIP_PLACE.get(a, 'A clip').lower()} ({ch(a)}) and {CLIP_PLACE.get(b, 'A clip').lower()} "
            f"({ch(b)}): the checker could not follow the jump." for a, b in (j.split(" -> ") for j in js or [])]


def coherence_sentences(cs, chain, who):
    """RULING 141 (3): the coherence acceptance's flags; a clip the clips-alone verdict already flagged keeps that one
    sentence (one doubt, flagged once: review_flags_of gives each sentence once)."""
    ch = lambda lb: (who or {}).get(lb) or "its channel"
    first = dict(zip((chain or {}).get("weak") or {}, chain_sentences(dict(chain, soft_joins=[]), who))) if chain \
        else {}
    return [first.get(lb) or f"{CLIP_PLACE.get(lb, 'A clip')} ({ch(lb)}): with the narration, the checker rated how "
            f"much it supports the point {x} of 5, needs {cs['floor']}." for lb, x in (cs.get("weak") or {}).items()]


def best_kept(kept):
    """RULING 141 (3): the kept candidate to retry: the fewest flags, then the highest lowest clip rating."""
    return min(kept, key=lambda c: (c["n"], -c["low"]))


def last_clip_only(segs, med):
    """RULING 62 (12:00): whether a clips-alone failure is its LAST clip's alone: measured, the through-line stated,
    the hook passing its calibrated bar (ruling 115: hook_own of the line-up's own hook, as medley() judges it), every
    clip after it but the last >= COHERENCE_MIN, the last clip's under it, and no more than LY_MAX_BRIDGES flagged
    joins once the join into the last clip goes with it."""
    labs = labels(len(segs))
    cl = med.get("clips") or {}
    if not med.get("measured") or not _line_ok(med.get("through_line")) or labs[-1] not in cl or labs[0] not in cl:
        return False
    rest = [j for j in med.get("flagged") or [] if j != joins(labs)[-1]]
    own = hook_own(segs[0])                              # ruling 115: the hook passes by its calibrated bar
    floor = (med.get("floors") or STANDARD_LINEUP["clips_alone"])["clip"]   # ruling 116: the verdict's own bar
    return own is not None and own["passes"] and [lb for lb, x in cl.items() if lb != labs[0] and x < floor] \
        == [labs[-1]] and len(rest) <= LY_MAX_BRIDGES


def reorder(segs, bad_pairs, judged, repeat_ok=False):
    """RULING 63 (12:00): JOINS BEFORE SWAPS. The next ORDER of the same clips, the hook first, for a line-up whose
    ratings all pass but whose flagged joins exceed the one bridge L-y allows. A flagged join is about adjacency:
    `bad_pairs` holds every (from, to) moment pair a verdict in this build found unfollowable. Candidates: every
    permutation of the clips after the hook not judged yet (`judged`: moment-id tuples), with at most LY_MAX_BRIDGES
    known-unfollowable adjacent pairs, under every line-up rule (lineup_ok: the placement limits, the seconds, the
    render's STAND_ALONE in the new order). Best: the fewest such pairs, then the fewest clips moved. No step A is
    asked again (the same clips). -> the new line-up, or None."""
    h, clips = segs[0], list(segs[1:])
    best = None
    for perm in itertools.permutations(clips):
        new = [h, *perm]
        ids = tuple(m["moment_id"] for m in new)
        n_bad = sum((a, b) in bad_pairs for a, b in zip(ids, ids[1:]))
        if ids in judged or n_bad > LY_MAX_BRIDGES:
            continue
        key = (n_bad, sum(x is not y for x, y in zip(perm, clips)))
        if (best is None or key < best[0]) and lineup_ok(new, repeat_ok=repeat_ok)[0]:
            best = (key, new)
    return best[1] if best else None


def join_moments(angle, cleared, doomed=frozenset()):
    """RULING 117 (2): the moments an angle's join table is asked of -> their ids, the hook first: "the moments that
    can be in a line-up for an angle" (from `cleared`: step A from both vendors, the second pass, CUTTABLE; not
    doomed), at most JOIN_MOMENTS_MAX. lineup_ok's own rules bound the set: every clip is clip-eligible, and every
    segment has its own video (one channel per segment, and L-y 4's supply exception still needs a video per segment),
    so never a moment of the hook's own video. Order: the hook, its writer's other moments, then the rest of the pool by
    rank score, one moment of each channel not yet in the set first (the 16:54 replay: a rank-only fill spent the
    table on the hook's own video)."""
    h = angle["hook"]
    hv = cleared[h]["video_id"]

    def can(x):
        m = cleared[x]
        return x != h and x not in doomed and m["video_id"] != hv and \
            bool(((m.get("eligibility") or {}).get("clip") or {}).get("ok"))
    own = [x for x in angle["moments"] if x in cleared and can(x)]
    chans = {cleared[x]["channel_id"] for x in [h, *own]}
    first, then = [], []
    for x in sorted((x for x in cleared if can(x) and x not in own), key=lambda x: (-cleared[x].get("rank_score", 0), x)):
        (then if cleared[x]["channel_id"] in chans else first).append(x)
        chans.add(cleared[x]["channel_id"])
    return ([h] + own + first + then)[:JOIN_MOMENTS_MAX]


def read_stories(path):
    """RULING 118 (4): the receipts session's stories file (pipeline_pi_receipts, /home/ultron/pulse_intel; read only), in
    its writer's documented shape (stories.py): {"generated_at", ..., "models", "stories": [{"story_id", "headline",
    "channels", "n_claims", "moments": [{"moment_id", "video_id", "channel_name", "published_at", "claims"}]}]}.
    -> (stories, record): each story {"story_id", "headline", "moment_ids"}, in the file's order (the most claims
    first). No path, no file, or a file out of that shape: no stories (the build goes on as before) and the record says
    why. Its age is recorded, not judged: only the moments this build's own pool still holds can be used."""
    rec = {"path": path, "read": False}
    if not path:
        return [], dict(rec, why="no stories file named")
    try:
        with open(path) as f:
            d = json.load(f)
    except FileNotFoundError:
        return [], dict(rec, why="no file")
    except (OSError, ValueError) as e:
        return [], dict(rec, why=f"unreadable ({type(e).__name__})")
    st = d.get("stories") if isinstance(d, dict) else None
    if not isinstance(st, list):
        return [], dict(rec, why="no 'stories' list")
    out = []
    for i, s in enumerate(st):
        ms = s.get("moments") if isinstance(s, dict) else None
        if not (isinstance(ms, list) and isinstance(s.get("story_id"), str) and s["story_id"] and
                isinstance(s.get("headline"), str) and s["headline"].strip() and
                all(isinstance(m, dict) and isinstance(m.get("moment_id"), str) for m in ms)):
            return [], dict(rec, why=f"story {i + 1} is out of the file's shape")
        out.append({"story_id": s["story_id"], "headline": " ".join(s["headline"].split()),
                    "moment_ids": list(dict.fromkeys(m["moment_id"] for m in ms))})
    return out, dict(rec, read=True, generated_at=d.get("generated_at"), prompt_version=d.get("prompt_version"),
                     models=d.get("models"), stories=len(out))


def in_pool_ids(stories, pool, aliases=None):
    """RULING 118 (4), the ids: the stories file names each moment by the LEDGER's id (the receipts session reads the
    ledger), and this build's moments carry that id as mined.ledger_moment_id (ledger_build: each moment gets its own
    id; a trimmed variant keeps its parent's ledger id). A ledger row the ledger build dropped as the same speech as
    another (ledger_build's duplicates_of: its id -> the kept row's id, `aliases`) stands for the kept one. -> the
    stories with moment_ids in this build's own ids (every match, in the file's order, each once) and the file's own
    ids kept as ledger_ids. Builds 41-57 matched nothing: they compared the two kinds of id directly."""
    idx = {}
    for mid, m in pool.items():
        lid = (m.get("mined") or {}).get("ledger_moment_id")
        if lid:
            idx.setdefault(lid, []).append(mid)
    out = []
    for s in stories:
        ids = []
        for lid in s["moment_ids"]:
            for mid in idx.get(lid) or idx.get((aliases or {}).get(lid)) or []:
                if mid not in ids:
                    ids.append(mid)
        out.append(dict(s, moment_ids=ids, ledger_ids=list(s["moment_ids"])))
    return out


def story_angles(stories, cleared, hooks, k=MAX_ANGLES):
    """RULING 118 (4), STORY-FIRST LINE-UPS: angles built INSIDE ONE STORY (its hook and every clip from the same story),
    tried ahead of the angle writer's; every gate unchanged. For each story in the file's order, the best of `hooks`
    (the build's passing hooks, best first) among the story's cleared moments; the angle's moments are that hook, then
    the story's other cleared moments, one of each channel not yet in first, then by rank score (at most 8); its
    sentence is the story's headline. It must hold the angle contract (check_angles: 3-8 distinct moments from >= 3
    channels, the hook one of them and a passing hook) or the story gives no angle. At most k angles.
    -> (angles, record): each angle {"angle", "moments", "hook", "story": story_id}; the record, one row a story."""
    hook_ids = [m["moment_id"] for m in hooks]
    angles, rec = [], []
    for s in stories:
        ids = [x for x in s["moment_ids"] if x in cleared]
        row = {"story_id": s["story_id"], "cleared": len(ids),
               "channels": len({cleared[x]["channel_id"] for x in ids})}
        rec.append(row)
        if len(angles) >= k:
            row["why"] = f"{k} story angle(s) already"
            continue
        h = next((x for x in hook_ids if x in ids), None)
        if h is None:
            row["why"] = "no passing hook among its cleared moments"
            continue
        chans, first, then = {cleared[h]["channel_id"]}, [], []
        for x in sorted((x for x in ids if x != h), key=lambda x: (-cleared[x].get("rank_score", 0), x)):
            (then if cleared[x]["channel_id"] in chans else first).append(x)
            chans.add(cleared[x]["channel_id"])
        ms = ([h] + first + then)[:8]
        a = {"angle": s["headline"], "moments": ms, "hook": h, "support": {x: s["story_id"] for x in ms}}
        try:
            check_angles({"angles": [a]}, cleared, 1, hooks=set(hook_ids))
        except ValueError as e:
            row["why"] = f"not an angle: {e}"
            continue
        angles.append({"angle": a["angle"], "moments": ms, "hook": h, "story": s["story_id"]})
        row.update(angle=len(angles), hook=h, moments=ms)
    return angles, rec


def story_pool(angle, cleared, by_story):
    """RULING 118 (4): the pool a line-up for `angle` takes moments from beyond its own (its join table, the fill, every swap):
    a story's angle ONLY its story's cleared moments (`by_story`: story id -> moment ids; a story it does not hold gives
    none); any other angle the whole cleared pool, as before."""
    if angle.get("story") is None:
        return cleared
    return {x: cleared[x] for x in by_story.get(angle["story"]) or () if x in cleared}


def story_writers(router, models):
    """Law L-x for the story angles: the stories file's grouping models chose each story's moments (one of them wrote its
    headline), so the back-ends of the router that run those models give their vendors and families to the writers'
    sets the verdicts avoid. A model no back-end runs can judge nothing here. -> (vendors, families)."""
    ms = {m for m in ((models or {}).get("group") or []) if isinstance(m, str)} if isinstance(models, dict) else set()
    bs = [b for b in router.backends.values() if getattr(b, "model", None) in ms]
    return {b.vendor for b in bs}, {b.family for b in bs}


def angle_source(angle, reply):
    """The package's record of who made its angle: the angle writer's back-end, or for a story angle (ruling 118 (4))
    the story of the receipts session's stories file it was built inside."""
    return f"story {angle['story']} (the stories file)" if angle.get("story") else reply.backend


def join_table(router, ms, ctx, writer_vendor, writer_family=None, cache=None, seed=7):
    """RULING 117 (2): the JOIN TABLE. The clips-alone verdict's own join question (JOIN_QUESTION) asked ONCE per ordered
    pair of `ms` (the angle's hook first, then its other moments; at most JOIN_MOMENTS_MAX; the hook is never B), one
    pair an item, JOIN_PAIRS_PER_CALL pairs a call, on coherence_verdict's "joins" list (Grok, the calibrated rater),
    never the writers' vendor or family. Cached (`cache`, shared by every build) by the two texts and JOINS_VERSION;
    only a back-end on today's joins list answers from it. A reply out of contract moves on (providers.call_parsed).
    -> ({(a id, b id): {"followable", "why", "backend", "cached"}}, the first error or None). A pair no call answered has
    no entry: the search counts it as flagged (law L-m)."""
    import providers as P
    ms = list(ms)[:JOIN_MOMENTS_MAX]
    if len(ms) < 2:
        return {}, None
    wv, wf = P._as_set(writer_vendor), P._as_set(writer_family)
    off = lambda name: (lambda b: b is not None and b.vendor not in wv and b.family not in wf)(router.backends.get(name))
    try:
        listed = set(router.chain("coherence_verdict", "joins"))
    except AttributeError:                       # a stand-in router without chain(): any back-end off the writers
        listed = None
    except P.ProviderError:                      # no joins list: no cached join answers (fail closed)
        listed = set()
    key = lambda a, b: f"{text_sha(a['text'])}:{text_sha(b['text'])}:{JOINS_VERSION}"
    cdb, out, todo = _load_cache(cache), {}, []
    for a in ms:
        for b in ms[1:]:
            if a is b:
                continue
            rec = next((x for name, x in sorted((cdb.get(key(a, b)) or {}).items())
                        if isinstance(x, dict) and off(name) and x.get("backend") == name and
                        (listed is None or name in listed) and type(x.get("followable")) is bool), None)
            if rec is not None:
                out[(a["moment_id"], b["moment_id"])] = dict(rec, cached=True)
            else:
                todo.append((a, b))
    new, err = {}, None
    for i in range(0, len(todo), JOIN_PAIRS_PER_CALL):
        chunk = todo[i:i + JOIN_PAIRS_PER_CALL]
        involved = list(dict.fromkeys(m["moment_id"] for ab in chunk for m in ab))
        cid = {mid: f"c{k + 1}" for k, mid in enumerate(involved)}
        by = {m["moment_id"]: m for ab in chunk for m in ab}
        clips = "\n".join(f'CLIP id="{cid[mid]}" (on screen: {CI._q(_name(by[mid], ctx), 80)}): '
                          f'"{CI._q(by[mid]["text"], 900)}"' for mid in involved)
        pids = {f"p{k + 1}": ab for k, ab in enumerate(chunk)}
        pairs = "\n".join(f'PAIR id="{p}": {cid[a["moment_id"]]} -> {cid[b["moment_id"]]}' for p, (a, b) in pids.items())
        keys = ", ".join(f'"{p}": {{"followable": true, "why": "..."}}' for p in pids)

        def parse(text, want=frozenset(pids)):
            v = json.loads(text.strip())
            h = v["pairs"] if isinstance(v, dict) and set(v) == {"pairs"} else None
            if not isinstance(h, dict) or set(h) != set(want) or any(
                    not isinstance(x, dict) or set(x) != {"followable", "why"} or type(x["followable"]) is not bool
                    or not isinstance(x["why"], str) for x in h.values()):
                raise ValueError("join table out of contract")
            return h
        try:
            r, h = P.call_parsed(router, "coherence_verdict", JOINS_PROMPT.format(clips=clips, pairs=pairs, keys=keys),
                                 parse, 400 + 60 * len(chunk), seed, avoid_vendor=writer_vendor,
                                 avoid_family=writer_family, kind="joins")
        except (P.ProviderError, P.SpendLimit, ValueError, TypeError, KeyError) as e:   # these pairs have no entry
            err = err or f"{type(e).__name__}: {str(e)[:200]}"
            continue
        for p, (a, b) in pids.items():
            rec = {"followable": h[p]["followable"], "why": h[p]["why"][:200], "backend": r.backend}
            out[(a["moment_id"], b["moment_id"])] = dict(rec, cached=False)
            new[key(a, b)] = {r.backend: rec}
    _cache_put(cache, new)
    return out, err


def search_lineups(angle, by_id, table, dropped=frozenset(), judged=(), bad_pairs=frozenset(), ratings=None,
                   floor=None, repeat_ok=False):
    """RULING 117 (2): the line-ups of `angle` chosen BY SEARCH over the join table, no model call. Hook first (the
    angle's own, ruling 59 c), then 2-4 of its other moments (not dropped; at most JOIN_MOMENTS_MAX in all) in EVERY
    order, under every line-up rule as now (lineup_ok: can open, clip-eligible, one per channel or the supply exception,
    price predictions, a short clip only last, the seconds, the render's STAND_ALONE), not judged yet, and at most
    LY_MAX_BRIDGES flagged joins: a join is flagged when the table finds it unfollowable, when the table has no answer
    for it, or when a verdict of this build flagged it (bad_pairs). Best first: the fewest flagged joins, then the
    highest clip ratings (`ratings`: each clip's clips-alone rating in this angle's verdicts so far; a clip not rated
    yet counts at `floor`): the lowest, then the mean; then the writer's play order kept. -> [segs, ...]."""
    h = by_id.get(angle["hook"])
    if h is None or angle["hook"] in dropped:
        return []
    ratings, floor = ratings or {}, COHERENCE_MIN if floor is None else floor
    pos = {m: i for i, m in enumerate(angle["moments"])}
    others = [by_id[m] for m in angle["moments"] if m != angle["hook"] and m in by_id and m not in dropped]
    others = others[:JOIN_MOMENTS_MAX - 1]
    flagged = lambda a, b: (a, b) in bad_pairs or (table.get((a, b)) or {}).get("followable") is not True
    cands = []
    for n in range(LY_CLIPS[0], LY_CLIPS[1] + 1):
        for perm in itertools.permutations(others, n):
            segs = [h, *perm]
            ids = tuple(m["moment_id"] for m in segs)
            if ids in judged:
                continue
            nf = sum(flagged(a, b) for a, b in zip(ids, ids[1:]))
            if nf > LY_MAX_BRIDGES or not lineup_ok(segs, repeat_ok=repeat_ok)[0]:
                continue
            rs = [ratings.get(m["moment_id"], floor) for m in perm]
            moves = sum(abs(pos.get(m["moment_id"], 99) - k) for k, m in enumerate(perm, 1))
            cands.append(((nf, -min(rs), -sum(rs) / len(rs), moves), segs))
    cands.sort(key=lambda x: x[0])
    return [s for _, s in cands]


def allot(angles, per):
    """RULING 64 (12:00): at most `per` angles per hook, in the writer's order (the excess is dropped, recorded)."""
    seen, out = {}, []
    for a in angles:
        seen[a["hook"]] = seen.get(a["hook"], 0) + 1
        if seen[a["hook"]] <= per:
            out.append(a)
    return out


class NoBridgeFits(ValueError):
    """These clips leave no takeaway length (and, for a flagged join, no bridge length) that lands 60-70 s."""


def write_takeaway(router, angle, segs, ctx, a_by, join=None, extra="", seed=7, avoid_vendor=None, other=(),
                   avoid_model=None):
    """L-y: ONE takeaway (host commentary, class D), ONE title, ONE caption, and a bridge ONLY at `join` (k, why), the
    one join the clips-alone verdict flagged (L-y 2): the writer gives it with its reason, or null when it judges a
    viewer can follow the jump. The takeaway's word budget lands the factory's estimate (takeaway_budget()) with the
    other VO lines' texts `other` (a bridge already written; when a bridge is asked for and none is written yet, the
    budget and the bridge limit come from bridge_budget(): any bridge the writer may write lands). Raises NoBridgeFits,
    before any model call, when no length lands 60-70 s. -> (reply, fields) with fields["bridge_after"] = k when a
    bridge is given."""
    from select_by_id import UNTRUSTED
    from story_semantics import quote_data
    content = sum(m["duration_s"] for m in segs)
    budget, n_bridge = takeaway_budget(content, other), LY_BRIDGE_WORDS
    if join is not None and not other:                # until the bridge is written, a budget that holds for ANY bridge
        bb = bridge_budget(content)                     # of 3..n words (audit 2030 C1 glm; C2 qwen, grok; C3 glm, qwen)
        if bb is None:
            raise NoBridgeFits(f"no bridge of {LY_BRIDGE_MIN_WORDS}-{LY_BRIDGE_WORDS} words and takeaway land 60-70 s "
                               f"with {content:.1f} s of clips")
        n_bridge, budget = bb
    if budget is None:
        raise NoBridgeFits(f"no takeaway length lands 60-70 s with {content:.1f} s of clips and the lines {list(other)}")
    labs = labels(len(segs))
    ask, shape = "", "null"
    if join is not None:
        k, why = join
        ask = BRIDGE_ASK.format(a=labs[k].upper().replace("_", " "), b=labs[k + 1].upper().replace("_", " "),
                                why=" ".join(quote_data(why, 300).replace('"', "'").split()), n=n_bridge)
        shape = '{"text": "...", "cites": ["id"], "why": "..."} or null'
    angle_text = " ".join(quote_data(angle["angle"], 300).replace('"', "'").split())     # M9: escaped, one line
    prompt = WRITE_LY.format(angle=angle_text, note=UNTRUSTED.replace("<sentences>", "the quotes"),
                             lineup=_lineup_block(segs, ctx, a_by), bridge=ask, lo=budget[0], hi=budget[1],
                             extra=(extra + "\n") if extra else "", bridge_shape=shape, style=HS.PROMPT_RULES,
                             said=TAKEAWAY_SAID)
    r = router.call("angle_write", prompt, 3000, seed, avoid_vendor=avoid_vendor, deadline_s=WRITER_DEADLINE_S,
                    kind=CLOSING_KIND, **({"avoid_model": set(avoid_model)} if avoid_model else {}))   # RULING 162 (2):
    try:                                                 # ITEM 2: the in-house writers only, no paid rescue (a model
        obj = json.loads(r.text.strip())                 # that already wrote this line-up's closing line: not again)
        ids = [m["moment_id"] for m in segs]
        keys = {"takeaway", "bridge", "title", "caption"}
        if not isinstance(obj, dict) or set(obj) != keys:
            raise ValueError(f"keys must be exactly {sorted(keys)}")
        lines = [("takeaway", obj["takeaway"], {"text", "cites"}), ("title", obj["title"], {"text", "cites"}),
                 ("caption", obj["caption"], {"text", "cites"})]
        if obj["bridge"] is not None:
            if join is None:
                raise ValueError("no join needs a bridge: 'bridge' must be null (L-y 1)")
            lines.append(("bridge", obj["bridge"], {"text", "cites", "why"}))
        for slot, ln, want in lines:
            if not isinstance(ln, dict) or set(ln) != want or not isinstance(ln["text"], str) or \
                    not ln["text"].strip() or not isinstance(ln["cites"], list) or \
                    any(not isinstance(c, str) or c not in ids for c in ln["cites"]) or \
                    ("why" in want and (not isinstance(ln["why"], str) or not ln["why"].strip())):
                raise ValueError(f"{slot}: needs text and cites from the line-up's ids" +
                                 (" and a reason" if "why" in want else ""))
        if len(obj["title"]["text"]) > 70 or len(obj["caption"]["text"]) > 220:
            raise ValueError("title <= 70 characters, caption <= 220")
    except (ValueError, TypeError):
        router.reject(r)
        raise
    return r, dict(obj, bridge_after=join[0] if join is not None and obj["bridge"] is not None else None,
                   type="moments", angle=angle["angle"], style="medley", takeaway_budget=list(budget))


WRITE_LINE = """You are PBX MAX, the host of a 60-second Bitcoin video made of other channels' own words.
THE ANGLE (the point this video makes): "{angle}"
The clips play BACK TO BACK as a medley, with no narration between them (verbatim, in play order; the channels were not
in one conversation and never answer each other):

{note}
{lineup}

The video's other lines are written and checked, and they stay exactly as they are:
{kept}
Your {slot} was refused: {refused}
Write ONE new {slot} ({limit}) that carries the angle. It may say only what these clips themselves say (cite their
ids) or your own commentary, which states no fact; never a claim the clips do not make. A line that names a show
cites the clips it comes from.
{style}
Return ONLY this JSON object: {{"{slot}": {{"text": "...", "cites": []}}}}"""   # RULING 65: one line, alone
LINE_WHY = {"AGAIN": "your first rewrite of it was refused too",   # 17:20: a title's second write is told
            "VERDICT_NO": "the fact check found that the clips do not say it",
            "VERDICT_UNCERTAIN": "the fact check could not find it in the clips",
            "STYLE": "it breaks the house style"}
LINE_LIMIT = {"caption": "at most 220 characters", "title": "at most 70 characters"}
LINE_CHARS = {"caption": 220, "title": 70, "takeaway": 240}
LINE_ONLY_WRITES = 3                  # RULING 156 (1) (21:34 ET Nov 23): up to 4 writes a line per angle (the write and
#   3 of the line alone, each told its refusal and the words; the other model after a failure); RULING 66 amended had 2
TAKEAWAY_LIMIT = ("ONE sentence of {lo}-{hi} words in your own voice that gives the viewer something the clips do not "
                  "say outright but fully support (the implication, the pattern across the clips, or what to watch "
                  "next, said as a statement); it states no fact, number, name or quote the clips do not carry, never "
                  "names a channel, a show or a speaker, never lists or recaps what was shown, no speaker's view, no "
                  "advice and no accusation, and no viewer could take it for a speaker's words")   # RULING 162 (2)
CLOSING_KIND = "closing"   # ITEM 2 (amendment B, 09:35 ET Nov 24, replacing 162 (2)'s paid-first chain): "An in-house
#   model writes, a different family judges, no paid rescue, no retry loop": the writer role's own list
#   "angle_write:closing" (proof_ly.chains: proof_ly.WRITERS' Heimdall families only); the role stays the writer role
#   (its recordings, L-x); its judges are never a stand-in (providers.LX_SOFT_NEVER_KINDS)
TAKEAWAY_WHY = dict(VO_FIX, **LINE_WHY, COMMENTARY="as host commentary it must state no fact, no speaker's view, no "
                    "advice or prediction and no accusation, and must not sound like a speaker",
                    COHERENCE="a blind viewer did not find its point supported by the clips",
                    LISTING="it names a channel or lists what was sourced (the sign-off credits the channels): give "
                            "the viewer the implication, the pattern or what to watch next instead",   # RULING 162 (2)
                    ONE_SENTENCE="the closing line is ONE sentence",
                    RUNTIME="with it the video does not land 60-70 s",
                    VALUE="it did not earn its place (ruling 91): a viewer must miss it if it were cut, so it must say "
                          "something the clips do not already say, never restate, summarise or cheer them")


def write_line(router, angle, segs, ctx, a_by, slot, fields, refused, seed=7, avoid_vendor=None, avoid_model=None,
               limit=None):
    """RULING 65: ONE more write for one line alone ("caption" or "title"): the angle, the line-up, the other lines kept
    as gated, and the refused sentence(s) with why. A new prompt (WRITE_LINE), so a recorded reply is never replayed
    into it. -> (reply, {"text", "cites"}); a reply out of contract raises (and is rejected).
    RULING 66 amended (17:02): the takeaway alone too. Each refused entry carries the refused sentence ("text") and why
    (its rule in plain words, and the gate's detail); the bridge is among the kept lines; `limit` gives its words;
    avoid_model puts the second attempt on the other writer model. Ruling 65's prompts are unchanged byte for byte."""
    from select_by_id import UNTRUSTED
    from story_semantics import quote_data
    q = lambda t, n: " ".join(quote_data(t, n).replace('"', "'").split())
    kept = "\n".join(f'{s.upper()}: "{q(fields[s]["text"], 300)}"' for s in ("takeaway", "title", "caption")
                     if s != slot and fields.get(s))
    if slot == "takeaway":                               # ruling 66 amended: the sentences it may not repeat
        if (fields.get("bridge") or {}).get("text"):
            kept += f'\nBRIDGE (spoken between two clips): "{q(fields["bridge"]["text"], 300)}"'
        why = "; ".join(f'"{q(v.get("text") or "", 300)}" ({TAKEAWAY_WHY.get(v.get("rule"), v.get("rule"))}: '
                        f'{q(v.get("detail") or "", 240)})' for v in refused) + ". " + TAKEAWAY_SAID
    else:
        why = "; ".join(f'"{q(v.get("detail") or "", 200)}" ({LINE_WHY.get(v.get("rule"), v.get("rule"))})'
                        for v in refused)
    prompt = WRITE_LINE.format(angle=q(angle["angle"], 300), note=UNTRUSTED.replace("<sentences>", "the quotes"),
                               lineup=_lineup_block(segs, ctx, a_by), kept=kept, slot=slot, refused=why,
                               limit=limit or LINE_LIMIT[slot], style=HS.PROMPT_RULES)
    r = router.call("angle_write", prompt, 1500, seed, avoid_vendor=avoid_vendor, deadline_s=WRITER_DEADLINE_S,
                    **({"kind": CLOSING_KIND} if slot == "takeaway" else {}),          # RULING 162 (2)
                    **({"avoid_model": set(avoid_model)} if avoid_model else {}))
    try:
        obj = json.loads(r.text.strip())
        ids = [m["moment_id"] for m in segs]
        ln = obj.get(slot) if isinstance(obj, dict) and set(obj) == {slot} else None
        if not isinstance(ln, dict) or set(ln) != {"text", "cites"} or not isinstance(ln["text"], str) or \
                not ln["text"].strip() or not isinstance(ln["cites"], list) or \
                any(not isinstance(c, str) or c not in ids for c in ln["cites"]) or \
                len(ln["text"]) > LINE_CHARS[slot]:
            raise ValueError(f"exactly {{'{slot}': {{'text', 'cites'}}}}, cites from the line-up's ids, "
                             f"at most {LINE_CHARS[slot]} characters")
    except (ValueError, TypeError, AttributeError) as e:
        router.reject(r)
        e.backend = r.backend                            # audit 1735 C1: the next attempt avoids this model too
        raise
    return r, ln


TAKEAWAY_VALUE_PROMPT = """You judge ONE line a host would speak at the END of a short video. The clips below play
first, back to back, alone and in full, in this order; then the host's line; then a sign-off credits the channels.
{note}
{clips}
LINE: "{line}"
Answer each question "yes" or "no". Anything you cannot answer with a clear yes is "no".
- "adds": does the line say something the clips do not already say?
- "no_restate": does the line avoid restating, summarising or cheering the clips?
- "missed": would a viewer miss the line if it were cut?
- "short": is the line {cap} words or fewer?
Return ONLY this JSON object: {{"adds": "yes" | "no", "no_restate": "yes" | "no", "missed": "yes" | "no", "short":
"yes" | "no", "why": "<one sentence>"}}"""


def takeaway_value(router, segs, ctx, line, writers_v, writers_f, seed=7):
    """RULING 91, its MEDLEY half ('22:53' Nov 13: "The same value verdict also applies to a MEDLEY's takeaway going
    forward"): ONE blind value verdict on a written takeaway, in the spotlight's contract (spotlight.parse_value and
    VALUE_KEYS: four questions, each a clear "yes" or it is "no") over the medley's clips in play order, off every
    writer's vendor and family (role coherence_verdict, the call the spotlight's closing line gets). ok only when all
    four answers are "yes" AND the line counts at most LY_TAKEAWAY_MAX_WORDS words in code (house_style.words: house
    style's cap, ruling 6; R4's 30 stays the factory's bound). The seed is fixed, so one text over the same clips has
    one verdict (a recorded reply is served again, never re-asked). An unavailable or out-of-contract answer is no
    verdict: measured False, ok False ("anything short of a clear yes means no line"); an out-of-contract reply is
    rejected, so it is never served again. -> the record the "takeaway_value" row reads; "text" is the judged line
    (the render binds the row to the takeaway it plays)."""
    import providers as Pr
    import spotlight as SPOT                           # its contract; imported here (spotlight imports this module)
    from select_by_id import UNTRUSTED
    from story_semantics import quote_data
    q = lambda t, n: quote_data(t, n).replace('"', "'")
    clips = "\n".join(f'CLIP {i + 1} (on {q(_name(m, ctx), 80)}): "{q(m["text"], 900)}"' for i, m in enumerate(segs))
    prompt = TAKEAWAY_VALUE_PROMPT.format(note=UNTRUSTED.replace("<sentences>", "the quotes"), clips=clips,
                                          line=q(line, 300), cap=LY_TAKEAWAY_MAX_WORDS)
    base = {"text": line, "words": HS.words(line), "cap": LY_TAKEAWAY_MAX_WORDS}
    r = None
    try:
        r = router.call("coherence_verdict", prompt, 400, seed, avoid_vendor=writers_v, avoid_family=writers_f,
                        kind="value")                  # ITEM 2: a judge from another family, never a stand-in
        v = SPOT.parse_value(r.text)
    except Exception as e:                             # noqa: BLE001  no verdict: no line (ruling 91, law L-m)
        if r is not None and not isinstance(e, (Pr.ProviderError, Pr.SpendLimit)) and hasattr(router, "reject"):
            router.reject(r)
        return dict(base, measured=False, ok=False, why=f"{type(e).__name__}: {str(e)[:200]}",
                    backend=getattr(r, "backend", None), replayed=False)
    return dict(base, **v, measured=True, backend=r.backend, replayed=bool(getattr(r, "replayed", False)),
                **({"lx_soft": r.lx_soft} if getattr(r, "lx_soft", None) else {}),
                ok=all(v[k] == "yes" for k in SPOT.VALUE_KEYS) and base["words"] <= LY_TAKEAWAY_MAX_WORDS)


def lone_slot(violations):
    """RULING 65: "caption" or "title" when EVERY violation is on that one line (the takeaway and the other line pass),
    else None."""
    slots = {v.get("slot") for v in violations}
    return next(iter(slots)) if len(slots) == 1 and slots <= {"caption", "title"} else None


def _words_in(words, text):
    """A verbatim run (>= 2 canonical tokens) of `words` in `text` (as context_integrity.raising_words_ok matches)."""
    import canon
    if not isinstance(words, str) or not isinstance(text, str):
        return False
    wt, tt = canon.canon_tokens(words), canon.canon_tokens(text)
    return len(wt) >= 2 and any(tt[i:i + len(wt)] == wt for i in range(len(tt) - len(wt) + 1))


def takeaway_refusal(fields, violations, cx=None):
    """RULING 66 amended (17:02): one write's failures that are the TAKEAWAY's own -> (entries, alone). An entry
    {"text": the refused takeaway, "rule", "detail"} is a violation on its slot; RUNTIME or R4 on the whole video ("-"),
    which with the other lines kept only the takeaway's length moves; or a context failure the video's words caused
    (STRONGER: step C's raising_words; NOT_ENTAILED: its added_by) when those words are a run of the takeaway and of no
    other line. alone: every failure of the write is such an entry (none on another line, none a clip's own, none that
    no line's words caused), so the takeaway alone may be written again."""
    t = ((fields or {}).get("takeaway") or {}).get("text") or ""
    others = [((fields or {}).get(s) or {}).get("text") or "" for s in ("title", "caption", "bridge")]
    cseg = (cx or {}).get("segments") or {}
    entries, alone = [], bool(violations) and bool(t.strip())
    for v in violations or []:
        rule, detail = v.get("rule"), str(v.get("detail") or "")
        own = v.get("slot") == "takeaway" or (v.get("slot") == "-" and rule in ("RUNTIME", "R4"))
        if not own and v.get("segment") in cseg and (
                (rule == "STRONGER" and detail.startswith("stronger certainty: the video's words")) or
                (rule == "NOT_ENTAILED" and detail.startswith("the video's words"))):
            c = (cseg[v["segment"]] or {}).get("C") or {}
            w = c.get("raising_words") if rule == "STRONGER" else c.get("added_by")
            own = _words_in(w, t) and not any(_words_in(w, o) for o in others)
        if own:
            entries.append({"text": t, "rule": rule, "detail": detail[:300]})
        else:
            alone = False
    return entries, alone


def takeaway_alone_gates(router, pk, fid, sources, a_by, levels, now, writers_v, writers_f):
    """RULING 66 amended (17:02): the paid gates of a package whose takeaway alone was written again, the other lines
    kept as gated (their verdicts in `fid`, the write they came from): the blind fidelity verdict on the takeaway ALONE,
    merged (merge_fid), and context integrity on the package as it will be sealed. -> (fid, cx)."""
    man = {"channels": [sg["channel"] for sg in pk["segments"]], "date": now.strftime("%Y-%m-%d") if now else None}
    ln = [{k: x[k] for k in ("slot", "text", "cites")} for x in pk["lines"] if x["slot"] == "takeaway"]
    one = VF.check(router, fidelity_segments(pk, a_by), ln, writers_v, 7, man, levels, writers_f, kind="closing")
    a_use = {sg["label"]: a_by[sg["moment_id"]] for sg in pk["segments"]}
    cx = CI.check_contexts(router, pk, CI.contexts_from_sources(pk, sources, now), writers_v, 7, a_use, writers_f, True)
    return merge_fid(fid, "takeaway", one), cx


def fixed_caption(fields, segs, ctx):
    """RULING 65 (b): the caption that states no fact, written by code: the gated title in lowercase, a line break, then
    the channel names in play order separated by ' / ', lowercase too (PBX's house style: a caption is all lowercase,
    names too). It names every show, so it cites every clip."""
    return {"text": fields["title"]["text"].strip().lower() + "\n" + " / ".join(_name(m, ctx).lower() for m in segs),
            "cites": [m["moment_id"] for m in segs]}


def merge_fid(fid, slot, one):
    """RULING 65: the fidelity record after ONE line was replaced alone. The other lines keep their results as gated in
    `fid` (whose only violations were on `slot`); the line's own come from `one` (its check, run on that line alone).
    measured / replayed hold for both runs; the back-end names both."""
    keep = lambda vs: [v for v in vs or [] if v.get("slot") != slot]
    d0, d1 = fid["deterministic"], one["deterministic"]
    det = dict(d0, violations=keep(d0["violations"]) + list(d1["violations"]))
    det["ok"] = not det["violations"]
    v0, v1 = fid.get("verdict") or {}, one.get("verdict") or {}
    ver = dict(v0, violations=keep(v0.get("violations")) + list(v1.get("violations") or []),
               claims=list(v0.get("claims") or []) + list(v1.get("claims") or []),
               classes=dict(v0.get("classes") or {}, **{slot: (v1.get("classes") or {}).get(slot)}))
    measured = bool(fid.get("measured")) and bool(one.get("measured"))
    ver["ok"] = measured and not ver["violations"]
    return dict(fid, deterministic=det, verdict=ver, violations=det["violations"] + ver["violations"],
                ok=det["ok"] and ver["ok"], measured=measured, replayed=bool(fid.get("replayed") or one.get("replayed")),
                backend=f"{fid.get('backend')}; the {slot} alone: {one.get('backend')} (ruling 65)")


def fixed_caption_gates(router, pk, fields, fid, segs, by_id, ctx, a_by, sources, levels, writers_v, writers_f, why):
    """RULING 65 (b): the package with the FIXED caption (fixed_caption: code-written, no model, so no model verdict;
    caption_fallback: true). Its deterministic fidelity layer and the house style (cheap_checks) and context integrity
    on the package as it will be sealed still run; the other lines keep their verdicts in `fid` (merge_fid). One code
    path for ruling 65's caption and, since the orchestrator's 07:30 ruling (C), for a caption that alone fails its gates
    on a no-voice path. -> (pk, fid, cx, (cheap, det, dup, rt_ok, r4_res), the fixed line)."""
    line = fixed_caption(fields, segs, ctx)
    pk3 = assemble_medley([m["moment_id"] for m in segs], by_id, dict(fields, caption=line), ctx,
                          f"{pk.get('vo_kind')}; {why}")
    pk3["medley"] = pk.get("medley")
    pk3["caption_fallback"] = True
    cheap3 = cheap_checks(pk3, a_by, levels, ctx.now)
    man = {"channels": [sg["channel"] for sg in pk3["segments"]], "date": ctx.now.strftime("%Y-%m-%d")}
    ln = [{k: x[k] for k in ("slot", "text", "cites")} for x in pk3["lines"] if x["slot"] == "caption"]
    one = {"deterministic": VF.check_deterministic(fidelity_segments(pk3, a_by), ln, man, levels),
           "verdict": {"ok": True, "violations": [], "claims": [], "classes": {"caption": ["the fixed line: no fact"]}},
           "measured": True, "replayed": False, "backend": "code, no model: the fixed caption (ruling 65 b)"}
    fid3 = merge_fid(fid, "caption", one)
    cx3 = CI.check_contexts(router, pk3, CI.contexts_from_sources(pk3, sources, ctx.now), writers_v, 7,
                            {sg["label"]: a_by[sg["moment_id"]] for sg in pk3["segments"]}, writers_f, True)
    return pk3, fid3, cx3, cheap3, line


def rewrite_alone(router, slot, pk, fields, fid, refused, angle, segs, by_id, ctx, a_by, sources, levels, writers_v,
                  writers_f, avoid_vendor=None, seed=7):
    """RULING 65 (12:52): only `slot` ("caption" or "title") failed (`refused`: its violations); the takeaway and the
    other line are kept as gated. ONE more write for that line alone (write_line), gated alone: the cheap checks on the
    package with it (the deterministic fidelity layer and the house style), the blind fidelity verdict on that line
    alone, and context integrity again on the package as it will be sealed (L-t: every audience text gated; L-j: the
    gates on the bytes sent). If the caption's write fails any of it, the caption is the FIXED line (fixed_caption;
    caption_fallback: true): code-written, no model, so no model verdict; its deterministic layer, the house style and
    context integrity still run. A title that fails again is held (no fixed title without a ruling).
    -> (pk, fid, cx, (cheap, det, dup, rt_ok, r4_res), record)."""
    segs_v = fidelity_segments(pk, a_by)
    man = {"channels": [sg["channel"] for sg in pk["segments"]], "date": ctx.now.strftime("%Y-%m-%d")}
    a_use = lambda p: {sg["label"]: a_by[sg["moment_id"]] for sg in p["segments"]}
    order = [m["moment_id"] for m in segs]
    rec = {"slot": slot, "refused": [{k: v.get(k) for k in ("rule", "detail")} for v in refused]}

    def build_pk(line, why):
        p = assemble_medley(order, by_id, dict(fields, **{slot: line}), ctx, f"{pk.get('vo_kind')}; {why}")
        p["medley"] = pk.get("medley")
        return p
    told, by = list(refused), None                      # 17:20: a title's second write, on the other writer model
    for k in range(LINE_ONLY_WRITES if slot == "title" else 1):
        r, line = None, None
        try:
            r, line = write_line(router, angle, segs, ctx, a_by, slot, fields, told, seed=seed,
                                 avoid_vendor=avoid_vendor, avoid_model={by} if by else None)
            rec.update(written=line["text"], writer=r.backend)
            writers_v.add(r.vendor)                      # L-x: the line's verdict never comes from its writer
            writers_f.add(r.family)
            pk2 = build_pk(line, f"the {slot} rewritten alone (ruling 65 a)")
            cheap2 = cheap_checks(pk2, a_by, levels, ctx.now)
            if cheap2[0]:
                raise ValueError("cheap gates: " + "; ".join(f"{v['rule']}: {v['detail']}" for v in cheap2[0])[:300])
            ln = [{k_: x[k_] for k_ in ("slot", "text", "cites")} for x in pk2["lines"] if x["slot"] == slot]
            one = VF.check(router, fidelity_segments(pk2, a_by), ln, writers_v, 7, man, levels, writers_f,
                           kind="closing" if any(x["slot"] == "takeaway" for x in ln) else None)   # ITEM 2
            rec["verdict"] = {"ok": one["ok"], "violations": one["violations"], "backend": one.get("backend")}
            if not one["ok"]:
                raise ValueError("fidelity: " + "; ".join(f"{v['rule']}: {v['detail']}"
                                                          for v in one["violations"])[:300])
            fid2 = merge_fid(fid, slot, one)
            cx2 = CI.check_contexts(router, pk2, CI.contexts_from_sources(pk2, sources, ctx.now), writers_v, 7,
                                    a_use(pk2), writers_f, True)
            if not (fid2["ok"] and cx2["ok"]):
                raise ValueError("context integrity on the package with it: " +
                                 "; ".join(f"{v['rule']}" for v in cx2["violations"])[:200])
            rec["passed"] = True
            return pk2, fid2, cx2, cheap2, rec
        except Exception as e:
            rec.update(passed=False, why=f"{type(e).__name__}: {str(e)[:300]}")
            rec.setdefault("tries", []).append({"written": (line or {}).get("text"),
                                                "writer": r.backend if r is not None else None, "why": rec["why"]})
            by = r.backend if r is not None else (getattr(e, "backend", None) or by)   # audit 1735 C1
            if line is not None:
                told = told + [{"rule": "AGAIN", "detail": f"{line['text']}: {str(e)[:200]}"}]
    if slot != "caption":                                # (c): a title that fails again is held
        rec["why"] = (f"the title failed alone {1 + len(rec.get('tries') or [])} times (its second write on the other "
                      f"writer model, 17:20): held (ruling 65 c): {rec['why']}")
        return pk, dict(fid, ok=False), {"ok": True, "violations": []}, cheap_checks(pk, a_by, levels, ctx.now), rec
    pk3, fid3, cx3, cheap3, line = fixed_caption_gates(router, pk, fields, fid, segs, by_id, ctx, a_by, sources, levels,
                                                       writers_v, writers_f, "the fixed caption (ruling 65 b)")
    rec.update(fallback=line["text"], caption_fallback=True)       # (b): the fixed caption, code-written, no model
    return pk3, fid3, cx3, cheap3, rec


def question_hook(segs):
    """Ruling 37: the hook ends on a question (its text ends with '?', the render's R1 test). Such a hook is allowed; the
    clips-alone verdict must find the join after it followable, since no bridge may follow a question."""
    return bool(segs) and str(segs[0].get("text") or "").rstrip().endswith("?")


def ly_shape(pk):
    """L-y (orchestrator 20:30), checked by code on the package -> (ok, [why]): 3-5 segments; ONE takeaway, after the
    last clip; at most LY_MAX_BRIDGES bridge(s), each at a join the clips-alone verdict flagged (pk["medley"], measured)
    with its reason recorded, and every flagged join bridged (else these clips do not sit together); a bridge within
    config.BRIDGE_WORD_CAP words; one clip per channel unless pk["supply_exception"] says why not (L-y 4)."""
    from config import BRIDGE_WORD_CAP
    segs, vo = pk["segments"], pk["vo"]
    n_clips = len(segs) - 1
    fails = []
    if not LY_CLIPS[0] <= n_clips <= LY_CLIPS[1]:
        fails.append(f"{len(segs)} segments: a medley plays 3-5 (the hook + {LY_CLIPS[0]}-{LY_CLIPS[1]} clips)")
    bridges, after = list(vo.get("bridges") or []), list(vo.get("bridges_after_clip") or [])
    nv = pk.get("no_voice")
    if nv is not None:                        # ruling 3 (22:40): clips back to back and the sign-off, NO VO line at all,
        if not isinstance(nv, dict) or not str(nv.get("why") or "").strip():   # only after the takeaway failed twice
            fails.append("a no-voice medley must record why (ruling 3: the takeaway failed its gates twice)")
        if bridges or after or vo.get("intro"):
            fails.append("a no-voice medley carries no VO line (ruling 3)")
    elif not bridges or len(after) != len(bridges) or after[-1] != n_clips or not (bridges[-1] or "").strip():
        fails.append("no takeaway after the last clip (L-y 1)")
    js = joins([sg["label"] for sg in segs])
    bad = [a for a in after[:-1] if type(a) is not int or not 0 < a < n_clips]
    if bad:                                    # audit 2030 C4 (glm P1 (a), grok P2): named, never only a count mismatch
        fails.append(f"after_clip {bad}: a bridge between clips sits after clip 1..{n_clips - 1} (after the hook it is "
                     f"the intro)")
    bridged = ([js[0]] if vo.get("intro") else []) + [js[a] for a in after[:-1] if type(a) is int and 0 < a < n_clips]
    texts = ([vo["intro"]] if vo.get("intro") else []) + bridges[:-1]
    if len(bridged) != len(texts) and not bad:
        fails.append(f"a line after clips {after[:-1]} that is not at a join between two clips")
    if len(texts) > LY_MAX_BRIDGES:
        fails.append(f"{len(texts)} bridges (L-y 2: at most {LY_MAX_BRIDGES})")
    med = pk.get("medley") or {}
    if med.get("measured") is not True or not isinstance(med.get("flagged"), list):
        fails.append("the clips-alone verdict was not measured (L-y 3)")
    elif question_hook(segs) and js and js[0] in med["flagged"] and js[0] not in soft_joins_of(med):
        fails.append(f"ruling 37: a hook ending on a question takes no bridge after it, so {js[0]} must be followable "
                     f"(the render's R1 reads the sealed clips-alone verdict)")
    elif sorted(bridged) != sorted(j for j in med["flagged"] if j not in soft_joins_of(med)):   # 141 (3)
        fails.append(f"bridges at {bridged or 'no join'}, the clips-alone verdict flagged {med['flagged'] or 'no join'}"
                     f": a bridge goes only, and always, where a viewer could not follow the jump (L-y 2)")
    rec = pk.get("bridge") or {}
    if texts and not (rec.get("why") or "").strip():
        fails.append("the bridge's reason is not recorded (L-y 2)")
    if texts and (not isinstance(rec.get("text"), str) or rec["text"].strip() != texts[0].strip()):
        fails.append("the bridge record's text is not the bridge line (the factory's R11 binds them)")
    cb = rec.get("confirmed_by")
    if texts and not ((isinstance(cb, str) and cb.strip()) or (isinstance(cb, (list, dict)) and cb)):
        fails.append("the bridge's confirmation by the clips-alone verdict is not recorded (L-y 2, R11)")
    if not texts and pk.get("bridge"):
        fails.append("a bridge record with no bridge line")
    for t in texts:
        if len(t.split()) > BRIDGE_WORD_CAP:
            fails.append(f"bridge of {len(t.split())} words (max {BRIDGE_WORD_CAP})")
    chans = [sg["channel_id"] for sg in segs]
    if len(set(chans)) != len(chans) and not (pk.get("supply_exception") or "").strip():
        fails.append("two clips from one channel without the supply exception recorded (L-y 4)")
    return not fails, fails


def fidelity_segments(pk, a_by):
    """The fidelity gate's view of the segments: the show always; the speaker only when step A VERIFIED the channel's
    host with quoted evidence (law L-v 1); otherwise not verified."""
    out = {}
    for sg in pk["segments"]:
        ver = (a_by.get(sg["moment_id"]) or {}).get("speaker_verified")
        out[sg["moment_id"]] = {"show": sg["channel"], "speaker": sg["channel"] if ver else None,
                                "names": [sg["channel"]] if ver else [], "video_id": sg["video_id"], "text": sg["text"]}
    return out


def owner_line_faults(pk):
    """RULING 162 (2) (orchestrator 07:45 ET Nov 24): "NEVER A LIST OF THE CHANNELS OR A RESTATEMENT OF WHAT WAS
    SOURCED ... it never names the channels and never says 'in their words', 'as these clips show', 'three takes on'";
    "The same value rule holds for any other line of ours in the video (bridges)". Every line of ours that is SPOKEN
    (the intro, a bridge, the closing line; never the title or caption, never the sign-off) checked by the
    integrator's own owner_rules.line_faults against the package's credited channel names (the render applies the same
    function to the same lines); the closing line is ONE sentence (owner_rules.sentences, the render's splitter).
    -> violations; the rules file unavailable: every spoken line fails closed."""
    import out_edge as OE
    spoken = [x for x in pk.get("lines") or [] if x.get("slot") in ("intro", "bridge", "takeaway") and
              (x.get("text") or "").strip()]
    if not spoken:
        return []
    try:
        OR, _ = OE.rules()
        reg = {e.get("display_name"): e for e in OE.release_json(OE.REGISTRY_FILE) if isinstance(e, dict)}
    except (OSError, ValueError, TypeError, AttributeError) as e:
        return [{"slot": x["slot"], "rule": "LISTING", "detail": f"ruling 162 (2): the owner's line rules or the "
                                                                  f"render's registry are not available "
                                                                  f"({type(e).__name__})"} for x in spoken]
    names = []                                         # ITEM 2: each credited channel and its registry aliases, as
    for ch in sorted({str(sg.get("channel")) for sg in pk.get("segments") or [] if sg.get("channel")}):
        names += [ch] + list((reg.get(ch) or {}).get("aliases") or [])   # run_fresh.our_line_faults names them
    clips = [str(sg.get("text") or "") for sg in pk.get("segments") or []]   # the clips' own words (item 2's digits)
    out = []
    for x in spoken:                                   # ITEM 2: the render's own call (run_fresh.our_line_faults,
        f = OR.line_faults(x["text"], names, clip_texts=clips)   # owner_rules 3): every spoken line, one function
        digit = [y for y in f if y.endswith("which no clip says")]
        listing = [y for y in f if y not in digit and y != "more than one sentence"]   # a name, a listing phrase,
        if listing:                                    # or a fault this side has no name for: fails closed as one
            out.append({"slot": x["slot"], "rule": "LISTING", "detail": "; ".join(listing)[:300]})
        if "more than one sentence" in f:
            out.append({"slot": x["slot"], "rule": "ONE_SENTENCE", "detail": "a line of ours is ONE sentence"})
        if digit:                                      # "no digit that is not in the clips"
            out.append({"slot": x["slot"], "rule": "DIGIT", "detail": "; ".join(digit)[:300]})
    return out


def cheap_checks(pk, a_by, levels, now):
    """The gates that cost nothing, run before any paid verdict: VO fidelity's deterministic rules, DUPLICATE,
    runtime, R4, and for a medley the L-y shape. -> (violations, det, dup, rt_ok, r4_res)."""
    segs_v = fidelity_segments(pk, a_by)
    lines = [{"slot": x["slot"], "text": x["text"], "cites": x["cites"]} for x in pk["lines"]]
    man = {"channels": [sg["channel"] for sg in pk["segments"]], "date": now.strftime("%Y-%m-%d") if now else None}
    det = VF.check_deterministic(segs_v, lines, man, levels)
    dup = duplicates(pk)
    rt_ok = RUNTIME_S[0] <= pk["runtime_s_estimate"] <= RUNTIME_S[1] or runtime_short(pk) is not None   # 148 (1)
    r4_res = r4(pk)
    what = "the takeaway's" if pk.get("shape") == "medley" else "the VO's"
    v = det["violations"] + dup + ([] if rt_ok else [{"slot": "-", "rule": "RUNTIME", "detail":
                                                      f"{pk['runtime_s_estimate']} s outside 60-70 s: change {what} "
                                                      f"length"}]) + \
        ([] if r4_res[0] else [{"slot": "-", "rule": "R4", "detail": r4_res[1]}])
    if pk.get("shape") == "medley":
        v += [{"slot": "-", "rule": "LY_SHAPE", "detail": why} for why in ly_shape(pk)[1]]
        v += HS.lint_lines(pk["lines"])                    # ruling 6 (22:40): PBX's copy rules, deterministic
        v += owner_line_faults(pk)                         # RULING 162 (2): never a listing, ONE closing sentence
        import package_pin                                 # ruling 1: the pin's recency facts, before any paid verdict
        v += [{"slot": "-", "rule": "RECENCY", "detail": why} for why in package_pin.recency_problems(pk["segments"])]
    return v, det, dup, rt_ok, r4_res


def paid_gates(router, pk, sources, a_by, levels, now, writers_v, writers_f, pool):
    """The classifying fidelity verdict and context integrity (B0, B, C; step A precomputed), concurrently."""
    segs_v = fidelity_segments(pk, a_by)
    lines = [{"slot": x["slot"], "text": x["text"], "cites": x["cites"]} for x in pk["lines"]]
    man = {"channels": [sg["channel"] for sg in pk["segments"]], "date": now.strftime("%Y-%m-%d") if now else None}
    a_use = {sg["label"]: a_by[sg["moment_id"]] for sg in pk["segments"]}
    f_fid = pool.submit(VF.check, router, segs_v, lines, writers_v, 7, man, levels, writers_f,
                        kind="closing" if any(x["slot"] == "takeaway" for x in lines) else None)   # ITEM 2
    f_ctx = pool.submit(CI.check_contexts, router, pk, CI.contexts_from_sources(pk, sources, now), writers_v, 7, a_use,
                        writers_f, True)
    return f_fid.result(), f_ctx.result()


def exclusion_for(router, m, sources, cache, seed=7):
    soft = bool(m.get("ad_before"))                   # RULING 146 (3): the never-empty pass's sponsor-before mark, and
    key = (m["moment_id"] if seed == 7 else (m["moment_id"], seed)) if not soft else (m["moment_id"], seed, "ad_before")
    if key not in cache:
        import moments as M
        src = src_of(m, sources)
        before, after = CI.context_around(src, m["sentences"][0], m["sentences"][1], *m["words"])
        if before is None:                                    # no context to judge in (a window record without its
            cache[key] = {"verdict": "exclude", "why": "no context: the moment's context is unavailable",   # caption
                          "risks": [], "backend": None, "measured": False, "replayed": False}            # record)
        else:
            cache[key] = M.exclusion_verdict(router, m["text"], before, after, seed=seed,   # its own cache key
                                             avoid_model=(m.get("mined") or {}).get("by"), before_marker_soft=soft)
    return cache[key]


MAJORITY_SEEDS = (7, 8, 9)


def once_then_majority(run, ok, seeds=MAJORITY_SEEDS):
    """Orchestrator 08:18 item 4 / 08:29: a model-judged verdict that is not PASS on its first run gets the three-run
    majority (07:42 item 3) ONCE; whole gate sets are never rerun. run(seed) -> a result; ok(result) -> True only for a
    MEASURED pass. -> (passed, results, votes): the first result alone when it passes, else all three and a pass only
    when more than half of them pass (an unmeasured run is a "fail" vote, law L-m)."""
    first = run(seeds[0])
    if ok(first):
        return True, [first], ["pass"]
    res = [first] + [run(sd) for sd in seeds[1:]]
    votes = ["pass" if ok(x) else "fail" for x in res]
    return 2 * votes.count("pass") > len(res), res, votes


def with_votes(results, votes, passed, seeds=MAJORITY_SEEDS):
    """The record a gate reads after once_then_majority: the first PASSING run when the majority passed (else the first
    run), with "majority" = {"votes", "seeds", "runs": every result} and a replayed tri-state over ALL runs (C2 K4)."""
    rep = next((x for x, v in zip(results, votes) if v == "pass"), results[0]) if passed else results[0]
    out = dict(rep)
    if len(results) > 1:
        reps = [x.get("replayed") for x in results]
        out["majority"] = {"votes": votes, "seeds": list(seeds[:len(results)]), "runs": results}
        out["replayed"] = None if any(not isinstance(x, bool) for x in reps) else any(reps)
    return out


def words_only(t):
    """RULING 159 (3)(a) (orchestrator 23:42 ET Nov 23: "your selection-side word check takes ruling 143 so it agrees
    with the render's lock"): True when a moment's L-v 2 record (transcript_truth.verify_segment) fails ONLY its word
    check (a number, negation or name the transcript and the second recogniser read differently), measured, with one
    speaker inside: the disagreement the render's lock settles under ruling 143 (the two audio readings agree: the
    transcript corrected; they do not: a hold). Simply Bitcoin 513842ff ("$15,000 and a half thousand" against
    "15,500") and Scott Melker's "FDX"/"FTX" failed here on Nov 23 while the lock adopted them."""
    return isinstance(t, dict) and "error" not in t and t.get("transcript_ok") is False and \
        (t.get("speakers") or {}).get("turn_change_inside") is False


def lv2_settled(t, verdict):
    """RULING 143 at selection: the L-v 2 record as the gates read it. A words-only disagreement (words_only) the render's
    lock settled for this span (the lock pre-check's verdict "pass" or "adopt") reads as passed, the settlement named in
    "word_check"; anything else unchanged (a hold, an error, no verdict, a speaker change, an unmeasured record)."""
    if not (words_only(t) and verdict in ("pass", "adopt")):
        return t
    return dict(t, ok=True, word_check=f"settled by the render's lock (ruling 143): {verdict}")


def lv2_pending(t, has_lock):
    """RULING 143 at selection, the PRESCREEN only (audit 20261124_0101 F, qwen F2: never a line-up's reading): a
    words-only disagreement stays in the pool, read as passed there, only when the build has the render's lock to settle
    it at its line-up (lv2_settled); else unchanged (refused, as before)."""
    return dict(t, ok=True, word_check="pending the render's lock (ruling 143)") if has_lock and words_only(t) else t


HEARD = "~heard"                   # RULING 163 (2): the id of a clip on the words the render's lock corrected


def heard(m, row):
    """RULING 163 (2) (orchestrator 08:22 ET Nov 24): "when the lock replaces ANY word of the transcript with the
    audio's reading, material or not ... every verdict made on that clip's old text (step A, context, fidelity of our
    lines, value) is RE-MADE on the corrected text before sealing: a verdict on words the clip does not say is not a
    verdict." -> the clip on the words the lock pre-check adopted for it (`row`: its decided row, verdict "adopt"),
    under an id of its own (its id + HEARD, so no verdict cached under the old id or text answers for it), carrying
    "heard" (the words, read by step A and the context checks in place of the transcript's: context_integrity.
    _window_text) and none of the verdicts made on the old words (step A's flags, vision, the hook rating and its soft
    mark, the OUT-edge verdict); or None when the row adopts nothing that changes a word of this clip's text."""
    import lock_precheck as LP
    if not isinstance(row, dict) or row.get("verdict") != "adopt" or row.get("approved_text") != m.get("text") or \
            not isinstance(row.get("spoken_text"), str):
        return None
    cw = LP.corrected_words(row["approved_text"], row["spoken_text"])
    if not cw:
        return None
    cm = {k: v for k, v in m.items() if k not in ("visual", "visual_hook_block", "step_a_flags", "hook_rating",
                                                  "hook_bar_soft", "out_edge", "sixteen_nine_only")}
    cm.update(moment_id=m["moment_id"] + HEARD, text=row["spoken_text"],
              heard={"from": m["moment_id"], "text": row["spoken_text"], "was": m["text"], "corrected": cw})
    return cm


def lock_verdicts(pre, segs):
    """{moment id: the lock pre-check's verdict} for a line-up whose pre-check answered (else {})."""
    rows = pre.get("segments") if isinstance(pre, dict) and not pre.get("error") else None   # audit F (qwen, cycle 2):
    if not isinstance(rows, list) or not segs or len(rows) != len(segs):                    # never a KeyError
        return {}
    return {m["moment_id"]: x.get("verdict") for m, x in zip(segs, rows) if isinstance(x, dict)}


def truth_for(router, m, work_dir, cache):
    if m["moment_id"] not in cache:
        import transcript_truth as TT
        try:
            cache[m["moment_id"]] = TT.verify_segment(router, m["video_id"], float(m["start"]), float(m["end"]),
                                                      m["text"], work_dir, trimmed=m.get("trimmed_leading"))
        except Exception as e:                         # not measured: never a pass (law L-m)
            cache[m["moment_id"]] = {"ok": False, "error": f"{type(e).__name__}: {str(e)[:200]}"}
    return cache[m["moment_id"]]


def hook_onset_for(m, sources, work_dir, cache):
    """G17a at the pin stage (hook_onset.measure): may this moment OPEN a medley? Its cut planned on the source audio
    (the L-v 2 window) with the render's own edge_plan, and >= 80 ms of genuine quiet before its first onset by the
    render's own head_tail. Any failure to measure is recorded and never a pass (law L-m)."""
    if m["moment_id"] not in cache:
        import hook_onset as HO
        try:
            cache[m["moment_id"]] = HO.measure(src_of(m, sources), m["words"][0], m["words"][1], m["video_id"],
                                               float(m["start"]), float(m["end"]), work_dir,
                                               trimmed=m.get("trimmed_leading"))     # ruling 33 part 2 (item 42)
        except Exception as e:
            cache[m["moment_id"]] = {"pass": False, "measured": False, "why": f"{type(e).__name__}: {str(e)[:200]}"}
    return cache[m["moment_id"]]


def _writers(router):
    """The vendor and family of the angle_write chain's first back-end not down (verdicts avoid them; a live failover
    adds the next writer's)."""
    for name in router.chain("angle_write"):
        b = router.backends.get(name)
        if b is not None and name not in router.down:
            return {b.vendor}, {b.family}
    return set(), set()


def _redo(violations):
    """The writer's second try: exactly the failing lines, by the keys the writer returns ("bridge" for the one bridge,
    whichever join it sits at)."""
    key = {"intro": "bridge", "bridge_1": "bridge"}
    return ("Your previous reply was REJECTED. Return the WHOLE JSON object again, every key; rewrite ONLY the lines "
            "below and keep the others exactly as they were. The failing lines, with the reason:\n" +
            "\n".join(f"- {key.get(v['slot'], v['slot'])}: {v['rule']}: {v['detail']}" for v in violations)[:1800])


def _takeaway_record(ai, n_lineup, w_used, pk, cheap, fid=None, cx=None, value=None):
    """One written takeaway and the gates on ITS line (L-y 6: "one free-text line to judge per video ... measure it"):
    the deterministic fidelity rules and DUPLICATE on the takeaway slot, then the classifying verdict's violations on it.
    passed: True / False once the verdict judged it, None when other gates stopped the write before the verdict.
    context_framing: the context-integrity failures the VO's framing causes (VO_DEPENDENT; per clip, so not attributed
    to one line: recorded beside `passed`, never folded into it). value: ruling 91's value verdict on the line
    (takeaway_value), recorded beside `passed` too (a value loss never counts toward ruling 3's no-voice trigger)."""
    line = next((x for x in pk["lines"] if x["slot"] == "takeaway"), {})
    rec = {"angle": ai + 1, "lineup": n_lineup, "write": w_used, "text": line.get("text"),
           "words": len((line.get("text") or "").split()),
           "cheap_fail": sorted({v["rule"] for v in cheap if v.get("slot") == "takeaway"}),
           "other_cheap_fail": sorted({v["rule"] for v in cheap if v.get("slot") != "takeaway"}), "verdict_fail": None,
           "passed": False if any(v.get("slot") == "takeaway" for v in cheap) else None,
           "context_framing": None if cx is None else sorted({v["rule"] for v in cx.get("violations") or []
                                                              if v.get("rule") in VO_DEPENDENT}),
           "value": None if value is None else {k: value.get(k) for k in ("ok", "measured", "adds", "no_restate",
                                                                           "missed", "short", "why", "backend")}}
    if fid is not None:
        ver = fid.get("verdict") or {}
        if fid.get("measured") and isinstance(ver.get("violations"), list):
            rec["verdict_fail"] = sorted({v["rule"] for v in ver["violations"] if v.get("slot") in ("takeaway", "-")})
            rec["passed"] = not rec["cheap_fail"] and not rec["verdict_fail"]
        else:
            rec["verdict_fail"] = ["NOT MEASURED"]
            rec["passed"] = False if rec["cheap_fail"] else None
    return rec


def load_candidate(record, index=None, source=""):
    """RULING 66 (13:18): A PASSED LINE-UP IS KEPT. The candidate an earlier build's record (its package.json) holds: a
    tried line-up that passed the clips-alone verdict (medley_ok True), with what a build needs to try it again AS IT WAS
    JUDGED: its angle (text, moments, hook) and the angle's back-end (the writers' vendor and family, law L-x), its clips
    in play order, its supply exception, the recorded verdict, and the seeds it was judged and written with (the angle's
    index and the line-up's number in that angle), so every call it made is served from its recording and only what is
    missing is paid for. index: the record's tried[] entry (None: the first that passed). Raises ValueError."""
    tried = record.get("tried") or []
    ids_ok = lambda t: isinstance(t.get("lineup"), list) and bool(t["lineup"]) and \
        all(isinstance(x, str) for x in t["lineup"]) and type(t.get("angle")) is int    # audit 1330 C2: the shape
    story = lambda t: 0 < t["angle"] <= len(record.get("angles") or []) and \
        bool(((record.get("angles") or [])[t["angle"] - 1] or {}).get("story"))   # RULING 118 (4)
    if index is None:                                  # (a story angle's line-up is never kept: see below)
        index = next((i for i, t in enumerate(tried) if t.get("medley_ok") is True and ids_ok(t) and not story(t)),
                     None)
        if index is None:
            raise ValueError("no line-up in this record passed the clips-alone verdict")
    if not 0 <= index < len(tried):
        raise ValueError(f"the record has no tried[{index}] ({len(tried)} line-ups tried)")
    t = tried[index]
    if t.get("medley_ok") is not True or not ids_ok(t):
        raise ValueError(f"tried[{index}] did not pass the clips-alone verdict (or its line-up / angle is malformed)")
    med = t.get("medley") or {}
    if med.get("measured") is not True or med.get("replayed") is not False:
        raise ValueError(f"tried[{index}]'s clips-alone verdict was not measured live (law L-j)")
    ai, angles = int(t["angle"]) - 1, record.get("angles") or []
    if not 0 <= ai < len(angles) or angles[ai].get("angle") != t.get("text"):
        raise ValueError(f"tried[{index}]'s angle is not the record's angle {ai + 1}")
    if angles[ai].get("story"):                       # RULING 118 (4): its moments were chosen by the stories file's
        raise ValueError(f"tried[{index}] is story {angles[ai]['story']!r}'s line-up (ruling 118 (4)): not kept, "
                         f"its angle has no writer back-end for law L-x; a later build reads the story again")
    a = {k: angles[ai][k] for k in ("angle", "moments", "hook")}
    if a["hook"] != t["lineup"][0]:
        raise ValueError(f"tried[{index}] does not open on its angle's hook (ruling 59 c)")
    if not record.get("angle_backend"):
        raise ValueError("the record names no angle back-end")
    n = sum(1 for u in tried[:index + 1] if u.get("angle") == t["angle"] and u.get("lineup"))   # its line-up number
    return {"source": source, "index": index, "ai": ai, "n_lineup": n, "angle": a,
            "angle_backend": record["angle_backend"], "angle_tried": list(record.get("angle_tried") or []),
            "lineup": list(t["lineup"]), "supply_exception": t.get("supply_exception"), "medley": med}


def candidate_lineup(router, candidate, cleared, now):
    """RULING 66: the candidate's line-up as THIS build's pool holds it, or why it is closed. Every clip must still be
    cleared (a clip delivered, aged out or failing a gate closes it), its hook must still open (its cached rating on
    the calibrated bar, ruling 115; G17a), and exactly its clips, in its order, must still form a line-up under
    lineup_for's own rules
    (the seconds, the channels, price predictions, short clips, trims, the render's STAND_ALONE).
    -> (segs, None) or (None, why)."""
    ids = list(candidate["lineup"])
    if router.backends.get(candidate.get("angle_backend")) is None:
        return None, f"its angle's back-end {candidate.get('angle_backend')!r} is not in the router"
    gone = [mid for mid in ids if mid not in cleared]
    if gone:
        return None, f"no longer cleared in this pool (delivered, aged out, or a gate fails): {gone}"
    if not can_open(cleared[ids[0]]):
        return None, f"its hook no longer opens (the calibrated hook bar and G17a): {ids[0]}"
    segs = lineup_for(dict(candidate["angle"], moments=ids), cleared, clips=(len(ids) - 1, len(ids) - 1),
                      repeat_ok=candidate.get("supply_exception") is not None, need_onset=True,
                      need_stand_alone=True, now=now, hook_only=True)
    if segs is None or [m["moment_id"] for m in segs] != ids:
        return None, "its clips no longer form its line-up under the line-up rules (lineup_for)"
    return segs, None


def _build(router, moments, sources, ctx, delivered=(), optout=frozenset(), log=print, max_angles=MAX_ANGLES,
          writes=WRITES, work_dir=None, store=None, spend=None, lineups=LINEUPS_PER_BUILD, step_a_cache=None,
          hook_cache=None, scorer_verdicts_path=None, scorer_candidates_path=None, build_name="", candidate=None,
          join_cache=None,
          visual_cache=None, registered=None, lock_check=None, scorer_extra=(), stories_path=None,
          ledger_aliases=None, soft=False, out_edge_cache=None, lean=False):
    """LEAN (the owner's assignment, 13:37 ET Nov 24; lean=True, passed by the driver): (1) the render's lock asked for
    each angle's clips before any line-up of it is judged (lock_first), so the join table, the clips-alone verdict and
    coherence judge the final words once; (2) a clip whose thought runs on is extended, re-anchored or shortened inside
    stated bounds, every new span gated again (out_edge.pool recover=True); (4) story angles go without the angle writer.
    lean=False is the path as it was (the tests' rigs). (5) and (3) hold on both paths.
    RULING 137: soft=True is the never-empty pass (build() calls it): step A's soft refusals are let back, flagged.
    RULING 162 (1): out_edges() at the pool stage, its verdicts cached in out_edge_cache (None: this build's only).
    L-y MEDLEY (the default since orchestrator 20:30 Nov 12), angle first, inside the orchestrator's budgets (05:25
    item 5, 05:30): per angle at most `lineups` line-ups, each judged on the clips ALONE first (medley(); nothing is
    written for a line-up that fails it); a line-up that passes gets at most `writes` writes of the takeaway (and of the
    one bridge, only at the join the clips-alone verdict flagged); the first package that passes every hard gate wins.
    work_dir: where law L-v 2's audio windows go (required: without it no package can pass). store: the step-A ledger.
    spend: a callable returning the ledger's USD (dollars per package).
    step_a_cache / hook_cache (rulings 58 / 59): the verdict caches every build shares (None: this build's only).
    join_cache (RULING 117): the join table's cache, shared the same way. RULING 117, SEARCH, DO NOT LOOSEN: each angle's
    join table (join_table: the join question once per ordered pair of its moments, Grok) is built before its first
    line-up; the line-ups are then chosen BY SEARCH over it (search_lineups: hook first, 2-4 clips in every order, the
    rules as now, at most one flagged join), the first and, after each failed verdict, the next; the clips-alone and
    coherence verdicts still decide every line-up. With no table (the call failed or no entry) or no line-up left in
    the search, the line-up is chosen as before (lineup_for, then rulings 62 / 63 / 41).
    scorer_verdicts_path / scorer_candidates_path / build_name (ruling 56, scorer_pass): the integrator's verdicts of the
    render's clip scorer to read, and where to write the next pass's candidates (None: neither).
    RULING 59, HOOK FIRST: once the pool is screened, every cleared, cuttable moment that can open is rated on the hook's
    own job (hook_ratings; ruling 115: each alone); only a hook on the calibrated bar opens; with none, the build stops
    there ('no hook in the pool', the three best listed) before the second screen, the angles and any line-up. The angle
    writer is given THE HOOKS and writes each angle FOR one; the angles are tried best hook first (ruling 57's
    freshness next), each line-up opens on its angle's own hook and never swaps it.
    RULING 70, THE VISUAL CHECK (visual_pin): every hook on the bar is seen right after the ratings, before any
    angle is asked (a hook whose sheet shows a third person while its words make a negative claim, or that is not
    measured, may not open: can_open); every clip of a line-up that passes the clips-alone verdict is seen before any
    write (not measured: dropped and re-lined, law L-m). Findings are sealed as FLAGS on the segment, never a reject by
    themselves; the "visual" row is required (package_pin.MEDLEY_GATES). visual_cache: the verdicts by moment and span.
    RULING 66, A PASSED LINE-UP IS KEPT: candidate (load_candidate) tries ONLY that line-up, after the same pool stages:
    no angle is asked for (its own angle and back-end), its clips must still form it (candidate_lineup), and it is
    judged and written with its own seeds, so its recorded calls are served from their recordings; it is never
    re-lined or swapped (a failing gate closes it: out["candidate"]). Its outcome class (candidates.outcome) is
    out["candidate"]["class"]: "package", "clip" (closed for good), "line" (its clips passed, a line failed) or
    "budget". candidate["write_seed"] (ruling 66 at 14:02: a candidate's one more try "with fresh writes") is added to
    every write's seed, so no recorded write is served again; 0 (the default) keeps the recorded ones.
    registered (candidates.registered): every line-up the registry holds, by its moment ids in order. The search never
    re-forms one: the registry tries it (open first; resting once after its 6 h, with fresh writes; closed never). A
    line-up the search forms that is registered is recorded ("registered") and neither judged nor written, and the angle
    ends there, as it ends after a passing line-up whose line fails; ruling 3's no-voice fallback never adds the clip
    that would form one (audit 1655). A build from a candidate ignores it.
    RULING 68 / 72 (lock_check, lock_precheck.check through the driver): "your approved text comes from" the render's own
    ruling-17 lock. A line-up whose clips pass is asked BEFORE any write is paid:
      - a clip the render would hold is out (doomed), and the line-up is re-lined;
      - no verdict (an error, or no answer in time) is never a pass: nothing is written, the search stops, and the
        line-up stays a candidate (its class is "budget");
      - a package keeps the approved texts, or seals an adopted spoken text with its "attested" record
        (lock_precheck.apply, checked again at the pin stage).
    The no-voice line-up is asked too. lock_check None: no pre-check (the tests' rigs); the driver always passes it.
    scorer_extra (RULING 90): the spotlight pool's moments, sent to the clip scorer with this build's own candidates.
    RULING 91, its MEDLEY half ('22:53' Nov 13: "a medley that loses its takeaway falls back to L-y's no-voice shape
    only if its clips meet the seconds; otherwise the takeaway may be rewritten once"): every written takeaway that
    passes its cheap gates is asked ONE value verdict (takeaway_value) before any paid gate. A clear yes on all four
    (and <= 20 words in code): the write goes on, and the package seals the "takeaway_value" row with the line it
    judged. A loss (no verdict included) removes the takeaway, and THE ONE NO-VOICE SHAPE follows at once (the
    orchestrator's 07:30 ruling (A): "one shape whatever removed the takeaway"): nv_order's line-up, the line-up's own
    clips or the added clip when the seconds need it, every clip gate and join as usual (no_voice(value=...)). Only
    when no no-voice line-up exists (no clip lands the seconds, or a join needs a bridge) is the takeaway alone
    rewritten ONCE, told the refusal, whatever the ruling-66 counts say; its loss ends the line-up with no package.
    A failed no-voice line-up ends the line-up too, as on ruling 3's path. A value loss never counts toward ruling 3's
    two failures (it already leads to the same shape). On either no-voice path, a caption that alone fails its gates
    becomes ruling 65 (b)'s fixed caption (07:30 (C)); a failing title holds.
    -> {"package", "packages", "tried", "angles", "takeaways" (every written takeaway with its gates), ...}."""
    t0 = time.time()
    usd0 = _spent(spend)
    held_map = dict(registered or {}) if candidate is None else {}   # ruling 66: the registry's line-ups, by moment ids
    import visual_pin as VP                            # ruling 70
    import lock_precheck as LP                         # rulings 68 / 72
    vcache = VP.load_cache(visual_cache) if visual_cache else {}
    out_visual = {"calls": 0, "cached": 0, "usd_reported": 0.0, "usd_estimate": 0.0, "estimated_calls": 0,
                  "unmeasured": 0, "flags": 0}   # ruling 70: the vendor's figure and the estimate never mixed

    def see(ms_):                                      # RULING 70: the clips' sheets, judged (cached per moment)
        todo = [m for m in ms_ if not (m.get("visual") or {}).get("measured")]
        if todo:
            with ThreadPoolExecutor(max_workers=4) as vp:
                recs = list(vp.map(lambda m: VP.visual_for(router, m, work_dir, vcache), todo))
            for m, rec in zip(todo, recs):
                m["visual"] = rec
                out_visual["cached" if rec.get("cached") else "calls"] += 1     # audit 1541 C1: every attempt
                if rec.get("usd_basis") == "reported":
                    out_visual["usd_reported"] = round(out_visual["usd_reported"] + float(rec.get("usd") or 0.0), 6)
                elif rec.get("usd_basis") == "estimate":
                    out_visual["usd_estimate"] = round(out_visual["usd_estimate"] + float(rec.get("usd") or 0.0), 6)
                    out_visual["estimated_calls"] += 1
                out_visual["unmeasured"] += 0 if rec.get("measured") else 1
                out_visual["flags"] += len(rec.get("flags") or [])
            VP.save_cache(visual_cache, vcache)
    ms, why = usable(moments, ctx, delivered, optout)
    n_usable = len(ms)                                 # out["usable"] keeps its meaning (audit 0310 C1, glm P2-2)
    ms, reposted = reposted_once(ms, sources)          # ruling 53: a speech re-posted by a second channel is ONE
    out_edge = {"ruling": "162 (1) / item 3", "asked": 0, "complete": [], "extended": {}, "refused": {},
                "unverified": {}}                  # ITEM 3: asked after the deterministic edge check (stage 2a)
    scorer = scorer_pass(ms, sources, ctx, scorer_verdicts_path, scorer_candidates_path, build_name,   # ruling 56
                         extra=scorer_extra)                                                       # ruling 90
    ms = [with_verdict(m, scorer["index"]) for m in ms]
    for m in ms:                                       # RULING 141 (2)'s soft mark is this pass's own, never carried in
        m.pop("stand_soft", None)
    no_role = {m["moment_id"]: r for m in ms                    # both reasons when both rules fire (audit 0426 C2)
               for r in ["; ".join(x for x in (no_role_on_screen(m), no_topic(m)) if x)] if r}
    admitted = sorted(m["moment_id"] for m in ms if verdict_of(m) and m["moment_id"] not in no_role)   # ruling 56
    trims = {m["moment_id"]: with_verdict(v, scorer["index"]) for m in ms
             if m["moment_id"] in no_role or hook_trim(m)                   # ruling 94 (a): a hook's trim variant
             for v in [trim_variant(m, sources)] if v}                      # joins the pool (the original stays a clip)
    trim_out = {k: why for k, v in trims.items() for why in [trim_refused(v)] if why}   # ruling 56: never sealed
    trims = {k: v for k, v in trims.items() if k not in trim_out}
    stand_back = stand_soft_back(ms, no_role, soft)                         # RULING 141 (2): STAND_ALONE SOFT in the
    for m in ms:                                                            # never-empty pass: a moment left out ONLY
        if m["moment_id"] in stand_back:                                    # by the opener rule (no topic refusal, no
            m["stand_soft"] = stand_back[m["moment_id"]]                    # affirmed trim) comes back as a clip,
    if stand_back:                                                          # flagged; it never opens (the hook rule)
        log(f"  RULING 141 NEVER EMPTY (STAND_ALONE soft): {len(stand_back)} moment(s) left out only by the render's "
            f"STAND_ALONE opener rule come back as clips, flagged: " +
            ", ".join(f"{mid[:8]} ({p})" for mid, p in stand_back.items()))
    no_role = {k: v for k, v in no_role.items() if k not in stand_back}
    ms = [m for m in ms if m["moment_id"] not in no_role] + list(trims.values())     # ruling 33 part 2 (item 42);
    #   a variant of a moment that keeps its own place (ruling 94 a) sits beside it: one line-up never takes both (one
    #   video at most once, L-y 4)
    ad_read = ad_read_out(ms, sources)                # the exclusion screen's free part, BEFORE the angle is built
    ad_soft = ad_before_soft(ms, ad_read, soft)       # RULING 146 (3): the never-empty pass's sponsor-before moments
    if ad_soft:
        log(f"  ITEM 1: {len(ad_soft)} moment(s) with a sponsor marker only in the sentence before them go to the "
            f"exclusion model: part of the ad read refuses, no answer holds, editorial content passes with the "
            f"judgment recorded: {', '.join(k[:8] for k in sorted(ad_soft))}")
    ms = [m for m in ms if m["moment_id"] not in ad_read or m["moment_id"] in ad_soft]   # around a moment it refuses
    n_ch = len({m["channel_id"] for m in ms})
    if candidate is None and n_ch < 3:
        # RULING 109 (free gates first) on the medley's 3-channel rule (orchestrator 08:56 ET Nov 15: "one channel
        # cannot make a medley ... run the SPOTLIGHT path"). Every later stage only removes moments (step A's `cleared`
        # is a subset of this pool), so the same rule on the cleared moments below would refuse this pool anyway, after
        # step A and ruling 101's confirm ahead were paid. It ends here, before any paid verdict; the spotlight (ruling
        # 90) runs next as usual. A candidate build (ruling 66) keeps its own path: its outcome is out["candidate"].
        why_none = (f"the pool spans {n_ch} channel(s) after the free stages: a medley needs 3; no paid verdict "
                    f"(ruling 109)")
        log(f"  {n_usable} usable, {len(ms)} in the pool after the free stages: {why_none}")
        return {"shape": "medley", "packages": [], "tried": [], "unusable": why, "usable": n_usable,   # out's shape
                "out_edge": out_edge,                                                                    # RULING 162
                "current_levels": current_levels(sources.values(), ctx), "no_role": no_role, "ad_read": ad_read,
                "trimmed": {k: v["moment_id"] for k, v in trims.items()}, "reposted": reposted,
                "scorer": dict(scorer["record"], admitted=admitted, trims_affirmed=sorted(trims), trims_out=trim_out),
                "prescreen": {"screened": 0, "cleared": 0, "failed": {}, "parallel_101": None,
                              "held_102": {"first": [], "second": []}, "budget_102": {"first": [], "second": []},
                              "last_resort_87": {}},
                "angles": [], "takeaways": [], "package": None, "why_none": why_none,
                "ruling_109": {"channels": n_ch, "pool": len(ms)}}
    wv, wf = _writers(router)
    fb = first_bounds(router)
    plan = step_a_plan(router, ms, sources, ctx, wv, wf, store=store, cache=step_a_cache, **fb)   # RULING 101
    if lean and plan["parallel"]:                       # A: no second vendor's step A before the line-up, the
        plan = dict(plan, parallel=False, why="A: the second vendor's step A is deferred to the line-up (lean)")
    ahead_pool = ThreadPoolExecutor(max_workers=1) if plan["parallel"] else None   # confirm-ahead's included
    ahead = ahead_pool.submit(confirm_ahead, router, plan["new"], sources, ctx, wv, wf, log, step_a_cache) \
        if ahead_pool is not None else None              # Grok's confirm beside the Heimdall filter, at once
    par = {**{k: plan.get(k) for k in ("parallel", "n_new", "est_wait_s", "leg", "confirm", "why")}, "used": 0}
    try:
        a_by, fails, a_vendors, a_families = prescreen(router, ms, sources, ctx, wv, wf, store=store, log=log,
                                                       cache=step_a_cache, kind="step_a_first",   # ruling 85 / 88 (c)
                                                       **fb)
    finally:
        if ahead is not None:
            par.update(ahead.result())
            ahead_pool.shutdown()
    pre_by = par.pop("by", None) or {}                   # which back-end confirmed each moment ahead (not reported)
    cleared, back = cleared_pool(ms, a_by, fails, soft)  # RULING 137 stage 1: the never-empty pass adds back, flagged
    levels = current_levels(sources.values(), ctx)
    out = {"shape": "medley", "packages": [], "tried": [], "unusable": why, "usable": n_usable, "current_levels": levels,
           "out_edge": out_edge,                                           # RULING 162 (1)
           **({"soft_stand": stand_back} if stand_back else {}),          # RULING 141 (2): back, flagged
           "no_role": no_role, "ad_read": ad_read, "trimmed": {k: v["moment_id"] for k, v in trims.items()},
           "reposted": reposted,
           "scorer": dict(scorer["record"], admitted=admitted, trims_affirmed=sorted(trims), trims_out=trim_out),
           "prescreen": {"screened": len(fails), "cleared": len(cleared),
                         "failed": {mid: f for mid, f in fails.items() if f}, "parallel_101": par,
                         "held_102": {"first": held_and_budget(fails, fails)[0], "second": []},
                         "budget_102": {"first": held_and_budget(fails, fails)[1], "second": []},   # C: for money
                         "last_resort_87": {}},                  # RULING 102: held, never refused; the local judge
           "angles": [], "takeaways": [],
           "package": None}
    if soft:                                                # RULING 137 stage 1: which came back, with which codes
        out["prescreen"]["soft_back"] = {mid: m["step_a_flags"] for mid, m in back.items()}
        log(f"  RULING 137 NEVER EMPTY (stage 1): {len(back)} moment(s) step A refused for soft codes only come back, "
            f"flagged: " + ", ".join(f"{mid[:8]} {m['step_a_flags']}" for mid, m in back.items()))
    log(f"  {n_usable} usable, {len(reposted)} of them the same speech re-posted by a second channel (ruling 53: "
        f"the original publisher's kept), {len(no_role)} left out by the render's STAND_ALONE (an opener the clip scorer "
        f"would have to affirm, or no place under the topic rule with the pin's screen; {len(trims)} of them back as "
        f"variants with ONE leading word trimmed, ruling 33 part 2), {len(ad_read)} on an ad-read "
        f"marker (the exclusion screen's deterministic part), {len(cleared)} cleared step A ({time.time() - t0:.0f} s)")
    sc = out["scorer"]
    log(f"  the clip scorer's verdicts (ruling 56, ruling 60): " + (
        f"{sc['verdicts']} read, {sc['affirmed']} affirmed (rated {sc['rated_at']}, scorer {str(sc['scorer_sha'])[:12]})"
        if sc.get("read") else f"none used ({sc.get('why')})") +
        f"; {len(admitted)} opener(s) admitted as clips, {len(trims)} trimmed variant(s) affirmed, {len(trim_out)} left "
        f"out without an affirmation" + (f"; candidates {sc['candidates']} ("
                                         f"{'written' if sc['candidates_written'] else 'unchanged'})"
                                         if "candidates" in sc else ""))
    if len({m["channel_id"] for m in cleared.values()}) < 3:
        out["why_none"] = f"{len(cleared)} moments cleared step A from fewer than 3 channels"
        return out
    if not work_dir:
        out["why_none"] = "no work_dir: law L-v 2's second pass cannot run, so no package can pass (fail closed)"
        return out
    from select_by_id import UNTRUSTED
    from story_semantics import quote_data
    exc, tru = {}, {}
    with ThreadPoolExecutor(max_workers=8) as pre:     # L-v 2 + CUTTABLE per moment, before the angles (L-y 3)
        futs = {mid: pre.submit(truth_for, router, m, work_dir, tru) for mid, m in cleared.items()}
        tru.update({mid: f.result() for mid, f in futs.items()})
    tru_v = {mid: lv2_pending(t, lock_check is not None) for mid, t in tru.items()}                          # RULING
    pend = sorted(mid for mid, t in tru_v.items() if t is not tru[mid])          # 143 at selection: kept for the lock
    if pend:
        out["prescreen"]["words_pending_lock"] = {mid: tru[mid].get("disagree") for mid in pend}
        log(f"  RULING 143 AT SELECTION (ruling 159): {len(pend)} moment(s) whose only L-v 2 failure is a word the two "
            f"recognisers read differently go to their line-up's lock pre-check, which settles it: "
            + ", ".join(f"{mid[:8]} {tru[mid].get('disagree')}" for mid in pend)[:600])
    cut_ok = lambda t: bool(t.get("ok")) and (t.get("edges") or {}).get("cuttable") is True
    out["prescreen"]["second_pass"] = {
        mid: "PASS" if cut_ok(t) else ("NOT MEASURED: " + t["error"] if t.get("error") else
                                       "L-v 2 FAIL" if not t.get("ok") else "not cuttable at an edge (ruling C / 7)")
        for mid, t in tru_v.items()}
    cut_soft = {mid: e for mid in cleared if not cut_ok(tru_v.get(mid) or {})     # RULING 137 stage 2a: a sentence
                for e in [soft_edges(tru_v.get(mid) or {})] if e} if soft else {}  # edge at a word boundary flags
    for mid, e in cut_soft.items():
        cleared[mid]["edge_flags"] = e
    if cut_soft:
        out["prescreen"]["soft_edges"] = cut_soft
        log(f"  RULING 137 NEVER EMPTY (stage 2a): {len(cut_soft)} moment(s) whose words match fail CUTTABLE only at a "
            f"sentence edge (the recogniser runs on at a word boundary) stay, flagged: "
            + ", ".join(f"{mid[:8]} {e}" for mid, e in cut_soft.items()))
    cleared = {mid: m for mid, m in cleared.items() if cut_ok(tru_v.get(mid) or {}) or mid in cut_soft}
    out["prescreen"]["cuttable"] = len(cleared)
    log(f"  {len(cleared)} of them pass the second recognition pass and CUTTABLE ({time.time() - t0:.0f} s)")

    def admit(v):                                      # ITEM 3: an extension is a new span: the pool's own rules,
        ok_u, why_u = usable([v], ctx, delivered, optout)   # step A's first screen and the second recogniser's
        if not ok_u:                                   # deterministic check, before its own question
            return False, f"the pool's rules: {str(why_u.get(v['moment_id']) or why_u)[:160]}"
        if lean:                                       # LEAN (2): the exclusion screen's free part on the new span's
            why_ad = ad_read_out([v], sources).get(v["moment_id"])   # own words (an added sentence may be the ad)
            if why_ad and not why_ad.endswith("in the sentence before it"):
                return False, f"the exclusion screen's free part: {why_ad[:160]}"
            if why_ad:                                 # a sponsor sentence before it only: the model judges it with
                v["ad_before"] = why_ad                # the context, as for its parent (ITEM 1)
        got_v, fl_v, _, _ = prescreen(router, [v], sources, ctx, wv, wf, store=store, log=log, cache=step_a_cache,
                                      kind="step_a_first", **fb)
        vid = v["moment_id"]
        if got_v.get(vid) is None or fl_v.get(vid):
            if not (soft and got_v.get(vid) is not None and soft_codes(fl_v.get(vid))):
                return False, "step A: " + ("; ".join(map(str, fl_v.get(vid) or [])) or "no verdict (law L-m)")
            add_flags(v, soft_codes(fl_v[vid]))        # RULING 137 stage 1 in the never-empty pass, as any moment
        a_by[vid] = got_v[vid]
        tv = lv2_pending(truth_for(router, v, work_dir, tru), lock_check is not None)
        if not cut_ok(tv):
            return False, "the second recogniser: " + ("NOT MEASURED" if tv.get("error") else
                                                       "L-v 2" if not tv.get("ok") else "the OUT edge")
        return True, None
    kept, out_edge = out_edges(router, list(cleared.values()), sources, ctx, out_edge_cache, log, delivered, optout,
                               admit=admit, **({"recover": True} if lean else {}))   # ITEM 3: the question, only
    #   after the deterministic
    #   check; LEAN (2): a clip whose thought runs on is extended, re-anchored or shortened inside its bounds
    cleared = {m["moment_id"]: m for m in kept}
    out["out_edge"] = out_edge
    hk = {}
    for mid, m in cleared.items():                     # G17a at the pin stage: which moments may OPEN a medley. In
        m["hook_onset"] = hook_onset_for(m, sources, work_dir, hk)    # turn: a CPU decode of the L-v 2 window each,
                                                                      # already on disk (audit 0155 C2: grok, qwen, glm)
    out["prescreen"]["hook_onset"] = {mid: "PASS" if m["hook_onset"].get("pass") is True else
                                      ("NOT MEASURED: " if not m["hook_onset"].get("measured") else "FAIL: ") +
                                      str(m["hook_onset"].get("why")) for mid, m in cleared.items()}
    trim_cut = {mid: ("NOT MEASURED: " if not t.get("measured") else "FAIL: ") + str(t.get("why"))   # ruling 33 (a):
                for mid, m in cleared.items() if m.get("trimmed_leading")        # the trimmed cut as the render plans
                for t in [m["hook_onset"].get("trim") or {"measured": False, "why": "no trimmed-cut record"}]   # it
                if t.get("pass") is not True}                                    # opens in quiet, at ANY place. Its
    cleared = {mid: m for mid, m in cleared.items() if mid not in trim_cut}     # hook lead decides only whether it
    # may OPEN the medley (hook_onset "pass", need_onset), never whether it may play as a clip (audit 0710 C1, qwen)
    out["prescreen"]["trim_cut"] = trim_cut
    for m in (cleared.values() if soft else ()):          # RULING 146 (2): G17a's quiet before the hook's first word
        h = m.get("hook_onset") or {}                      # is SOFT in the never-empty pass (measured shortfalls only;
        if h.get("measured") is True and h.get("pass") is not True and ONSET_QUIET.search(str(h.get("why") or "")):
            m["hook_onset"] = dict(h, soft=True)          # a cut mid-word or an unmeasured onset stays HARD)
    log(f"  {sum(m['hook_onset'].get('pass') is True for m in cleared.values())} of them can open a medley "
        f"(G17a at the pin stage: genuine quiet before the first onset)")
    for m in cleared.values():                                           # a rating is this build's own (its
        m.pop("hook_rating", None)                                       # cache's), never one carried in; nor is
        m.pop("hook_bar_soft", None)                                     # RULING 137 stage 2b's soft mark
    openers = {mid: m for mid, m in cleared.items() if can_open(m)}      # RULING 59 (a): every one that can open,
    rated, hook_err = hook_ratings(router, list(openers.values()), ctx, wv, wf, cache=hook_cache) if openers else \
        ({}, None)                                                        # each alone (ruling 115), cached
    for mid, m in cleared.items():                                       # (b): the rating gates every opening now
        m["hook_rating"] = rated.get(mid) or {"rating": None, "why": (f"not rated: {hook_err}" if mid in openers else
                                                                      "cannot open (hook eligibility, G17a or the "
                                                                      "render's hook rule)")}
    under = (hook_order([m for mid, m in openers.items() if mid in rated and hook_bar_under(m)]) +    # RULING 137
             hook_order([m for mid, m in openers.items() if hook_unrated(m)]))[:HOOK_SOFT_MAX] \
        if soft else []          # stage 2b: the hook bar is SOFT in the never-empty pass: the best HOOK_SOFT_MAX hooks
    for m in under:              # under it open, flagged; RULING 154 (2): then the openers with NO rating on the bar
        m["hook_bar_soft"] = True
    if under:
        out["prescreen"]["soft_hook_bar"] = {m["moment_id"]: hook_bar_under(m) or hook_unrated(m) for m in under}
        log(f"  RULING 137 / 154 (2) NEVER EMPTY (stage 2b): {len(under)} hook(s) under the calibrated bar or with no "
            f"rating on it open, flagged: " + ", ".join(f"{m['moment_id'][:8]} ({hook_bar_under(m) or hook_unrated(m)})"
                                                        for m in under))
    for m in cleared.values():
        m.pop("visual_hook_block", None)
    rated_open = [m for m in cleared.values() if can_open(m)]              # RULING 70: the hooks that would open,
    see(rated_open)                                                          # seen before any angle is asked
    blocked = {}
    for m in rated_open:
        why_v = "; ".join(w for w in (VP.hook_block(m["visual"]), VP.layout_block(m["visual"])) if w) or None
        #   ruling 93: its own frames, per clip; both reasons when both hold (audit 0003 C1, glm)
        if why_v:
            m["visual_hook_block"] = blocked[m["moment_id"]] = why_v
    sixteen = {}
    if rated_open and not [m for m in rated_open if not m.get("visual_hook_block")]:   # RULING 123 (2): no hook opens
        for m in rated_open:                                                          # both formats: one refused ONLY
            why_c = VP.crop_only(m.get("visual"))                                     # by ruling 93's 9:16 crop opens
            if why_c:                                                                 # a package sealed 16:9 only
                m.pop("visual_hook_block", None)
                blocked.pop(m["moment_id"], None)
                m["visual"] = dict(m["visual"], formats=["16x9"])                     # sealed: package_pin.formats
                m["sixteen_nine_only"] = sixteen[m["moment_id"]] = why_c
    for m in (rated_open if soft else ()):                # RULING 146 (1): a hook refused only by the show's own
        if m.get("visual_hook_block") and soft_graphics(m):    # graphics opens a package sealed 16:9 only, flagged
            m.pop("visual_hook_block", None)
            blocked.pop(m["moment_id"], None)
            m["sixteen_nine_only"] = sixteen[m["moment_id"]] = "the show's own on-screen graphics (ruling 146 (1))"
    out["visual"] = out_visual
    if rated_open:
        log(f"  visual (ruling 70): {len(rated_open)} hook(s) seen, {len(blocked)} may not open"
            + (f" ({'; '.join(f'{k}: {v[:90]}' for k, v in blocked.items())})" if blocked else "")
            + f" ({time.time() - t0:.0f} s)")
    best = [hook_line(m, ctx) for m in hook_order([m for mid, m in openers.items() if mid in rated])[:3]]
    import hook_bar as HB
    live, live_why = _live_bar()                         # RULING 115: the calibrated bar, named in every build line
    out["hook_pool"] = {"can_open": len(openers), "rated": len(rated), "error": hook_err, "bar": HB.text(live),
                        "bar_floors": (live or {}).get("floors"), "bar_sha256": (live or {}).get("sha256"),
                        "bar_invalid": live_why,
                        "ratings": {mid: rated[mid] for mid in sorted(rated)}, "best": best,
                        "passing": [m["moment_id"] for m in hook_order([m for m in cleared.values() if can_open(m)])],
                        "visual_blocked": blocked,
                        **({"sixteen_nine_only": {"hooks": sixteen, "note": "no hook passes for both formats: a hook "
                            "refused only by ruling 93's 9:16 crop opens a package sealed formats ['16x9'] (ruling "
                            "123 (2))"}} if sixteen else {})}
    log(f"  hooks (ruling 59): {len(openers)} can open, {len(rated)} rated, {len(out['hook_pool']['passing'])} pass "
        f"{HB.text(live)}" + (f" [{live_why}]" if live_why else "") + (f"; NOT RATED: {hook_err}" if hook_err else "")
        + f" ({time.time() - t0:.0f} s)")
    if not out["hook_pool"]["passing"]:                                  # (d): no line-up is paid for
        on_bar = [m for mid, m in openers.items() if mid in rated and (hook_own(m) or {}).get("passes")]
        #   RULING 122 (3): a hook that passes the bar and is refused only by its own frames (rulings 70 / 93) is
        #   named with that reason; the line never blames the bar for it (builds 52-54 did)
        out["why_none"] = ("no hook in the pool (ruling 59 d): " + (
            (f"{len(on_bar)} of the {len(openers)} moments that can open pass {HB.text(live)}, and the visual check "
             f"(rulings 70 / 93) refuses each as an opener: " + "; ".join(
                 f"{m.get('channel_name')} {m['moment_id']}: {blocked.get(m['moment_id'], 'not seen')}" for m in on_bar)
             if on_bar else
             f"none of the {len(openers)} moments that can open passes {HB.text(live)}") +
            (f" ({len(openers) - len(rated)} not rated: {hook_err})" if hook_err else "") + "; the best: " +
            "; ".join(f"{b['channel']} {b['rating']} (scroll {b['scroll']}, alone {b['alone']}, setup {b['setup']}): "
                      f"{b['why']}" for b in best) if openers else
            "no cleared, cuttable moment can open (hook eligibility, G17a, the render's hook rule)"))
        return out
    def held_log():
        """RULING 102 / C: the held lines, a provider's no-answer and a refusal for money apart."""
        h, bg, lr = out["prescreen"]["held_102"], out["prescreen"]["budget_102"], out["prescreen"]["last_resort_87"]
        if h["first"] or h["second"] or lr:
            log(f"  RULING 102: held for this build (no leg answered; retried next build): {len(h['first'])} at the "
                f"first screen, {len(h['second'])} at the second {h['second']}; the local judge (ruling 87's last "
                f"resort) gave {len(lr)} step-A verdict(s): {sorted(lr)}")
        if bg["first"] or bg["second"]:
            log(f"  C: step A refused FOR MONEY (the spend stop or the completion reserve; budget_refused, never a "
                f"provider's no-answer): {len(bg['first'])} at the first screen, {len(bg['second'])} at the second "
                f"{bg['second']}")

    def second_ok(mid):
        """A: second_holds on this build's verdicts."""
        return second_holds(router, mid, a_first, a_two, soft_two, soft)

    def second_for(segs_):
        """A + B: the second vendor's step A for a line-up that passed its join table and its clips-alone verdict: ONE
        call (second_screen: the same prompt, chain and off-vendor rule) on its segments that hold none. A segment
        judged before is read from the step-A cache (B: the same words, cut, context, prompt version, by a model of
        this chain), never paid again; a FAIL is cached as a FAIL; no answer and a refusal for money are never cached.
        -> None when every segment holds one (second_ok); else ({moment id: why}, refused for money)."""
        need = {m["moment_id"]: m for m in segs_ if not second_ok(m["moment_id"])}
        call = {"lineup": [m["moment_id"] for m in segs_], "asked": sorted(need)}
        if need:
            two_, f2_ = second_screen(router, need, a_first, sources, ctx, log=log, cache=step_a_cache,
                                      batch=len(need))       # ONE call for the line-up (per first verdict's vendor)
            soft2_ = soft_second(need, two_, f2_) if soft else {}
            for mid in need:
                if mid in two_:
                    a_two[mid] = two_[mid]
                    sv[mid] = f"PASS ({two_[mid][1].get('backend')})"
                elif mid in soft2_:
                    soft_two[mid] = soft2_[mid]
                    sv[mid] = "SOFT (ruling 137 stage 2a, flagged): " + ", ".join(soft2_[mid])
                else:
                    why_ = f2_.get(mid) or [f"{HELD}: no second verdict (law L-m); held for this build, retried next "
                                            f"build"]
                    off_fail[mid] = why_
                    sv[mid] = (("BUDGET: " if is_budget(why_) else "HELD: " if is_held(why_) else "FAIL: ") +
                               "; ".join(why_))
            for k_, ids_ in zip(("held_102", "budget_102"), held_and_budget(off_fail, need)):
                out["prescreen"][k_]["second"] = sorted(set(out["prescreen"][k_]["second"]) | set(ids_))
            call["result"] = {mid: sv[mid][:200] for mid in need}
            log(f"  A: the deferred second-vendor step A on line-up {call['lineup']}: " +
                "; ".join(f"{mid[:8]} {sv[mid][:70]}" for mid in sorted(need)))
        out["prescreen"]["deferred_second"]["calls"].append(call)
        bad = {m["moment_id"]: sv.get(m["moment_id"], PENDING) for m in segs_ if not second_ok(m["moment_id"])}
        return (bad, any(is_budget(off_fail.get(mid)) for mid in bad)) if bad else None

    def seal_refusal(pk_):
        """A: THE SEAL REFUSES (on the lean path) unless every segment of THIS line-up, its opener first, holds its
        second-vendor verdict (seal_second_refusal). -> why, or None."""
        return seal_second_refusal(router, pk_.get("segments"), a_first, a_two, soft_two, soft, sv) if lean else None

    par["used"] = prewarm_used(router, cleared, a_by, pre_by)    # ruling 101: the confirm-ahead verdicts it reads
    a_first = dict(a_by)                                  # A: each moment's FIRST verdict: the second is off it
    sv = out["prescreen"]["second_vendor"] = {}
    if lean:                                              # A (the owner, 15:55 ET Nov 25): the second vendor's step A
        a_two, off_fail, soft_two = {}, {}, {}            # is NOT asked before the line-up; every moment is PENDING
        sv.update({mid: PENDING for mid in cleared})      # until a line-up selects it (second_for); never a pass
        out["prescreen"]["deferred_second"] = {"calls": [], "lineups": 0, "max_lineups": DEFERRED_LINEUPS_MAX}
        log(f"  {len(cleared)} of them clear step A from the first vendor; the second vendor's step A is PENDING for "
            f"each (A: asked once for a line-up's segments when it passes its join table and clips-alone verdict; "
            f"pending is never a pass) ({time.time() - t0:.0f} s)")
    else:
        a_two, off_fail = second_screen(router, cleared, a_by, sources, ctx, log=log,
                                        cache=step_a_cache)              # ORDER 06:22 item 45
        sv.update({mid: f"PASS ({a_two[mid][1].get('backend')})" if mid in a_two else
                   ("BUDGET: " if is_budget(off_fail.get(mid)) else "HELD: " if is_held(off_fail.get(mid))
                    else "FAIL: ") + "; ".join(off_fail.get(mid) or ["no second verdict"]) for mid in cleared})
        out["prescreen"]["held_102"]["second"], out["prescreen"]["budget_102"]["second"] = \
            held_and_budget(off_fail, cleared)            # C: refused for money is budget, never "no answer"
        out["prescreen"]["last_resort_87"] = {mid: last_resort_of(a_two[mid]) for mid in sorted(a_two)    # RULING 102
                                              if last_resort_of(a_two[mid])}
        soft_two = soft_second(cleared, a_two, off_fail) if soft else {}   # RULING 137 stage 2a: flagged, kept
        if soft_two:
            out["prescreen"]["soft_second"] = soft_two
            log(f"  RULING 137 NEVER EMPTY (stage 2a): {len(soft_two)} moment(s) the second family refused for soft "
                f"codes only stay, flagged: " + ", ".join(f"{mid[:8]} {c}" for mid, c in soft_two.items()))
        cleared = {mid: m for mid, m in cleared.items() if mid in a_two or mid in soft_two}
        log(f"  {len(cleared)} of them clear step A from both vendors too (order 06:22 item 45: whichever vendor "
            f"writes, a verdict off it exists) ({time.time() - t0:.0f} s)")
    held_log()
    if len({m["channel_id"] for m in cleared.values()}) < 3:
        out["why_none"] = (f"{len(cleared)} cleared moments pass the second pass, CUTTABLE and step A from " +
                           ("the first vendor (the second pending, A)" if lean else "both vendors") +
                           ", from fewer than 3 channels")
        return out
    passing = hook_order([m for m in cleared.values() if can_open(m)])    # ruling 59: the passing hooks still
    if not passing:                                                        # cleared after the second screen
        out["why_none"] = ("no hook in the pool (ruling 59 d): every hook that passed the calibrated bar failed the "
                           "second vendor's step A: " + "; ".join(out["prescreen"]["second_vendor"].get(mid, "?")
                                                                    for mid in out["hook_pool"]["passing"]))
        return out
    clips = "\n".join(f'id={m["moment_id"]} | {_name(m, ctx)} | {m["duration_s"]:.1f} s{placement(m)} | '
                      f'"{quote_data(m["text"], 600)}"'
                      for m in sorted(cleared.values(), key=lambda m: (-m["rank_score"], m["moment_id"])))
    offered = passing[:max_angles]                      # RULING 64: an angle for each passing hook (k at most)
    hooks_txt = lambda hs: "\n".join(f'id={m["moment_id"]} | ' + ("not rated on its own job (ruling 154 (2))"
                                     if hook_own(m).get("unrated") else f'rated {hook_own(m)["rating"]} on its own job') +
                                     f': "{quote_data(m["hook_rating"].get("why") or "", 200)}"' for m in hs)
    per = max(1, max_angles // len(offered))
    lo, hi = medley_content_range()
    angles, angle_reply, errs = None, None, []
    cand_segs = None
    stories, s_angles, s_writers = [], [], (set(), set())
    if candidate is None and stories_path:           # RULING 118 (4): STORY-FIRST LINE-UPS, ahead of the angle writer
        stories, out["stories"] = read_stories(stories_path)
        stories = in_pool_ids(stories, cleared, ledger_aliases)   # the file's ledger ids -> this build's ids
        pool_lids = {(m.get("mined") or {}).get("ledger_moment_id") for m in moments} - {None}
        alias = ledger_aliases or {}
        out["stories"]["matched"] = [{"story_id": s["story_id"], "ledger_ids": len(s["ledger_ids"]),
                                      "in_pool": sum(1 for x in s["ledger_ids"] if x in pool_lids or
                                                     alias.get(x) in pool_lids),
                                      "cleared": len(s["moment_ids"])} for s in stories]
        out["stories"]["aliases"] = len(alias) if ledger_aliases is not None else "not supplied"
        if stories and not any(r["in_pool"] for r in out["stories"]["matched"]):     # audit 1325 C1 (mimo): never
            out["stories"]["warning"] = ("NO ID OF THE STORIES FILE NAMES A MOMENT OF THIS BUILD'S POOL: an id "  # silent
                                         "mismatch? story-first cannot fire")
            log(f"  RULING 118 (4): {out['stories']['warning']}")
        s_angles, out["stories"]["angles"] = story_angles(stories, cleared, passing, max_angles)
        if s_angles:                                  # law L-x: the grouping models chose the story's moments
            s_writers = story_writers(router, out["stories"].get("models"))
        log(f"  RULING 118 (4): {len(stories)} story(ies) read, {len(s_angles)} story angle(s)"
            + ("" if out["stories"]["read"] else f" (no stories: {out['stories']['why']})"))
    by_story = {s["story_id"]: s["moment_ids"] for s in stories}
    if candidate is not None:                         # RULING 66 (13:18): A PASSED LINE-UP IS KEPT: its own angle and
        cand_segs, why_c = candidate_lineup(router, candidate, cleared, ctx.now)   # line-up; no angle is asked for
        out["candidate"] = {"source": candidate.get("source"), "index": candidate.get("index"),
                            "lineup": list(candidate["lineup"]), "closed": why_c,
                            "fresh": bool(candidate.get("write_seed"))}
        if why_c is not None:
            out["candidate"].update(result=why_c, **{"class": "clip"})
            out["why_none"] = f"ruling 66: the candidate is closed: {why_c}"
            log(f"  {out['why_none']}")
            return out
        from types import SimpleNamespace
        b = router.backends[candidate["angle_backend"]]
        angles = [dict(candidate["angle"])]
        angle_reply = SimpleNamespace(backend=candidate["angle_backend"], vendor=b.vendor, family=b.family,
                                      tried=[list(x) for x in candidate.get("angle_tried") or []])
    no_writer = lean and candidate is None and bool(s_angles)   # LEAN (4): the story carries its own angle
    if no_writer:                                     # (the owner's assignment, issue 4: "The existing story-first path
        from types import SimpleNamespace             # still invokes the angle writer even when story-specific angles
        wname = next((n for n in router.chain("angle_write") if n in router.backends and   # exist"): the writer is not
                      n not in (getattr(router, "down", None) or {})), None)                # called. The lines are
        wb = router.backends.get(wname)               # written down the writer chain's first back-end that answers, as
        angles, angle_reply = [], SimpleNamespace(backend=wname, vendor=getattr(wb, "vendor", None),   # the angle's
                                                  family=getattr(wb, "family", None), tried=[])   # would be (ruling 85);
        out["angle_writer"] = (f"not asked (lean (4)): {len(s_angles)} story angle(s) carry their own angle; the "
                               f"lines go to {wname}")   # every verdict avoids it and the grouping models (L-x)
    for seed in ((7, 8) if candidate is None and not no_writer else ()):   # one re-ask on an out-of-contract reply
        r = None                                                         # (never served again)
        try:
            r = router.call("angle_write", ANGLE_PROMPT.format(note=UNTRUSTED.replace("<sentences>", "the quotes"),
                                                               clips=clips, hooks=hooks_txt(offered), per=per,
                                                               k=max_angles, lo=lo, hi=hi), 3000, seed,
                            deadline_s=WRITER_DEADLINE_S)
            got = check_angles(json.loads(r.text.strip()), cleared, max_angles,
                               hooks={m["moment_id"] for m in offered})                  # ruling 59 (c)
            angles, angle_reply = allot(got, per), r            # ruling 64: at most `per` per hook
            if len(angles) < len(got):
                out["angle_allotment"] = {"dropped": [a["angle"] for a in got if a not in angles], "per": per}
            break
        except Exception as e:
            if r is not None:
                router.reject(r)
            errs.append(f"{type(e).__name__}: {str(e)[:200]}")       # every reason, the first one too
            out["why_none"] = "no readable angles: " + "; then ".join(errs)
    if not angles and not no_writer:                  # RULING 118 (4): the story angles go with the writer's only:
        return out                                    # its back-end keeps every write on its gateway (ruling 85)
    out.pop("why_none", None)
    missing = [m for m in offered if m["moment_id"] not in {a["hook"] for a in angles}] \
        if candidate is None and not no_writer else []   # LEAN (4): no follow-up writer call either
    if missing and len(angles) < max_angles:            # RULING 64: a passing hook left without an angle is asked
        k2, r = max_angles - len(angles), None          # for, once, written for exactly those hooks (12:00)
        try:
            r = router.call("angle_write", ANGLE_PROMPT.format(note=UNTRUSTED.replace("<sentences>", "the quotes"),
                                                               clips=clips, hooks=hooks_txt(missing),
                                                               per=max(1, k2 // len(missing)), k=k2, lo=lo, hi=hi),
                            3000, 9, deadline_s=WRITER_DEADLINE_S)
            more = allot(check_angles(json.loads(r.text.strip()), cleared, k2,
                                      hooks={m["moment_id"] for m in missing}), max(1, k2 // len(missing)))
            angles = angles + more
            out["angle_follow_up"] = {"hooks": [m["moment_id"] for m in missing], "angles": len(more),
                                      "backend": r.backend}
        except Exception as e:                          # never the build: the hooks that have angles go on
            if r is not None:
                router.reject(r)
            out["angle_follow_up"] = {"hooks": [m["moment_id"] for m in missing],
                                      "error": f"{type(e).__name__}: {str(e)[:200]}"}
    def first_fresh(a):                                   # ruling 57: the angles whose first line-up holds a clip
        segs = lineup_for(a, cleared, need_onset=True, need_stand_alone=True, now=ctx.now, hook_only=True)  # <= FRESH_H
        return bool(segs) and fresh_key(segs, ctx.now)[0]                                              # old go first
    hrank = {m["moment_id"]: (-hook_own(m)["rating"], -sum(m["hook_rating"].get(k) or 0 for k in HOOK_PARTS))
             for m in passing}                            # ruling 59 (c): the best hook first, then ruling 57's
    order = lambda a: (hrank[a["hook"]], not first_fresh(a))
    angles = sorted(s_angles, key=order) + sorted(angles, key=order)   # RULING 118 (4): the story angles first; then
    # ruling 57's freshness; stable: the writer's
    # order within each
    out["angles"] = [{"angle": a["angle"], "moments": a["moments"], "hook": a["hook"],
                      **({"story": a["story"]} if a.get("story") else {})} for a in angles]
    out["angle_backend"], out["angle_tried"] = angle_reply.backend, [list(x) for x in angle_reply.tried]   # ruling 5
    writers_v = {angle_reply.vendor} | s_writers[0]   # RULING 118 (4): and the stories file's grouping models (L-x)
    writers_f = {angle_reply.family} | s_writers[1]
    if s_angles:
        out["stories"]["writers"] = {"vendors": sorted(s_writers[0]), "families": sorted(s_writers[1])}

    def pin_last_resort(pk):
        """RULING 102: the pin's record of the local judge's step-A verdicts on its clips (either screen's), by label."""
        return last_resort_note({sg["label"]: ", ".join(last_resort_of(a_two.get(sg["moment_id"])))
                                 for sg in pk["segments"] if last_resort_of(a_two.get(sg["moment_id"]))})

    def off_writers(mid):
        """ORDER 06:22 item 45: the moment's passing step-A verdict from a back-end off every writer's vendor and
        family so far, else None (the re-screen after a write decides, item 44). The FIRST qualifying one in a_two's
        order (the first screen's, then the second's, then any re-screen's): any verdict off the writers satisfies
        L-x, so a later one is never preferred."""
        for a_ in a_two.get(mid, ()):
            b = router.backends.get(a_.get("backend"))
            if b is not None and b.vendor not in writers_v and b.family not in writers_f:
                return a_
        return None
    for mid in cleared:
        a_by[mid] = off_writers(mid) or a_by[mid]
    import providers as P
    ab = router.backends.get(angle_reply.backend)       # every write stays on the angle's GATEWAY (ruling 85: under
    writer_avoid = {P.gateway(router.backends[n]) for n in router.chain("angle_write") if n in router.backends} - \
        {P.gateway(ab) if ab is not None else angle_reply.vendor}   # heimdall_first a family is its own maker, and
    # a write may still fail over deepseek -> qwen as today); the verdicts avoid every writer's maker and family
    log(f"  {len(angles)} story angle(s) from the stories file, the angle writer not asked (lean (4)); the lines go to "
        f"{angle_reply.backend} ({time.time() - t0:.0f} s)" if no_writer else
        f"  {len(angles)} angles from {angle_reply.backend}"
        + (f", the first {len(s_angles)} from the stories file (ruling 118 (4))" if s_angles else "")
        + f" ({time.time() - t0:.0f} s)" if candidate is None else
        f"  ruling 66: the candidate {candidate.get('source')} tried[{candidate.get('index')}] (angle "
        f"{candidate['ai'] + 1} line-up {candidate['n_lineup']}), as judged: its angle from {angle_reply.backend}, "
        f"no angle asked ({time.time() - t0:.0f} s)")
    doomed = set()                                         # moments a per-moment gate dropped: out of every angle

    def over_budget(ai):
        """The SEARCH budget (ruling 41, 04:58): a build may spend $3.00 vendor-reported searching ($10.00 estimate
        ceiling), inside SEARCH_WALL_S. Checked before every line-up and every write. -> the stop record (it ends the
        build), or None. Ruling 5's 15 min / $1.50 is per PACKAGE delivered: package_over()."""
        used_s = time.time() - t0
        est, rep = (a - b for a, b in zip(_spent(spend), usd0))
        if used_s <= SEARCH_WALL_S and rep <= SEARCH_USD_REPORTED and est <= SEARCH_USD_ESTIMATE:
            return None
        out["why_none"] = (f"stopped in angle {ai + 1} of {len(angles)}: the search spent {used_s:.0f} s of "
                           f"{SEARCH_WALL_S:.0f} s / ${rep:.2f} of ${SEARCH_USD_REPORTED:.2f} reported / ${est:.2f} of "
                           f"the ${SEARCH_USD_ESTIMATE:.2f} estimate ceiling (ruling 41, 04:58)")
        out["budget_stop"] = {"seconds": round(used_s, 1), "usd_reported": round(rep, 4), "usd_estimate": round(est, 4),
                              "angles_tried": ai + 1, "angles": len(angles)}
        return out["budget_stop"]

    def package_over(line):
        """Ruling 5 (22:40) as ruling 41 reads it: per PACKAGE delivered, 15 min wall and $1.50 reported (the $5
        estimate ceiling), counted from the moment its own line-up's clips-alone verdict is requested, that call
        included (line = (time, spend then)). Checked before every write. -> why this line-up stops (the search goes
        on), or None."""
        l_s = time.time() - line[0]
        l_est, l_rep = (a - b for a, b in zip(_spent(spend), line[1]))
        if l_s <= BUDGET_WALL_S and l_rep <= BUDGET_USD_REPORTED and l_est <= BUDGET_USD_ESTIMATE:
            return None
        return (f"this line-up's package spent {l_s:.0f} s of {BUDGET_WALL_S:.0f} s / ${l_rep:.2f} of "
                f"${BUDGET_USD_REPORTED:.2f} reported / ${l_est:.2f} of the ${BUDGET_USD_ESTIMATE:.2f} estimate (ruling 5, "
                f"per package delivered: ruling 41)")

    def nv_order(angle, segs, med, dropped):
        """THE NO-VOICE LINE-UP, decided by code before any paid call (ruling 3; the orchestrator's 07:30 ruling (A):
        "the no-voice shape is one shape whatever removed the takeaway"): the clips-alone verdict measured with every
        join followable; the line-up's OWN clips when they meet the seconds with no VO line; else ONE more clip of the
        angle, in the proposer's order, that lands them under the line-up rules (never the registry's line-up, ruling
        66). -> {"order", "added", "why_not", "registered_skipped"}; order None when no no-voice line-up exists."""
        nv_lo, nv_hi = RUNTIME_S[0] - FINAL_TAIL_S, RUNTIME_S[1] - FINAL_TAIL_S
        plan = {"order": None, "added": None, "why_not": None, "registered_skipped": []}
        if med.get("measured") is not True or med.get("flagged") != []:     # audit 2240 C1 (qwen, glm): its own guard
            return dict(plan, why_not="the clips-alone verdict is not a measured pass with every join followable")
        content = sum(m["duration_s"] for m in segs)
        if content > nv_hi:
            return dict(plan, why_not=f"{content:.1f} s of clips: over {nv_hi:.1f} s with no VO line")
        if content >= nv_lo:
            return dict(plan, order=list(segs))
        pos = {m_: i for i, m_ in enumerate(angle["moments"])}
        chans = {m["channel_id"] for m in segs}               # "the packager may add a clip"
        for mid in angle["moments"]:
            m = cleared.get(mid)
            if m is None or m in segs or mid in dropped or mid in doomed or m["channel_id"] in chans or \
                    not (m.get("eligibility") or {}).get("clip", {}).get("ok"):
                continue
            cand = [segs[0]] + sorted(segs[1:] + [m], key=lambda x: pos.get(x["moment_id"], 99))
            if len(cand) - 1 > LY_CLIPS[1] or [x for x in cand[1:-1] if x["duration_s"] < SHORT_CLIP_S] or \
                    sum("price_prediction" in x.get("risk", []) for x in cand) > PRICE_PREDICTIONS_MAX or \
                    sum(bool(x.get("trimmed_leading")) for x in cand) > TRIMMED_PER_LINEUP_MAX or \
                    not nv_lo <= sum(x["duration_s"] for x in cand) <= nv_hi:
                continue
            if tuple(x["moment_id"] for x in cand) in held_map:   # ruling 66: the registry's, never this search's
                plan["registered_skipped"].append(held_map[tuple(x["moment_id"] for x in cand)]["key"])
                continue
            return dict(plan, order=cand, added=mid)
        return dict(plan, why_not=(f"{content:.1f} s of clips and no one clip of the angle lands {nv_lo:.1f}-{nv_hi:.1f} s"
                                   + (f" (ruling 66: {plan['registered_skipped']} left to the registry)"
                                      if plan["registered_skipped"] else "")))

    def no_voice(angle, segs, med, last, exception, dropped, rec, ai, n_lineup, value=None, plan=None):
        """THE NO-VOICE SHAPE: the package ships with NO VO line, clips back to back and the sign-off; it is not
        dropped. Ruling 3 (22:40): the takeaway failed its gates twice; RULING 91 (value = the value verdict the
        takeaway lost): its value verdict said no. The orchestrator's 07:30 ruling (A): "one shape whatever removed the
        takeaway": the line-up is nv_order's (its own clips, or the added clip when the seconds need it); a line-up
        with an added clip is judged on the clips alone again, and every clip gate runs on every clip. The title and
        caption are the latest write's and go through every gate again. 07:30 (C): when ONLY the caption fails (its
        cheap gates, or its verdict with context integrity passing: ruling 65's own trigger), ruling 65 (b)'s fixed
        caption is used, as there (fixed_caption_gates, caption_fallback true); a failing title still holds (65 c).
        The record names the ruling and, for 91, carries the verdict. plan: the nv_order() result the caller already
        decided on (the value-loss branch passes its own, so the decision and what is built are one object; audit 0734
        C2, grok and glm); None computes it here (ruling 3's path). -> a package, or None (rec["no_voice"] why)."""
        rec["no_voice"] = note = {"tried": True, "ruling": 3 if value is None else 91}
        plan = plan if plan is not None else nv_order(angle, segs, med, dropped)
        if plan["registered_skipped"]:
            note["registered_skipped"] = plan["registered_skipped"]
        if plan["order"] is None:
            note["why_not"] = plan["why_not"]
            return None
        order, added, nv_med = untouched(plan["order"]), plan["added"], med   # RULING 163 (2): the lock is asked on
        #   the transcript's words, as for any clip; what it corrects is judged again (rejudge_heard)
        if added is not None:                                # its new line-up, judged on the clips alone again
            ok2, nv_med = medley(router, list(plan["order"]) if lean else order, ctx, writers_v,   # LEAN (1): on the
                                 seed=50 + n_lineup + 10 * ai, writer_family=writers_f)          # final words
            note["medley"] = nv_med
            if not ok2 or nv_med["flagged"]:
                note["why_not"] = "the line-up with the added clip fails on the clips alone (or has a join to bridge)"
                return None
        why_nv = ("the takeaway failed its gates in both writes; ruling 3 (22:40) ships the clips back to back with "
                  "the sign-off only") if value is None else \
            ("ruling 91: the takeaway did not earn its place (its value verdict: " +
             (", ".join(f"{k} {value.get(k)}" for k in ("adds", "no_restate", "missed", "short"))
              if value.get("measured") else "no verdict") +
             f"; {str(value.get('why') or '')[:200]}); L-y's no-voice shape (one shape, 07:30 (A)) ships the clips back "
             f"to back with the sign-off only" + (f", one clip added ({added})" if added else ""))
        fields = {"takeaway": None, "bridge": None, "bridge_after": None, "title": last["title"],
                  "caption": last["caption"], "type": "moments", "angle": angle["angle"], "style": "medley, no voice",
                  "supply_exception": exception,
                  "no_voice": {"why": why_nv, "added_clip": added, "lineup_before": [m["moment_id"] for m in segs],
                               **({"value": {k: value.get(k) for k in ("text", "ok", "measured", "adds", "no_restate",
                                                                       "missed", "short", "why", "words", "backend")}}
                                  if value is not None else {})}}
        nv_pre = None
        if lock_check is not None:                         # RULINGS 68 / 72: its own line-up; RULING 130 (2): FIRST,
            try:                                           # before its vision checks are paid
                nv_pre = lock_check(order)
            except Exception as e:                        # noqa: BLE001  audit 1744 C1: no verdict, never a pass
                nv_pre = LP.failed(e)
        if nv_pre is not None and not nv_pre.get("ok"):
            note["why_not"] = f"ruling 68 / 72: the render's lock: {nv_pre.get('error') or 'a clip holds'}"[:400]
            if nv_pre.get("error") or not nv_pre.get("segments"):
                out["lock_stop"] = note["why_not"]        # no verdict: the search stops, as for a voiced line-up
            return None
        if nv_pre is not None and lean and lock_settled(plan["order"], nv_pre):
            order = list(plan["order"])                   # LEAN (1): judged on these words already (lock_first)
            note["lock_settled"] = True
        elif nv_pre is not None:                          # RULING 163 (2)(b): its corrected clips, judged again
            order, why_h, nv_med = rejudge_heard(order, nv_pre, note, nv_med, 50 + n_lineup + 10 * ai)
            if why_h:
                note["why_not"] = why_h
                return None
        see(order)                                        # RULING 70: the added clip is seen too
        vbad = {m["moment_id"]: VP.layout_block(m.get("visual")) for m in order      # ruling 93 (not measured
                if VP.layout_block(m.get("visual")) and not (m is order[0] and opens_16x9(m))   # included, law L-m)
                and not (soft and soft_graphics(m))}      # RULING 146 (1): the show's own graphics, 16:9 only
        if vbad:
            note["why_not"] = ("rulings 70 / 93: " + "; ".join(f"{k}: {v}" for k, v in vbad.items()))[:400]
            return None
        pk = assemble_medley([m["moment_id"] for m in order], cleared, fields, ctx, "medley (L-y), no voice")
        pk["medley"] = nv_med
        cheap, det, dup, rt_ok, r4_res = cheap_checks(pk, a_by, levels, ctx.now)
        if cheap and lone_slot(cheap) != "caption":          # 07:30 (C): only the caption failing alone goes on
            note["why_not"] = f"cheap gates: {sorted({v['rule'] for v in cheap})}"
            note["violations"] = cheap
            return None
        with ThreadPoolExecutor(max_workers=8) as nv_pool:
            bg2 = {m["moment_id"]: (nv_pool.submit(exclusion_for, router, m, sources, exc),
                                    nv_pool.submit(truth_for, router, m, work_dir, tru)) for m in order}
            got = {mid: (f[0].result(), f[1].result()) for mid, f in bg2.items()}
            nv_lv = lock_verdicts(nv_pre, order)            # RULING 143 at selection, as a voiced line-up
            got = {mid: (e, lv2_settled(t, nv_lv.get(mid))) for mid, (e, t) in got.items()}
            if any(e.get("verdict") != "keep" or not t.get("ok") or (t.get("edges") or {}).get("cuttable") is not True
                   for e, t in got.values()):
                note["why_not"] = "a clip fails exclusion, the second pass or CUTTABLE"
                return None
            fid, cx = paid_gates(router, pk, sources, a_by, levels, ctx.now, writers_v, writers_f, nv_pool)
        fixed = None                                       # fid and cx are bound: every exit above returns None
        if cheap or not fid["ok"] or not cx["ok"]:         # ruling 65's own trigger: context integrity must pass on
            if not (cx["ok"] and fid.get("measured") and lone_slot(cheap + fid["violations"]) == "caption"):   # its own
                note["why_not"] = "the title / caption fail VO fidelity or context integrity" + \
                    (f" (cheap gates: {sorted({v['rule'] for v in cheap})})" if cheap else "")
                note["violations"] = cheap + fid["violations"] + cx["violations"]
                return None
            refused = [{k: v.get(k) for k in ("rule", "detail")} for v in cheap + fid["violations"]]
            pk, fid, cx, (cheap, det, dup, rt_ok, r4_res), fixed = fixed_caption_gates(   # 07:30 (C): ruling 65 (b)
                router, pk, fields, fid, order, cleared, ctx, a_by, sources, levels, writers_v, writers_f,
                "the fixed caption on a no-voice path (07:30 (C), ruling 65 b)")
            note["caption_fallback"] = {"refused": refused, "written": fields["caption"]["text"],
                                        "fixed": fixed["text"]}
            if cheap or not fid["ok"] or not cx["ok"]:
                note["why_not"] = "the fixed caption (07:30 (C), ruling 65 b) did not pass its gates"
                note["violations"] = cheap + fid["violations"] + cx["violations"]
                return None
        coh = dict(nv_med, vo_point=None,
                   note=f"no VO line: the clips-alone verdict is the coherence verdict (ruling {note['ruling']})")
        a_lab = {sg["label"]: a_by[sg["moment_id"]] for sg in pk["segments"]}
        pk["gates"] = inventory(fid, dup, rt_ok, r4_res, cx, a_lab, {k: v for k, (v, _) in got.items()},
                                {k: v for k, (_, v) in got.items()}, True, coh, medley=(True, nv_med),
                                shape=ly_shape(pk), style=HS.lint_lines(pk["lines"]), short=runtime_short(pk),
                                hook=(cleared.get(pk["segments"][0]["moment_id"]) or {}).get("hook_onset"),
                                stand=stand_with_soft([cleared[sg["moment_id"]] for sg in pk["segments"]]),
                                visual=[cleared[sg["moment_id"]].get("visual") for sg in pk["segments"]],
                                out_edge=[cleared[sg["moment_id"]].get("out_edge") for sg in pk["segments"]],
                                last_resort=pin_last_resort(pk), soft=soft,   # RULING 102; RULING 137 stage 1
                                who={sg["label"]: sg.get("channel") for sg in pk["segments"]},
                                chan_of={sg["moment_id"]: sg.get("channel") for sg in pk["segments"]},   # 146 (3)   # RULING 138 (3)
                                seg_flags={sg["label"]: (cleared.get(sg["moment_id"]) or {}).get("step_a_flags")
                                           for sg in pk["segments"]},                          # RULING 137 stage 2a
                                mids={sg["moment_id"]: sg["label"] for sg in pk["segments"]},
                                no_line=True)                  # RULING 162 (2): no closing line passed: one flag
        import package_pin
        problems = package_pin.gate_problems(pk["gates"], package_pin.required_gates(pk))
        if problems:
            note["why_not"] = f"a required gate is not exactly PASS: {problems}"
            return None
        pk["models"] = {"angle": angle_source(angle, angle_reply),
                        "writer": "the latest write's title and caption" if fixed is None else
                                  "the latest write's title; the caption is code's fixed line (07:30 (C), ruling 65 b)",
                        "medley": nv_med.get("backend"), "fidelity_verdict": fid.get("backend"),
                        "context": cx.get("backends"), "coherence": nv_med.get("backend")}
        pk["checks"] = {"fidelity": fid, "context": cx, "coherence": coh, "medley": nv_med}
        pk["seconds"] = round(time.time() - t0, 1)
        pk["usd"] = round(_spent(spend)[0] - usd0[0], 4) if spend else None
        if nv_pre is not None:                            # rulings 68 / 72: the texts it seals
            try:
                pk = LP.apply(pk, nv_pre)
            except Exception as e:                        # noqa: BLE001  audit 1744 C1: never a crash, never a pin
                note["why_not"] = f"ruling 68 / 72: {e}"[:400]
                return None
        note["result"] = "PACKAGE"
        log(f"  angle {ai + 1} line-up {n_lineup}: NO-VOICE package, ruling {note['ruling']} ({len(order)} clips, "
            f"{sum(m['duration_s'] for m in order):.1f} s, added {added}) ({time.time() - t0:.0f} s)")
        return pk

    lock_src, renamed = {}, {}                             # LEAN (1): the originals the lock corrected before any
    #   line-up was judged (out of the pool, kept for the lock's own requests), and their ids -> the corrected clips'

    def untouched(ms_):
        """RULING 163 (2): a line-up with each corrected clip (heard()) back on its transcript's words, so the lock
        pre-check is asked as for any clip and its correction is written and judged again (never lost: a lock asked on
        words it corrected itself finds no difference). LEAN (1): an original the lock corrected before coherence is
        out of the pool (lock_src keeps it for this)."""
        return [lock_src.get((m.get("heard") or {}).get("from")) or cleared.get((m.get("heard") or {}).get("from"), m)
                for m in ms_]

    def rejudge_heard(segs_, pre_, rec_, med_, seed_, clips_only=False):
        """RULING 163 (2)(b): the clips of this line-up whose words the lock pre-check corrected (heard()), judged
        AGAIN on the words they say, before any write or verdict: step A on both families (as the pool: the first
        screen off the writers, the second off the first's family; its soft codes flag in the never-empty pass), the
        OUT edge (ruling 162 (1), never extended here: the lock's span stands), the exclusion screen and the second
        pass (L-v 2, CUTTABLE; the lock's own settlement as ruled, lv2_settled), vision (and, for the hook, its
        rating on the calibrated bar and ruling 70's third-person rule), then the line-up's clips-alone verdict. The
        writes, the context checks, fidelity, value and coherence run on them by construction (their segments' text
        and "heard"). -> (the line-up, why it cannot go on or None, the clips-alone verdict to use). A clip that fails
        is out for good under BOTH its ids (doomed)."""
        rows = (pre_ or {}).get("segments") or []
        if not (isinstance(pre_, dict) and pre_.get("ok") is True and len(rows) == len(segs_)):
            return segs_, None, med_
        swap = {i: cm for i, (m, r) in enumerate(zip(segs_, rows)) for cm in [heard(m, r)] if cm is not None}
        if not swap:
            return segs_, None, med_
        cms = list(swap.values())
        try:
            a1, f1, _, _ = prescreen(router, cms, sources, ctx, writers_v, writers_f, n=len(cms), store=None, log=log,
                                     cache=step_a_cache, kind="step_a_first", **first_bounds(router))
        except Exception as e:                            # noqa: BLE001  no verdict is never a pass (law L-m)
            a1, f1 = {}, {cm["moment_id"]: [held_why(e)] for cm in cms}
        c1, _back = cleared_pool(cms, a1, f1, soft)       # RULING 137 stage 1: soft codes back, flagged (copies)
        defer = lean and clips_only                       # A: before any line-up (lock_first) the second is pending
        two, f2 = second_screen(router, c1, a1, sources, ctx, log=log, cache=step_a_cache) if c1 and not defer \
            else ({}, {})
        soft2 = soft_second(c1, two, f2) if soft and not defer else {}
        bad, lv = {}, lock_verdicts(pre_, [swap.get(i, m) for i, m in enumerate(segs_)])
        for i, cm0 in swap.items():
            cid = cm0["moment_id"]
            if cid not in c1:
                bad[cid] = "step A on the corrected words: " + "; ".join(f1.get(cid) or ["no verdict (law L-m)"])
                continue
            if not defer and cid not in two and cid not in soft2:
                bad[cid] = "step A's second family on the corrected words: " + \
                    "; ".join(f2.get(cid) or ["no verdict (law L-m)"])
                continue
            cm = c1[cid]
            swap[i] = cm
            a_by[cid] = a1[cid]
            a_first[cid] = a1[cid]                        # A: the corrected clip's own first verdict
            if cid in two:
                a_two[cid] = two[cid]
            if cid in soft2:                              # RULING 137 stage 2a, flagged: the seal reads it (A)
                soft_two[cid] = soft2[cid]
            if defer:
                sv[cid] = PENDING                         # A: asked when its line-up passes (second_for)
            e_ = exclusion_for(router, cm, sources, exc)
            t_ = lv2_settled(truth_for(router, cm, work_dir, tru), lv.get(cid))
            if e_.get("verdict") != "keep":
                bad[cid] = f"the exclusion screen on the corrected words: {e_.get('why')}"
                continue
            if not t_.get("ok") or (t_.get("edges") or {}).get("cuttable") is not True and not (soft and
                                                                                                 soft_edges(t_)):
                bad[cid] = "the second pass (L-v 2) or CUTTABLE on the corrected words"
                continue
            kept_oe, rec_oe = out_edges(router, [cm], sources, ctx, out_edge_cache, log)   # RULING 162 (1) on its
            #   words; ITEM 3: only after the deterministic edge check above; cached by its own (corrected) text
            v = next((x.get("out_edge") for x in kept_oe if x["moment_id"] == cid), None)
            if not isinstance(v, dict) or v.get("measured") is not True or v.get("complete") is not True:
                bad[cid] = ("the OUT edge of the corrected words (ruling 162 (1)): " +   # an extension moves the
                            str((rec_oe.get("unverified") or {}).get(cid) or (rec_oe.get("refused") or {}).get(cid) or
                                "the thought runs on: the lock's span is never extended here"))[:300]   # lock's span
                continue
            cm["out_edge"] = v
            if i == 0:                                    # the hook: its own rating on the corrected words
                rated, herr = hook_ratings(router, [cm], ctx, writers_v, writers_f, cache=hook_cache)
                cm["hook_rating"] = rated.get(cid) or {"rating": None, "why": f"not rated: {herr}"}
                if soft and (hook_bar_under(cm) or hook_unrated(cm)) and segs_[0].get("hook_bar_soft"):
                    cm["hook_bar_soft"] = True            # RULING 137 2b / 154 (2): as the original opened
            if i == 0 or not clips_only:                  # LEAN (1): before any line-up only the hook is seen now (it
                see([cm])                                 # may not open otherwise); every clip of a line-up that passes
            if i == 0:                                    # is seen before any write (see(segs)), on these words, once
                hb = VP.hook_block(cm.get("visual"))
                if hb:
                    cm["visual_hook_block"] = hb
                if not can_open(cm):
                    bad[cid] = ("the corrected hook may not open: " + (cm.get("visual_hook_block") or
                                str((cm.get("hook_rating") or {}).get("why") or "its rating or the render's hook "
                                                                                 "rule")))[:300]
                    continue
        if clips_only:                                    # LEAN (1): no line-up yet, so no clips-alone verdict: each
            rec_["heard"] = {cm["heard"]["from"]: {"id": cm["moment_id"], "corrected": cm["heard"]["corrected"],   # clip
                                                   **({"out": bad[cm["moment_id"]]} if cm["moment_id"] in bad else {})}
                             for cm in swap.values()}     # stands or falls on its own gates; the line-ups that are
            for cm in swap.values():                      # formed afterwards are judged on these words, once
                if cm["moment_id"] in bad:
                    for x in (cm["moment_id"], cm["heard"]["from"]):
                        dropped.add(x)
                        doomed.add(x)
                else:
                    cleared[cm["moment_id"]] = cm
            log(f"    LEAN (1): the lock corrected {len(swap)} clip(s) before any line-up: " + "; ".join(
                f"{cm['heard']['from'][:8]} ({cm['heard']['corrected'][:80]}): " +
                (f"OUT, {bad[cm['moment_id']][:120]}" if cm["moment_id"] in bad else "judged again on its words, PASS")
                for cm in swap.values()))
            return [swap.get(i, m) for i, m in enumerate(segs_)], None, med_
        if not bad:
            new = [swap.get(i, m) for i, m in enumerate(segs_)]
            ok2, med2 = medley(router, new, ctx, writers_v, seed=seed_, writer_family=writers_f)
            if not ok2 and not med2.get("measured"):      # LEAN (3): NO VERDICT on the corrected words is no failure:
                cls = unmeasured_class(med2.get("error"))    # the clips stay (never doomed), the line-up stays a
                rec_["heard_medley"], rec_["unmeasured"] = med2, cls   # candidate and the search stops (as a lock
                rec_["heard"] = {cm["heard"]["from"]: {"id": cm["moment_id"], "corrected": cm["heard"]["corrected"],   # with
                                                       "not_measured": cls} for cm in swap.values()}   # no verdict)
                log(f"    RULING 163 (2)(b): the lock corrected {len(swap)} clip(s); the clips-alone verdict on the "
                    f"corrected words was NOT MEASURED ({cls}: {str(med2.get('error'))[:160]})")
                return segs_, (f"{cls}: ruling 163 (2)(b): the clips-alone verdict on the words the lock corrected "
                               f"was not measured ({str(med2.get('error'))[:200]}): no editorial verdict")[:500], med_
            if not ok2:
                bad = {cm["moment_id"]: "the clips-alone verdict on the corrected words fails" for cm in swap.values()}
            elif sorted(med2.get("flagged") or []) != sorted((med_ or {}).get("flagged") or []):
                bad = {cm["moment_id"]: "the clips-alone verdict on the corrected words flags other joins"
                       for cm in swap.values()}
        rec_["heard"] = {cm["heard"]["from"]: {"id": cm["moment_id"], "corrected": cm["heard"]["corrected"],
                                               **({"out": bad[cm["moment_id"]]} if cm["moment_id"] in bad else {})}
                         for cm in swap.values()}
        log(f"    RULING 163 (2)(b): the lock corrected {len(swap)} clip(s) from the audio: " + "; ".join(
            f"{cm['heard']['from'][:8]} ({cm['heard']['corrected'][:80]}): " +
            (f"OUT, {bad[cm['moment_id']][:120]}" if cm["moment_id"] in bad else "judged again on its words, PASS")
            for cm in swap.values()))
        if bad:
            for cm in swap.values():
                if cm["moment_id"] in bad:
                    for x in (cm["moment_id"], cm["heard"]["from"]):
                        dropped.add(x)
                        doomed.add(x)
            return segs_, ("ruling 163 (2)(b): judged again on the words the lock corrected: " +
                           "; ".join(f"{k}: {v}" for k, v in bad.items()))[:500], med_
        for cm in swap.values():
            cleared[cm["moment_id"]] = cm
        return new, None, (dict(med2, soft=med_["soft"]) if isinstance(med_, dict) and "soft" in med_ else med2)

    def lock_first(angle, ai):
        """LEAN (1) (the owner's assignment, issue 1: "line-up coherence is evaluated before final audio-lock
        resolution. Corrected speech triggers expensive downstream rejudgment"): the render's lock asked for the
        angle's own moments (its hook first, so it is asked as the hook) BEFORE its join table and any clips-alone
        verdict, as ONE request (lock_check; an answer already on file for the exact span, transcript text, trim and
        rules/decoder is used and nothing is sent: lock_precheck.answer). Then, before any line-up is judged:
          - a clip the lock holds is out (doomed), as at the line-up stage; a held hook ends the angle;
          - a clip the lock corrected (heard()) is judged again on its words, ONCE, by its own gates (rejudge_heard
            clips_only: step A on both families, the exclusion screen, the second pass, the OUT edge; the hook's
            rating and vision): it passes into the pool under its own id in its original's place (the original out
            of the pool, kept for the lock's requests), or it is out for good under both ids;
          - no verdict (an error, no answer in time): nothing changes; the line-up stage asks again.
        Every later verdict (the join table, the clips-alone verdict, the writes, the gates, coherence) is judged on the
        final words, once. -> the angle with its ids renamed."""
        hook = renamed.get(angle["hook"], angle["hook"])
        ids = list(dict.fromkeys([hook] + [renamed.get(x, x) for x in angle["moments"]]))
        ids = [x for x in ids if x in cleared and x not in doomed]
        rec0 = {"angle": ai + 1, "asked": [], "verdicts": {}, "corrected": {}, "held": {}, "out": {}}
        out.setdefault("lock_first", []).append(rec0)
        if hook not in ids:
            rec0["why"] = "its hook is out: nothing asked"
            return dict(angle, hook=hook, moments=[renamed.get(x, x) for x in angle["moments"]])
        req = untouched([cleared[x] for x in ids])        # the transcript's words: what the lock compares
        rec0["asked"] = [m["moment_id"] for m in req]
        try:
            pre0 = lock_check(req)
        except Exception as e:                            # noqa: BLE001  no verdict, never a pass (law L-m)
            pre0 = LP.failed(e)
        rows = pre0.get("segments") or []
        rec0.update(request_id=pre0.get("request_id"), error=pre0.get("error"))
        if len(rows) != len(req):
            rec0["why"] = "no verdict for the request: the line-up stage asks again"
            log(f"  LEAN (1): angle {ai + 1}: the lock gave no verdict before coherence ({str(pre0.get('error'))[:160]})"
                f"; its line-ups ask it again ({time.time() - t0:.0f} s)")
            return dict(angle, hook=hook, moments=[renamed.get(x, x) for x in angle["moments"]])
        rec0["verdicts"] = {m["moment_id"]: r.get("verdict") for m, r in zip(req, rows)}
        held_ = {m["moment_id"]: r.get("why") for m, r in zip(req, rows) if r.get("verdict") == "hold"}
        for k, w in held_.items():                        # the render would hold it: out, under both ids
            for x in (k, renamed.get(k)):
                if x:
                    dropped.add(x)
                    doomed.add(x)
        rec0["held"] = held_
        keep = [i for i, r in enumerate(rows) if r.get("verdict") in ("pass", "adopt")]
        if keep and keep[0] == 0:                         # the hook answered: its line-ups' clips, judged once
            sub = {"ok": True, "segments": [rows[i] for i in keep], "request_id": pre0.get("request_id")}
            rejudge_heard([req[i] for i in keep], sub, rec0, None, 0, clips_only=True)
        else:                                             # no verdict on the hook: nothing is passed on it (law L-m)
            rec0["why"] = ("its hook gave no verdict (" + str(rows[0].get("verdict")) + "): nothing changes; the "
                           "line-up stage asks again")
        for orig, h in (rec0.get("heard") or {}).items():
            if "out" in h:
                rec0["out"][orig] = h["out"]
            elif h["id"] in cleared:                       # the corrected clip takes its original's place
                rec0["corrected"][orig] = h["id"]
                renamed[orig] = h["id"]
                lock_src[orig] = cleared.pop(orig, None) or lock_src.get(orig)
        for s in stories:                                 # RULING 118 (4): a story keeps its corrected clips
            by_story[s["story_id"]] = [renamed.get(x, x) for x in by_story.get(s["story_id"], [])]
        log(f"  LEAN (1): angle {ai + 1}: the render's lock asked before coherence on {len(req)} clip(s): "
            f"{sum(v == 'pass' for v in rec0['verdicts'].values())} pass, {len(rec0['corrected'])} corrected and "
            f"judged again on their words, {len(held_)} held, {len(rec0['out'])} out on their corrected words "
            f"({time.time() - t0:.0f} s)")
        return dict(angle, hook=renamed.get(hook, hook), moments=[renamed.get(x, x) for x in angle["moments"]])

    def lock_settled(judged_, pre_):
        """LEAN (1): the line-up stage's lock answer is the one this line-up was judged on: every clip the lock corrects
        is already its corrected clip in the line-up as judged (lock_first), and no other clip carries corrected words.
        Then nothing is judged again (the clips-alone verdict was made on these words)."""
        rows = (pre_ or {}).get("segments") or []
        if not (isinstance(pre_, dict) and pre_.get("ok") is True and len(rows) == len(judged_)):
            return False
        for m, r in zip(judged_, rows):
            h = m.get("heard") or {}
            sp = r.get("spoken_text")
            if r.get("verdict") == "adopt" and isinstance(sp, str) and \
                    LP.corrected_words(r.get("approved_text") or "", sp):
                if not (h.get("text") == sp == m.get("text") and h.get("was") == r.get("approved_text")):
                    return False
            elif h:
                return False
        return True

    wseed = int((candidate or {}).get("write_seed") or 0)  # ruling 66 (14:02): a candidate's fresh writes
    total = 0                                             # ruling 41: line-ups judged in this build, over every angle
    judged, bad_pairs, spins = {}, set(), 0               # 12:00: verdicts by line-up; ruling 63's unfollowable pairs
    with ThreadPoolExecutor(max_workers=8) as pool:
        for ai, angle in (enumerate(angles) if candidate is None else [(candidate["ai"], angles[0])]):
            dropped, n_lineup, swapped, filled = set(), 0, None, None
            kept, retried, accept_key, accept_soft = [], False, None, None   # RULING 141 (3): the never-empty pass's
            #   kept candidates (soft failures only), and the one retried accepting
            if lean and lock_check is not None and candidate is None:   # LEAN (1): the lock settles the angle's
                angle = lock_first(angle, ai)             # clips' words before any line-up of it is judged
            sel = story_pool(angle, cleared, by_story)    # RULING 118 (4): a story's angle chooses inside its story
            #   (its join table, the fill, every swap; lineup_for and the search choose only among the angle's own and
            #   its join table's moments, so the story holds there by construction)
            jt, a_ratings, ext = {}, {}, angle            # RULING 117: this angle's join table; its clips' ratings
            if candidate is None and angle["hook"] in cleared and angle["hook"] not in doomed:
                jids = join_moments(angle, sel, doomed)  # the moments that CAN be in its line-up
                ext = dict(angle, moments=jids)           # the search's angle: the writer's order first
                jms = [cleared[x] for x in jids]
                jt, jt_err = join_table(router, jms, ctx, writers_v, writers_f, cache=join_cache)
                out.setdefault("join_tables", []).append(
                    {"angle": ai + 1, "moments": [m["moment_id"] for m in jms], "error": jt_err,
                     "pairs": {f"{a} -> {b}": {"followable": x["followable"], "why": x["why"], "cached": x["cached"]}
                               for (a, b), x in jt.items()}})
                log(f"  angle {ai + 1}: join table (ruling 117) {len(jt)} pair(s) of {len(jms)} moments, "
                    f"{sum(x['followable'] is not True for x in jt.values())} not followable"
                    + (f"; NOT ASKED: {jt_err}" if jt_err else "") + f" ({time.time() - t0:.0f} s)")
            if candidate is not None:                     # RULING 66: its own seeds, so its recorded calls are served
                n_lineup, swapped = candidate["n_lineup"] - 1, cand_segs
            while (total < lineups or (soft and kept and not retried)) and not out["packages"] and \
                    not out.get("budget_stop") and not out.get("lock_stop") and not out.get("unmeasured_stop"):
                _phase(router, False)                     # LEAN (5): searching: every paid call leaves the reserve
                if candidate is not None and n_lineup >= candidate["n_lineup"]:
                    break                                 # RULING 66: the candidate alone, never re-lined or swapped
                if over_budget(ai):
                    break
                if total >= lineups:                      # RULING 141 (3): the judged-line-up budget ran out: only the
                    k_ = best_kept(kept)                  # kept candidate's one retry reaches here (the condition above)
                    swapped, retried, accept_key, accept_soft = list(k_["segs"]), True, k_["key"], k_["soft"]
                if swapped is not None:                   # ruling 41: the swapped line-up is judged next
                    segs, swapped = swapped, None
                    exception = supply_exception(segs, ctx)
                else:
                    segs, filled = None, None
                    if jt:                                # RULING 117: chosen by search over the join table
                        found = search_lineups(ext, cleared, jt, frozenset(dropped | doomed), judged, bad_pairs,
                                               a_ratings, lineup_floors("clips_alone", None)[0]["clip"]) or \
                            search_lineups(ext, cleared, jt, frozenset(dropped | doomed), judged, bad_pairs,
                                           a_ratings, lineup_floors("clips_alone", None)[0]["clip"], repeat_ok=True)
                        segs = found[0] if found else None
                        exception = supply_exception(segs, ctx) if segs is not None else None
                if swapped is None and segs is None:      # no table, or the search has nothing: as before
                    segs, exception = lineup_for(angle, cleared, frozenset(dropped | doomed), need_onset=True,
                                                 need_stand_alone=True, now=ctx.now, hook_only=True), None
                    if segs is None:                      # L-y 4: one clip per channel unless the supply forces otherwise
                        segs = lineup_for(angle, cleared, frozenset(dropped | doomed), repeat_ok=True, need_onset=True,
                                          need_stand_alone=True, now=ctx.now, hook_only=True)
                        if segs is not None:
                            exception = supply_exception(segs, ctx)
                    filled = None
                    if segs is None and n_lineup == 0:    # PROPOSAL 1: the angle's own moments form not even its
                        segs, filled = pool_fill(angle, sel, frozenset(dropped | doomed), ctx.now,
                                                 hook_only=True)   # FIRST: the
                        # pool completes it. A re-line after a drop moves on to the next angle, as before
                        exception = supply_exception(segs, ctx) if segs is not None else None
                if segs is None and soft and kept and not retried:   # RULING 141 (3): the search ran out: the best
                    k_ = best_kept(kept)                                # kept candidate, retried once, accepting
                    segs, retried, accept_key, accept_soft = list(k_["segs"]), True, k_["key"], k_["soft"]
                    exception = supply_exception(segs, ctx)
                rec = {"angle": ai + 1, "text": angle["angle"], "lineup": [m["moment_id"] for m in segs] if segs else None,
                       "supply_exception": exception, "attempts": [],
                       **({"pool_filled": filled} if filled else {}),
                       **({"candidate": candidate.get("source")} if candidate is not None else {})}
                out["tried"].append(rec)
                if segs is None:
                    rec["why"] = "no line-up: the hook + 2-4 clips inside the medley's seconds and the channel rules"
                    break
                held = held_map.get(tuple(m["moment_id"] for m in segs))
                if held is not None:                      # RULING 66 (14:02): the registry's line-up, never the search's
                    rec["registered"] = dict(held)
                    rec["why"] = (f"ruling 66: a registered candidate ({held.get('state')}" +
                                  (f" until {held['until']}" if held.get("until") else "") +
                                  f"; {held.get('source')} tried[{held.get('index')}]): the registry tries it, the "
                                  f"search never re-forms it; not judged, nothing written: next angle")
                    log(f"  angle {ai + 1}: {rec['why']} ({time.time() - t0:.0f} s)")
                    break
                n_lineup += 1
                spins += 1
                if spins > 4 * lineups:                   # a guard: free (cached) line-ups never turn forever
                    rec["why"] = "the search kept meeting line-ups already judged: stopped"
                    break
                line = (time.time(), _spent(spend))         # this line-up's package budget counts from here (ruling 41)
                key = tuple(m["moment_id"] for m in segs)
                if key in judged:                           # 12:00: an identical line-up's verdict again, free
                    ok_m, med = judged[key]
                    rec["verdict_again"] = True
                else:
                    ok_m, med = medley(router, segs, ctx, writers_v, seed=7 + n_lineup + 10 * ai,
                                       writer_family=writers_f)
                    judged[key] = (ok_m, med)
                    total += 0 if med.get("replayed") or med.get("cached") else 1   # 12:00: JUDGED line-ups
                if key == accept_key:                       # RULING 141 (3): the kept candidate retried ACCEPTING:
                    ok_m, med = True, dict(med, soft=accept_soft)   # its cached verdict's soft failures are its flags
                    rec["accepted_soft"] = accept_soft
                rec["medley"], rec["medley_ok"] = med, ok_m
                rec["measure"] = ("PASSED" if ok_m else "MEASURED_FAILURE" if med.get("measured") else
                                  unmeasured_class(med.get("error")))   # LEAN (3): never an unmeasured "failure"
                if jt and med.get("measured"):            # RULING 117 (3): the table's joins against the verdict's
                    ids_ = [m["moment_id"] for m in segs]
                    cmp_ = {j: {"table": (jt.get((a, b)) or {}).get("followable"),
                                "verdict": (med.get("joins") or {}).get(j, {}).get("followable")}
                            for j, (a, b) in zip(joins(labels(len(segs))), zip(ids_, ids_[1:]))}
                    rec["join_table_vs_verdict"] = cmp_
                    ag = out.setdefault("join_agreement", {"joins": 0, "agree": 0, "table_unanswered": 0})
                    for x in cmp_.values():
                        if x["table"] is None:
                            ag["table_unanswered"] += 1
                        else:
                            ag["joins"] += 1
                            ag["agree"] += x["table"] == x["verdict"]
                labs_ = labels(len(segs))
                bad_pairs |= {(segs[labs_.index(a)]["moment_id"], segs[labs_.index(b)]["moment_id"])
                              for a, b in (j.split(" -> ") for j in med.get("flagged") or [])}   # ruling 63
                log(f"  angle {ai + 1} line-up {n_lineup} ({len(segs)} clips, "
                    f"{sum(m['duration_s'] for m in segs):.1f} s): clips alone "
                    + (f"{'PASS' if ok_m else 'FAIL'} {med.get('clips')} flagged {med.get('flagged')}"
                       if med.get("measured") or ok_m else f"NOT MEASURED ({rec['measure']}: "
                                                           f"{str(med.get('error'))[:160]})")
                    + f" ({time.time() - t0:.0f} s)")
                labs = labels(len(segs))
                if not ok_m and not med.get("measured"):  # LEAN (3): no verdict is no failure: BUDGET_REFUSED (the
                    rec["why"] = (f"{rec['measure']}: the clips-alone verdict was not measured ("   # spend stop or the
                                  f"{str(med.get('error') or 'no reason recorded')[:220]}): no editorial verdict")[:500]
                    rec["budget"] = True                  # completion reserve), PROVIDER_UNAVAILABLE or UNMEASURED
                    break                                 # (rec["measure"]); the angle ends as before; "budget": a
                    #   registry candidate stays open (candidates' class "budget", as a lock with no verdict)
                if candidate is not None and not ok_m:    # RULING 66: a candidate failing a gate is closed
                    rec["why"] = "ruling 66: the candidate fails its clips-alone verdict now: closed"
                    break
                if soft and candidate is None and key != accept_key and med.get("measured") and \
                        (not ok_m or (question_hook(segs) and joins(labs)[0] in (med.get("flagged") or []))):
                    ks = lineup_soft(segs, med)             # RULING 141 (3): soft failures only: KEPT (the search goes
                    if ks is not None and seg_marks(segs, a_by) + ks["n"] <= chain_cap():   # on, a clean line-up
                        kept.append({"segs": list(segs), "key": key, "soft": ks, "n": seg_marks(segs, a_by) + ks["n"],
                                     "low": min(med["clips"][lb] for lb in labs[1:])})
                        rec["kept"] = ks
                if not ok_m and jt and med.get("measured"):   # RULING 117: the search over the table picks the next
                    floor_ = (med.get("floors") or STANDARD_LINEUP["clips_alone"])["clip"]
                    for lb_, mm in zip(labs[1:], segs[1:]):
                        x = (med.get("clips") or {}).get(lb_)
                        if type(x) is int:
                            a_ratings[mm["moment_id"]] = max(x, a_ratings.get(mm["moment_id"], 0))
                            if x < floor_:                # a clip under this verdict's floor leaves the search
                                dropped.add(mm["moment_id"])
                    found = search_lineups(ext, cleared, jt, frozenset(dropped | doomed), judged, bad_pairs,
                                           a_ratings, floor_) or \
                        search_lineups(ext, cleared, jt, frozenset(dropped | doomed), judged, bad_pairs, a_ratings,
                                       floor_, repeat_ok=True)
                    if found:
                        swapped = found[0]
                        rec["why"] = (f"ruling 117: the clips alone fail ({med.get('clips')}, flagged "
                                      f"{med.get('flagged')}): the join table's search gives the next line-up "
                                      f"{[m['moment_id'] for m in swapped]}")
                        continue
                if not ok_m:                              # L-y 2 / 3: pick clips that sit together
                    by_lab = dict(zip(labs, segs))
                    cl = med.get("clips") or {}
                    if last_clip_only(segs, med) and len(segs) - 1 > LY_CLIPS[0] and \
                            lineup_ok(segs[:-1], repeat_ok=exception is not None)[0]:   # RULING 62: the last clip
                        dropped.add(segs[-1]["moment_id"])
                        swapped = segs[:-1]
                        rec["why"] = (f"ruling 62: only the last clip fails ({cl.get(labs[-1])}): retried without it, "
                                      f"the seconds floor still met, before any swap")
                        continue
                    floor = (med.get("floors") or STANDARD_LINEUP["clips_alone"])["clip"]   # ruling 116
                    if med.get("measured") and _line_ok(med.get("through_line")) and labs[0] in cl and \
                            (med.get("hook_own") or {}).get("passes") is True and \
                            min(x for lb, x in cl.items() if lb != labs[0]) >= floor and \
                            len(med.get("flagged") or []) > LY_MAX_BRIDGES:   # ruling 115: the hook's slot is its bar
                        order = reorder(segs, bad_pairs, judged, repeat_ok=exception is not None)
                        if order is not None:                 # RULING 63: joins before swaps
                            swapped = order
                            rec["why"] = (f"ruling 63: every rating passes and {len(med['flagged'])} joins are "
                                          f"flagged: the same clips reordered, before any swap")
                            continue
                    weak = {by_lab[lb]["moment_id"] for lb, x in cl.items()
                            if lb in by_lab and x < floor}      # ruling 116: the verdict's own floor
                    if len(med.get("flagged") or []) > LY_MAX_BRIDGES:
                        weak |= {by_lab[j.split(" -> ")[1]]["moment_id"] for j in med["flagged"][1:]}
                    hook_weak = (med.get("hook_own") or {}).get("passes") is not True   # ruling 115: its own bar
                    weak.discard(segs[0]["moment_id"])    # ruling 59 (c): the line-up is built AROUND its hook
                    if not med.get("measured") or not weak:
                        rec["why"] = ("the hook carries no own-job rating at the bar (ruling 61); the angle is written "
                                      "for this hook (ruling 59 c)" if med.get("measured") and hook_weak else
                                      "the clips alone have no through-line a viewer can state")   # LEAN (3): measured
                    #   (a verdict that was not measured left above, under its own kind)
                        break
                    dropped |= weak
                    swapped, swaps = swap_lineup(segs, weak, sel, frozenset(dropped | doomed), keep_hook=True)
                    rec["why"] = (f"the clips alone fail (ratings / joins): swapped {swaps}, re-judged (ruling 41)"
                                  if swapped is not None else
                                  f"the clips alone fail (ratings / joins): dropped {sorted(weak)}, no swap fits the "
                                  f"line-up rules: re-lined")
                    continue
                if question_hook(segs) and joins(labs)[0] in med["flagged"] and \
                        joins(labs)[0] not in soft_joins_of(med):   # ruling 37: no bridge after a question (141: flagged)
                    dropped.add(segs[1]["moment_id"])
                    rec["why"] = (f"ruling 37: the join after the question hook must be followable without a bridge, and "
                                  f"the clips alone flag {joins(labs)[0]}: re-lined")
                    continue
                if lean:                                  # A: the second vendor's step A, deferred to here: this
                    if any(not second_ok(m["moment_id"]) for m in segs) and \
                            out["prescreen"]["deferred_second"]["lineups"] >= DEFERRED_LINEUPS_MAX:   # F: the bound
                        rec["why"] = (f"F: {DEFERRED_LINEUPS_MAX} line-ups had their deferred second-vendor verdicts "
                                      f"asked and none sealed: the search stops here (no more is spent on search)")
                        out["deferred_stop"] = {"lineups": out["prescreen"]["deferred_second"]["lineups"]}
                        break
                    out["prescreen"]["deferred_second"]["lineups"] += 1   # line-up passed its join table (the search
                    got2 = second_for(segs)               # over it) and its clips-alone verdict: ONE call on its
                    if got2 is not None:                  # segments holding no second verdict (B: cached ones free)
                        bad2, money2 = got2
                        rec["second_vendor"] = {mid: w[:300] for mid, w in bad2.items()}
                        if money2:                        # C: refused for money: no verdict, budget, never a provider
                            rec["measure"] = "BUDGET_REFUSED"
                            rec["why"] = ("BUDGET_REFUSED: the deferred second-vendor step A was refused for money "
                                          "(the spend stop or the completion reserve): no editorial verdict")[:500]
                            rec["budget"] = True
                            break
                        dropped |= set(bad2)              # any FAIL / HELD / no answer drops THIS line-up; a segment
                        doomed |= {mid for mid, w in bad2.items() if not w.startswith("PENDING")}   # that failed or
                        rec["why"] = ("A: the deferred second-vendor step A on this line-up's segments: " +   # had no
                                      "; ".join(f"{mid}: {w[:120]}" for mid, w in bad2.items()) +            # answer is
                                      ": the line-up is dropped; the next one is tried")[:600]               # out
                        continue
                _phase(router, True)                      # LEAN (5): this line-up passed its clips-alone verdict: its
                rec["completing"] = True                  # finishing calls (lock, vision, appeals, writes, gates, the
                #   no-voice shape) may spend the completion reserve; the next line-up's search leaves it again
                join = None
                bj = next((j for j in med["flagged"] if j not in soft_joins_of(med)), None)   # 141 (3): soft ones flag
                if bj is not None:
                    k = joins(labs).index(bj)
                    join = (k, med["joins"][bj]["why"])
                extra, relined, w_used, written = "", False, 0, ()
                pre, no_verdict = None, False
                if lock_check is not None:                  # RULINGS 68 / 72: the render's own lock, before any write;
                    #   RULING 130 (2) (orchestrator 23:00 ET Nov 16): and FIRST, before the paid checks of the clips
                    #   (vision, exclusion, the second pass), so a clip the render cannot cut never costs money
                    judged_segs = list(segs)                # LEAN (1): the line-up as its clips-alone verdict judged it
                    segs = untouched(segs)                  # RULING 163 (2): always asked on the transcript's words
                    try:
                        pre = lock_check(segs)
                    except Exception as e:                # noqa: BLE001  audit 1744 C1: no verdict, never a pass
                        pre = LP.failed(e)
                    rec["precheck"] = {"request_id": pre.get("request_id"), "ok": pre.get("ok"),
                                       "segments": [{k: x.get(k) for k in ("video_id", "start", "end", "verdict",
                                                                          "outcome", "why")} for x in pre["segments"]]}
                    log(f"    ruling 72: the render's lock: " + ", ".join(
                        f"{x['video_id']} {x['verdict']}" for x in pre["segments"]) + f" ({time.time() - t0:.0f} s)")
                    held = {segs[i]["moment_id"]: x["why"] for i, x in enumerate(pre["segments"])
                            if x["verdict"] == "hold"}
                    if pre.get("error") or not pre["segments"]:      # no verdict is never a pass (law L-m): nothing
                        rec["why"] = f"ruling 68 / 72: no lock verdict: {pre.get('error')}"[:500]   # is written, the
                        rec["budget"], out["lock_stop"] = True, rec["why"]   # search stops, the line-up stays a
                        w_used, no_verdict = writes, True                   # candidate (class "budget")
                    elif held:                             # the render would hold these clips: out, re-lined
                        dropped |= set(held) | {renamed[k] for k in held if k in renamed}   # LEAN (1): and the
                        doomed |= set(held) | {renamed[k] for k in held if k in renamed}    # corrected clip
                        rec["why"] = ("ruling 72: the render's lock holds " +
                                      "; ".join(f"{k}: {v}" for k, v in held.items()))[:500] + ": re-lined"
                        relined, w_used = True, writes
                    elif lean and lock_settled(judged_segs, pre):   # LEAN (1): every clip the lock corrects was judged
                        segs = judged_segs                 # on its words before this line-up was formed, and its
                        rec["lock_settled"] = ("lean (1): the lock's answer is the one this line-up was judged on: "   # clips-
                                               "nothing is judged again")   # alone verdict judged these words: once
                    else:                                  # RULING 163 (2)(b): a clip whose words the lock corrected
                        segs, why_h, med = rejudge_heard(segs, pre, rec, med, 7 + n_lineup + 10 * ai)   # is judged
                        if why_h and rec.get("unmeasured"):   # LEAN (3): its verdict on the corrected words was not
                            rec["why"], rec["budget"] = why_h, True   # measured: nothing is written, the line-up stays
                            out["unmeasured_stop"] = why_h            # a candidate and the search stops, as for a lock
                            w_used, no_verdict = writes, True         # with no verdict (never a re-line: no clip failed)
                        elif why_h:                        # again on them before any write; out for good if it fails
                            rec["why"] = why_h + ": re-lined"
                            relined, w_used = True, writes
                bg = {}                                     # ruling 130 (2): only for a line-up the lock let through
                if not relined and not no_verdict:
                    bg = {m["moment_id"]: (pool.submit(exclusion_for, router, m, sources, exc),
                                           pool.submit(truth_for, router, m, work_dir, tru)) for m in segs}
                    see(segs)                               # RULING 70: every clip seen before any write is paid
                    vbad = {m["moment_id"]: ((m.get("visual") or {}).get("why") if not (m.get("visual") or {}).get(
                                "measured") else None) or VP.layout_block(m.get("visual"))     # ruling 93: per clip
                            for m in segs if VP.layout_block(m.get("visual"))                  # (L-m included); the
                            and not (m is segs[0] and opens_16x9(m))       # cause named; ruling 123 (2): the 16:9-only
                            and not (soft and soft_graphics(m))}           # RULING 146 (1): the show's own graphics
                    if vbad or segs[0].get("visual_hook_block"):                               # HOOK only
                        vbad = vbad or {segs[0]["moment_id"]: segs[0]["visual_hook_block"]}
                        dropped |= set(vbad)
                        doomed |= set(vbad)
                        rec["why"] = "ruling 70: " + "; ".join(f"{k}: {v}" for k, v in vbad.items())[:400] + ": re-lined"
                        relined, w_used = True, writes  # no write is paid
                take_failed, last_fields = 0, None         # ruling 3 (22:40): the no-voice fallback reads these
                alone_n, alone_by, t_refused, t_alone, last_fid, last_rw65 = 0, None, [], False, None, False
                wrote = set()                            # RULING 162 (2): the models that wrote this line-up's
                #   closing line (or answered out of contract); ITEM 2: one write, so no next write reads it today
                v_lost, v_redo, v_novoice, v_plan, val = [], False, None, None, None   # RULING 91 (medley half):
                #   the value verdicts the takeaway lost, its ONE rewrite still due, the loss that sends the line-up to
                #   the no-voice shape with the plan decided for it (nv_order), and the verdict of the takeaway now written
                while True:                                # RULING 66 amended (17:02): the writes; then, when the
                    lone = w_used >= writes or v_redo      # takeaway alone failed, the takeaway ALONE, up to twice
                    if lone and not v_redo and not (alone_n < TAKEAWAY_ALONE_WRITES and t_alone and
                                                    last_fields is not None and not last_rw65):
                        break                              # RULING 162 (2): no plain lines; no closing line passed:
                        #   the no-voice shape below (one flag), when a line-up for it exists
                    if over_budget(ai):
                        break
                    w_over = package_over(line)
                    if w_over:
                        rec["why"], rec["budget"] = w_over, True      # ruling 66: a budget, not an outcome
                        break
                    redo91 = False
                    if lone:                               # the other lines kept as gated; told each refusal and why
                        alone_n += 1
                        redo91, v_redo = v_redo, False     # ruling 91's one rewrite is spent here, whatever comes of it
                        b = takeaway_budget(sum(m["duration_s"] for m in segs), written)
                        if b is None:
                            rec["attempts"].append({"writer_error": "no takeaway length lands 60-70 s with the kept "
                                                                    "lines", "takeaway_alone": alone_n})
                            break
                        try:
                            wr, tl = write_line(router, angle, segs, ctx, a_by, "takeaway", last_fields, t_refused,
                                                seed=7 + w_used + alone_n + 10 * ai + 100 * n_lineup + wseed,
                                                avoid_vendor=writer_avoid or None,
                                                avoid_model=wrote or None,   # RULING 162 (2): down the chain
                                                limit=TAKEAWAY_LIMIT.format(lo=b[0], hi=b[1]))
                        except Exception as e:
                            rec["attempts"].append({"writer_error": f"{type(e).__name__}: {str(e)[:200]}",
                                                    "takeaway_alone": alone_n})
                            alone_by = getattr(e, "backend", None) or alone_by   # its reply out of contract: avoided
                            wrote.update({getattr(e, "backend", None)} - {None})
                            continue
                        alone_by = wr.backend
                        wrote.add(wr.backend)
                        fields = dict(last_fields, takeaway=tl, takeaway_budget=list(b))
                    else:
                        w_used += 1
                        try:
                            wr, fields = write_takeaway(router, angle, segs, ctx, a_by, join, extra,
                                                        seed=7 + w_used + 10 * ai + 100 * n_lineup + wseed,
                                                        avoid_vendor=writer_avoid or None, other=written,
                                                        avoid_model=wrote or None)   # RULING 162 (2)
                            wrote.add(wr.backend)
                        except NoBridgeFits as e:              # the seconds rule it out: re-line, no write is paid
                            if join is not None:
                                dropped.add(segs[join[0] + 1]["moment_id"])
                            rec["why"] = f"{e}: re-lined"
                            relined = join is not None
                            break
                        except Exception as e:
                            rec["attempts"].append({"writer_error": f"{type(e).__name__}: {str(e)[:200]}"})
                            continue
                    writers_v.add(wr.vendor)
                    writers_f.add(wr.family)
                    for m in segs:                             # item 45: the verdict off every writer, when one exists
                        a_by[m["moment_id"]] = off_writers(m["moment_id"]) or a_by[m["moment_id"]]
                    stale = [m for m in segs if (lambda b: b is None or b.vendor in writers_v or b.family in writers_f)(
                        router.backends.get((a_by.get(m["moment_id"]) or {}).get("backend")))]
                    if stale:                                  # audit C2 K5: never judged by the writer's vendor
                        rb, rdl = _second_bounds(router)
                        got_a, fails_a, _, _ = prescreen(router, stale, sources, ctx, writers_v, writers_f,
                                                         batch=rb, deadline_s=rdl,        # ruling 82: off the writer,
                                                         n=len(stale), store=None, cache=step_a_cache,
                                                         kind="step_a_second", failover=True)   # ruling 88 (c)
                        bad = {}
                        for m in stale:
                            mid = m["moment_id"]
                            if got_a.get(mid) is not None and not fails_a.get(mid):
                                a_by[mid] = got_a[mid]
                                a_two.setdefault(mid, []).append(got_a[mid])
                            elif soft and got_a.get(mid) is not None and soft_codes(fails_a.get(mid)):   # RULING 137
                                add_flags(m, soft_codes(fails_a[mid]))       # stage 2a: a soft refusal off the writer
                                a_by[mid] = got_a[mid]                        # stays, flagged
                            else:                              # no verdict off the writers is never a pass (L-m)
                                bad[mid] = list(fails_a.get(mid) or [f"{HELD}: no verdict off the writers (law L-m);"
                                                                     f" held for this build, retried next build"])
                        if bad:                                # ORDER 06:22 item 44: only these clips go, for good,
                            dropped |= set(bad)                # with their reason; the next-best cuttable clip takes
                            doomed |= set(bad)                 # each place (ruling 41's swap); the clips-alone verdict
                            out["prescreen"].setdefault("rescreen_failed", {}).update(bad)     # re-judges the line-up
                            swapped, swaps = swap_lineup(segs, set(bad), sel, frozenset(dropped | doomed),
                                                         keep_hook=True)
                            held = sorted(k for k, v in bad.items() if is_held(v))    # ruling 102: no answer
                            rec["why"] = (f"step A, re-screened off the writer's vendor, fails "
                                          f"{sorted(set(bad) - set(held))} (out for good)"
                                          + (f", gives no answer for {held} (HELD, ruling 102: out of this build "
                                             f"only, retried next build)" if held else "") + ": " +
                                          (f"swapped {swaps}, re-judged (order 06:22 item 44)"
                                                        if swapped is not None else
                                                        "no swap fits the line-up rules: re-lined"))
                            relined = True
                            break
                    if join is not None and fields["bridge"] is None:
                        dropped.add(segs[join[0] + 1]["moment_id"])
                        rec["why"] = (f"the clips-alone verdict flagged {bj}; the writer judged it "
                                      f"followable without a bridge: these clips do not sit together (L-y 2): re-lined")
                        relined = True
                        break
                    if fields["bridge"] is not None:
                        fields["bridge_confirmed_by"] = {"join": bj, "why": join[1],
                                                         "backend": med.get("backend")}
                    fields["supply_exception"] = exception
                    pk = assemble_medley([m["moment_id"] for m in segs], cleared, fields, ctx,
                                         f"medley (L-y), written, attempt {w_used}" +
                                         (f", the takeaway alone {alone_n} (ruling 66, 17:02)" if lone else ""))
                    pk["medley"] = med
                    written = [fields["bridge"]["text"]] if fields.get("bridge") else ()   # a redo budgets with it
                    cheap, det, dup, rt_ok, r4_res = cheap_checks(pk, a_by, levels, ctx.now)
                    att = {"writer": wr.backend, "writer_tried": [list(x) for x in getattr(wr, "tried", [])],   # ruling 5
                           "runtime": pk["runtime_s_estimate"], "bridge": pk["bridge"],
                           "takeaway_budget": fields.get("takeaway_budget"),
                           "lines": [{k: x[k] for k in ("slot", "text", "cites")} for x in pk["lines"]],
                           **({"takeaway_alone": {"attempt": alone_n, "refused": [dict(x) for x in t_refused],
                                                  **({"ruling_91": True} if redo91 else {})}}
                              if lone else {})}
                    rec["attempts"].append(att)
                    take = _takeaway_record(ai, n_lineup, w_used + alone_n, pk, cheap)
                    out["takeaways"].append(take)
                    last_fields = fields
                    log(f"  angle {ai + 1} line-up {n_lineup} write {w_used + alone_n}" +
                        (" (the takeaway alone, ruling 91)" if redo91 else
                         " (the takeaway alone, ruling 66 17:02)" if lone else "") +
                        f" ({wr.backend}, takeaway {take['words']} "
                        f"words, {pk['runtime_s_estimate']} s): " +
                        ("cheap gates fail " + ", ".join(sorted({v["rule"] for v in cheap})) if cheap else "cheap PASS")
                        + f" ({time.time() - t0:.0f} s)")
                    got = {mid: (f[0].result(), f[1].result()) for mid, f in bg.items()}   # the clips' own gates first
                    lv = lock_verdicts(pre, segs)            # RULING 143 at selection: the lock's settlement of a
                    got = {mid: (e, lv2_settled(t, lv.get(mid))) for mid, (e, t) in got.items()}   # words-only L-v 2
                    lost = {mid for mid, (e, t) in got.items() if e.get("verdict") != "keep" or not t.get("ok")
                            or ((t.get("edges") or {}).get("cuttable") is not True     # CUTTABLE is a required gate;
                                and not (soft and soft_edges(t)))}   # RULING 137 2a: a sentence edge at a word boundary
                    #   only FLAGS in the never-empty pass, here too (the pool stage and the inventory's cuttable row
                    #   already let it stay; build 164 lost Simply Bitcoin 1cb16751 here, 22:11 ET Nov 23)
                    if lost:
                        rec["lost_why"] = {mid: ("exclusion" if e.get("verdict") != "keep" else
                                                 "second pass (L-v 2)" if not t.get("ok") else
                                                 "not cuttable at an edge (ruling C / 7)")
                                           for mid, (e, t) in got.items() if mid in lost}
                        att["exclusion"] = {mid: e for mid, (e, _) in got.items()}
                        dropped |= lost
                        doomed |= lost                         # per-moment verdicts: no angle may use them again
                        rec["why"] = f"exclusion / L-v 2 / CUTTABLE dropped {rec['lost_why']}: re-lined"
                        relined = True
                        break
                    if cheap and lone_slot(cheap) is None:     # ruling 65: a lone caption / title goes on
                        att["violations"] = cheap
                        take_failed += take["passed"] is False
                        own, t_alone = takeaway_refusal(fields, cheap)          # ruling 66 amended (17:02)
                        t_refused += [e for e in own if e not in t_refused]
                        last_fid, last_rw65 = (last_fid if lone else None), False   # a write's own lines: unjudged
                        b = takeaway_budget(sum(m["duration_s"] for m in segs), written)
                        extra = _redo([dict(v, detail=v["detail"] + (f" (a takeaway of {b[0]}-{b[1]} words lands it)"
                                                                     if b else " (no takeaway length lands it with this "
                                                                                "bridge: shorten the bridge)" if written
                                                                     else " (no takeaway length lands it)"))
                                       if v["rule"] == "RUNTIME" else v for v in cheap])
                        continue
                    # RULING 91 (medley half): the value verdict on the takeaway, before any paid gate is asked of it
                    val = takeaway_value(router, segs, ctx, fields["takeaway"]["text"], writers_v, writers_f)
                    att["value"] = val
                    out["takeaways"][-1] = take = _takeaway_record(ai, n_lineup, w_used + alone_n, pk, cheap,
                                                                   value=val)
                    answers = ", ".join(f"{k} {val.get(k)}" for k in ("adds", "no_restate", "missed", "short"))
                    log(f"    value (ruling 91) {'PASS' if val['ok'] else 'LOST'}: " +
                        (f"{answers}, {val.get('words')} words" if val.get("measured") else
                         f"no verdict ({str(val.get('why'))[:120]})") + f" ({time.time() - t0:.0f} s)")
                    if not val["ok"]:                      # RULING 162 (2): the value grade is a requirement again
                        #   ("anything short of a clear yes means no line"): the next write is told why
                        v_lost.append({k: val.get(k) for k in ("text", "measured", "adds", "no_restate", "missed",
                                                               "short", "why", "words", "backend")})
                        rec["value_lost"] = list(v_lost)
                        ref = {"text": fields["takeaway"]["text"], "rule": "VALUE",
                               "detail": (f"{answers}: {val.get('why')}" if val.get("measured") else
                                          f"no clear yes ({val.get('why')})")[:300]}
                        t_refused += [ref] if ref not in t_refused else []      # what the next write is told
                        take_failed += 1                   # a closing line that did not pass (ruling 3's count)
                        v_novoice = val                    # the no-voice shape below names the last loss
                        rec["why"] = ("item 2: the closing line did not earn its place in its one write: no line"
                                      )[:500]               # ITEM 2: one write, no retry: the no-voice shape (one
                        break                              # flag) follows, when it exists
                    if lone and last_fid is not None:      # ruling 66 amended: the kept lines keep their verdicts
                        fid, cx = takeaway_alone_gates(router, pk, last_fid, sources, a_by, levels, ctx.now,
                                                       writers_v, writers_f)
                    else:
                        fid, cx = paid_gates(router, pk, sources, a_by, levels, ctx.now, writers_v, writers_f, pool)
                    out["takeaways"][-1] = take = _takeaway_record(ai, n_lineup, w_used + alone_n, pk, cheap, fid, cx,
                                                                   value=val)
                    framing = [v for v in cx["violations"] if v["rule"] in VO_DEPENDENT]
                    att["violations"] = cheap + fid["violations"] + cx["violations"]
                    att["verdict_classes"] = (fid.get("verdict") or {}).get("classes")
                    log(f"    fidelity {'PASS' if fid['ok'] else 'FAIL'} (takeaway "
                        f"{'PASS' if take['passed'] else take['verdict_fail']}), context "
                        f"{'PASS' if cx['ok'] else 'FAIL'} ({time.time() - t0:.0f} s)")
                    take_failed += take["passed"] is False
                    slot = lone_slot(cheap + fid["violations"]) if cx["ok"] and fid.get("measured") else None
                    if slot:                                   # RULING 65: only the caption (or the title) fails
                        pk, fid, cx, cheap_t, rw = rewrite_alone(
                            router, slot, pk, fields, fid, [v for v in cheap + fid["violations"]], angle, segs, cleared,
                            ctx, a_by, sources, levels, writers_v, writers_f, writer_avoid or None,
                            seed=7 + w_used + 10 * ai + 100 * n_lineup + wseed)
                        att["rewrite"] = rw
                        cheap, det, dup, rt_ok, r4_res = cheap_t
                        log(f"    the {slot} alone (ruling 65): " + ("PASS" if rw.get("passed") else
                            "the fixed caption" if rw.get("caption_fallback") else "HELD") +
                            f" ({time.time() - t0:.0f} s)")
                        if not (fid["ok"] and cx["ok"]) or cheap:
                            rec["why"] = rw.get("why") if not rw.get("caption_fallback") else \
                                "the fixed caption did not pass its gates (ruling 65 b): " + "; ".join(
                                    f"{v['rule']}" for v in cheap + fid["violations"] + cx["violations"])[:300]
                            w_used = writes
                            break
                    cs = context_soft(cx, {sg["label"] for sg in pk["segments"]}) \
                        if soft and fid["ok"] and not cheap and not cx["ok"] else None
                    if cs:                                     # the 21:36 question's default: step A's flag kinds
                        for sg in pk["segments"]:
                            if sg["label"] in cs:
                                add_flags(cleared[sg["moment_id"]], cs[sg["label"]])
                        cx, framing = dict(cx, ok=True, violations=[], soft_context=cs), []
                        att["context_soft"] = cs
                        log(f"    context: step A's soft codes on the clips only, flagged as step A's (the 21:36 "
                            f"default): {cs}")
                    if not fid["ok"] or not cx["ok"] or cheap:
                        if fid["ok"] and not framing and not cheap:
                            rec["why"] = "context integrity failed on something the VO cannot fix"
                            w_used = writes
                            break
                        own, t_alone = takeaway_refusal(fields, cheap + fid["violations"] + cx["violations"], cx)
                        t_refused += [e for e in own if e not in t_refused]   # ruling 66 amended: what it is told
                        last_fid, last_rw65 = fid, bool(att.get("rewrite"))
                        extra = _redo(cheap + fid["violations"] + [{"slot": v["segment"], "rule": v["rule"],
                                                                    "detail": VO_FIX.get(v["rule"], v["detail"])}
                                                                   for v in framing])
                        continue
                    att["exclusion"] = {mid: e for mid, (e, _) in got.items()}
                    att["second_pass"] = {mid: t for mid, (_, t) in got.items()}
                    ok_c, coh = coherence(router, pk, writers_v, writer_family=writers_f,
                                          hook=segs[0])     # then on the takeaway; ruling 61: the hook's cached
                    cs_ = coherence_soft(coh, segs, (accept_soft or {}).get("weak") or ()) \
                        if not ok_c and key == accept_key else None   # RULING 141 (3): the accepted candidate only
                    if cs_ is not None and seg_marks(segs, a_by) + accept_soft["n"] + cs_["n"] <= chain_cap():
                        ok_c, coh = True, dict(coh, soft=cs_)     # its clip ratings under coherence's floor: flagged
                    att["coherence"] = coh
                    log(f"    coherence with the takeaway {'PASS' if ok_c else 'FAIL'} {coh.get('clips')} vo "
                        f"{coh.get('vo_point')} ({time.time() - t0:.0f} s)")
                    a_lab = {sg["label"]: a_by[sg["moment_id"]] for sg in pk["segments"]}
                    pk["gates"] = inventory(fid, dup, rt_ok, r4_res, cx, a_lab,
                                            {k: v for k, (v, _) in got.items()}, {k: v for k, (_, v) in got.items()},
                                            ok_c, coh, medley=(ok_m, med), shape=ly_shape(pk), short=runtime_short(pk),
                                            style=HS.lint_lines(pk["lines"]),
                                            hook=(cleared.get(pk["segments"][0]["moment_id"]) or {}).get("hook_onset"),
                                            stand=stand_with_soft([cleared[sg["moment_id"]] for sg in pk["segments"]]),
                                            visual=[cleared[sg["moment_id"]].get("visual") for sg in pk["segments"]],
                                            out_edge=[cleared[sg["moment_id"]].get("out_edge")    # RULING 162 (1)
                                                      for sg in pk["segments"]],
                                            value=val,                       # ruling 91: the takeaway earned its place
                                            last_resort=pin_last_resort(pk),      # RULING 102: on the pin
                                            soft=soft,
                                            chan_of={sg["moment_id"]: sg.get("channel") for sg in pk["segments"]},
                                            who={sg["label"]: sg.get("channel")   # RULING 137 / 138 (3)
                                                            for sg in pk["segments"]},
                                            seg_flags={sg["label"]: (cleared.get(sg["moment_id"]) or {}).get(
                                                "step_a_flags") for sg in pk["segments"]},    # RULING 137 stage 2a
                                            mids={sg["moment_id"]: sg["label"] for sg in pk["segments"]})
                    if not ok_c:
                        tl = coh.get("through_line") if isinstance(coh.get("through_line"), str) else ""
                        cfl = coh.get("floors") or STANDARD_LINEUP["coherence"]   # ruling 116: its own bar
                        if coh.get("measured") and type(coh.get("vo_point")) is int and \
                                coh["vo_point"] < cfl["vo_point"] and (coh.get("hook_own") or {}).get("passes") is True \
                                and min(x for lb, x in coh["clips"].items() if lb != pk["segments"][0]["label"]) >= \
                                cfl["clip"] and \
                                len(tl.split()) >= 4 and not NO_LINE.search(tl):   # ruling 115: the hook's slot
                            take_failed += 1                  # the takeaway's point failed its coherence gate
                            extra = _redo([{"slot": "takeaway", "rule": "COHERENCE", "detail":
                                            f"a blind viewer rated the takeaway's point {coh['vo_point']} of 5 for "
                                            f"being supported by the clips: land the point the clips make together"}])
                            ref = {"text": ((fields.get("takeaway") or {}).get("text") or ""), "rule": "COHERENCE",
                                   "detail": f"a blind viewer rated its point {coh['vo_point']} of 5"}   # ruling 66
                            t_refused += [ref] if ref not in t_refused else []
                            t_alone, last_fid, last_rw65 = True, fid, bool(att.get("rewrite"))
                            continue                          # the clips hold; only the takeaway's point is weak
                        weak = {sg["moment_id"] for sg in pk["segments"][1:]
                                if (coh.get("clips") or {}).get(sg["label"], cfl["clip"]) < cfl["clip"]}
                        dropped |= weak
                        relined = bool(weak)
                        rec["why"] = ("coherence with the takeaway below 4 or no through-line: " +
                                      (f"dropped {sorted(weak)}, re-lined" if weak else "next angle"))
                        break
                    import package_pin
                    problems = package_pin.gate_problems(pk["gates"], package_pin.required_gates(pk))
                    if problems:                              # never return a package its pin would refuse (L-j)
                        rec["why"] = f"a required gate is not exactly PASS: {problems}: next angle"
                        w_used = writes
                        break
                    pk["models"] = {"angle": angle_source(angle, angle_reply), "writer": wr.backend, "medley": med.get("backend"),
                                    "fidelity_verdict": fid.get("backend"), "context": cx.get("backends"),
                                    "coherence": coh.get("backend"), "value": val.get("backend")}
                    pk["checks"] = {"fidelity": fid, "context": cx, "coherence": coh, "medley": med, "value": val}
                    pk["seconds"] = round(time.time() - t0, 1)
                    pk["usd"] = round(_spent(spend)[0] - usd0[0], 4) if spend else None
                    if lock_check is not None:            # rulings 68 / 72: the texts it seals come from the lock
                        try:
                            pk = LP.apply(pk, pre)
                        except Exception as e:            # noqa: BLE001  audit 1744 C1: never a crash, never a pin
                            rec["why"] = f"ruling 68 / 72: {e}"[:400]
                            w_used = writes
                            break
                    unsealed = seal_refusal(pk)           # A: no segment without its second-vendor PASS is sealed
                    if unsealed:
                        rec["why"] = unsealed
                        w_used = writes
                        break
                    out["packages"].append(pk)
                    rec["result"] = "PACKAGE"
                    break
                rec["relined"] = relined                    # ruling 66: a clip was dropped (or a line-up rule)
                if not out["packages"] and not relined and ok_m and not med["flagged"] and \
                        (v_novoice is not None or take_failed >= NO_VOICE_AFTER) and last_fields is not None and \
                        not out.get("budget_stop") and not out.get("lock_stop"):
                    nv = no_voice(angle, segs, med, last_fields, exception, dropped, rec, ai, n_lineup,
                                  value=v_novoice, plan=v_plan)   # ruling 91 with its decided plan; else ruling 3
                    nv_sealed_no = seal_refusal(nv) if nv is not None else None   # A: the no-voice shape seals
                    if nv_sealed_no:                                              # by the same rule
                        rec["why"], nv = nv_sealed_no, None
                    if nv is not None:
                        out["packages"].append(nv)
                        rec["result"] = f"PACKAGE (no voice, ruling {3 if v_novoice is None else 91})"
                    elif v_novoice is not None and not nv_sealed_no:
                        rec["why"] = ("ruling 91: the takeaway did not earn its place, and L-y's no-voice shape did not "
                                      "pass: " + str(rec["no_voice"].get("why_not")))[:500]
                if not out["packages"] and not rec.get("why") and not rec.get("result"):
                    last = (rec.get("attempts") or [{}])[-1]
                    rules = sorted({str(v.get("rule")) for v in last.get("violations") or []})
                    rec["why"] = (f"{w_used} write(s)" + (f" and {alone_n} of the takeaway alone (ruling 66, 17:02)"
                                                          if alone_n else "") + " failed their gates" +
                                  (f" ({', '.join(rules)})" if rules else ""))
                if out["packages"] or not relined:
                    break
            if out["packages"] or out.get("budget_stop") or out.get("lock_stop") or out.get("unmeasured_stop") or \
                    over_budget(ai):
                break
    _phase(router, False)                                # LEAN (5): the search is over: nothing finishes now
    out["package"] = out["packages"][0] if out["packages"] else None
    if out["package"]:                                   # RULING 115 (2): a package sealed on the calibrated bar says so
        out["package"]["hook_bar"] = hook_bar_mark(live)   # the bar its hooks were judged on (the hook stage's)
        lm = lineup_bar_mark(*(lambda c: (c.get("medley"), c.get("coherence")))(out["package"].get("checks") or {}))
        if lm:                                           # RULING 116 (Q3): and its line-up, when both verdicts were
            out["package"]["lineup_bar"] = lm            # judged on the calibrated line-up bar
        sm = stand_alone_mark(out["package"].get("segments") or [])
        if sm:                                           # RULING 119 (1): a clip the scorer affirmed only on the
            out["package"]["stand_alone_bar"] = sm       # calibrated floor
    if candidate is not None:                             # RULING 66: what became of the candidate
        t_ = next((t for t in out["tried"] if t.get("candidate") is not None), {})
        out["candidate"]["result"] = t_.get("result") or t_.get("why") or out.get("why_none") or "not tried"
        out["candidate"]["class"] = (                     # candidates.outcome reads it
            "package" if out["packages"] else
            "budget" if not t_ or out.get("budget_stop") or t_.get("budget") else
            "line" if t_.get("medley_ok") and t_.get("attempts") and not t_.get("relined") else "clip")
    s_est, s_rep = (a - b for a, b in zip(_spent(spend), usd0))
    out["search"] = {"lineups": total, "limit": lineups, "usd_reported": round(s_rep, 4),
                     "usd_estimate": round(s_est, 4), "seconds": round(time.time() - t0, 1)}
    log(f"  search: {total} line-up(s) of {lineups}, ${s_rep:.2f} reported / ${s_est:.2f} estimate (ruling 41: $3.00 "
        f"reported per build)")
    if out["package"] is None and not out.get("why_none"):       # every angle ended without a package: say why
        out["why_none"] = ("no angle gave a package: " + "; ".join(
            f"angle {t.get('angle')}: {str(t.get('why') or t.get('result') or 'no reason recorded')[:250]}"
            for t in out["tried"])) if out["tried"] else "no angle gave a line-up to try"
    out["seconds"] = round(time.time() - t0, 1)
    out["usd"] = round(_spent(spend)[0] - usd0[0], 4) if spend else None
    return out


def build(*args, never_empty=False, flagged_today=0, **kw):
    """RULINGS 136 / 137, NEVER EMPTY: the clean search first (_build), as before; a clean package always outranks a
    flagged one. Only when it seals nothing, never_empty is set and fewer than FLAGGED_DAY_MAX flagged packages went
    out today (flagged_today, the caller's count), the never-empty pass: the same search again (_build soft=True) with
    step A's soft refusals back in, flagged (stage 1). Its record names both passes ("never_empty")."""
    kw = {k: v for k, v in kw.items() if k != "soft"}     # audit 1135 C1 (qwen P2): the clean pass is never soft
    try:
        out = _build(*args, **kw)
    finally:                                              # LEAN (5): a pass that raised never leaves the router
        _phase(args[0] if args else kw.get("router"), False)   # finishing (every later call leaves the reserve)
    if not never_empty or out.get("package") or flagged_today >= FLAGGED_DAY_MAX:
        return out
    (kw.get("log") or print)(f"  RULING 136 (2) NEVER EMPTY: the clean pass sealed nothing ({out.get('why_none')}); "
                             f"the second pass lets step A's soft refusals back, flagged (stage 1)")
    global _FLOOR
    _FLOOR = LY_FLOOR_S                                  # RULINGS 148 (1) / 149: the floor, in this pass only
    router = args[0] if args else kw.get("router")
    lx_saved = getattr(router, "lx_soft", False)

    def lx_mark(v):                                      # RULING 154 (1) / 152 (2): stand-in judges in this pass only
        try:                                             # (a stand-in router that takes no attribute: nothing to mark)
            router.lx_soft = v
        except (AttributeError, TypeError):
            pass
    try:
        lx_mark(True)
        soft = _build(*args, soft=True, **kw)
    finally:
        _FLOOR = None
        lx_mark(lx_saved)
        _phase(router, False)                            # LEAN (5)
    info = {"stage": "2b", "clean_why_none": out.get("why_none"), "soft_why_none": soft.get("why_none"),
            "soft_back": (soft.get("prescreen") or {}).get("soft_back"),
            "soft_record": {k: soft.get(k) for k in ("prescreen", "hook_pool", "tried", "soft_stand", "out_edge",
                                                     "unmeasured_stop") if k in soft or k != "unmeasured_stop"}}
    #   LEAN (3): "out_edge" added: outcomes.undone reads the never-empty pass's unverified OUT edges from here as open
    #   work, and this record never carried them (found by the offline replay of build 171's pool)
    return dict(soft, never_empty=info) if soft.get("package") else dict(out, never_empty=info)


def _spent(spend):
    """(estimate, vendor-reported) from the caller's meter. A bare number is the estimate alone; its reported figure
    is then taken to be the same (the conservative reading). No meter: (0, 0)."""
    if not spend:
        return 0.0, 0.0
    v = spend()
    return (float(v[0]), float(v[1])) if isinstance(v, (tuple, list)) else (float(v), float(v))


COMPLETION_SEGMENTS = LY_CLIPS[0] + 1   # LEAN (5): the smallest medley a package can be: the hook + 2 clips
VERDICT_PROMPT_CHARS = 16000            # LEAN (5): a completion verdict's prompt, counted from above (its reservation is
#   ~92 % output: Grok's 12,000-token output cap at 25 % of list)
LOCK_SCRIBE_USD = 0.01                  # LEAN (5): the render's lock pre-check Scribe per span, OUTSIDE the router: the
#   largest span on the integrator's outside ledger (65 spans, Nov 17-24, $0.012 a minute)
RENDER_SIGNOFF_USD = 0.0045             # LEAN (5): the render's sign-off check (xai:grok-3-mini, vendor-reported
#   $0.004013 on the integrator's outside ledger, Nov 24), OUTSIDE the router
if os.environ.get("PP_SPEND_CEILING") == "1":   # R1 (build 172): under the one ledger these two calls RESERVE before
    import spend_ceiling as _SC                  # they are sent, so the reserve holds what they reserve (not their bills):
    LOCK_SCRIBE_USD = 0.0101                     # the largest window's metered cost + the reservation's $0.0001
    RENDER_SIGNOFF_USD = _SC.SIGNOFF_RESERVE_USD     # $0.05 a round (the rounds are one after another)
VOICE_UNPRICED = ("the voice (ElevenLabs TTS at the render) is not in dollars: ElevenLabs bills its characters against "
                  "the plan's monthly quota and the code holds no USD rate (ruling 131's open question)")


def completion_reserve(router, n=COMPLETION_SEGMENTS):
    """LEAN (5) (the owner's assignment, 13:37 ET Nov 24: "Reserve sufficient completion budget before speculative
    searches"; the orchestrator: "the build sets aside what one package needs to finish (its vision checks, its
    second-ear calls, the step A appeals for the clips IN the line-up, the voice)"). The money one package of the
    smallest shape (n segments) needs AFTER its line-up passed the clips-alone verdict, every capped call counted at the
    router's OWN reservation for it (what the router demands free before it starts the call; each reservation bounds
    its call's bill: rulings 121 (1), 123 (1), 130 (3)), so a completion that makes these calls is never refused for
    money while the reserve is held: vision for the n - 1 clips after the hook (the hook is seen before any line-up),
    step A's appeals (the re-screen off the writer, item 44, in batches of SECOND_VERDICT_BATCH), the line-up's two
    Grok-first verdicts (the closing line's value, coherence), the second ear (Scribe) on every span, and what the
    router never sees but the day's cap counts: the lock pre-check's Scribe per span and the render's sign-off check.
    -> {"usd", "segments", "parts": [{"what", "calls", "usd_each", "usd", "backend"}], "unpriced": [why]}."""
    def first_capped(*chain):
        for name in router.chain(*chain):
            b = router.backends.get(name)
            if b is not None and not b.free() and router._capped(name):
                return name, b
        return None, None

    def res(name, b, prompt, max_tokens):
        frac = router._reserve_fraction(b)
        up = b.upper_usd(prompt, max_tokens)
        return round(up * frac, 6) if frac is not None else round(up, 6)
    import visual_pin as VP
    parts = []
    vn, vb = first_capped(VP.ROLE)
    if vb is not None:                                   # one contact sheet a clip (visual_for), its clip's text in it
        parts.append(("vision: the clips after the hook", n - 1, vn,
                      res(vn, vb, {"text": VP.PROMPT + "x" * 1000, "images": ["x"]}, 1500)))
    gn, gb = first_capped("context_verdict", "step_a_second")
    if gb is not None:
        parts.append(("step A's appeals on the line-up's clips", -(-n // SECOND_VERDICT_BATCH), gn,
                      res(gn, gb, "x" * VERDICT_PROMPT_CHARS, 12000)))
    for what, chain in (("the closing line's value verdict", ("viewer_takeaway",)),
                        ("the line-up's coherence verdict", ("coherence_verdict", "coherence"))):
        cn, cb = first_capped(*chain)
        if cb is not None:
            parts.append((what, 1, cn, res(cn, cb, "x" * VERDICT_PROMPT_CHARS, 12000)))
    sn, sb = first_capped("transcribe")
    if sb is not None:                                   # the second ear: a clip of at most SEG_MAX_S, + 5 s
        parts.append(("the second ear (L-v 2) on every span", n, sn, sb.usd({"seconds": SEG_MAX_S + 5.0})))
    parts.append(("the lock pre-check's Scribe per span (outside the router)", n, None, LOCK_SCRIBE_USD))
    parts.append(("the render's sign-off check (outside the router)", 1, None, RENDER_SIGNOFF_USD))
    rows = [{"what": w, "calls": c, "backend": bn, "usd_each": round(float(u), 6), "usd": round(c * float(u), 6)}
            for w, c, bn, u in parts]
    return {"usd": round(sum(r["usd"] for r in rows), 4), "segments": n, "parts": rows, "unpriced": [VOICE_UNPRICED]}


def unmeasured_class(error):
    """LEAN (3): why a verdict was NOT measured, from its record's error text -> "BUDGET_REFUSED" (the spend stop or
    the completion reserve refused the call: SpendLimit), "PROVIDER_UNAVAILABLE" (no back-end answered: ProviderError,
    NO JUDGE ANSWERED, a replay with no recording) or "UNMEASURED" (anything else: an answer out of contract, an
    unreadable reply). Never an editorial verdict: a line-up whose verdict was not measured has failed nothing."""
    e = str(error or "")
    if re.search(r"SpendLimit|CompletionReserve|completion reserve|spend stop", e):
        return "BUDGET_REFUSED"
    if re.search(r"ProviderError|ReplayMiss|every back-end unavailable|NO JUDGE ANSWERED|no answer|did not answer", e):
        return "PROVIDER_UNAVAILABLE"
    return "UNMEASURED"


def _phase(router, completing):
    """LEAN (5): the router's phase: completing (a line-up that passed its clips-alone verdict is being finished: its
    calls may spend the completion reserve) or searching (every paid call must leave the reserve). A stand-in router
    that takes no attribute (the tests' rigs): nothing to mark."""
    try:
        router.completing = bool(completing)
    except (AttributeError, TypeError):
        pass


JUDGE_FLAG = ("Some checks were made by a stand-in model, because the usual checker wrote our lines or did not "
              "answer: {checks}.")       # RULING 154 (1) / 152 (2): ONE flag, the checks named


def stand_in_checks(fid, ctx_, a_by, coh, medley, value, who=None):
    """RULING 154 (1) / 152 (2): the plain names of the package's checks a stand-in judge made (providers.Router.call's
    fallback in the never-empty pass, or the coherence panel's extra seats: the verdict's "lx_soft"), in a fixed
    order; [] when none."""
    lx = lambda x: isinstance(x, dict) and bool(x.get("lx_soft"))
    out = (["the fact check of our lines"] if lx(fid) else []) + \
        (["the viewer's-takeaway check"] if ((ctx_ or {}).get("lx_soft") or {}).get("B") else []) + \
        (["the context check"] if ((ctx_ or {}).get("lx_soft") or {}).get("C") else []) + \
        (["the clips-alone check"] if medley is not None and lx(medley[1]) else []) + \
        (["the coherence check"] if lx(coh) else []) + (["the closing line's value check"] if lx(value) else [])
    clips = [f"{CLIP_PLACE.get(lb, lb)[0].lower()}{CLIP_PLACE.get(lb, lb)[1:]} ({(who or {}).get(lb) or lb})"
             for lb, a in sorted((a_by or {}).items()) if lx(a)]
    return out + ([f"step A's check of {', '.join(clips)}"] if clips else [])


def inventory(fid, dup, rt_ok, r4_res, ctx_, a_by, exc, truth, coh_ok, coh, medley=None, shape=None, style=None, short=None,
              chan_of=None, no_line=False,
              hook=None, stand=None, visual=None, value=None, last_resort=None, soft=False, who=None,
              seg_flags=None, mids=None, out_edge=None):
    """The sealed GATE INVENTORY (audit p2 C1; package_pin.required_gates): one row per hard gate, each
    {"status": "PASS" | "FAIL" | "NOT RUN", "by", "replayed", "n"}. Nothing measured is never a PASS (law L-m).
    value: ruling 91's value verdict on the medley's takeaway (takeaway_value) -> the "takeaway_value" row, its "text"
    the line it judged (package_pin.takeaway_problems and the render bind it to the takeaway that ships); None leaves
    it out, which refuses the pin of any medley that carries a takeaway (package_pin.TAKEAWAY_GATES).
    A medley (L-y) adds two rows: "medley" (the blind clips-alone verdict, medley=(ok, verdict)) and "ly_shape"
    (shape=(ok, [why]) from ly_shape()). hook: the hook moment's hook_onset record -> the "hook_onset" row (G17a at
    the pin stage, required for a medley: package_pin.MEDLEY_GATES); None leaves it out, which refuses the pin.
    stand: stand_alone_check() of the package's segments in play order -> the "stand_alone" row (the render's
    STAND_ALONE at the pin stage, required for a medley); None leaves it out, which refuses the pin."""
    row = lambda ok, by, replayed=False, n=1, measured=True: {
        "status": "NOT RUN" if not measured or n < 1 else ("PASS" if ok else "FAIL"), "by": by,
        "replayed": replayed if isinstance(replayed, bool) else None, "n": n}     # None (unstated) refuses the pin

    votes_of = lambda x: {"votes": x["majority"]["votes"]} if isinstance(x, dict) and x.get("majority") else {}

    def rep(values):                                 # tri-state over several replies (audit C2 K4)
        values = list(values)
        return None if any(not isinstance(x, bool) for x in values) else any(values)
    det = fid["deterministic"]
    viol = {v["rule"] for v in ctx_.get("violations") or []}
    hook_fl = ((medley[1].get("hook_own") or {}).get("flagged") if soft and medley is not None else None)   # 2b
    lx_checks = stand_in_checks(fid, ctx_, a_by, coh, medley, value, who)          # RULING 154 (1) / 152 (2)
    import visual_pin as VP                                                         # RULING 161: the visual row's info
    un = soft and medley is not None and (medley[1].get("hook_own") or {}).get("unrated") is True   # RULING 154 (2)
    chain = medley[1].get("soft") if soft and medley is not None and medley[0] else None   # RULING 141 (3)
    med_fl = ([f"{CLIP_PLACE['hook']} ({(who or {}).get('hook') or 'its channel'}): " +
               ("no checker rated it on the hook bar" if un else "the checker rated it under the hook bar") +
               f" ({hook_fl})."] if hook_fl and medley is not None and medley[0] else []) + \
        (chain_sentences(chain, who) if chain else [])
    coh_fl = coherence_sentences(coh["soft"], chain, who) if soft and coh_ok and (coh or {}).get("soft") else []
    lab = lambda mid: (mids or {}).get(mid, mid)                      # truth is by moment id; flags name the clip
    edge_fl = kind_sentences([(lab(mid), c) for mid, t in (truth or {}).items()   # RULING 137 2a; 155 (1): kinds
                              if soft and (t.get("edges") or {}).get("cuttable") is not True
                              for c in (soft_edges(t) or [])], who)
    a_rows = list((a_by or {}).values())
    lab_codes = {lb: sorted({str(c) for c in CI.a_failures(a)} | set((seg_flags or {}).get(lb) or []))   # RULING 137:
                 for lb, a in (a_by or {}).items()}       # each clip's step-A codes, its verdict's and every screen's soft
    a_codes = sorted({c for cs in lab_codes.values() for c in cs})   # ones (stage 2a); in the never-empty pass, soft
    soft_a = bool(soft and a_codes and all(c in STEP_A_SOFT for c in a_codes))   # ones FLAG
    ref_info = sorted(lb for lb, cs in lab_codes.items() if soft_a and "REFERENT_OUTSIDE" in cs and   # RULING 155 (2):
                      not referent_flag(a_by[lb], ((ctx_ or {}).get("segments") or {}).get(lb)))   # information only
    a_sentence = step_a_sentence({lb: [c for c in cs if not (c == "REFERENT_OUTSIDE" and lb in ref_info)]
                                  for lb, cs in lab_codes.items()}, who) if soft_a else None
    return {
        "vo_fidelity_deterministic": row(det["ok"], "code (vo_fidelity.check_deterministic)"),
        "vo_fidelity_verdict": dict(row(bool((fid.get("verdict") or {}).get("ok")), fid.get("backend"),
                                        fid.get("replayed"), n=fid.get("runs", 1), measured=bool(fid.get("measured"))),
                                    **({"votes": fid["majority"]["votes"], "splits": fid["majority"]["splits"]}
                                       if fid.get("majority") else {})),          # ruling 07:42 (3): the majority
        "duplicate": row(not dup, "code (package.duplicates)"),
        "price_now": row(not any(v["rule"] == "PRICE_NOW" for v in det["violations"]),
                         "code (vo_fidelity.price_now)", measured=bool(det.get("price_now_measured"))),
        "runtime": dict(row(rt_ok, f"code (the factory's R4 estimate: {R4_WPS} w/s + {R4_PREROLL_S} s a VO line + "
                                   f"{FINAL_TAIL_S} s tail)"),
                        **({"status": "FLAGGED", "flags": [short]} if short and rt_ok else {})),   # RULINGS 148 (1) / 149
        "r4": row(bool(r4_res[0]), "package.r4 (moments-first R4, orchestrator 06:00)"),
        "context_a": dict(row(bool(a_rows) and (not a_codes or soft_a),
                              sorted({str(a.get("backend")) for a in a_rows}), rep(a.get("replayed") for a in a_rows),
                              n=len(a_rows)),
                          **({"status": "FLAGGED", "flags": [a_sentence]}   # RULING 137 stage 1; 138 (3); 157 (2)(a)
                             if soft_a and a_sentence else {}),                # / (5): ONE kind, never a None flag
                          **({"info": {"referent_outside": {           # RULING 155 (2): on the pin, not in the note
                              lb: "refers to something said earlier; the checker did not say it changes the claim, "
                                  "or the line-up and our lines resolve it" for lb in ref_info}}} if ref_info else {}),
                          **({"last_resort": last_resort} if last_resort else {})),   # RULING 102: the local judge
        "context_b": dict(row(ctx_.get("ok") is True, (ctx_.get("backends") or {}).get("B"), ctx_.get("replayed"),
                              measured=bool(ctx_.get("measured"))), **votes_of(ctx_)),
        "context_c": dict(row(ctx_.get("ok") is True and not (viol & {"NOT_ENTAILED", "POLARITY", "STRONGER"}),
                              (ctx_.get("backends") or {}).get("C"), ctx_.get("replayed"),
                              measured=bool(ctx_.get("measured"))), **votes_of(ctx_)),
        "exclusion": dict(row(all(e.get("verdict") == "keep" for e in exc.values()),
                              sorted({str(e.get("backend")) for e in exc.values()}),
                              rep(e.get("replayed") for e in exc.values()), n=len(exc),
                              measured=all(e.get("measured") for e in exc.values())),
                          **({"votes": {k: e["majority"]["votes"] for k, e in exc.items() if e.get("majority")}}
                             if any(e.get("majority") for e in exc.values()) else {}),
                          **({"sponsor_before": {mid: {           # ITEM 1: the judgment, recorded by moment id
                              "marker": e["ad_before"], "why": str(e.get("why") or "")[:200], "backend": e.get("backend"),
                              "judged": "the clip's own words are the speaker's editorial content, not the ad"}
                              for mid, e in exc.items() if e.get("ad_before") and e.get("verdict") == "keep"}}
                             if any(e.get("ad_before") and e.get("verdict") == "keep" for e in exc.values()) else {})),
        "second_pass": row(all(t.get("ok") for t in truth.values()), sorted({str(t.get("model")) for t in truth.values()}),
                           rep(t.get("replayed") for t in truth.values()), n=len(truth),
                           measured=all("error" not in t for t in truth.values())),
        "cuttable": dict(row(all((t.get("edges") or {}).get("cuttable") is True or (soft and soft_edges(t))
                                 for t in truth.values()),
                        "transcript_truth.edges: the independent recogniser's sentence boundary at every IN and OUT "
                        "(orchestrator 06:45 ruling C / 7)", rep(t.get("replayed") for t in truth.values()), n=len(truth),
                        measured=all("edges" in t for t in truth.values())),
                         **({"status": "FLAGGED", "flags": edge_fl}       # RULING 137 stage 2a: a sentence edge
                            if edge_fl and truth and all((t.get("edges") or {}).get("cuttable") is True or soft_edges(t)
                                                         for t in truth.values()) else {})),
        "coherence": dict(row(bool(coh_ok), coh.get("backend"), coh.get("replayed"), measured=bool(coh.get("measured"))),
                          **votes_of(coh), **({"status": "FLAGGED", "flags": coh_fl} if coh_fl else {})),   # 141 (3)
        **({"medley": dict(row(bool(medley[0]), medley[1].get("backend"), medley[1].get("replayed"),
                               measured=bool(medley[1].get("measured"))), flagged=medley[1].get("flagged"),
                           **({"status": "FLAGGED", "flags": med_fl} if med_fl else {}))}   # 2b hook bar; 141 (3)
           if medley is not None else {}),
        **({"ly_shape": dict(row(bool(shape[0]), "code (package.ly_shape, L-y)"), why=list(shape[1]),
                             **({"status": "FLAGGED", "flags": join_sentences(chain["soft_joins"], who)}   # 141 (3)
                                if chain and chain["soft_joins"] and shape[0] else {}))}
           if shape is not None else {}),
        **({"house_style": dict(row(not style, "code (house_style.lint_lines, ruling 6)"),
                                why=[f"{v['slot']}: {v['detail']}" for v in style])}
           if style is not None else {}),
        **({"hook_onset": dict(row(hook.get("pass") is True, "hook_onset.measure (sentence_law.edge_plan + head_tail "
                                   "on the source audio: G17a at the pin stage)", measured=hook.get("measured") is True),
                               lead_ms=hook.get("lead_ms"), cut_in=hook.get("cut_in"), why=hook.get("why"),
                               **({"status": "FLAGGED", "flags": ["The opening clip may start abruptly."]}   # RULING
                                  if soft and hook.get("soft") is True and hook.get("pass") is not True else {}))}   # 146
           if hook is not None else {}),                                                                      # (2)
        **({"judge": {"status": "FLAGGED", "flags": [JUDGE_FLAG.format(checks="; ".join(lx_checks))],
                      "by": "providers.Router.call's stand-in judges (ruling 154 (1)) and the coherence panel's extra "
                            "seats (ruling 152 (2))", "replayed": False, "n": len(lx_checks)}} if lx_checks else {}),
        **({"no_closing_line": {"status": "FLAGGED", "by": "RULING 162 (2): no closing line passed fidelity and value "
                                                           "in its writes; the video goes from the last clip to the "
                                                           "outro tag", "replayed": False, "n": 1,
                                "flags": [NO_LINE_FLAG]}} if no_line else {}),

        **({"graphics": {"status": "FLAGGED", "by": "visual_pin.graphics_only (ruling 146 (1)): the show's own "
                                                    "on-screen graphics, whole in a package sealed 16:9 only",
                         "replayed": False, "n": len(visual), "flags": [
                             f"The clip ({(who or {}).get(lb) or 'its channel'}) shows the show's own "
                             f"{' / '.join(GRAPHIC_WORDS.get(k, k.replace('_', ' ')) for k in v['graphics_16x9'])}; "
                             f"this package is 16:9 only." for lb, v in zip(labels(len(visual)), visual)
                             if (v or {}).get("graphics_16x9")]}}
           if soft and visual and any((v or {}).get("graphics_16x9") for v in visual) else {}),
        **({"stand_alone": dict(row(stand.get("ok") is True, "stand_alone.check_edl (the render's STAND_ALONE at the pin "
                                    "stage, moments=True: the render's clip scorer's verdicts as the integrator's "
                                    "service gave them, stand-alone only, the score alone (rulings 56, 60); without an "
                                    "affirming one a conjunction, reply-fragment or trimmed opener fails closed)"),
                                rows=[f"{r['segment']}: {'PASS' if r['pass'] else 'FAIL'} opener: {r['opener']['why']} | "
                                      f"topic: {r['topic']['why']}" for r in stand.get("rows") or []],
                                medley_names_bitcoin=stand.get("medley_names_bitcoin"), screen=stand.get("screen"),
                                **({"status": "FLAGGED", "flags": [           # RULING 141 (2): one plain sentence a clip
                                    STAND_SOFT_PREFIX.format(channel=(who or {}).get(lb) or "its channel") + f"{why}."
                                    for lb, why in stand["soft_rows"].items()]} if soft and stand.get("soft_rows") else {}))}
           if stand is not None else {}),
        **({"out_edge": dict(row(bool(out_edge) and all((v or {}).get("measured") is True and
                                                        (v or {}).get("complete") is True for v in out_edge),
                                 sorted({str((v or {}).get("backend")) for v in out_edge}) or None, False,
                                 n=len(out_edge or []),
                                 measured=bool(out_edge) and all((v or {}).get("measured") is True for v in out_edge)),
                             by_rule="owner_rules.out_edge (ruling 162 (1)): every clip ends a thought (the speaker "
                                     "never cut off mid-sentence); HARD, never soft",
                             version=sorted({str((v or {}).get("version")) for v in out_edge}),
                             sha256=sorted({str((v or {}).get("sha256")) for v in out_edge}),
                             verdicts={lb: {k: (v or {}).get(k) for k in ("complete", "why", "backend")}
                                       for lb, v in zip(labels(len(out_edge)), out_edge)})}
           if out_edge is not None else {}),
        **({"visual": dict(row(bool(visual) and all((v or {}).get("measured") is True for v in visual),
                               sorted({str((v or {}).get("backend")) for v in visual}) or None,
                               rep((v or {}).get("replayed") for v in visual), n=len(visual or []),
                               measured=bool(visual) and all((v or {}).get("measured") is True for v in visual)),
                           flags=[{"segment": i, **f} for i, v in enumerate(visual)   # RULING 161: today's rules
                                  for f in (VP.current(v) or {}).get("flags") or []],         # (audit 0814 C2, qwen F4)
                           by_rule="visual_pin (ruling 70): one contact sheet per clip; a finding is a FLAG, sealed, "
                                   "never a reject by itself; sponsor material only VISIBLE is information on the pin, "
                                   "never a refusal and never a flag (ruling 161)",
                           **({"sponsor_info": [f"{lb}: visible sponsor graphics: {VP.sponsor_graphics(v)}"
                                                for lb, v in zip(labels(len(visual)), visual)
                                                if VP.sponsor_graphics(v)]}
                              if any(VP.sponsor_graphics(v) for v in visual) else {}))}
           if visual is not None else {}),
        **({"takeaway_value": dict(row(value.get("ok") is True, value.get("backend"), value.get("replayed"),
                                       measured=value.get("measured") is True),
                                   text=value.get("text"), answers={k: value.get(k) for k in ("adds", "no_restate",
                                                                                              "missed", "short")},
                                   why=value.get("why"), words=value.get("words"), cap=value.get("cap"),
                                   rule=f"ruling 91 (medley half): all four a clear yes and at most {LY_TAKEAWAY_MAX_WORDS} "
                                        f"words, off every writer's vendor and family; RULING 162 (2): a "
                                        f"requirement, never a flag")}
           if value is not None else {}),
    }
