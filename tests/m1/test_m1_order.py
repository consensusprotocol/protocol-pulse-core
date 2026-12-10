"""THE ORDER OF PAID STEPS (the execution owner, 9 Dec 2026 22:50 ET, D; the audit read launch.py as paying the editor
BEFORE the shortlist screen, which the code confirmed): free filters and ranking -> the screen on the short list
(recorded evidence first) inside its own time budget -> the editor's one call on what survives, as screened -> the
seal. Held on test_m1_episode's harness (every stage stubbed at its seam; no socket): the screen runs before any
editor call; with no survivor the editor is never asked; a line-up the screen did not finish is neither a survivor nor
a refusal; the editor is shown the survivors as screened (a filler-completed one included) and a survivor kept as
screened is sealed without another screen, while a retry or another order is screened again."""
import json
import os
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import editor as ED
from m1 import episode as EP

import test_m1_episode as T


class TheOrder(T.TheEpisode):
    def editor_calls(self, fake):
        return [i for i, (s_, _) in enumerate(fake.calls) if "m1/editor.py" in s_]

    def test_the_screen_runs_before_the_editor_and_the_editor_sees_only_the_survivors(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        first_editor = self.editor_calls(fake)[0]
        manifests = [i for i, (s_, _) in enumerate(fake.calls) if "m1/write_manifest.py" in s_]
        self.assertLess(manifests[0], first_editor)                  # the short list's screen manifest came first
        self.assertTrue(self.screens and all(x["choice"].get("screen_only") for x in self.screens))
        surv = fake.excludes[24]["survivors"]
        self.assertEqual([[s_["pick"] for s_ in x["slots"]] for x in surv], [["a", "b", "c"]])
        self.assertEqual(len(self.screens), 1)                       # kept as screened: sealed without another screen
        self.assertTrue(self.seals[0]["choice"].get("screened_before_the_editor"))
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_with_no_survivor_the_editor_is_never_asked(self):
        self.screen_status = {"a": "FAIL", "a_alt": "FAIL"}
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"]), 48: T.enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(self.editor_calls(fake), [])
        self.assertEqual(self.seals, [])
        self.assertEqual(ep["outcome"], EP.ABSTENTION)
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertEqual((w24["short_list"]["candidates"], w24["survivors"]), (1, []))

    def test_an_unfinished_screen_is_neither_a_survivor_nor_a_refusal(self):
        self.screen_status = {"b": "UNMEASURED", "b_alt": "UNMEASURED"}
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"]) + T.enum("S2", ["d", "e", "f"])}, {})
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertNotIn("S1", {k[0] for k in w24["survivors"]})
        self.assertIn(["S2", "d", ["e", "f"]], w24["survivors"])
        self.assertNotIn(["S1", "a", ["b", "c"]], fake.excludes[24]["keys"])   # unknown is never a refusal

    def test_a_short_list_left_unanswered_is_an_infrastructure_failure_never_an_abstention(self):
        """10 Dec 2026: the out edge (Heimdall) and the paid visual check now run in the screen; an outage there leaves
        every line-up unfinished, and that is never 'no suitable material' (the execution owner's rule E, 9 Dec)."""
        self.screen_status = {"a": "UNMEASURED", "a_alt": "UNMEASURED"}
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"])}, {})
        self.assertEqual((self.editor_calls(fake), self.seals), ([], []))
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "screen (unanswered)"))
        self.assertIn("for want of answers", ep["why"])
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertEqual([u["key"] for u in w24["unfinished"]], [["S1", "a", ["b", "c"]]])

    def test_the_screens_time_budget_stops_the_screen_and_refuses_nothing(self):
        with mock.patch.object(EP, "SCREEN_BUDGET_S", 0):
            fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"])},
                               {24: {"decision": "choose", "choices": [T.choice("S1", ["a", "b", "c"])]}})
        self.assertEqual((self.screens, self.editor_calls(fake), self.seals), ([], [], []))
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertEqual(w24["screen_stopped"], "the screen's time budget")
        self.assertEqual(ep["outcome"], EP.ABSTENTION)

    def test_another_order_than_the_screened_one_is_screened_again(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [T.choice("S1", ["a", "c", "b"])]}})
        self.assertEqual(len(self.screens), 2)                        # the survivor, then the editor's other order
        self.assertFalse(self.seals[0]["choice"].get("screened_before_the_editor"))


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:      # the harness only, not its tests twice
    setattr(TheOrder, _name, None)


