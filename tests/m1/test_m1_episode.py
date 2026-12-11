"""`m1/launch.py episode` (launch_episode / end_episode), its own behaviour with the stages stubbed at their seams (no
process, no model, no message: a fake executor writes what m1/lineups.py, m1/editor.py and m1/write_manifest.py would;
seal_stage and render_deliver are replaced). Held: a refused line-up falls to the editor's next choice and only a SEALED
pin is rendered; when every choice of a window is refused the next window's editor gets them excluded and named; an
infrastructure failure at the seal runs the same manifest once more, then ends as an infrastructure failure with a
resume command; no line-up anywhere is an editorial abstention and no model is asked; a render that stopped without a
verdict runs once more, a verdict HOLD never; a delivered pin is never offered again; the attempt closes by outcome and
a delivery sends the caption and the first comment before the END card. The execution owner's corrections of 3 Dec
(after build 191): A, what a check refused (recorded, screened or sealed) reaches every later editor call excluded with
its moment and span, and a choice holding it is cleared of it before anything is asked; B, a supporting slot with no
passing candidate is filled from the same story (a third channel first, else the opener's once with the supply
exception; never the other clip's channel), and a choice with nothing left is refused before any seal; C, recorded
refusals reach the very first editor call, and every choice's shortlist is screened before any full seal."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import episode as EP
from m1 import bankfile as BF
import lean_ops as LO  # noqa: E402

REAL_SEAL, REAL_RENDER, REAL_DELIVERED = ML.seal_stage, ML.render_deliver, EP.DELIVERED_FILE

PIN = {"headline": "A story", "segments": [
    {"role": "hook", "channel": "Chan A", "video_id": "vA", "start": 10.0, "end": 20.0, "age_h_at_seal": 5.1},
    {"role": "clip", "channel": "Chan B", "video_id": "vB", "start": 30.0, "end": 40.0, "age_h_at_seal": 6.2},
    {"role": "clip", "channel": "Chan C", "video_id": "vC", "start": 50.0, "end": 60.0, "age_h_at_seal": 7.3}]}


def cut(cid, channel=None, video=None, source=None):
    return {"id": cid, "source": source or cid, "channel": channel or cid.split("_")[0], "video": video or cid,
            "start": 0.0, "end": 13.0, "age_h": 5.0, "s": 13.0, "text": f"the words of {cid}"}


def lineup(story, ids):
    return {"story": story, "headline": f"headline {story}", "ids": ids, "channels": 3, "seconds": 39.0,
            "no_line_ok": False, "oldest_h": 5.0, "rank": 1, "clips": [cut(x) for x in ids]}


def enum(story, ids):
    """D (9 Dec 2026 22:50 ET): the enumeration as m1/lineups.py writes it for one line-up whose every slot has an
    alternate (ids[j] + "_alt" in its place makes an enumerated line-up too), so the short list can screen it before
    the editor is asked."""
    return [lineup(story, ids)] + [lineup(story, ids[:j] + [ids[j] + "_alt"] + ids[j + 1:]) for j in range(len(ids))]


def choice(story, ids):
    return {"story": story, "headline": f"headline {story}", "slots": [{"pick": x, "alternates": [x + "_alt"]}
                                                                         for x in ids],
            "closing": ["a closing line"], "title": "t", "caption": "c", "why": "w", "bridges": {}, "window_h": 24,
            "editor": {"by": "test", "vendor": "openai", "family": "gpt"}}


class Fake:
    """The executor: line-ups and the editor's choices per window as the test sets them; the manifest written."""

    def __init__(self, lineups, choices, stories=None):
        self.lineups, self.choices, self.calls, self.excludes = lineups, choices, [], {}
        self.stories = stories or {}

    def __call__(self, cmd, env, timeout, log):
        s = " ".join(map(str, cmd))
        self.calls.append((s, dict(env or {})))
        if "m1/lineups.py" in s:
            w = float(cmd[cmd.index("--story-hours") + 1])
            with open(cmd[cmd.index("--json") + 1], "w") as f:
                json.dump({"clock": "2026-12-03T06:30:00+00:00", "window_h": w, "tail_s": 14.3, "band": [36.7, 51.5],
                           "stories": self.stories.get(w, {}), "lineups": self.lineups.get(w, [])}, f)
        elif "m1/editor.py" in s:
            out, lj = cmd[cmd.index("--out") + 1], cmd[cmd.index("--lineups") + 1]
            w = json.load(open(lj))["window_h"]
            with open(cmd[cmd.index("--exclude") + 1]) as f:
                self.excludes[w] = json.load(f)
            got = self.choices.get(w) or {"decision": "abstain", "why": "nothing compelling"}
            rec = {"decision": got["decision"], "why": got.get("why"), "choices": got.get("choices", []),
                   "answered_by": "openai:gpt-6.1-sol", "editor_note": "openai:gpt-6.1-sol answered"}
            with open(out, "w") as f:
                json.dump(rec, f)
            for i, ch in enumerate(rec["choices"], 1):
                with open(f"{out[:-5]}_choice{i}.json", "w") as f:
                    json.dump(ch, f)
        elif "m1/write_manifest.py" in s:
            with open(cmd[cmd.index("--choice") + 1]) as f:
                ch = json.load(f)
            with open(cmd[cmd.index("--out-json") + 1], "w") as f:
                json.dump({"manifest": cmd[cmd.index("--choice") + 1], "choice": ch}, f)
        return 0


