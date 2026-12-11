"""RESOLUTION D (the execution owner, 11 Dec 2026 06:20 ET, under PBX's ruling of 2 Dec 18:25 ET; m1/owner_rulings):
A SPEECH DISFLUENCY IS NOT A RETRACTION. A verdict refused ONLY for RETRACTION passes when every word its retraction
field quotes lies inside a verbal self-repair of the clip's heard words that restates the same claim (a repeated word
or phrase; a restart that keeps every word and only completes the phrase), the field's other words only describing a
self-repair. It never passes a repair that changes or withdraws the claim: a number or an amount, a negation, a date, a
name, "actually / no / I take that back", any other code, and none of the real RETRACTIONs on record (each is a later
qualification, not a self-repair). The order's three synthetic must-fail cases are here (no real one exists)."""
import copy
import json
import os
import unittest
from unittest import mock

from m1 import owner_rulings as OR
from m1 import seal_manifest as SM
from test_m1_seal import World, drive
import context_integrity as CI

HERE = os.path.dirname(os.path.abspath(__file__))
REC = json.load(open(os.path.join(HERE, "fixtures", "retraction_records.json")))
BASE = {"speaker_changes_inside": "no", "view": "own_sincere", "referents": [], "conditions": [], "time_ok": "yes",
        "certainty": "certain", "backend": "xai:grok-4.20-0309-reasoning", "replayed": False}
TFTC = "Everybody's being forced to to act swiftly without taking the time. And in Bitcoin, you never want to rush, rush things."
SB = "In the face of maybe potentially one of biggest or one of Bitcoin's biggest tests, developers are taking it seriously."


def v(retraction, **kw):
    return dict(BASE, retraction=retraction, **kw)


def passes(text, retraction, **kw):
    return OR.by_resolution_d({"moment_id": "x", "text": text}, v(retraction, **kw)) is not None


class ADisfluencyPasses(unittest.TestCase):
    def test_a_repeated_word_or_phrase(self):
        self.assertTrue(passes(TFTC, "The speaker repeats 'to to act'"))
        self.assertTrue(passes(TFTC, "The speaker repeats \"rush, rush\""))
        self.assertTrue(passes(TFTC, "'to to' and 'rush, rush'"))

    def test_a_restart_that_completes_the_same_phrase(self):
        self.assertTrue(passes(SB, "The speaker restarts: 'one of biggest or one of Bitcoin's biggest tests'"))

    def test_the_pass_keeps_the_raw_words_and_changes_nothing_else(self):
        raw = "The speaker repeats 'to to act'"
        why, ruled = OR.by_resolution_d({"moment_id": "x", "text": TFTC}, v(raw))
        self.assertEqual(CI.a_failures(ruled), [])
        self.assertEqual((ruled["resolution_d"]["raw_retraction"], ruled["resolution_d"]["resolution"]),
                         (raw, OR.RESOLUTION_D_ID))
        self.assertEqual({k: x for k, x in ruled.items() if k not in ("retraction", "resolution_d")},
                         {k: x for k, x in v(raw).items() if k != "retraction"})


