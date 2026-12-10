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
from m1 import episode as EP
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

    def test_it_asks_the_lock_then_step_a_then_the_out_edge_and_the_visual_check_on_what_passed(self):
        w = T.World(fail={"c1": ("step_a", "FAIL")}, lock={"a1": "hold"})
        got, run, calls = self.screen(w)
        st = {x["moment_id"]: (x["status"], x["stage"]) for x in got.values()}
        self.assertEqual(st["h1"], ("PASS", "screen"))
        self.assertEqual(st["c1"], ("FAIL", "step A, first family"))
        self.assertEqual(st["a1"], ("FAIL", "lock"))
        self.assertEqual(st["c2"][0], "PASS")
        self.assertNotIn("a1", w.asked["step_a"])                  # held at the lock: step A never asked
        self.assertEqual(sorted(w.asked["out_edge"]), ["a2", "c2", "h1", "h2"])   # 10 Dec 03:30 ET (item 1): every
        self.assertEqual(sorted(w.asked["visual"]), ["c2", "h1"])  # candidate that passed; the visual check on each
        self.assertEqual(w.asked["value"], [])                     # slot's first that passed, nothing for slot 1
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
        self.assertNotIn("c2", w.asked["out_edge"])                # refused before them: neither is asked of it
        self.assertNotIn("c2", w.asked["visual"])
        self.assertIn("a2", w.asked["visual"])                     # its slot's next candidate is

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


class TheSealOnlyChecksInTheScreen(unittest.TestCase):
    """THE EXECUTION OWNER, 10 Dec 2026 03:30 ET, item 1: "the seal-only checks are now the wall ... bring what can be
    known earlier into ... the screen, by the audit's rules (exact span, sheet hash, crop, format, rule version; unknown
    never a refusal; recorded verdicts first)". The screen asks the seal's own out edge (ruling 162 (1)) of every
    candidate it passed, then the visual check (ruling 93, and ruling 70 for an opener) per slot in order, at most
    episode.VISUAL_PER_SLOT paid, stopping at the first pass; a recorded verdict whose contact sheet is on disk with the
    very bytes judged is used and nothing is paid."""

    def screen(self, world, run_hook=None):
        [p.start() for p in world.patches()]
        self.addCleanup(mock.patch.stopall)
        run, calls = run_of(world, T.manifest(), T.pool())
        if run_hook:
            run_hook(run)
        return run.screen(), run

    @staticmethod
    def st(got):
        return {x["moment_id"]: (x["status"], x["stage"]) for x in got.values()}

    def test_a_ruling_93_block_refuses_the_cut_and_the_slot_s_next_candidate_is_asked(self):
        w = T.World(fail={"c1": ("visual", "FAIL")})
        got, run = self.screen(w)
        st = self.st(got)
        self.assertEqual(st["c1"], ("FAIL", "the visual check"))
        self.assertIn("9:16 crop would cut through mid-word", got["1.0"]["why"])
        self.assertEqual(got["1.1"]["visual"], "PASS")
        self.assertEqual([x for x in w.asked["visual"] if x in ("c1", "a1")], ["c1", "a1"])
        rf = {x["cut"]: x["scope"] for x in EP.refusals_of(self.folder(run, got))}
        self.assertEqual(rf, {"c1": "any"})                        # a visual refusal refuses the cut in every role

    def test_at_most_the_slot_s_limit_is_paid_and_the_rest_wait_for_the_seal(self):
        w = T.World(fail={"c1": ("visual", "FAIL")})
        with mock.patch.object(EP, "VISUAL_PER_SLOT", 1):
            got, run = self.screen(w)
        self.assertEqual(self.st(got)["a1"], ("PASS", "screen"))   # never asked: not refused, no visual record
        self.assertNotIn("a1", w.asked["visual"])
        self.assertNotIn("visual", got["1.1"])

    def test_an_openers_third_person_refuses_it_as_an_opener_only(self):
        w = T.World(fail={"h1": ("visual", "HOOK"), "c1": ("visual", "HOOK")})
        got, run = self.screen(w)
        st = self.st(got)
        self.assertEqual(st["h1"], ("FAIL", "the hook"))           # ruling 70: the opener's own check
        self.assertEqual(st["c1"][0], "PASS")                      # a supporting clip may show the third person
        rf = {x["cut"]: x["scope"] for x in EP.refusals_of(self.folder(run, got))}
        self.assertEqual(rf, {"h1": "opener"})

    def test_an_out_edge_refusal_is_refused_before_any_visual_is_paid(self):
        w = T.World(fail={"h1": ("out_edge", "FAIL")})
        got, run = self.screen(w)
        self.assertEqual(self.st(got)["h1"], ("FAIL", "the out edge"))
        self.assertNotIn("h1", w.asked["visual"])
        self.assertIn("h2", w.asked["visual"])
        self.assertEqual(got["0.1"]["out_edge"], "PASS")

    def test_no_answer_is_unmeasured_never_a_refusal(self):
        w = T.World(fail={"h1": ("out_edge", "UNMEASURED"), "c1": ("visual", "UNMEASURED")})
        got, run = self.screen(w)
        st = self.st(got)
        self.assertEqual(st["h1"], ("UNMEASURED", "the out edge"))
        self.assertEqual(st["c1"], ("UNMEASURED", "the visual check"))
        self.assertIn("a1", w.asked["visual"])                     # the slot's next candidate is asked
        self.assertEqual(EP.refusals_of(self.folder(run, got)), [])

    def test_a_recorded_verdict_on_the_very_sheet_bytes_is_used_and_nothing_is_paid(self):
        import visual_pin as VP
        w = T.World()

        def seed(run, data=b"the judged sheet"):
            os.makedirs(os.path.join(run.work_dir, "visual"), exist_ok=True)
            with open(os.path.join(run.work_dir, "visual", "c1.jpg"), "wb") as f:
                f.write(data)
            m = run.by_id["c1"]
            run.vcache[VP.key(m)] = {**w.visual(None, m, None, None), "sheet": {
                "name": "c1.jpg", "sha256": __import__("hashlib").sha256(b"the judged sheet").hexdigest()}}
            w.asked["visual"].clear()
        got, run = self.screen(w, seed)
        self.assertNotIn("c1", w.asked["visual"])                  # recorded, its sheet's bytes on disk: free
        self.assertEqual(got["1.0"]["visual"], "PASS")
        self.assertEqual(got["1.0"]["visual_record"]["usd"], 0.0)
        w2 = T.World()
        got2, run2 = self.screen(w2, lambda r: seed(r, b"other bytes"))
        self.assertIn("c1", w2.asked["visual"])                    # another sheet: the verdict is never reused

    def test_the_screens_answers_become_evidence_for_the_exact_cut(self):
        w = T.World(fail={"c1": ("visual", "FAIL")})
        got, run = self.screen(w)
        ev = EP.evidence_of(self.folder(run, got))
        self.assertIn({"check": "visual", "verdict": "FAIL", "after": None, "codes": []}, ev["c1"])
        self.assertIn({"check": "visual", "verdict": "PASS", "after": None, "codes": []}, ev["h1"])
        self.assertIn({"check": "out_edge", "verdict": "PASS", "after": None, "codes": []}, ev["h1"])

    @staticmethod
    def folder(run, got):
        """The screen's folder as main() leaves it: SCREEN.json and M1_RECORD.json."""
        with open(os.path.join(run.out, "SCREEN.json"), "w") as f:
            json.dump({"now": T.NOW.isoformat(), "candidates": got}, f, default=str)
        with open(os.path.join(run.out, "M1_RECORD.json"), "w") as f:
            json.dump({"now": T.NOW.isoformat(), "run": run.rec}, f, default=str)
        return run.out


