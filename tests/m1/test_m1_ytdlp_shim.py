#!/usr/bin/env python3
"""The run's downloader (m1/launch.ytdlp_shim), run for real (/bin/sh) against a stand-in for the private yt-dlp that
records each call's arguments: the cookies first, as build 178 needs (one call, a fresh private copy, removed after);
when that call fails (11 Dec 2026 from about 03:15 ET: HTTP 403 on every media URL with the cookies, none without),
the same call ONCE more without any cookies, the caller's own --cookies pair or --cookies=... removed and every other
argument kept as given (spaces included); its exit code is the answer; no live cookies file: no cookies at all."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1 import launch as ML  # noqa: E402

STUB = """#!/bin/sh
# the private yt-dlp's stand-in: one line per call, its arguments separated by '|'; it fails with any --cookies when
# FAIL_WITH_COOKIES is 1, and always when FAIL_ALWAYS is 1
line=""; has=0
for a in "$@"; do line="$line|$a"; case "$a" in --cookies|--cookies=*) has=1;; esac; done
echo "$line" >> "$CALLS"
if [ "$FAIL_ALWAYS" = 1 ]; then exit 7; fi
if [ "$FAIL_WITH_COOKIES" = 1 ] && [ $has = 1 ]; then echo "ERROR: ffmpeg exited with code 1" >&2; exit 1; fi
if [ $has = 0 ] && [ -n "$FAIL_NOCOOKIE_TIMES" ]; then   # YouTube's bot check: the first N calls without cookies fail
  k=$(cat "$CALLS.n" 2>/dev/null || echo 0); k=$((k + 1)); echo $k > "$CALLS.n"
  if [ $k -le "$FAIL_NOCOOKIE_TIMES" ]; then echo "ERROR: Sign in to confirm you're not a bot" >&2; exit 1; fi
fi
exit 0
"""


class TheRunsDownloader(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.private = os.path.join(self.root, "private-yt-dlp")
        with open(self.private, "w") as f:
            f.write(STUB)
        os.chmod(self.private, 0o755)
        self.live = os.path.join(self.root, "live_cookies.txt")
        with open(self.live, "w") as f:
            f.write("# Netscape HTTP Cookie File\n")
        self.calls = os.path.join(self.root, "calls.log")
        self.tmpdir = os.path.join(self.root, "mktemp")
        os.makedirs(self.tmpdir)

    def tearDown(self):
        self.tmp.cleanup()

    def shim(self, live=True):
        with mock.patch.object(ML, "YTDLP_PRIVATE", self.private), \
                mock.patch.object(ML, "LIVE_COOKIES", self.live if live else os.path.join(self.root, "none.txt")):
            return os.path.join(ML.ytdlp_shim({"run": os.path.join(self.root, "run")}), "yt-dlp")

    def run_shim(self, exe, args, **env):
        e = dict(os.environ, CALLS=self.calls, TMPDIR=self.tmpdir, FAIL_WITH_COOKIES="0", FAIL_ALWAYS="0",
                 PP_SHIM_PAUSE_S="0")                                    # the pause between tries: none in tests
        e.update(env)
        rc = subprocess.run([exe] + args, env=e, capture_output=True, timeout=30).returncode
        with open(self.calls) as f:
            return rc, [ln.rstrip("\n").split("|")[1:] for ln in f]

    def test_the_cookies_first_and_only_once_when_they_work(self):
        rc, calls = self.run_shim(self.shim(), ["-f", "bestaudio", "https://www.youtube.com/watch?v=X"])
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "--cookies")
        self.assertTrue(calls[0][1].startswith(self.tmpdir))                  # a private copy, never the live file
        self.assertEqual(calls[0][2:], ["-f", "bestaudio", "https://www.youtube.com/watch?v=X"])
        self.assertEqual(os.listdir(self.tmpdir), [])                         # the copy removed after the call

    def test_a_refused_cookie_call_is_made_once_more_without_any_cookies(self):
        args = ["--cookies", "/caller/own.txt", "-o", "/a b/c %(ext)s", "--cookies=/x.txt", "--download-sections",
                "*1.00-2.00", "https://www.youtube.com/watch?v=X"]
        rc, calls = self.run_shim(self.shim(), args, FAIL_WITH_COOKIES="1")
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][2:], args)                                  # first: the cookies, then as given
        self.assertEqual(calls[1], ["-o", "/a b/c %(ext)s", "--download-sections", "*1.00-2.00",
                                    "https://www.youtube.com/watch?v=X"])     # then: no cookies at all, the rest kept
        self.assertEqual(os.listdir(self.tmpdir), [])

    def test_both_failing_answers_the_last_calls_exit_after_every_try(self):
        rc, calls = self.run_shim(self.shim(), ["https://www.youtube.com/watch?v=X"], FAIL_ALWAYS="1")
        self.assertEqual((rc, len(calls)), (7, 1 + ML.SHIM_TRIES))            # the cookies once, then every try
        self.assertTrue(all("--cookies" not in c for c in calls[1:]))

    def test_the_bot_check_coming_and_going_is_tried_again_without_cookies(self):
        rc, calls = self.run_shim(self.shim(), ["-f", "b", "URL"], FAIL_WITH_COOKIES="1", FAIL_NOCOOKIE_TIMES="1")
        self.assertEqual((rc, len(calls)), (0, 3))                            # 403, the bot check, then the file
        self.assertEqual(calls[1:], [["-f", "b", "URL"], ["-f", "b", "URL"]])

    def test_tries_stop_at_the_first_download(self):
        rc, calls = self.run_shim(self.shim(), ["URL"], FAIL_WITH_COOKIES="1")
        self.assertEqual((rc, len(calls)), (0, 2))

    def test_no_live_cookies_no_cookies_at_all(self):
        rc, calls = self.run_shim(self.shim(live=False), ["-f", "b", "URL"])
        self.assertEqual((rc, calls), (0, [["-f", "b", "URL"]]))


if __name__ == "__main__":
    unittest.main()
