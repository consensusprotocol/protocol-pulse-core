#!/usr/bin/env python3
"""m1/tools/step_a_after.py (the execution owner's order of 11 Dec 2026 03:00 ET, item 2), offline: the pair asks are
the seal's own: each clip on the words the render's lock ADOPTED for it (package.heard: its id + HEARD, the audio's
words), each support with the clip before it, as heard, as its preceding words; the lock answers are read in each
clip's line-up role (the first the hook's) and a line-up with any clip lacking a pass or an adoption on file asks
nothing. The lock's answer files are stubbed (lock_precheck.answer); decide and heard are the real ones."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1.tools import step_a_after as SA  # noqa: E402

PK = SA.PK
import lock_precheck as LP  # noqa: E402

O = {"moment_id": "aaaa1111", "video_id": "vidA", "start": 3.0, "end": 8.0, "text": "Nobody has cracked a key."}
APPROVED = ("If you don't want to use the new post -quantum signature scheme, you don't have to. That's the beautiful "
            "thing. We're just creating a new option for people. And I think that's important for people who want to "
            "store their Bitcoin for another decade and not have to look at it again.")
SPOKEN = APPROVED.replace("you don't have to. That's", "you don't have to. right? Like That's")
ADJ = {"rule": "ruling 143 (orchestrator 2026-11-17 '15:55')", "verdict": "settled",       # Bankless 365a9543's real
       "pairs": [{"run": "right like", "approved": "", "material": False, "second_reads": "run", "took": "run",
                  "agreed": ["run", "second"]}],                       # answer (the run's results, 11 Dec 03:2x ET)
       "differences": [["right like", ""]], "audio_share": 1.0, "recogniser": "elevenlabs:scribe_v1",
       "run_decode": APPROVED.replace("you don't have to. That's", "you don't have to, right? Like that's"),
       "approved": APPROVED,
       "second_recogniser": "voluntary. " + APPROVED.replace("you don't have to. That's",
                                                             "you don't have to, right? Mm-hmm. Like, that's")}
S1 = {"moment_id": "bbbb2222", "video_id": "vidB", "start": 638.069, "end": 649.589, "text": APPROVED}
S2 = {"moment_id": "cccc3333", "video_id": "vidC", "start": 40.0, "end": 55.0, "text": "The code around it is weak."}


def answers(outcomes):
    """{(video, role): outcome} -> lock_precheck.answer's stand-in: an entry made on the segment's own span and role."""
    def answer(seg, results_dir=None, request_id=None):
        o = outcomes.get((seg["video_id"], seg["role"]))
        if o is None:
            return None
        e = {"outcome": o, "rules": LP.RULES, "window": [seg["start"], seg["end"]], "role": seg["role"],
             "approved_text": seg["approved_text"], "reason": "stub"}
        if o == "adopt_spoken":
            e.update(spoken_text=SPOKEN, adjudication=ADJ)
        return e
    return answer


class TheSealsOwnAsks(unittest.TestCase):
    def test_an_adopted_support_is_asked_on_its_heard_words_after_the_opener(self):
        heard, why = SA.heard_lineup([O, S1, S2], answers({("vidA", "hook"): "no_difference",
                                                           ("vidB", "clip"): "adopt_spoken",
                                                           ("vidC", "clip"): "no_difference"}))
        self.assertIsNone(why)
        a = SA.asks(heard)
        self.assertEqual([m["moment_id"] for m in a], [S1["moment_id"] + PK.HEARD, S2["moment_id"]])
        self.assertEqual(a[0]["text"], SPOKEN)                                  # judged on the audio's words
        self.assertEqual(a[0]["preceding"], {"of": O["moment_id"], "text": O["text"]})
        self.assertEqual(a[1]["preceding"], {"of": S1["moment_id"] + PK.HEARD, "text": SPOKEN})   # after it, as heard

    def test_the_opener_is_read_in_the_hooks_role_and_supports_in_the_clips(self):
        heard, why = SA.heard_lineup([O, S1, S2], answers({("vidA", "clip"): "no_difference",
                                                           ("vidB", "clip"): "no_difference",
                                                           ("vidC", "clip"): "no_difference"}))
        self.assertIsNone(heard)
        self.assertIn("aaaa1111 (hook)", why)

    def test_a_hold_or_no_answer_asks_nothing(self):
        for o in ("hold_mid_sentence", None):
            outcomes = {("vidA", "hook"): "no_difference", ("vidB", "clip"): "no_difference"}
            if o:
                outcomes[("vidC", "clip")] = o
            heard, why = SA.heard_lineup([O, S1, S2], answers(outcomes))
            self.assertIsNone(heard, o)
            self.assertIn("cccc3333 (clip)", why)

    def test_unadopted_clips_keep_their_own_ids_and_words(self):
        heard, _ = SA.heard_lineup([O, S1, S2], answers({("vidA", "hook"): "no_difference",
                                                         ("vidB", "clip"): "no_difference",
                                                         ("vidC", "clip"): "two_readings"}))
        self.assertEqual([m["moment_id"] for m in heard], [O["moment_id"], S1["moment_id"], S2["moment_id"]])
        self.assertEqual(SA.asks(heard)[1]["preceding"], {"of": S1["moment_id"], "text": S1["text"]})


class Families:
    """package.prescreen and package.second_screen stood in for, each call recorded; the two ruling helpers stood in
    for (each is tested where it lives). first: {(cut, after or None): fails}; second: {cut: fails} (absent: passes)."""

    def __init__(self, first=None, second=None, cond=None, cache_dir=None):
        self.first, self.second, self.cond = first or {}, second or {}, cond or {}
        self.calls, self.second_calls = [], []

    def patches(self):
        import json as J
        from unittest import mock

        def prescreen(router, ms, sources, ctx, wv, wf, store=None, log=None, cache=None, kind=None, **k):
            m = ms[0]
            after = (m.get("preceding") or {}).get("of")
            self.calls.append((m["moment_id"], after, kind, (wv, wf)))
            f = self.first.get((m["moment_id"], after), [])
            return {m["moment_id"]: {"backend": "xai:grok", "proposition": "p"}}, {m["moment_id"]: f}, 0, 0

        def second_screen(router, cleared, a_by, sources, ctx, log=None, cache=None, batch=None):
            self.second_calls.append(([(mid, (m.get("preceding") or {}).get("of")) for mid, m in cleared.items()],
                                      batch))
            raw = {f"{mid}:k": {"google:gemini": {"codes": self.second.get(mid, [])}} for mid in cleared}
            with open(cache, "w") as f:                           # as second_screen records the raw second verdict
                J.dump(raw, f)
            two = {mid: [a_by[mid], {"backend": "google:gemini"}] for mid in cleared if not self.second.get(mid)}
            return two, {mid: list(self.second[mid]) for mid in cleared if self.second.get(mid)}

        from m1 import owner_rulings as REAL

        class OR:
            CODES = {"REFERENT_OUTSIDE", "CONDITION_OUTSIDE"}
            by_ruling_63d4 = staticmethod(REAL.by_ruling_63d4)        # the real narrow ruling (tested on its own)
            retraction_ruling = staticmethod(REAL.retraction_ruling)  # and Resolution D after it
            RULING_63D4_ID = REAL.RULING_63D4_ID

        def opener_ruling_a(m, a, f):            # rules on ANY ruling code it is shown: the caller's own guard (the
            if isinstance(a, dict) and set(f or []) & OR.CODES:   # seal's: every code the ruling's) is what is tested
                return dict(a, ruled=True), [], {"why": "ruling A", "raw_fails": list(f)}
            return a, f, None

        def conditional_by_ruling(m, first, second):
            return self.cond.get(m["moment_id"]) if isinstance(second, dict) else None
        return [mock.patch.object(PK, "prescreen", prescreen), mock.patch.object(PK, "first_bounds", lambda r: {}),
                mock.patch.object(PK, "second_screen", second_screen),
                mock.patch.object(SA.SM, "opener_ruling_a", opener_ruling_a),
                mock.patch.object(SA.SM, "owner_rulings", lambda: OR),
                mock.patch.object(SA.SM, "conditional_by_ruling", conditional_by_ruling)]

    def run(self, heard):
        import tempfile as T
        ps = self.patches()
        for p in ps:
            p.start()
        try:
            with T.TemporaryDirectory() as d:
                return SA.seal_step_a(object(), heard, {}, None, os.path.join(d, "cache.json"))
        finally:
            for p in ps:
                p.stop()


class TheSealsBothFamilies(unittest.TestCase):
    """BUILD 207 (11 Dec 05:40 ET): the seal refused clip 2 at step A's SECOND family, which the pair tool had not
    asked. seal_step_a asks both families exactly where and how the seal does."""

    def test_the_second_family_is_one_batch_on_the_whole_lineup_after_every_first_passes(self):
        fam = Families()
        r = fam.run([O, S1, S2])
        self.assertEqual(r["decision"], "PASS")
        self.assertEqual([(c[0], c[1], c[2]) for c in fam.calls],              # the opener alone, each support after
                         [(O["moment_id"], None, "step_a_first"), (S1["moment_id"], O["moment_id"], "step_a_first"),
                          (S2["moment_id"], S1["moment_id"], "step_a_first")])
        self.assertEqual([c[3] for c in fam.calls], [({"anthropic"}, {"claude"})] * 3)   # the hand editor's vendor
        self.assertEqual(fam.second_calls, [([(O["moment_id"], None), (S1["moment_id"], O["moment_id"]),
                                              (S2["moment_id"], S1["moment_id"])], 3)])

    def test_a_second_family_refusal_refuses_the_lineup(self):
        r = Families(second={S2["moment_id"]: ["RETRACTION"]}).run([O, S1, S2])
        self.assertEqual(r["decision"], "REFUSED")
        self.assertEqual([x["decision"] for x in r["first"]], ["PASS", "PASS", "PASS"])
        self.assertEqual([(x["cut"], x["decision"]) for x in r["second"]],
                         [(O["moment_id"], "PASS"), (S1["moment_id"], "PASS"), (S2["moment_id"], "REFUSED")])

    def test_a_first_family_refusal_asks_no_second_family(self):
        fam = Families(first={(S1["moment_id"], O["moment_id"]): ["REFERENT_OUTSIDE"]})
        r = fam.run([O, S1, S2])
        self.assertEqual((r["decision"], r["second"], fam.second_calls), ("REFUSED", None, []))

    def test_ruling_a_applies_to_the_opener_alone_in_both_families_and_to_nothing_else(self):
        codes = ["REFERENT_OUTSIDE"]
        r = Families(first={(O["moment_id"], None): codes}, second={O["moment_id"]: codes}).run([O, S1, S2])
        self.assertEqual(r["decision"], "PASS")
        self.assertTrue(r["first"][0]["ruled"] and r["second"][0]["ruled"])
        r = Families(first={(S1["moment_id"], O["moment_id"]): codes}).run([O, S1, S2])
        self.assertEqual(r["decision"], "REFUSED")                              # a support: never by ruling A
        r = Families(second={O["moment_id"]: ["RETRACTION"]}).run([O, S1, S2])
        self.assertEqual(r["decision"], "REFUSED")                              # a code outside the ruling
        r = Families(second={O["moment_id"]: ["REFERENT_OUTSIDE", "RETRACTION"]}).run([O, S1, S2])
        self.assertEqual(r["decision"], "REFUSED")                              # not EVERY code the ruling's

    def test_a_lone_not_own_sincere_passes_only_by_the_conditional_ruling(self):
        nos = {S1["moment_id"]: ["NOT_OWN_SINCERE"]}
        self.assertEqual(Families(second=nos, cond={S1["moment_id"]: "a conditional the speaker asserts"})
                         .run([O, S1, S2])["decision"], "PASS")
        self.assertEqual(Families(second=nos).run([O, S1, S2])["decision"], "REFUSED")


if __name__ == "__main__":
    unittest.main()
