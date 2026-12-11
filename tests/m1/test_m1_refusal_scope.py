"""THE AUDIT'S FINDING A.2 (the execution owner, 9 Dec 2026 22:50 ET): a contextual refusal is scoped by the exact
cut, its role, the predecessor's word hash, the rule version and the reason. A support refused after A is unmeasured
after C; unknown predecessor words make the pair unmeasured, never refused; genuine unconditional refusals
(NOT_OWN_SINCERE, RETRACTION, a lock hold, the out edge, cuttability) stay global to the exact cut; the screen never
asks a support after a predecessor whose words the lock did not confirm. The acceptance case: support B after A and
after C, where only C supplies the referent. Nothing is asked (records written here; the screen on test_m1_seal's
stubbed world)."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
from m1 import episode as EP

A_TEXT = "Anthropic says it will restrict its models from breaking cryptography."
C_TEXT = "Developers have proposed a quantum-resistant signature scheme for Bitcoin."
B_TEXT = "This proposal is being taken very seriously by the people who built Bitcoin."


def cut(cid, text, video, channel, source=None, start=0.0, end=10.0):
    return {"id": cid, "source": source or cid, "video": video, "channel": channel, "start": start, "end": end,
            "s": end - start, "text": text}


A, C, B = cut("A", A_TEXT, "vA", "Chan A"), cut("C", C_TEXT, "vC", "Chan C"), cut("B", B_TEXT, "vB", "Chan B")
X = cut("X", "Institutions already support the upgrade plan.", "vX", "Chan X")
B2 = cut("B2", B_TEXT + " Really.", "vB", "Chan B", source="B", start=0.0, end=12.0)   # another cut of B's moment


def cand(mid, status, text, **checks):
    return {"moment_id": mid, "status": status, "spec": {"moment_id": mid, "channel": "C", "text": text},
            "checks": checks}


class TheScope(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_scope_a2_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def seal(self, name, cands):
        d = os.path.join(self.tmp, name)
        os.makedirs(d)
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"now": "2026-12-10T03:00:00+00:00", "run": {"candidates": cands, "lock": []}}, f)
        return d

    def index_of(self, d):
        return ED.refused_index({"moments": EP.refusals_of(d)})

    def test_support_b_refused_after_a_is_offered_after_c_the_audits_case(self):
        d = self.seal("seal_1", {"0.0": cand("A", "PASS", A_TEXT, step_a_first={"backend": "g", "fails": []}),
                                 "1.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g",
                                                                                 "fails": ["REFERENT_OUTSIDE"],
                                                                                 "after": "A"})})
        got = EP.refusals_of(d)
        self.assertEqual([(x["cut"], x["scope"], x["pred"]) for x in got], [("B", "after", ED.words_sha(A_TEXT))])
        idx = self.index_of(d)
        self.assertTrue(ED.lineup_refused([A, B, X], idx))          # after A: refused
        self.assertFalse(ED.lineup_refused([C, B, X], idx))         # after C (which supplies the referent): offered
        self.assertFalse(ED.is_refused(B, idx, "opener"))           # never judged alone: unmeasured as an opener
        self.assertFalse(ED.lineup_refused([C, X, B], idx))         # after X: unmeasured too

    def test_unknown_predecessor_words_make_the_pair_unmeasured_never_refused(self):
        d = self.seal("seal_1", {"1.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g",
                                                                                 "fails": ["CONDITION_OUTSIDE"],
                                                                                 "after": "Z"})})
        self.assertEqual(EP.refusals_of(d), [])                     # Z's words are nowhere in the record
        self.assertFalse(ED.is_refused(B, {}, "clip", None))
        idx = ED.refused_index({"moments": [{"cut": "B", "scope": "after", "pred": ED.words_sha(A_TEXT)}]})
        self.assertFalse(ED.is_refused(B, idx, "clip", None))      # the line-up's predecessor words unknown

    def test_an_unconditional_refusal_stays_global_to_the_exact_cut_only(self):
        d = self.seal("seal_1", {"1.0": cand("B", "FAIL", B_TEXT, step_a_first={
            "backend": "g", "fails": ["NOT_OWN_SINCERE", "REFERENT_OUTSIDE"], "after": "A"}),
            "0.0": cand("A", "PASS", A_TEXT, step_a_first={"backend": "g", "fails": []})})
        idx = self.index_of(d)
        self.assertTrue(ED.lineup_refused([C, B, X], idx))          # after any predecessor
        self.assertTrue(ED.is_refused(B, idx, "opener"))            # and as an opener
        self.assertFalse(ED.lineup_refused([C, B2, X], idx))        # never another cut of the same moment
        self.assertFalse(ED.is_refused(B2, idx, "opener"))

    def test_lock_holds_and_the_other_checks_refuse_the_exact_cut_in_every_role(self):
        for checks in ({"step_a_first": {"backend": "g", "fails": []}, "second_listen": {"ok": True},
                        "cuttable": False},
                       {"step_a_first": {"backend": "g", "fails": ["RETRACTION"], "after": "A"}},
                       {"step_a_first": {"backend": "g", "fails": []}, "second_listen": {"ok": True}, "cuttable": True,
                        "out_edge": {"refused": "runs on"}}):
            d = self.seal(f"seal_{len(os.listdir(self.tmp))}", {"1.0": cand("B", "FAIL", B_TEXT, **checks),
                                                                  "0.0": cand("A", "PASS", A_TEXT)})
            got = EP.refusals_of(d)
            self.assertEqual([(x["cut"], x["scope"]) for x in got], [("B", "any")], checks)

    def test_an_opener_only_refusal_refuses_the_exact_cut_as_an_opener_only(self):
        from m1 import owner_rulings as OR                              # judged under the owner's ruling A (11 Dec)
        d = self.seal("seal_1", {"0.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g",
                                                                                 "fails": ["REFERENT_OUTSIDE"],
                                                                                 "ruling_a": OR.RULING_A_ID})})
        idx = self.index_of(d)
        self.assertTrue(ED.is_refused(B, idx, "opener"))
        self.assertFalse(ED.lineup_refused([A, B, X], idx))         # as a support: asked after its predecessor

    def test_an_opener_only_refusal_from_before_the_owners_ruling_a_is_asked_again(self):
        d = self.seal("seal_1", {"0.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g",
                                                                                 "fails": ["REFERENT_OUTSIDE"]})})
        self.assertFalse(ED.is_refused(B, self.index_of(d), "opener"))   # no ruling_a: unmeasured, asked again
        d2 = self.seal("seal_2", {"0.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g", "fails": [
            "NOT_OWN_SINCERE", "REFERENT_OUTSIDE"]})})
        self.assertTrue(ED.is_refused(B, self.index_of(d2), "opener"))   # another code: refused as ever, any role

    def test_a_refusal_under_another_step_a_template_is_not_applied(self):
        now = EP.step_a_rule("A")
        self.assertTrue(now)
        for rule, kept in ((now, True), ("0123456789ab", False), (None, True)):
            d = self.seal(f"seal_{len(os.listdir(self.tmp))}", {
                "0.0": cand("A", "PASS", A_TEXT),
                "1.0": cand("B", "FAIL", B_TEXT, step_a_first={"backend": "g", "fails": ["REFERENT_OUTSIDE"],
                                                                "after": "A", "rule": rule})})
            self.assertEqual(bool(EP.refusals_of(d)), kept, rule)

    def test_the_launchers_slot_filter_and_the_fillers_judge_each_slot_after_the_clip_before_it(self):
        lu = {"lineups": [], "stories": {"S": {"playable": [B, X]}}, "tail_s": 0, "band": [0, 10 ** 6]}
        idx = ED.refused_index({"moments": [{"cut": "B", "scope": "after", "pred": ED.words_sha(A_TEXT)}]})
        with mock.patch.object(EP, "cut_index", lambda lu_: {c["id"]: c for c in (A, B, C, X)}), \
                mock.patch.object(EP, "CLIPS_FLOOR_S", 0):
            after_a = EP.fillers(lu, "S", [{"pick": "A", "alternates": []}, {"pick": None, "alternates": []},
                                           {"pick": "X", "alternates": []}], 1, idx)
            after_c = EP.fillers(lu, "S", [{"pick": "C", "alternates": []}, {"pick": None, "alternates": []},
                                           {"pick": "X", "alternates": []}], 1, idx)
        self.assertNotIn("B", [c["id"] for c in after_a])
        self.assertIn("B", [c["id"] for c in after_c])


class TheScreensPredecessor(unittest.TestCase):
    """seal_manifest.Run.screen: a support is asked after the first candidate of the slot before it that the lock
    confirmed; with none confirmed it is unmeasured and never asked (never the original candidate in place of a lock
    answer that is missing)."""

    def screen(self, world):
        import test_m1_screen as TS
        import test_m1_seal as T
        for p in world.patches():
            p.start()
        self.addCleanup(mock.patch.stopall)
        run, calls = TS.run_of(world, T.manifest(), T.pool())
        return run.screen()

    def test_the_support_is_asked_after_the_first_confirmed_candidate(self):
        import test_m1_seal as T
        got = self.screen(T.World(lock={"h1": "hold"}))
        st = {x["moment_id"]: x for x in got.values()}
        self.assertEqual(st["c1"]["step_a_after"], "h2")            # h1 held: h2 is what would play before it
        self.assertEqual(st["c1"]["step_a_after_words"], ED.words_sha(T.TEXTS["h2"]))

    def test_with_no_confirmed_candidate_before_it_the_support_is_unmeasured_and_never_asked(self):
        import test_m1_seal as T
        w = T.World(lock={"h1": "hold", "h2": "error"})
        got = self.screen(w)
        st = {x["moment_id"]: x for x in got.values()}
        for mid in ("c1", "a1"):
            if mid in st and st[mid].get("lock") in ("pass", "adopt"):
                self.assertEqual(st[mid]["status"], "UNMEASURED", st[mid])
                self.assertIn("not known", st[mid]["why"])
                self.assertNotIn(mid, w.asked["step_a"])


if __name__ == "__main__":
    unittest.main()
