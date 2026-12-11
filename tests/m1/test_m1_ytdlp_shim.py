#!/usr/bin/env python3
"""The run's downloader (m1/launch.ytdlp_shim), run for real (/bin/sh) against a stand-in for the private yt-dlp that
records each call's arguments and time (the execution owner, 11 Dec 2026 09:25 ET):
- the private yt-dlp with its JavaScript runtime (--js-runtimes deno:<path>, yt-dlp's documented option) on every call;
- WITHOUT cookies first (the caller's own --cookies pair or --cookies=... removed, every other argument kept as
  given, spaces included), up to SHIM_TRIES calls; then ONE call with a fresh private copy of the cookies (removed
  after), the last resort; the exit code is the last call's; no live cookies file: no cookie call at all;
- the shared pacing guard: two calls are at least the gap apart, across separate shim processes."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1 import launch as ML  # noqa: E402

STUB = """#!/bin/sh
# the private yt-dlp's stand-in: one line per call (its time, then its arguments separated by '|'); it fails the
# first FAIL_NOCOOKIE_TIMES calls without cookies, every call with cookies when FAIL_WITH_COOKIES is 1, and always when
# FAIL_ALWAYS is 1
line="$(date +%s.%N)"; has=0
for a in "$@"; do line="$line|$a"; case "$a" in --cookies|--cookies=*) has=1;; esac; done
echo "$line" >> "$CALLS"
if [ "$FAIL_ALWAYS" = 1 ]; then exit 7; fi
if [ $has = 1 ] && [ "$FAIL_WITH_COOKIES" = 1 ]; then echo "ERROR: ffmpeg exited with code 1" >&2; exit 1; fi
if [ $has = 0 ] && [ -n "$FAIL_NOCOOKIE_TIMES" ]; then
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
        self.deno = os.path.join(self.root, "deno")
        open(self.deno, "w").close()
        self.live = os.path.join(self.root, "live_cookies.txt")
        with open(self.live, "w") as f:
            f.write("# Netscape HTTP Cookie File\n")
        self.calls = os.path.join(self.root, "calls.log")
        self.tmpdir = os.path.join(self.root, "mktemp")
        os.makedirs(self.tmpdir)

    def tearDown(self):
        self.tmp.cleanup()

    def shim(self, live=True, deno=True):
        with mock.patch.object(ML, "YTDLP_PRIVATE", self.private), \
                mock.patch.object(ML, "DENO", self.deno if deno else os.path.join(self.root, "no-deno")), \
                mock.patch.object(ML, "LIVE_COOKIES", self.live if live else os.path.join(self.root, "none.txt")):
            return os.path.join(ML.ytdlp_shim({"run": os.path.join(self.root, "run")}), "yt-dlp")

    def env(self, **kw):
        e = dict(os.environ, CALLS=self.calls, TMPDIR=self.tmpdir, FAIL_WITH_COOKIES="0", FAIL_ALWAYS="0",
                 PP_SHIM_PAUSE_S="0", PP_SHIM_GAP_S="0")        # no pause and no pacing unless a test asks for them
        e.update(kw)
        return e

    def run_shim(self, exe, args, **env):
        rc = subprocess.run([exe] + args, env=self.env(**env), capture_output=True, timeout=60).returncode
        return rc, self.read()

    def read(self):
        with open(self.calls) as f:
            rows = [ln.rstrip("\n").split("|") for ln in f]
        return [r[1:] for r in rows]

    def times(self):
        with open(self.calls) as f:
            return [float(ln.split("|")[0]) for ln in f]

    JS = ["--js-runtimes"]

    def test_without_cookies_first_with_the_runtime_and_only_once_when_it_works(self):
        args = ["--cookies", "/caller/own.txt", "-o", "/a b/c %(ext)s", "--cookies=/x.txt", "-f", "b", "URL"]
        rc, calls = self.run_shim(self.shim(), args)
        self.assertEqual((rc, len(calls)), (0, 1))
        self.assertEqual(calls[0], ["--js-runtimes", f"deno:{self.deno}", "-o", "/a b/c %(ext)s", "-f", "b", "URL"])

    def test_the_bot_check_coming_and_going_is_tried_again_without_cookies(self):
        rc, calls = self.run_shim(self.shim(), ["-f", "b", "URL"], FAIL_NOCOOKIE_TIMES="1")
        self.assertEqual((rc, len(calls)), (0, 2))
        self.assertTrue(all("--cookies" not in c for c in calls))

    def test_the_cookies_are_the_last_resort_a_fresh_copy_removed_after(self):
        rc, calls = self.run_shim(self.shim(), ["-f", "b", "URL"], FAIL_NOCOOKIE_TIMES="99")
        self.assertEqual((rc, len(calls)), (0, ML.SHIM_TRIES + 1))
        self.assertTrue(all("--cookies" not in c for c in calls[:-1]))
        last = calls[-1]
        self.assertEqual(last[:2], ["--js-runtimes", f"deno:{self.deno}"])
        self.assertEqual(last[2], "--cookies")
        self.assertTrue(last[3].startswith(self.tmpdir))                     # a private copy, never the live file
        self.assertEqual(os.listdir(self.tmpdir), [])                         # removed after the call

    def test_everything_failing_answers_the_last_calls_exit(self):
        rc, calls = self.run_shim(self.shim(), ["URL"], FAIL_ALWAYS="1")
        self.assertEqual((rc, len(calls)), (7, ML.SHIM_TRIES + 1))

    def test_no_live_cookies_no_cookie_call(self):
        rc, calls = self.run_shim(self.shim(live=False), ["URL"], FAIL_ALWAYS="1")
        self.assertEqual((rc, len(calls)), (7, ML.SHIM_TRIES))
        self.assertTrue(all("--cookies" not in c for c in calls))

    def test_no_runtime_on_this_machine_no_runtime_flag(self):
        rc, calls = self.run_shim(self.shim(deno=False), ["URL"])
        self.assertEqual(calls, [["URL"]])

    def test_the_pacing_guard_holds_two_calls_apart_across_shim_processes(self):
        exe = self.shim()
        env = self.env(PP_SHIM_GAP_S="1.5")
        procs = [subprocess.Popen([exe, f"URL{i}"], env=env) for i in range(3)]
        for p in procs:
            self.assertEqual(p.wait(timeout=60), 0)
        t = sorted(self.times())
        self.assertEqual(len(t), 3)
        self.assertTrue(all(b - a >= 1.4 for a, b in zip(t, t[1:])), t)   # at least the gap, whoever came first


class TheNamespacesUseIt(unittest.TestCase):
    def test_the_releases_private_routes_go_through_the_shim(self):
        p = {"run": "/RUN"}
        with mock.patch.object(ML, "_orig_env_instance", lambda p, name, run_name, offline=False: {"X": "1"}):
            e = ML.env_instance(p, "render", "r")
        self.assertEqual(e["PP_YTDLP"], "/RUN/bin/yt-dlp")
        self.assertTrue(e["PATH"].startswith("/RUN/bin" + os.pathsep))


if __name__ == "__main__":
    unittest.main()
