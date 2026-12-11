"""THE OWNER'S RULING A (PBX, 11 Dec 2026 00:55 ET; docs/m1/OWNER_RULES_2026-12-11.md; m1/owner_rulings.py): an
OPENER judged alone that states a complete claim in its own words is not refused REFERENT_OUTSIDE or CONDITION_OUTSIDE
merely because the wider debate is not explained inside it. Still refused: a dangling third-person pronoun or a
demonstrative ("it will", "this", "these folks", "they"), an unnamed definite thing ("the proposal"), "yesterday" / "as
we reported", and every other step-A code. Tests on both sides of the line, on the 13 openers' real recorded verdicts,
and through the seal, the screen and the second family (no socket: tests/m1/conftest.py)."""
import copy
import json
import os
import unittest
from unittest import mock

from m1 import owner_rulings as OR
from m1 import seal_manifest as SM
from test_m1_seal import World, drive, manifest, pool, PK, PPN
import context_integrity as CI

HERE = os.path.dirname(os.path.abspath(__file__))
SWAN = ("I should be able to add quantum protection to my Bitcoin without setting an expiration date on your ability "
        "to spend yours.")
BASE = {"speaker_changes_inside": "no", "view": "own_sincere", "retraction": "none", "time_ok": "yes",
        "certainty": "certain", "backend": "xai:grok-4.20-0309-reasoning", "replayed": False}


def verdict(refs=(), conds=(), **kw):
    return dict(BASE, referents=[{"word": w, "refers_to": "x", "inside": False, "changes_assertion": "yes"}
                                 for w in refs],
                conditions=[{"text": t, "inside": False} for t in conds], **kw)


SWAN_V = verdict(["your", "yours"], ["as Bitcoin and Freeze chain fight it out over the years to come"])


