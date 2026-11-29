"""pathc/checks.py: (d) the deterministic checks on a resolved plan. Free: no model, no network.

Each failure is {"check": ID, "slot": slot or None, "why": text}; docs/pathc/ENFORCEMENT_MAP.md lists every ID with
the law it enforces. Opener-only rules (O_*) run on the opener only; supporting clips get the supporting rules (S_*);
the package rules (P_*) run on the whole package; VO line rules (V_*) on every host line."""
import os
import re

import eligibility as E
import house_style as HS
import stand_alone as SA
import vo_fidelity as VF

MIN_CHANNELS = 3
MIN_CLIPS_S = 30.0
RUNTIME_MIN_S, RUNTIME_MAX_S = 30.0, 45.0
WINDOW_H = 12.0                         # package_pin.WINDOW_H (ruling 76)
CLIP_MIN_S, CLIP_MAX_S = 8.0, 25.0      # LAW 25 R5
VO_SHARE_MAX = 0.25                     # LAW 25 R4
BRIDGE_MAX_WORDS = 20                   # LAW 25 R4
CLOSING_MIN_WORDS, CLOSING_MAX_WORDS = 8, HS.TAKEAWAY_MAX_WORDS    # package.LY_TAKEAWAY_MIN/MAX_WORDS
PREROLL_S = 1.0                         # LAW 15
WPS_ESTIMATE = 2.3                      # words a second when no audio exists: the slower of the two 13 Nov stems
#   (references/pulse_fresh_2026-11-13/vo_audio: bridge 18 words / 7.68 s = 2.34, sign-off 20 words / 7.36 s = 2.72)
SPONSOR = re.compile(r"\b(sponsor(?:ed|s)?|promo code|use (?:my |our )?code|discount code|coupon|brought to you by|"
                     r"link(?:s)? (?:is |are )?(?:in|below) (?:the |my )?description|affiliate|free trial|"
                     r"\d+\s?(?:%|percent) off|sign up (?:today|now) at)\b", re.I)
READING = re.compile(r"\b(tweeted|tweets|posted|wrote|writes|quote|unquote|reads|reading from|he said|she said|"
                     r"they said|according to)\b", re.I)
NAMED = re.compile(r"\b[A-Z][a-z]+(?:\s[A-Z][a-z]+)+\b")          # a name ("Michael Saylor") in the clip itself
AGREEMENT = re.compile(r"\b(agree[sd]?|disagree[sd]?|both (?:say|said|agree)|everyone|all of them|unlike|"
                       r"contradict[s]?|echo(?:es|ed)?|consensus|on the same page)\b", re.I)
SPEAKER_VOICE = re.compile(r"\b(I|I'm|I've|my|me)\b")
CONTINUES = {"and", "but", "or", "so", "because", "which", "who", "that", "then", "plus", "also", "nor", "yet"}


def fail(check, slot, why):
    return {"check": check, "slot": slot, "why": why}


def channel_names(registry):
    out = set()
    for c in registry or []:
        for k in ("display_name", "slug"):
            if c.get(k):
                out.add(str(c[k]).lower())
        for k in ("handles", "aliases"):
            for h in c.get(k) or []:
                out.add(str(h).lower().lstrip("@"))
    return {n for n in out if len(n) >= 3}


def vo_seconds(text, audio_seconds=None):
    """(seconds with the pre-roll, basis): measured when audio exists, else ESTIMATED at WPS_ESTIMATE."""
    if audio_seconds is not None:
        return round(float(audio_seconds) + PREROLL_S, 2), "measured"
    return round(HS.words(text) / WPS_ESTIMATE + PREROLL_S, 2), "estimated"


def signoff_text(channels):
    names = list(dict.fromkeys(channels))
    joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", and " + names[-1]
    return f"Clips today from {joined}."


def clip_rules(slot, c, now, delivered, window_h=None):
    """window_h: STEP 8's owner revision 1 (the window the live run used, at most 72 h); default the 12 h rule."""
    out = []
    limit = WINDOW_H if window_h is None else window_h
    age = E.age_hours(c.get("published_at"), now)
    if age is None or age < 0 or age > limit:
        out.append(fail("C_AGE", slot, f"source age {age} h at the build (at most {limit} h)"))
    for d in delivered or ():
        try:
            if d.get("video_id") == c["video_id"] and float(d["start"]) < c["end"] and c["start"] < float(d["end"]):
                out.append(fail("C_REUSE", slot, f"overlaps a delivered span {d.get('start')}-{d.get('end')}"))
        except (KeyError, TypeError, ValueError):
            out.append(fail("C_REUSE", slot, "a delivered span cannot be read (fail closed)"))
    if not CLIP_MIN_S <= c["duration"] <= CLIP_MAX_S:
        out.append(fail("C_LENGTH", slot, f"{c['duration']} s outside {CLIP_MIN_S}-{CLIP_MAX_S} s (R5)"))
    if SPONSOR.search(c["text"]):
        out.append(fail("C_SPONSOR", slot, f"sponsor words: {SPONSOR.search(c['text']).group(0)!r}"))
    rd = READING.search(c["text"])
    if rd and not NAMED.search(c["text"]):
        out.append(fail("C_ATTRIBUTION", slot, f"reads someone else's words ({rd.group(0)!r}) with no author named"))
    if slot == "opener":
        if not SA.BITCOIN.search(c["text"]):
            out.append(fail("O_KEYWORD", slot, "the opener does not name Bitcoin"))
        ok, why = SA.opener("hook", c["text"], moments=True)
        if not ok:
            out.append(fail("O_OPENING_WORD", slot, why))
        if not E.ends_statement(c["last_word"]):
            out.append(fail("O_STATEMENT", slot, f"the opener ends on {c['last_word']!r}, not a statement (R1)"))
    return out


