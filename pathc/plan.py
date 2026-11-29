"""pathc/plan.py: from the director's word ranges to cut points. Software, never the model, decides where a cut is.

A clip reference is {"source_id", "w0", "w1"}: a source (a window record's source_key) and an inclusive word-index
range of its tokens. resolve() snaps it to WHOLE SENTENCES (eligibility.split_sentences, sentence_law.is_terminal):
- a start or end at most SNAP_WORDS words from a sentence edge is moved onto it, and the move is recorded;
- anything farther is MID_SENTENCE: the clip is refused (an alternate takes its slot), never covered by a voice-over;
- a clip may not start in the window's first sentence unless the window starts the media (the sentence may begin
  before the window), and may not end in the window's last sentence unless it ends on a terminal mark.
Timing: start = the first word's start; out = the next word's start - 60 ms (law 14c's first term; the renderer
measures the decay term on the audio), or the last word's end + 150 ms with no next word. Unknown sources, ranges
outside the source, and timestamps that are missing or not finite are refusals, never a guess."""
import math

import eligibility as E
import sentence_law

SNAP_WORDS = 3
OUT_BEFORE_NEXT_S = 0.060
TAIL_S = 0.150


class Refused(Exception):
    def __init__(self, code, why):
        super().__init__(f"{code}: {why}")
        self.code, self.why = code, why


def _t(tok, k):
    v = tok.get(k)
    return float(v) if type(v) in (int, float) and math.isfinite(v) else None


def sentence_of(sents, w):
    for k, (a, b) in enumerate(sents):
        if a <= w <= b:
            return k
    return None


def snap(src, w0, w1):
    """-> (w0, w1, k0, k1, moves) on whole sentences, or Refused."""
    sents = src.sentences
    n = len(src.tokens)
    if not (isinstance(w0, int) and isinstance(w1, int)) or isinstance(w0, bool) or isinstance(w1, bool):
        raise Refused("MALFORMED", f"word indexes must be integers, got {w0!r}-{w1!r}")
    if not (0 <= w0 <= w1 < n):
        raise Refused("OUT_OF_SOURCE", f"words {w0}-{w1} are outside this source's {n} words")
    moves = []
    k0, k1 = sentence_of(sents, w0), sentence_of(sents, w1)
    a0, b0 = sents[k0]
    if w0 != a0:
        if w0 - a0 <= SNAP_WORDS:
            moves.append(f"start moved back {w0 - a0} word(s) to the sentence start (word {a0})")
            w0 = a0
        elif k0 + 1 < len(sents) and sents[k0 + 1][0] - w0 <= SNAP_WORDS and sents[k0 + 1][0] <= w1:
            moves.append(f"start moved on {sents[k0 + 1][0] - w0} word(s) to the next sentence start")
            k0 += 1
            w0 = sents[k0][0]
        else:
            raise Refused("MID_SENTENCE", f"starts {w0 - a0} words into sentence {k0}")
    a1, b1 = sents[k1]
    if w1 != b1:
        if b1 - w1 <= SNAP_WORDS:
            moves.append(f"end moved on {b1 - w1} word(s) to the sentence end (word {b1})")
            w1 = b1
        elif k1 > k0 and w1 - sents[k1 - 1][1] <= SNAP_WORDS:
            moves.append(f"end moved back {w1 - sents[k1 - 1][1]} word(s) to the previous sentence end")
            k1 -= 1
            w1 = sents[k1][1]
        else:
            raise Refused("MID_SENTENCE", f"ends {b1 - w1} words before the end of sentence {k1}")
    if k0 == 0 and not src.file_head:
        raise Refused("WINDOW_EDGE", "starts in the window's first sentence, which may begin before the window")
    if not sentence_law.is_terminal(src.tokens[w1].get("word")):
        raise Refused("UNFINISHED", f"ends on {src.tokens[w1].get('word')!r}, not a sentence end")
    return w0, w1, k0, k1, moves


def resolve(ref, sources, catalog):
    """A clip reference -> the resolved clip, or Refused. catalog: {source_id: {channel_id, channel, video_id,
    published_at}} (what the director was shown)."""
    if not isinstance(ref, dict) or set(ref) - {"source_id", "w0", "w1"} or \
            not {"source_id", "w0", "w1"} <= set(ref):
        raise Refused("MALFORMED", f"a clip is exactly source_id, w0, w1: {ref!r}"[:200])
    sid = ref["source_id"]
    if sid not in sources or sid not in catalog:
        raise Refused("UNKNOWN_SOURCE", f"{sid!r} is not one of the sources shown")
    src = sources[sid]
    w0, w1, k0, k1, moves = snap(src, ref["w0"], ref["w1"])
    toks = src.tokens
    start, end = _t(toks[w0], "start"), _t(toks[w1], "end")
    nxt = _t(toks[w1 + 1], "start") if w1 + 1 < len(toks) else None
    if start is None or end is None or end <= start:
        raise Refused("NO_TIMING", f"words {w0}-{w1} have no finite timestamps")
    out = (nxt - OUT_BEFORE_NEXT_S) if nxt is not None and nxt - OUT_BEFORE_NEXT_S > end else end + TAIL_S
    meta = catalog[sid]
    return {"source_id": sid, "video_id": meta["video_id"], "channel_id": meta["channel_id"],
            "channel": meta["channel"], "published_at": meta["published_at"], "w0": w0, "w1": w1, "k0": k0, "k1": k1,
            "start": round(start, 3), "end": round(end, 3), "out": round(out, 3), "next_start": nxt,
            "duration": round(out - start, 3), "text": E.spoken(toks[w0:w1 + 1]),
            "first_word": toks[w0].get("word"), "last_word": toks[w1].get("word"), "snapped": moves,
            "asked": {"w0": ref["w0"], "w1": ref["w1"]}}


def same_span(a, b, tol=0.05):
    return a["video_id"] == b["video_id"] and abs(a["start"] - b["start"]) <= tol and abs(a["end"] - b["end"]) <= tol


def overlaps(a, b):
    return a["video_id"] == b["video_id"] and a["start"] < b["end"] and b["start"] < a["end"]
