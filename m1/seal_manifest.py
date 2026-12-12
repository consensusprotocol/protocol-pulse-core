#!/usr/bin/env python3
"""m1/seal_manifest.py: MILESTONE 1 (the owner, 2 Dec 2026). ONE editorial authority: the MANIFEST. This driver turns one
manifest into one sealed pin for the release render, or stops and says why. It never chooses, orders, cuts or writes:
every clip, its exact words, the order and every host line come from the manifest; the only changes it may make are the
ones the manifest itself offers (a slot's ranked alternates, the offered bridge text, the closing line's rewrites), each
recorded as an AMENDMENT and re-verified.

Evidence (the seal's inventory, package_pin.required_gates), every row measured in THIS run (run-local caches: no
historical verdict is carried in), by the existing producers only:
  free first: the pool's rules (package.usable: never reused footage, exclusions, 20 s, the stale time-sensitive rule,
  the window), the ad-read screen, the render's stand-alone opener and topic rules;
  1. the render's own lock on the line-up (lock_precheck.check), FIRST, so every verdict judges the words that will
     play (a corrected clip is judged on the audio's words: package.heard, ruling 163 (2));
  2. per clip: step A, first family (package.prescreen); the second listen and CUTTABLE (package.truth_for); the out
     edge (out_edge.pool, NO recovery: a clip whose thought runs on fails, it is never re-cut here); the exclusion verdict
     (package.exclusion_for); vision (visual_pin.visual_for); the opener: G17a (package.hook_onset_for) and its hook
     rating on the calibrated bar (package.hook_ratings, package.can_open);
  3. the line-up: step A from a SECOND family (package.second_screen); STAND_ALONE (package.stand_with_soft); the blind
     clips-alone verdict with its joins (package.medley): a bridge plays only at a join it flags (L-y 2), and then only
     the manifest's own text for that join;
  4. the lines: cheap gates (package.cheap_checks: house style, the owner's line rules, runtime 60-70 s, R4, L-y), the
     closing line's value verdict (package.takeaway_value), VO fidelity and context B / C (package.paid_gates),
     coherence (package.coherence). The closing line is tried as written, then its two rewrites; none passing: NO
     closing line, flagged (no_closing_line), when the clips alone still land the runtime;
  5. the seal: the inventory (package.inventory), lock_precheck.apply, the second-family seal rule, speakers, the
     lock / window problems, each clip's age, both formats, package_pin.write_pin.
A failed or unanswered clip is replaced by its slot's next alternate and the line-up is checked again: at most ROUNDS
replacement rounds for the whole package. Unanswered is never a pass.

  python3 -B m1/seal_manifest.py --manifest M.json --out-root DIR [--build-no N --build-id ID --out-dir-file F
      --deadline-at EPOCH --work-dir DIR --lock-precheck on --routing heimdall_first --since ISO --delivered PIN ...]
Writes <out>/M1_RECORD.json (every check, every round, every amendment), M1_PLAN.json (the plan as verified),
MOMENTS_PIN_M1.json (only when sealed) and ONE outcome line (tests/package/outcomes.py)."""
import argparse
import hashlib
import json
import re
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for _p in ("pipeline", os.path.join("tests", "select_by_id"), os.path.join("tests", "moments"),
           os.path.join("tests", "package")):
    if os.path.join(REPO, _p) not in sys.path:
        sys.path.insert(0, os.path.join(REPO, _p))

import eligibility as E  # noqa: E402
import package as PK  # noqa: E402
import package_pin as PPN  # noqa: E402

SCHEMA = "pp.m1.manifest/1"
ROUNDS = 2                                   # the owner: "two rounds for the whole package"
CLOSING_TRIES = 3                            # the line as written + two rewrites, then no closing line (flagged)
MAX_ALTERNATES = 2
OUT_EDGE_VOTES = 3                           # THE EXECUTION OWNER, 11 Dec 2026 19:50 ET, item 1: ruling 162 (1)'s out edge
#   asked THREE times before sealing (out_edge.VOTE_SEEDS); complete only if all three say so; a split is recorded and
#   the clip is not sealed: the render asks again on its own decode, and one identical re-ask of three flipped
PASS, FAIL, UNMEASURED = "PASS", "FAIL", "UNMEASURED"
OUT_ROOT = "/home/ultron/pp_m1_out"


def recorded_caches(root, kind, now, here=None):
    """RECORDED VERDICTS FIRST (the execution owner, 10 Dec 2026 03:30 ET, item 1, by the audit's rules): every m1 seal
    and screen folder's <KIND>_CACHE.json under root clocked before now (a replay's decision clock sees nothing recorded
    later), the newest first -> {key: measured verdict}. A key carries the exact span and the rule version (the visual
    check's also the sheet's parameters and the words, its verdict used only on the very sheet bytes judged:
    Run.recorded_visual; the out edge's the rules file's sha and the texts asked with), so nothing recorded under another
    span, sheet or rule is ever reused; an unmeasured verdict is never cached, so never reused."""
    import glob
    out = {}
    if not root:
        return out
    cut = now.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ") if now is not None else None
    ds = glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))
    for d in sorted(ds, key=lambda x: os.path.basename(x).split("_", 1)[1], reverse=True):
        if (cut and os.path.basename(d).split("_", 1)[1] >= cut) or \
                (here and os.path.realpath(d) == os.path.realpath(here)):
            continue
        try:
            with open(os.path.join(d, f"{kind.upper()}_CACHE.json")) as f:
                got = json.load(f)
        except (OSError, ValueError):
            continue
        for k, v in (got.items() if isinstance(got, dict) else []):
            if isinstance(v, dict) and v.get("measured") is True:
                out.setdefault(k, v)
    return out


def edge_free(m, sources, CI=None):
    """ITEM 1 (a), THE OUT EDGE's FREE PART (the execution owner, 10 Dec 2026 03:30 ET), from the transcript and the window
    record alone, nothing asked -> {"ends_sentence": the cut's last word ends a sentence of its source, "window": its
    source is a window record, "extendable": out_edge.around would offer an extension (whole sentences on a source of its
    own), "next": how many of the source's following sentences the question would read (out_edge.AFTER_N at most)} or
    None when its word record is not here. The m1 seal admits no extension (out_edge.pool without admit), so a thought
    that runs on is refused whether or not it is extendable: this part orders nothing by itself (recorded for the audit)."""
    import out_edge as OE
    if CI is None:
        import context_integrity as CI
    try:
        src = CI.source_for(m, sources)
        k0, k1 = m["sentences"]
        w0, w1 = m["words"]
        S = src.sentences
        win = getattr(src, "window", None) is not None
        return {"ends_sentence": w1 == S[k1][1], "window": win,
                "extendable": w0 == S[k0][0] and w1 == S[k1][1] and not win,
                "next": max(0, min(OE.AFTER_N, len(S) - 1 - k1))}
    except Exception:                                  # noqa: BLE001 (no word record here: unknown, never a refusal)
        return None


def visual_block(v, opener):
    """The seal's own refusal of a measured visual record (ask_clip): ruling 93's items, a 16:9-only record (milestone 1
    delivers both formats) -> ("the visual check", why); for an opener also ruling 70's third person (the hook's own
    check, an opener only) -> ("the hook", why); else (None, None)."""
    import visual_pin as VP
    why = VP.layout_block(v) or ("16:9 only: milestone 1 delivers both formats" if v.get("formats") == ["16x9"] else None)
    if why:
        return "the visual check", why
    if opener and VP.hook_block(v):
        return "the hook", VP.hook_block(v)
    return None, None
PIN_NAME = "MOMENTS_PIN_M1.json"
PROOF_PIN_NAME = "PROOF_PIN_M1.json"         # an offline proof's pin (the launcher and the render read PIN_NAME only)
JOIN_NAMES = ("hook -> clip_01", "clip_01 -> clip_02", "clip_02 -> clip_03", "clip_03 -> clip_04")
RENDER_MARGIN_H = 1.5      # the render checks every age again on ITS clock (check_pin_only's window; pinned.py's 24 h for
#   a time-sensitive clip), after this build (its share of the launch: at most 52 min): a clip must pass at +1.5 h


def lock_groups(hooks, clips, span):
    """The screen's lock requests -> [[key]]: each opener candidate first in its own request (its role is the hook's);
    each clip candidate into the first request that holds no other segment of its video, else a new request led by
    the first opener candidate on another video. ONE SEGMENT A VIDEO in every request, as the seal's own lock asks
    (a line-up plays one clip a video, L-y 4): the lock service acquires one window per video, from the first start
    to the last end of that video's segments in the request (the release's lock_precheck.window), and files each
    answer under that window; the render's lock decodes every segment on its own span, and the answer this side
    reads (pipeline/lock_precheck.answer) is only one made on the segment's own span. Build 192's screen put two
    far-apart moments of a video in one request (25- and 62-minute windows); build 196's put two moments of one video
    7 s apart in one (a 41 s window): both answered, neither readable, both UNMEASURED after the whole 1200 s wait.
    span(key) -> (video, start, end). A clip whose video every opener candidate shares is left out: it can play after
    none of them, and the seal asks it in its own line-up if it plays."""
    def fits(req, k):
        return all(span(x)[0] != span(k)[0] for x in req)
    out = [[h] for h in hooks]
    packs = list(out)                                   # any opener's request takes clips on videos it does not hold
    left = []
    for k in clips:
        r = next((r for r in packs if fits(r, k)), None)
        if r is None:
            lead = next((h for h in hooks if fits([h], k)), None)
            if lead is None:
                left.append(k)
                continue
            r = [lead]
            packs.append(r)
            out.append(r)
        r.append(k)
    return out, left


def owner_rulings():
    """m1/owner_rulings (THE OWNER'S RULING A, PBX 11 Dec 2026 00:55 ET), importable when the seal runs as a script."""
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from m1 import owner_rulings as OR
    return OR


def opener_ruling_a(m, a, f):
    """THE OWNER'S RULING A on the OPENER judged alone (the caller asks it only there) -> (a, f, ruled) where ruled is
    {"why", "raw_fails"} when the verdict passes by the ruling (a: the ruled copy, f: []), else None (a, f unchanged)."""
    OR = owner_rulings()
    got = OR.opener_by_ruling_a(m, a) if (isinstance(a, dict) and f) else None
    if not got:
        return a, f, None
    return got[1], [], {"why": got[0], "raw_fails": list(f)}


def title_tries(man, segs):
    """R3 (the execution owner, 11 Dec 2026 12:55 ET): the titles the seal walks, m1/writer.title_tries (one
    definition): the manifest's, the writer's other, the opener's own words, the story's headline."""
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from m1 import writer as W
    return W.title_tries(man, segs)


def words_sha(text):
    """editor.words_sha (one definition): the predecessor's words as a refusal in context is keyed (A.2)."""
    if REPO not in sys.path:
        sys.path.insert(0, REPO)
    from m1 import editor as ED
    return ED.words_sha(text)


def step_a_rule(m):
    """The step-A template version this moment is asked under (package.STEP_A_SUPPORT_VERSION after a predecessor,
    STEP_A_VERSION alone): recorded with the verdict so a refusal under an older template is never applied (A.2)."""
    return PK.STEP_A_SUPPORT_VERSION if (m.get("preceding") or {}).get("text") else PK.STEP_A_VERSION


def preceding(prev):
    """The words the video plays right before a SUPPORTING clip: the clip before it in the line-up, as the render's
    lock heard it (the execution owner's reading under PBX 2 Dec 2026 18:25 ET, 8 Dec 22:50 ET: a referent or a
    condition the video itself has already supplied is inside, and step A is asked with those words). A host line is
    not counted: its own checks may still drop it after step A. -> {"of": moment id, "text"} for m["preceding"]."""
    return {"of": prev["moment_id"], "text": prev["text"]}


class ManifestError(ValueError):
    """The manifest is malformed: nothing is asked of anyone."""


class Stop(Exception):
    """The build ends without a pin: (outcome, stage, why)."""

    def __init__(self, outcome, stage, why):
        super().__init__(f"{outcome} at {stage}: {why}")
        self.outcome, self.stage, self.why = outcome, stage, why