def line_rules(slot, text, clip_texts, names):
    """A host line (bridge_* or closing) against the clips it may draw on."""
    out = []
    n = HS.words(text)
    if slot == "closing":
        if not CLOSING_MIN_WORDS <= n <= CLOSING_MAX_WORDS:
            out.append(fail("V_WORDS", slot, f"{n} words (the closing line is {CLOSING_MIN_WORDS}-{CLOSING_MAX_WORDS})"))
        if HS.sentence_count(text) != 1:
            out.append(fail("V_ONE_SENTENCE", slot, "the closing line is ONE sentence"))
    else:
        if n > BRIDGE_MAX_WORDS:
            out.append(fail("V_WORDS", slot, f"{n} words (a bridge is at most {BRIDGE_MAX_WORDS}, R4)"))
        if HS.sentence_count(text) != 1:
            out.append(fail("V_ONE_SENTENCE", slot, "a bridge is one sentence (minimum VO)"))
        first = (text.split() or [""])[0].strip("\"'“”,.").lower()
        if first in CONTINUES or (text[:1].islower()):
            out.append(fail("V_CONTINUES", slot, f"it opens on {first!r}: it would finish a speaker's sentence"))
    low = " " + re.sub(r"[^a-z0-9@ ]", " ", text.lower()) + " "
    for nm in sorted(names):
        if f" {re.sub(r'[^a-z0-9@ ]', ' ', nm)} " in low:
            out.append(fail("V_NAMES_CHANNEL", slot, f"it names {nm!r}"))
            break
    have = " ".join(clip_texts)
    for num in VF.numbers_of(text):
        if num not in VF.numbers_of(have):
            out.append(fail("V_UNSUPPORTED_NUMBER", slot, f"the number {num!r} is in no clip it draws on"))
    if AGREEMENT.search(text):
        out.append(fail("V_AGREEMENT", slot, f"it claims agreement or disagreement ({AGREEMENT.search(text).group(0)!r})"))
    if SPEAKER_VOICE.search(text):
        out.append(fail("V_SPEAKER_VOICE", slot, "first person: a viewer could take it for a speaker's words"))
    for v in HS.lint("takeaway" if slot == "closing" else "bridge", text):
        out.append(fail("V_HOUSE_STYLE", slot, v["detail"]))
    return out


def package_rules(clips, lines, runtime, min_channels=None, clips_floor=True):
    """clips: [(slot, resolved)] in play order; lines: [{slot, text, seconds, basis}], every kept host line and the
    sign-off; runtime: runtime_of(clips, lines).
    min_channels: the edition's channel minimum (default MIN_CHANNELS). STEP 9 sets 3, 2 or 1 from the menu: owner
    revision 2.
    clips_floor: the 30 s of source clips alone (P_CLIPS_S). STEP 9's owner revision puts the 30 s floor on the
    finished length instead, clips plus host lines: P_RUNTIME's lower bound. Path C's live plan passes False."""
    out = []
    need = MIN_CHANNELS if min_channels is None else min_channels
    chans = {c["channel_id"] for _, c in clips}
    if len(chans) < need:
        out.append(fail("P_CHANNELS", None, f"{len(chans)} channel(s), at least {need}"))
    secs = round(sum(c["duration"] for _, c in clips), 2)
    if clips_floor and secs < MIN_CLIPS_S:
        out.append(fail("P_CLIPS_S", None, f"{secs} s of clips, at least {MIN_CLIPS_S}"))
    if not RUNTIME_MIN_S <= runtime["total"] <= RUNTIME_MAX_S:
        out.append(fail("P_RUNTIME", None, f"{runtime['total']} s with every host line ({runtime['basis']}: measured "
                                           f"{runtime.get('measured')}, estimated {runtime.get('estimated')}), "
                                           f"{RUNTIME_MIN_S}-{RUNTIME_MAX_S}"))
    share = r4_share(clips, lines)
    if share > VO_SHARE_MAX:
        out.append(fail("P_VO_SHARE", None, f"host lines are {share:.0%} of the runtime as the renderer's R4 counts it "
                                            f"(max {VO_SHARE_MAX:.0%})"))
    for i, (sa, a) in enumerate(clips):
        for sb, b in clips[i + 1:]:
            if a["video_id"] == b["video_id"] and a["start"] < b["end"] and b["start"] < a["end"]:
                out.append(fail("P_OVERLAP", sb, f"overlaps {sa} in the same video (R2)"))
    return out


def r4_share(clips, lines):
    """The renderer's own R4 (edl_rules.rule_r4): the EDL's host lines (bridges and the closing line; the sign-off is
    not in the EDL's vo) at 2.5 words a second plus 1.0 s each, over the clips plus that."""
    vo_lines = [x for x in lines if x["slot"] != "signoff"]
    vo = sum(HS.words(x["text"]) for x in vo_lines) / 2.5 + len(vo_lines) * 1.0
    clips_s = sum(c["duration"] for _, c in clips)
    return vo / (clips_s + vo) if clips_s + vo > 0 else 0.0


def runtime_of(clips, lines):
    """The finished video's runtime: every clip and every host line with its pre-roll (the fixed brand outro tag is
    not counted: docs/pathc/STATUS.md QUESTION). basis "measured" only when every line's audio was measured."""
    c = round(sum(x["duration"] for _, x in clips), 2)
    v = round(sum(x["seconds"] for x in lines), 2)
    m = [x["slot"] for x in lines if x["basis"] == "measured"]
    e = [x["slot"] for x in lines if x["basis"] != "measured"]
    return {"total": round(c + v, 2), "clips": c, "lines": v, "measured": m, "estimated": e,
            "basis": "measured" if not e else "estimated" if not m else "measured + estimated"}