class TheSurvivorCandidates(unittest.TestCase):
    def test_a_filler_completed_survivor_is_shown_with_its_screened_alternates(self):
        lu = {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 7.6, "band": [36.7, 51.5],
              "lineups": [T.lineup("S1", ["a", "b", "c"])],
              "stories": {"S1": {"headline": "h", "playable": [T.cut("f_third", channel="f", video="vf")]}}}
        surv = [{"story": "S1", "headline": "h", "slots": [{"pick": "a", "alternates": []},
                                                           {"pick": "f_third", "alternates": ["b"]},
                                                           {"pick": "c", "alternates": []}]}]
        cands, cuts, sets, rankpos, without = ED.ranked_candidates(lu, {"survivors": surv})
        self.assertEqual([(c["hook"], c["support"], c["alts"]["f_third"]) for c in cands],
                         [("a", ["f_third", "c"], ["b"])])
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, {"survivors": surv})
        self.assertIn("the words of f_third", prompt)

    def test_a_survivor_of_a_story_this_acceptance_delivered_is_left_out(self):
        lu = {"lineups": [T.lineup("S1", ["a", "b", "c"])], "stories": {}}
        surv = [{"story": "S1", "slots": [{"pick": x, "alternates": []} for x in ("a", "b", "c")]}]
        cands, *_ = ED.ranked_candidates(lu, {"survivors": surv, "delivered": [{"story_id": "S1", "acceptance": True}]})
        self.assertEqual(cands, [])


if __name__ == "__main__":
    unittest.main()


