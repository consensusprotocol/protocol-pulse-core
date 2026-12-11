"""The execution owner's order of 8 Dec 2026 22:50 ET, items 2 and 4, under PBX's ruling of 2 Dec 18:25 ET (the
execution owner's reading, docs/m1/OWNER_RULES_2026-12-02.md, for the owner to confirm): a SUPPORTING clip's step A is
asked with the words the video plays right before it, so a referent or condition those words supply is inside; the
OPENER is asked exactly as before, alone. A refusal that judged a cut only as an opener (the hook bar; step A asked
alone on a referent or condition outside it) refuses it as an opener only. The editor is shown each cut's recorded
answers. Held on the stubbed seal world (tests/m1/test_m1_seal.py) and a stub router; sockets are blocked."""
import json
import os
import tempfile
import types
import unittest

import context_integrity as CI
import package as PK

from m1 import editor as ED
from m1 import episode as EP
from m1 import seal_manifest as SM
import test_m1_seal as T
import test_m1_screen as TS


class Router:
    """A stub of router.call for step A: records each prompt, answers every label as passing."""

    def __init__(self):
        self.prompts = []

    def call(self, role, prompt, max_tokens, seed, **k):
        self.prompts.append(prompt)
        labels = [x.split('"')[0] for x in prompt.split('<excerpt label="')[1:]]
        a = [{"label": lb, "speaker_changes_inside": "no", "view": "own_sincere", "referents": [], "conditions": [],
              "retraction": "none", "time_ok": "yes", "proposition": "p", "certainty": "certain",
              "speaker_is": "host", "speaker_evidence": ""} for lb in labels]
        return types.SimpleNamespace(text=json.dumps({"excerpts": a}), backend="xai:grok-4.20-0309-reasoning")


def ctx(text, preceding=None):
    c = {"text": f"before. <selected>{text}</selected> after.", "title": "t", "channel": "c", "window": [0, 1],
         "published": "2026-12-08T00:00", "show_date": "2026-12-08"}
    return dict(c, preceding=preceding) if preceding else c


class TheQuestion(unittest.TestCase):
    def test_an_opener_is_asked_step_a_itself_and_a_supporting_clip_after_its_predecessor(self):
        r = Router()
        CI.step_a(r, {"h": ctx("The quantum threat has not changed.")}, set())
        CI.step_a(r, {"c": ctx("Now there is a concerted effort to upgrade Bitcoin.",
                               preceding="Bitcoin's developers met this week about quantum computers.")}, set())
        alone, after = r.prompts
        self.assertEqual(alone, CI.STEP_A.format(excerpts=alone.split("\n\n")[1]))   # the opener: STEP_A, unchanged
        self.assertNotIn("<preceding>", alone)
        self.assertIn("You do\nnot know how the clip will be used.", alone)
        self.assertIn("<preceding>Bitcoin's developers met this week about quantum computers.</preceding>", after)
        self.assertIn("SUPPORTING", after)
        self.assertIn('"inside": true too if the words inside <preceding> give it', after)
        for kept in ('"view": whose view the selected words express', "WITHDRAWS, REVERSES, CORRECTS",
                     '"reading_aloud" (reading a post or article), "ad_read"', '"time_ok": "yes" if every time word',
                     '"speaker_is": "host" if the excerpt shows'):
            self.assertIn(kept, after)                                          # every other question as before

    def test_one_call_never_mixes_the_two_forms(self):
        with self.assertRaises(ValueError):
            CI.step_a(Router(), {"h": ctx("x"), "c": ctx("y", preceding="z")}, set())

    def test_a_supporting_verdict_is_kept_apart_by_its_predecessor(self):
        m = {"moment_id": "c1", "text": "Now there is a concerted effort.", "risk": []}
        k0 = PK.step_a_key(m, ctx(m["text"]))
        k1 = PK.step_a_key(m, ctx(m["text"], preceding="the first clip's words"))
        k2 = PK.step_a_key(m, ctx(m["text"], preceding="another clip's words"))
        self.assertEqual(len({k0, k1, k2}), 3)
        self.assertTrue(k0.endswith(PK.STEP_A_VERSION))                         # the opener's key as before
        self.assertNotEqual(PK.store_key(dict(m, preceding={"of": "h1", "text": "a"})), PK.store_key(m))


