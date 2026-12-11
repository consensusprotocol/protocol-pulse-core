"""STEP 7's launcher (m1/launch.py), its own behaviour with a FAKE executor (lean_ops.Ops(run=...)): no process, no tmux,
no message, sockets blocked. Held: it points lean_ops at milestone 1 (its RUN, the m1-release worktree, the driver, the
guard's own entry point); the build gets the window; after the render, the fidelity guard decides: a difference means
the delivery command is NEVER run; no difference, it is run once with milestone 1's first line."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
import lean_ops as LO  # noqa: E402
import outcomes as OC  # noqa: E402

V = "/home/ultron/protocol_pulse/runs/pinned_20261113_211048"
FILES = ("PINNED_DECISION.json", "edl.json", "cuts_final.json", "vo_audio/VO_MANIFEST.json",
         "qa/concat_manifest_16x9.json", "qa/concat_manifest_9x16.json", "EDITORIAL_REVIEW.json", "EDITORIAL_GATE.json")


class Fake:
    """The executor: the build writes its out-dir file, plan and pin; the render writes its log and run folder (the 13
    Nov records, in the overlay's upper folder); the delivery is only recorded."""

    def __init__(self, p, mutate=None):
        self.p, self.mutate, self.calls = p, mutate, []

    def __call__(self, cmd, env, timeout, log):
        s = " ".join(map(str, cmd))
        self.calls.append((s, dict(env or {})))
        if ML.DRIVER in s:
            outf = cmd[cmd.index("--out-dir-file") + 1]
            d = tempfile.mkdtemp(prefix="m1_build_")
            with open(outf, "w") as f:
                f.write(d + "\n")
            with open(os.path.join(V, "PINNED_DECISION.json")) as f:
                pin = json.load(f)["pin"]
            raw = json.dumps(pin).encode()
            with open(os.path.join(d, ML.PIN_NAME), "wb") as f:
                f.write(raw)
            mp = pin["moments_package"]
            labels = ["hook"] + [f"clip_{i:02d}" for i in range(1, len(pin["segments"]))]
            plan = {"segments": [{"label": lb, "video_id": s["video_id"], "channel": s["channel"], "start": s["start"],
                                  "end": s["end"], "text": s["approved_text"]} for lb, s in zip(labels, pin["segments"])],
                    "lines": {"intro": mp["edl_vo"]["intro"], "bridges": mp["edl_vo"]["bridges"]},
                    "title": mp["title"], "caption": mp["caption"], "signoff_expected": mp["signoff_expected"]}
            with open(os.path.join(d, "M1_PLAN.json"), "w") as f:
                json.dump(plan, f)
            self.pin_raw = raw
            self.run = os.path.basename(d)
            OC.write_once({"side": "builder", "run": self.run, "build": 176, "outcome": "SEALED", "stage": "seal",
                           "gate": "test", "note": "test"})                  # the driver's own line
        elif "pulse_check_run.sh" in s:
            run_dir = "/home/ultron/protocol_pulse/runs/pinned_20261202_999999"
            out = ML.run_dir_outside(self.p, run_dir)
            for rel in FILES:
                os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
                shutil.copyfile(os.path.join(V, rel), os.path.join(out, rel))
            with open(os.path.join(out, "PINNED_DECISION.json")) as f:
                dec = json.load(f)
            import hashlib
            dec["pin_sha256"] = hashlib.sha256(self.pin_raw).hexdigest()
            with open(os.path.join(out, "PINNED_DECISION.json"), "w") as f:
                json.dump(dec, f)
            if self.mutate:
                self.mutate(out)
            with open(log, "a") as f:
                f.write(f"=== FRESH-TOPIC RUN {run_dir} ===\nrun_fresh exit 0 | run dir {run_dir}\n")
        return 0


@unittest.skipUnless(os.path.isdir(V), "the 13 Nov delivered run")
class TheLaunch(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_launch_")
        self.addCleanup(shutil.rmtree, self.tmp, True)     # the shim copies the live cookies into it: never left behind
        self.p = LO.paths(os.path.join(self.tmp, "run"))
        for k in ("logs", "ns", "work"):
            os.makedirs(self.p[k], exist_ok=True)
        saved = {k: getattr(LO, k) for k in ("RUN", "RELEASE_WT", "RELEASE_BRANCH", "PATHC_BRANCH", "DRIVER",
                                             "head_pushed", "preconditions", "launch", "restore", "env_instance",
                                             "REQUESTS", "in_ns", "_end", "start", "SERVICES")}
        self.addCleanup(lambda: [setattr(LO, k, v) for k, v in saved.items()])
        import controls as CT
        saved_why = CT.why_not
        self.addCleanup(lambda: setattr(CT, "why_not", saved_why))
        ML.configure("/x/manifest.json", 72.0)
        for pt in (mock.patch.object(LO, "preconditions", lambda *a, **k: True),
                   mock.patch.object(LO, "say_owner", lambda *a, **k: None),
                   mock.patch.object(LO, "finish", lambda o, record, d: 0),
                   mock.patch.object(OC, "OUTCOMES", os.path.join(self.tmp, "outcomes.jsonl")),
                   mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(self.tmp, "spend")})):
            pt.start()
            self.addCleanup(pt.stop)

    def go(self, mutate=None):
        fake = Fake(self.p, mutate)
        o = LO.Ops(False, run=fake, p=self.p, out=lambda *_: None)
        ML.launch(o, 176, 7200, manifest="/x/manifest.json", window_h=72.0)
        return fake

    def test_it_points_lean_ops_at_milestone_1(self):
        self.assertEqual((LO.RUN, LO.RELEASE_WT, LO.RELEASE_BRANCH, LO.DRIVER),
                         (ML.M1_RUN, ML.M1_RELEASE_WT, "m1-release", ML.DRIVER))
        self.assertIs(LO.head_pushed, ML.head_committed)

    def test_a_clean_render_is_delivered_once_with_the_window_set(self):
        fake = self.go()
        build = [e for s, e in fake.calls if ML.DRIVER in s]
        self.assertEqual(build[0]["PP_WINDOW_H"], "72")
        render = [e for s, e in fake.calls if "pulse_check_run.sh" in s]
        self.assertEqual(render[0]["PP_WINDOW_H"], "72")
        deliveries = [s for s, _ in fake.calls if "deliver_run" in s]
        self.assertEqual(len(deliveries), 1)
        self.assertIn(ML.FIRST_LINE, deliveries[0])
        line = [x for x in OC.lines() if x.get("run") == fake.run][0]
        self.assertEqual(line["outcome"], "SEALED")
        self.assertEqual(line["delivery"]["exit"], 0)

    def test_a_render_that_replaced_the_plan_is_never_delivered(self):
        def swap_line(out):
            p = os.path.join(out, "edl.json")
            with open(p) as f:
                edl = json.load(f)
            edl["vo"]["bridges"][0]["text"] = "A line the manifest never had."
            with open(p, "w") as f:
                json.dump(edl, f)
        fake = self.go(swap_line)
        self.assertEqual([s for s, _ in fake.calls if "deliver_run" in s], [])
        line = [x for x in OC.lines() if x.get("run") == fake.run][0]
        self.assertEqual((line["outcome"], line["stage"]), ("RENDER_FAILED", "delivery"))
        self.assertIn("downstream replaced the plan", line["detail"])

    def test_the_service_and_the_driver_get_only_this_runs_request_folder(self):
        fake = self.go()
        build = [s for s, _ in fake.calls if ML.DRIVER in s][0].split()
        folder = build[build.index("--lock-requests") + 1]
        self.assertEqual(folder, LO.REQUESTS)
        self.assertEqual(LO.env_instance(self.p, "lockcheck", "x")["PP_LOCK_PRECHECK_EXTRA"], folder)
        self.assertTrue(folder.startswith(os.path.join(ML.M1_RUN, "lock_requests") + os.sep))
        self.assertNotIn(os.path.join("tests", "package", "proof", "lock_requests"), folder)

    def test_an_owner_override_is_one_a_build_with_the_owners_words_and_nothing_else_loosened(self):
        import controls as CT
        saved = (CT.attempt_path, CT.claim)
        self.addCleanup(lambda: (setattr(CT, "attempt_path", saved[0]), setattr(CT, "claim", saved[1])))
        d = os.path.join(self.tmp, "attempts")
        CT.claim(d, 176, 1.5)                                              # the day's one attempt
        with self.assertRaises(CT.Refused):
            CT.claim(d, 177, 1.5)                                          # refused, as before
        ML.owner_override("PBX 2 Dec 15:53 ET: today's re-run", 177)
        rec = CT.claim(d, 177, 5.0)
        self.assertEqual(rec["owner_override"], "PBX 2 Dec 15:53 ET: today's re-run")
        with open(os.path.join(d, f"ATTEMPT_{rec['day']}.override.177.json")) as f:
            self.assertEqual(json.load(f)["owner_override"], rec["owner_override"])
        with self.assertRaises(CT.Refused):
            CT.claim(d, 177, 1.0)                                          # one override a build
        ML.owner_override("the execution owner: one further override", 178)
        self.assertEqual(CT.claim(d, 178, 4.0)["owner_override"], "the execution owner: one further override")
        with self.assertRaises(CT.Refused):
            CT.claim(d, 178, 4.0)                                          # one override a build (the campaign's
        #   sum per spend day: test_the_campaign_counts_a_spend_days_ceiling_once)
        with open(os.path.join(d, "CAMPAIGN.json")) as f:
            self.assertEqual([a["build_no"] for a in json.load(f)["attempts"]], [176, 177, 178])

    def test_a_restore_settles_at_full_amount_what_a_stopped_service_held_so_the_next_run_is_not_stopped(self):
        import subprocess
        import sys
        import spend_ceiling as SC
        SC.init_day({}, by="test")
        child = subprocess.run([sys.executable, "-B", "-c", "import spend_ceiling as SC; "
                                "print(SC.reserve('elevenlabs_stt:scribe_v1', 0.009909, role='scribe test.mp4', wait_s=0))"],
                               capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, PYTHONPATH=os.path.join(ML.REPO, "pipeline")))
        key = child.stdout.strip().splitlines()[-1]                        # a reservation its process never settled
        self.assertIn(key, SC.read(SC.ledger_path())["reserved"], child.stderr[-400:])
        pid = int(key.split(":")[0])
        o = LO.Ops(False, run=lambda *a, **k: 0, p=self.p, out=lambda *_: None)
        with mock.patch.object(ML, "stopped_pids", lambda p: {pid}), mock.patch.object(ML, "_orig_restore", lambda o: 0):
            ML.restore(o)
        d = SC.read(SC.ledger_path())
        self.assertNotIn(key, d["reserved"])
        self.assertAlmostEqual(d["usd_estimate"], 0.009909)               # counted at its full reservation
        self.assertAlmostEqual(d["usd_unreported_estimate"], 0.009909)
        self.assertIsNone(d.get("stop"))
        SC.settle(SC.reserve("elevenlabs_stt:scribe_v1", 0.001, role="the next run", wait_s=0),
                  "elevenlabs_stt:scribe_v1", 0.001, reported=False, role="the next run")
        self.assertIsNone(SC.read(SC.ledger_path()).get("stop"))          # the next run's call is not stopped

    def test_the_builds_downloader_is_the_private_one_with_a_fresh_copy_of_the_cookies_each_call(self):
        import subprocess
        fake = os.path.join(self.tmp, "fake-yt-dlp")                       # stands for the private downloader; it
        with open(fake, "w") as f:                                          # refuses every call without cookies, so
            f.write('#!/bin/sh\necho "ARGS $*"; ck=""; prev=""\n'           # the shim reaches its cookie call (11 Dec
                    'for a in "$@"; do [ "$prev" = "--cookies" ] && ck="$a"; prev="$a"; done\n'   # 09:25 ET: without
                    '[ -z "$ck" ] && exit 1\n'                              # cookies first, the cookies last)
                    'echo "COOKIES $(cat "$ck")"; echo changed > "$ck"\n')
        os.chmod(fake, 0o755)
        deno = os.path.join(self.tmp, "deno")
        open(deno, "w").close()
        live = os.path.join(self.tmp, "live_cookies.txt")
        with open(live, "w") as f:
            f.write("the live tree's cookies")
        with mock.patch.object(ML, "YTDLP_PRIVATE", fake), mock.patch.object(ML, "LIVE_COOKIES", live), \
                mock.patch.object(ML, "DENO", deno):
            fk = self.go()
            env = [e for s, e in fk.calls if ML.DRIVER in s][0]
            self.assertTrue(env["PATH"].startswith(os.path.join(self.p["run"], "bin") + os.pathsep))
            run_env = dict(os.environ, PP_SHIM_PAUSE_S="0", PP_SHIM_GAP_S="0")
            out = [subprocess.run([os.path.join(self.p["run"], "bin", "yt-dlp"), "-f", "bestaudio", "URL"],
                                  capture_output=True, text=True, env=run_env).stdout for _ in range(2)]
        for o in out:
            self.assertIn(f"ARGS --js-runtimes deno:{deno} -f bestaudio URL", o)   # first: the runtime, no cookies
            self.assertIn(f"ARGS --js-runtimes deno:{deno} --cookies /", o)         # last: the cookies
            self.assertIn("COOKIES the live tree's cookies", o)                 # each call: a fresh, whole copy
        with open(live) as f:
            self.assertEqual(f.read(), "the live tree's cookies")          # the live file is never written

    def test_every_namespace_finds_the_private_downloader_first(self):
        for name in ("lockcheck", "scorer", "render"):
            self.assertTrue(LO.env_instance(self.p, name, "x")["PATH"].startswith(os.path.join(self.p["run"], "bin")
                                                                                    + os.pathsep), name)
        fake = self.go()
        render = [e for s, e in fake.calls if "pulse_check_run.sh" in s][0]
        self.assertTrue(render["PATH"].startswith(os.path.join(self.p["run"], "bin") + os.pathsep))

    def test_no_wrapper_command_line_carries_the_namespace_script(self):
        top = ["x_spaces_scraper", "channel_daemon", "pipeline"]               # folders the cleanup cron's pkill -f
        os.makedirs(self.p["release"], exist_ok=True)                           # patterns name
        argv = LO.in_ns(self.p, "render", ["bash", "scripts/pulse_check_run.sh", "--pinned", "x.json"], top)
        line = " ".join(argv)
        for pat in ("x_spaces_scraper", "channel_daemon", "daily_run.py", "mount -t overlay"):
            self.assertNotIn(pat, line)                                        # the old inline script named them
        self.assertIn("lean-ns", argv)                                         # restore's mark kept
        script = open(argv[argv.index("bash") + 1]).read()
        self.assertTrue(script.startswith("shift; "))
        self.assertIn("x_spaces_scraper", script)                              # the same mounts, in the file
        self.assertTrue(script.rstrip().endswith('exec "$@"'))

    def test_only_the_render_speaks_the_sealed_signoff(self):
        self.assertEqual(LO.env_instance(self.p, "render", "x").get("PP_SIGNOFF_FIXED"), "1")
        for name in ("lockcheck", "scorer"):
            self.assertNotIn("PP_SIGNOFF_FIXED", LO.env_instance(self.p, name, "x"))

    def test_the_campaign_counts_a_spend_days_ceiling_once(self):
        import controls as CT
        day = CT.spend_day()
        c = {"stopped": None, "attempts": [{"day": day, "ceiling_usd": u} for u in (1.5, 5.0, 4.0)]}
        self.assertIs(CT.why_not, ML.why_not_per_day)                     # configure() put it in place
        self.assertIsNone(CT.why_not(c, 5.0))                              # today: $5.00 once
        import datetime as _dt                                             # the other days follow today's (a fixed
        d1, d2 = ((_dt.date.fromisoformat(day) + _dt.timedelta(days=k)).isoformat() for k in (1, 2))   # date broke
        c2 = dict(c, attempts=c["attempts"] + [{"day": d1, "ceiling_usd": 5.0}])      # once 2 Dec 21:10 ET came)
        self.assertIsNone(ML.why_not_per_day(c2, 5.0))                     # two days: $10.00
        c3 = dict(c, attempts=c2["attempts"] + [{"day": d2, "ceiling_usd": 5.0}])
        self.assertIn("above $10.50", ML.why_not_per_day(c3, 5.0))        # three days: $15.00, refused
        self.assertIn("STOPPED", ML.why_not_per_day(dict(c, stopped={"why": "x"}), 1.0))
        c9 = dict(c, attempts=[{"day": day, "ceiling_usd": 1.0}] * (ML.M1_MAX_ATTEMPTS - 1))
        self.assertIsNone(ML.why_not_per_day(c9, 1.0))                     # the last one allowed (the owner, 2 Dec)
        c10 = dict(c, attempts=[{"day": day, "ceiling_usd": 1.0}] * ML.M1_MAX_ATTEMPTS)
        self.assertIn(f"its {ML.M1_MAX_ATTEMPTS} attempts", ML.why_not_per_day(c10, 1.0))   # one more: refused
        self.assertEqual(ML.M1_MAX_ATTEMPTS, 14)                           # 12 + PBX's 186b revision (2 Dec)

    def test_the_spend_guard_counts_the_runs_own_render_as_ours(self):
        import spend_ceiling as SC
        argv = ML.detach_argv(["run", "--build-no", "183", "--manifest", "m.json", "--window-h", "48", "--foreground"])
        self.assertNotIn("--foreground", argv)
        self.assertEqual(argv[-2:], ["--lean-ops", ML.LEAN_OPS_MARK])
        self.assertEqual(os.path.basename(ML.LEAN_OPS_MARK), SC.LAUNCHER)
        launcher = ["/usr/bin/python3", "-B", "/home/ultron/worktrees/pp-m1/m1/launch.py", *argv, "--foreground"]
        render = ["bash", "scripts/pulse_check_run.sh", "--pinned", "/home/ultron/pp_m1_out/x/MOMENTS_PIN_M1.json"]
        for top, want in ((launcher, True), (launcher[:-3] + ["--foreground"], False)):   # without the mark: production
            tree = {30: (render, 20), 20: (["unshare", "--user", "--mount", "bash", "-c", "...", "lean-ns"] + render, 10),
                    10: (top, 1)}
            with mock.patch.object(SC, "_argv", lambda pid: tree.get(pid, ([], 0))[0]), \
                    mock.patch.object(SC, "_ppid", lambda pid: tree.get(pid, ([], 0))[1]):
                self.assertTrue(SC.runs_production(render))
                self.assertEqual(SC.ours(30), want)

    def test_a_resume_renders_the_sealed_pin_without_a_build_and_delivers_once(self):
        first = Fake(self.p)
        o = LO.Ops(False, run=first, p=self.p, out=lambda *_: None)
        ML.launch(o, 176, 7200, manifest="/x/manifest.json", window_h=72.0)          # a build that sealed
        d = [x for x in os.listdir(tempfile.gettempdir()) if x == first.run][0]
        pin = os.path.join(tempfile.gettempdir(), d, ML.PIN_NAME)
        again = Fake(self.p)
        again.pin_raw, again.run = first.pin_raw, first.run
        o2 = LO.Ops(False, run=again, p=self.p, out=lambda *_: None)
        ML.launch(o2, 177, 7200, manifest="/x/manifest.json", window_h=72.0, pin=pin)
        self.assertEqual([s for s, _ in again.calls if ML.DRIVER in s], [])        # no build
        render = [s for s, _ in again.calls if "pulse_check_run.sh" in s]
        self.assertEqual(len(render), 1)
        self.assertIn(f"--pinned {pin}", render[0])
        self.assertEqual(len([s for s, _ in again.calls if "deliver_run" in s]), 1)
        line = [x for x in OC.lines() if x.get("run") == first.run][0]
        self.assertEqual(line["delivery"]["exit"], 0)

    def test_a_resumes_attempt_closes_with_the_resumed_runs_outcome(self):
        import controls as CT
        first = Fake(self.p)
        o = LO.Ops(False, run=first, p=self.p, out=lambda *_: None)
        ML.launch(o, 176, 7200, manifest="/x/manifest.json", window_h=72.0)          # a build that sealed
        pin = os.path.join(tempfile.gettempdir(), first.run, ML.PIN_NAME)
        ML.configure("/x/manifest.json", 72.0, pin=pin)
        closed = []
        with mock.patch.object(CT, "close", lambda d, day, outcome, stage, *a: closed.append((outcome, stage))), \
                mock.patch.object(LO, "_message", lambda *a, **k: None):
            LO._end(LO.Ops(False, run=first, p=self.p, out=lambda *_: None), 177, "2026-12-01", 0.0, 0, "x")
        self.assertEqual(closed, [("SEALED", "seal")])                             # not INDETERMINATE at None

    def test_the_guard_runs_from_milestone_1s_own_entry(self):
        cmd = ML.guard_argv(11, "22", 33.0)
        self.assertTrue(cmd[2].endswith(os.path.join("m1", "launch.py")))
        self.assertEqual(cmd[3:], ["guard", "--pid", "11", "--start", "22", "--deadline-at", "33"])
        self.assertTrue(LO.guard_cmd(11, "22", 33.0)[2].endswith("lean_ops.py"))   # what it must NOT be

if __name__ == "__main__":
    unittest.main()
