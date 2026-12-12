"""pipeline/prefilter.py — deterministic free pre-filters. No model calls, no network.

These are MEASUREMENTS written beside the paid verdicts in the shadow
decisions, not gates: nothing in m1/ or the seal imports them in this build.

B1: out_edge_timing — sentence boundary from word timings
B2: crop_face — SCRFD face box coverage in 9:16 crop
B3: crop_text — OCR text boxes vs crop rect
B4: closing_lexical — number/name/negation check
"""
import re
import string


# --- B1: out_edge_timing ---

# Sentence-final punctuation
SENTENCE_ENDERS = frozenset(".!?")

# Conjunctions and pronouns that signal the next sentence needs context
CONJUNCTIONS = frozenset({
    "and", "but", "so", "or", "yet", "for", "nor", "because", "although",
    "though", "while", "whereas", "since", "unless", "until", "if",
})
PRONOUNS = frozenset({
    "it", "they", "he", "she", "we", "this", "that", "these", "those",
    "its", "their", "his", "her", "our", "them",
})

# Pause threshold from sentence_law.py (DEC-10 calibration): PAUSE_MIN_S = 0.000
# HEAD_LEAD_MIN_S = 0.080 is the only nonzero one; we use 0.080 as the
# "measured pause threshold used by renderer sentence_law"
PAUSE_THRESHOLD_S = 0.080


def out_edge_timing(words, out_point_s):
    """B1: From aligned word timings, does the last word before the out point
    end its sentence?

    Args:
        words: list of dicts with keys: word (str), start (float s), end (float s)
        out_point_s: float, the out point in seconds

    Returns dict with:
        ends_sentence: bool
        next_opens_on: "conjunction" | "pronoun" | "other" | "none"
        needs_model: bool (ends_sentence and next is conjunction/pronoun)
    """
    if not words:
        return {"ends_sentence": False, "next_opens_on": "none", "needs_model": False}

    # Find last word before the out point
    before = [w for w in words if w.get("end", 0) <= out_point_s + 0.01]
    after = [w for w in words if w.get("start", 0) >= out_point_s - 0.01
             and w not in before]

    if not before:
        return {"ends_sentence": False, "next_opens_on": "none", "needs_model": False}

    last_word = before[-1]
    text = last_word.get("word", "").rstrip()

    # Check sentence-final punctuation
    ends_sentence = bool(text and text[-1] in SENTENCE_ENDERS)

    # If not by punctuation, check for a pause gap
    if not ends_sentence and after:
        gap = after[0].get("start", 0) - last_word.get("end", 0)
        if gap >= PAUSE_THRESHOLD_S:
            ends_sentence = True

    # Check what the next sentence opens on
    next_opens_on = "none"
    if after:
        first_next = after[0].get("word", "").lower().strip(string.punctuation)
        if first_next in CONJUNCTIONS:
            next_opens_on = "conjunction"
        elif first_next in PRONOUNS:
            next_opens_on = "pronoun"
        else:
            next_opens_on = "other"

    needs_model = ends_sentence and next_opens_on in ("conjunction", "pronoun")

    return {
        "ends_sentence": ends_sentence,
        "next_opens_on": next_opens_on,
        "needs_model": needs_model,
    }


# --- B2: crop_face ---

def _box_area(box):
    """Area of a box dict {x, y, w, h} or (x, y, w, h)."""
    if isinstance(box, dict):
        return max(0, box.get("w", 0)) * max(0, box.get("h", 0))
    return max(0, box[2]) * max(0, box[3])


def _intersect_area(box1, box2):
    """Intersection area of two boxes (x, y, w, h dicts or tuples)."""
    def _unpack(b):
        if isinstance(b, dict):
            return b.get("x", 0), b.get("y", 0), b.get("w", 0), b.get("h", 0)
        return b[0], b[1], b[2], b[3]

    x1, y1, w1, h1 = _unpack(box1)
    x2, y2, w2, h2 = _unpack(box2)

    left = max(x1, x2)
    top = max(y1, y2)
    right = min(x1 + w1, x2 + w2)
    bottom = min(y1 + h1, y2 + h2)

    if right <= left or bottom <= top:
        return 0
    return (right - left) * (bottom - top)


def crop_face(shot_boxes, crop_rect):
    """B2: Fraction of each face box inside the 9:16 crop rect.

    Args:
        shot_boxes: list of face box dicts [{x, y, w, h}, ...]
        crop_rect: dict {x, y, w, h} — the 9:16 crop the renderer applies

    Returns dict with:
        per_shot: list of coverage floats per face box
        min_coverage: float
        flag_low: bool (True if any coverage < 0.9)
    """
    if not shot_boxes:
        return {"per_shot": [], "min_coverage": 1.0, "flag_low": False}

    coverages = []
    for fb in shot_boxes:
        area = _box_area(fb)
        if area <= 0:
            coverages.append(0.0)
            continue
        inter = _intersect_area(fb, crop_rect)
        coverages.append(inter / area)

    min_cov = min(coverages) if coverages else 1.0
    return {
        "per_shot": [round(c, 4) for c in coverages],
        "min_coverage": round(min_cov, 4),
        "flag_low": min_cov < 0.9,
    }


