"""Tests for pipeline/prefilter.py (B1-B4)."""
import os
import sys

import pytest

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from pipeline.prefilter import (
    out_edge_timing, crop_face, crop_text, closing_lexical,
)


class TestOutEdgeTiming:
    """B1: sentence boundary from word timings."""

    def test_ends_on_period(self):
        words = [
            {"word": "Bitcoin", "start": 0.0, "end": 0.5},
            {"word": "is", "start": 0.6, "end": 0.8},
            {"word": "strong.", "start": 0.9, "end": 1.3},
        ]
        r = out_edge_timing(words, 1.4)
        assert r["ends_sentence"] is True
        assert r["next_opens_on"] == "none"
        assert r["needs_model"] is False

    def test_mid_sentence(self):
        words = [
            {"word": "Bitcoin", "start": 0.0, "end": 0.5},
            {"word": "is", "start": 0.6, "end": 0.8},
            {"word": "a", "start": 0.9, "end": 1.0},
        ]
        r = out_edge_timing(words, 1.1)
        assert r["ends_sentence"] is False

    def test_next_conjunction(self):
        words = [
            {"word": "done.", "start": 0.0, "end": 0.5},
            {"word": "But", "start": 0.6, "end": 0.8},
            {"word": "wait", "start": 0.9, "end": 1.1},
        ]
        r = out_edge_timing(words, 0.55)
        assert r["ends_sentence"] is True
        assert r["next_opens_on"] == "conjunction"
        assert r["needs_model"] is True

    def test_next_pronoun(self):
        words = [
            {"word": "ready.", "start": 0.0, "end": 0.5},
            {"word": "It", "start": 0.6, "end": 0.8},
            {"word": "works", "start": 0.9, "end": 1.1},
        ]
        r = out_edge_timing(words, 0.55)
        assert r["ends_sentence"] is True
        assert r["next_opens_on"] == "pronoun"
        assert r["needs_model"] is True

    def test_next_other(self):
        words = [
            {"word": "ready.", "start": 0.0, "end": 0.5},
            {"word": "Bitcoin", "start": 0.6, "end": 0.8},
        ]
        r = out_edge_timing(words, 0.55)
        assert r["ends_sentence"] is True
        assert r["next_opens_on"] == "other"
        assert r["needs_model"] is False

    def test_empty_words(self):
        r = out_edge_timing([], 1.0)
        assert r["ends_sentence"] is False
        assert r["next_opens_on"] == "none"
        assert r["needs_model"] is False

    def test_pause_gap_as_sentence_end(self):
        """A pause >= PAUSE_THRESHOLD_S (0.080) counts as sentence end."""
        words = [
            {"word": "right", "start": 0.0, "end": 0.5},
            {"word": "Bitcoin", "start": 0.6, "end": 0.9},
        ]
        r = out_edge_timing(words, 0.55)
        assert r["ends_sentence"] is True  # 0.1s gap >= 0.080


