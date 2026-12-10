"""THE CROSS-STORY GROUP'S PLACE AND ITS SWITCH (the execution owner, 10 Dec 2026 10:40 ET: cross-story line-ups go into
the episode mode for build 202 "on ONE condition: the CROSS group must only ADD, never displace ... place the CROSS group
AFTER the one-story stories, so it fills only a slot the one-story stories leave free"; the merge "kept behind a
switch"). editor.ranked_candidates places the group after every one-story story, whatever its recorded evidence: with
every story slot of max_stories taken by one-story stories it is not shown and the short list is exactly the one-story
list; with a slot free it takes that slot, after every one-story line-up, and the one-story line-ups are exactly what they
are without it (never a slot beyond max_stories). lineups.CROSS_ON False: main() makes the one-story line-ups only, as
--no-cross does. On test_m1_cross's synthetic pool (no socket: tests/m1/conftest.py)."""
import unittest
from datetime import timedelta
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import lineups as L
from m1 import editor as ED
import test_m1_cross as T


def one_story(sid):
    """A one-story story whose line-ups have an alternate in every slot: three openers and four supporting clips, every
    channel and every video its own."""
    hooks = [T.mk(f"{sid}-h{i}", f"{sid}H{i}", f"v{sid}h{i}", 6.0, f"Opener {i} of story {sid}.") for i in range(3)]
    clips = [T.mk(f"{sid}-c{i}", f"{sid}C{i}", f"v{sid}c{i}", 16.0, f"Support {i} of story {sid}.") for i in range(4)]
    return L.story_lineups({"story_id": sid, "headline": f"Story {sid}"}, hooks, clips, [2], T.NOW, {})


def lu_with(n_one, cross=True):
    """n_one one-story stories, and (cross) the CROSS group of test_m1_cross's pool, made larger in the pool than any of
    them (moments_in_pool), so size would rank it first too."""
    sids = [f"S-{i}" for i in range(n_one)]
    stories = {s: {"headline": f"Story {s}", "moments_in_pool": 7, "channels_in_pool": 7, "lineups": 1, "playable": [],
                   "generated_at": (T.NOW - timedelta(hours=2)).isoformat()} for s in sids}
    lineups = [x for s in sids for x in one_story(s)]
    if cross:
        ls, rec = T.cross(["o1", "o3"], T.SUPPORTS)
        stories[L.CROSS] = dict(rec, moments_in_pool=99)
        lineups += ls
    return {"clock": T.NOW.isoformat(), "window_h": 48, "tail_s": L.TAIL, "band": [L.LO_S, L.HI_S],
            "stories": stories, "lineups": lineups}


class TheCrossGroupsPlace(unittest.TestCase):
    # the group's openers carry a recorded PASS (the hook bar), the one-story line-ups none: by its evidence (and its
    # size) the group outranks every one-story story, so only its place keeps it after them
    EVIDENCE = {o: [{"check": "hook", "verdict": "PASS"}] for o in ("o1", "o3")}

    def cands(self, lu, max_stories):
        ex = {"keys": [], "moments": [], "evidence": self.EVIDENCE}
        return ED.ranked_candidates(lu, ex, max_stories=max_stories)[0]

    def test_with_every_story_slot_taken_the_group_is_not_shown_and_nothing_is_displaced(self):
        for n in (1, 3):
            got, base = self.cands(lu_with(n), n), self.cands(lu_with(n, cross=False), n)
            self.assertEqual(len({c["story"] for c in base}), n)          # the n one-story stories fill the n slots
            self.assertEqual([c for c in got if c["story"] == L.CROSS], [])
            self.assertEqual(got, base)                                    # the short list is the one-story list

    def test_a_free_slot_takes_the_group_after_every_one_story_line_up(self):
        for n in (1, 3):
            got, base = self.cands(lu_with(n), n + 1), self.cands(lu_with(n, cross=False), n + 1)
            xs = [c for c in got if c["story"] == L.CROSS]
            self.assertTrue(xs)                                            # the free slot takes the group
            self.assertTrue(all(c["evidence"] > 0 for c in xs))            # it outranks them on evidence ...
            self.assertTrue(all(c["evidence"] == 0 for c in base))
            self.assertGreater(min(c["n"] for c in xs), max(c["n"] for c in base))   # ... and still comes after them
            self.assertEqual([c for c in got if c["story"] != L.CROSS], base)   # every one-story line-up as without it
            self.assertLessEqual(len({c["story"] for c in got}), n + 1)
            self.assertLessEqual(len(got), ED.PER_STORY * (n + 1))


class TheSwitch(T.TheOneStoryOutput):
    def test_cross_on_false_makes_the_one_story_line_ups_only(self):
        on = self.run_main([])
        self.assertTrue(any(x["story"] == L.CROSS for x in on["lineups"]))        # on: the group is made
        with mock.patch.object(L, "CROSS_ON", False):
            off = self.run_main([])
        self.assertEqual([x for x in off["lineups"] if x["story"] == L.CROSS], [])
        self.assertNotIn(L.CROSS, off["stories"])
        self.assertEqual(off["lineups"], self.run_main(["--no-cross"])["lineups"])
        self.assertEqual(off["lineups"], [x for x in on["lineups"] if x["story"] != L.CROSS])


for _name in [n for n in dir(T.TheOneStoryOutput) if n.startswith("test_")]:   # its harness only, not its test twice
    setattr(TheSwitch, _name, None)


if __name__ == "__main__":
    unittest.main()
