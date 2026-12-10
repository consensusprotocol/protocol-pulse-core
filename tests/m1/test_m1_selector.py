"""THE AUDIT'S FINDING A.3 (the execution owner, 9 Dec 2026 22:50 ET): the selector declared a slot empty with a valid
line-up in hand. Openers A or B, supports C and D, all PASS; A shares a video and a channel with C; B, C and D are
valid together: the slot-by-slot selector kept A and left C's slot empty (so the same story's fillers and another
screen were asked). Held: the best WHOLE line-up is searched first (episode.screened): B, C, D, with no extra screen
round (launch._screen_choice returns after one screen); the channel, video and runtime rules are checked on the whole
combination, and a support whose step A was judged after the cut that now plays before it is preferred."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import episode as EP
import lean_ops as LO  # noqa: E402

CHOICE = {"story": "S1", "headline": "a story",
          "slots": [{"pick": "A", "alternates": ["B"]}, {"pick": "C", "alternates": []},
                    {"pick": "D", "alternates": []}]}


def screen_of(rows):
    """rows: {key: (moment id, status, channel, video[, seconds, after])} -> a SCREEN.json body."""
    out = {}
    for k, r in rows.items():
        m, st, ch, v = r[:4]
        secs, after = (r[4] if len(r) > 4 else 13.0), (r[5] if len(r) > 5 else None)
        out[k] = {"moment_id": m, "status": st, "channel": ch, "video_id": v, "start": 0.0, "end": secs,
                  "step_a_after": after}
    return {"candidates": out}


AUDIT = {"0.0": ("A", "PASS", "Chan K", "vK"), "0.1": ("B", "PASS", "Chan B", "vB"),
         "1.0": ("C", "PASS", "Chan K", "vK"), "2.0": ("D", "PASS", "Chan D", "vD")}


class TheSelector(unittest.TestCase):
    def test_the_audits_case_selects_b_c_d_with_no_slot_empty(self):
        slots, empty = EP.screened(CHOICE, screen_of(AUDIT))
        self.assertEqual(([s["pick"] for s in slots], empty), (["B", "C", "D"], []))
        every = [x for s in slots for x in [s["pick"], *s["alternates"]]]
        self.assertNotIn("A", every)                                # A would clash with C: no alternate either

    def test_the_runtime_band_is_checked_on_the_whole_line_up(self):
        rows = dict(AUDIT, **{"1.1": ("C2", "PASS", "Chan C", "vC", 30.0)})
        ch = {"slots": [{"pick": "A", "alternates": ["B"]}, {"pick": "C", "alternates": ["C2"]},
                        {"pick": "D", "alternates": []}]}
        slots, empty = EP.screened(ch, screen_of(rows), band=(36.0, 45.0))     # 13 + 13 + 13 = 39 s fits
        self.assertEqual([s["pick"] for s in slots], ["B", "C", "D"])
        slots, empty = EP.screened(ch, screen_of(rows), band=(50.0, 60.0))     # only 13 + 30 + 13 = 56 s fits
        self.assertEqual([s["pick"] for s in slots], ["A", "C2", "D"])

    def test_a_support_judged_after_the_cut_that_now_plays_before_it_is_preferred(self):
        rows = {"0.0": ("A", "PASS", "Chan A", "vA"), "0.1": ("B", "PASS", "Chan B", "vB"),
                "1.0": ("C", "PASS", "Chan C", "vC", 13.0, "B"), "2.0": ("D", "PASS", "Chan D", "vD", 13.0, "C")}
        slots, _ = EP.screened(CHOICE, screen_of(rows))
        self.assertEqual([s["pick"] for s in slots], ["B", "C", "D"])          # C's pass was judged after B
        rows["1.0"] = ("C", "PASS", "Chan C", "vC", 13.0, "A")
        slots, _ = EP.screened(CHOICE, screen_of(rows))
        self.assertEqual([s["pick"] for s in slots], ["A", "C", "D"])          # the editor's order otherwise

    def test_with_no_valid_whole_line_up_the_best_partial_leaves_the_slot_to_the_fillers(self):
        rows = {"0.0": ("A", "PASS", "Chan K", "vK"), "1.0": ("C", "PASS", "Chan K", "vK"),
                "2.0": ("D", "PASS", "Chan D", "vD")}
        ch = {"slots": [{"pick": "A", "alternates": []}, {"pick": "C", "alternates": []},
                        {"pick": "D", "alternates": []}]}
        slots, empty = EP.screened(ch, screen_of(rows))
        self.assertEqual(([s["pick"] for s in slots], empty), (["A", None, "D"], [1]))


class TheScreenRound(unittest.TestCase):
    """At the launcher: the audit's case is sealed from ONE screen (no filler, no second screen)."""

    def test_one_screen_round_and_the_choice_is_b_c_d(self):
        tmp = tempfile.mkdtemp(prefix="m1_selector_")
        self.addCleanup(shutil.rmtree, tmp, True)
        screens = []

        def seal_stage(o, p, build_no, build_id, manifest, sh_, env, delivered=None, screen=False):
            d = tempfile.mkdtemp(prefix="screen_", dir=tmp)
            screens.append(build_id)
            with open(os.path.join(d, "SCREEN.json"), "w") as f:
                json.dump(screen_of(AUDIT), f)
            with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
                json.dump({"now": "2026-12-10T03:00:00+00:00", "run": {}}, f)
            return 0, d, 1.0
        o = LO.Ops(False, run=lambda *a: 0, p=LO.paths(os.path.join(tmp, "run")), out=lambda *_: None)
        ep = {"dir": tmp, "screens": [], "fallbacks": []}
        lu = {"lineups": [], "stories": {"S1": {"playable": []}}, "tail_s": 7.6, "band": [36.7, 51.5]}
        refused = {"keys": [], "notes": [], "moments": [], "verdicts": {}}
        with mock.patch.object(ML, "seal_stage", seal_stage), mock.patch.object(ML, "_ep_save", lambda ep: None), \
                mock.patch.object(EP, "cut_index", lambda lu_: {}):
            cur, why = ML._screen_choice(o, ep, o.p, 199, "b199", 24.0, 1, CHOICE, os.path.join(tmp, "lu.json"), lu,
                                         {}, {}, [], refused)
        self.assertIsNone(why, why)
        self.assertEqual([s["pick"] for s in cur["slots"]], ["B", "C", "D"])
        self.assertEqual(len(screens), 1)
        self.assertEqual(cur.get("filled_from_story"), [])


if __name__ == "__main__":
    unittest.main()
