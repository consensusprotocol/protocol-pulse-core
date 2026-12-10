"""THE RANKING'S EVIDENCE (the execution owner, 9 Dec 2026 23:30 ET, (2): "the ranking so that a line-up with recorded
passing evidence reaches the short list"): editor.ranked_candidates orders the stories and each story's line-ups by
the checks recorded as PASSED for their exact cuts, each in its role and after its own predecessor
(editor.evidence_score; episode.recorded_evidence, which a replay freezes at its decision clock). It orders, it
never removes. On small enumerations (no socket)."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
from m1 import episode as EP

import test_m1_episode as T

PASS = lambda check, after=None: {"check": check, "verdict": "PASS", "after": after, "codes": []}   # noqa: E731


def lu_of(*stories):
    out = {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 14.3, "band": [30.0, 51.5],
           "lineups": [], "stories": {}}
    for n, (sid, ids) in enumerate(stories):
        out["lineups"] += T.enum(sid, ids)
        out["stories"][sid] = {"moments_in_pool": 10 - n, "generated_at": "2026-12-10T02:00:00+00:00",
                               "playable": []}
    return out


class TheScore(unittest.TestCase):
    def test_each_cut_counts_in_its_role_and_after_its_own_predecessor(self):
        ev = {"a": [PASS("lock"), PASS("step_a"), PASS("hook")],
              "b": [PASS("lock"), PASS("step_a", after="a"), PASS("hook")],     # the hook bar: the opener's only
              "c": [PASS("step_a", after="z")]}                                # after another predecessor: no
        self.assertEqual(ED.evidence_score(["a", "b", "c"], ev), 3 + 2 + 0)
        self.assertEqual(ED.evidence_score(["b", "a", "c"], ev), 2 + 2 + 0)    # b's step A was asked after a: not alone

    def test_it_never_counts_a_refusal(self):
        ev = {"a": [{"check": "lock", "verdict": "FAIL"}]}
        self.assertEqual(ED.evidence_score(["a", "b", "c"], ev), 0)


class TheOrder(unittest.TestCase):
    def test_a_story_with_recorded_passes_comes_first_and_its_backed_line_up_leads(self):
        lu = lu_of(("S1", ["a", "b", "c"]), ("S2", ["d", "e", "f"]))
        plain, *_ = ED.ranked_candidates(lu, {})
        self.assertEqual(plain[0]["story"], "S1")                           # the bigger story first
        ev = {"d": [PASS("lock"), PASS("step_a"), PASS("hook")], "e": [PASS("lock")], "f": [PASS("lock")]}
        got, *_ = ED.ranked_candidates(lu, {"evidence": ev})
        self.assertEqual(got[0]["story"], "S2")
        self.assertEqual((got[0]["hook"], got[0]["evidence"]), ("d", 5))
        self.assertEqual({c["hook"] for c in got}, {c["hook"] for c in plain})   # it orders, it removes nothing

    def test_within_a_story_the_backed_line_up_leads(self):
        lu = lu_of(("S1", ["a", "b", "c"]))
        lu["lineups"] += T.enum("S1", ["g", "h", "i"])
        plain, *_ = ED.ranked_candidates(lu, {})
        self.assertEqual(plain[0]["hook"], "a")
        got, *_ = ED.ranked_candidates(lu, {"evidence": {"g": [PASS("lock")], "h": [PASS("lock")]}})
        self.assertEqual((got[0]["hook"], got[0]["evidence"]), ("g", 2))

    def test_with_no_evidence_the_order_is_the_baselines(self):
        lu = lu_of(("S1", ["a", "b", "c"]), ("S2", ["d", "e", "f"]))
        self.assertEqual([(c["story"], c["hook"]) for c in ED.ranked_candidates(lu, {})[0]],
                         [(c["story"], c["hook"]) for c in ED.ranked_candidates(lu, {"evidence": {}})[0]])


class TheCutoff(unittest.TestCase):
    def test_nothing_recorded_at_or_after_the_decision_clock_is_read(self):
        root = tempfile.mkdtemp(prefix="m1_rank_")
        self.addCleanup(shutil.rmtree, root, True)
        for name, now, cut in (("seal_1", "2026-12-09T01:00:00+00:00", "early"),
                               ("seal_2", "2026-12-09T03:00:00+00:00", "late")):
            os.makedirs(os.path.join(root, name))
            json.dump({"now": now, "run": {"candidates": {"0.0": {"moment_id": cut, "status": "PASS", "checks": {
                "step_a_first": {"backend": "g", "fails": []}}}}}}, open(os.path.join(root, name, "M1_RECORD.json"), "w"))
        got = EP.recorded_evidence(root=root, until="2026-12-09T02:00:00+00:00")
        self.assertEqual(sorted(got), ["early"])
        self.assertEqual(sorted(EP.recorded_evidence(root=root)), ["early", "late"])


if __name__ == "__main__":
    unittest.main()


class TheShortOnes(unittest.TestCase):
    """The walk of the path (10 Dec 2026 02:05 ET): a line-up under 36.7 s of clips (short_flag) seals only with no
    closing line (the owner's 2 Dec rule as the seal applies it: a closing line still lands 60-70 s), so within its
    story it comes after the line-ups that can carry one; it is never removed."""

    def test_a_short_line_up_comes_after_one_that_can_carry_a_closing_line(self):
        lu = lu_of(("S1", ["a", "b", "c"]))
        lu["lineups"] += T.enum("S1", ["g", "h", "i"])
        for x in lu["lineups"]:
            if x["ids"][0] in ("a", "a_alt"):
                x["short_flag"] = True
        got, *_ = ED.ranked_candidates(lu, {})
        self.assertEqual(got[0]["hook"], "g")
        self.assertIn("a", [c["hook"] for c in got])                   # still offered, after