class TheRulingCovers(unittest.TestCase):
    def test_the_owners_own_example_passes_and_keeps_its_raw_codes(self):
        why, ruled = OR.opener_by_ruling_a({"text": SWAN}, SWAN_V)
        self.assertTrue(why.startswith(OR.DECISION_A), why)
        self.assertEqual(CI.a_failures(SWAN_V), ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"])
        self.assertEqual(CI.a_failures(ruled), [])                      # the ruled copy reads as a pass downstream
        self.assertEqual(ruled["owner_ruling_a"]["raw_codes"], ["CONDITION_OUTSIDE", "REFERENT_OUTSIDE"])
        self.assertTrue(all(r["owner_ruling"] == OR.RULING_A_ID for r in ruled["referents"]))
        self.assertFalse(SWAN_V["referents"][0]["inside"])              # the raw verdict is never changed

    def test_the_speaker_the_listener_and_people_in_general_are_understood(self):
        for words in (["We"], ["you"], ["I", "my"], ["others"], ["people"], ["your"]):
            with self.subTest(words):
                self.assertIsNotNone(OR.opener_by_ruling_a({"text": "x"}, verdict(words)))

    def test_a_setting_around_the_clip_is_no_condition_on_its_claim(self):
        self.assertIsNotNone(OR.opener_by_ruling_a({"text": "Bitcoin can add it."},
                                                   verdict(conds=["while the debate goes on in the community"])))

    def test_inside_referents_and_conditions_are_left_as_they_are(self):
        v = verdict(["your"])
        v["referents"].append({"word": "it", "refers_to": "Bitcoin", "inside": True, "changes_assertion": "no"})
        why, ruled = OR.opener_by_ruling_a({"text": "x"}, v)
        self.assertNotIn("owner_ruling", ruled["referents"][1])


class TheRulingNeverCovers(unittest.TestCase):
    def test_must_fail_every_case_the_ruling_keeps_refused(self):
        cases = {
            "a dangling it ('it will')": verdict(["it"]),
            "this": verdict(["this"]),
            "these folks": verdict(["these folks"]),
            "they": verdict(["they"]),
            "that, as a demonstrative": verdict(["that"]),
            "an unnamed definite thing ('the proposal')": verdict(["the proposal"]),
            "a definite thing with a name in it": verdict(["the NSA debrief"]),
            "yesterday": verdict(["yesterday"]),
            "as we reported": verdict(["as we reported"]),
            "a third-person pronoun inside a phrase": verdict(["his plan"]),
            "a word the ruling does not name": verdict(["recent developments"]),
            "one bad word among good ones": verdict(["your", "it"]),
            "a condition on the claim (if)": verdict(conds=["if the soft fork activates"]),
            "a condition on the claim (unless)": verdict(conds=["unless miners signal"]),
            "a condition the clip itself says": verdict(conds=["without setting an expiration date"]),
            "a time word in the condition": verdict(conds=["after yesterday's vote"]),
            "another code beside it (NOT_OWN_SINCERE)": verdict(["your"], view="attributed"),
            "another code beside it (RETRACTION)": verdict(["your"], retraction="later walks it back"),
            "another code beside it (stale time)": verdict(["your"], time_ok="no"),
            "an uncertain claim": verdict(["your"], certainty="uncertain"),
            "a speaker change": verdict(["your"], speaker_changes_inside="uncertain"),
            "no referent list": dict(BASE, referents=None, conditions=[]),
        }
        for name, v in cases.items():
            with self.subTest(name):
                self.assertIsNone(OR.opener_by_ruling_a({"text": SWAN}, v), name)

    def test_a_plain_pass_is_no_ruling(self):
        self.assertIsNone(OR.opener_by_ruling_a({"text": SWAN}, verdict()))


class TheThirteenOpenersRecordedVerdicts(unittest.TestCase):
    """Every recorded refusing verdict on WHY_NO_VIDEO's 13 openers (tests/m1/ruling_a_recorded_verdicts.json, copied
    from the seal and screen folders' STEP_A_CACHE.json): #13 passes; #1, #2, #4, #5, #6, #8, #10, #11 stay refused
    (the order of 11 Dec 01:05 ET); #3 and #7 stay refused (NOT_OWN_SINCERE, untouched); #9 ('others') and #12 ('We')
    pass."""

    def test_each_falls_as_the_order_says(self):
        with open(os.path.join(HERE, "ruling_a_recorded_verdicts.json")) as f:
            rows = json.load(f)["verdicts"]
        want_pass = {9, 12, 13}
        seen = set()
        for x in rows:
            seen.add(x["n"])
            with self.subTest(n=x["n"], at=x["recorded_in"]):
                got = OR.opener_by_ruling_a({"text": x["text"]}, x["verdict"])
                self.assertEqual(got is not None, x["n"] in want_pass, (x["n"], x["verdict"].get("referents")))
        self.assertEqual(seen, set(range(1, 14)))


class OpenerFirst(World):
    """The opener h1 is refused alone for a general 'your' and the setting around it (Swan 2ad87158's own shape)."""

    def __init__(self, v=None, on="h1", **kw):
        super().__init__(**kw)
        self.v, self.on = v or SWAN_V, on

    def prescreen(self, router, ms, sources, ctx, wv, wf=None, **k):
        out, fails, a, b = super().prescreen(router, ms, sources, ctx, wv, wf, **k)
        for m in ms:
            if m["moment_id"] == self.on and m["moment_id"] in out:
                out[m["moment_id"]] = dict(copy.deepcopy(self.v), backend=out[m["moment_id"]]["backend"])
                fails[m["moment_id"]] = CI.a_failures(out[m["moment_id"]])
        return out, fails, a, b


class TheSealUnderRulingA(unittest.TestCase):
    def test_the_seal_passes_the_opener_by_the_ruling_and_records_it(self):
        pk, run, stop = drive(OpenerFirst())
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["segments"][0]["moment_id"], "h1")
        a = run.rec["candidates"]["0.0"]["checks"]["step_a_first"]
        self.assertEqual((a["fails"], a["verdict"], a["ruling_a"]), ([], OR.PASS_BY_RULING, OR.RULING_A_ID))
        self.assertEqual(a["raw_fails"], ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"])
        self.assertEqual(CI.a_failures(run.a_first["h1"]), [])          # what the later gates read
        self.assertEqual(run.rec["owner_ruling_a"]["ruling"], OR.RULING_A_ID)
        self.assertTrue(any("ruling A" in x["kind"] for x in run.rec["amendments"]))
        self.assertEqual(PPN.gate_problems(pk["gates"], PPN.required_gates(pk)), [])

    def test_every_opener_judged_alone_carries_the_mark_and_a_refused_one_stays_refused(self):
        man = manifest()
        man["slots"][0]["alternates"] = []
        pk, run, stop = drive(OpenerFirst(v=verdict(["it"])), man)
        self.assertIsNone(pk)
        a = run.rec["candidates"]["0.0"]["checks"]["step_a_first"]
        self.assertEqual((a["fails"], a["ruling_a"]), (["REFERENT_OUTSIDE"], OR.RULING_A_ID))
        self.assertNotIn("verdict", a)

    def test_never_a_supporting_clip(self):
        man = manifest()
        man["slots"][1]["alternates"] = []
        pk, run, stop = drive(OpenerFirst(on="c1"), man)
        self.assertIsNone(pk)
        a = run.rec["candidates"]["1.0"]["checks"]["step_a_first"]
        self.assertEqual(a["fails"], ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"])
        self.assertNotIn("ruling_a", a)

    def test_the_second_family_on_the_opener_passes_by_the_ruling(self):
        class Second(World):
            def second(self, router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
                two, fail = super().second(router, cleared, a_by, sources, ctx, log, cache, batch)
                if "h1" in two:
                    two.pop("h1")
                    fail["h1"] = ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"]
                return two, fail
        raw = dict(SWAN_V, backend="xai:grok-4.20-0309-reasoning")
        with mock.patch.object(SM.Run, "second_raw", lambda self, mid: raw if mid == "h1" else None):
            pk, run, stop = drive(Second())
        self.assertIsNone(stop, stop)
        r = run.ruled_a["h1"]
        self.assertEqual((r["family"], r["refused_by"]), ("second", ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"]))
        self.assertEqual(CI.a_failures(run.a_two["h1"][1]), [])
        self.assertIsNone(PK.seal_second_refusal(run.router, pk["segments"], run.a_first, run.a_two))

    def test_the_second_family_refusing_a_dangling_it_still_refuses(self):
        class Second(World):
            def second(self, router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
                two, fail = super().second(router, cleared, a_by, sources, ctx, log, cache, batch)
                two.pop("h1", None)
                fail["h1"] = ["REFERENT_OUTSIDE"]
                return two, fail
        man = manifest()
        man["slots"][0]["alternates"] = []
        raw = dict(verdict(["it"]), backend="xai:grok-4.20-0309-reasoning")
        with mock.patch.object(SM.Run, "second_raw", lambda self, mid: raw if mid == "h1" else None):
            pk, run, stop = drive(Second(), man)
        self.assertIsNone(pk)
        self.assertNotIn("h1", run.ruled_a)


class TheScreenUnderRulingA(unittest.TestCase):
    def screen(self, world):
        import test_m1_screen as TS
        for p in world.patches():
            p.start()
        self.addCleanup(mock.patch.stopall)
        run, calls = TS.run_of(world, manifest(), pool())
        return run.screen()

    def test_the_screen_passes_the_opener_by_the_ruling(self):
        got = {x["moment_id"]: x for x in self.screen(OpenerFirst()).values()}
        h = got["h1"]
        self.assertEqual((h["status"], h["step_a_verdict"], h["step_a_ruling_a"]),
                         ("PASS", OR.PASS_BY_RULING, OR.RULING_A_ID))
        self.assertEqual(h["step_a_raw_fails"], ["REFERENT_OUTSIDE", "CONDITION_OUTSIDE"])

    def test_the_screen_keeps_a_dangling_this_refused_and_marks_it(self):
        got = {x["moment_id"]: x for x in self.screen(OpenerFirst(v=verdict(["this"]))).values()}
        h = got["h1"]
        self.assertEqual((h["status"], h["stage"], h["step_a_ruling_a"]), ("FAIL", "step A, first family",
                                                                          OR.RULING_A_ID))


if __name__ == "__main__":
    unittest.main()
