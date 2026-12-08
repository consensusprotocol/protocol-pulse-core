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

    def test_an_episode_with_a_mismatch_is_refused_before_any_stage(self):
        saved = {k: getattr(LO, k) for k in ("RUN", "RELEASE_WT", "RELEASE_BRANCH", "PATHC_BRANCH", "DRIVER",
                                             "head_pushed", "preconditions", "launch", "restore", "env_instance",
                                             "REQUESTS", "in_ns", "_end")}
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


if __name__ == "__main__":
    unittest.main()
