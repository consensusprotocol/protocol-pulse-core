#!/usr/bin/env python3
"""THE REVIEW CARD CARRIES THE VISUAL CHECK'S FLAGS (the execution owner's order of 11 Dec 2026 11:15 ET, item 3: "the
Ledn flag never reached build 211's END card: fix that gap with a test, so a logo whole in the 16:9 and outside the
9:16 is listed for the owner"). Build 211's case: the seal kept the "Ledn" sponsor logo (the check read its text as
"Loot") on the clip's visual record and on the pin's visual gate, whose status stayed PASS; the release's review flags
take FLAGGED rows only (ruling 137), so the END card never showed it. The pin below is build 211's sealed pin as it
stands (seal_20261211T121256Z/MOMENTS_PIN_M1.json), cut to what the card reads; the card is built by the same
functions the episode and the hand route use (episode.review_flags in launch._delivered_facts, then episode.end_card).
No rule changes here: what the visual check seals, and how, is untouched."""
import copy
import json
import os
import shutil
import tempfile
import types
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import episode as EP
from m1 import owner_rulings as OR

TIMES = [1759.39, 1760.39, 1761.39, 1762.39, 1763.39, 1764.39, 1765.39, 1766.39, 1767.39, 1768.39, 1769.39, 1770.39,
         1771.39, 1772.39, 1773.39, 1774.39, 1775.39, 1776.39, 1777.39, 1778.33]
NONE = {"version": "visual-4", "measured": True, "flags": [], "burned_in": [], "advertising": []}
PIN_211 = {"headline": "A quantum upgrade Bitcoin holders can choose", "segments": [
    {"role": "hook", "channel": "Swan Bitcoin", "video_id": "Kqc2cptD07w", "start": 498.937, "visual": dict(NONE)},
    {"role": "clip", "channel": "Bankless", "video_id": "oJcENOj6a4o", "start": 0.0, "visual": dict(NONE)},
    {"role": "clip", "channel": "Simply Bitcoin", "video_id": "EBP-lyQUSTk", "start": 1759.39, "visual": {
        "version": "visual-4", "measured": True,
        "flags": [{"in_9x16": "out", "item": "bug", "kind": "burned_in", "text": "Loot"}],
        "burned_in": [{"at": list(TIMES), "covers_speaker": False, "in_9x16": "out", "kind": "bug", "text": "Loot",
                       "whole_in_16x9": True}],
        "advertising": [], "backend": "heimdall:qwen/qwen3.8-27b",
        "sheet": {"name": "visual_42a7d9ac0012989b.jpg", "times": list(TIMES)}}}],
    "moments_package": {"gates": {"visual": {"status": "PASS", "flags": [
        {"segment": 2, "in_9x16": "out", "item": "bug", "kind": "burned_in", "text": "Loot"}]}}}}
LOGO = ('Clip 2 (Simply Bitcoin): a logo (the visual check read its text as "Loot") shows whole in the 16:9 version; '
        'the 9:16 crop leaves it out in every frame the check looked at (ruling 93: eligible, flagged for your review).')
ATT = {"review_flags": ["This video runs 54 seconds, shorter than usual.",
                        "No closing line: our writers did not produce one that adds value."]}


