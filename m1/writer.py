#!/usr/bin/env python3
"""OUR OWN WORDS (the execution owner's order of 11 Dec 2026 12:55 ET, R3, and its amendment 1 of 13:00 ET: "the owner
WANTS a brief closing voice line; shipping without one stays the last resort, not the default. Make the writer land
one"). For ONE line-up, before its seal; the checks themselves are unchanged.
- THE WRITER (one model call a round; role angle_write on the editor's chain, m1/editor.EDITOR_CHAIN): a title, a second
  title, a caption and AT LEAST MIN_CANDIDATES closing-line candidates: ONE sentence of 8 to 16 words doing what a host
  does in one breath (why it matters to a holder, or what to watch next), only from what the clips state, no new fact;
  shown the value check's own refusals of builds 208-211 as what not to write (NEGATIVES: a line that restates a clip
  adds no value).
- THE VALUE CHECK, unchanged (package.takeaway_value: the seal's own call, a judge off the writer's vendor and family) on
  every candidate inside the word band; when none passes, ONE rewrite round: the writer is shown each candidate with
  the value check's reason and writes at least MIN_CANDIDATES new ones, judged the same way.
- THE MANIFEST'S LINES: the passing candidates first, at most the seal's CLOSING_TRIES (3), then the best refused ones
  to fill; the seal judges each again, unchanged (value, fidelity, context, coherence), and only when none passes does
  it seal WITHOUT a closing line, flagged (ruling 162 (2)): the last resort.
- THE TITLE'S FALLBACKS (title_tries, which the seal walks): the written title, the writer's second title, then a title
  built ONLY from the opener's own words (opener_title: its first complete clause, trimmed to the title length; from_words
  refuses any title holding a word the opener does not say, in its order), then the story's own headline. Each must
  pass the same gates.
  python3 -B m1/writer.py --segs SEGS.json --headline TEXT --out OUT.json     (SEGS: [{channel_name, channel_id, text}])"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
MIN_CANDIDATES = 5                  # amendment 1 (b): at least five a round
ROUNDS = 2                          # the first round, then ONE rewrite round shown the value check's reasons
LINE_WORDS = (8, 16)                # amendment 1 (a): "in 8 to 16 words"
TITLE_WORDS, TITLE_CHARS = 8, 60    # house_style.TITLE_MAX_WORDS; the editor's 60 characters
CLOSING_TRIES = 3                   # seal_manifest.CLOSING_TRIES: the most lines a manifest carries
MAX_TOKENS, DEADLINE_S = 4000, 300
SEEDS = (7, 11)                     # one a round
CHEAP_FIRST_BELOW_USD = 0.75        # under this day's room the writer asks gemini-2.5-pro first: the ceiling reserves a
#   call's upper bound before it is sent, about $0.09 for gemini-2.5-pro (its 8000-token floor at $10/M) against about
#   $0.52 for gpt-6.1-sol (4000 tokens at $120/M), which a room near the $0.40 floor (the execution owner, 14:30 ET)
#   would refuse; a refused reservation ends the call, it never falls down the chain


def chain_for(room):
    """The writer's chain for the day's room (None: unknown, the editor's own order)."""
    from m1 import editor as ED
    chain = list(ED.EDITOR_CHAIN)
    return chain if room is None or room >= CHEAP_FIRST_BELOW_USD else chain[::-1]
NEGATIVES = (                       # the value check's own refusals (xai:grok-4.20-0309-reasoning), builds 208-211
    ("Bitcoin developers expect to publish a post-quantum proposal in about a month, and using the new signature "
     "scheme is optional.",
     "The provided line is a concise summary of details already covered in clips 2 and 3 without introducing any new "
     "information."),
    ("Bitcoin developers are building quantum protection as an option, so holders storing coins for a decade can "
     "leave them untouched.",
     "The line summarizes and rephrases points on optional quantum upgrades and decade-long storage already covered "
     "across the three clips."),
    ("The quantum fix Bitcoin developers are building is an option for each holder, not an order to upgrade.",
     "The line summarizes the optional nature of the post-quantum upgrade already covered in the provided clips "
     "without adding novel information."))

WRITE = """You write the few words a host adds to a short Bitcoin news video. The clips below play first, back to back,
alone and in full, in this order; then the host speaks ONE closing line; then a sign-off credits the channels.
{note}
{clips}
THE STORY: "{headline}"

Write:
1. "closing": {n} DIFFERENT candidate closing lines. Each is ONE sentence of {lo} to {hi} words that does what a host does
   in one breath: say why this matters to someone who holds bitcoin, or what to watch next. Use ONLY what the clips
   state: no fact, number, name, date or prediction the clips do not say. NEVER restate, summarise, rephrase or cheer
   the clips: the line must add the one thing a viewer would miss if it were cut. No channel or speaker names, no
   question, no "this video".
2. "title": at most {tw} words and {tc} characters, plain, about what the clips say; never open with a possessive.
3. "title_alt": a second, different title under the same rules.
4. "caption": one sentence of at most 24 words for the post, only from what the clips state.

WHAT NOT TO WRITE: closing lines a value judge refused in our earlier videos, each with its reason. A line that restates
or summarises a clip adds no value, however well it is put:
{negatives}
{retry}
Return ONLY this JSON object: {{"closing": ["...", "..."], "title": "...", "title_alt": "...", "caption": "..."}}"""

RETRY = """
YOUR FIRST CANDIDATES WERE ALL REFUSED by the same judge. Each with the judge's reason:
{refused}
Write {n} NEW closing lines that fix exactly what the judge says: none may restate what a clip says."""

FILLERS = {"so", "well", "and", "but", "now", "look", "like", "um", "uh", "yeah", "okay", "ok", "right", "i", "mean"}
DANGLING = {"a", "an", "the", "to", "of", "and", "or", "but", "for", "with", "on", "in", "at", "by", "my", "your",
            "our", "their", "his", "her", "its", "that", "which", "who", "is", "are", "was", "be", "as", "from", "than",
            "if", "so", "not", "no", "this", "these", "those", "into", "about"}


def _tokens(text):
    return [w for w in re.findall(r"[a-z0-9][a-z0-9'\-]*", str(text or "").lower())]


def from_words(title, text):
    """R3's guard: True only when every word of the title is a word of the opener's text, in the opener's order (no
    word, and so no claim, added)."""
    it = iter(_tokens(text))
    return bool(_tokens(title)) and all(any(w == s for s in it) for w in _tokens(title))


def opener_title(text, max_words=TITLE_WORDS, max_chars=TITLE_CHARS):
    """A title built ONLY from the opener's own words: its first complete clause (the first sentence up to its first
    comma, semicolon, colon or dash), leading fillers dropped, trimmed to the title length, no dangling function word
    at its end. -> the title, or None when nothing is left or the guard (from_words) refuses it."""
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    words = []
    for sentence in re.split(r"(?<=[.!?])\s+", t):      # the first clause holding three words beyond its fillers
        for clause in re.split(r"\s*[,;:—–]\s*|\s+-\s+", sentence):
            ws, lead = clause.split(), 0
            while lead < len(ws) and re.sub(r"\W", "", ws[lead]).lower() in FILLERS - {"i"}:
                lead += 1
            if len(ws) - lead >= 3:
                words = ws[lead:]
                break
        if words:
            break
    words = words[:max_words]
    while words and len(" ".join(words)) > max_chars:
        words.pop()
    while words and re.sub(r"\W", "", words[-1]).lower() in DANGLING:
        words.pop()
    out = " ".join(words).strip(" ,.;:-—–'\"")
    if not out:
        return None
    out = out[0].upper() + out[1:]
    return out if from_words(out, text) else None


def title_tries(man, segs):
    """The titles the seal walks (R3): the manifest's, the writer's second ("title_alternates"), the opener's own
    words, the story's headline; each once (case and spacing ignored) -> [{"text", "source"}]."""
    out, seen = [], set()

    def add(text, source):
        k = re.sub(r"\s+", " ", str(text or "")).strip()
        if k and k.lower() not in seen:
            seen.add(k.lower())
            out.append({"text": k, "source": source})
    add(man.get("title"), "the manifest's title")
    for t in man.get("title_alternates") or []:
        add(t, "the writer's other title")
    if segs:
        add(opener_title(segs[0].get("text")), "the opener's own words: its first complete clause")
    add(((man.get("story") or {}).get("headline")), "the story's own headline")
    return out


def in_band(line):
    n = len(str(line or "").split())
    return LINE_WORDS[0] <= n <= LINE_WORDS[1]


def clips_block(segs, ctx):
    """The clips as the value check shows them (package.takeaway_value's own lines)."""
    import package as PK
    from story_semantics import quote_data
    q = lambda t, n: quote_data(t, n).replace('"', "'")  # noqa: E731
    return "\n".join(f'CLIP {i + 1} (on {q(PK._name(m, ctx), 80)}): "{q(m["text"], 900)}"' for i, m in enumerate(segs))


def parse(text):
    t = str(text or "").strip()
    a, z = t.find("{"), t.rfind("}")
    if a < 0 or z <= a:
        raise ValueError("no JSON object in the answer")
    got = json.loads(t[a:z + 1])
    if not isinstance(got, dict) or not isinstance(got.get("closing"), list):
        raise ValueError("no closing list in the answer")
    return {"closing": [str(x).strip() for x in got["closing"] if str(x).strip()],
            "title": str(got.get("title") or "").strip(), "title_alt": str(got.get("title_alt") or "").strip(),
            "caption": str(got.get("caption") or "").strip()}


RULED_WORDS = {   # a ruling's condition on OUR words when its clip plays: the cut's first 8 hex -> (words never in our
    "63d4eb7f": (("official",), "the proposal is Bitcoin developers' (never call it official)"),   # voice, the note)
}   #   the execution owner's narrow ruling on Simply Bitcoin 63d4eb7f (11 Dec 2026 06:55 ET, owner_rulings.RULING_63D4)


def ruled(cuts):
    """The rulings' conditions for the clips that play -> (forbidden words, notes for the writer)."""
    words, notes = set(), []
    for c in cuts or []:
        got = RULED_WORDS.get(str(c or "")[:8])
        if got:
            words |= set(got[0])
            notes.append(got[1])
    return words, notes


def says_any(text, words):
    return bool(words) and bool(set(_tokens(text)) & set(words))


def land(router, segs, ctx, headline, say=print, chain=None, call=None, judge=None, forbid=(), notes=()):
    """The rounds -> {"rounds": [...every candidate and its verdict...], "closing": [<= CLOSING_TRIES], "landed": bool,
    "title", "title_alt", "caption", "editor": {by, vendor, family}}. call(prompt, seed) -> (text, backend) and
    judge(line, vendor, family) -> the value record replace the model calls in tests."""
    import package as PK
    from select_by_id import UNTRUSTED
    from m1 import editor as ED
    chain = list(chain or ED.EDITOR_CHAIN)
    note = UNTRUSTED.replace("<sentences>", "the quotes")
    negatives = "\n".join(f'- "{ln}" REFUSED: {why}' for ln, why in NEGATIVES)
    clips = clips_block(segs, ctx)
    rule = ("\nA RULING ON OUR WORDS FOR THESE CLIPS: " + "; ".join(notes) + ".") if notes else ""

    def ask(prompt, seed):
        if call is not None:
            return call(prompt, seed)
        r = router.call(ED.ROLE, prompt, max_tokens=MAX_TOKENS, seed=seed, deadline_s=DEADLINE_S, kind=ED.KIND,
                        _names=chain)
        return r.text, r.backend
    rec = {"rounds": [], "closing": [], "landed": False, "title": None, "title_alt": None, "caption": None,
           "editor": None}
    refused = []
    for rnd in range(ROUNDS):
        retry = "" if rnd == 0 else RETRY.format(refused="\n".join(f'- "{ln}": {why}' for ln, why in refused),
                                                 n=MIN_CANDIDATES)
        prompt = WRITE.format(note=note, clips=clips, headline=str(headline or "").replace('"', "'"), n=MIN_CANDIDATES,
                              lo=LINE_WORDS[0], hi=LINE_WORDS[1], tw=TITLE_WORDS, tc=TITLE_CHARS, negatives=negatives,
                              retry=retry + rule)
        t0 = time.time()
        try:
            text, backend = ask(prompt, SEEDS[rnd])
            got = parse(text)
        except Exception as e:                       # noqa: BLE001  no answer: this round wrote nothing
            rec["rounds"].append({"round": rnd + 1, "error": f"{type(e).__name__}: {str(e)[:300]}",
                                  "seconds": round(time.time() - t0, 1)})
            say(f"  the writer, round {rnd + 1}: no usable answer ({type(e).__name__})")
            if rnd == 0:
                break
            continue
        if rec["editor"] is None:
            who = dict(ED.EDITORS.get(backend) or {"vendor": str(backend).split(":")[0], "family": str(backend)})
            rec["editor"] = {"by": f"{backend}, our own words' writer: m1/writer.py (R3, the execution owner's "
                                   f"amendment 1 of 11 Dec 2026 13:00 ET)", "vendor": who["vendor"],
                             "family": who["family"]}
            rec.update(title=got["title"] if got["title"] and not says_any(got["title"], forbid) else None,
                       title_alt=got["title_alt"] if got["title_alt"] and not says_any(got["title_alt"], forbid) else None,
                       caption=got["caption"] if got["caption"] and not says_any(got["caption"], forbid) else None)
        cands = []
        for ln in list(dict.fromkeys(got["closing"]))[:max(MIN_CANDIDATES, 8)]:
            if not in_band(ln):
                cands.append({"line": ln, "value": None, "why": f"{len(ln.split())} words, outside {LINE_WORDS}"})
                continue
            if says_any(ln, forbid):
                cands.append({"line": ln, "value": None, "why": f"a ruling's condition: never {sorted(forbid)} in "
                                                                 f"our voice"})
                continue
            v = judge(ln, rec["editor"]["vendor"], rec["editor"]["family"]) if judge else \
                PK.takeaway_value(router, segs, ctx, ln, rec["editor"]["vendor"], rec["editor"]["family"])
            cands.append({"line": ln, "value": {k: v.get(k) for k in ("ok", "measured", "adds", "no_restate", "missed",
                                                                         "short", "why", "backend")}})
        rec["rounds"].append({"round": rnd + 1, "backend": backend, "seconds": round(time.time() - t0, 1),
                              "candidates": cands})
        ok = [c["line"] for c in cands if (c.get("value") or {}).get("ok")]
        say(f"  the writer, round {rnd + 1} ({backend}): {len(cands)} candidates, {len(ok)} passed the value check")
        if ok:
            rec["closing"] = ok[:CLOSING_TRIES]
            rec["landed"] = True
            break
        refused += [(c["line"], (c.get("value") or {}).get("why") or c.get("why")) for c in cands]
    if not rec["closing"]:                             # the seal judges them again and, none passing, seals flagged
        tried = [c for r in rec["rounds"] for c in r.get("candidates") or [] if c.get("value")]
        score = lambda c: sum((c["value"] or {}).get(k) == "yes" for k in ("adds", "no_restate", "missed"))  # noqa
        rec["closing"] = [c["line"] for c in sorted(tried, key=score, reverse=True)][:CLOSING_TRIES]
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--segs", required=True)
    ap.add_argument("--headline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--deadline-at", type=float, default=None)
    ap.add_argument("--cuts", default="", help="the playing cuts' ids, comma-separated (a ruling's conditions on our "
                    "words: RULED_WORDS)")
    a = ap.parse_args(argv)
    sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                    os.path.join(REPO, "tests", "package", "lean")]
    import eligibility as E
    import proof_ledger as PLD
    import proof_saved_runs as PS
    with open(a.segs) as f:
        segs = json.load(f)
    if a.deadline_at is not None:
        PLD.arm_deadline(a.deadline_at)
    router = PLD.build_router("heimdall_first", None, None)
    ctx = E.Context(datetime.now(timezone.utc), PS.REG, ledger=PS.ledger_entries())
    forbid, notes = ruled([x for x in a.cuts.split(",") if x])
    try:
        import spend_ceiling as SC
        room = float(SC.peek()["room"]) if os.environ.get("PP_SPEND_CEILING") == "1" else None
    except Exception:                                   # noqa: BLE001  no ledger read: the editor's own order
        room = None
    chain = chain_for(room)
    rec = land(router, segs, ctx, a.headline, chain=chain, forbid=forbid, notes=notes)
    rec["chain"] = {"room": room, "order": chain}
    rec.update(segs=[{k: m.get(k) for k in ("channel_name", "text")} for m in segs], headline=a.headline,
               at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    with open(a.out, "w") as f:
        json.dump(rec, f, indent=1, ensure_ascii=False)
    print(f"WRITER: {'LANDED' if rec['landed'] else 'NO LINE PASSED the value check'}: {rec['closing']}; title "
          f"{rec['title']!r}; {a.out}")
    return 0 if rec["editor"] else 3


if __name__ == "__main__":
    sys.exit(main())
