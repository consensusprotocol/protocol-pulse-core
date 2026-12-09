"""The launcher's lockstep guard (the execution owner, 3 Dec 2026, after build 190: the seal read no lock answer for
1216 s because the builder's DECODER still named the pre-186b decoder). Held: with the real trees the guard passes; a
builder constant that is not the release's decoder_sha fails it, and so does a release copy whose own decoder_sha
differs; an episode launch with a mismatch is REFUSED at its preflight with no stage command run (nothing paid)."""
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import episode as EP
import lean_ops as LO  # noqa: E402
import lock_precheck as LPB  # noqa: E402  (the builder's: pp-m1 pipeline/ is first on the path)

OLD = "9326604699a7"                           # the pre-186b decoder build 190's seal looked its answers up under


class TheLockstep(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_lockstep_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.p = LO.paths(os.path.join(self.tmp, "run"))
        self.said = []
        self.o = LO.Ops(False, run=self.fake, p=self.p, out=self.said.append)
        self.calls = []

    def fake(self, cmd, env, timeout, log):
        self.calls.append(" ".join(map(str, cmd)))
        return 0

    def test_the_real_trees_are_in_lockstep(self):
        self.assertTrue(ML.decoder_lockstep(self.o, self.p), self.said)

    def test_a_builder_decoder_that_is_not_the_releases_refuses(self):
        with mock.patch.object(LPB, "DECODER", OLD):
            self.assertFalse(ML.decoder_lockstep(self.o, self.p))
        self.assertTrue(any(x.startswith("  [FAIL] the builder's lock pre-check DECODER") and OLD in x
                            for x in self.said), self.said)

    def test_a_release_copy_with_another_decoder_refuses(self):
        pipe = os.path.join(self.p["release"], "pipeline")
        os.makedirs(pipe)
        with open(os.path.join(pipe, "lock_precheck.py"), "w") as f:
            f.write("def decoder_sha():\n    return '" + "0" * 64 + "'\n")
        self.assertFalse(ML.decoder_lockstep(self.o, self.p))
        self.assertTrue(any("[FAIL]" in x and "the release copy 000000000000" in x for x in self.said), self.said)

    def test_a_copy_an_earlier_run_left_is_judged_after_the_start_moves_it(self):
        """Build 197 (8 Dec 2026): the first release change since build 190 left the copy on the old decoder; the
        start's own preconditions refused it although the start moves the copy to the m1-release head. Held: before
        the start the copy is named, not judged; after it, a copy still on another decoder refuses as before."""
        pipe = os.path.join(self.p["release"], "pipeline")
        os.makedirs(pipe)
        with open(os.path.join(pipe, "lock_precheck.py"), "w") as f:
            f.write("def decoder_sha():\n    return '" + "0" * 64 + "'\n")
        self.assertTrue(ML.decoder_lockstep(self.o, self.p, copy=False), self.said)        # the start's own check
        self.assertTrue(any("[INFO] the release copy left by an earlier run (000000000000)" in x for x in self.said))
        self.assertFalse(ML.decoder_lockstep(self.o, self.p, copy=True))                  # the launch's, after it
        with mock.patch.object(LPB, "DECODER", OLD):                                     # the worktree still judged
            self.assertFalse(ML.decoder_lockstep(self.o, self.p, copy=False))

    def test_an_episode_with_a_mismatch_is_refused_before_any_stage(self):
        saved = {k: getattr(LO, k) for k in ("RUN", "RELEASE_WT", "RELEASE_BRANCH", "PATHC_BRANCH", "DRIVER",
                                             "head_pushed", "preconditions", "launch", "restore", "env_instance",
                                             "REQUESTS", "in_ns", "_end", "start", "SERVICES")}
        self.addCleanup(lambda: [setattr(LO, k, v) for k, v in saved.items()])
        import controls as CT
        saved_ct = {k: getattr(CT, k) for k in ("why_not", "claim", "attempt_path")}
        self.addCleanup(lambda: [setattr(CT, k, v) for k, v in saved_ct.items()])
        env = {k: v for k, v in os.environ.items() if k != ML.WINDOW_ENV}
        with mock.patch.dict(os.environ, env, clear=True):
            ML.configure_episode(301, 1, EP.WINDOWS)
            ML.EPISODE.clear()
            with mock.patch.object(ML, "_orig_preconditions", lambda *a, **k: True), \
                    mock.patch.object(LO, "tree_clean", lambda *a, **k: (True, [])), \
                    mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)), \
                    mock.patch.object(EP, "EP_ROOT", os.path.join(self.tmp, "episodes")), \
                    mock.patch.object(LPB, "DECODER", OLD):
                ML.launch_episode(self.o, 301, 10800, episode_no=1)
        self.assertEqual((ML.EPISODE["outcome"], ML.EPISODE["stage"]), (EP.INFRA, "preflight"))
        self.assertEqual(self.calls, [])


