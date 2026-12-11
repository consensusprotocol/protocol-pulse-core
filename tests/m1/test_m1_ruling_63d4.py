"""THE EXECUTION OWNER'S NARROW RULING ON SIMPLY BITCOIN 63d4eb7f (11 Dec 2026 06:55 ET, under PBX's ruling of 2 Dec
18:25 ET; m1/owner_rulings.by_ruling_63d4): the later sentence "is not coming from Bitcoin Core per se, but rather from
various Bitcoin developers" is an elaboration, not a retraction, for THAT clip only. Tests on the real recorded verdicts
(both families' refusals of 63d4eb7f pass; TFTC 7a8ea45f's stay refused, as the ruling says), on synthetic real changes
of claim that must never pass (a corrected number, a flipped negation, 'actually no' and a different claim, a changed
name, any other code, any other clip), through the seal's two families (World + drive), and into the delivery's flags."""
import copy
import json
import os
import tempfile
import unittest
from unittest import mock

from m1 import episode as EP
from m1 import owner_rulings as OR
from m1 import seal_manifest as SM
from test_m1_seal import World, drive, manifest, PK
import context_integrity as CI

HERE = os.path.dirname(os.path.abspath(__file__))
REC = json.load(open(os.path.join(HERE, "fixtures", "retraction_records.json")))
GEMINI, GROK = REC["63d4eb7f_second_gemini"], REC["63d4eb7f_first_grok"]
TFTC = [v for k, v in REC.items() if k.startswith("7a8ea45f")]
CUT = OR.RULING_63D4_CUT


def with_retraction(text, **kw):
    return dict(copy.deepcopy(GEMINI["verdict"]), retraction=text, **kw)


class TheRulingCovers(unittest.TestCase):
    def test_both_families_recorded_refusals_of_63d4eb7f_pass_and_keep_their_raw_words(self):
        for r in (GEMINI, GROK):
            self.assertEqual(CI.a_failures(r["verdict"]), ["RETRACTION"])
            got = OR.by_ruling_63d4({"moment_id": r["moment_id"]}, r["verdict"])
            self.assertIsNotNone(got, r["where"])
            why, ruled = got
            self.assertEqual(CI.a_failures(ruled), [])
            self.assertEqual(ruled["owner_ruling_63d4"]["raw_retraction"], r["verdict"]["retraction"])
            self.assertEqual(ruled["owner_ruling_63d4"]["ruling"], OR.RULING_63D4_ID)
            rest = {k: v for k, v in ruled.items() if k not in ("retraction", "owner_ruling_63d4")}
            self.assertEqual(rest, {k: v for k, v in r["verdict"].items() if k != "retraction"})   # nothing else
            self.assertIn("Bitcoin Core per se", why)

    def test_the_heard_copy_of_the_clip_is_the_same_clip(self):
        self.assertIsNotNone(OR.by_ruling_63d4({"moment_id": CUT + "~heard"}, GEMINI["verdict"]))
        self.assertIsNotNone(OR.by_ruling_63d4({"moment_id": CUT}, GEMINI["verdict"]))


class TheRulingNeverCovers(unittest.TestCase):
    def test_tftc_7a8ea45f_stays_refused_on_its_own_id_and_on_this_clips(self):
        self.assertEqual(len(TFTC), 2)
        for r in TFTC:
            self.assertIsNone(OR.by_ruling_63d4({"moment_id": r["moment_id"]}, r["verdict"]))
            self.assertIsNone(OR.by_ruling_63d4({"moment_id": CUT}, r["verdict"]))   # its words are a real limit

    def test_never_another_clip(self):
        for mid in ("7a8ea45f2404ed4394bc", "63d4eb7f", "x63d4eb7f11877b23af1d", ""):
            self.assertIsNone(OR.by_ruling_63d4({"moment_id": mid}, GEMINI["verdict"]), mid)

    def test_must_fail_real_changes_of_claim_on_this_clip(self):
        cases = {
            "a corrected number": "The speaker corrects the timeline: not in about a month but in about a year.",
            "a corrected number inside the clarification": "The speaker clarifies that the upcoming official road "
            "map is not coming from Bitcoin Core per se, but rather from various Bitcoin developers in a year.",
            "a flipped negation": "The speaker later says developers are not taking the threat seriously.",
            "actually no, a different claim": "Actually no, there will be no official proposal at all.",
            "a changed name": "The speaker clarifies that the road map is coming from Blockstream, not from various "
                              "Bitcoin developers.",
            "a withdrawal": "Then he walked it back.",
            "the clarification and a withdrawal": "The speaker clarifies that the upcoming official road map is not "
            "coming from Bitcoin Core per se, but rather from various Bitcoin developers, and withdraws the claim.",
            "only half of it": "The speaker clarifies that the road map is not coming from Bitcoin Core per se.",
        }
        for name, text in cases.items():
            self.assertIsNone(OR.by_ruling_63d4({"moment_id": CUT}, with_retraction(text)), name)

    def test_any_other_code_beside_retraction_refuses_as_before(self):
        for extra in ({"view": "hypothetical"}, {"time_ok": "no"}, {"speaker_changes_inside": "yes"},
                      {"certainty": "uncertain"}, {"referents": [{"word": "they", "inside": False,
                                                                  "changes_assertion": "yes"}]}):
            v = with_retraction(GEMINI["verdict"]["retraction"], **extra)
            self.assertGreater(len(CI.a_failures(v)), 1, extra)
            self.assertIsNone(OR.by_ruling_63d4({"moment_id": CUT}, v), extra)

    def test_a_plain_pass_or_no_verdict_is_no_ruling(self):
        self.assertIsNone(OR.by_ruling_63d4({"moment_id": CUT}, with_retraction("none")))
        self.assertIsNone(OR.by_ruling_63d4({"moment_id": CUT}, None))