class TheRealManifest(unittest.TestCase):
    """The free end-to-end replay of build 198's 24 h window (9 Dec 2026) found every pre-editor screen manifest
    failing (write_manifest needs the choice's window_h), so no screen ran and the window passed as 'nothing
    survived': the harness's fake executor never runs the real writer. Held with the REAL m1/write_manifest.py: a
    short-list choice (episode.choice_of) is written, names no editor as its author, and a writer's failure in the
    short-list screen is an infrastructure failure, never a silent skip."""

    def test_a_short_list_choice_is_written_by_the_real_manifest_writer(self):
        import tempfile
        import shutil
        from m1 import write_manifest as WM
        tmp = tempfile.mkdtemp(prefix="m1_realman_")
        self.addCleanup(shutil.rmtree, tmp, True)
        lu = {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 14.3, "band": [30.0, 51.5],
              "lineups": T.enum("S1", ["a", "b", "c"]), "stories": {"S1": {"moments_in_pool": 3, "playable": []}}}
        lj = os.path.join(tmp, "lu.json")
        json.dump(lu, open(lj, "w"))
        cands, *_ = ED.ranked_candidates(lu, {})
        ch = EP.choice_of(cands[0], 24.0)
        chf, man = os.path.join(tmp, "c.json"), os.path.join(tmp, "m.json")
        json.dump(ch, open(chf, "w"))
        self.assertEqual(WM.main(["--choice", chf, "--lineups", lj, "--out-json", man, "--out-md", man[:-5] + ".md"]),
                         0)
        got = json.load(open(man))
        self.assertEqual([s_["pick"]["moment_id"] for s_ in got["slots"]], ["a", "b", "c"])
        self.assertIn("no editor yet", got["editor"]["by"])

    def test_a_filler_completed_line_up_is_written_by_the_real_manifest_writer(self):
        """A survivor whose slot the fillers completed (a cut only the story's playable list holds, in no enumerated
        line-up) is written by the real writer, its pick's words taken from that list (cuts_of)."""
        import tempfile
        import shutil
        from m1 import write_manifest as WM
        tmp = tempfile.mkdtemp(prefix="m1_realman_fill_")
        self.addCleanup(shutil.rmtree, tmp, True)
        filler = dict(T.cut("f_third", channel="f", video="vf"), spec={"moment_id": "f_third", "text": "the words of f_third"})
        lu = {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 14.3, "band": [30.0, 51.5],
              "lineups": T.enum("S1", ["a", "b", "c"]),
              "stories": {"S1": {"headline": "headline S1", "moments_in_pool": 4, "playable": [filler]}}}
        lj = os.path.join(tmp, "lu.json")
        json.dump(lu, open(lj, "w"))
        ch = {"story": "S1", "headline": "headline S1", "slots": [{"pick": "a", "alternates": ["a_alt"]},
                                                                  {"pick": "f_third", "alternates": ["b"]},
                                                                  {"pick": "c", "alternates": ["c_alt"]}],
              "closing": ["A closing line long enough to stand here as written."], "title": "t", "caption": "c",
              "why": "w", "bridges": {}, "window_h": 24.0,
              "editor": {"by": "test", "vendor": "openai", "family": "gpt"}}
        chf, man = os.path.join(tmp, "c.json"), os.path.join(tmp, "m.json")
        json.dump(ch, open(chf, "w"))
        self.assertEqual(WM.main(["--choice", chf, "--lineups", lj, "--out-json", man, "--out-md", man[:-5] + ".md"]),
                         0)
        got = json.load(open(man))
        self.assertEqual(got["slots"][1]["pick"]["moment_id"], "f_third")
        self.assertEqual(got["slots"][1]["pick"]["text"], "the words of f_third")

    def test_a_manifest_failure_in_the_short_list_screen_is_an_infrastructure_failure(self):
        h = TheOrder("test_the_screen_runs_before_the_editor_and_the_editor_sees_only_the_survivors")
        h.setUp()
        self.addCleanup(h.doCleanups)
        orig = T.Fake.__call__

        def failing(fself, cmd, env, timeout, log):
            if "m1/write_manifest.py" in " ".join(map(str, cmd)):
                return 1
            return orig(fself, cmd, env, timeout, log)
        with mock.patch.object(T.Fake, "__call__", failing):
            fake, ep = h.go({24: T.enum("S1", ["a", "b", "c"])}, {})
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "screen manifest"))