# ── the manifest ──

def read_manifest(path):
    """-> the manifest (dict), checked for shape only (its words are checked against the source in resolve()). Raises
    ManifestError. Shape: schema; story {id, headline}; editor {by, vendor, family}; slots: the hook then 2-4 clips
    (package.LY_CLIPS), each {"role", "pick", "alternates": [<= 2]}, a pick {"moment_id", "text"[, "k": [k0, k1]]};
    bridges {join name: {"text", "why"[, "rewrite"]}} (offered; used only where the blind check flags the join);
    closing: 1-3 lines (the line, then its rewrites, in order); title; caption."""
    with open(path, encoding="utf-8") as f:
        m = json.load(f)
    bad = []
    if not isinstance(m, dict) or m.get("schema") != SCHEMA:
        raise ManifestError(f"schema must be {SCHEMA!r}")
    story, ed = m.get("story"), m.get("editor")
    if not (isinstance(story, dict) and all(isinstance(story.get(k), str) and story[k].strip()
                                            for k in ("id", "headline"))):
        bad.append("story needs id and headline")
    if not (isinstance(ed, dict) and all(isinstance(ed.get(k), str) and ed[k].strip() for k in ("by", "vendor",
                                                                                                  "family"))):
        bad.append("editor needs by, vendor and family (every verdict avoids them)")
    slots = m.get("slots")
    lo, hi = PK.LY_CLIPS
    if not isinstance(slots, list) or not lo + 1 <= len(slots) <= hi + 1:
        bad.append(f"slots: the hook and {lo}-{hi} clips")
        slots = []
    for i, s in enumerate(slots):
        if not isinstance(s, dict) or s.get("role") != ("hook" if i == 0 else "clip"):
            bad.append(f"slot {i}: role must be {'hook' if i == 0 else 'clip'}")
            continue
        alts = s.get("alternates", [])
        if not isinstance(alts, list) or len(alts) > MAX_ALTERNATES:
            bad.append(f"slot {i}: at most {MAX_ALTERNATES} alternates")
            alts = []
        for j, p in enumerate([s.get("pick")] + list(alts)):
            if not (isinstance(p, dict) and isinstance(p.get("moment_id"), str) and p["moment_id"] and
                    isinstance(p.get("text"), str) and p["text"].strip()):
                bad.append(f"slot {i} candidate {j}: needs moment_id and text")
            elif "k" in p and not (isinstance(p["k"], list) and len(p["k"]) == 2 and
                                   all(type(x) is int and x >= 0 for x in p["k"]) and p["k"][0] <= p["k"][1]):
                bad.append(f"slot {i} candidate {j}: k must be [k0, k1], whole sentences")
    br = m.get("bridges", {})
    if not isinstance(br, dict) or any(k not in JOIN_NAMES or not isinstance(v, dict) or
                                       not (isinstance(v.get("text"), str) and v["text"].strip()) or
                                       not (isinstance(v.get("why"), str) and v["why"].strip()) or
                                       ("rewrite" in v and not (isinstance(v["rewrite"], str) and v["rewrite"].strip()))
                                       for k, v in (br.items() if isinstance(br, dict) else [])):
        bad.append(f"bridges: {{join name ({', '.join(JOIN_NAMES[:2])} ...): {{text, why[, rewrite]}}}}")
    elif len(br) > PK.LY_MAX_BRIDGES:
        bad.append(f"bridges: at most {PK.LY_MAX_BRIDGES} line before the closing line (the release's R11)")
    cl = m.get("closing")
    if not (isinstance(cl, list) and 1 <= len(cl) <= CLOSING_TRIES and all(isinstance(x, str) and x.strip()
                                                                            for x in cl)):
        bad.append(f"closing: 1-{CLOSING_TRIES} lines (the line, then its rewrites)")
    for k in ("title", "caption"):
        if not (isinstance(m.get(k), str) and m[k].strip()):
            bad.append(f"{k} must be a non-empty string")
    ta = m.get("title_alternates")                     # R3: the writer's other title, walked after the title
    if ta is not None and not (isinstance(ta, list) and len(ta) <= 2 and all(isinstance(x, str) and x.strip()
                                                                              for x in ta)):
        bad.append("title_alternates, when present: at most 2 non-empty strings")
    if "supply_exception" in m and not (isinstance(m["supply_exception"], str) and m["supply_exception"].strip()):
        bad.append("supply_exception, when present, says why one channel plays twice (a non-empty string)")
    if bad:
        raise ManifestError("; ".join(bad))
    return m


