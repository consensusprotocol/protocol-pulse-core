#!/usr/bin/env python3
"""pp-pathc STEP 6: the overshoot policy (pipeline/overshoot.py), each branch, through the router's own settle path in
ceiling mode (providers.Router._settle) on a temporary one ledger. The fixtures and the module guard (sockets and DNS
blocked, production's ledgers pointed at temporary files) are test_ceiling's own."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_ceiling as TC  # noqa: E402
import overshoot as OS  # noqa: E402
import spend_ceiling as SC  # noqa: E402

GROK = TC.GROK


def setUpModule():
    TC.setUpModule()


def tearDownModule():
    TC.tearDownModule()


class TheRule(unittest.TestCase):
    """decide() alone: every branch, and each limit at its edge."""
    base = dict(bill=0.110, reserved=0.100, run_booked=0.0, spent_after=0.50, held_after=0.0, limit=1.50,
                completion_reserve=0.87)

    def d(self, **kw):
        return OS.decide(**dict(self.base, **kw))

    def test_within_every_limit_it_is_booked(self):
        ok, why = self.d()
        self.assertTrue(ok, why)
        self.assertIn("booked $0.0100", why)

    def test_over_15_percent_stops(self):
        ok, why = self.d(bill=0.1151)
        self.assertFalse(ok)
        self.assertIn("at most 15%", why)
        self.assertTrue(self.d(bill=0.115)[0])                    # exactly 15 % is inside

    def test_over_3_cents_stops(self):
        ok, why = self.d(bill=0.2331, reserved=0.20)               # 16.6 % too; the $ rule alone:
        self.assertFalse(ok)
        ok, why = self.d(bill=0.4301, reserved=0.40)               # 7.5 %, $0.0301
        self.assertFalse(ok)
        self.assertIn("above $0.03", why)
        self.assertNotIn("15%", why)

    def test_the_run_total_over_10_cents_stops(self):
        ok, why = self.d(run_booked=0.095)
        self.assertFalse(ok)
        self.assertIn("above $0.10", why)
        self.assertTrue(self.d(run_booked=0.090)[0])

    def test_a_completion_reserve_that_no_longer_fits_stops(self):
        ok, why = self.d(spent_after=0.70)                          # 0.70 + 0.87 > 1.50
        self.assertFalse(ok)
        self.assertIn("completion reserve", why)
        self.assertTrue(self.d(spent_after=0.70, completion_reserve=0.0)[0])   # completing: no reserve to keep


class ThroughTheRouter(TC.Tmp):
    def setUp(self):
        super().setUp()
        self.addCleanup(os.environ.pop, OS.ENV, None)

    def call(self, factor=None, delta=None, booked=0.0, reserve=0.0, side=None):
        r = TC.Tmp.router(self)
        r.overshoot_booked = booked
        r.completion_reserve_usd = reserve
        seen = {}

        def complete(prompt, max_tokens, seed, system=None):
            res = list(SC.read(self.path)["reserved"].values())
            self.assertEqual(len(res), 1)
            seen["reserved"] = res[0]
            if side:
                side(r, res[0])
            bill = res[0] * factor if factor else res[0] + delta
            return '{"ok": true}', {"in": 10, "out": 10, "usd_reported": round(bill, 8)}, 0.1
        r.backends[GROK].complete = complete
        r.call("coherence_verdict", "x" * 3000, 1200, 7)
        return r, seen["reserved"], SC.read(self.path)

    def test_off_a_bill_above_its_reservation_stops_as_before(self):
        r, res, d = self.call(factor=1.05)
        self.assertTrue(d.get("stop"))
        self.assertNotIn("overshoot policy:", d["stop"]["why"])

    def test_on_a_small_overshoot_is_booked_the_backend_flagged_and_the_build_continues(self):
        os.environ[OS.ENV] = "1"
        r, res, d = self.call(factor=1.10)
        self.assertIsNone(d.get("stop"))
        self.assertTrue(d["overshoots"][-1]["booked"])
        self.assertAlmostEqual(r.overshoot_booked, round(res * 0.10, 6), places=6)
        self.assertIn(GROK, d.get("reserve_tripped") or {})            # its later reservations at list
        self.assertTrue(any(n.startswith("OVERSHOOT BOOKED") for n in r.notices))
        self.assertAlmostEqual(SC.spent(d), round(res * 1.10, 8), places=6)   # counted as billed
        r.call("coherence_verdict", "x" * 3000, 1200, 7)               # and the next paid call is made

    def test_on_too_large_a_share_stops(self):
        os.environ[OS.ENV] = "1"
        r, res, d = self.call(factor=1.20)
        self.assertTrue(d.get("stop"))
        self.assertIn("overshoot policy", d["stop"]["why"])
        self.assertFalse(d["overshoots"][-1]["booked"])

    def test_on_the_run_total_stops(self):
        os.environ[OS.ENV] = "1"
        r, res, d = self.call(factor=1.10, booked=0.0999)
        self.assertTrue(d.get("stop"))
        self.assertIn("above $0.10", d["stop"]["why"])

    def test_on_the_completion_reserve_stops(self):
        os.environ[OS.ENV] = "1"

        def reserve_fits_only_without_the_overshoot(r, res):          # the reserve exactly fit beside the call's
            r.completion_reserve_usd = SC.CAP_USD - res                 # reservation; with the overshoot it no longer does
        r, res, d = self.call(factor=1.10, side=reserve_fits_only_without_the_overshoot)
        self.assertTrue(d.get("stop"))
        self.assertIn("completion reserve", d["stop"]["why"])

    def test_it_never_clears_an_existing_stop(self):
        os.environ[OS.ENV] = "1"

        def other_program_stops(r, res):                               # another program's stop lands mid-call
            with SC.locked(self.path):
                led = SC.read(self.path)
                SC._stop(led, "another program's cost is unknown")
                SC.write(self.path, led)
        r, res, d = self.call(factor=1.10, side=other_program_stops)
        self.assertEqual(d["stop"]["why"], "another program's cost is unknown")
        self.assertEqual(d.get("overshoots") or [], [])                # nothing booked over a stop
        self.assertEqual(r.overshoot_booked, 0.0)


if __name__ == "__main__":
    unittest.main()
