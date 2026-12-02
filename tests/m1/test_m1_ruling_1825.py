"""THE OWNER'S RULING (PBX, 2 Dec 2026 18:25 ET): a conditional the speaker asserts, refused by one step-A family only for
its form, stands as the speaker's own claim (m1/seal_manifest.py conditional_by_ruling), both raw verdicts kept. One test
for each side of that line: the covered case (build 181's two real verdicts on Simply Bitcoin 3118591607b0b5f94036, and
the driver sealing it); and every case the ruling does NOT cover."""
import copy
import unittest
from unittest import mock

from m1 import seal_manifest as SM
from test_m1_seal import World, drive, manifest, pool, PK, PPN

OPENER = "If someone broke the math under RSA, that's your credit card and that's your bank, not your Bitcoin."
GROK = {"speaker_changes_inside": "no", "view": "own_sincere",
        "referents": [{"word": "that", "refers_to": "breaking the math under RSA", "inside": True,
                       "changes_assertion": "yes"}],
        "conditions": [{"text": "If someone broke the math under RSA", "inside": True}], "retraction": "none",
        "time_ok": "yes", "certainty": "certain", "backend": "xai:grok-4.20-0309-reasoning", "replayed": False}
GEMINI = dict(copy.deepcopy(GROK), view="conditional", backend="google:gemini-2.5-pro",
              referents=[{"word": "that", "refers_to": "breaking the math under RSA / the vulnerability", "inside": True,
                          "changes_assertion": "no"}])


class TheRulingCoversAConditionalTheSpeakerAsserts(unittest.TestCase):
    def test_build_181s_two_real_verdicts_on_the_opener_stand_by_the_ruling(self):
        why = SM.conditional_by_ruling({"text": OPENER}, GROK, GEMINI)
        self.assertTrue(why.startswith("PASS BY OWNER RULING (PBX, 2 Dec 2026 18:25 ET)"), why)
        self.assertIn("not your Bitcoin", why)

    def test_the_driver_seals_it_and_keeps_both_verdicts(self):
        class Split(World):                                # the second family refuses the opener for its form only
            def prescreen(self, router, ms, sources, ctx, wv, wf=None, **k):
                out, fails, a, b = super().prescreen(router, ms, sources, ctx, wv, wf, **k)
                if "h1" in out:
                    out["h1"].update(conditions=[{"text": "If anyone could change the rules for a friend", "inside": True}])
                return out, fails, a, b

            def second(self, router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
                two, fail = super().second(router, cleared, a_by, sources, ctx, log, cache, batch)
                if "h1" in two:
                    two.pop("h1")
                    fail["h1"] = ["NOT_OWN_SINCERE"]
                return two, fail
        ms = pool()
        ms[0]["text"] = "If anyone could change the rules for a friend, that would be a chief executive, and Bitcoin has none."
        man = manifest()
        man["slots"][0]["pick"]["text"] = ms[0]["text"]
        man["slots"][0]["alternates"] = []
        second = dict(GEMINI, conditions=[{"text": "If anyone could change the rules for a friend", "inside": True}])
        with mock.patch.object(SM.Run, "second_raw", lambda self, mid: second if mid == "h1" else None):
            pk, run, stop = drive(Split(), man, ms)
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["segments"][0]["text"], ms[0]["text"])              # the opener stands, as written
        rec = run.rec["second_family"]["owner_ruling"]["h1"]
        self.assertEqual(rec["decision"], "PASS BY OWNER RULING (PBX, 2 Dec 2026 18:25 ET)")
        self.assertEqual((rec["first"]["view"], rec["second"]["view"]), ("own_sincere", "conditional"))
        self.assertEqual(rec["refused_by"], ["NOT_OWN_SINCERE"])
        self.assertEqual(PPN.gate_problems(pk["gates"], PPN.required_gates(pk)), [])


class TheRulingNeverCovers(unittest.TestCase):
    def test_must_fail_every_case_outside_the_line(self):
        cases = {
            "a rhetorical question": ("If AI is improving AI, how do we know it won't take a day to jump from hacking "
                                      "the banks to hacking Bitcoin?", GROK, GEMINI),
            "a hypothetical the speaker does not assert": ("So suppose Bitcoiners agree to a hard cutoff, your kids "
                                                           "lose the coins.", GROK, GEMINI),
            "the second family calls it hypothetical": (OPENER, GROK, dict(GEMINI, view="hypothetical")),
            "quoting someone else": (OPENER, GROK, dict(GEMINI, view="quoting")),
            "sarcasm": (OPENER, GROK, dict(GEMINI, view="sarcastic")),
            "an ad read": (OPENER, GROK, dict(GEMINI, view="ad_read")),
            "both families fail": (OPENER, dict(GROK, view="conditional"), GEMINI),
            "another code beside it": (OPENER, GROK, dict(GEMINI, retraction="partial")),
            "the condition outside the clip": (OPENER, GROK, dict(GEMINI, conditions=[{"text": "x", "inside": False}])),
            "no conclusion in the sentence": ("If someone broke the math under RSA.", GROK, GEMINI),
            "not certain": (OPENER, dict(GROK, certainty="hedged"), dict(GEMINI, certainty="hedged")),
        }
        for name, (text, first, second) in cases.items():
            with self.subTest(name):
                self.assertIsNone(SM.conditional_by_ruling({"text": text}, first, second))


if __name__ == "__main__":
    unittest.main()