class TestCropFace:
    """B2: SCRFD face box coverage in 9:16 crop."""

    def test_full_coverage(self):
        boxes = [{"x": 100, "y": 100, "w": 200, "h": 300}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_face(boxes, crop)
        assert r["min_coverage"] == 1.0
        assert r["flag_low"] is False

    def test_partial_coverage(self):
        boxes = [{"x": 400, "y": 100, "w": 200, "h": 300}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        # face is at 400-600, crop ends at 500 -> 100/200 = 0.5 of width
        r = crop_face(boxes, crop)
        assert r["min_coverage"] < 0.9
        assert r["flag_low"] is True

    def test_no_coverage(self):
        boxes = [{"x": 600, "y": 100, "w": 200, "h": 300}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_face(boxes, crop)
        assert r["min_coverage"] == 0.0
        assert r["flag_low"] is True

    def test_multiple_faces_min(self):
        boxes = [
            {"x": 100, "y": 100, "w": 200, "h": 300},  # fully inside
            {"x": 400, "y": 100, "w": 200, "h": 300},  # partially outside
        ]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_face(boxes, crop)
        assert len(r["per_shot"]) == 2
        assert r["per_shot"][0] == 1.0
        assert r["per_shot"][1] < 1.0
        assert r["flag_low"] is True

    def test_empty_boxes(self):
        r = crop_face([], {"x": 0, "y": 0, "w": 500, "h": 900})
        assert r["min_coverage"] == 1.0
        assert r["flag_low"] is False

    def test_flag_at_0_9(self):
        """Coverage exactly at 0.9 should NOT flag."""
        boxes = [{"x": 0, "y": 0, "w": 100, "h": 100}]
        # 90% inside: crop covers x 0-90 of a 100-wide box
        crop = {"x": 0, "y": 0, "w": 90, "h": 100}
        r = crop_face(boxes, crop)
        assert r["min_coverage"] == 0.9
        assert r["flag_low"] is False


class TestCropText:
    """B3: OCR text boxes vs crop rect."""

    def test_text_fully_inside(self):
        boxes = [{"x": 100, "y": 100, "w": 200, "h": 50, "text": "LIVE"}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_text(boxes, crop)
        assert r["any_cut"] is False

    def test_text_partially_cut(self):
        boxes = [{"x": 400, "y": 100, "w": 200, "h": 50, "text": "BREAKING"}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_text(boxes, crop)
        assert r["any_cut"] is True
        assert len(r["boxes_cut"]) == 1
        assert r["boxes_cut"][0]["text"] == "BREAKING"

    def test_text_fully_outside(self):
        boxes = [{"x": 600, "y": 100, "w": 200, "h": 50, "text": "TICKER"}]
        crop = {"x": 0, "y": 0, "w": 500, "h": 900}
        r = crop_text(boxes, crop)
        assert r["any_cut"] is True

    def test_empty_boxes(self):
        r = crop_text([], {"x": 0, "y": 0, "w": 500, "h": 900})
        assert r["any_cut"] is False


class TestClosingLexical:
    """B4: closing line lexical check."""

    def test_all_present(self):
        line = "Bitcoin hit $100,000 and Saylor is buying."
        clips = "Bitcoin has hit $100,000 and Michael Saylor is buying more."
        r = closing_lexical(line, clips)
        assert r["missing"] == []

    def test_number_missing(self):
        line = "Bitcoin hit $200,000."
        clips = "Bitcoin is rising to new highs."
        r = closing_lexical(line, clips)
        assert any("number:200,000" in m or "number:200" in m for m in r["missing"])

    def test_negation_missing(self):
        line = "Bitcoin has not failed."
        clips = "Bitcoin has succeeded."
        r = closing_lexical(line, clips)
        assert any("negation:not" in m for m in r["missing"])

    def test_could_vs_will_passes(self):
        """Modality ('could' vs 'will') passes this check.
        The semantic fidelity check stays."""
        line = "Bitcoin could reach $100,000."
        clips = "Bitcoin will reach $100,000."
        r = closing_lexical(line, clips)
        # "could" and "will" are neither numbers, proper names, nor negations
        # so the lexical check passes
        num_missing = [m for m in r["missing"] if m.startswith("number:")]
        name_missing = [m for m in r["missing"] if m.startswith("name:")]
        neg_missing = [m for m in r["missing"] if m.startswith("negation:")]
        assert num_missing == []
        assert neg_missing == []
        assert "note" in r
        assert "modality" in r["note"]

    def test_will_vs_could_passes(self):
        """Inverse: 'will' in line, 'could' in clips — same modality pass."""
        line = "Bitcoin will revolutionize finance."
        clips = "Bitcoin could revolutionize finance in the next decade."
        r = closing_lexical(line, clips)
        neg_missing = [m for m in r["missing"] if m.startswith("negation:")]
        assert neg_missing == []
        assert "modality" in r["note"]

    def test_proper_name_missing(self):
        line = "Michael said Bitcoin is strong."
        clips = "Bitcoin is getting stronger every day."
        r = closing_lexical(line, clips)
        assert any("name:Michael" in m for m in r["missing"])
