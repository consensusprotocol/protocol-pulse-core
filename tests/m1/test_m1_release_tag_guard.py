#!/usr/bin/env python3
"""THE APPROVED-TAG GUARD (the execution owner, 11 Dec 2026 15:40 ET, item 5), on a scratch git repository: before any
approval tag exists the release head passes as before; an ANNOTATED approval tag at the head passes; an untagged
divergence after it is refused; the rollback tag's commit passes; a LIGHTWEIGHT tag under the approval name is no
approval."""
import os
import shutil
import subprocess
import tempfile
import unittest

from m1 import launch as ML


def git(root, *a):
    subprocess.run(["git", "-C", root, *a], check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                            GIT_COMMITTER_EMAIL="t@t"))


class TheApprovedTagGuard(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="m1_tag_guard_")
        self.addCleanup(shutil.rmtree, self.root, True)
        git(self.root, "init", "-q", "-b", "m1-release")
        self.commit("base")

    def commit(self, msg):
        with open(os.path.join(self.root, "f.txt"), "a") as f:
            f.write(msg + "\n")
        git(self.root, "add", "f.txt")
        git(self.root, "commit", "-q", "-m", msg)

    def test_no_approval_tag_yet_the_committed_head_passes_as_before(self):
        self.assertTrue(ML.release_tag_guard(self.root)[0])

    def test_the_annotated_approval_tag_at_the_head_passes(self):
        git(self.root, "tag", "-a", ML.APPROVAL_TAGS[0], "-m", "the execution owner's approval")
        ok, why = ML.release_tag_guard(self.root)
        self.assertTrue(ok, why)

    def test_an_untagged_divergence_is_refused(self):
        git(self.root, "tag", "-a", ML.APPROVAL_TAGS[0], "-m", "approved")
        self.commit("an untagged change after the approval")
        ok, why = ML.release_tag_guard(self.root)
        self.assertFalse(ok)
        self.assertIn("untagged divergence", why)

    def test_the_rollback_tags_commit_passes(self):
        git(self.root, "tag", "-a", ML.ROLLBACK_TAGS[0], "-m", "before R4")
        self.commit("R4")
        git(self.root, "tag", "-a", ML.APPROVAL_TAGS[0], "-m", "approved")
        git(self.root, "checkout", "-q", ML.ROLLBACK_TAGS[0])
        ok, why = ML.release_tag_guard(self.root)
        self.assertTrue(ok, why)

    def test_a_lightweight_tag_is_no_approval(self):
        git(self.root, "tag", ML.APPROVAL_TAGS[0])
        ok, why = ML.release_tag_guard(self.root)
        self.assertFalse(ok)
        self.assertIn("not a local ANNOTATED tag", why)


if __name__ == "__main__":
    unittest.main()