# --- B3: crop_text ---

def crop_text(text_boxes, crop_rect):
    """B3: Text boxes intersected with the crop rect.

    Args:
        text_boxes: list of dicts [{x, y, w, h, text: str}, ...]
            These come from OCR on contact-sheet frames.
        crop_rect: dict {x, y, w, h}

    Returns dict with:
        boxes_cut: list of text boxes partially or fully outside crop
        any_cut: bool
    """
    if not text_boxes:
        return {"boxes_cut": [], "any_cut": False}

    boxes_cut = []
    for tb in text_boxes:
        area = _box_area(tb)
        if area <= 0:
            continue
        inter = _intersect_area(tb, crop_rect)
        coverage = inter / area
        if coverage < 0.99:  # Not fully inside the crop
            boxes_cut.append({
                "x": tb.get("x", 0), "y": tb.get("y", 0),
                "w": tb.get("w", 0), "h": tb.get("h", 0),
                "text": tb.get("text", ""),
                "coverage": round(coverage, 4),
            })

    return {"boxes_cut": boxes_cut, "any_cut": bool(boxes_cut)}


# --- B4: closing_lexical ---

# Patterns for numbers, proper names, and negation tokens
_NUMBER_RE = re.compile(r'\b\d[\d,.]*\b')
_NEGATION_TOKENS = frozenset({
    "not", "no", "never", "neither", "nor", "nobody", "nothing", "nowhere",
    "none", "n't", "cannot", "can't", "won't", "wouldn't", "shouldn't",
    "couldn't", "doesn't", "didn't", "isn't", "aren't", "wasn't", "weren't",
    "don't", "hasn't", "haven't", "hadn't",
})


def _extract_numbers(text):
    """Extract all number strings from text."""
    return set(_NUMBER_RE.findall(text))


def _extract_proper_names(text):
    """Extract capitalized words that look like proper names.
    Simple heuristic: words starting with uppercase that are not common
    articles/conjunctions/prepositions. Sentence-initial words are
    included if they look like names (not in the common set)."""
    common = {"The", "A", "An", "And", "But", "Or", "So", "If", "In", "On",
              "At", "To", "For", "Of", "By", "Is", "It", "As", "Be",
              "This", "That", "With", "From", "Are", "Was", "Were", "Has",
              "Have", "Had", "Do", "Does", "Did", "Will", "Would", "Could",
              "Should", "May", "Might", "Can", "Shall", "When", "Where",
              "While", "Because", "Since", "Until", "After", "Before",
              "Every", "Each", "All", "No", "Not", "Just", "Now", "Then",
              "Here", "There", "How", "What", "Why", "Who", "Which"}
    words = text.split()
    names = set()
    for i, w in enumerate(words):
        clean = w.strip(string.punctuation)
        if not clean:
            continue
        if clean[0].isupper() and clean not in common:
            names.add(clean)
    return names


def _extract_negations(text):
    """Extract negation tokens from text."""
    words = text.lower().split()
    found = set()
    for w in words:
        clean = w.strip(string.punctuation)
        if clean in _NEGATION_TOKENS:
            found.add(clean)
        # Check for contractions
        if "n't" in w:
            found.add("n't")
    return found


def closing_lexical(line, clip_words):
    """B4: Every number, proper name and negation token in the closing line
    must appear in the clips' words.

    Args:
        line: str, the closing line text
        clip_words: str, concatenated words from all clips

    Returns dict with:
        missing: list of tokens missing from clips
        note: str (always notes that modality passes this check)

    Note: Modality ("could" vs "will") passes this check; the semantic
    fidelity check stays.
    """
    missing = []

    # Numbers in the line must appear in clips
    line_nums = _extract_numbers(line)
    clip_nums = _extract_numbers(clip_words)
    for n in line_nums:
        if n not in clip_nums:
            missing.append(f"number:{n}")

    # Proper names in the line must appear in clips
    line_names = _extract_proper_names(line)
    clip_lower = clip_words.lower()
    for name in line_names:
        if name.lower() not in clip_lower:
            missing.append(f"name:{name}")

    # Negation tokens in the line must appear in clips
    line_negs = _extract_negations(line)
    clip_negs = _extract_negations(clip_words)
    for neg in line_negs:
        if neg not in clip_negs:
            missing.append(f"negation:{neg}")

    return {
        "missing": missing,
        "note": "modality (could/will/may/might) passes this lexical check; "
                "the semantic fidelity check stays",
    }