class TheLogoIsListed(unittest.TestCase):
    def test_build_211s_logo_is_one_plain_sentence_naming_the_clip_its_channel_and_both_formats(self):
        self.assertEqual(EP.visual_flags(PIN_211), [LOGO])

    def test_a_logo_whole_in_both_formats_and_a_lower_third_seen_in_part_are_listed_too(self):
        pin = copy.deepcopy(PIN_211)
        pin["segments"][0]["visual"] = {"flags": [{"kind": "burned_in", "item": "bug", "text": "SUPER BITCOIN",
                                                   "in_9x16": "whole"},
                                                  {"kind": "burned_in", "item": "lower_third", "text": "JOHN DOE, CEO",
                                                   "in_9x16": "out"}],
                                        "burned_in": [{"kind": "lower_third", "text": "JOHN DOE, CEO",
                                                       "at": TIMES[:5]}],
                                        "sheet": {"times": TIMES}}
        got = EP.visual_flags(pin)
        self.assertEqual(len(got), 3)
        self.assertTrue(got[0].startswith('The opener (Swan Bitcoin): a logo (the visual check read its text as '
                                          '"SUPER BITCOIN") shows whole in both versions, 16:9 and 9:16'), got[0])
        self.assertIn("a lower third", got[1])
        self.assertIn("in 5 of the 20 frames the check looked at", got[1])
        self.assertEqual(got[2], LOGO)                                       # play order

    def test_no_flag_no_line_and_a_pin_that_cannot_be_read_never_raises(self):
        pin = copy.deepcopy(PIN_211)
        pin["segments"][2]["visual"] = dict(NONE)
        self.assertEqual(EP.visual_flags(pin), [])
        for bad in (None, {}, [], "x", {"segments": None}, {"segments": [None, {"visual": "x"}, {"visual": {
                "flags": [None, "x"]}}]}):
            self.assertEqual(EP.visual_flags(bad), [], bad)


class TheCardShowsIt(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_flags_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.seal = os.path.join(self.tmp, "seal_20261211T121256Z")
        os.makedirs(self.seal)
        with open(os.path.join(self.seal, "M1_RECORD.json"), "w") as f:
            json.dump({"run": {"owner_ruling_63d4": {"flag": OR.RULING_63D4_FLAG,
                                                     "clips": ["63d4eb7f11877b23af1d"]}}}, f)
        self.pin = os.path.join(self.seal, "MOMENTS_PIN_M1.json")
        with open(self.pin, "w") as f:
            json.dump(PIN_211, f)

    def test_the_flags_come_once_each_attestation_then_rulings_then_the_visual_checks(self):
        att = {"review_flags": ATT["review_flags"] + [LOGO]}                 # already there: listed once
        self.assertEqual(EP.review_flags(att, self.seal, PIN_211),
                         ATT["review_flags"] + [LOGO, OR.RULING_63D4_FLAG])
        self.assertEqual(EP.review_flags(ATT, self.seal, PIN_211),
                         ATT["review_flags"] + [OR.RULING_63D4_FLAG, LOGO])

    def test_the_delivered_run_puts_it_on_the_end_card(self):
        """launch._delivered_facts, as the episode and the hand route call it after a delivery, then the END card."""
        p = {"ns": os.path.join(self.tmp, "ns")}
        rd = ML.run_dir_outside(p, "/home/ultron/protocol_pulse/runs/pinned_211")
        os.makedirs(rd)
        for name, obj in (("TELEGRAM_DELIVERY.json", {"messages": [{"key": "video:16x9", "message_id": "70710"}]}),
                          ("edl.json", {"caption": "Bitcoin developers expect a proposal in about a month.",
                                        "title": "A quantum upgrade Bitcoin holders can choose"}),
                          ("ATTESTATION.json", ATT)):
            with open(os.path.join(rd, name), "w") as f:
                json.dump(obj, f)
        ep = {"run_dir": "/home/ultron/protocol_pulse/runs/pinned_211", "pin": self.pin, "seal_dir": self.seal,
              "build_no": 211, "episode_no": None, "outcome": EP.DELIVERED, "t0": 1797000000.0, "elapsed_s": 600,
              "spend": {}}
        with mock.patch.object(EP, "trial_number", lambda *a, **k: EP.TRIAL_DELIVERIES + 1):
            ML._delivered_facts(types.SimpleNamespace(p=p), ep)
        self.assertEqual(ep["flags"], ATT["review_flags"] + [OR.RULING_63D4_FLAG, LOGO])
        card = EP.end_card(ep).splitlines()
        at = card.index("Review flags: ")
        self.assertEqual(card[at + 1:at + 5], [f"- {x}" for x in ep["flags"]])


if __name__ == "__main__":
    unittest.main()