def manifest_sha(m):
    return hashlib.sha256(json.dumps(m, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# ── the package's shape under the owner's 2 Dec 2026 rules ──

def m1_assemble(order, by_id, fields, ctx, vo_kind):
    """package.assemble_medley (package.py:603-635) with ONE difference, the owner's 2 Dec 2026 rule: a host line
    before the closing line may play WITHOUT a closing line (assemble_medley refuses that at package.py:613-614, ruling
    3's "a no-voice medley carries no bridge either"). Every line is the field's text, verbatim, at its place: the
    intro after the opener (bridge_after 0), a bridge after clip k, the closing line after the last clip. Nothing here
    chooses, orders or writes (test: TheAssembly, equal to assemble_medley whenever a closing line plays)."""
    segs = [by_id[i] for i in order]
    n_clips = len(segs) - 1
    b, k, t = fields.get("bridge"), fields.get("bridge_after"), fields.get("takeaway")
    if b is not None and (type(k) is not int or not 0 <= k < n_clips):
        raise ValueError(f"a bridge sits at a join between two clips: after 0..{n_clips - 1}, not {k!r}")
    mid = b is not None and k > 0
    lines = ([dict(b, slot="intro")] if b is not None and k == 0 else []) + \
        ([dict(b, slot="bridge_1")] if mid else []) + \
        ([dict(t, slot="takeaway")] if t is not None else []) + \
        [dict(fields["title"], slot="title"), dict(fields["caption"], slot="caption")]
    vo = {"intro": b["text"] if b is not None and k == 0 else None,
          "bridges": ([b["text"]] if mid else []) + ([t["text"]] if t is not None else []),
          "bridges_after_clip": ([k] if mid else []) + ([n_clips] if t is not None else [])}
    pk = PK._package(segs, ctx, fields, vo_kind, vo, lines)
    pk["shape"] = "medley"
    pk["btc_screen"] = {"pattern": E.BTC_SCREEN.pattern, "source": E.BTC_SCREEN_SOURCE}   # ruling 34, as there
    pk["bridge"] = None if b is None else {"after": pk["segments"][k]["label"], "after_clip": k,
                                           "join": f"{pk['segments'][k]['label']} -> {pk['segments'][k + 1]['label']}",
                                           "text": b["text"], "why": b.get("why"),
                                           "confirmed_by": fields.get("bridge_confirmed_by")}
    pk["supply_exception"] = fields.get("supply_exception")
    pk["no_voice"] = fields.get("no_voice")
    return pk


M1_SHAPE_BY = ("code (m1_shape: package.ly_shape's structure under the owner's 2 Dec 2026 rules: the closing line is "
               "optional, omitted only with its recorded reason and the no_closing_line flag, and a line before it "
               "the blind check confirmed plays with or without it)")


def m1_shape(pk):
    """The sealed "ly_shape" row's check in milestone 1 -> (ok, [why]). package.ly_shape (package.py:3333-3389) kept,
    except its two rules the owner's 2 Dec 2026 rules replace: it REQUIRES a closing takeaway (3351-3352) and FORBIDS
    any VO line once the closing line is omitted (3348-3350). Here: at most one closing line, after the last clip; none
    only with its recorded reason (no_voice.why: the no_closing_line flag); a line before it (the intro after the opener,
    or a bridge after clip k) at most one (R11), only and always at a join the blind clips-alone check flagged (its
    confirmation, R11), with its record (text, why, confirmed_by) and at most config.BRIDGE_WORD_CAP words, never after
    an opener that ends on a question (ruling 37); the opener and 2-4 clips; one clip a channel, unless the manifest
    records the supply exception (the owner, PBX 3 Dec 2026 00:59 ET: "Prefer three independent channels, but use two or
    one when the material and host commentary justify it": package.ly_shape's own L-y 4 exception), and even then two
    supporting clips never from one channel (the release's edl_rules R5, fail closed: two clips from two channels)."""
    from config import BRIDGE_WORD_CAP
    segs, vo = pk["segments"], pk["vo"]
    n_clips = len(segs) - 1
    fails = []
    if not PK.LY_CLIPS[0] <= n_clips <= PK.LY_CLIPS[1]:
        fails.append(f"{len(segs)} segments: a medley plays the opener and {PK.LY_CLIPS[0]}-{PK.LY_CLIPS[1]} clips")
    bridges, after = list(vo.get("bridges") or []), list(vo.get("bridges_after_clip") or [])
    if len(bridges) != len(after) or any(type(a) is not int or not 0 < a <= n_clips for a in after):
        fails.append(f"lines after clips {after} do not match {len(bridges)} line(s), each after a clip 1..{n_clips}")
        return False, fails
    closing = [i for i, a in enumerate(after) if a == n_clips]
    nv = pk.get("no_voice")
    if len(closing) > 1:
        fails.append("more than one closing line")
    elif closing and nv is not None:
        fails.append("a closing line and a no-closing-line record together")
    elif not closing and not (isinstance(nv, dict) and str(nv.get("why") or "").strip()):
        fails.append("no closing line and no recorded reason (the no_closing_line flag needs one)")
    if closing and not (bridges[closing[0]] or "").strip():
        fails.append("an empty closing line")
    js = PK.joins([sg["label"] for sg in segs])
    lined = ([js[0]] if vo.get("intro") else []) + [js[a] for i, a in enumerate(after) if i not in closing]
    texts = ([vo["intro"]] if vo.get("intro") else []) + [bridges[i] for i in range(len(bridges)) if i not in closing]
    if len(texts) > PK.LY_MAX_BRIDGES:
        fails.append(f"{len(texts)} lines before the closing line (at most {PK.LY_MAX_BRIDGES}, R11)")
    med = pk.get("medley") or {}
    if med.get("measured") is not True or not isinstance(med.get("flagged"), list):
        fails.append("the clips-alone verdict was not measured")
    elif PK.question_hook(segs) and js and js[0] in med["flagged"]:
        fails.append(f"ruling 37: an opener ending on a question takes no line after it, so {js[0]} must be followable")
    elif sorted(lined) != sorted(med["flagged"]):
        fails.append(f"lines at {lined or 'no join'}, the blind check flagged {med['flagged'] or 'no join'}: a line "
                     f"before the closing line plays only, and always, where a viewer could not follow the jump (R11)")
    rec = pk.get("bridge") or {}
    if texts and not (rec.get("why") or "").strip():
        fails.append("the line's reason is not recorded")
    if texts and (not isinstance(rec.get("text"), str) or rec["text"].strip() != texts[0].strip()):
        fails.append("the line's record is not the line")
    cb = rec.get("confirmed_by")
    if texts and not ((isinstance(cb, str) and cb.strip()) or (isinstance(cb, (list, dict)) and cb)):
        fails.append("the line's confirmation by the blind check is not recorded (R11)")
    if not texts and pk.get("bridge"):
        fails.append("a line record with no line")
    fails += [f"a line of {len(t.split())} words (max {BRIDGE_WORD_CAP})" for t in texts if len(t.split()) > BRIDGE_WORD_CAP]
    chans = [sg["channel_id"] for sg in segs]
    if len(set(chans)) != len(chans):
        if not (pk.get("supply_exception") or "").strip():
            fails.append("two clips from one channel")
        elif len(set(chans[1:])) != len(chans[1:]):
            fails.append("two supporting clips from one channel (the release's R5 needs two channels among the clips)")
    return not fails, fails


OWNER_RUNTIME = ("the owner, 2 Dec 2026 (milestone 1 review): no hard length rule, every second earned, 1 to 1.5 minutes "
                 "fine; a package that ends up with no closing line at 44.3-60 s ships with the release's sealed "
                 "runtime flag (ruling 148 (1): the render's G5 then accepts 44.3-72 s, segment_v1/qa_gates.py:42-70), "
                 "never stopped for length; no other gate changed")


OWNER_RULING_1825 = ("PBX, 2 Dec 2026 18:25 ET: \"Conditional assertions are legitimate claims. Rejecting a statement "
                     "solely because it begins with 'if' is not an integrity check. Exercise ordinary editorial judgment. "
                     "Preserve factual accuracy and the speaker's intended meaning. Proceed. You do not need my permission "
                     "to resolve basic semantic disagreements between models. Deliver the video.\"")
NOT_ASSERTED = re.compile(r"\b(suppose|supposing|imagine|let'?s say|what if|pretend|hypothetically)\b", re.I)
CONDITIONAL_OPEN = re.compile(r"^\s*(if|when|unless|once)\b(.+?),\s*(\S.*)$", re.I | re.S)
SAME_READING = ("speaker_changes_inside", "retraction", "time_ok", "certainty")


def conditional_by_ruling(m, first, second):
    """THE OWNER'S RULING (OWNER_RULING_1825) for one clip on which step A's two families DISAGREE about its own sincere
    view -> the reasoning (str) when it stands as the speaker's own claim, else None. It stands ONLY when: the first
    family passed it outright (no code at all); the second family's only code is NOT_OWN_SINCERE and its view is exactly
    "conditional" (the sentence's form, nothing else); both families read every condition INSIDE the clip, the same
    speaker throughout, no retraction, the time ok and the claim certain; the clip is no question and names no scenario
    the speaker does not assert (suppose, imagine, let's say, what if); and it opens on a conditional whose conclusion
    is in the same sentence. Never: a rhetorical question, a hypothetical the speaker does not assert, quoting or reading
    someone else, sarcasm, an ad read, or a clip both families fail (each of those carries another view or code)."""
    import context_integrity as CI
    if not isinstance(first, dict) or not isinstance(second, dict) or CI.a_failures(first):
        return None
    if CI.a_failures(second) != ["NOT_OWN_SINCERE"] or second.get("view") != "conditional":
        return None
    if first.get("view") != "own_sincere" or first.get("certainty") != "certain" or \
            any(first.get(k) != second.get(k) for k in SAME_READING):
        return None
    conds = list(first.get("conditions") or []) + list(second.get("conditions") or [])
    if not conds or any(not isinstance(c, dict) or c.get("inside") is not True for c in conds):
        return None
    text = (m.get("text") or "").strip()
    if "?" in text or NOT_ASSERTED.search(text):
        return None
    mo = CONDITIONAL_OPEN.match(re.split(r"(?<=[.!])\s+", text)[0])
    if not mo or len(mo.group(3).split()) < 2:
        return None
    return (f"PASS BY OWNER RULING (PBX, 2 Dec 2026 18:25 ET): the families disagree only on the sentence's form: "
            f"{first.get('backend')} read it own_sincere, {second.get('backend')} 'conditional'; the speaker asserts "
            f"\"{mo.group(3).strip()[:140]}\" under \"{(mo.group(1) + mo.group(2)).strip()[:140]}\", the condition inside "
            f"the clip, certain, no retraction, the same speaker")


def m1_short(pk):
    """THE OWNER (2 Dec 2026, OWNER_RUNTIME): the release's sealed runtime-flag path (ruling 148 (1); package.runtime_short
    is its builder half, live only in package.build's never-empty pass) for a package that ends up with NO closing line
    (no_voice recorded, no takeaway slot): its clips at package.LY_FLOOR_S (30 s) or more and the factory's estimate
    under 60 s, i.e. 44.3-60 s with the 14.3 s tail -> package.RUNTIME_SHORT with the estimate in whole seconds (the
    "runtime" row's flag). None otherwise: a closing line plays, 60 s or more, or under the floor; the runtime rule
    stands as it is."""
    if pk.get("shape") != "medley" or not pk.get("no_voice") or \
            any(x.get("slot") == "takeaway" for x in pk.get("lines") or []):
        return None
    est = pk.get("runtime_s_estimate")
    if not isinstance(est, (int, float)) or isinstance(est, bool) or est >= PK.RUNTIME_S[0] or \
            sum(sg["duration_s"] for sg in pk.get("segments") or []) < PK.LY_FLOOR_S:
        return None
    return PK.RUNTIME_SHORT.format(n=int(round(est)))


def m1_cheap(pk, a_first, levels, now):
    """package.cheap_checks with its L-y shape violations (from package.ly_shape) replaced by m1_shape's; and the owner's
    2 Dec length rule (m1_short): a package with no closing line at 44.3-60 s is not a RUNTIME violation (its runtime
    row seals FLAGGED). Every other rule as cheap_checks has it."""
    cheap, det, dup, rt_ok, r4_res = PK.cheap_checks(pk, a_first, levels, now)
    cheap = [v for v in cheap if v.get("rule") != "LY_SHAPE"] + \
        [{"slot": "-", "rule": "M1_SHAPE", "detail": w} for w in m1_shape(pk)[1]]
    if not rt_ok and m1_short(pk):
        cheap, rt_ok = [v for v in cheap if v.get("rule") != "RUNTIME"], True
    return cheap, det, dup, rt_ok, r4_res


# ── the clips, exactly as the manifest names them ──

def resolve(spec, by_id, sources, ctx):
    """One manifest candidate -> the moment it names (a pool moment as mined, or a whole-sentence sub-range of one,
    judged by the miner's own eligibility), or a string: why it cannot be had. Its words must be the source's words."""
    import moments as M
    base = by_id.get(spec["moment_id"])
    if base is None:
        return f"{spec['moment_id']} is not in the pool read at this window"
    m = dict(base)
    if "k" in spec:
        k0, k1 = spec["k"]
        b0, b1 = base["sentences"]
        if not b0 <= k0 <= k1 <= b1:
            return f"k {spec['k']} is not a sub-range of the moment's sentences {base['sentences']} (no words the " \
                   f"miner did not judge are added)"
        src = sources.get(base.get("source_key") or base["video_id"])
        if src is None:
            return "its source window is not loaded"
        sp = E.Span(src, k0, k1)
        rec = M.record(sp, {"scores": base.get("scores") or {}, "names_person": base.get("names_person", False),
                            "risk": list(base.get("risk") or []), "topics": list(base.get("topics") or []),
                            "reason": base.get("reason") or ""}, ctx, M.judge(sp, ctx),
                       dict(base.get("mined") or {}, m1_subrange_of=base["moment_id"]))
        m = dict(base, **rec)
        m["rank_score"] = base.get("rank_score")
    if " ".join(str(m.get("text") or "").split()) != " ".join(spec["text"].split()):
        return f"the manifest's words are not the source's words for {m['moment_id']}: source {m.get('text')!r}"
    return m


# ── the run ──

class Run:
    """One manifest's checks. router: the build's providers.Router; editor: (vendors, families) every verdict avoids."""

    def __init__(self, manifest, router, moments, sources, ctx, delivered, work_dir, out_dir, lock_check, say,
                 optout=frozenset(), records_root=None):
        self.man, self.router, self.sources, self.ctx = manifest, router, sources, ctx
        self.delivered, self.work_dir, self.out, self.lock_check, self.say = delivered, work_dir, out_dir, lock_check, say
        self.optout = optout
        self.by_id = {m["moment_id"]: m for m in moments}
        ed = manifest["editor"]
        self.wv, self.wf = {ed["vendor"]}, {ed["family"]}
        self.caches = {k: os.path.join(out_dir, f"{k.upper()}_CACHE.json") for k in ("step_a", "hook", "out_edge",
                                                                                       "visual")}
        import visual_pin as VP
        self.vcache = VP.load_cache(self.caches["visual"])
        if records_root:                        # RECORDED VERDICTS FIRST (10 Dec 2026 03:30 ET, item 1): the m1 record's
            for k_, v_ in recorded_caches(records_root, "visual", ctx.now, out_dir).items():   # visual verdicts and
                self.vcache.setdefault(k_, v_)                                                 # out-edge answers
            seed = recorded_caches(records_root, "out_edge", ctx.now, out_dir)
            if seed:
                import out_edge as OE
                OE.save_cache(self.caches["out_edge"], {**seed, **OE.load_cache(self.caches["out_edge"])})
        self.tru, self.exc, self.hk = {}, {}, {}
        self.settled = {}                       # moment id -> its second-listen record as the lock settled it
        self.a_first, self.a_two = {}, {}
        self.ruled = {}                       # the owner's ruling of 2 Dec 18:25 ET: {moment id: both verdicts, why}
        self.ruled_a = {}                     # the owner's ruling A of 11 Dec 00:55 ET: {moment id: {family, why, ...}}
        self.ruled_63d4 = {}                  # the execution owner's narrow ruling on 63d4eb7f (11 Dec 06:55 ET)
        self.ruled_d = {}                     # Resolution D (the execution owner, 11 Dec 06:20 ET): a disfluency
        self.clip_rec = {}                      # moment id -> {"status", "checks", "moment"}
        self.rec = {"rounds": [], "amendments": [], "candidates": {}, "lock": [], "lineups": [], "lines": [],
                    "seal": None}
        self.levels = PK.current_levels(sources.values(), ctx)

    # the slots' candidates, resolved once
    def candidates(self):
        out = []
        for i, s in enumerate(self.man["slots"]):
            row = []
            for j, spec in enumerate([s["pick"]] + list(s.get("alternates") or [])):
                got = resolve(spec, self.by_id, self.sources, self.ctx)
                row.append(got if isinstance(got, dict) else {"_refused": got, "moment_id": spec["moment_id"]})
                self.rec["candidates"][f"{i}.{j}"] = {"spec": spec, "resolved": isinstance(got, dict),
                                                      **({"why": got} if not isinstance(got, dict) else
                                                         {"moment_id": got["moment_id"]})}
            out.append(row)
        return out

    def free(self, m, role):
        """The free rules on one clip -> None, or why it fails (FAIL)."""
        if m.get("_refused"):
            return m["_refused"]
        ok, why = PK.usable([m], self.ctx, self.delivered, self.optout)
        if not ok:
            return f"the pool's rules: {why.get(m['moment_id'])}"
        age = E.age_hours(m.get("published_at"), self.ctx.now)
        if age is None or age + RENDER_MARGIN_H > PPN.window_h():
            return f"{age} h old: over the {PPN.window_h():g} h window at the render's clock (+{RENDER_MARGIN_H:g} h)"
        if PK.time_sensitive(m) and age + RENDER_MARGIN_H > PK.TIME_SENSITIVE_H:
            return (f"time-sensitive words from a source {age:.1f} h old: over {PK.TIME_SENSITIVE_H:g} h at the render's "
                    f"clock (+{RENDER_MARGIN_H:g} h; law L-v 3)")
        ad = PK.ad_read_out([m], self.sources).get(m["moment_id"])
        if ad and not ad.endswith("in the sentence before it"):
            return f"the exclusion screen's free part: {ad}"
        if ad:
            m["ad_before"] = ad                 # ITEM 1: a sponsor sentence before it only: the exclusion model judges
        import stand_alone as SA
        if role == "hook":
            elig = (m.get("eligibility") or {}).get("hook") or {}
            if not (elig.get("ok") or set(elig.get("reasons") or []) == {"opener"}):
                return f"not eligible to open: {elig.get('reasons')}"
            ok_o, why_o = SA.opener("hook", m.get("text") or "")
            if not ok_o:
                return f"the render's STAND_ALONE hook rule: {why_o}"
        else:
            nr, nt = PK.no_role_on_screen(m), PK.no_topic(m)
            if nr or nt:
                return "; ".join(x for x in (nr, nt) if x)
        return None

    def ask_clip(self, m, role, lock_row):
        """Every per-clip check, in order, stopping at the first that does not pass -> (status, checks, moment)."""
        mid, checks = m["moment_id"], {}

        def done(status):
            return status, checks, m
        P = __import__("providers")
        a_by, fails, _, _ = PK.prescreen(self.router, [m], self.sources, self.ctx, self.wv, self.wf, store=None,
                                         log=self.say, cache=self.caches["step_a"], kind="step_a_first",
                                         **PK.first_bounds(self.router))
        a, f = a_by.get(mid), fails.get(mid)
        checks["step_a_first"] = {"backend": (a or {}).get("backend"), "fails": f,
                                  "after": (m.get("preceding") or {}).get("of"),
                                  "after_words": words_sha((m.get("preceding") or {}).get("text")),
                                  "rule": step_a_rule(m)}
        if role == "hook" and not (m.get("preceding") or {}).get("text") and a is not None:
            checks["step_a_first"]["ruling_a"] = owner_rulings().RULING_A_ID      # judged under the owner's ruling A
            a, f, ruled = opener_ruling_a(m, a, f)
            if ruled:
                checks["step_a_first"].update(fails=[], verdict=owner_rulings().PASS_BY_RULING, **ruled)
                self.ruled_a[mid] = dict(ruled, family="first", label="hook", backend=a.get("backend"))
                self.say(f"  hook {mid}: {ruled['why']}")
        if a is not None and list(f or []) == ["RETRACTION"]:   # THE RETRACTION RULINGS (any role): the execution
            got = owner_rulings().retraction_ruling(m, a)         # owner's narrow ruling on 63d4eb7f (06:55 ET), then
            if got:                                               # Resolution D (06:20 ET: a speech disfluency)
                self.retraction_ruled(mid, got, "first", role, checks)
                a, f = got[2], []
        if a is None or f:
            return done(UNMEASURED if (a is None or PK.is_held(f)) else FAIL)
        self.a_first[mid] = a
        t = PK.lv2_settled(PK.truth_for(self.router, m, self.work_dir, self.tru), (lock_row or {}).get("verdict"))
        self.settled[mid] = t                   # RULING 143 at selection: the record the inventory reads (as _build)
        checks["second_listen"] = {k: t.get(k) for k in ("ok", "model", "disagree", "error", "word_check")}
        checks["cuttable"] = (t.get("edges") or {}).get("cuttable")
        if t.get("error"):
            return done(UNMEASURED)
        if not t.get("ok") or (t.get("edges") or {}).get("cuttable") is not True:
            return done(FAIL)
        import out_edge as OE
        kept, oe = OE.pool(self.router, [m], self.sources, self.ctx, cache_path=self.caches["out_edge"], log=self.say,
                           recover=False, votes=OUT_EDGE_VOTES)
        checks["out_edge"] = {"complete": oe.get("complete"), "refused": oe.get("refused"),
                              "unverified": oe.get("unverified"), "votes": oe.get("votes")}
        if not kept:
            return done(UNMEASURED if oe.get("unverified") else FAIL)
        m = kept[0]
        e = PK.exclusion_for(self.router, m, self.sources, self.exc)
        checks["exclusion"] = {k: e.get(k) for k in ("verdict", "why", "backend", "measured")}
        if not e.get("measured"):
            return done(UNMEASURED)
        if e.get("verdict") != "keep":
            return done(FAIL)
        import visual_pin as VP
        v = self.recorded_visual(m) or VP.visual_for(self.router, m, self.work_dir, self.vcache)
        m["visual"] = v
        checks["visual"] = {k: v.get(k) for k in ("measured", "flags", "formats", "backend", "why")}
        if not v.get("measured"):
            return done(UNMEASURED)
        if VP.layout_block(v) or v.get("formats") == ["16x9"]:
            checks["visual"]["block"] = VP.layout_block(v) or "16:9 only: milestone 1 delivers both formats"
            return done(FAIL)
        if role == "hook":
            m["hook_onset"] = PK.hook_onset_for(m, self.sources, self.work_dir, self.hk)
            rated, err = PK.hook_ratings(self.router, [m], self.ctx, self.wv, self.wf, cache=self.caches["hook"])
            m["hook_rating"] = rated.get(mid) or {"rating": None, "why": f"not rated: {err}"}
            own = PK.hook_own(m)
            checks["hook"] = {"onset": {k: m["hook_onset"].get(k) for k in ("pass", "measured", "why", "lead_ms")},
                              "rating": m["hook_rating"], "own": own, "visual_block": VP.hook_block(v)}
            if VP.hook_block(v):
                return done(FAIL)
            if m["hook_onset"].get("measured") is not True or own is None:
                return done(UNMEASURED)
            if not PK.can_open(m):
                return done(FAIL)
        return done(PASS)

    def screen(self):
        """THE EPISODE's shortlist screen (the execution owner, 3 Dec 2026, C: "ask the lock pre-check and step A on the
        editor's shortlist of clips (chosen + alternates) before spending on a full seal, reusing recorded answers").
        Every candidate of every slot through this driver's own steps, in its order: the free rules; the render's lock
        (an answer already on file is used, the rest asked: each opener candidate first in its own request, the clip
        candidates after an opener, one segment a video in every request: lock_groups); step A's
        first family asked exactly as ask_clip asks it (the router
        serves every recorded answer), on the words the lock heard when it adopted them. Nothing else is asked and
        nothing is sealed. -> {"<slot>.<j>": {moment_id, source, video_id, start, end, status, stage, why}}: PASS (both
        answered and passed), FAIL (refused: the check's own words) or UNMEASURED (no answer)."""
        cands = self.candidates()
        out, alive = {}, {}
        for i, row in enumerate(cands):
            specs = [self.man["slots"][i]["pick"]] + list(self.man["slots"][i].get("alternates") or [])
            for j, m in enumerate(row):
                key = f"{i}.{j}"
                out[key] = {"moment_id": m.get("moment_id"), "source": specs[j].get("moment_id"),
                            "video_id": m.get("video_id"), "start": m.get("start"), "end": m.get("end"),
                            "channel": m.get("channel_name") or specs[j].get("channel"), "status": None,
                            "stage": None, "why": None}
                w = self.free(m, "hook" if i == 0 else "clip")
                if w:
                    out[key].update(status=FAIL, stage="free rules", why=w)
                else:
                    alive[key] = m
        hooks = [k for k in alive if k.startswith("0.")]
        clips = [k for k in alive if not k.startswith("0.")]
        groups, left = lock_groups(hooks, clips, lambda k: (alive[k]["video_id"], float(alive[k]["start"]),
                                                            float(alive[k]["end"])))
        if not hooks:
            left = clips
        for k in left:
            out[k].update(status=UNMEASURED, stage="lock", why="not asked: no opener candidate passed the free rules"
                          if not hooks else "not asked: every opener candidate is on its video (one clip a video, L-y 4)")
        self.rec["screen_lock_requests"] = [
            [{"key": k, "video_id": alive[k]["video_id"], "start": alive[k]["start"], "end": alive[k]["end"]}
             for k in g] for g in groups]
        heard, lockrow = {}, {}
        with ThreadPoolExecutor(max_workers=max(1, len(groups))) as ex:
            got = list(ex.map(lambda g: (g, self.lock([alive[k] for k in g])), groups))
        for g, (rows, pre) in got:
            for n, k in enumerate(g):
                v = (rows.get(n) or {}).get("verdict") if rows else None
                if v == "hold":
                    out[k].update(status=FAIL, stage="lock", why=f"hold: {rows[n].get('why')}")
                elif v not in ("pass", "adopt"):
                    out[k].update(status=UNMEASURED, stage="lock",
                                  why=f"{v or 'no verdict'}: {(rows.get(n) or {}).get('why') or pre.get('error')}")
                else:
                    cm = PK.heard(alive[k], rows[n]) if v == "adopt" else None
                    heard[k] = cm if cm is not None else alive[k]
                    lockrow[k] = rows[n]
                    out[k]["lock"] = v

        def before(i):
            """A supporting slot's predecessor: the first candidate of the slot before it whose words the render's
            lock confirmed (heard: passed or adopted), in the slot's own order. None when no candidate of that slot
            passed the lock: the words before it are not known (A.2, the execution owner, 9 Dec 2026 22:50 ET: never
            the original candidate in place of a lock answer that is missing)."""
            ks = sorted((k for k in heard if k.split(".")[0] == str(i - 1)), key=lambda k: int(k.split(".")[1]))
            return heard[ks[0]] if ks else None

        def step_a(k):
            i = int(k.split(".")[0])
            m = heard[k]
            if i > 0:                                # a supporting candidate: after the line-up's clip before it
                prev = before(i)
                if prev is None:
                    return k, "no predecessor", None
                m = dict(m, preceding=preceding(prev))
                out[k].update(step_a_after=prev["moment_id"], step_a_after_words=words_sha(prev.get("text")))
            out[k]["step_a_rule"] = step_a_rule(m)
            a_by, fails, _, _ = PK.prescreen(self.router, [m], self.sources, self.ctx, self.wv, self.wf, store=None,
                                             log=self.say, cache=self.caches["step_a"], kind="step_a_first",
                                             **PK.first_bounds(self.router))
            a, f = a_by.get(m["moment_id"]), fails.get(m["moment_id"])
            if i == 0 and a is not None:             # THE OWNER'S RULING A: the opener judged alone
                out[k]["step_a_ruling_a"] = owner_rulings().RULING_A_ID
                a, f, ruled = opener_ruling_a(m, a, f)
                if ruled:
                    out[k].update(step_a_verdict=owner_rulings().PASS_BY_RULING, step_a_raw_fails=ruled["raw_fails"],
                                  step_a_ruling_why=ruled["why"])
            return k, a, f
        with ThreadPoolExecutor(max_workers=max(1, min(8, len(heard)))) as ex:
            for k, a, f in ex.map(step_a, list(heard)):
                if a == "no predecessor":
                    out[k].update(status=UNMEASURED, stage="step A, first family",
                                  why="not asked: no candidate of the slot before it passed the render's lock, so the "
                                      "words it would be heard after are not known (unmeasured, never refused)")
                    continue
                if a is None or f:
                    out[k].update(status=UNMEASURED if (a is None or PK.is_held(f)) else FAIL,
                                  stage="step A, first family", why=f"{f}" if f else "no verdict")
                else:
                    out[k].update(status=PASS, stage="screen", step_a_backend=a.get("backend"))

        def listen(k):                               # the execution owner, 8 Dec (build 194: two spans not cuttable
            t = PK.lv2_settled(PK.truth_for(self.router, heard[k], self.work_dir, self.tru),   # at the full seal):
                               (lockrow.get(k) or {}).get("verdict"))   # the second listen's CUTTABLE, as ask_clip
            return k, t                                                 # asks it, before any costlier check
        passed = [k for k in heard if out[k]["status"] == PASS]
        with ThreadPoolExecutor(max_workers=max(1, min(8, len(passed)))) as ex:
            for k, t in ex.map(listen, passed):
                edges = t.get("edges") or {}
                out[k]["second_listen"] = {"ok": t.get("ok"), "cuttable": edges.get("cuttable"), "error": t.get("error")}
                if t.get("error"):
                    out[k].update(status=UNMEASURED, stage="the second listen", why=str(t["error"])[:300])
                elif not t.get("ok") or edges.get("cuttable") is not True:
                    out[k].update(status=FAIL, stage="the second listen", why=(
                        f"ok {t.get('ok')}, cuttable {edges.get('cuttable')}: in: {(edges.get('in') or {}).get('why')}"
                        f"; out: {(edges.get('out') or {}).get('why')}")[:400])
        self.screen_edges(out, heard)               # THE EXECUTION OWNER, 10 Dec 2026 03:30 ET (item 1): the seal-only
        self.screen_visual(out, heard, len(cands))  # checks are the wall: what can be known before the editor is asked
        self.rec["screen"] = out
        return out

    def recorded_visual(self, m):
        """A RECORDED visual verdict on this exact cut (visual_pin.key: its span, the rule version, the sheet's parameters
        and its words), used only where its contact sheet is still on disk with the very bytes judged (the audit's rule:
        the shared work folder, else the path the verdict recorded) -> the verdict as visual_pin.current() reads it
        today, free, or None (then visual_for: cached, rebuilt to the same bytes, or asked)."""
        import visual_pin as VP
        hit = self.vcache.get(VP.key(m))
        if not (isinstance(hit, dict) and hit.get("measured") is True):
            return None
        sh = hit.get("sheet") or {}
        for path in (os.path.join(self.work_dir, "visual", sh.get("name") or "-"), sh.get("path")):
            if path and sh.get("sha256") and VP._sha_of(path) == sh.get("sha256"):
                return dict(VP.current(hit), cached=True, usd=0.0, usd_basis="recorded", sheet=dict(sh, path=path))
        return None

    def screen_edges(self, out, heard):
        """ITEM 1 (a): THE OUT EDGE (ruling 162 (1)) in the screen, on every candidate the screen passed so far: the
        seal's own question and settings (out_edge.pool, recover=False, no extension admitted: a thought that runs on is
        refused here as at the seal), recorded answers first (the merged cache); heimdall qwen3.8-27b@low, whose replies
        come priced and uncapped ($0 against the cap). No answer is UNMEASURED, never a refusal. Its free part is
        recorded for every candidate: whether the cut ends a sentence of its source, and whether it could be extended at
        all (whole sentences on a source of its own, out_edge.around)."""
        import context_integrity as CI
        import out_edge as OE
        ks = [k for k in heard if out[k]["status"] == PASS]
        for k in heard:
            out[k]["edge_free"] = edge_free(heard[k], self.sources, CI)
        if not ks:
            return
        ms = list({heard[k]["moment_id"]: heard[k] for k in ks}.values())
        _, oe = OE.pool(self.router, ms, self.sources, self.ctx, cache_path=self.caches["out_edge"], log=self.say,
                        recover=False)
        for k in ks:
            mid = heard[k]["moment_id"]
            if mid in (oe.get("refused") or {}):
                out[k].update(status=FAIL, stage="the out edge", why=str(oe["refused"][mid])[:400], out_edge="FAIL")
            elif mid in (oe.get("unverified") or {}):
                out[k].update(status=UNMEASURED, stage="the out edge", why=str(oe["unverified"][mid])[:400])
            elif mid in (oe.get("complete") or []):
                out[k]["out_edge"] = "PASS"

    def screen_visual(self, out, heard, n_slots):
        """ITEM 1 (c): THE VISUAL CHECK in the screen (ruling 93; for an opener also ruling 70, the hook's own), PAID
        (xai_vision; inside the screen's cost and rule G: launch.FINISH_USD): per slot, in the slot's order, on the
        candidates the screen passed so far, a recorded verdict first (free), at most episode.VISUAL_PER_SLOT asked, stopping at
        the first that passes. The seal's own reasons refuse (visual_block); no answer is UNMEASURED, never a refusal; a
        candidate after the slot's first pass is not asked (the seal asks it only if it ever plays)."""
        import visual_pin as VP
        from m1 import episode as EP

        def slot(i):
            got, asked = [], 0
            for k in sorted((k for k in heard if k.split(".")[0] == str(i) and out[k]["status"] == PASS),
                            key=lambda k: int(k.split(".")[1])):
                v = self.recorded_visual(heard[k])
                if v is None:
                    if asked >= EP.VISUAL_PER_SLOT:
                        break
                    asked += 1
                    v = VP.visual_for(self.router, heard[k], self.work_dir, self.vcache)
                got.append((k, v))
                if v.get("measured") and visual_block(v, i == 0) == (None, None):
                    break
            return got
        with ThreadPoolExecutor(max_workers=max(1, n_slots)) as ex:
            res = list(ex.map(slot, range(n_slots)))
        for got in res:
            for k, v in got:
                out[k]["visual_record"] = {x: v.get(x) for x in ("measured", "flags", "formats", "backend", "why",
                                                                 "cached", "replayed", "usd")}
                stage, why = visual_block(v, k.startswith("0.")) if v.get("measured") else (None, None)
                if not v.get("measured"):
                    out[k].update(status=UNMEASURED, stage="the visual check", why=str(v.get("why"))[:300])
                elif stage:
                    out[k].update(status=FAIL, stage=stage, why=str(why)[:400], visual="FAIL")
                else:
                    out[k]["visual"] = "PASS"

    def lock(self, lineup):
        """The render's lock on the line-up in play order -> ({slot: row}, pre). A clip it corrects is swapped for the
        clip on the audio's words (package.heard), its verdicts asked again on those words."""
        try:
            pre = self.lock_check(lineup)
        except Exception as e:                 # noqa: BLE001  no verdict is never a pass
            import lock_precheck as LP
            pre = LP.failed(e)
        self.rec["lock"].append({"lineup": [m["moment_id"] for m in lineup], "ok": pre.get("ok"),
                                 "request_id": pre.get("request_id"), "error": pre.get("error"),
                                 "segments": [{k: r.get(k) for k in ("video_id", "start", "end", "verdict", "outcome",
                                                                     "why")} for r in pre.get("segments") or []]})
        rows = pre.get("segments") if isinstance(pre.get("segments"), list) else []
        return ({i: rows[i] for i in range(len(rows))} if len(rows) == len(lineup) else {}), pre

    def run(self):
        cands = self.candidates()
        idx = [0] * len(cands)
        rounds = 0
        labels = PK.labels(len(cands))

        def advance(failed, stage, status, why):
            nonlocal rounds
            if rounds >= ROUNDS:
                raise Stop("INDETERMINATE" if status == UNMEASURED else "HARD_REJECTED", stage,
                           f"the {ROUNDS} replacement rounds are spent; still failing: {why}")
            for i in failed:
                if idx[i] + 1 >= len(cands[i]):
                    raise Stop("INDETERMINATE" if status == UNMEASURED else "HARD_REJECTED", stage,
                               f"{labels[i]}: no alternate left; {why}")
            rounds += 1
            for i in failed:
                idx[i] += 1
                self.rec["amendments"].append({"kind": "clip replaced by its alternate", "slot": labels[i],
                                               "alternate": idx[i], "stage": stage, "why": why[:400]})
            self.rec["rounds"].append({"round": rounds, "stage": stage, "replaced": {labels[i]: idx[i] for i in failed},
                                       "why": why[:400]})
            self.say(f"  ROUND {rounds}: {stage}: replaced {[labels[i] for i in failed]} ({why[:200]})")

        while True:
            lineup = [cands[i][idx[i]] for i in range(len(cands))]
            ids = [m["moment_id"] for m in lineup]
            self.rec["lineups"].append({"ids": ids, "round": rounds})
            self.say(f"  LINE-UP (round {rounds}): {ids}")
            free = {i: self.free(m, "hook" if i == 0 else "clip") for i, m in enumerate(lineup)}
            bad = [i for i, w in free.items() if w]
            for i in bad:
                self.rec["candidates"][f"{i}.{idx[i]}"]["free"] = free[i]
            if bad:
                advance(bad, "free rules", FAIL, "; ".join(f"{labels[i]}: {free[i]}" for i in bad))
                continue
            chans = [m["channel_id"] for m in lineup]
            vids = [m["video_id"] for m in lineup]
            repeat_ok = bool((self.man.get("supply_exception") or "").strip()) and \
                len(set(chans[1:])) == len(chans[1:])          # the opener's channel once more, never two clips' (R5)
            if (len(set(chans)) != len(chans) and not repeat_ok) or len(set(vids)) != len(vids):
                dup = next(i for i in range(1, len(lineup)) if (chans[i] in chans[:i] and not repeat_ok) or
                           vids[i] in vids[:i])
                advance([dup], "line-up rules", FAIL, f"{labels[dup]}: one clip a channel and a video (L-y 4)")
                continue
            rows, pre = self.lock(lineup)
            if not rows:
                raise Stop("INDETERMINATE", "lock", f"the render's lock gave no verdict: {pre.get('error')}")
            lk = {i: rows[i].get("verdict") for i in rows}
            held = [i for i, v in lk.items() if v == "hold"]
            err = [i for i, v in lk.items() if v not in ("pass", "adopt", "hold")]
            if len(err) == len(lineup):        # no segment answered: the service, not the clips (no round is spent)
                raise Stop("INDETERMINATE", "lock", f"the render's lock answered no segment: {pre.get('error')}")
            if held or err:
                advance(held + err, "lock", UNMEASURED if err and not held else FAIL,
                        "; ".join(f"{labels[i]}: {lk[i]}: {rows[i].get('why')}" for i in held + err))
                continue
            heard = {}
            for i in range(len(lineup)):       # ruling 163 (2): a clip the lock corrects is judged on the audio's words
                cm = PK.heard(lineup[i], rows[i]) if lk[i] == "adopt" else None
                if cm is not None:
                    heard[i] = cm
                    self.rec["amendments"].append({"kind": "words corrected from the audio (the render's lock)",
                                                   "slot": labels[i], "was": lineup[i]["text"],
                                                   "now": cm["text"], "corrected": cm["heard"]["corrected"]})
            lineup = [heard.get(i, m) for i, m in enumerate(lineup)]
            lineup = [m if i == 0 else dict(m, preceding=preceding(lineup[i - 1])) for i, m in enumerate(lineup)]
            with ThreadPoolExecutor(max_workers=len(lineup)) as ex:
                futs = {i: ex.submit(self.ask_clip, dict(m), "hook" if i == 0 else "clip", rows.get(i))
                        for i, m in enumerate(lineup) if m["moment_id"] not in self.clip_rec or
                        self.clip_rec[m["moment_id"]].get("after") != (m.get("preceding") or {}).get("of")}
                for i, fu in futs.items():
                    st, ch, mm = fu.result()
                    self.clip_rec[lineup[i]["moment_id"]] = {"status": st, "checks": ch, "moment": mm,
                                                             "after": (lineup[i].get("preceding") or {}).get("of")}
            for i, m in enumerate(lineup):
                cr = self.clip_rec[m["moment_id"]]
                self.rec["candidates"][f"{i}.{idx[i]}"]["checks"] = cr["checks"]
                self.rec["candidates"][f"{i}.{idx[i]}"]["status"] = cr["status"]
            bad = [i for i, m in enumerate(lineup) if self.clip_rec[m["moment_id"]]["status"] != PASS]
            if bad:
                st = UNMEASURED if all(self.clip_rec[lineup[i]["moment_id"]]["status"] == UNMEASURED for i in bad) \
                    else FAIL
                advance(bad, "clips", st, "; ".join(
                    f"{labels[i]}: {self.clip_rec[lineup[i]['moment_id']]['status']} "
                    f"{json.dumps(self.clip_rec[lineup[i]['moment_id']]['checks'], default=str)[-300:]}" for i in bad))
                continue
            segs = [self.clip_rec[m["moment_id"]]["moment"] for m in lineup]
            out = self.lineup_checks(segs, labels, pre)
            if out.get("replace") is not None:
                advance(out["replace"], out["stage"], out["status"], out["why"])
                continue
            return out["package"]

    def lineup_checks(self, segs, labels, pre):
        """The line-up's own checks, then the lines -> {"package"} or {"replace": [slot indexes], "stage", "status",
        "why"}; raises Stop for what no alternate can fix."""
        two, f2 = PK.second_screen(self.router, {m["moment_id"]: m for m in segs}, self.a_first, self.sources, self.ctx,
                                   log=self.say, cache=self.caches["step_a"], batch=len(segs))
        for i, m in enumerate(segs):              # THE OWNER'S RULING (2 Dec 18:25 ET): a semantic disagreement
            mid = m["moment_id"]                  # on a conditional the speaker asserts (conditional_by_ruling)
            if mid in two or list(f2.get(mid) or []) != ["NOT_OWN_SINCERE"]:
                continue
            second = self.second_raw(mid)
            why = conditional_by_ruling(m, self.a_first.get(mid), second)
            if why:
                two[mid] = [self.a_first[mid], dict(second, owner_ruling=why)]
                self.ruled[mid] = {"label": labels[i], "decision": "PASS BY OWNER RULING (PBX, 2 Dec 2026 18:25 ET)",
                                   "why": why, "ruling": OWNER_RULING_1825, "refused_by": f2.pop(mid),
                                   "first": self.a_first.get(mid), "second": second}
                self.say(f"  {labels[i]}: {why}")
        if segs and segs[0]["moment_id"] not in two and f2.get(segs[0]["moment_id"]) and \
                not set(f2[segs[0]["moment_id"]]) - owner_rulings().CODES:   # THE OWNER'S RULING A: the opener alone
            mid = segs[0]["moment_id"]
            second = self.second_raw(mid)
            second2, f_2, ruled = opener_ruling_a(segs[0], second, list(f2[mid]))
            if ruled and isinstance(self.a_first.get(mid), dict):
                two[mid] = [self.a_first[mid], second2]
                self.ruled_a[mid] = dict(ruled, family="second", label=labels[0], backend=(second or {}).get("backend"),
                                         refused_by=f2.pop(mid))
                self.say(f"  {labels[0]}: {ruled['why']}")
        for i, m in enumerate(segs):              # THE EXECUTION OWNER'S NARROW RULING ON 63d4eb7f (11 Dec 06:55 ET)
            mid = m["moment_id"]
            if mid in two or list(f2.get(mid) or []) != ["RETRACTION"] or not isinstance(self.a_first.get(mid), dict):
                continue
            got = owner_rulings().retraction_ruling(m, self.second_raw(mid))
            if got:
                two[mid] = [self.a_first[mid], got[2]]
                self.retraction_ruled(mid, got, "second", labels[i], None, refused_by=f2.pop(mid))
        self.rec["second_family"] = {"pass": {k: [x.get("backend") for x in v] for k, v in two.items()},
                                     "fail": f2}
        bad = [i for i, m in enumerate(segs) if m["moment_id"] not in two]
        if bad:
            held = all(PK.is_held(f2.get(segs[i]["moment_id"])) for i in bad)
            return {"replace": bad, "stage": "step A, second family", "status": UNMEASURED if held else FAIL,
                    "why": "; ".join(f"{labels[i]}: {f2.get(segs[i]['moment_id'])}" for i in bad)}
        self.a_two.update(two)
        st = PK.stand_with_soft(segs)
        self.rec["stand_alone"] = {"ok": st.get("ok"), "rows": st.get("rows"),
                                   "medley_names_bitcoin": st.get("medley_names_bitcoin")}
        if st.get("ok") is not True:
            rows_bad = [i for i, r in enumerate(st.get("rows") or []) if not r.get("pass")]
            if rows_bad:
                return {"replace": rows_bad, "stage": "stand-alone", "status": FAIL,
                        "why": "; ".join(f"{labels[i]}: {st['rows'][i]}" for i in rows_bad)[:600]}
            raise Stop("HARD_REJECTED", "stand-alone", f"the line-up does not name Bitcoin: {st.get('medley_names_bitcoin')}")
        ok_m, med = PK.medley(self.router, segs, self.ctx, self.wv, writer_family=self.wf)
        self.rec["medley"] = {k: med.get(k) for k in ("through_line", "clips", "joins", "flagged", "backend", "measured",
                                                      "bar", "floors", "error")}
        if not med.get("measured"):
            raise Stop("INDETERMINATE", "medley", f"the blind clips-alone verdict gave no answer: {med.get('error')}")
        flagged = list(med.get("flagged") or [])
        floor = (med.get("floors") or {}).get("clip", PK.COHERENCE_MIN)
        low = [i for i, lb in enumerate(labels) if i and (med.get("clips") or {}).get(lb, 5) < floor]
        if not ok_m:
            if low:
                return {"replace": low, "stage": "medley", "status": FAIL,
                        "why": f"the blind clips-alone verdict rated {[labels[i] for i in low]} under {floor}"}
            if len(flagged) > PK.LY_MAX_BRIDGES:
                k = PK.joins(labels).index(flagged[-1]) + 1
                return {"replace": [k], "stage": "medley", "status": FAIL,
                        "why": f"{len(flagged)} joins a viewer cannot follow: {flagged}"}
            raise Stop("HARD_REJECTED", "medley", f"the blind clips-alone verdict: no through-line or the opener "
                                                  f"under its bar ({med.get('through_line')!r}; hook {med.get('hook_own')})")
        lined = dict(self.man.get("bridges") or {})      # the manifest's line before the closing line: it PLAYS
        js = PK.joins(labels)
        unconfirmed = [j for j in lined if j not in flagged]
        if unconfirmed:                        # never dropped: R11 plays it only with the blind check's confirmation
            j = unconfirmed[0]
            raise Stop("HARD_REJECTED", "medley", f"the manifest's line at {j} is not confirmed by the blind check (it "
                                                  f"finds the join followable: {(med.get('joins') or {}).get(j)}); "
                                                  f"the release plays a line before the closing line only with that "
                                                  f"confirmation (R11), and the driver never drops a manifest line: "
                                                  f"the manifest must be amended")
        missing = [j for j in flagged if j not in lined]
        if missing:                            # a join no viewer can follow, and no line of the manifest there
            k = js.index(missing[0]) + 1
            return {"replace": [k], "stage": "medley", "status": FAIL,
                    "why": f"the blind check cannot follow {missing[0]} and the manifest has no line there"}
        bridge = None
        if flagged:                            # the manifest's line, at the join the blind check flagged (R11)
            j = flagged[0]
            offer = lined[j]
            bridge = {"join": j, "after": js.index(j), "texts": [offer["text"]] +
                      ([offer["rewrite"]] if offer.get("rewrite") else []), "why": offer["why"],
                      "confirmed_by": {"join": j, "why": med["joins"][j]["why"], "backend": med.get("backend")}}
        titles = title_tries(self.man, segs)     # R3 (the execution owner, 11 Dec 2026 12:55 ET): our own words never
        for t_n, title in enumerate(titles):    # cost a video: a title the gates refuse gives way to the next
            if t_n:
                self.rec["amendments"].append({"kind": f"title fallback {t_n} (R3: {title['source']})",
                                               "title": title["text"], "why": str(got.get("why"))[:300]})
            self.title_now = title["text"]          # the manifest itself is never rewritten
            for b_try, b_text in enumerate((bridge or {}).get("texts") or [None]):
                got = self.lines(segs, labels, med, ok_m, bridge, b_text, pre)
                if got.get("package") is not None or got.get("replace") is not None:
                    return got
                if got.get("bridge_failed") and b_try + 1 < len((bridge or {}).get("texts") or []):
                    self.rec["amendments"].append({"kind": "bridge rewritten (the manifest's one rewrite)",
                                                   "join": bridge["join"], "text": bridge["texts"][b_try + 1],
                                                   "why": got["why"][:300]})
                    continue
                if got.get("bridge_failed"):
                    k = bridge["after"] + 1
                    return {"replace": [k], "stage": "lines", "status": FAIL,
                            "why": f"the required bridge at {bridge['join']} failed as written and rewritten: "
                                   f"{got['why']}"}
                break
            if got.get("title_failed") and t_n + 1 < len(titles):
                continue                         # the same gates judge the next title (nothing relaxed)
            raise Stop("HARD_REJECTED", got.get("stage", "lines"), got.get("why", "the lines did not pass"))
        raise Stop("HARD_REJECTED", "lines", "no line passed")

    def fields(self, segs, takeaway, bridge, b_text, med):
        ids = [m["moment_id"] for m in segs]
        f = {"type": "moments", "angle": self.man["story"]["headline"],
             "takeaway": {"text": takeaway, "cites": ids} if takeaway else None,
             "bridge": None, "bridge_after": None,
             "title": {"text": getattr(self, "title_now", None) or self.man["title"], "cites": ids},
             "caption": {"text": self.man["caption"], "cites": ids},
             "supply_exception": self.man.get("supply_exception"), "no_voice": None}
        if bridge is not None and b_text:
            k = bridge["after"]
            f.update(bridge={"text": b_text, "cites": [ids[k], ids[k + 1]], "why": bridge["why"]}, bridge_after=k,
                     bridge_confirmed_by=bridge["confirmed_by"])
        return f

    def lines(self, segs, labels, med, ok_m, bridge, b_text, pre):
        """The manifest's closing line, then its rewrites; none passing: no closing line (flagged), when it may be."""
        by = {m["moment_id"]: m for m in segs}
        ids = [m["moment_id"] for m in segs]
        tries = list(self.man["closing"])
        last_why, on_merit = None, False       # on_merit: a try failed its own checks, not only the length rules
        with ThreadPoolExecutor(max_workers=2) as pool:
            for n, text in enumerate(tries + [None]):
                if text is None and not on_merit:      # the owner omits the closing line when it fails its value /
                    return {"bridge_failed": bridge is not None and bool(b_text), "stage": "lines",   # fidelity
                            "why": f"every closing line failed only the length rules ({last_why}): that is not "
                                   f"the owner's omission case"}
                f = self.fields(segs, text, bridge, b_text, med)
                if text is None:                       # THE OWNER (2 Dec): omitted and flagged; a confirmed line before
                    f["no_voice"] = {"why": f"no closing line passed its checks after {len(tries)} tries "   # it stays
                                            f"({last_why})", "ruling": "162 (2)",
                                     **({"kept": f"the confirmed line at {bridge['join']}"} if bridge and b_text
                                        else {})}
                kind = f"m1 manifest {self.man['story']['id']}: the editor's lines" + (
                    f", closing line try {n + 1}" if text else ", no closing line")
                pk = m1_assemble(ids, by, f, self.ctx, kind)
                pk["medley"] = med
                cheap, det, dup, rt_ok, r4_res = m1_cheap(pk, self.a_first, self.levels, self.ctx.now)
                entry = {"try": n + 1, "closing": text, "bridge": b_text, "runtime": pk["runtime_s_estimate"],
                         "cheap": cheap}
                self.rec["lines"].append(entry)
                mine = [v for v in cheap if v.get("slot") in ("takeaway",) or v.get("rule") in ("RUNTIME", "R4")]
                b_bad = [v for v in cheap if v.get("slot") in ("intro", "bridge_1")]
                other = [v for v in cheap if v not in mine and v not in b_bad]
                if other:
                    return {"bridge_failed": False, "stage": "lines",
                            "title_failed": any(v.get("slot") == "title" for v in other),
                            "why": f"the manifest's title / caption / shape fail: {other}"[:600]}
                if b_bad:
                    return {"bridge_failed": True, "why": f"{b_bad}"[:400]}
                if mine:
                    last_why = f"{[v['rule'] for v in mine]}"
                    on_merit |= any(v.get("rule") not in ("RUNTIME", "R4") for v in mine)
                    continue
                val = None
                if text:
                    val = PK.takeaway_value(self.router, segs, self.ctx, text, self.wv, self.wf)
                    entry["value"] = {k: val.get(k) for k in ("ok", "measured", "adds", "no_restate", "missed", "short",
                                                              "why", "backend")}
                    if not val.get("ok"):
                        last_why, on_merit = f"value: {val.get('why')}", True
                        continue
                fid, cx = PK.paid_gates(self.router, pk, self.sources, self.a_first, self.levels, self.ctx.now, self.wv,
                                        self.wf, pool)
                entry["fidelity"] = {"ok": fid.get("ok"), "measured": fid.get("measured"),
                                     "violations": fid.get("violations"), "backend": fid.get("backend")}
                entry["context"] = {"ok": cx.get("ok"), "measured": cx.get("measured"),
                                    "violations": cx.get("violations"), "backends": cx.get("backends")}
                if not fid.get("measured") or not cx.get("measured"):
                    raise Stop("INDETERMINATE", "lines", f"no fidelity / context verdict: fidelity measured "
                                                         f"{fid.get('measured')}, context measured {cx.get('measured')}")
                fv = fid.get("violations") or []
                if [v for v in fv if v.get("slot") in ("intro", "bridge_1")]:
                    return {"bridge_failed": True, "why": f"fidelity: {fv}"[:400]}
                if [v for v in fv if v.get("slot") in ("title", "caption")]:
                    return {"bridge_failed": False, "stage": "lines", "why": f"fidelity of the title / caption: {fv}"[:600],
                            "title_failed": any(v.get("slot") == "title" for v in fv)}
                if not fid.get("ok"):
                    last_why, on_merit = f"fidelity: {fv}"[:300], True
                    continue
                if not cx.get("ok"):
                    vs = cx.get("violations") or []
                    framing = [v for v in vs if v.get("rule") in PK.VO_DEPENDENT]
                    if framing and text:
                        last_why, on_merit = f"context (the line's framing): {framing}"[:300], True
                        continue
                    seg_bad = sorted({labels.index(v["segment"]) for v in vs if v.get("segment") in labels})
                    if seg_bad:
                        return {"replace": seg_bad, "stage": "context", "status": FAIL, "why": f"context: {vs}"[:600]}
                    return {"bridge_failed": False, "stage": "context", "why": f"context: {vs}"[:600],   # R3: with no
                            "title_failed": bool(framing) and not text}      # line playing, the framing is the title's
                if text or (bridge and b_text):        # a VO line plays: coherence judges the package with it
                    ok_c, coh = PK.coherence(self.router, pk, self.wv, writer_family=self.wf, hook=segs[0])
                else:
                    ok_c, coh = True, dict(med, vo_point=None, note="no VO line: the clips-alone verdict is the "
                                                                    "coherence verdict (ruling 162 (2))")
                entry["coherence"] = {k: coh.get(k) for k in ("through_line", "clips", "vo_point", "backend",
                                                              "measured", "error")}
                if not coh.get("measured"):
                    raise Stop("INDETERMINATE", "coherence", f"no coherence verdict: {coh.get('error')}")
                if not ok_c:
                    cfl = coh.get("floors") or PK.STANDARD_LINEUP["coherence"]
                    low = [i for i, lb in enumerate(labels) if i and (coh.get("clips") or {}).get(lb, 5) < cfl["clip"]]
                    if low:
                        return {"replace": low, "stage": "coherence", "status": FAIL,
                                "why": f"coherence rated {[labels[i] for i in low]} under {cfl['clip']}"}
                    last_why, on_merit = f"coherence: the line's point {coh.get('vo_point')}", True
                    continue
                return {"package": self.seal(pk, segs, labels, fid, cx, dup, rt_ok, r4_res, ok_c, coh, ok_m, med, val,
                                             pre, no_line=text is None, closing_try=n + 1)}
        return {"bridge_failed": False, "stage": "lines", "why": f"no closing line passed and the clips alone do not "
                                                                 f"land the runtime: {last_why}"}

    def seal(self, pk, segs, labels, fid, cx, dup, rt_ok, r4_res, ok_c, coh, ok_m, med, val, pre, no_line, closing_try):
        import house_style as HS
        import lock_precheck as LP
        import speakers as SP
        mids = {sg["moment_id"]: sg["label"] for sg in pk["segments"]}
        got = {m["moment_id"]: (self.exc_of(m), self.tru_of(m)) for m in segs}
        pk["gates"] = PK.inventory(fid, dup, rt_ok, r4_res, cx, {sg["label"]: self.a_first[sg["moment_id"]]
                                                                 for sg in pk["segments"]},
                                   {k: v for k, (v, _) in got.items()}, {k: v for k, (_, v) in got.items()},
                                   ok_c, coh, medley=(ok_m, med), shape=m1_shape(pk), short=m1_short(pk),
                                   style=HS.lint_lines(pk["lines"]), hook=segs[0].get("hook_onset"),
                                   stand=PK.stand_with_soft(segs), visual=[m.get("visual") for m in segs],
                                   out_edge=[m.get("out_edge") for m in segs], value=val, soft=False,
                                   chan_of={sg["moment_id"]: sg.get("channel") for sg in pk["segments"]},
                                   who={sg["label"]: sg.get("channel") for sg in pk["segments"]},
                                   seg_flags={sg["label"]: None for sg in pk["segments"]}, mids=mids, no_line=no_line)
        pk["gates"]["ly_shape"]["by"] = M1_SHAPE_BY           # the row names its real producer (never relabelled)
        if pk["gates"]["runtime"].get("status") == "FLAGGED":     # the owner's 2 Dec length rule (m1_short)
            pk["gates"]["runtime"]["authority"] = OWNER_RUNTIME
            self.rec["amendments"].append({"kind": "runtime flagged, not stopped (the owner, 2 Dec 2026)",
                                           "estimate_s": pk["runtime_s_estimate"],
                                           "flag": pk["gates"]["runtime"]["flags"], "authority": OWNER_RUNTIME})
        import package_pin
        probs = package_pin.gate_problems(pk["gates"], package_pin.required_gates(pk))
        if probs:
            raise Stop("HARD_REJECTED", "seal", f"a required gate is not exactly PASS: {probs}")
        if no_line:
            self.rec["amendments"].append({"kind": "no closing line (flagged no_closing_line)",
                                           "why": pk["no_voice"]["why"]})
        elif closing_try > 1:
            self.rec["amendments"].append({"kind": "closing line rewritten (the manifest's rewrite)",
                                           "try": closing_try, "text": pk["vo"]["bridges"][-1]})
        pk["models"] = {"writer": f"the manifest's editor ({self.man['editor']['by']})", "medley": med.get("backend"),
                        "fidelity_verdict": fid.get("backend"), "context": cx.get("backends"),
                        "coherence": coh.get("backend"), "value": (val or {}).get("backend")}
        pk["checks"] = {"fidelity": fid, "context": cx, "coherence": coh, "medley": med, "value": val}
        try:
            pk = LP.apply(pk, pre)
        except ValueError as e:
            raise Stop("HARD_REJECTED", "seal", f"the lock pre-check does not cover this package: {e}")
        why2 = PK.seal_second_refusal(self.router, [sg for sg in pk["segments"] if sg["moment_id"] not in self.ruled],
                                      self.a_first, self.a_two)       # a ruled clip: the owner's ruling, both kept
        if self.ruled:
            self.rec["second_family"]["owner_ruling"] = self.ruled
            self.rec["amendments"].append({"kind": "step A's second family overruled by the owner's ruling (PBX, 2 Dec "
                                                   "2026 18:25 ET): a conditional the speaker asserts",
                                           "clips": {mid: r["why"] for mid, r in self.ruled.items()}})
        if self.ruled_a and any(sg["moment_id"] in self.ruled_a for sg in pk["segments"]):
            OR = owner_rulings()
            got = {mid: r for mid, r in self.ruled_a.items() if any(sg["moment_id"] == mid for sg in pk["segments"])}
            self.rec["owner_ruling_a"] = {"ruling": OR.RULING_A_ID, "decision": OR.DECISION_A,
                                          "words": OR.RULING_A_WORDS, "clips": got}
            self.rec["amendments"].append({"kind": f"the opener's step A passed by the owner's ruling A (PBX, 11 Dec 2026 "
                                                   f"00:55 ET; ruling {OR.RULING_A_ID}): its own complete claim",
                                           "clips": {mid: r["why"] for mid, r in got.items()}})
        if self.ruled_63d4 and any(sg["moment_id"] in self.ruled_63d4 for sg in pk["segments"]):
            OR = owner_rulings()
            got = {mid: r for mid, r in self.ruled_63d4.items() if any(sg["moment_id"] == mid for sg in pk["segments"])}
            self.rec["owner_ruling_63d4"] = {"ruling": OR.RULING_63D4_ID, "decision": OR.DECISION_63D4,
                                             "words": OR.RULING_63D4_WORDS, "flag": OR.RULING_63D4_FLAG, "clips": got}
            self.rec["amendments"].append({"kind": f"step A's RETRACTION passed by the execution owner's narrow ruling "
                                                   f"on 63d4eb7f (11 Dec 2026 06:55 ET; ruling {OR.RULING_63D4_ID}): a "
                                                   f"later clarification, not a retraction",
                                           "clips": {mid: r["why"] for mid, r in got.items()}})
        if self.ruled_d and any(sg["moment_id"] in self.ruled_d for sg in pk["segments"]):
            OR = owner_rulings()
            got = {mid: r for mid, r in self.ruled_d.items() if any(sg["moment_id"] == mid for sg in pk["segments"])}
            self.rec["resolution_d"] = {"resolution": OR.RESOLUTION_D_ID, "decision": OR.DECISION_D,
                                        "words": OR.RESOLUTION_D_WORDS, "clips": got}
            self.rec["amendments"].append({"kind": f"step A's RETRACTION passed by Resolution D (the execution owner, 11 "
                                                   f"Dec 2026 06:20 ET; {OR.RESOLUTION_D_ID}): a speech disfluency",
                                           "clips": {mid: r["why"] for mid, r in got.items()}})
        if why2:
            raise Stop("HARD_REJECTED", "seal", why2)
        SP.attribute_package(self.router, pk, self.sources, log=self.say)
        now = self.ctx.now
        probs = LP.pin_problems(pk) + package_pin.window_problems(pk["segments"], now)
        if probs:
            raise Stop("HARD_REJECTED", "seal", "; ".join(probs))
        ages = {}
        for sg in pk["segments"]:
            a = package_pin.age_hours(sg, now)
            sg["age_h_at_seal"] = round(a, 2)
            ages[sg["label"]] = round(a, 2)
        pk["freshness"] = {"window_h": package_pin.window_h(), "setting": package_pin.WINDOW_ENV,
                           "clock": now.isoformat(timespec="seconds"), "ages_h": ages,
                           "rule": "the owner, 2 Dec 2026: clips up to 72 h, the freshest that work; each clip's "
                                   "age sealed on its segment (age_h_at_seal)"}
        if package_pin.formats_of(pk["segments"]) is not None:
            raise Stop("HARD_REJECTED", "seal", "a clip's visual record allows 16:9 only: milestone 1 delivers both")
        live, _ = PK._live_bar()
        pk["hook_bar"] = PK.hook_bar_mark(live)
        lm = PK.lineup_bar_mark(med, coh)
        if lm:
            pk["lineup_bar"] = lm
        sm = PK.stand_alone_mark(pk["segments"])
        if sm:
            pk["stand_alone_bar"] = sm
        return pk

    def retraction_ruled(self, mid, got, family, label, checks, refused_by=None):
        """Record a RETRACTION passed by a ruling (owner_rulings.retraction_ruling's (kind, why, ruled copy)): the
        clip's step-A record (the first family), the run's own dict of that ruling, and the log."""
        OR = owner_rulings()
        kind, why, ruled = got
        if kind == "63d4":
            raw = ruled["owner_ruling_63d4"]["raw_retraction"]
            mark = {"verdict": OR.PASS_BY_RULING_63D4, "ruling_63d4": OR.RULING_63D4_ID}
            book = self.ruled_63d4
        else:
            raw = ruled["resolution_d"]["raw_retraction"]
            mark = {"verdict": OR.PASS_BY_RESOLUTION_D, "resolution_d": OR.RESOLUTION_D_ID,
                    "quoted": ruled["resolution_d"]["quoted"]}
            book = self.ruled_d
        if checks is not None:
            checks["step_a_first"].update(fails=[], why=why, raw_retraction=raw, **mark)
        book[mid] = dict({"family": family, "label": label, "why": why, "backend": ruled.get("backend"),
                          "raw_retraction": raw}, **({"refused_by": refused_by} if refused_by is not None else {}))
        self.say(f"  {label} {mid}: {why}")

    def second_raw(self, mid):
        """The second family's own step-A verdict on this clip, as second_screen recorded it in the run's step-A cache
        (the verdict off the first verdict's vendor), or None."""
        try:
            with open(self.caches["step_a"]) as f:
                d = json.load(f)
        except (OSError, ValueError):
            return None
        first = (self.a_first.get(mid) or {}).get("backend")
        for key, by_backend in d.items():
            if str(key).split(":")[0] == mid and isinstance(by_backend, dict):
                for backend, v in by_backend.items():
                    if backend != first and isinstance(v, dict):
                        return dict(v, backend=v.get("backend") or backend)
        return None

    def exc_of(self, m):
        return PK.exclusion_for(self.router, m, self.sources, self.exc)       # cached: asked once a clip

    def tru_of(self, m):
        """The clip's second-listen record as the lock settled it (asked once a clip, in ask_clip)."""
        return self.settled.get(m["moment_id"]) or PK.truth_for(self.router, m, self.work_dir, self.tru)


def plan_of(pk, manifest):
    """The plan as verified, for the fidelity guard: the clips in order with their exact words and source spans, and the
    host lines at their places."""
    vo = pk["vo"]
    return {"manifest_sha256": manifest_sha(manifest), "story": manifest["story"],
            "segments": [{"label": sg["label"], "video_id": sg["video_id"], "channel": sg["channel"],
                          "start": round(float(sg["start"]), 3), "end": round(float(sg["end"]), 3), "text": sg["text"],
                          "moment_id": sg["moment_id"]} for sg in pk["segments"]],
            "lines": {"intro": vo.get("intro"), "bridges": [{"text": t, "after_clip": a} for t, a in
                                                           zip(vo.get("bridges") or [], vo.get("bridges_after_clip")
                                                               or [])]},
            "title": pk["title"], "caption": pk["caption"], "signoff_expected": vo.get("signoff")}


# ── the entry point ──

def outcome_line(run, build_no, build_id, manifest, outcome, stage, why, pin=None, dollars=None, seconds=None):
    import outcomes as OC
    from zoneinfo import ZoneInfo
    return {"time": datetime.now(ZoneInfo("America/New_York")).isoformat(timespec="seconds"), "build": build_no,
            "build_id": build_id, "run": run, "story": (manifest or {}).get("story", {}).get("headline"),
            "story_id": (manifest or {}).get("story", {}).get("id"), "side": "builder", "path": "M1",
            "dollars": dollars, "pin": pin, "backfilled": False, "note": OC.plain_note(outcome, stage, why),
            "outcome": outcome, "stage": stage, "gate": str(why or "")[:300], "detail": str(why or "")[:1200],
            "seconds": seconds}


def lock_for(mode, out_dir, say, deadline_at, requests_dir=None, timeout_s=None):
    import lock_precheck as LP
    if mode != "on":
        return lambda segs: {"ok": False, "request_id": None, "segments": [],
                             "error": "not asked: --lock-precheck off (no verdict, never a pass)"}
    n = iter(range(1, 10 ** 6))

    def check(segs):
        left = None if deadline_at is None else max(0.0, deadline_at - time.time())
        t = min(x for x in (LP.TIMEOUT_S, timeout_s, left) if x is not None)
        return LP.check(segs, f"pp-m1.{os.path.basename(out_dir)}.{next(n)}", log=say, timeout_s=t,
                        **({"requests_dir": requests_dir} if requests_dir else {}))
    return check


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out-root", default=OUT_ROOT)
    ap.add_argument("--delivered", nargs="*", default=[], metavar="PIN")
    ap.add_argument("--since", default="2026-11-13T03:01:09Z")
    ap.add_argument("--work-dir", default=None, help="the audio and picture windows (default: <out>/work)")
    ap.add_argument("--records-root", default=OUT_ROOT, help="the m1 seal and screen folders whose recorded verdicts "
                    "are used first (clocked before this run's clock; '' for none)")
    ap.add_argument("--routing", default="heimdall_first")
    ap.add_argument("--lock-precheck", choices=("on", "off"), default="on")
    ap.add_argument("--lock-requests", default=None, help="the lock service's requests folder (default: the module's)")
    ap.add_argument("--lock-timeout-s", type=float, default=None)
    ap.add_argument("--build-no", type=int, default=None)
    ap.add_argument("--build-id", default=None)
    ap.add_argument("--out-dir-file", default=None)
    ap.add_argument("--deadline-at", type=float, default=None)
    ap.add_argument("--screen", action="store_true", help="THE EPISODE's shortlist screen (Run.screen): every "
                    "candidate through the free rules, the render's lock and step A's first family, recorded answers "
                    "reused; writes SCREEN.json; NEVER seals and writes no outcome line")
    ap.add_argument("--proof-clock", default=None, help="STEP 5 ONLY: the run's clock (ISO with a zone) for an offline "
                    "proof on a recorded line-up; a run with it NEVER seals (it stops before the pin, whatever passed)")
    a = ap.parse_args(argv)
    try:
        man = read_manifest(a.manifest)
    except (OSError, ValueError) as e:
        print(f"REFUSED: the manifest cannot be read: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    window = PPN.window_h()                                    # the one setting (raises on an unreadable one)
    now = datetime.now(timezone.utc)
    if a.proof_clock:                                          # STEP 5: an offline proof's recorded clock, never a seal
        now = datetime.fromisoformat(a.proof_clock.replace("Z", "+00:00"))
        if now.tzinfo is None:
            print("REFUSED: --proof-clock needs a zone", file=sys.stderr)
            return 2
    out_dir = os.path.join(a.out_root, ("proof_" if a.proof_clock else "screen_" if a.screen else "seal_") +
                           datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    os.makedirs(out_dir)
    if a.out_dir_file:
        with open(a.out_dir_file, "w") as f:
            f.write(out_dir + "\n")
    with open(os.path.join(out_dir, "MANIFEST.json"), "w") as f:
        json.dump(man, f, indent=1, ensure_ascii=False)
    logf = open(os.path.join(out_dir, "m1_seal.log"), "a")

    def say(s):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()
    import outcomes as OC
    import spend_ceiling as SC
    t0 = time.time()
    stopped = {}
    import signal
    try:                                                     # the launcher's `timeout` sends SIGTERM: a SystemExit, so
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # the record and the outcome line are still written
    except ValueError:                                       # not the main thread (a test): the default stays
        pass
    rec = {"manifest_sha256": manifest_sha(man), "window_h": window, "now": now.isoformat(), "argv": sys.argv[1:],
           **({"proof_clock": a.proof_clock, "proof": "STEP 5 offline proof: never seals"} if a.proof_clock else {})}
    result, pin_path = None, None
    try:
        spent0 = SC.peek()["spent"] if SC.peek().get("exists") else None
    except Exception:                                        # noqa: BLE001  read for the record only
        spent0 = None
    try:
        import proof_ledger as PLD
        if a.deadline_at is not None:
            PLD.arm_deadline(a.deadline_at)
        import ledger_build as LB
        import moments as M
        import proof_saved_runs as PS
        say(f"=== M1 SEAL {os.path.basename(out_dir)}: manifest {a.manifest} ({rec['manifest_sha256'][:12]}), story "
            f"{man['story']['id']} '{man['story']['headline']}', window {window:g} h ({PPN.WINDOW_ENV}), clock "
            f"{now.isoformat(timespec='seconds')}")
        delivered, _last, pins = PLD.delivered_pins(a.delivered) if a.delivered else ([], None, [])
        since = datetime.fromisoformat(a.since.replace("Z", "+00:00"))
        ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
        rows, rep = LB.rows(since, now, horizon_h=window, expiry_h=window if window != PPN.WINDOW_H else None)
        wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
        moments, sources, inputs = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                                   ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                                   word_pass_refused=wp_rep.get("refused") or [])
        rec["pool"] = {"rows": len(rows), "moments": len(moments), "excluded": rep.get("excluded"),
                       "expiry_h_in_force": rep.get("expiry_h_in_force"), "delivered_spans": len(delivered)}
        say(f"  pool: {len(rows)} rows, {len(moments)} moments ({json.dumps(rep.get('excluded'))})")
        import proof_ly as PL
        router = PLD.build_router(a.routing, None, None)
        router.deadline_at = a.deadline_at
        work = a.work_dir or os.path.join(out_dir, "work")
        os.makedirs(work, exist_ok=True)
        run = Run(man, router, moments, sources, ctx, delivered, work, out_dir,
                  lock_for(a.lock_precheck, out_dir, say, a.deadline_at, a.lock_requests, a.lock_timeout_s), say,
                  optout=M.optout_ids(), records_root=a.records_root)
        rec["run"] = run.rec
        if a.screen:                                           # the episode's shortlist screen: never a seal
            try:
                scr = run.screen()
            finally:                                           # its visual verdicts, for the seal and the record
                import visual_pin as VP
                VP.save_cache(run.caches["visual"], run.vcache)
            with open(os.path.join(out_dir, "SCREEN.json"), "w") as f:
                json.dump({"manifest_sha256": rec["manifest_sha256"], "now": rec["now"], "candidates": scr}, f, indent=1,
                          ensure_ascii=False, default=str)
            n = {st: sum(1 for x in scr.values() if x["status"] == st) for st in (PASS, FAIL, UNMEASURED)}
            raise Stop("SCREENED", "screen", f"{n[PASS]} passed, {n[FAIL]} refused, {n[UNMEASURED]} unmeasured")
        try:
            pk = run.run()
        finally:
            import visual_pin as VP
            VP.save_cache(run.caches["visual"], run.vcache)
        with open(os.path.join(out_dir, "M1_PLAN.json"), "w") as f:
            json.dump(plan_of(pk, man), f, indent=1, ensure_ascii=False)
        if a.proof_clock:                                      # STEP 5: a proof never seals; since 8 Dec (the
            proof_pin, _ = PPN.write_pin(pk, os.path.basename(out_dir), out_dir, name=PROOF_PIN_NAME)   # execution
            rec["proof_pin"] = proof_pin                       # owner's free replay) the pin it reached is written
            raise Stop("INDETERMINATE", "proof", f"an offline proof (--proof-clock) never seals: the pin it reached is "
                                                 f"written as {PROOF_PIN_NAME}, never a deliverable")
        pin_path, pin = PPN.write_pin(pk, os.path.basename(out_dir), out_dir, name=PIN_NAME)
        rec["pin"] = {"path": pin_path, "story_id": pin["story_id"],
                      "package_sha256": pin["moments_package"]["package_sha256"],
                      "review_flags": pin["moments_package"].get("review_flags")}
        result = ("SEALED", "seal", f"sealed {pin['moments_package']['package_sha256'][:16]}")
        say(f"SEALED {pin_path} ({pin['moments_package']['package_sha256'][:16]})")
    except Stop as e:
        result = (e.outcome, e.stage, e.why)
        say(f"STOP {e.outcome} at {e.stage}: {e.why}")
    except BaseException as e:                               # noqa: BLE001  recorded, never a pin: an error, the
        import traceback                                     # launch's deadline (providers.DeadlineStopped is a
        P = sys.modules.get("providers")                     # BaseException), a SIGTERM (SystemExit 143, below)
        deadline = P is not None and isinstance(e, getattr(P, "DeadlineStopped", ()))
        kind = "DEADLINE_STOPPED" if deadline else "INDETERMINATE"
        result = (kind, "build", f"{type(e).__name__}: {str(e)[:400]}")
        stopped["rc"] = 124 if deadline else (143 if isinstance(e, SystemExit) else 3)
        say(f"STOP {kind}: {traceback.format_exc()[-2000:]}")
    finally:
        if a.deadline_at is not None:
            import signal
            signal.setitimer(signal.ITIMER_REAL, 0)
        try:
            spent1 = SC.peek()["spent"] if SC.peek().get("exists") else None
        except Exception:                                    # noqa: BLE001
            spent1 = None
        rec["result"] = {"outcome": result[0] if result else "INDETERMINATE", "stage": result[1] if result else "build",
                         "why": result[2] if result else "no result"}
        rec["seconds"] = round(time.time() - t0, 1)
        rec["ledger_spent"] = {"before": spent0, "after": spent1}
        with open(os.path.join(out_dir, "M1_RECORD.json"), "w") as f:
            json.dump(rec, f, indent=1, default=str, ensure_ascii=False)
        dollars = round(spent1 - spent0, 4) if isinstance(spent0, (int, float)) and isinstance(spent1, (int, float)) \
            else None
        line = outcome_line(os.path.basename(out_dir), a.build_no, a.build_id, man, rec["result"]["outcome"],
                            rec["result"]["stage"], rec["result"]["why"], pin=pin_path, dollars=dollars,
                            seconds={"total": rec["seconds"]})
        try:
            if a.proof_clock or a.screen:                    # a proof or a screen is no build: M1_RECORD.json only
                say("  proof or screen: no outcome line (not a build)")
            else:
                OC.write_once(line)
        except Exception as e:                               # noqa: BLE001  said, never masks the build's end
            say(f"  the outcome line was NOT written: {type(e).__name__}: {e}")
        logf.close()
    return 0 if result and result[0] in ("SEALED", "SCREENED") else stopped.get("rc", 3)


if __name__ == "__main__":
    rc = main()
    sys.stdout.flush()
    os._exit(rc)                                             # no thread still waiting (a model call, a lock poll)
