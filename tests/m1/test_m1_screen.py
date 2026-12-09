"""The execution owner's corrections of 3 Dec 2026 inside the seal driver (m1/seal_manifest.py), on test_m1_seal's
stubbed world (every paid producer and the lock stubbed; the real seal path between them). Held: C, the shortlist screen
(Run.screen) asks only the free rules, the render's lock (each opener candidate first in its own request) and step A's
first family, step A only on what the lock passed, and never seals; B, a channel plays twice only when the manifest
records the supply exception, and then only the opener's channel once more: two supporting clips from one channel are
still refused (the release's edl_rules R5, fail closed). Sockets are blocked (tests/m1/conftest.py)."""
import glob
import itertools
import json
import os
import tempfile
import threading
import unittest
from unittest import mock

import eligibility as E
import proof_saved_runs as PS

from m1 import seal_manifest as SM
import test_m1_seal as T                       # the stubbed world of the seal's own tests
import lock_precheck as LP                     # the builder's (pipeline/ on the path through test_m1_seal)

WHY = "the owner, PBX 3 Dec 2026 00:59 ET: two channels when the material justifies it (test)"


def run_of(world, man, moments):
    out = tempfile.mkdtemp(prefix="m1_screen_")
    ctx = E.Context(T.NOW, PS.REG)
    calls = []

    def lock(segs):
        calls.append([m["moment_id"] for m in segs])
        return world.lock_check(segs)
    run = SM.Run(man, world.router, moments, {}, ctx, [], out, out, lock, lambda *_: None)
    return run, calls