class TheRecordedCaches(unittest.TestCase):
    """seal_manifest.recorded_caches: the record frozen at the run's clock, never this run's own folder, never an
    unmeasured answer; the newest folder's verdict first."""

    def test_frozen_at_the_clock(self):
        from datetime import datetime, timezone
        root = tempfile.mkdtemp(prefix="m1_records_")
        self.addCleanup(__import__("shutil").rmtree, root, True)

        def folder(name, cache):
            os.makedirs(os.path.join(root, name))
            with open(os.path.join(root, name, "VISUAL_CACHE.json"), "w") as f:
                json.dump(cache, f)
        folder("seal_20261209T010000Z", {"k1": {"measured": True, "v": "old"}, "k2": {"measured": True, "v": "a"}})
        folder("screen_20261209T020000Z", {"k1": {"measured": True, "v": "new"}, "k3": {"measured": False}})
        folder("seal_20261210T030000Z", {"k4": {"measured": True, "v": "later"}})
        folder("seal_20261209T015900Z", {"k5": {"measured": True, "v": "mine"}})
        now = datetime(2026, 12, 10, 2, 0, tzinfo=timezone.utc)
        got = SM.recorded_caches(root, "visual", now, here=os.path.join(root, "seal_20261209T015900Z"))
        self.assertEqual({k: v["v"] for k, v in got.items()}, {"k1": "new", "k2": "a"})


class TheFreeEdge(unittest.TestCase):
    """seal_manifest.edge_free: the out edge's free part from the transcript and the window record (nothing asked)."""

    def test_facts(self):
        import types
        src = types.SimpleNamespace(sentences=[(0, 3), (4, 9), (10, 14), (15, 20)], tokens=[], window=None)
        m = {"moment_id": "x", "sentences": [1, 1], "words": [4, 9]}
        with mock.patch("context_integrity.source_for", lambda m_, s_: src):
            self.assertEqual(SM.edge_free(m, {}), {"ends_sentence": True, "window": False, "extendable": True,
                                                   "next": 2})
            src.window = {"start_s": 0}
            self.assertEqual(SM.edge_free(m, {})["extendable"], False)
            self.assertEqual(SM.edge_free(dict(m, words=[4, 7]), {})["ends_sentence"], False)
        self.assertIsNone(SM.edge_free(m, {}))                     # no word record here: unknown



class TheSealUsesTheScreensVisual(unittest.TestCase):
    """The seal's own visual check (ask_clip) uses a recorded verdict on the very sheet bytes judged (the screen's, in
    the shared work folder): the clip is not asked again and nothing is paid twice."""

    def test_the_seal_does_not_pay_twice(self):
        import hashlib
        import visual_pin as VP
        w = T.World()
        out = tempfile.mkdtemp(prefix="m1_seal_rec_")
        ctx = E.Context(T.NOW, PS.REG)
        [p.start() for p in w.patches()]
        self.addCleanup(mock.patch.stopall)
        run = SM.Run(T.manifest(), w.router, T.pool(), {}, ctx, [], out, out, w.lock_check, lambda *_: None)
        os.makedirs(os.path.join(out, "visual"), exist_ok=True)
        with open(os.path.join(out, "visual", "c1.jpg"), "wb") as f:
            f.write(b"judged")
        run.vcache[VP.key(run.by_id["c1"])] = {**w.visual(None, run.by_id["c1"], None, None), "sheet": {
            "name": "c1.jpg", "sha256": hashlib.sha256(b"judged").hexdigest()}}
        w.asked["visual"].clear()
        try:
            run.run()
        except SM.Stop:
            pass
        self.assertNotIn("c1", w.asked["visual"])
        self.assertIn("h1", w.asked["visual"])
