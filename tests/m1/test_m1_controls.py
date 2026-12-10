"""THE CONTROLS (the execution owner, 9 Dec 2026 22:50 ET, F; 23:30 ET (3)): editor.control_sample draws 5-10 % of the
line-ups the short list leaves out, in strata of evidence band, opener channel and story, by a hash of (seed, key):
frozen before any label, reproducible, never a shown or refused line-up, each with its probability recorded (a small
stratum still has a draw); the launcher records them in the window's EPISODE entry. No paid label is asked."""
import unittest

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED

import test_m1_episode as T


def big_story():
    lu = {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 14.3, "band": [30.0, 51.5], "lineups": [],
          "stories": {"S1": {"moments_in_pool": 9, "generated_at": "2026-12-10T02:00:00+00:00", "playable": []}}}
    for i in range(12):
        lu["lineups"] += T.enum("S1", [f"o{i}", f"p{i}", f"q{i}"])
    return lu


class TheDraw(unittest.TestCase):
    def test_it_is_frozen_reproducible_and_never_a_shown_or_refused_line_up(self):
        lu = big_story()
        cands, *_ = ED.ranked_candidates(lu, {})
        a = ED.control_sample(lu, {}, cands, seed="w1")
        self.assertEqual(a, ED.control_sample(lu, {}, cands, seed="w1"))
        shown = {(c["hook"], frozenset(c["support"])) for c in cands}
        self.assertFalse(any((x["ids"][0], frozenset(x["ids"][1:])) in shown for x in a))
        ex = {"moments": [{"cut": x["ids"][0], "scope": "any"} for x in a]}
        b = ED.control_sample(lu, ex, cands, seed="w1")
        self.assertFalse({x["ids"][0] for x in a} & {x["ids"][0] for x in b})   # a refused cut: never drawn

    def test_each_draw_records_its_stratum_and_probability(self):
        lu = big_story()
        cands, *_ = ED.ranked_candidates(lu, {})
        got = ED.control_sample(lu, {}, cands, seed="w1", rate=0.07)
        self.assertTrue(got)
        for x in got:
            self.assertEqual(set(x), {"key", "story", "ids", "band", "channel", "p"})
            self.assertTrue(0.07 <= x["p"] <= 1.0)
        one = ED.control_sample({"lineups": [T.lineup("S9", ["x", "y", "z"])], "stories": {}}, {}, [], seed="s")
        self.assertEqual([x["p"] for x in one], [1.0])           # a stratum of one: always drawn
        four = ED.control_sample({"lineups": T.enum("S9", ["x", "y", "z"]), "stories": {}}, {}, [], seed="s")
        self.assertTrue(all(x["p"] == 0.25 for x in four))       # four in one stratum: one in four each

    def test_the_cap(self):
        lu = big_story()
        self.assertLessEqual(len(ED.control_sample(lu, {}, [], seed="w", rate=1.0, cap=5)), 5)


class TheEpisodeRecord(T.TheEpisode):
    def test_the_window_records_its_controls(self):
        lu = big_story()
        fake, ep = self.go({24: lu["lineups"]}, {})
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertIn("controls", w24)
        self.assertTrue(all("p" in x for x in w24["controls"]))


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:
    setattr(TheEpisodeRecord, _name, None)


if __name__ == "__main__":
    unittest.main()
