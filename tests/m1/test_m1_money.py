"""G (the execution owner, 9 Dec 2026 22:50 ET: "protect enough room to finish the selected line-up through seal and
render; test near-cap retry and fallback"): no paid step starts that the day's room could not carry through to the
render (launch._room_to_finish: a screen before the editor needs the screen, the editor, a seal and the render; the
editor needs itself, a seal and the render; a seal needs itself and the render). A stop for room is an infrastructure
outcome at "spend room", never a refusal. Held on test_m1_episode's harness with the ledger's spend set by the test."""
import os
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import episode as EP

import test_m1_episode as T


class TheRoom(T.TheEpisode):
    def go_spent(self, spent, **kw):
        """spent: a function of the episode so far -> the ledger's spend (the ceiling's basis) at that moment."""
        with mock.patch.object(ML, "_ledger", lambda: (spent(), 0.0)):
            return self.go(**kw)

    def edited(self):
        return any("editor_exit" in w for w in ML.EPISODE.get("windows") or [])

    def editor_calls(self, fake):
        return [s_ for s_, _ in fake.calls if "m1/editor.py" in s_]

    NEED = round(sum(ML.FINISH_USD.values()), 2)                 # from the screen on (its visual checks included)
    AFTER = round(sum(ML.FINISH_USD[x] for x in ("editor", "seal", "render")), 2)   # from the editor on

    def test_no_screen_starts_when_the_room_could_not_finish_a_line_up(self):
        fake, ep = self.go_spent(lambda: 5.0 - (self.NEED - 0.01), lineups={24: T.enum("S1", ["a", "b", "c"])},
                                 choices={})
        self.assertEqual((self.screens, self.editor_calls(fake), self.seals), ([], [], []))
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "spend room"))
        self.assertIn(f"${self.NEED - 0.01:.4f}", ep["why"])         # the room, then what the screen on needs
        self.assertIn(f"needs ${self.NEED:.2f}", ep["why"])

    def test_a_visual_check_in_the_screen_is_inside_the_screens_reserve(self):
        self.assertGreaterEqual(ML.FINISH_USD["screen"], 0.20 + 3 * EP.VISUAL_PER_SLOT * 0.136)   # the dearest
        #   visual check xAI reported (8 Dec: $0.1359), for every one the screen may ask (10 Dec 03:30 ET, item 1 (c))

    def test_the_editor_is_not_asked_when_the_screens_left_too_little_room(self):
        fake, ep = self.go_spent(lambda: 5.0 - self.NEED - 0.05 + (self.NEED - self.AFTER + 0.10) * len(self.screens),
                                 lineups={24: T.enum("S1", ["a", "b", "c"])},
                                 choices={24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        self.assertTrue(self.screens)
        self.assertEqual(self.editor_calls(fake), [])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "spend room"))
        self.assertIn("from the editor on", ep["why"])

    def test_no_seal_starts_without_room_for_the_seal_and_the_render(self):
        fake, ep = self.go_spent(lambda: 3.9 if self.edited() else 5.0 - self.NEED - 0.05,
                                 lineups={24: T.enum("S1", ["a", "b", "c"])},
                                 choices={24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        self.assertTrue(self.editor_calls(fake))                  # the editor was asked while the room held
        self.assertEqual(self.seals, [])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "spend room"))
        self.assertIn("from the seal on", ep["why"])

    def test_with_the_room_every_step_runs_as_before(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go_spent(lambda: 5.0 - self.NEED - 0.05, lineups={24: T.enum("S1", ["a", "b", "c"])},
                                 choices={24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(ep["outcome"], EP.DELIVERED)


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:      # the harness only, not its tests twice
    setattr(TheRoom, _name, None)


if __name__ == "__main__":
    unittest.main()
