"""THE OWNER'S RULING A (PBX, 11 Dec 2026 00:55 ET; docs/m1/OWNER_RULES_2026-12-11.md): an OPENER judged alone that
states a complete claim in its own words is not refused REFERENT_OUTSIDE or CONDITION_OUTSIDE merely because the wider
debate is not explained inside it.

Applied narrowly, as the 2 Dec 18:25 ET conditional ruling is (m1/seal_manifest.conditional_by_ruling). It applies
only to the opener asked alone, in step A's first family or its second family, and only when every one of that
verdict's codes is REFERENT_OUTSIDE or CONDITION_OUTSIDE (NOT_OWN_SINCERE, RETRACTION, a stale time word, an uncertain
claim and every other code still refuse). It holds only when:
  - every OUTSIDE referent is the speaker or the listener ("I", "we", "you", "your", "yours", ...) or people in general
    ("others", "people", "someone", ...);
  - every OUTSIDE condition is the setting around the clip, not words the clip says, and is no condition on the claim
    itself ("if", "unless", "assuming", "only", "until", ...).
Still refused, as the ruling says, and any word it does not name (fail closed):
  - a third-person pronoun or a demonstrative with no antecedent: "it will", "this", "these folks", "they";
  - an unnamed definite thing: "the proposal";
  - time or self-reference: "yesterday", "as we reported".
The verdict that passes is kept raw in the record (PASS_BY_RULING, the ruling's id); the seal carries a copy in which
the ruled words alone are marked inside "by owner ruling A", so step A's later readers (the second family's seal rule,
the context gate) read the pass, and nothing else in the verdict changes."""
import copy
import hashlib
import json
import re

RULING_A_WORDS = ("PBX, 11 Dec 2026 00:55 ET, on Swan Bitcoin 2ad87158 (\"I should be able to add quantum protection "
                  "to my Bitcoin without setting an expiration date on your ability to spend yours.\"): \"Yeah that "
                  "opening is ok\". As the execution owner stated it (01:05 ET): \"An OPENER that states a complete claim "
                  "or principle in its own words, whose terms a general viewer understands without an earlier clip, is "
                  "not REFERENT_OUTSIDE or CONDITION_OUTSIDE merely because the wider debate is not explained inside it. "
                  "Still refused, unchanged: a dangling pronoun or demonstrative with no antecedent (\"it will\", "
                  "\"this\", \"these folks\", \"they\"), an unnamed definite thing (\"the proposal\"), \"yesterday\"/\"as "
                  "we reported\".\"")
PASS_BY_RULING = "PASS_BY_RULING"
DECISION_A = "PASS BY OWNER RULING A (PBX, 11 Dec 2026 00:55 ET)"
CODES = frozenset({"REFERENT_OUTSIDE", "CONDITION_OUTSIDE"})

SPEAKER_LISTENER = frozenset({
    "i", "me", "my", "mine", "myself", "i'm", "i've", "i'd", "i'll",
    "we", "us", "our", "ours", "ourselves", "we're", "we've", "we'd", "we'll", "let's",
    "you", "your", "yours", "yourself", "yourselves", "you're", "you've", "you'd", "you'll"})
GENERAL = frozenset({"others", "another", "someone", "somebody", "anyone", "anybody", "everyone", "everybody",
                     "people", "nobody", "one"})
THIRD = frozenset({
    "it", "its", "itself", "it's", "they", "them", "their", "theirs", "themselves", "they're", "they've", "they'd",
    "they'll", "he", "him", "his", "himself", "he's", "he'd", "he'll", "she", "her", "hers", "herself", "she's",
    "she'd", "she'll"})
DEMONSTRATIVE = frozenset({"this", "that", "these", "those", "that's", "such"})
DEIXIS = frozenset({"yesterday", "today", "tomorrow", "tonight", "now", "here", "there", "earlier", "later",
                    "recently", "previously", "above", "below", "aforementioned", "former", "latter"})
DEIXIS_PHRASES = ("last week", "last month", "last year", "last night", "next week", "next month", "this week",
                  "this month", "this morning", "this year", "as we reported", "we reported", "as reported",
                  "as i said", "like i said", "as we said", "as mentioned", "as we discussed", "we talked about")
CONDITION_MARKERS = frozenset({"if", "unless", "assuming", "assume", "provided", "providing", "suppose", "supposing",
                               "only", "until", "once", "whenever", "lest"})
CONDITION_PHRASES = ("in case", "as long as", "so long as", "on condition")

