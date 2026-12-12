#!/usr/bin/env python3
"""THE OUT EDGE ASKED THREE TIMES BEFORE SEALING (the execution owner, 11 Dec 2026 19:50 ET, item 1: "ask it 3 times, the
cut is complete only if all 3 say complete; a split is recorded and the clip is not sealed, so what reaches the render
is a cut the checker agrees on every time"). The render asks ruling 162 (1)'s question again on its own decode, and on
11 Dec one identical re-ask of three (build 211's clip_02) answered NOT complete where it had answered complete.
Offline: pipeline/out_edge.py's own ask() and pool() with test_ruling_162's word-timed source and fake router (the
integrator's real owner_rules question); the seal's use of it through test_m1_seal's world."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "tests", "package"))
import test_ruling_162 as R  # noqa: E402  (puts pipeline/ on the path; its fake router and the afd8977d case)

OE, P = R.OE, R.P
YES, NO = R.YES, R.NO_NONE


class TheThreeAsks(unittest.TestCase):
    def test_three_completes_seal_it_each_seed_a_real_ask_and_the_answer_is_kept_for_three(self):
        src, m, sources = R.case(k1=2)
        r, cache = R.Fake(YES, YES, YES), {}
        v = OE.ask(r, m, src, cache, votes=3)
        self.assertEqual([c["seed"] for c in r.calls], [7, 11, 13])        # 7, the render's own, first
        self.assertEqual((v["complete"], v["measured"], v["votes"]), (True, True, [True, True, True]))
        self.assertFalse(v.get("split"))
        again = R.Fake()
        self.assertTrue(OE.ask(again, m, src, cache, votes=3)["cached"])   # the three-ask answer, kept
        self.assertEqual(again.calls, [])
        kept, rec = OE.pool(R.Fake(YES, YES, YES), [m], sources, R.CTX, votes=3)
        self.assertEqual(([k["moment_id"] for k in kept], rec["votes"]), ([m["moment_id"]], {m["moment_id"]:
                                                                                             [True, True, True]}))
        self.assertEqual(set(kept[0]["out_edge"]), {"complete", "why", "backend", "measured", "version", "sha256"})

    def test_a_split_is_recorded_and_the_clip_is_not_sealed(self):
        src, m, sources = R.case(k1=2)
        for answers in ((YES, NO, YES), (NO, YES, YES), (YES, YES, NO)):
            v = OE.ask(R.Fake(*answers), m, src, {}, votes=3)
            self.assertEqual((v["complete"], v["finishes_at"], v["split"]), (False, None, True), answers)
            self.assertTrue(v["why"].startswith("SPLIT: the same question answered complete 2 of 3 times"), v["why"])
            kept, rec = OE.pool(R.Fake(*answers), [m], sources, R.CTX, votes=3, admit=lambda x: (True, None))
            self.assertEqual(kept, [])                                     # never sealed, never extended
            self.assertTrue(rec["refused"][m["moment_id"]].startswith("SPLIT"))
            self.assertEqual(rec["votes"][m["moment_id"]], [a is YES for a in answers])
            self.assertEqual(rec["extended"], {})

    def test_three_not_completes_are_the_first_answer_as_before(self):
        src, m, sources = R.case()
        v = OE.ask(R.Fake(R.NO0, R.NO0, R.NO0), m, src, {}, votes=3)
        self.assertEqual((v["complete"], v["finishes_at"], v.get("split")), (False, 0, None))

    def test_a_one_ask_answer_never_stands_for_three(self):
        src, m, sources = R.case(k1=2)
        cache = {}
        OE.ask(R.Fake(YES), m, src, cache)                                 # today's single ask, cached
        r = R.Fake(YES, NO, YES)
        v = OE.ask(r, m, src, cache, votes=3)
        self.assertEqual((len(r.calls), v["complete"], v.get("cached")), (3, False, False))

    def test_one_unanswered_ask_is_unverified_never_cached_and_stops_the_asking(self):
        src, m, sources = R.case(k1=2)
        cache, r = {}, R.Fake(YES, P.ProviderError("every back-end unavailable"), YES)
        v = OE.ask(r, m, src, cache, votes=3)
        self.assertEqual((v["measured"], v["complete"], len(r.calls), cache), (False, None, 2, {}))
        kept, rec = OE.pool(R.Fake(YES, P.ReplayMiss("not recorded")), [m], sources, R.CTX, votes=3)
        self.assertEqual((kept, list(rec["unverified"]), rec["refused"]), ([], [m["moment_id"]], {}))

    def test_every_other_caller_still_asks_once(self):
        src, m, sources = R.case(k1=2)
        r = R.Fake(YES)
        self.assertTrue(OE.ask(r, m, src, {})["complete"])
        self.assertEqual([c["seed"] for c in r.calls], [7])


class TheSealAsksThree(unittest.TestCase):
    def test_the_m1_seal_passes_three_votes_to_the_out_edge(self):
        import test_m1_seal as S
        seen = []
        orig = S.World.out_edge

        def spy(self, router, ms, sources, ctx, **k):
            seen.append(k.get("votes"))
            return orig(self, router, ms, sources, ctx, **k)
        with unittest.mock.patch.object(S.World, "out_edge", spy):
            res = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(
                unittest.defaultTestLoader.loadTestsFromName("test_m1_seal.TheManifestIsTheOnlyAuthority.test_a_clean_run_seals_exactly_the_manifest"))
        self.assertTrue(res.wasSuccessful(), res.failures + res.errors)
        self.assertTrue(seen and all(x == 3 for x in seen), seen)


import unittest.mock  # noqa: E402

if __name__ == "__main__":
    unittest.main()