class TheSeal(unittest.TestCase):
    def asked(self, w):
        seen = []
        real = w.prescreen

        def rec(router, ms, *a, **k):
            seen.extend((m["moment_id"], (m.get("preceding") or {}).get("of"), (m.get("preceding") or {}).get("text"))
                        for m in ms)
            return real(router, ms, *a, **k)
        w.prescreen = rec
        return seen

    def test_each_supporting_clip_is_asked_after_the_clip_before_it_the_opener_alone(self):
        w = T.World()
        seen = self.asked(w)
        pk, run, stop = T.drive(w)
        self.assertIsNone(stop, stop)
        got = {mid: (of, txt) for mid, of, txt in seen}
        self.assertEqual(got["h1"], (None, None))
        self.assertEqual(got["c1"], ("h1", T.TEXTS["h1"]))
        self.assertEqual(got["c2"], ("c1", T.TEXTS["c1"]))
        rec = run.rec["candidates"]
        self.assertEqual(rec["1.0"]["checks"]["step_a_first"]["after"], "h1")
        self.assertIsNone(rec["0.0"]["checks"]["step_a_first"]["after"])
        self.assertEqual(run.clip_rec["c1"]["moment"]["preceding"]["of"], "h1")   # the second family is asked on
        self.assertNotIn("preceding", run.clip_rec["h1"]["moment"])              # these moments: in context too

    def test_a_clip_whose_predecessor_was_replaced_is_asked_again_after_the_new_one(self):
        w = T.World(fail={"c1": ("step_a", "FAIL")})
        seen = self.asked(w)
        pk, run, stop = T.drive(w)
        self.assertIsNone(stop, stop)
        self.assertIn(("c2", "c1", T.TEXTS["c1"]), seen)                       # round 0: after c1
        self.assertIn(("c2", "a1", T.TEXTS["a1"]), seen)                       # round 1: c1 replaced by a1


class TheScreen(unittest.TestCase):
    def test_a_supporting_candidate_is_screened_after_the_previous_slots_pick(self):
        w = T.World()
        seen = TheSeal.asked(None, w)
        got, run, calls = TS.TheScreen.screen(self, w)
        by = {mid: of for mid, of, _ in seen}
        self.assertIsNone(by["h1"])
        self.assertIsNone(by["h2"])
        self.assertEqual((by["c1"], by["a1"], by["c2"], by["a2"]), ("h1", "h1", "c1", "c1"))
        self.assertEqual(got["2.1"]["step_a_after"], "c1")


def record(d, cands, screen=None):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
        json.dump({"now": "2026-12-09T03:00:00+00:00", "run": {"candidates": cands, "lock": []}}, f)
    if screen is not None:
        with open(os.path.join(d, "SCREEN.json"), "w") as f:
            json.dump({"candidates": screen}, f)


def cand(mid, status, **checks):
    return {"moment_id": mid, "status": status, "spec": {"moment_id": mid, "channel": "C", "text": f"words {mid}"},
            "checks": checks}


class TheScope(unittest.TestCase):
    def test_what_judged_a_cut_as_an_opener_only_refuses_it_as_an_opener_only(self):
        from m1 import owner_rulings as OR
        for ruled in (True, False):                                     # judged under the owner's ruling A or before it
            mark = {"ruling_a": OR.RULING_A_ID} if ruled else {}
            d = tempfile.mkdtemp(prefix="m1_scope_")
            record(d, {"0.0": cand("hk", "FAIL", step_a_first={"backend": "x", "fails": []},
                                   hook={"own": {"passes": False, "short": "scroll 2 < 3"}}),
                       "1.0": cand("ra", "FAIL", step_a_first={"backend": "x", "fails": ["REFERENT_OUTSIDE"], **mark}),
                       "1.1": cand("rb", "FAIL", step_a_first={"backend": "x", "fails": ["REFERENT_OUTSIDE"],
                                                               "after": "hk"}),
                       "2.0": cand("ns", "FAIL", step_a_first={"backend": "x", "fails": ["NOT_OWN_SINCERE",
                                                                                          "REFERENT_OUTSIDE"]})},
                   screen={"2.1": {"moment_id": "cx", "status": "FAIL", "stage": "step A, first family",
                                   "why": "['CONDITION_OUTSIDE']",
                                   **({"step_a_ruling_a": OR.RULING_A_ID} if ruled else {})}})
            got = {x["cut"]: x for x in EP.refusals_of(d)}
            want = {"hk": "opener", "ra": "opener", "rb": "after", "ns": "any", "cx": "opener"}
            if not ruled:                       # alone, only outside, before the ruling: asked again (unmeasured)
                want = {k: v for k, v in want.items() if k not in ("ra", "cx")}
            self.assertEqual({k: x["scope"] for k, x in got.items()}, want, ruled)   # A.2: rb after hk only
            self.assertEqual(got["rb"]["pred"], ED.words_sha("words hk"))

    def test_the_editor_keeps_an_opener_only_refusal_as_a_supporting_clip(self):
        lu = __import__("test_m1_editor").enumeration2()
        ex = {"moments": [{"cut": "c3", "source": "c3", "video": "vD", "start": 0.0, "end": 13.0,
                           "check": "the hook", "why": "rating", "scope": "opener"}]}
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu, ex)
        self.assertTrue(any("c3" in c["support"] or any("c3" in v for k, v in c["alts"].items() if k != "opener")
                            for c in cands))                                   # c3 still supports
        self.assertFalse(any(c["hook"] == "c3" or "c3" in c["alts"]["opener"] for c in cands))
        ex["moments"][0]["scope"] = "any"
        cands, *_ = ED.ranked_candidates(lu, ex)
        self.assertFalse(any("c3" in c["support"] for c in cands))             # an any-role refusal: nowhere


