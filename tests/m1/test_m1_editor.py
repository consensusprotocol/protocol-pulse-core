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
      "c3": ("Chan D", "vD"), "c4": ("Chan E", "vE")}
ORDERS = [("h1", "c1", "c2"), ("h1", "c2", "c1"), ("h2", "c1", "c2"), ("h2", "c2", "c1"), ("h1", "c1", "c3"),
          ("h1", "c3", "c1"), ("h1", "c2", "c3"), ("h1", "c3", "c2"), ("h1", "c1", "c4"), ("h1", "c4", "c1")]
#   c3 replaces c1 or c2; c4 replaces c2 only: with one cut in one slot (build 194), c1 takes c3 and c2 takes c4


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
        self.assertEqual(without, 4)
        self.assertEqual(cands[0]["alts"], {"opener": ["h2"], "c1": ["c3"], "c2": ["c3", "c4"]})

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
        self.assertEqual([s["alternates"] for s in ch["slots"]], [["h2"], ["c4"], ["c3"]])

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
        self.assertEqual([s["alternates"] for s in got["slots"]], [["h2"], ["c4"], ["c3"]])
        self.assertEqual(len(got["filled_by_software"]), 3)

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
        every = [s["pick"]["moment_id"] for s in m["slots"]] + [a["moment_id"] for s in m["slots"]
                                                                 for a in s["alternates"]]
        self.assertEqual(len(every), len(set(every)))


CH2 = {"h1": ("Chan A", "vA", "h1", 0, 13), "h2": ("Chan A", "vA2", "h2", 0, 13),
       "c1": ("Chan B", "vB", "m1", 0, 13), "c1x": ("Chan B", "vB", "m1", 0, 15),       # c1x: c1's moment, longer
       "c1y": ("Chan B", "vB", "mY", 5, 12),                                             # c1y: another moment, overlaps
       "c2": ("Chan C", "vC", "c2", 0, 13), "c3": ("Chan D", "vD", "c3", 0, 13), "c4": ("Chan G", "vG", "c4", 0, 13),
       "c5": ("Chan H", "vH", "c5", 0, 13), "c6": ("Chan B", "vB2", "m6", 0, 13)}      # c6: the pick's channel
ORDERS2 = [("h1", "c1", "c2"), ("h2", "c1", "c2"), ("h1", "c1x", "c2"), ("h1", "c1y", "c2"), ("h1", "c4", "c2"),
           ("h1", "c3", "c2"), ("h1", "c6", "c2"), ("h1", "c1", "c5"), ("h1", "c1", "c3"), ("h2", "c3", "c2"),
           ("h1", "c3", "c5")]


def enumeration2(orders=ORDERS2):
    def clip2(cid):
        ch, v, src, a, b = CH2[cid]
        return {"id": cid, "source": src, "spec": {"moment_id": src, "text": cid}, "channel": ch, "video": v,
                "start": float(a), "end": float(b), "age_h": 5.0, "s": 13.0, "text": f"words of {cid}"}
    return {"clock": "2026-12-03T06:30:00+00:00", "window_h": 24, "tail_s": 14.3, "lineups": [
        {"story": "S1", "headline": "A story", "ids": list(o), "channels": 3, "seconds": 39.0, "no_line_ok": False,
         "oldest_h": 5.0, "rank": 10, "clips": [clip2(x) for x in o]} for o in orders]}