RULING_A_ID = hashlib.sha256(json.dumps(
    [RULING_A_WORDS, sorted(SPEAKER_LISTENER), sorted(GENERAL), sorted(THIRD), sorted(DEMONSTRATIVE), sorted(DEIXIS),
     list(DEIXIS_PHRASES), sorted(CONDITION_MARKERS), list(CONDITION_PHRASES)]).encode()).hexdigest()[:12]

_TOKEN = re.compile(r"[a-z]+(?:'[a-z]+)?")


def _tokens(text):
    return _TOKEN.findall(str(text or "").lower().replace("’", "'"))


def _norm(text):
    return " ".join(_tokens(text))


def _deixis(text):
    toks, low = {t.split("'")[0] for t in _tokens(text)}, " " + _norm(text) + " "    # "yesterday's" is "yesterday"
    return bool(DEIXIS & toks) or any(f" {p} " in low for p in DEIXIS_PHRASES)


def referent_class(word):
    """One OUTSIDE referent's word -> ("ok", why) when the ruling counts it understood, or ("refused", why)."""
    raw = str(word or "").strip()
    toks = _tokens(raw)
    if not toks:
        return "refused", f"{raw!r}: no word to judge"
    if _deixis(raw):
        return "refused", f"{raw!r}: time or self-reference (\"yesterday\", \"as we reported\")"
    if toks[0] in DEMONSTRATIVE:
        return "refused", f"{raw!r}: a demonstrative with no antecedent (\"this\", \"these folks\")"
    if toks[0] == "the":                         # fail closed: any outside "the ..." (the ruling's "the proposal")
        return "refused", f"{raw!r}: a definite thing the clip does not name inside it (\"the proposal\")"
    if any(t in THIRD for t in toks):
        return "refused", f"{raw!r}: a third-person pronoun with no antecedent (\"it will\", \"they\")"
    if all(t in SPEAKER_LISTENER for t in toks):
        return "ok", f"{raw!r}: the speaker or the listener"
    if all(t in GENERAL for t in toks):
        return "ok", f"{raw!r}: people in general"
    return "refused", f"{raw!r}: not a word the ruling names as understood without an earlier clip"


def condition_class(text, clip_text):
    """One OUTSIDE condition -> ("ok", why) when it is the setting around the clip, or ("refused", why)."""
    raw = str(text or "").strip()
    n = _norm(raw)
    if not n:
        return "refused", "a condition with no words"
    if n in _norm(clip_text):
        return "refused", f"{raw[:80]!r}: the clip says it, so it is no outside setting"
    toks = set(_tokens(raw))
    if toks & CONDITION_MARKERS or any(f" {p} " in f" {n} " for p in CONDITION_PHRASES):
        return "refused", f"{raw[:80]!r}: a condition on the claim itself"
    if _deixis(raw):
        return "refused", f"{raw[:80]!r}: time or self-reference"
    return "ok", f"{raw[:80]!r}: the setting around the clip, not stated in it"


def opener_by_ruling_a(m, verdict):
    """THE OWNER'S RULING A for the OPENER judged alone (the caller asks it only there) -> (why, ruled copy of the
    verdict) when it passes by the ruling, else None. Never for a verdict with any code beside REFERENT_OUTSIDE and
    CONDITION_OUTSIDE, or with none (that is a plain pass)."""
    import context_integrity as CI
    if not isinstance(verdict, dict):
        return None
    codes = CI.a_failures(verdict)
    if not codes or set(codes) - CODES:
        return None
    refs, conds = verdict.get("referents"), verdict.get("conditions")
    if not isinstance(refs, list) or not isinstance(conds, list):
        return None
    ruled, notes = copy.deepcopy(verdict), []
    for r_raw, r in zip(refs, ruled["referents"]):
        if not isinstance(r_raw, dict):
            return None
        if CI.referent_outside(r_raw):
            kind, why = referent_class(r_raw.get("word"))
            if kind != "ok":
                return None
            r.update(inside=True, owner_ruling=RULING_A_ID)
            notes.append(why)
    text = (m or {}).get("text") or ""
    for c_raw, c in zip(conds, ruled["conditions"]):
        if not isinstance(c_raw, dict):
            return None
        if c_raw.get("inside") is not True:
            kind, why = condition_class(c_raw.get("text"), text)
            if kind != "ok":
                return None
            c.update(inside=True, owner_ruling=RULING_A_ID)
            notes.append(why)
    if CI.a_failures(ruled):                     # nothing else may refuse it: the ruling covers these two codes only
        return None
    why = (f"{DECISION_A}, ruling {RULING_A_ID}: the opener judged alone was refused only for {sorted(codes)}; "
           f"{'; '.join(notes)}: its own complete claim in its own words")
    ruled["owner_ruling_a"] = {"ruling": RULING_A_ID, "raw_codes": sorted(codes), "why": why}
    return why, ruled
