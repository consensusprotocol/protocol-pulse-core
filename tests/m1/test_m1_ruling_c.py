"""THE OWNER'S RULING C (PBX, 11 Dec 2026 00:55 ET: "Why don't you fix it then?"; docs/m1/OWNER_RULES_2026-12-11.md):
the ledger stop a call abandoned at its deadline set clears ITSELF when that call's late answer is booked at the vendor's
own reported cost with nothing held, and the ledger records who cleared it and why
(pipeline/providers.Router._clear_after_late). It stays stopped, the owner's step, when no answer ever arrives, when the
cost is unreported, when anything is still held, when the bill is above its reservation, or when the stop has any other
cause. Offline: the vendor is a stub, the ledger a temporary file, no socket (test_ceiling's own fixtures)."""
import os
import time
import unittest

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
import providers as P
import spend_ceiling as SC
from test_ceiling import GROK, Tmp, setUpModule, tearDownModule  # noqa: F401  (the module's socket block)


class TheLateAnswer(Tmp):
    def abandoned(self, usage=None, raise_late=None, sleep=1.0):
        """One GROK call abandoned at a 0.3 s deadline; its answer comes back late with `usage` (or raises)."""
        r = self.router()
        late = []

        def complete(prompt, max_tokens, seed, system=None):
            time.sleep(sleep)
            late.append(1)
            if raise_late is not None:
                raise raise_late
            return '{"ok": true}', dict(usage if usage is not None else {"in": 10, "out": 10, "usd_reported": 0.011}), 0.1
        r.backends[GROK].complete = complete
        with self.assertRaises(P.ProviderError):
            r.call("coherence_verdict", "x" * 3000, 1200, 7, deadline_s=0.3)
        st = SC.status(self.path)
        self.assertTrue(st["stop"])                                     # abandoned: stopped, its reservation kept
        self.assertGreater(st["held"], 0.0)
        return r, late

    def wait(self, late, n=1):
        end = time.time() + 10
        while len(late) < n and time.time() < end:
            time.sleep(0.05)
        time.sleep(0.4)                                                  # the late answer's booking, after it

    def test_booked_at_the_vendors_figure_with_nothing_held_the_stop_clears_itself_and_says_why(self):
        r, late = self.abandoned()
        self.wait(late)
        st, d = SC.status(self.path), SC.read(self.path)
        self.assertEqual((st["stop"], st["held"]), (None, 0.0))
        self.assertAlmostEqual(st["spent"], 0.011, places=6)             # the vendor's own figure, counted
        c = d["stops_cleared"][-1]
        self.assertEqual(c["ruling"], "C")
        self.assertIn("ruling C", c["cleared_by"])
        self.assertIn("$0.011000", c["cleared_why"])
        self.assertIn("abandoned at its 0.3 s deadline", c["why"])       # the stop it cleared, kept whole
        self.assertTrue(any("RULING C" in n for n in r.notices))
        SC.reserve(GROK, 0.01, path=self.path)                           # paid calls go again

    def test_must_fail_an_unreported_cost_keeps_the_stop(self):
        r, late = self.abandoned(usage={"in": 10, "out": 10})
        self.wait(late)
        st = SC.status(self.path)
        self.assertTrue(st["stop"])                                      # booked at an estimate: the owner's step
        self.assertEqual(st["held"], 0.0)
        self.assertNotIn("stops_cleared", SC.read(self.path))

    def test_must_fail_no_answer_keeps_the_stop_and_the_reservation(self):
        r, late = self.abandoned(raise_late=RuntimeError("the connection dropped"))
        self.wait(late)
        st = SC.status(self.path)
        self.assertTrue(st["stop"])
        self.assertGreater(st["held"], 0.0)                              # the cost is unknown: still counted

    def test_must_fail_a_bill_above_its_reservation_keeps_the_stop(self):
        r, late = self.abandoned(usage={"in": 10, "out": 10, "usd_reported": 4.0})
        self.wait(late)
        self.assertTrue(SC.status(self.path)["stop"])

    def test_must_fail_anything_else_held_keeps_the_stop(self):
        r, late = self.abandoned(sleep=1.5)
        d = SC.read(self.path)                                           # another call in flight, reserved before
        d["reserved"][f"{os.getpid()}:another"] = 0.02                   # the stop (this process: never a dead key)
        SC.write(self.path, d)
        self.wait(late)
        st = SC.status(self.path)
        self.assertTrue(st["stop"])
        self.assertAlmostEqual(st["held"], 0.02, places=6)


class TheRuleItself(Tmp):
    """_clear_after_late on a ledger stopped for each other cause: never cleared."""

    def stopped(self, key, why="a process ended before it settled"):
        d = SC.read(self.path)
        d["stop"] = {"why": why, "at": "2026-11-25T15:00:00Z", "key": key}
        SC.write(self.path, d)

    def ab(self, r, key):
        return {"backend": r.backends[GROK], "role": "coherence_verdict", "usd": 0.05, "kept": key, "deadline_s": 96.5,
                "t0": time.time(), "max_out": 1200, "basis": "kept (R1)"}

    def test_must_fail_a_stop_of_another_cause_or_another_call_never_clears(self):
        r = self.router()
        self.stopped("4122027:dead")
        self.assertFalse(r._clear_after_late(self.ab(r, "9:mine"), {"usd_reported": 0.01}, 0.05))
        self.assertTrue(SC.status(self.path)["stop"])

    def test_must_fail_with_no_stop_key_or_no_held_figure_nothing_clears(self):
        r = self.router()
        self.stopped(None, why="a production build or render is running")
        self.assertFalse(r._clear_after_late(self.ab(r, None), {"usd_reported": 0.01}, 0.05))
        self.stopped("9:mine")
        self.assertFalse(r._clear_after_late(self.ab(r, "9:mine"), {"usd_reported": 0.01}, None))
        self.assertFalse(r._clear_after_late(self.ab(r, "9:mine"), {"usd_reported": "0.01"}, 0.05))
        self.assertTrue(SC.status(self.path)["stop"])

    def test_the_one_case_it_covers(self):
        r = self.router()
        self.stopped("9:mine", why="a xai:grok call was abandoned at its 96.5 s deadline: its cost is unknown")
        self.assertTrue(r._clear_after_late(self.ab(r, "9:mine"), {"usd_reported": 0.01}, 0.05))
        self.assertFalse(SC.status(self.path)["stop"])
        self.assertEqual(SC.read(self.path)["stops_cleared"][-1]["key"], "9:mine")


if __name__ == "__main__":
    unittest.main()