class TheRecord(unittest.TestCase):
    def test_the_editor_is_shown_each_cuts_recorded_answers_and_an_openers_rating(self):
        root = tempfile.mkdtemp(prefix="m1_verdicts_")
        record(os.path.join(root, "seal_x"), {"0.0": cand("h1", "FAIL", step_a_first={"backend": "x", "fails": []},
                                                            hook={"own": {"passes": False, "scroll": 2, "alone": 3,
                                                                          "setup": 4, "short": "scroll 2 < 3"}})},
               screen={"1.0": {"moment_id": "c1", "status": "PASS", "stage": "screen", "lock": "pass",
                               "step_a_after": "h1"}})
        v = EP.recorded_verdicts(root=root, since="2026-12-01T00:00:00+00:00")
        self.assertIn("REFUSED AS AN OPENER", v["h1"][0])                     # the hook bar first
        self.assertTrue(any("passed as a supporting clip" in n for n in v["c1"]))
        lu = __import__("test_m1_editor").enumeration2()
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu)
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, {"verdicts": v})
        line = next(x for x in prompt.splitlines() if x.strip().startswith(f"[{next(k for k, c in labels.items() if c == 'h1')}]"))
        self.assertIn("[on record: as an opener: scroll 2, alone 3, setup 4", line)


if __name__ == "__main__":
    unittest.main()


class TheSecondFamily(unittest.TestCase):
    """The execution owner's walk of the path (10 Dec 2026 02:05 ET): the seal asks step A's SECOND family on the whole
    line-up in one batch (package.second_screen, batch = its size): the opener alone and each support after the clip
    before it. The real second_screen and prescreen, a router that captures each prompt and answers nothing (free):
    no batch ever mixes the two forms (context_integrity.step_a refuses that), the opener is asked alone and each
    support in the support form after its own predecessor's words."""

    def test_the_second_family_asks_the_opener_alone_and_each_support_after_its_predecessor(self):
        import providers as P
        prompts = []

        class R:
            def __init__(self):
                self.backends = {T.GROK: types.SimpleNamespace(vendor="xai", family="grok", name=T.GROK),
                                 T.DEEP: types.SimpleNamespace(vendor="heimdall", family="deepseek", name=T.DEEP)}
                self.down, self.deadline_at, self.replay = {}, None, False

            def chain(self, *a, **k):
                return [T.GROK, T.DEEP]

            def call(self, role, prompt, max_tokens=2000, seed=7, **k):
                prompts.append(prompt)
                raise P.ProviderError("captured: no call is made")

            def __getattr__(self, name):
                return None
        pool = {m["moment_id"]: m for m in T.pool()}
        h, c1, c2 = pool["h1"], pool["c1"], pool["c2"]
        segs = [h, dict(c1, preceding=SM.preceding(h)), dict(c2, preceding=SM.preceding(c1))]
        ctx = __import__("eligibility").Context(T.NOW, __import__("proof_saved_runs").REG)
        from unittest import mock as _m                                  # only the source window is stood in for
        with _m.patch.object(PK, "src_of", lambda m, sources: types.SimpleNamespace(title="a video")), \
                _m.patch.object(CI, "_window_text", lambda src, k0, k1, *w, selected=None: ("the window's words", [0, 9])):
            two, fails = PK.second_screen(R(), {m["moment_id"]: m for m in segs},
                                          {m["moment_id"]: {"backend": T.GROK} for m in segs}, {}, ctx,
                                          log=lambda *a: None, cache=None, batch=len(segs))
        self.assertEqual(two, {}, fails)                                 # nothing answered: nothing passes
        self.assertFalse(any("ValueError" in str(v) or "mix" in str(v) for v in fails.values()), fails)
        alone = [p for p in prompts if "<preceding>" not in p]
        after = [p for p in prompts if "<preceding>" in p]
        self.assertTrue(alone and after, (len(alone), len(after)))
        self.assertTrue(all("<preceding>" not in p for p in alone))     # one form a call: the opener alone
        self.assertTrue(any(f"<preceding>{T.TEXTS['h1']}</preceding>" in p for p in after))
        self.assertTrue(any(f"<preceding>{T.TEXTS['c1']}</preceding>" in p for p in after))
        self.assertTrue(all("SUPPORTING" in p for p in after))