class ARealChangeOfClaimNeverPasses(unittest.TestCase):
    def test_must_fail_a_corrected_number(self):
        t = "It costs about two dollars, or it costs about three dollars to send a quantum safe transaction."
        self.assertFalse(passes(t, "'two dollars, or it costs about three dollars'"))
        t2 = "It costs about two or about three dollars to send one."              # a restart adding a number
        self.assertFalse(passes(t2, "'about two or about three dollars'"))

    def test_must_fail_a_flipped_negation(self):
        t = "It is safe or it is not safe to hold your coins for a decade."
        self.assertFalse(passes(t, "The speaker restarts: 'It is safe or it is not safe'"))

    def test_must_fail_actually_no_and_a_different_claim(self):
        t = "There is an official proposal. Actually no, there is no proposal at all yet."
        self.assertFalse(passes(t, "'Actually no, there is no proposal at all yet'"))
        self.assertFalse(passes(t, "The speaker says 'Actually no' and withdraws the claim"))

    def test_must_fail_a_changed_name_or_who_did_what(self):
        t = "Saylor said or Saylor and Szabo said that coins should be frozen."      # a second name, no marker word
        self.assertFalse(passes(t, "'Saylor said or Saylor and Szabo said'"))
        t2 = "Saylor or Szabo said that coins should be frozen."                   # a name swapped: no self-repair
        self.assertFalse(passes(t2, "'Saylor or Szabo said'"))

    def test_must_fail_a_date_added_by_the_restart(self):
        t = "We get the proposal or we get the proposal in January from developers."
        self.assertFalse(passes(t, "'We get the proposal or we get the proposal in January'"))

    def test_a_field_saying_more_than_a_self_repair_or_quoting_outside_one(self):
        self.assertFalse(passes(TFTC, "The speaker repeats 'to to act' and later withdraws the claim"))
        self.assertFalse(passes(TFTC, "'you never want to rush'"))               # words of the claim itself
        self.assertFalse(passes(TFTC, "'And in Bitcoin, you never want to rush, rush things'"))   # more than context
        self.assertFalse(passes(TFTC, "The speaker hesitates"))                   # no quoted words: no pass

    def test_any_other_code_beside_retraction(self):
        self.assertFalse(passes(TFTC, "'to to act'", view="hypothetical"))
        self.assertFalse(passes(TFTC, "'to to act'", time_ok="no"))

    def test_none_of_the_real_retractions_on_record_is_a_disfluency(self):
        texts = {"63d4eb7f": "In the face of maybe potentially one of biggest or one of Bitcoin's biggest tests, not "
                             "only are we seeing that developers are taking very seriously the post quantum threat. "
                             "There's been proposals already. There's been a conversation around the proposal. We're "
                             "going to get an official one in about a month or so.",
                 "7a8ea45f": "Everybody's being forced to to act swiftly without taking the time to zoom out and "
                             "really calibrate and discern what's going on. And in Bitcoin, you never want to rush, "
                             "rush things."}
        for name, r in REC.items():
            m = {"moment_id": r["moment_id"], "text": texts[name[:8]]}
            self.assertIsNone(OR.by_resolution_d(m, r["verdict"]), name)
        self.assertEqual(OR.retraction_ruling({"moment_id": REC["7a8ea45f_seal_20261211T022011Z"]["moment_id"],
                                               "text": texts["7a8ea45f"]},
                                              REC["7a8ea45f_seal_20261211T022011Z"]["verdict"]), None)


class C1Refused(World):
    def __init__(self, v_, **kw):
        super().__init__(**kw)
        self.v_ = v_

    def prescreen(self, router, ms, sources, ctx, wv, wf=None, **k):
        out, fails, a, b = super().prescreen(router, ms, sources, ctx, wv, wf, **k)
        for m in ms:
            if m["moment_id"] == "c1" and "c1" in out:
                out["c1"] = dict(copy.deepcopy(self.v_), backend=out["c1"]["backend"])
                fails["c1"] = CI.a_failures(out["c1"])
        return out, fails, a, b


class TheSealUnderResolutionD(unittest.TestCase):
    def test_the_seal_records_a_pass_by_resolution_d(self):
        raw = "The speaker repeats 'to to act'"

        def stub(m, verdict):                       # the seal's wiring only (the decision is tested above)
            if m["moment_id"] != "c1":
                return None
            r = dict(copy.deepcopy(verdict), retraction="none")
            r["resolution_d"] = {"resolution": OR.RESOLUTION_D_ID, "raw_retraction": raw, "quoted": ["to to act"],
                                 "why": "why D"}
            return "why D", r
        with mock.patch.object(OR, "by_resolution_d", stub):
            pk, run, stop = drive(C1Refused(v(raw)))
        self.assertIsNone(stop, stop)
        a = run.rec["candidates"]["1.0"]["checks"]["step_a_first"]
        self.assertEqual((a["fails"], a["verdict"], a["resolution_d"]), ([], OR.PASS_BY_RESOLUTION_D,
                                                                          OR.RESOLUTION_D_ID))
        self.assertEqual(run.rec["resolution_d"]["resolution"], OR.RESOLUTION_D_ID)
        self.assertTrue(any("Resolution D" in x["kind"] for x in run.rec["amendments"]))
        self.assertNotIn("owner_ruling_63d4", run.rec)


if __name__ == "__main__":
    unittest.main()