class C1Refused(World):
    """The support c1 is refused by step A's first family for one recorded RETRACTION (the ruling pointed at c1)."""

    def __init__(self, v, on="c1", **kw):
        super().__init__(**kw)
        self.v, self.on = v, on

    def prescreen(self, router, ms, sources, ctx, wv, wf=None, **k):
        out, fails, a, b = super().prescreen(router, ms, sources, ctx, wv, wf, **k)
        for m in ms:
            if m["moment_id"] == self.on and m["moment_id"] in out:
                out[m["moment_id"]] = dict(copy.deepcopy(self.v), backend=out[m["moment_id"]]["backend"])
                fails[m["moment_id"]] = CI.a_failures(out[m["moment_id"]])
        return out, fails, a, b


class SecondRefuses(World):
    """Step A's second family refuses `on` for RETRACTION (its raw verdict is served by Run.second_raw)."""

    def __init__(self, on="c1", **kw):
        super().__init__(**kw)
        self.on = on

    def second(self, router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
        two, fail = super().second(router, cleared, a_by, sources, ctx, log, cache, batch)
        if self.on in two:
            two.pop(self.on)
            fail[self.on] = ["RETRACTION"]
        return two, fail


class TheSealUnderTheRuling(unittest.TestCase):
    def test_the_second_family_refusal_passes_by_the_ruling_and_is_recorded_and_flagged(self):
        raw = dict(GEMINI["verdict"], backend="xai:grok-4.20-0309-reasoning")   # off this world's first family
        with mock.patch.object(OR, "RULING_63D4_CUT", "c1"), \
                mock.patch.object(SM.Run, "second_raw", lambda self, mid: raw if mid == "c1" else None):
            pk, run, stop = drive(SecondRefuses())
        self.assertIsNone(stop, stop)
        r = run.ruled_63d4["c1"]
        self.assertEqual((r["family"], r["refused_by"]), ("second", ["RETRACTION"]))
        self.assertEqual(CI.a_failures(run.a_two["c1"][1]), [])
        self.assertIsNone(PK.seal_second_refusal(run.router, pk["segments"], run.a_first, run.a_two))
        self.assertEqual(run.rec["owner_ruling_63d4"]["ruling"], OR.RULING_63D4_ID)
        self.assertEqual(run.rec["owner_ruling_63d4"]["flag"], OR.RULING_63D4_FLAG)
        self.assertTrue(any("narrow ruling on 63d4eb7f" in x["kind"] for x in run.rec["amendments"]))
        with tempfile.TemporaryDirectory() as d:        # THE DELIVERY'S FLAGS (the order: "for the owner's review")
            with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
                json.dump({"run": run.rec}, f, default=str)
            self.assertEqual(EP.ruling_flags(d), [OR.RULING_63D4_FLAG])
            self.assertEqual(EP.ruling_flags(os.path.join(d, "none")), [])

    def test_the_first_family_refusal_passes_by_the_ruling_in_a_supporting_role(self):
        with mock.patch.object(OR, "RULING_63D4_CUT", "c1"):
            pk, run, stop = drive(C1Refused(GROK["verdict"]))
        self.assertIsNone(stop, stop)
        a = run.rec["candidates"]["1.0"]["checks"]["step_a_first"]
        self.assertEqual((a["fails"], a["verdict"], a["ruling_63d4"]), ([], OR.PASS_BY_RULING_63D4, OR.RULING_63D4_ID))
        self.assertEqual(a["raw_retraction"], GROK["verdict"]["retraction"])
        self.assertEqual(CI.a_failures(run.a_first["c1"]), [])

    def test_tftc_7a8ea45f_stays_refused_through_the_seal(self):
        man = manifest()
        man["slots"][1]["alternates"] = []
        with mock.patch.object(OR, "RULING_63D4_CUT", "c1"):
            pk, run, stop = drive(C1Refused(TFTC[0]["verdict"]), man)
        self.assertIsNone(pk)
        self.assertEqual(run.rec["candidates"]["1.0"]["checks"]["step_a_first"]["fails"], ["RETRACTION"])
        self.assertNotIn("c1", run.ruled_63d4)

    def test_never_another_clip_through_the_seal(self):
        man = manifest()
        man["slots"][1]["alternates"] = []
        raw = dict(GEMINI["verdict"], backend="xai:grok-4.20-0309-reasoning")
        with mock.patch.object(SM.Run, "second_raw", lambda self, mid: raw if mid == "c1" else None):
            pk, run, stop = drive(SecondRefuses(), man)      # the ruling's clip is 63d4eb7f, not c1
        self.assertIsNone(pk)
        self.assertNotIn("c1", run.ruled_63d4)
        self.assertNotIn("owner_ruling_63d4", run.rec)


if __name__ == "__main__":
    unittest.main()
