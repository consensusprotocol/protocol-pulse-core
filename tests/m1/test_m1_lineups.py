"""THE ENUMERATOR'S FLOOR AT THE OWNER'S LENGTH RULE (the execution owner, 9 Dec 2026 23:30 ET; ruling 148 (1), the
owner 2 Dec 2026: 44.3-60 s ships with the runtime flag): m1/lineups.story_lineups enumerates a line-up whose clips run
at or above RUNTIME_FLOOR_S less the tail (30.0 s), and flags one that runs under 60 s even with the longest host line
(short_flag). Build 186's delivered line-up D (35.28 s of clips) was never enumerated under the old 36.7 s floor (the
fair replay, 9 Dec). On synthetic moments (no pool, no socket)."""
import unittest
from datetime import datetime, timezone
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import lineups as L

NOW = datetime(2026, 12, 2, 23, 37, 31, tzinfo=timezone.utc)


def m(mid, channel, seconds):
    return {"moment_id": mid, "channel_id": channel, "channel_name": channel, "video_id": "v" + mid,
            "duration_s": seconds, "published_at": "2026-12-02T00:00:00+00:00", "rank_score": 1.0, "start": 0.0,
            "end": seconds, "text": f"the words of {mid}"}


HOOK = m("h", "A", 4.9)                                  # line-up D's opener ran 4.9 s
CLIPS = [m("c1", "B", 14.72), m("c2", "C", 15.66), m("c3", "D", 10.1), m("c4", "E", 9.0)]
ST = {"story_id": "S", "headline": "h"}


def got(ls):
    return {(x["ids"][0], frozenset(x["ids"][1:])): x for x in ls}


class TheFloor(unittest.TestCase):
    def test_line_up_d_runs_35_28_s_and_is_enumerated_and_flagged(self):
        ls = got(L.story_lineups(ST, [HOOK], CLIPS, [2], NOW, {}))
        d = ls[("h", frozenset({"c1", "c2"}))]
        self.assertEqual((d["seconds"], d["short_flag"]), (35.28, True))
        self.assertIn(("h", frozenset({"c2", "c3"})), ls)                 # 30.66 s: just over the floor
        self.assertNotIn(("h", frozenset({"c3", "c4"})), ls)              # 24.0 s: under the owner's floor, never

    def test_the_old_floor_never_enumerated_it(self):
        with mock.patch.object(L, "LO_S", L.LINE_60_S):
            ls = got(L.story_lineups(ST, [HOOK], CLIPS, [2], NOW, {}))
        self.assertNotIn(("h", frozenset({"c1", "c2"})), ls)

    def test_the_floor_is_the_owners_and_both_orders_are_offered(self):
        self.assertAlmostEqual(L.LO_S + L.TAIL, L.RUNTIME_FLOOR_S, places=6)   # 44.3 s with the tail
        ls = L.story_lineups(ST, [HOOK], CLIPS[:2], [2], NOW, {})
        self.assertEqual(sorted(tuple(x["ids"]) for x in ls), [("h", "c1", "c2"), ("h", "c2", "c1")])
        long_ = L.story_lineups(ST, [m("h2", "A", 20.0)], CLIPS[:2], [2], NOW, {})
        self.assertFalse(any(x["short_flag"] for x in long_))                   # 50.38 s of clips: no flag


if __name__ == "__main__":
    unittest.main()