class TheBudget(T.TheEpisode):
    """Build 199 (10 Dec 2026, 00:52 ET): line-up #2's screen was given the screen budget's end as its deadline (743 s),
    was cut off by timeout (exit 124) before it wrote its answers, ran once more with 71 s, and two screens without
    answers ended the episode as an infrastructure failure. Held: the budget only gates STARTING a screen; a started
    screen's deadline is the build share less the editor and a seal; a screen cut off by its deadline leaves the
    window unfinished (neither a survivor nor a refusal) and the episode goes on; any other screen that answers nothing
    twice is still an infrastructure failure."""

    def run_with(self, seal):
        with mock.patch.object(ML, "seal_stage", seal):
            return self.go({24: T.enum("S1", ["a", "b", "c"]) + T.enum("S2", ["d", "e", "f"]),
                            48: T.enum("S3", ["g", "h", "i"])}, {})

    def test_a_started_screen_has_the_build_share_less_the_editor_and_a_seal(self):
        seen = []

        def seal(o, p, build_no, build_id, manifest, sh_, env, delivered=None, screen=False):
            seen.append(sh_["build_at"])
            return self.fake_seal(o, p, build_no, build_id, manifest, sh_, env, delivered, screen)
        fake, ep = self.run_with(seal)
        want = ML.EPISODE["build_at"] - EP.SEAL_NEED_S - EP.EDITOR_NEED_S
        self.assertTrue(seen)
        self.assertTrue(all(abs(x - want) < 1e-6 for x in seen), (seen, want))

    def test_a_screen_cut_off_by_its_deadline_leaves_the_window_unfinished_and_the_episode_goes_on(self):
        def seal(o, p, build_no, build_id, manifest, sh_, env, delivered=None, screen=False):
            if screen and "S1" in json.dumps(json.load(open(manifest))["choice"].get("story")):
                d = tempfile.mkdtemp(prefix="screen_", dir=self.tmp)
                json.dump({"now": "2026-12-10T05:00:00+00:00", "run": {}}, open(os.path.join(d, "M1_RECORD.json"), "w"))
                return 124, d, 743.0                  # cut off: no SCREEN.json
            return self.fake_seal(o, p, build_no, build_id, manifest, sh_, env, delivered, screen)
        fake, ep = self.run_with(seal)
        self.assertNotEqual(ep["outcome"], EP.INFRA, ep.get("why"))
        w24 = next(x for x in ep["windows"] if x["window_h"] == 24)
        self.assertIn("ran out of the build's time", w24["screen_stopped"])
        self.assertTrue(any(x["window_h"] == 48 for x in ep["windows"]))   # the episode went on to the next window
        self.assertEqual(fake.excludes.get(24, {}).get("keys", []), [])     # unfinished: never a refusal

    def test_a_screen_that_answers_nothing_twice_for_another_reason_is_still_an_infrastructure_failure(self):
        def seal(o, p, build_no, build_id, manifest, sh_, env, delivered=None, screen=False):
            if screen:
                d = tempfile.mkdtemp(prefix="screen_", dir=self.tmp)
                json.dump({"now": "2026-12-10T05:00:00+00:00", "run": {}}, open(os.path.join(d, "M1_RECORD.json"), "w"))
                return 3, d, 12.0
            return self.fake_seal(o, p, build_no, build_id, manifest, sh_, env, delivered, screen)
        fake, ep = self.run_with(seal)
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "screen"))


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:
    setattr(TheBudget, _name, None)


class TheSurvivorsAlternates(unittest.TestCase):
    """Build 200 (10 Dec 2026, 01:53 ET): both survivors reached the editor with NO alternate in any slot (the screen
    refused every alternate), and the editor's own rule (a slot without an alternate is refused before any paid step)
    refused its every answer. Held: a survivor slot keeps its screened alternates first, then the enumeration's (never a
    cut refused in that role after the clip before it), and the editor's answer for it is usable."""

    def lu(self):
        return {"clock": "2026-12-10T03:00:00+00:00", "window_h": 24, "tail_s": 14.3, "band": [30.0, 51.5],
                "lineups": T.enum("S1", ["a", "b", "c"]), "stories": {"S1": {"moments_in_pool": 3, "playable": []}}}

    def test_a_survivor_with_no_screened_alternate_gets_the_enumerations_and_never_a_refused_one(self):
        surv = [{"story": "S1", "headline": "h", "slots": [{"pick": x, "alternates": []} for x in ("a", "b", "c")]}]
        cands, *_ = ED.ranked_candidates(self.lu(), {"survivors": surv})
        self.assertEqual(cands[0]["alts"], {"opener": ["a_alt"], "b": ["b_alt"], "c": ["c_alt"]})
        ex = {"survivors": surv, "moments": [{"cut": "b_alt", "scope": "any", "check": "the render's lock"}]}
        cands, *_ = ED.ranked_candidates(self.lu(), ex)
        self.assertEqual(cands[0]["alts"]["b"], [])                  # a refused cut is never offered

    def test_the_editors_answer_for_it_is_usable(self):
        surv = [{"story": "S1", "headline": "h", "slots": [{"pick": x, "alternates": []} for x in ("a", "b", "c")]}]
        lu = self.lu()
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(lu, {"survivors": surv})
        prompt, labels, alts = ED.prompt_of(lu, cands, cuts, rankpos, {"survivors": surv})
        lab = {v: k for k, v in labels.items()}
        answer = {"lineup": 1, "order": [lab["b"], lab["c"]], "alternates": {"opener": [], lab["b"]: [], lab["c"]: []},
                  "closing": ["A closing line long enough to stand here as written."], "title": "t", "caption": "c",
                  "why": "w", "bridge": None}
        got, why = ED.check_choice(answer, cands, labels, alts, 24, ED.EDITORS["openai:gpt-6.1-sol"])
        self.assertIsNotNone(got, why)
        self.assertTrue(all(s_["alternates"] for s_ in got["slots"]))