class TheCorrections(unittest.TestCase):
    """The execution owner, 3 Dec 2026 (after build 191): A, a refused cut, its moment and every overlapping span are
    never shown or offered again; B, an alternate is another moment (never the pick's, one cut a moment, a channel
    other than the pick's first) and two are asked a slot."""

    def cand(self, cands, hook, support):
        return next(c for c in cands if c["hook"] == hook and set(c["support"]) == set(support))

    def test_b_an_alternate_is_never_the_picks_own_moment_one_a_moment_other_channels_first(self):
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(enumeration2())
        c = self.cand(cands, "h1", ["c1", "c2"])
        self.assertNotIn("c1x", c["alts"]["c1"])                    # the same moment, a longer span
        self.assertNotIn("c1y", c["alts"]["c1"])                    # another moment, but its span overlaps the pick
        self.assertEqual(c["alts"]["c1"][-1], "c6")                 # the pick's own channel comes last
        self.assertEqual(set(c["alts"]["c1"]), {"c4", "c3", "c6"})

    def test_a_a_refused_cut_is_never_shown_or_offered_and_another_cut_of_its_moment_stays_unmeasured(self):
        """The execution owner, 9 Dec 2026 22:50 ET (the audit's finding A.2, superseding 3 Dec (A)): a refusal refuses
        the EXACT cut; another cut of the same moment or an overlapping span is not refused by it (unmeasured)."""
        plain, *_ = ED.ranked_candidates(enumeration2())
        c = self.cand(plain, "h1", ["c3", "c2"])
        self.assertTrue({"c1y"} & set(c["alts"]["c3"]) and {"c1", "c1x"} & set(c["alts"]["c3"]))
        ex = {"moments": [{"cut": "c1", "source": "m1", "video": "vB", "start": 0.0, "end": 13.0, "check": "step A",
                           "scope": "any"}]}
        cands, *_ = ED.ranked_candidates(enumeration2(), ex)
        shown = set()
        for c in cands:
            ids = {c["hook"], *c["support"]} | {y for v in c["alts"].values() for y in v}
            self.assertNotIn("c1", ids, c)
            shown |= ids
        self.assertTrue({"c1x", "c1y"} & shown)
        self.assertEqual(self.cand(cands, "h1", ["c3", "c2"])["alts"]["c3"], ["c1x", "c4", "c1y", "c6"])

    def test_b_two_alternates_a_slot_when_two_are_listed(self):
        lu = enumeration2()
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu)
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, {})
        c = self.cand(cands, "h1", ["c1", "c2"])
        lab = {v: k for k, v in labels.items()}
        one = alts[c["n"]]["c1" if "c1" in alts[c["n"]] else lab["c1"]][:1]
        ch = {"lineup": c["n"], "order": [lab["c1"], lab["c2"]], "alternates": {lab["c1"]: one},
              "closing": ["A closing line of more than eight words for this test."], "title": "T", "caption": "C",
              "why": "w"}
        got, why = ED.check_choice(ch, cands, labels, alts, 24, ED.EDITORS["openai:gpt-6.1-sol"])
        self.assertIsNone(why)
        self.assertEqual(len(got["slots"][1]["alternates"]), 2)
        self.assertNotIn("c1x", got["slots"][1]["alternates"])

    def test_a_cut_is_a_candidate_in_one_slot_only(self):
        lu = enumeration2()                                    # build 194: c3 is listed for both clip slots
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu)
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, {})
        c = self.cand(cands, "h1", ["c1", "c2"])
        lab = {v: k for k, v in labels.items()}
        self.assertIn(lab["c3"], alts[c["n"]]["c1"])
        self.assertIn(lab["c3"], alts[c["n"]]["c2"])
        ch = {"lineup": c["n"], "order": [lab["c1"], lab["c2"]],
              "alternates": {"opener": [lab["h2"]], lab["c1"]: [lab["c3"]], lab["c2"]: [lab["c3"]]},
              "closing": ["A closing line of more than eight words for this test."], "title": "T", "caption": "C",
              "why": "w"}
        got, why = ED.check_choice(ch, cands, labels, alts, 24, ED.EDITORS["openai:gpt-6.1-sol"])
        self.assertIsNone(why)
        every = [x for s in got["slots"] for x in [s["pick"], *s["alternates"]]]
        self.assertEqual(len(every), len(set(every)), got["slots"])
        self.assertIn("c3", got["slots"][1]["alternates"])     # the earlier slot keeps it
        self.assertNotIn("c3", got["slots"][2]["alternates"])

    def test_the_prompt_names_what_was_refused_and_each_storys_size(self):
        lu = dict(enumeration2(), stories={"S1": {"moments_in_pool": 9, "channels_in_pool": 6, "lineups": 11,
                                                   "generated_at": "2026-12-03T05:30:00+00:00"}})
        ex = {"moments": [{"cut": "c1", "source": "m1", "video": "vB", "start": 0.0, "end": 13.0, "channel": "Chan B",
                           "text": "a host's question", "check": "step A, first family", "why": "NOT_OWN_SINCERE"}]}
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu, ex)
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, ex)
        self.assertIn("9 moments from 6 channels, 11 line-ups land the runtime", prompt)
        self.assertIn("1.0 h older than this read", prompt)
        self.assertIn("a host's question\" refused at step A, first family: NOT_OWN_SINCERE", prompt)


