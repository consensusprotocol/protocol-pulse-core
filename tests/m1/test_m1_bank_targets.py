#!/usr/bin/env python3
"""THE BANKER'S LINE-UP TARGETS (m1/tools/bank_targets.py), offline: the registry's refusal test is a stub. A line-up
that can never become entirely banked is never a target (a clip refused in its role, a clip refused or expired in the
bank, a clip on a channel the bank skips that is not banked already); the line-ups closest to whole come first, the
narrowest window first; each (cut, role) once; the candidates skip those channels, lead with an opener and stop at
the cap."""
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1 import launch as ML  # noqa: E402,F401  (puts tests/package and lean on the path)
from m1 import editor as ED  # noqa: E402
from m1.tools import bank_targets as BT  # noqa: E402


def lu(*lineups, chans=None):
    chans = chans or {}

    def cut(i):
        return {"id": i, "channel": chans.get(i, "Ch " + i), "text": "words " + i}
    return {"lineups": [{"story": "S", "ids": ids, "rank": r, "clips": [cut(i) for i in ids]}
                        for r, ids in enumerate(lineups)], "stories": {}}


def refusing(*ids):
    return mock.patch.object(ED, "is_refused", lambda c, idx, role, pred: c["id"] in ids)


class TheTargets(unittest.TestCase):
    def setUp(self):
        p = mock.patch.object(ED, "refused_index", lambda r: None)
        p.start()
        self.addCleanup(p.stop)

    def test_a_lineup_holding_a_refused_clip_is_never_a_target(self):
        with refusing("r1"):
            tg = BT.targets([(72, lu(["o1", "s1", "r1"], ["o2", "s2", "s3"]))], {}, banked=set())
        self.assertEqual([(t["id"], t["role"]) for t in tg], [("o2", "hook"), ("s2", "clip"), ("s3", "clip")])

    def test_a_dead_clip_or_an_unbanked_clip_on_a_skipped_channel_makes_it_uncompletable(self):
        with refusing():
            tg = BT.targets([(72, lu(["o1", "s1", "x1"], ["o2", "s2", "k1"], ["o3", "s3", "k2"],
                                     chans={"k1": "Skipped", "k2": "Skipped"}))], {}, banked={"k2"}, dead={"x1"},
                            skip=lambda ch: ch == "Skipped")
        self.assertEqual({t["lineup"][0] for t in tg}, {"o3"})          # k2 banked already: its line-up counts

    def test_the_closest_to_whole_first_and_the_narrowest_window_first(self):
        with refusing():
            tg = BT.targets([(24, lu(["a1", "a2", "a3"])), (72, lu(["b1", "b2", "b3"], ["c1", "c2", "c3"]))], {},
                            banked={"c1", "c2"})
        self.assertEqual([t["id"] for t in tg], ["a1", "a2", "a3", "c3", "b1", "b2", "b3"])

    def test_each_cut_and_role_once(self):
        with refusing():
            tg = BT.targets([(72, lu(["o1", "s1", "s2"], ["o1", "s1", "s3"]))], {}, banked=set())
        self.assertEqual([t["id"] for t in tg], ["o1", "s1", "s2", "s3"])

    def test_candidates_skip_lead_with_an_opener_and_stop_at_the_cap(self):
        tg = [{"id": i, "role": r, "window_h": 72, "story": "S", "lineup": ["o1"]}
              for i, r in (("s1", "clip"), ("k1", "clip"), ("o1", "hook"), ("s1", "hook"), ("s2", "clip"))]
        pool = [{"id": i, "channel": "Skipped" if i == "k1" else "Ch", "video": "v" + i, "spec": {"moment_id": i},
                 "text": "w"} for i in ("s1", "k1", "o1", "s2")]
        got = BT.as_candidates(tg, pool, lambda ch: ch == "Skipped", max_n=2)
        self.assertEqual([(c["id"], c["roles"]) for c in got], [("s1", ["clip", "hook"]), ("o1", ["hook"])])


if __name__ == "__main__":
    unittest.main()