class TheScreen(unittest.TestCase):
    def screen(self, world, man=None, moments=None):
        ps = [p.start() for p in world.patches()]
        self.addCleanup(mock.patch.stopall)
        run, calls = run_of(world, man or T.manifest(), moments or T.pool())
        return run.screen(), run, calls

    def test_it_asks_the_lock_then_step_a_on_what_the_lock_passed_and_nothing_else(self):
        w = T.World(fail={"c1": ("step_a", "FAIL")}, lock={"a1": "hold"})
        got, run, calls = self.screen(w)
        st = {x["moment_id"]: (x["status"], x["stage"]) for x in got.values()}
        self.assertEqual(st["h1"], ("PASS", "screen"))
        self.assertEqual(st["c1"], ("FAIL", "step A, first family"))
        self.assertEqual(st["a1"], ("FAIL", "lock"))
        self.assertEqual(st["c2"][0], "PASS")
        self.assertNotIn("a1", w.asked["step_a"])                  # held at the lock: step A never asked
        self.assertEqual(w.asked["visual"], [])                    # nothing past step A is asked
        self.assertEqual(w.asked["value"], [])
        self.assertEqual(sorted(c[0] for c in calls), ["h1", "h2"])   # each opener candidate first in its own request
        self.assertEqual(run.rec["screen"], got)
        self.assertEqual(run.rec["lineups"], [])                   # no line-up was ever built: nothing sealed

    def test_a_span_the_second_listen_cannot_cut_fails_at_the_screen_and_nothing_more_is_asked(self):
        w = T.World()
        real = w.truth

        def truth(router, m, work_dir, cache):
            t = real(router, m, work_dir, cache)
            return dict(t, edges={"cuttable": m["moment_id"] != "c2", "in": {"why": "the recogniser runs on into the "
                                                                                    "clip"}, "out": {"why": "ok"}})
        w.truth = truth
        got, run, calls = self.screen(w)
        st = {x["moment_id"]: (x["status"], x["stage"]) for x in got.values()}
        self.assertEqual(st["c2"], ("FAIL", "the second listen"))
        self.assertEqual(st["c1"][0], "PASS")
        self.assertEqual(w.asked["visual"], [])

    def test_an_unanswered_lock_is_unmeasured_never_a_pass(self):
        w = T.World(lock={"c2": "error"})
        got, run, calls = self.screen(w)
        st = {x["moment_id"]: x["status"] for x in got.values()}
        self.assertEqual(st["c2"], "UNMEASURED")
        self.assertNotIn("c2", w.asked["step_a"])

    def test_a_free_rule_refusal_is_recorded_and_never_asked(self):
        ms = T.pool()
        ms[5] = T.moment("h2", "BE", "vidhook0002", 16.0, age_h=500.0)     # far outside the window
        w = T.World()
        got, run, calls = self.screen(w, moments=ms)
        st = {x["moment_id"]: (x["status"], x["stage"]) for x in got.values()}
        self.assertEqual(st["h2"], ("FAIL", "free rules"))
        self.assertNotIn("h2", w.asked["step_a"])
        self.assertNotIn("h2", w.asked["lock"])


    def test_two_moments_of_one_video_never_share_a_lock_request_near_or_far(self):
        for start in (2000.0, 123.0):                             # a1 on c1's video 31 minutes later (build 192), then
            with self.subTest(start=start):                       # 7 s after it (build 196)
                ms = T.pool()
                ms[3] = dict(ms[3], video_id=ms[1]["video_id"], channel_id=ms[1]["channel_id"],
                             channel_name=ms[1]["channel_name"], start=start, end=start + 15.5)
                w = T.World()
                got, run, calls = self.screen(w, moments=ms)
                reqs = run.rec["screen_lock_requests"]
                for r in reqs:                                    # the service's window is the segment's own span
                    vids = [sg["video_id"] for sg in r]
                    self.assertEqual(len(vids), len(set(vids)), r)
                where = {sg["key"]: n for n, r in enumerate(reqs) for sg in r}
                self.assertNotEqual(where["1.0"], where["1.1"])    # c1 and a1 never in one request
                self.assertEqual([r[0]["key"] for r in reqs].count("0.0") + [r[0]["key"] for r in reqs].count("0.1"),
                                 len(reqs))                        # every request led by an opener candidate

    def test_two_moments_of_one_video_seconds_apart_are_both_read_back_from_the_lock(self):
        """Build 196: the REAL lock_precheck.check against a stub service that files each answer as the release's
        lock service does (one entry a segment, under the window it acquired for the segment's video in the request:
        [min start, max end] over that video's segments there). c1 and its alternate a1 on one video 7 s apart."""
        req, res = tempfile.mkdtemp(prefix="m1_lockreq_"), tempfile.mkdtemp(prefix="m1_lockres_")
        guard, filed, n = threading.Lock(), [], itertools.count(1)

        def serve():
            with guard:
                for p in sorted(glob.glob(os.path.join(req, "*.json"))):
                    with open(p) as f:
                        r = json.load(f)
                    for s in r["segments"]:
                        mine = [x for x in r["segments"] if x["video_id"] == s["video_id"]]
                        e = {"request_id": r["request_id"], "video_id": s["video_id"], "start": s["start"],
                             "end": s["end"], "role": s["role"],
                             "window": [min(x["start"] for x in mine), max(x["end"] for x in mine)],
                             "approved_text": s["approved_text"], **{k: s.get(k) for k in LP.TRIM},
                             "outcome": "no_difference", "reason": None, "rules": LP.RULES,
                             "at": T.NOW.strftime("%Y-%m-%dT%H:%M:%SZ")}
                        path = LP.result_file(s, res)
                        old = json.load(open(path)) if os.path.exists(path) else []
                        with open(path, "w") as f:
                            json.dump(old + [e], f)
                        filed.append(e)
                    os.replace(p, p + ".answered")

        def lock(segs):                                # each poll lets the service answer the queue
            t = itertools.count()
            return LP.check(segs, f"t.{next(n)}", requests_dir=req, results_dir=res, timeout_s=5.0, poll_s=1.0,
                            clock=lambda: float(next(t)), sleep=lambda s: serve(), log=lambda *a: None)
        ms = T.pool()
        ms[3] = dict(ms[3], video_id=ms[1]["video_id"], channel_id=ms[1]["channel_id"],
                     channel_name=ms[1]["channel_name"], start=123.0, end=138.5)
        w = T.World()
        w.lock_check = lock
        got, run, calls = self.screen(w, moments=ms)
        st = {x["moment_id"]: (x["status"], x["stage"], x["why"]) for x in got.values()}
        self.assertEqual(st["c1"][:2], ("PASS", "screen"), st["c1"])
        self.assertEqual(st["a1"][:2], ("PASS", "screen"), st["a1"])
        self.assertFalse([k for k, v in st.items() if v[1] == "lock"], st)   # every answer read back
        self.assertTrue(filed)
        for e in filed:                                # every answer made on the segment's own span (the render's)
            self.assertEqual(e["window"], [e["start"], e["end"]], e)

    def test_lock_groups_put_one_segment_a_video_in_each_request_and_leave_what_no_opener_can_lead(self):
        span = {"h": ("vH", 10.0, 20.0), "a": ("vA", 100.0, 115.0), "b": ("vA", 130.0, 145.0),
                "c": ("vA", 900.0, 915.0), "d": ("vH", 3000.0, 3010.0)}.get
        groups, left = SM.lock_groups(["h"], ["a", "b", "c", "d"], span)
        self.assertEqual(groups, [["h", "a"], ["h", "b"], ["h", "c"]])   # a, b and c: one video, three requests; d
        self.assertEqual(left, ["d"])                              # is on the only opener's video: never asked here
        groups, left = SM.lock_groups(["h", "h2"], ["d"], {**{"h2": ("vX", 1.0, 9.0)},
                                                            **{k: span(k) for k in "hd"}}.get)
        self.assertEqual((groups, left), ([["h"], ["h2", "d"]], []))


