"""The episode's editor (m1/editor.py), its own behaviour on a small enumeration, with the router's seam stubbed (no
network: the suite's guard blocks it). Held: only line-ups with an alternate for every slot reach the model (the owner: a
manifest without alternates is refused before any paid step); every alternate offered replaces its slot and still makes
an enumerated line-up; a refused line-up is never offered again; the caption is put in the owner's paste-ready form;
the editor is OpenAI first and Gemini only when the OpenAI call fails (the execution owner, 3 Dec 01:45 ET), and the one
that answered is recorded and becomes the manifest's editor (every verdict avoids it)."""
import json
import os
import re
import shutil
import tempfile
import types
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
import proof_ledger as PLD  # noqa: E402
import providers as P  # noqa: E402

CH = {"h1": ("Chan A", "vA"), "h2": ("Chan A", "vA2"), "c1": ("Chan B", "vB"), "c2": ("Chan C", "vC"),
      "c3": ("Chan D", "vD")}
ORDERS = [("h1", "c1", "c2"), ("h1", "c2", "c1"), ("h2", "c1", "c2"), ("h2", "c2", "c1"), ("h1", "c1", "c3"),
          ("h1", "c3", "c1"), ("h1", "c2", "c3"), ("h1", "c3", "c2")]


def clip(cid):
    return {"id": cid, "spec": {"moment_id": cid, "text": f"words of {cid}"}, "channel": CH[cid][0],
            "video": CH[cid][1], "age_h": 5.0, "s": 13.0, "text": f"words of {cid}"}


def enumeration():
    return {"clock": "2026-12-03T06:30:00+00:00", "window_h": 24, "stories_file": "x", "tail_s": 14.3,
            "no_line_s": 45.7, "lineups": [{"story": "S1", "headline": "A story", "ids": list(o), "channels": 3,
                                            "seconds": 39.0, "no_line_ok": False, "oldest_h": 5.0, "rank": 10,
                                            "clips": [clip(x) for x in o]} for o in ORDERS]}


GOOD = {"decision": "choose", "choices": [{
    "lineup": 1, "order": ["A3", "A2"], "alternates": {"opener": ["A4"], "A3": ["A5"], "A2": ["A5"]},
    "closing": ["Bitcoin holders who sat through this month have seen worse and stayed the course."],
    "title": "A plain title", "caption": "bitcoin fell hard: holders shrug; the long view wins", "why": "a reason"}]}


class StubRouter:
    """The router's seam: call() tries the named back-ends in order; a name in `down` is unavailable (recorded in
    tried, as the router does); answers[name] gives the text for a seed."""

    def __init__(self, answers, down=()):
        self.answers, self.down, self.calls = answers, set(down), []
        self.deadline_at = None

    def call(self, role, prompt, max_tokens=2000, seed=7, system=None, deadline_s=None, kind=None, _names=None, **kw):
        self.calls.append({"role": role, "seed": seed, "names": list(_names or []), "kind": kind})
        tried = []
        for name in _names or []:
            if name in self.down or name not in self.answers:
                tried.append((name, "unavailable: test"))
                continue
            vendor = name.split(":")[0]
            return types.SimpleNamespace(text=self.answers[name](seed), backend=name, vendor=vendor,
                                         family={"openai": "gpt", "google": "gemini"}.get(vendor, vendor), usd=0.01,
                                         tried=tried, cached=False, record_path="")
        raise P.ProviderError(f"{role}: every back-end unavailable: {tried}")