class TheQueue(unittest.TestCase):
    """The execution owner, 8 Dec: only the current run's requests are served. A request another run left in the lock
    service's own queue is moved aside before the service starts, and the launch checks the queue is empty."""

    def test_a_left_request_is_quarantined_before_the_service_starts_and_never_lost(self):
        tmp = tempfile.mkdtemp(prefix="m1_queue_")
        self.addCleanup(shutil.rmtree, tmp, True)
        p = LO.paths(os.path.join(tmp, "run"))
        q = os.path.join(p["lock"], "requests")
        os.makedirs(os.path.join(q, "done"))
        with open(os.path.join(q, "pp-m1.seal_old.1.json"), "w") as f:
            f.write("{}")
        said = []
        o = LO.Ops(False, run=lambda *a: 0, p=p, out=said.append)
        with mock.patch.object(ML, "_orig_start", lambda o, run_name, strict=False: 0):
            self.assertEqual(ML.start_m1(o, "build-test"), 0)
        self.assertEqual([x for x in os.listdir(q) if x.endswith(".json")], [])
        kept = [os.path.join(d, f) for d, _, fs in os.walk(q) for f in fs if d.startswith(os.path.join(q, "stale_"))]
        self.assertEqual([os.path.basename(x) for x in kept], ["pp-m1.seal_old.1.json"])
        self.assertTrue(any("QUARANTINED" in x for x in said))

    def test_the_launch_refuses_while_the_queue_holds_another_runs_request(self):
        tmp = tempfile.mkdtemp(prefix="m1_queue_")
        self.addCleanup(shutil.rmtree, tmp, True)
        p = LO.paths(os.path.join(tmp, "run"))
        os.makedirs(os.path.join(p["lock"], "requests"))
        with open(os.path.join(p["lock"], "requests", "x.json"), "w") as f:
            f.write("{}")
        said = []
        o = LO.Ops(False, run=lambda *a: 0, p=p, out=said.append)
        with mock.patch.object(ML, "_orig_preconditions", lambda *a, **k: True), \
                mock.patch.object(LO, "tree_clean", lambda *a, **k: (True, [])), \
                mock.patch.object(ML, "decoder_lockstep", lambda o, p, copy=True: True), \
                mock.patch.dict(os.environ, {ML.WINDOW_ENV: "72"}):
            self.assertFalse(ML.preconditions(o, "build-test"))
            os.remove(os.path.join(p["lock"], "requests", "x.json"))
            self.assertTrue(ML.preconditions(o, "build-test"))


class TheProductionSnapshot(unittest.TestCase):
    """Build 193 (8 Dec): refused because the start snapshot recorded one `lock_precheck.py once` run of production's
    5-second loop and the launch check found it ended. Held, with REAL processes: under milestone 1's configuration an
    ended `once`-style process is no difference; an ended `serve`-style production process still is."""

    def snap(self, tmp):
        os.makedirs(os.path.join(tmp, "main"), exist_ok=True)
        with open(os.path.join(tmp, "main", LO.KEYFILE), "w") as f:
            f.write("x")
        with mock.patch.object(LO, "tmux_sessions", lambda: []), \
                mock.patch.object(LO, "sh", lambda *a, **k: (0, "")), \
                mock.patch.object(LO, "book", lambda: {"worktrees": []}), \
                mock.patch.object(LO, "LIVE_MAIN", os.path.join(tmp, "main")), \
                mock.patch.object(LO, "LIVE_BUILDER", os.path.join(tmp, "builder")):
            return LO.snapshot()

    def run_case(self, form):
        import subprocess
        import sys
        tmp = tempfile.mkdtemp(prefix="m1_snap_")
        self.addCleanup(shutil.rmtree, tmp, True)
        saved = LO.SERVICES
        self.addCleanup(setattr, LO, "SERVICES", saved)
        ML.configure("/x/manifest.json", 72.0)
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", "pipeline/lock_precheck.py", form])
        self.addCleanup(child.kill)
        before = self.snap(tmp)
        child.kill()
        child.wait()
        bad, notes = LO.compare(before, self.snap(tmp))
        return [x for x in bad if f"pid {child.pid} " in x]

    def test_an_ended_once_run_of_productions_loop_is_no_difference(self):
        self.assertEqual(self.run_case("once"), [])

    def test_an_ended_long_lived_production_lock_precheck_is_still_reported(self):
        self.assertEqual(len(self.run_case("serve")), 1)


if __name__ == "__main__":
    unittest.main()
