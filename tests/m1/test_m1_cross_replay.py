"""JOB 2 in the fair replay (m1/tools/fair_replay.drift_free): a window rebuilt at its frozen clock keeps a cross-story
line-up only when the decision could have seen each of its cuts (seen_cut: the record holds it, its story did not
drift, or a moment no story holds was mined at or before the clock). On test_m1_cross's synthetic pool (no socket)."""
import unittest
from datetime import timedelta

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import lineups as L
from m1.tools import fair_replay as FR
from test_m1_cross import NOW, SUPPORTS, cross, lu_of


class TheFairReplay(unittest.TestCase):
    def test_a_cross_line_up_is_kept_only_when_the_decision_could_see_its_cuts(self):
        ls, rec = cross(["o1"], SUPPORTS)
        lu = lu_of([], ls, rec)
        known = {"q3", "q4", "q6", "q7", "q9", "q10"}
        record = {"lineups": [{"story": "S-Q2", "ids": ["q3"], "clips": [{"id": x} for x in known]}],
                  "stories": {"S-Q2": {"moments_in_pool": 99}}}
        kept, rep = FR.drift_free(lu, record)
        self.assertEqual(len(kept["lineups"]), len(ls))                # o1 mined an hour before the clock
        self.assertEqual(rep["cross_kept"], len(ls))
        self.assertIn(L.CROSS, kept["stories"])
        late = [dict(x, clips=[dict(c, mined_at=(NOW + timedelta(hours=1)).isoformat()) if c["id"] == "o1" else c
                               for c in x["clips"]]) for x in ls]
        kept, rep = FR.drift_free(dict(lu, lineups=late), record)
        self.assertEqual((kept["lineups"], rep["cross_dropped"]), ([], len(ls)))
        unseen = {"lineups": [{"story": "S-Q2", "ids": ["q3"], "clips": [{"id": "q3"}]}], "stories": {}}
        kept, _ = FR.drift_free(lu, unseen)                            # q4 never in the record: not seen
        self.assertFalse(any("q4" in x["ids"] for x in kept["lineups"]))


if __name__ == "__main__":
    unittest.main()
