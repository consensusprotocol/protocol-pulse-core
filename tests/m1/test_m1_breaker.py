"""Build 194 (8 Dec 2026): the vision back-end's breaker had been open since 3 Dec; the seal's first vision call took
its one trial and the other clips' parallel calls were refused ("its one trial call is in flight") and lost their
clips. Held, on a REAL breaker state file (pipeline/circuit_breaker.py) and the router's own breaker steps: a call whose
breaker trial is held by its OWN router waits for the trial's answer and then goes ahead; a trial held by another
router (another run) is still refused at once."""
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone

from m1 import launch as ML  # noqa: F401  (first: it puts pipeline/ and tests/package on the path)
import circuit_breaker as CB  # noqa: E402
import providers as P  # noqa: E402

NAME = "xai_vision:grok-4.7"


def router(path):
    r = object.__new__(P.Router)
    r.breakers, r.replay, r.notices, r.breaker_events = path, False, [], []
    r._own_trials, r._trial_lock = {}, threading.Lock()
    r._log_slow = lambda *a, **k: None
    return r


class TheOwnTrial(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_breaker_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "BREAKERS.json")
        past = (datetime.now(timezone.utc) - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(self.path, "w") as f:                 # open since 5 days, its window long over: a trial is due
            json.dump({"models": {NAME: {"misses": 0, "open_until": past, "trial_at": None, "trial_until": None,
                                         "opens": 1, "why": "returned more than 2x the cap it was sent"}},
                       "events": []}, f)

    def test_a_call_waits_for_its_own_routers_trial_then_goes_ahead(self):
        r = router(self.path)
        self.assertIsNone(r._breaker_allow("visual_check", NAME, 30))          # the first call takes the trial
        got = []
        t = threading.Thread(target=lambda: got.append(r._breaker_allow("visual_check", NAME, 30)))
        t.start()
        time.sleep(0.4)
        self.assertTrue(t.is_alive())                                         # it waits: never a lost clip
        r._breaker("visual_check", NAME, "answer", seconds=1.0, tokens=10, max_out=100)   # the trial answered
        t.join(5)
        self.assertEqual(got, [None])                                         # the breaker closed: it goes ahead

    def test_a_trial_held_by_another_run_is_still_refused_at_once(self):
        mine, theirs = router(self.path), router(self.path)
        self.assertIsNone(theirs._breaker_allow("visual_check", NAME, 30))     # another run holds the trial
        t0 = time.time()
        why = mine._breaker_allow("visual_check", NAME, 30)
        self.assertIn("trial call is in flight", why)
        self.assertLess(time.time() - t0, 1.0)

    def test_a_failed_own_trial_reopens_and_the_waiter_is_refused(self):
        r = router(self.path)
        self.assertIsNone(r._breaker_allow("visual_check", NAME, 30))
        got = []
        t = threading.Thread(target=lambda: got.append(r._breaker_allow("visual_check", NAME, 30)))
        t.start()
        time.sleep(0.3)
        r._breaker("visual_check", NAME, "miss", deadline_s=30, seconds=30)
        t.join(5)
        self.assertEqual(len(got), 1)
        self.assertIn("open until", got[0])


if __name__ == "__main__":
    unittest.main()