class TheSeries(unittest.TestCase):
    """The assignment's Phase 3 and the execution owner's overnight order (8 Dec 19:27 ET): episodes 2 and 3 each on a
    different current story. A story THIS acceptance already delivered is never shown again; one delivered before it
    (186/186b, 2 Dec) is shown with the editor told (a preference, never a rule)."""

    def two_stories(self):
        lu = enumeration2()
        s2 = []
        for x in lu["lineups"]:
            y = dict(x, story="S2", headline="Another story", ids=["s2_" + i for i in x["ids"]], clips=[])
            for c in x["clips"]:
                c2 = dict(c, id="s2_" + c["id"], source="s2_" + c["source"], video="s2_" + c["video"])
                c2["spec"] = dict(c["spec"], moment_id=c2["source"])
                y["clips"].append(c2)
            s2.append(y)
        return dict(lu, lineups=lu["lineups"] + s2)

    def test_a_story_this_acceptance_delivered_is_never_shown_again(self):
        lu = self.two_stories()
        ex = {"delivered": [{"title": "A story", "at": "2026-12-09", "story_id": "S1", "acceptance": True,
                             "episode_no": 1, "build_no": 196}]}
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu, ex)
        self.assertTrue(cands)
        self.assertEqual({c["story"] for c in cands}, {"S2"})
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, ex)
        self.assertIn('"A story" [THIS ACCEPTANCE, episode 1]', prompt)
        self.assertIn("each of its episodes on a different current story", prompt)

    def test_a_story_delivered_before_the_acceptance_is_still_shown_and_only_named(self):
        lu = self.two_stories()
        ex = {"delivered": [{"title": "A story", "at": "2026-12-02", "story_id": "S1"}]}
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu, ex)
        self.assertEqual({c["story"] for c in cands}, {"S1", "S2"})
        prompt, *_ = ED.prompt_of(lu, cands, cuts, rankpos, ex)
        self.assertIn("ALREADY DELIVERED TO THE OWNER", prompt)
        self.assertNotIn("THIS ACCEPTANCE", prompt)


def whole_enumeration(sets, story, hook, support):
    """Each slot's replacements read from every enumerated key, as alternates() read them before build 196."""
    sup = frozenset(support)
    out = {"opener": {h for s, h, r in sets if s == story and r == sup and h != hook}}
    for c in support:
        others = sup - {c}
        out[c] = {y for s, h, r in sets if s == story and h == hook and others <= r and len(r) == len(sup)
                  for y in r - others if y != c}
    return out


class TheScale(unittest.TestCase):
    """Build 196 (8 Dec 2026): the 48 h editor spent 13 min 04 s of its 15 building its prompt (alternates() read all
    135,246 enumerated keys three times for every line-up of a story); a larger window would have been killed before
    its call. Held: the replacements read through the index are those the whole enumeration gives, for every line-up
    of two stories; and the enumeration is indexed once for a whole ranking, whatever its number of line-ups."""

    def test_every_lineups_replacements_are_those_of_the_whole_enumeration(self):
        lu = TheSeries.two_stories(None)
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu)
        index = ED.set_index(sets)
        self.assertTrue(len(sets) >= 20)
        for s, h, r in sets:
            for order in (sorted(r), sorted(r, reverse=True)):
                self.assertEqual(ED.replacements(index, s, h, order), whole_enumeration(sets, s, h, order),
                                 (s, h, order))

    def test_the_enumeration_is_indexed_once_for_a_whole_ranking(self):
        lu = TheSeries.two_stories(None)
        real, calls = ED.set_index, []

        def counted(sets):
            calls.append(len(sets))
            return real(sets)
        with mock.patch.object(ED, "set_index", counted):
            cands, *_ = ED.ranked_candidates(lu)
        self.assertTrue(cands)
        self.assertEqual(calls, [len({(x["story"], x["ids"][0], frozenset(x["ids"][1:])) for x in lu["lineups"]})])


if __name__ == "__main__":
    unittest.main()