class TheEpisode(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_episode_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.p = LO.paths(os.path.join(self.tmp, "run"))
        for k in ("logs", "ns", "work", "spend"):
            os.makedirs(self.p[k], exist_ok=True)
        saved = {k: getattr(LO, k) for k in ("RUN", "RELEASE_WT", "RELEASE_BRANCH", "PATHC_BRANCH", "DRIVER",
                                             "head_pushed", "preconditions", "launch", "restore", "env_instance",
                                             "REQUESTS", "in_ns", "_end", "start", "SERVICES")}
        self.addCleanup(lambda: [setattr(LO, k, v) for k, v in saved.items()])
        import controls as CT
        saved_ct = {k: getattr(CT, k) for k in ("why_not", "claim", "attempt_path")}
        self.addCleanup(lambda: [setattr(CT, k, v) for k, v in saved_ct.items()])
        ML.configure_episode(301, 1, EP.WINDOWS)
        ML.EPISODE.clear()
        self.seals, self.renders, self.sealed, self.screens = [], [], [], []
        self.recorded, self.screen_status, self.seal_refuses = [], {}, []
        for pt in (mock.patch.object(LO, "preconditions", lambda *a, **k: True),
                   mock.patch.object(EP, "recorded_refusals", lambda *a, **k: list(self.recorded)),
                   mock.patch.object(EP, "recorded_verdicts", lambda *a, **k: {}),
                   mock.patch.object(EP, "recorded_evidence", lambda *a, **k: {}),
                   mock.patch.object(LO, "finish", lambda o, record, d: 0),
                   mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)),
                   mock.patch.object(ML, "ytdlp_shim", lambda p, write=True: os.path.join(p["run"], "bin")),
                   mock.patch.object(ML, "seal_stage", self.fake_seal),
                   mock.patch.object(ML, "render_deliver", self.fake_render),
                   mock.patch.object(EP, "EP_ROOT", os.path.join(self.tmp, "episodes")),
                   mock.patch.object(EP, "DELIVERED_FILE", os.path.join(self.tmp, "episodes", "DELIVERED.json")),
                   mock.patch.object(BF, "PATH", os.path.join(self.tmp, "BANK.json")),   # R2: the test's own bank
                   mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(self.tmp, "spend"),
                                                "PP_SPEND_CAP_USD": "5.00"})):   # the launch's --ceiling-usd 5.00
            pt.start()
            self.addCleanup(pt.stop)
        self.seal_results, self.render_results = [], []

    def fake_seal(self, o, p, build_no, build_id, manifest, sh_, benv, delivered=None, screen=False):
        with open(manifest) as f:
            ch = json.load(f)["choice"]
        d = tempfile.mkdtemp(prefix="screen_" if screen else "seal_", dir=self.tmp)
        if screen:                                     # the screen: each candidate's status as the test sets it
            self.screens.append({"choice": ch, "build_id": build_id})
            cands = {}
            for i, s_ in enumerate(ch["slots"]):
                for j, x in enumerate([s_["pick"], *s_.get("alternates", [])]):
                    st = self.screen_status.get(x) or "PASS"
                    cands[f"{i}.{j}"] = {"moment_id": x, "source": x, "video_id": x, "start": 0.0, "end": 13.0,
                                         "channel": x.split("_")[0], "status": st,
                                         "stage": "screen" if st == "PASS" else "step A, first family",
                                         "why": None if st == "PASS" else "test refusal"}
            with open(os.path.join(d, "SCREEN.json"), "w") as f:
                json.dump({"candidates": cands}, f)
            with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
                json.dump({"now": "2026-12-08T00:00:00+00:00", "run": {},
                           "result": {"outcome": "SCREENED", "stage": "screen", "why": "test"}}, f)
            return 0, d, 1.0
        self.seals.append({"manifest": manifest, "build_id": build_id, "delivered": delivered, "window":
                           benv.get("PP_WINDOW_H"), "choice": ch})
        outcome, stage = self.seal_results.pop(0)
        refuse = self.seal_refuses.pop(0) if self.seal_refuses else []
        cands = {f"9.{n}": {"spec": {"moment_id": "src_" + x, "channel": x.split("_")[0], "text": f"the words of {x}"},
                            "moment_id": x, "status": "FAIL",
                            "checks": {"step_a_first": {"backend": "test", "fails": ["NOT_OWN_SINCERE"]}}}
                 for n, x in enumerate(refuse)}
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"now": "2026-12-08T00:00:00+00:00", "run": {"candidates": cands},
                       "result": {"outcome": outcome, "stage": stage, "why": f"{outcome} why"}}, f)
        if outcome == "SEALED":
            with open(os.path.join(d, ML.PIN_NAME), "w") as f:
                json.dump(PIN, f)
            self.sealed.append(d)
        return (0 if outcome == "SEALED" else 3), d, 1.0

    def fake_render(self, o, record, d, pin, run, sh_, run_name, build_id, window_h, revise_of=None, label=None):
        self.renders.append({"pin": pin, "label": label, "build_id": build_id})
        st = self.render_results.pop(0)
        if st.get("log") is not None:
            said = os.path.join(self.tmp, f"{build_id}.render.log")
            with open(said, "w") as f:
                f.write(st["log"])
            st = dict(st, said=said)
        if st["ok"]:
            rd = ML.run_dir_outside(self.p, st["run_dir"])
            os.makedirs(rd, exist_ok=True)
            for name, obj in (("TELEGRAM_DELIVERY.json", {"messages": [
                    {"key": "video:16x9", "message_id": "1"}, {"key": "kit", "message_id": "5", "publish_kit":
                                                               "SUGGESTED TITLE: t\n\nFIRST COMMENT:\ncredits: @a @b\n\U0001F9E1"}]}),
                              ("edl.json", {"caption": "A caption in the clips' words.", "title": "t"}),
                              ("ATTESTATION.json", {"review_flags": ["This video runs 55 seconds, shorter than usual."]})):
                with open(os.path.join(rd, name), "w") as f:
                    json.dump(obj, f)
        return st

    def go(self, lineups, choices, deadline_s=20000, dry=False, stories=None):
        fake = Fake(lineups, choices, stories)
        o = LO.Ops(dry, run=fake, p=self.p, out=lambda *_: None)
        ML.launch_episode(o, 301, deadline_s, episode_no=1)
        return fake, ML.EPISODE

    OK = {"stage": "delivery", "ok": True, "exit": 0, "run_dir": "/home/ultron/protocol_pulse/runs/pinned_x"}

    def test_a_refused_lineup_falls_to_the_next_choice_and_only_the_sealed_pin_is_rendered(self):
        self.seal_results = [("HARD_REJECTED", "medley"), ("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"]),
                                                                   choice("S2", ["d", "e", "f"])]}})
        self.assertEqual([os.path.basename(s["manifest"]) for s in self.seals],
                         ["manifest_w24_1.json", "manifest_w24_2.json"])
        self.assertEqual(len(self.renders), 1)
        self.assertEqual(self.renders[0]["pin"], os.path.join(self.sealed[0], ML.PIN_NAME))
        self.assertIn("episode 1", self.renders[0]["label"])
        self.assertEqual(ep["outcome"], EP.DELIVERED)
        self.assertEqual([e["pin"] for e in EP.read_delivered()], [self.renders[0]["pin"]])
        self.assertEqual(ep["first_comment"], "credits: @a @b\n\U0001F9E1")
        self.assertEqual(ep["flags"], ["This video runs 55 seconds, shorter than usual."])
        self.assertEqual(self.seals[0]["window"], "24")

    def test_every_refusal_reaches_the_next_windows_editor_excluded_and_named(self):
        self.seal_results = [("HARD_REJECTED", "clips"), ("HARD_REJECTED", "lines")]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"]),             # D: 48 h holds another story, so its
                            48: enum("S1", ["a", "b", "c"]) + enum("S3", ["d", "e", "f"])},   # editor is asked
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"]),
                                                                   choice("S1", ["a", "c", "b"])]}})
        first = fake.excludes[24]
        self.assertEqual((first["keys"], first["notes"], first["moments"]), ([], [], []))
        self.assertIn(["a", "b", "c"], [[s_["pick"] for s_ in x["slots"]] for x in first["survivors"]])   # D: the
        #   editor's one call is on what the screen passed, as screened
        self.assertIsInstance(fake.excludes[24]["delivered"], list)            # the editor is shown what was delivered
        self.assertEqual(fake.excludes[48]["keys"], [["S1", "a", ["b", "c"]], ["S1", "a", ["b", "c"]]])
        self.assertEqual(len(fake.excludes[48]["notes"]), 2)
        self.assertIn("refused at clips", fake.excludes[48]["notes"][0])
        self.assertEqual(self.renders, [])
        self.assertEqual(ep["outcome"], EP.ABSTENTION)
        self.assertIn("refusals", ep["why"])

    def test_an_infrastructure_failure_at_the_seal_runs_the_same_manifest_once_more_then_stops(self):
        self.seal_results = [("INDETERMINATE", "lock"), ("INDETERMINATE", "lock")]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"]),
                                                                   choice("S2", ["d", "e", "f"])]}})
        self.assertEqual(len(self.seals), 2)
        self.assertEqual(self.seals[0]["manifest"], self.seals[1]["manifest"])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "seal (lock)"))
        self.assertIn(f"--manifest {self.seals[0]['manifest']}", ep["resume"])
        self.assertEqual(self.renders, [])

    def test_a_transient_seal_failure_then_a_seal_is_delivered(self):
        self.seal_results = [("INDETERMINATE", "lock"), ("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual((len(self.seals), len(self.renders), ep["outcome"]), (2, 1, EP.DELIVERED))

    def test_no_lineup_at_any_window_is_an_abstention_and_no_model_is_asked(self):
        fake, ep = self.go({}, {})
        self.assertEqual([s for s, _ in fake.calls if "m1/editor.py" in s], [])
        self.assertEqual(len([s for s, _ in fake.calls if "m1/lineups.py" in s]), 4)
        self.assertEqual(ep["outcome"], EP.ABSTENTION)
        self.assertEqual((self.seals, self.renders), ([], []))

    def test_a_render_without_a_verdict_runs_once_more(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [{"stage": "render", "ok": False, "exit": -9, "run_dir": None, "log": "x\ny\n"},
                               dict(self.OK)]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(len(self.renders), 2)
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_a_verdict_hold_is_never_retried_and_names_the_gate(self):
        self.seal_results = [("SEALED", "seal")]
        hold = "=== VERDICT: HOLD | RELEASE STATE: HOLD_FOR_HUMAN_APPROVAL ===\n  HOLD: gates G17_onset_tail: FAIL\n"
        self.render_results = [{"stage": "render", "ok": False, "exit": 3, "run_dir": "/r/x", "log": hold}]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(len(self.renders), 1)
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "render"))
        self.assertIn("G17_onset_tail", ep["why"])
        self.assertIn("--pin", ep["resume"])
        self.assertEqual(EP.read_delivered(), [])

    def test_a_delivered_pin_is_never_offered_again(self):
        EP.record_delivered({"pin": "/x/earlier/MOMENTS_PIN_M1.json"})
        fake, ep = self.go({}, {})
        cmd = [s for s, _ in fake.calls if "m1/lineups.py" in s][0]
        for pin in (EP.M1_DELIVERED[0], "/x/earlier/MOMENTS_PIN_M1.json"):
            self.assertIn(pin, cmd)

    def test_the_dry_run_runs_nothing(self):
        with mock.patch.object(ML, "seal_stage", REAL_SEAL), mock.patch.object(ML, "render_deliver", REAL_RENDER):
            fake, ep = self.go({24: enum("S1", ["a", "b", "c"])}, {}, dry=True)
        self.assertEqual(fake.calls, [])
        self.assertFalse(os.path.exists(EP.EP_ROOT))

    def test_no_test_reaches_the_real_registry(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        before = os.path.exists(REAL_DELIVERED) and open(REAL_DELIVERED).read()
        self.go({24: enum("S1", ["a", "b", "c"])},
                {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(len(EP.read_delivered()), 1)
        self.assertEqual(os.path.exists(REAL_DELIVERED) and open(REAL_DELIVERED).read(), before)


    # ── the execution owner's corrections of 3 Dec (after build 191): A, B, C ──

    def test_c_recorded_refusals_reach_the_very_first_editor_call(self):
        self.recorded = [{"cut": "zz", "source": "src_zz", "video": "vz", "start": 1.0, "end": 9.0,
                          "check": "step A, first family", "why": "recorded"}]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])}, {})
        self.assertEqual(fake.excludes[24]["moments"], self.recorded)
        self.assertEqual(ep["recorded_refusals"], 1)

    def test_c_the_shortlist_is_screened_first_and_a_dead_opener_never_reaches_a_seal(self):
        self.screen_status = {"a": "FAIL", "a_alt": "FAIL"}
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"]) + enum("S2", ["d", "e", "f"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"]),
                                                                   choice("S2", ["d", "e", "f"])]}})
        self.assertEqual([x["choice"]["story"] for x in self.screens][0], "S1")      # D: the short list first
        self.assertNotIn("S1", {x["story"] for x in fake.excludes[24]["survivors"]})  # the dead opener's story never
        self.assertEqual([x["choice"]["story"] for x in self.seals], ["S2"])         # reaches the editor's survivors
        self.assertEqual(ep["outcome"], EP.DELIVERED)
        self.assertIn("a", {c for c, _ in ep["screens"][0]["refused"]})

    def test_a_a_seal_refusal_reaches_the_next_window_with_its_moment_and_the_choice_is_cleared_of_it(self):
        self.seal_results = [("HARD_REJECTED", "clips"), ("HARD_REJECTED", "clips")]
        self.seal_refuses = [["b"], ["b_alt"]]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"]), 48: enum("S1", ["a", "b", "c"]) + enum("S3", ["d", "e", "f"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual([x["choice"]["slots"][1]["pick"] for x in self.seals], ["b", "b_alt"])
        w48 = next(x for x in ep["windows"] if x["window_h"] == 48)
        self.assertNotIn("S1", {x["story"] for x in fake.excludes[48]["survivors"]})   # D: no S1 line-up survives
        moments = fake.excludes[48]["moments"]
        self.assertEqual({(x["cut"], x["source"]) for x in moments}, {("b", "src_b"), ("b_alt", "src_b_alt")})
        self.assertTrue(all(x["check"] == "step A, first family" for x in moments))
        self.assertEqual(ep["outcome"], EP.ABSTENTION)

    def test_b_an_exhausted_supporting_slot_is_filled_from_the_same_story_a_third_channel_first(self):
        self.screen_status = {"b": "FAIL", "b_alt": "FAIL"}
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        play = [cut("c_other", channel="c", video="vc2"), cut("a_more", channel="a", video="va2"),
                cut("f_third", channel="f", video="vf")]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])},            # D: the editor is shown the screened
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "f_third", "c"])]}},   # survivor
                           stories={24: {"S1": {"headline": "headline S1", "playable": play}}})
        slot = self.seals[0]["choice"]["slots"][1]
        self.assertEqual((slot["pick"], slot["alternates"][0]), ("f_third", "a_more"))   # the screened fallback first,
        #   then the editor's (the sealed survivor's fallbacks, build 200)
        self.assertIn("a may play once more", self.seals[0]["choice"]["supply_exception"].replace("(", "").replace(")", ""))
        self.assertNotIn("c_other", [slot["pick"], *slot["alternates"]])
        self.assertEqual(len(self.screens), 2)
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_b_no_cut_is_a_candidate_in_two_slots_after_a_fill(self):
        """Build 194: the opener's alternates were also the story's fillers for clip_02; when the opener fell to one
        of them the line-up held it twice. A filler is never another slot's pick or alternate."""
        self.screen_status = {"b": "FAIL", "b_alt": "FAIL"}
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        ch = choice("S1", ["a", "b", "c"])
        ch["slots"][0]["alternates"] = ["x_shared", "y_shared"]      # the opener's alternates, playable as clips too
        play = [cut("x_shared", channel="x", video="vx"), cut("y_shared", channel="y", video="vy"),
                cut("f_third", channel="f", video="vf")]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"])}, {24: {"decision": "choose", "choices": [ch]}},
                           stories={24: {"S1": {"headline": "headline S1", "playable": play}}})
        slots = self.seals[0]["choice"]["slots"]
        every = [x for s_ in slots for x in [s_["pick"], *s_["alternates"]]]
        self.assertEqual(len(every), len(set(every)), slots)
        self.assertEqual(slots[1]["pick"], "f_third")
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_b_a_filler_never_clashes_with_any_candidate_of_another_slot(self):
        """The replay of build 194 (8 Dec): clip_02's fillers were What Bitcoin Did while the opener's ALTERNATE was
        What Bitcoin Did: had the opener fallen to it, the seal's line-up rules would refuse. Never another slot's
        candidate's video; never the other clip's candidates' channels (R5); an opener candidate's channel only with
        the supply exception recorded."""
        lu = {"tail_s": 14.3, "band": [36.7, 51.5], "lineups": [], "stories": {"S1": {"playable": [
            cut("f_samevid", channel="q", video="v_alt"),          # the opener alternate's video: never
            cut("f_r5", channel="c2alt", video="v_r5"),            # the other clip's alternate's channel: never (R5)
            cut("f_openchan", channel="o", video="v_oc"),          # an opener candidate's channel: last, the exception
            cut("f_third", channel="t", video="v_t")]}}}
        for x in ("a", "a_alt", "c", "c_alt"):
            lu["stories"]["S1"]["playable"].append(cut(x))
        idx = {x: c for x, c in ((c["id"], c) for c in lu["stories"]["S1"]["playable"])}
        idx["a_alt"].update(channel="o", video="v_alt")
        idx["c_alt"].update(channel="c2alt", video="v_c2")
        slots = [{"pick": "a", "alternates": ["a_alt"]}, {"pick": None, "alternates": []},
                 {"pick": "c", "alternates": ["c_alt"]}]
        got = [c["id"] for c in EP.fillers(lu, "S1", slots, 1, (set(), set(), {}))]
        self.assertEqual(got, ["f_third", "f_openchan"])

    def test_b_screened_keeps_each_cut_in_one_slot_picks_first(self):
        ch = {"slots": [{"pick": "a", "alternates": ["c", "d"]}, {"pick": "b", "alternates": ["d"]},
                        {"pick": "c", "alternates": ["e"]}]}
        st = {"0.0": "FAIL", "0.1": "PASS", "0.2": "PASS", "1.0": "PASS", "1.1": "PASS", "2.0": "PASS", "2.1": "PASS"}
        slots, empty = EP.screened(ch, {"candidates": {k: {"status": v} for k, v in st.items()}})
        self.assertEqual(empty, [])
        self.assertEqual([s_["pick"] for s_ in slots], ["c", "b", "e"])     # the opener took c: slot 3 moves on
        every = [x for s_ in slots for x in [s_["pick"], *s_["alternates"]]]
        self.assertEqual(len(every), len(set(every)), slots)

    def test_b_screened_never_pairs_a_supporting_clip_with_an_earlier_picks_video_or_channel(self):
        """Build 197 (8 Dec 2026), 12 h: the opener's pick failed, its alternate (Bitcoin Magazine, video V) became the
        opener, and clip 1's only passing cut was the same Bitcoin Magazine video: the seal refused at L-y 4. Held:
        that slot is empty here (the same story's fillers are tried), and the opener's channel plays once more only
        under the supply exception, never its video, and never twice."""
        ch = {"slots": [{"pick": "p", "alternates": ["a"]}, {"pick": "s", "alternates": ["b", "c"]},
                        {"pick": "d", "alternates": []}]}
        cand = {"0.0": ("p", "FAIL", "Pomp", "vP"), "0.1": ("a", "PASS", "BM", "vV"), "1.0": ("s", "FAIL", "Swan", "vS"),
                "1.1": ("b", "FAIL", "Bloom", "vB"), "1.2": ("c", "PASS", "BM", "vV"), "2.0": ("d", "PASS", "AD", "vW")}
        scr = {"candidates": {k: {"moment_id": m, "status": s, "channel": c, "video_id": v}
                              for k, (m, s, c, v) in cand.items()}}
        slots, empty = EP.screened(ch, scr)
        self.assertEqual(([s_["pick"] for s_ in slots], empty), (["a", None, "d"], [1]))
        cand["1.2"] = ("c", "PASS", "BM", "vV2")                    # the same channel, another video
        scr = {"candidates": {k: {"moment_id": m, "status": s, "channel": c, "video_id": v}
                              for k, (m, s, c, v) in cand.items()}}
        self.assertEqual(EP.screened(ch, scr)[1], [1])             # no supply exception: still empty
        slots, empty = EP.screened(dict(ch, supply_exception="no third channel passed"), scr)
        self.assertEqual(([s_["pick"] for s_ in slots], empty), (["a", "c", "d"], []))
        cand["2.0"] = ("d", "PASS", "BM", "vW")                    # a second supporting clip of that channel: never
        scr = {"candidates": {k: {"moment_id": m, "status": s, "channel": c, "video_id": v}
                              for k, (m, s, c, v) in cand.items()}}
        self.assertEqual(EP.screened(dict(ch, supply_exception="x"), scr)[1], [2])

    def test_b_with_only_the_other_clips_channel_left_the_choice_is_refused_before_any_seal(self):
        self.screen_status = {"b": "FAIL", "b_alt": "FAIL"}
        play = [cut("c_other", channel="c", video="vc2")]
        fake, ep = self.go({24: enum("S1", ["a", "b", "c"]), 48: enum("S1", ["a", "b", "c"])},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}},
                           stories={24: {"S1": {"headline": "headline S1", "playable": play}}})
        self.assertEqual(self.seals, [])
        self.assertEqual([s_ for s_, _ in fake.calls if "m1/editor.py" in s_], [])   # D: nothing survived: no call
        self.assertIn("no other playable clip", ep["why"])


