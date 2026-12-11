#!/usr/bin/env python3
"""R5, THE CHAIN (the execution owner, 11 Dec 2026 12:55 ET), offline: the launches, the waits, the outcomes and the
room are stubs. A delivery starts the next attempt at once (the next build and episode number); three in a row end
the chain; any other outcome or a refused launch ends it; a day's room short of an episode's $2.45 waits for the next
spend day and goes on. The attempts' own limit is 30 (episode.ACCEPTANCE_MAX_ATTEMPTS)."""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1.tools import chain as C  # noqa: E402

T0 = datetime(2026, 12, 12, 2, 15, tzinfo=timezone.utc)          # 21:15 ET 11 Dec


class Clock:
    def __init__(self):
        self.t = T0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += timedelta(seconds=s)


def steps(outcomes, rooms=None, refuse_at=None, clock=None):
    launched = []
    rooms = list(rooms or [])

    def launch(b, e):
        launched.append((b, e))
        return (None, "REFUSED: the acceptance has had its 30 attempts") if b == refuse_at else (1000 + b, f"log{b}")
    return launched, {"launch": launch, "wait": lambda pid: None, "material": lambda: (True, {}),
                      "outcome": lambda b: (outcomes.pop(0), "delivery", "why", f"story {b}"),
                      "room": lambda now: rooms.pop(0) if rooms else 5.0,
                      "next_day": lambda now: now + timedelta(hours=20)}


class TheChain(unittest.TestCase):
    def test_each_delivery_starts_the_next_at_once_until_three_in_a_row(self):
        launched, st = steps(["DELIVERED", "DELIVERED", "DELIVERED"])
        rec = C.run(212, 1, say=lambda s: None, steps=st, clock=Clock())
        self.assertEqual(launched, [(212, 1), (213, 2), (214, 3)])
        self.assertIn("3 delivered in a row", rec["ended"])

    def test_any_other_outcome_ends_the_chain(self):
        launched, st = steps(["DELIVERED", "EDITORIAL ABSTENTION"])
        rec = C.run(212, 1, say=lambda s: None, steps=st, clock=Clock())
        self.assertEqual(launched, [(212, 1), (213, 2)])
        self.assertIn("ended EDITORIAL ABSTENTION", rec["ended"])

    def test_the_deliveries_before_count_toward_three(self):
        launched, st = steps(["DELIVERED"])
        rec = C.run(220, 3, before=2, say=lambda s: None, steps=st, clock=Clock())
        self.assertEqual(launched, [(220, 3)])
        self.assertIn("3 delivered in a row", rec["ended"])

    def test_a_short_room_waits_for_the_next_spend_day_then_goes_on(self):
        clk = Clock()
        launched, st = steps(["DELIVERED", "DELIVERED", "DELIVERED"], rooms=[5.0, 2.30, 5.0, 5.0])
        rec = C.run(212, 1, say=lambda s: None, steps=st, clock=clk, sleep=clk.sleep)
        self.assertEqual(launched, [(212, 1), (213, 2), (214, 3)])
        self.assertGreaterEqual(clk.t - T0, timedelta(hours=20))           # it waited for the next day
        self.assertEqual(rec["attempts"][1]["room"], 2.30)

    def test_a_refused_launch_ends_the_chain(self):
        launched, st = steps(["DELIVERED"], refuse_at=213)
        rec = C.run(212, 1, say=lambda s: None, steps=st, clock=Clock())
        self.assertIn("was refused", rec["ended"])

    def test_no_material_holds_without_spending_an_attempt_then_launches_when_there_is(self):
        clk = Clock()
        launched, st = steps(["DELIVERED", "DELIVERED", "DELIVERED"])
        seen = [(False, {"72": [0, 0]}), (True, {"72": [1, 0]})]
        st["material"] = lambda: seen.pop(0) if seen else (True, {})
        rec = C.run(214, 1, say=lambda s: None, steps=st, clock=clk, sleep=clk.sleep)
        self.assertEqual(launched[0], (214, 1))
        self.assertGreaterEqual(clk.t - T0, timedelta(seconds=C.HOLD_S))      # held once, then launched
        self.assertEqual(rec["attempts"][0]["material"], {"72": [0, 0]})

    def test_the_attempts_limit_is_thirty(self):
        from m1 import episode as EP
        self.assertEqual(EP.ACCEPTANCE_MAX_ATTEMPTS, 30)


if __name__ == "__main__":
    unittest.main()