class TheSealsOwnLock(unittest.TestCase):
    def test_the_seal_asks_its_line_up_one_segment_a_video_even_across_replacement_rounds(self):
        w = T.World(fail={"c1": ("step_a", "FAIL")}, lock={"c2": "hold"})
        asked = []
        real = w.lock_check

        def lock(segs):
            asked.append([m["video_id"] for m in segs])
            return real(segs)
        w.lock_check = lock
        pk, run, stop = T.drive(w)
        self.assertTrue(len(asked) >= 2, asked)                  # the replacement rounds asked again
        for vids in asked:
            self.assertEqual(len(vids), len(set(vids)), vids)     # never two segments of one video: one-clip windows


class TheSupplyException(unittest.TestCase):
    def pool_with(self, c2_channel):
        ms = T.pool()
        ms[2] = T.moment("c2", c2_channel, "vidclip0009", 15.0)
        return ms

    def test_without_it_the_openers_channel_never_plays_twice(self):
        pk, run, stop = T.drive(T.World(), moments=self.pool_with("BM"))      # c2 from the opener's channel
        self.assertIsNone(stop, stop)
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "c1", "a2"])

    def test_with_it_the_openers_channel_plays_once_more_and_the_package_says_why(self):
        pk, run, stop = T.drive(T.World(), man=T.manifest(supply_exception=WHY), moments=self.pool_with("BM"))
        self.assertIsNone(stop, stop)
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "c1", "c2"])
        self.assertEqual(pk["supply_exception"], WHY)
        ok, why = SM.m1_shape(pk)
        self.assertTrue(ok, why)

    def test_even_with_it_two_supporting_clips_never_share_a_channel(self):
        pk, run, stop = T.drive(T.World(), man=T.manifest(supply_exception=WHY), moments=self.pool_with("BS"))
        self.assertIsNone(stop, stop)
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "c1", "a2"])   # c1 is BS too: R5
        bad = dict(pk, segments=[dict(s) for s in pk["segments"]])
        bad["segments"][2]["channel_id"] = bad["segments"][1]["channel_id"]
        ok, why = SM.m1_shape(bad)
        self.assertFalse(ok)
        self.assertTrue(any("two supporting clips from one channel" in x for x in why), why)

    def test_the_manifest_states_it_or_does_not_carry_it(self):
        d = tempfile.mkdtemp(prefix="m1_man_")
        for value, ok in ((WHY, True), ("", False), ("  ", False)):
            p = os.path.join(d, "m.json")
            with open(p, "w") as f:
                json.dump(T.manifest(supply_exception=value), f)
            if ok:
                self.assertEqual(SM.read_manifest(p)["supply_exception"], WHY)
            else:
                with self.assertRaises(SM.ManifestError):
                    SM.read_manifest(p)


if __name__ == "__main__":
    unittest.main()