class TheSeriesRecord(unittest.TestCase):
    def test_this_acceptances_episodes_are_marked_first_with_their_story(self):
        d = tempfile.mkdtemp(prefix="m1_series_")
        self.addCleanup(shutil.rmtree, d, True)

        def pin(name, sid, at):
            pth = os.path.join(d, name)
            with open(pth, "w") as f:
                json.dump({"story_id": sid, "approved_at": at, "headline": name,
                           "moments_package": {"title": name.upper(), "caption": "c"}}, f)
            return pth
        old, new = pin("old.json", "S0", "2026-12-02T23:00:00Z"), pin("new.json", "S1", "2026-12-09T03:00:00Z")
        with mock.patch.object(EP, "DELIVERED_FILE", os.path.join(d, "DELIVERED.json")):
            EP.record_delivered({"build_no": 196, "episode_no": 1, "pin": new})
            got = EP.delivered_stories([old, new])
        self.assertEqual([(x["story_id"], x.get("acceptance"), x.get("episode_no")) for x in got],
                         [("S1", True, 1), ("S0", None, None)])


class TheEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_episode_end_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.sent, self.closed = [], []
        import controls as CT
        for pt in (mock.patch.object(LO, "_message", lambda o, text, what: self.sent.append((what, text))),
                   mock.patch.object(CT, "close", lambda d, day, outcome, stage, *a: self.closed.append(
                       (outcome, stage))),
                   mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)),
                   mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(self.tmp, "spend")})):
            pt.start()
            self.addCleanup(pt.stop)
        self.o = LO.Ops(False, run=lambda *a: 0, p=LO.paths(os.path.join(self.tmp, "run")), out=lambda *_: None)

    def end(self, **ep):
        ML.EPISODE.clear()
        ML.EPISODE.update(dict({"build_no": 301, "episode_no": 1, "t0": self.o.clock() - 60}, **ep))
        ML.end_episode(self.o, 301, "2026-12-02", ML.EPISODE["t0"], 0, "the launch ended")
        return ML.EPISODE

    def test_a_delivery_sends_the_caption_then_the_first_comment_then_the_card(self):
        ep = self.end(outcome=EP.DELIVERED, stage="delivered", caption_paste="A caption.",
                      first_comment="credits: @a\n\U0001F9E1", sources=EP.sources(PIN), channels=["A", "B", "C"],
                      flags=[], messages=["1", "2"], editor_note="openai:gpt-6.1-sol answered")
        self.assertEqual([w for w, _ in self.sent], ["paste-ready caption", "first comment", "end"])
        self.assertEqual(self.sent[0][1], "A caption.")
        self.assertIn("DELIVERED", self.sent[2][1])
        self.assertIn("Editor: openai:gpt-6.1-sol answered", self.sent[2][1])
        self.assertIn("https://www.youtube.com/watch?v=vA&t=10s", self.sent[2][1])
        self.assertEqual(self.closed, [("DELIVERED", "delivered")])
        self.assertEqual(ep["closed_as"], "DELIVERED")

    def test_the_attempt_closes_by_outcome_and_only_failures_count_toward_the_stop(self):
        self.end(outcome=EP.ABSTENTION, stage="editorial", why="nothing")
        self.end(outcome=EP.INFRA, stage="render", why="HOLD", preserved="the pin", resume="x")
        self.end(outcome=EP.INFRA, stage="seal (lock)", why="no verdict", preserved="the pin", resume="x")
        self.assertEqual([c for c, _ in self.closed], ["EDITORIAL_ABSTENTION", "RENDER_FAILED", "INDETERMINATE"])
        import controls as CT
        self.assertNotIn("EDITORIAL_ABSTENTION", CT.FAILED)
        self.assertIn("RENDER_FAILED", CT.FAILED)
        self.assertEqual([w for w, _ in self.sent], ["end", "end", "end"])

    def test_an_episode_that_never_decided_ends_as_an_infrastructure_failure(self):
        ep = self.end()
        self.assertEqual(ep["outcome"], EP.INFRA)
        self.assertIn("INFRASTRUCTURE FAILURE", self.sent[-1][1])


class TheAcceptanceRule(unittest.TestCase):
    def test_it_counts_only_the_acceptances_attempts_and_holds_the_stop_and_the_days_five_dollars(self):
        old = [{"day": "2026-12-01", "ceiling_usd": 5.0}] * 14
        self.assertIsNone(ML.why_not_acceptance({"attempts": old}, 5.0))
        acc = old + [{"day": "2026-12-02", "acceptance": True}] * EP.ACCEPTANCE_MAX_ATTEMPTS
        self.assertIn("attempts", ML.why_not_acceptance({"attempts": acc}, 5.0))
        self.assertIn("STOPPED", ML.why_not_acceptance({"attempts": [], "stopped": {"why": "2 failures"}}, 5.0))
        self.assertIn("above", ML.why_not_acceptance({"attempts": []}, 5.01))


if __name__ == "__main__":
    unittest.main()
