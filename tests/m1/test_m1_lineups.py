"""THE OWNER'S RULING B (PBX, 11 Dec 2026 00:55 ET: "If pulse check then that is too short"): a Pulse Check line-up
under 36.7 s of clips is too short. m1/lineups.story_lineups enumerates a line-up only when its clips run at or above
LINE_60_S (60 s less the 14.3 s tail less a 20-word host line: 36.7 s), so every listed line-up can carry its closing
line; the execution owner's 30 s floor of 9 Dec (acfe08b38) is withdrawn. The fillers and the screen's band use the
same floor (m1/episode.CLIPS_FLOOR_S). On synthetic moments (no pool, no socket)."""
import unittest
from datetime import datetime, timezone
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
from m1 import episode as EP
from m1 import lineups as L

NOW = datetime(2026, 12, 2, 23, 37, 31, tzinfo=timezone.utc)


def m(mid, channel, seconds):
    return {"moment_id": mid, "channel_id": channel, "channel_name": channel, "video_id": "v" + mid,
            "duration_s": seconds, "published_at": "2026-12-02T00:00:00+00:00", "rank_score": 1.0, "start": 0.0,
            "end": seconds, "text": f"the words of {mid}"}


HOOK = m("h", "A", 4.9)                                  # line-up D's opener ran 4.9 s
CLIPS = [m("c1", "B", 14.72), m("c2", "C", 15.66), m("c3", "D", 10.1), m("c4", "E", 9.0), m("c5", "F", 17.0)]
ST = {"story_id": "S", "headline": "h"}


def got(ls):
    return {(x["ids"][0], frozenset(x["ids"][1:])): x for x in ls}


class TheFloor(unittest.TestCase):
    def test_the_floor_is_line_60_s_one_number_for_the_enumerator_the_fillers_and_the_screen(self):
        self.assertAlmostEqual(L.LO_S, L.LINE_60_S, places=9)
        self.assertAlmostEqual(L.LINE_60_S, 36.7, places=6)
        self.assertAlmostEqual(EP.CLIPS_FLOOR_S, L.LINE_60_S, places=6)
        self.assertEqual(EP.runtime_band({"tail_s": L.TAIL, "band": [L.LO_S, L.HI_S]})[0], EP.CLIPS_FLOOR_S)
        self.assertAlmostEqual(L.LINE_60_S + L.TAIL + L.LINE(20), 60.0, places=6)   # a 20-word line lands 60 s

    def test_line_up_d_at_35_28_s_is_too_short_now(self):
        ls = got(L.story_lineups(ST, [HOOK], CLIPS, [2], NOW, {}))
        self.assertNotIn(("h", frozenset({"c1", "c2"})), ls)                # 35.28 s: under 36.7 s, never listed
        self.assertNotIn(("h", frozenset({"c2", "c3"})), ls)                # 30.66 s: never
        self.assertIn(("h", frozenset({"c2", "c5"})), ls)                   # 37.56 s: listed
        self.assertFalse(any(x["short_flag"] for x in ls.values()))         # nothing listed runs short

    def test_the_withdrawn_30_s_floor_would_have_listed_it(self):
        with mock.patch.object(L, "LO_S", 30.0):
            ls = got(L.story_lineups(ST, [HOOK], CLIPS, [2], NOW, {}))
        self.assertIn(("h", frozenset({"c1", "c2"})), ls)

    def test_every_listed_line_up_can_carry_a_20_word_closing_line(self):
        ls = L.story_lineups(ST, [HOOK, m("h2", "A", 9.0)], CLIPS, [2, 3], NOW, {})
        self.assertTrue(ls)
        for x in ls:
            self.assertGreaterEqual(x["seconds"] + L.TAIL + L.LINE(20), 60.0 - 1e-6, x["ids"])

    def test_both_orders_are_offered(self):
        ls = L.story_lineups(ST, [m("h", "A", 7.0)], CLIPS[:2], [2], NOW, {})
        self.assertEqual(sorted(tuple(x["ids"]) for x in ls), [("h", "c1", "c2"), ("h", "c2", "c1")])


class TheFillers(unittest.TestCase):
    """A slot filled from the story never makes the line-up shorter than CLIPS_FLOOR_S."""

    def test_a_filler_that_would_leave_the_line_up_under_36_7_s_is_not_offered(self):
        cut = lambda i, ch, s: {"id": i, "source": i, "channel": ch, "video": "v" + i, "s": s, "text": f"words {i}"}
        A, X = cut("A", "a", 10.0), cut("X", "x", 12.0)
        short, long_ = cut("S", "s", 10.0), cut("Q", "q", 16.0)       # 32.0 s and 38.0 s with A and X
        lu = {"lineups": [], "stories": {"ST": {"playable": [short, long_]}}, "tail_s": L.TAIL, "band": [L.LO_S, L.HI_S]}
        with mock.patch.object(EP, "cut_index", lambda lu_: {c["id"]: c for c in (A, X, short, long_)}):
            got_ = EP.fillers(lu, "ST", [{"pick": "A", "alternates": []}, {"pick": None, "alternates": []},
                                         {"pick": "X", "alternates": []}], 1, ED.refused_index({"moments": []}))
        self.assertEqual([c["id"] for c in got_], ["Q"])


if __name__ == "__main__":
    unittest.main()