class TheSealsFallbacks(T.TheEpisode):
    """A survivor kept as screened is sealed with fallbacks: its screened alternates first, then the editor's (build 200:
    a screened slot can have none, and the seal's later checks then had nothing to fall back on)."""

    def test_the_sealed_survivor_carries_the_editors_alternates_where_the_screen_left_none(self):
        self.screen_status = {"a_alt": "FAIL", "b_alt": "FAIL", "c_alt": "FAIL"}
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        ch = T.choice("S1", ["a", "b", "c"])
        for s_, alt in zip(ch["slots"], ("x1", "x2", "x3")):
            s_["alternates"] = [alt]                        # the editor's (enumeration) alternates
        fake, ep = self.go({24: T.enum("S1", ["a", "b", "c"])}, {24: {"decision": "choose", "choices": [ch]}})
        sealed = self.seals[0]["choice"]
        self.assertTrue(sealed.get("screened_before_the_editor"))
        self.assertEqual([s_["alternates"] for s_ in sealed["slots"]], [["x1"], ["x2"], ["x3"]])


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:
    setattr(TheSealsFallbacks, _name, None)


class TheShortcutsRefusals(unittest.TestCase):
    """Build 201 (10 Dec 2026): its survivor was screened a second time (821.6 s) only because a screened opener
    ALTERNATE had been refused by the second survivor's screen. A survivor goes back to the screen only when a PICK is
    refused since (episode.slots_refused, picks_only); a refused alternate leaves the seal's fallbacks
    (episode.live_alternates), in its slot's role after the pick before it (A.2)."""

    def setUp(self):
        self.lu = {"lineups": T.enum("S1", ["a", "b", "c"]), "stories": {}}
        self.slots = [{"pick": "a", "alternates": ["a_alt"]}, {"pick": "b", "alternates": ["b_alt"]},
                      {"pick": "c", "alternates": ["c_alt"]}]

    def test_a_refused_alternate_never_sends_the_picks_back(self):
        refused = {"moments": [{"cut": "a_alt", "scope": "any"}]}
        self.assertTrue(EP.slots_refused(self.slots, self.lu, refused))            # the rule as 201 ran it
        self.assertFalse(EP.slots_refused(self.slots, self.lu, refused, picks_only=True))
        self.assertEqual(EP.live_alternates(["a_alt", "b_alt"], 0, ["a", "b", "c"], self.lu, refused), ["b_alt"])

    def test_a_refused_pick_still_does(self):
        refused = {"moments": [{"cut": "b", "scope": "any"}]}
        self.assertTrue(EP.slots_refused(self.slots, self.lu, refused, picks_only=True))

    def test_an_opener_only_refusal_leaves_a_supporting_alternate_in_place(self):
        refused = {"moments": [{"cut": "b_alt", "scope": "opener"}]}
        self.assertEqual(EP.live_alternates(["b_alt"], 1, ["a", "b", "c"], self.lu, refused), ["b_alt"])
        self.assertEqual(EP.live_alternates(["b_alt"], 0, ["a", "b", "c"], self.lu, refused), [])
