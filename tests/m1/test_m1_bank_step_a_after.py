#!/usr/bin/env python3
"""m1/tools/step_a_after.py (the execution owner's order of 11 Dec 2026 03:00 ET, item 2), offline: the pair asks are
the seal's own: each clip on the words the render's lock ADOPTED for it (package.heard: its id + HEARD, the audio's
words), each support with the clip before it, as heard, as its preceding words; the lock answers are read in each
clip's line-up role (the first the hook's) and a line-up with any clip lacking a pass or an adoption on file asks
nothing. The lock's answer files are stubbed (lock_precheck.answer); decide and heard are the real ones."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1.tools import step_a_after as SA  # noqa: E402

PK = SA.PK
import lock_precheck as LP  # noqa: E402

O = {"moment_id": "aaaa1111", "video_id": "vidA", "start": 3.0, "end": 8.0, "text": "Nobody has cracked a key."}
APPROVED = ("If you don't want to use the new post -quantum signature scheme, you don't have to. That's the beautiful "
            "thing. We're just creating a new option for people. And I think that's important for people who want to "
            "store their Bitcoin for another decade and not have to look at it again.")
SPOKEN = APPROVED.replace("you don't have to. That's", "you don't have to. right? Like That's")
ADJ = {"rule": "ruling 143 (orchestrator 2026-11-17 '15:55')", "verdict": "settled",       # Bankless 365a9543's real
       "pairs": [{"run": "right like", "approved": "", "material": False, "second_reads": "run", "took": "run",
                  "agreed": ["run", "second"]}],                       # answer (the run's results, 11 Dec 03:2x ET)
       "differences": [["right like", ""]], "audio_share": 1.0, "recogniser": "elevenlabs:scribe_v1",
       "run_decode": APPROVED.replace("you don't have to. That's", "you don't have to, right? Like that's"),
       "approved": APPROVED,
       "second_recogniser": "voluntary. " + APPROVED.replace("you don't have to. That's",
                                                             "you don't have to, right? Mm-hmm. Like, that's")}
S1 = {"moment_id": "bbbb2222", "video_id": "vidB", "start": 638.069, "end": 649.589, "text": APPROVED}
S2 = {"moment_id": "cccc3333", "video_id": "vidC", "start": 40.0, "end": 55.0, "text": "The code around it is weak."}


def answers(outcomes):
    """{(video, role): outcome} -> lock_precheck.answer's stand-in: an entry made on the segment's own span and role."""
    def answer(seg, results_dir=None, request_id=None):
        o = outcomes.get((seg["video_id"], seg["role"]))
        if o is None:
            return None
        e = {"outcome": o, "rules": LP.RULES, "window": [seg["start"], seg["end"]], "role": seg["role"],
             "approved_text": seg["approved_text"], "reason": "stub"}
        if o == "adopt_spoken":
            e.update(spoken_text=SPOKEN, adjudication=ADJ)
        return e
    return answer


class TheSealsOwnAsks(unittest.TestCase):
    def test_an_adopted_support_is_asked_on_its_heard_words_after_the_opener(self):
        heard, why = SA.heard_lineup([O, S1, S2], answers({("vidA", "hook"): "no_difference",
                                                           ("vidB", "clip"): "adopt_spoken",
                                                           ("vidC", "clip"): "no_difference"}))
        self.assertIsNone(why)
        a = SA.asks(heard)
        self.assertEqual([m["moment_id"] for m in a], [S1["moment_id"] + PK.HEARD, S2["moment_id"]])
        self.assertEqual(a[0]["text"], SPOKEN)                                  # judged on the audio's words
        self.assertEqual(a[0]["preceding"], {"of": O["moment_id"], "text": O["text"]})
        self.assertEqual(a[1]["preceding"], {"of": S1["moment_id"] + PK.HEARD, "text": SPOKEN})   # after it, as heard

    def test_the_opener_is_read_in_the_hooks_role_and_supports_in_the_clips(self):
        heard, why = SA.heard_lineup([O, S1, S2], answers({("vidA", "clip"): "no_difference",
                                                           ("vidB", "clip"): "no_difference",
                                                           ("vidC", "clip"): "no_difference"}))
        self.assertIsNone(heard)
        self.assertIn("aaaa1111 (hook)", why)

    def test_a_hold_or_no_answer_asks_nothing(self):
        for o in ("hold_mid_sentence", None):
            outcomes = {("vidA", "hook"): "no_difference", ("vidB", "clip"): "no_difference"}
            if o:
                outcomes[("vidC", "clip")] = o
            heard, why = SA.heard_lineup([O, S1, S2], answers(outcomes))
            self.assertIsNone(heard, o)
            self.assertIn("cccc3333 (clip)", why)

    def test_unadopted_clips_keep_their_own_ids_and_words(self):
        heard, _ = SA.heard_lineup([O, S1, S2], answers({("vidA", "hook"): "no_difference",
                                                         ("vidB", "clip"): "no_difference",
                                                         ("vidC", "clip"): "two_readings"}))
        self.assertEqual([m["moment_id"] for m in heard], [O["moment_id"], S1["moment_id"], S2["moment_id"]])
        self.assertEqual(SA.asks(heard)[1]["preceding"], {"of": S1["moment_id"], "text": S1["text"]})


if __name__ == "__main__":
    unittest.main()