class TheEditor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_editor_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.lj = os.path.join(self.tmp, "lineups.json")
        with open(self.lj, "w") as f:
            json.dump(enumeration(), f)
        self.out = os.path.join(self.tmp, "choices.json")

    def run_editor(self, router, exclude=None):
        args = ["--lineups", self.lj, "--out", self.out]
        if exclude is not None:
            ex = os.path.join(self.tmp, "exclude.json")
            with open(ex, "w") as f:
                json.dump(exclude, f)
            args += ["--exclude", ex]
        with mock.patch.object(PLD, "build_router", lambda *a, **k: router):
            rc = ED.main(args)
        with open(self.out) as f:
            return rc, json.load(f)

    def test_only_lineups_with_an_alternate_for_every_slot_reach_the_model(self):
        cands, cuts, sets, rankpos, without = ED.ranked_candidates(enumeration())
        self.assertEqual([(c["hook"], sorted(c["support"])) for c in cands], [("h1", ["c1", "c2"])])
        self.assertEqual(without, 3)
        self.assertEqual(cands[0]["alts"], {"opener": ["h2"], "c1": ["c3"], "c2": ["c3"]})

    def test_every_alternate_offered_still_makes_an_enumerated_lineup(self):
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(enumeration())
        c = cands[0]
        for alt in c["alts"]["opener"]:
            self.assertIn(("S1", alt, frozenset(c["support"])), sets)
        for slot in c["support"]:
            for alt in c["alts"][slot]:
                self.assertIn(("S1", c["hook"], frozenset(set(c["support"]) - {slot} | {alt})), sets)

    def test_a_refused_lineup_is_never_offered_again_and_no_model_is_asked(self):
        router = StubRouter({})
        rc, rec = self.run_editor(router, {"keys": [["S1", "h1", ["c1", "c2"]]], "notes": ["refused"]})
        self.assertEqual((rc, rec["decision"], rec.get("no_call")), (0, "abstain", True))
        self.assertEqual(router.calls, [])

    def test_openai_answers_first_and_becomes_the_manifests_editor(self):
        router = StubRouter({"openai:gpt-6.1-sol": lambda s: json.dumps(GOOD),
                             "google:gemini-2.5-pro": lambda s: json.dumps(GOOD)})
        rc, rec = self.run_editor(router)
        self.assertEqual(rc, 0)
        self.assertEqual(router.calls[0]["names"], ["openai:gpt-6.1-sol", "google:gemini-2.5-pro"])
        self.assertEqual(rec["answered_by"], "openai:gpt-6.1-sol")
        self.assertEqual(rec["editor_note"], "openai:gpt-6.1-sol answered")
        with open(self.out[:-5] + "_choice1.json") as f:
            ch = json.load(f)
        self.assertEqual((ch["editor"]["vendor"], ch["editor"]["family"]), ("openai", "gpt"))
        self.assertEqual([s["pick"] for s in ch["slots"]], ["h1", "c2", "c1"])
        self.assertEqual([s["alternates"] for s in ch["slots"]], [["h2"], ["c3"], ["c3"]])

    def test_gemini_answers_only_when_the_openai_call_fails_and_the_note_says_so(self):
        router = StubRouter({"google:gemini-2.5-pro": lambda s: json.dumps(GOOD)}, down={"openai:gpt-6.1-sol"})
        rc, rec = self.run_editor(router)
        self.assertEqual((rc, rec["answered_by"]), (0, "google:gemini-2.5-pro"))
        self.assertIn("the fallback", rec["editor_note"])
        self.assertIn("openai:gpt-6.1-sol", rec["editor_note"])
        with open(self.out[:-5] + "_choice1.json") as f:
            self.assertEqual(json.load(f)["editor"]["vendor"], "google")

    def test_no_answer_from_either_is_exit_3_with_the_error_recorded(self):
        rc, rec = self.run_editor(StubRouter({}, down={"openai:gpt-6.1-sol", "google:gemini-2.5-pro"}))
        self.assertEqual(rc, 3)
        self.assertIn("every back-end unavailable", rec["error"])

    def test_an_unusable_openai_answer_is_asked_again_then_the_fallback_alone(self):
        router = StubRouter({"openai:gpt-6.1-sol": lambda s: "not json",
                             "google:gemini-2.5-pro": lambda s: json.dumps(GOOD)})
        rc, rec = self.run_editor(router)
        self.assertEqual(rc, 0)
        self.assertEqual([c["names"] for c in router.calls],
                         [list(ED.EDITOR_CHAIN), list(ED.EDITOR_CHAIN), ["google:gemini-2.5-pro"]])
        self.assertEqual([c["seed"] for c in router.calls], [7, 11, 7])
        self.assertEqual(rec["answered_by"], "google:gemini-2.5-pro")

    def test_an_abstention_is_recorded_with_its_reason_and_writes_no_choice(self):
        router = StubRouter({"openai:gpt-6.1-sol": lambda s: json.dumps({"decision": "abstain", "why": "thin"})})
        rc, rec = self.run_editor(router)
        self.assertEqual((rc, rec["decision"], rec["why"]), (0, "abstain", "thin"))
        self.assertFalse(os.path.exists(self.out[:-5] + "_choice1.json"))

    def test_a_missing_alternate_is_taken_from_the_listed_ones_and_an_unlisted_one_is_dropped(self):
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(enumeration())
        prompt, labels, alts = ED.prompt_of(enumeration(), cands, cuts, rankpos, [])
        ch = dict(GOOD["choices"][0], alternates={"opener": ["A9"], "A3": ["A5"]})
        got, why = ED.check_choice(ch, cands, labels, alts, 24, ED.EDITORS["openai:gpt-6.1-sol"])
        self.assertIsNone(why)
        self.assertEqual([s["alternates"] for s in got["slots"]], [["h2"], ["c3"], ["c3"]])
        self.assertEqual(len(got["filled_by_software"]), 2)

    def test_a_slot_with_no_listed_alternate_refuses_the_choice_before_any_paid_step(self):
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(enumeration())
        prompt, labels, alts = ED.prompt_of(enumeration(), cands, cuts, rankpos, [])
        alts[1]["c1"] = []
        got, why = ED.check_choice(GOOD["choices"][0], cands, labels, alts, 24, ED.EDITORS["openai:gpt-6.1-sol"])
        self.assertIsNone(got)
        self.assertIn("no alternate", why)

    def test_the_caption_is_put_in_the_owners_paste_ready_form(self):
        ok = "Bitcoin fell hard this month. Holders shrug and keep the long view."
        self.assertEqual(ED.caption_form(ok), (ok, []))
        bad = "bitcoin fell: hard; a self-custody note — and more\n- a bullet line\n\nsecond para"
        text, rep = ED.caption_form(bad)
        self.assertFalse(re.search(r"[:;‒-―-]", text))
        self.assertTrue(text.startswith("Bitcoin fell"))
        self.assertEqual(len(text.split("\n\n")), 2)
        self.assertNotIn("\n", text.split("\n\n")[0])
        self.assertTrue(rep)

    def test_the_manifest_names_the_editor_that_answered(self):
        from m1 import write_manifest as WM
        router = StubRouter({"google:gemini-2.5-pro": lambda s: json.dumps(GOOD)}, down={"openai:gpt-6.1-sol"})
        self.run_editor(router)
        man = os.path.join(self.tmp, "m.json")
        rc = WM.main(["--choice", self.out[:-5] + "_choice1.json", "--lineups", self.lj, "--out-json", man,
                      "--out-md", os.path.join(self.tmp, "m.md")])
        self.assertEqual(rc, 0)
        with open(man) as f:
            m = json.load(f)
        self.assertEqual((m["editor"]["vendor"], m["editor"]["family"]), ("google", "gemini"))
        self.assertEqual([len(s["alternates"]) for s in m["slots"]], [1, 1, 1])


if __name__ == "__main__":
    unittest.main()
