"""`m1/launch.py episode` (launch_episode / end_episode), its own behaviour with the stages stubbed at their seams (no
process, no model, no message: a fake executor writes what m1/lineups.py, m1/editor.py and m1/write_manifest.py would;
seal_stage and render_deliver are replaced). Held: a refused line-up falls to the editor's next choice and only a SEALED
pin is rendered; when every choice of a window is refused the next window's editor gets them excluded and named; an
infrastructure failure at the seal runs the same manifest once more, then ends as an infrastructure failure with a
resume command; no line-up anywhere is an editorial abstention and no model is asked; a render that stopped without a
verdict runs once more, a verdict HOLD never; a delivered pin is never offered again; the attempt closes by outcome and
a delivery sends the caption and the first comment before the END card."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import episode as EP
import lean_ops as LO  # noqa: E402

REAL_SEAL, REAL_RENDER, REAL_DELIVERED = ML.seal_stage, ML.render_deliver, EP.DELIVERED_FILE

PIN = {"headline": "A story", "segments": [
    {"role": "hook", "channel": "Chan A", "video_id": "vA", "start": 10.0, "end": 20.0, "age_h_at_seal": 5.1},
    {"role": "clip", "channel": "Chan B", "video_id": "vB", "start": 30.0, "end": 40.0, "age_h_at_seal": 6.2},
    {"role": "clip", "channel": "Chan C", "video_id": "vC", "start": 50.0, "end": 60.0, "age_h_at_seal": 7.3}]}


def lineup(story, ids):
    return {"story": story, "headline": f"headline {story}", "ids": ids, "channels": 3, "seconds": 39.0,
            "no_line_ok": False, "oldest_h": 5.0, "rank": 1,
            "clips": [{"id": x, "channel": x, "video": x, "age_h": 5.0, "s": 13.0, "text": x} for x in ids]}


def choice(story, ids):
    return {"story": story, "headline": f"headline {story}", "slots": [{"pick": x, "alternates": [x + "_alt"]}
                                                                         for x in ids],
            "closing": ["a closing line"], "title": "t", "caption": "c", "why": "w", "bridges": {}, "window_h": 24,
            "editor": {"by": "test", "vendor": "openai", "family": "gpt"}}


class Fake:
    """The executor: line-ups and the editor's choices per window as the test sets them; the manifest written."""

    def __init__(self, lineups, choices):
        self.lineups, self.choices, self.calls, self.excludes = lineups, choices, [], {}

    def __call__(self, cmd, env, timeout, log):
        s = " ".join(map(str, cmd))
        self.calls.append((s, dict(env or {})))
        if "m1/lineups.py" in s:
            w = float(cmd[cmd.index("--story-hours") + 1])
            with open(cmd[cmd.index("--json") + 1], "w") as f:
                json.dump({"clock": "2026-12-03T06:30:00+00:00", "window_h": w, "tail_s": 14.3,
                           "lineups": self.lineups.get(w, [])}, f)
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
            with open(cmd[cmd.index("--out-json") + 1], "w") as f:
                json.dump({"manifest": cmd[cmd.index("--choice") + 1]}, f)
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
                                             "REQUESTS", "in_ns", "_end")}
        self.addCleanup(lambda: [setattr(LO, k, v) for k, v in saved.items()])
        import controls as CT
        saved_ct = {k: getattr(CT, k) for k in ("why_not", "claim", "attempt_path")}
        self.addCleanup(lambda: [setattr(CT, k, v) for k, v in saved_ct.items()])
        ML.configure_episode(301, 1, EP.WINDOWS)
        ML.EPISODE.clear()
        self.seals, self.renders, self.sealed = [], [], []
        for pt in (mock.patch.object(LO, "preconditions", lambda *a, **k: True),
                   mock.patch.object(LO, "finish", lambda o, record, d: 0),
                   mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)),
                   mock.patch.object(ML, "ytdlp_shim", lambda p, write=True: os.path.join(p["run"], "bin")),
                   mock.patch.object(ML, "seal_stage", self.fake_seal),
                   mock.patch.object(ML, "render_deliver", self.fake_render),
                   mock.patch.object(EP, "EP_ROOT", os.path.join(self.tmp, "episodes")),
                   mock.patch.object(EP, "DELIVERED_FILE", os.path.join(self.tmp, "episodes", "DELIVERED.json")),
                   mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(self.tmp, "spend")})):
            pt.start()
            self.addCleanup(pt.stop)
        self.seal_results, self.render_results = [], []

    def fake_seal(self, o, p, build_no, build_id, manifest, sh_, benv, delivered=None):
        self.seals.append({"manifest": manifest, "build_id": build_id, "delivered": delivered, "window":
                           benv.get("PP_WINDOW_H")})
        outcome, stage = self.seal_results.pop(0)
        d = tempfile.mkdtemp(prefix="seal_", dir=self.tmp)
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"result": {"outcome": outcome, "stage": stage, "why": f"{outcome} why"}}, f)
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

    def go(self, lineups, choices, deadline_s=20000, dry=False):
        fake = Fake(lineups, choices)
        o = LO.Ops(dry, run=fake, p=self.p, out=lambda *_: None)
        ML.launch_episode(o, 301, deadline_s, episode_no=1)
        return fake, ML.EPISODE

    OK = {"stage": "delivery", "ok": True, "exit": 0, "run_dir": "/home/ultron/protocol_pulse/runs/pinned_x"}

    def test_a_refused_lineup_falls_to_the_next_choice_and_only_the_sealed_pin_is_rendered(self):
        self.seal_results = [("HARD_REJECTED", "medley"), ("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]},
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
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])], 48: [lineup("S1", ["a", "b", "c"])]},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"]),
                                                                   choice("S1", ["a", "c", "b"])]}})
        self.assertEqual(fake.excludes[24], {"keys": [], "notes": []})
        self.assertEqual(fake.excludes[48]["keys"], [["S1", "a", ["b", "c"]], ["S1", "a", ["b", "c"]]])
        self.assertEqual(len(fake.excludes[48]["notes"]), 2)
        self.assertIn("refused at clips", fake.excludes[48]["notes"][0])
        self.assertEqual(self.renders, [])
        self.assertEqual(ep["outcome"], EP.ABSTENTION)
        self.assertIn("refusals", ep["why"])

    def test_an_infrastructure_failure_at_the_seal_runs_the_same_manifest_once_more_then_stops(self):
        self.seal_results = [("INDETERMINATE", "lock"), ("INDETERMINATE", "lock")]
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]},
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
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]},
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
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]},
                           {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(len(self.renders), 2)
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_a_verdict_hold_is_never_retried_and_names_the_gate(self):
        self.seal_results = [("SEALED", "seal")]
        hold = "=== VERDICT: HOLD | RELEASE STATE: HOLD_FOR_HUMAN_APPROVAL ===\n  HOLD: gates G17_onset_tail: FAIL\n"
        self.render_results = [{"stage": "render", "ok": False, "exit": 3, "run_dir": "/r/x", "log": hold}]
        fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]},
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
            fake, ep = self.go({24: [lineup("S1", ["a", "b", "c"])]}, {}, dry=True)
        self.assertEqual(fake.calls, [])
        self.assertFalse(os.path.exists(EP.EP_ROOT))

    def test_no_test_reaches_the_real_registry(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        before = os.path.exists(REAL_DELIVERED) and open(REAL_DELIVERED).read()
        self.go({24: [lineup("S1", ["a", "b", "c"])]},
                {24: {"decision": "choose", "choices": [choice("S1", ["a", "b", "c"])]}})
        self.assertEqual(len(EP.read_delivered()), 1)
        self.assertEqual(os.path.exists(REAL_DELIVERED) and open(REAL_DELIVERED).read(), before)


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
