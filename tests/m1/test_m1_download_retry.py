#!/usr/bin/env python3
"""THE EXECUTION OWNER'S ORDER OF 11 DEC 2026 03:00 ET, ITEM 3: "a check left UNMEASURED by a transient tool failure
(build 206: the opener's contact sheet, yt-dlp CalledProcessError; the download worked minutes later) must be retried
(3 tries with backoff) before it can cost a clip its slot; still unmeasured after retries stays fail-closed as now."

Every downloader call behind a per-clip check goes through transcript_truth.download: the frame sheet's section
(visual_pin.fetch), the word checks' audio window (transcript_truth.audio_window: the second listen and the hook onset)
and a post_live stream's whole stream (transcript_truth.whole_stream). Offline: the downloader, ffmpeg, the duration
probe and the wait are stubbed; the stderr below is a stand-in (build 206's own stderr was never recorded)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for p in (os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "providers"), os.path.join(REPO, "tests", "package")):
    if p not in sys.path:
        sys.path.insert(0, p)
import transcript_truth as TT  # noqa: E402
import visual_pin as VP  # noqa: E402
from test_providers import router  # noqa: E402
from test_visual_pin import CLEAN, M, VFake  # noqa: E402

STDERR = (b"Deprecated Feature: Support for Python version 3.10 has been deprecated.\n"
          b"WARNING: [youtube] No supported JavaScript runtime could be found.\n"
          b"ERROR: [youtube] vid00000001: HTTP Error 403: Forbidden\n")


class Downloader:
    """yt-dlp scripted call by call: 'fail' (exit 1), 'timeout', 'missing' (no such program) or 'ok' (writes the file
    it would); ffmpeg writes its output file; every other program returns."""

    def __init__(self, plan):
        self.plan, self.calls = list(plan), []

    def run(self, cmd, **kw):
        if cmd[0] == "yt-dlp":
            self.calls.append(dict(kw))
            step = self.plan.pop(0) if self.plan else "ok"
            if step == "fail":
                raise subprocess.CalledProcessError(1, cmd, output=b"", stderr=STDERR)
            if step == "timeout":
                raise subprocess.TimeoutExpired(cmd, kw.get("timeout"), stderr=b"")
            if step == "missing":
                raise FileNotFoundError(2, "No such file or directory", "yt-dlp")
            fmt = cmd[cmd.index("-f") + 1]
            with open(cmd[cmd.index("-o") + 1].replace("%(ext)s", "m4a" if "bestaudio" in fmt else "mp4"), "w") as f:
                f.write("media")
        elif cmd[0] == "ffmpeg":
            with open(cmd[-1], "w") as f:
                f.write("wav")
        return mock.Mock(returncode=0, stdout=b"", stderr=b"")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.work = self.tmp.name
        self.waits = []

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, plan, fn):
        dl = Downloader(plan)
        with mock.patch.object(TT.subprocess, "run", dl.run), \
                mock.patch.object(TT, "_sleep", self.waits.append), \
                mock.patch.object(TT, "media_seconds", lambda p: 100.0 if os.path.exists(p) else 0.0), \
                mock.patch.object(TT, "POST_LIVE_CACHE", os.path.join(self.work, "no_cache")):
            return dl, fn()


class TheDownloader(Base):
    CMD = ["yt-dlp", "-q", "-f", "bestaudio", "-o", "x.%(ext)s", "https://www.youtube.com/watch?v=vid00000001"]

    def test_a_failure_is_tried_again_after_30_then_90_s(self):
        cmd = list(self.CMD)
        cmd[cmd.index("-o") + 1] = os.path.join(self.work, "x.%(ext)s")
        dl, got = self.run_with(["fail", "fail", "ok"], lambda: TT.download(cmd, timeout=300))
        self.assertEqual(got.returncode, 0)
        self.assertEqual(len(dl.calls), 3)
        self.assertEqual(self.waits, [30.0, 90.0])
        self.assertTrue(all(c == {"check": True, "timeout": 300, "capture_output": True} for c in dl.calls))

    def test_three_failures_raise_each_tries_reason_and_stay_a_called_process_error(self):
        with self.assertRaises(subprocess.CalledProcessError) as cm:
            self.run_with(["fail", "timeout", "fail"], lambda: TT.download(self.CMD, timeout=300))
        e = cm.exception
        self.assertIsInstance(e, TT.DownloadFailed)
        self.assertEqual(self.waits, [30.0, 90.0])
        self.assertEqual(e.reasons, ["exit 1: ERROR: [youtube] vid00000001: HTTP Error 403: Forbidden",
                                     "timed out after 300 s",
                                     "exit 1: ERROR: [youtube] vid00000001: HTTP Error 403: Forbidden"])
        self.assertTrue(str(e).startswith("the downloader failed 3 tries: exit 1: ERROR: [youtube] vid00000001"))

    def test_no_downloader_at_all_is_not_tried_again(self):
        with self.assertRaises(FileNotFoundError):
            self.run_with(["missing", "ok"], lambda: TT.download(self.CMD, timeout=300))
        self.assertEqual(self.waits, [])

    def test_a_first_success_waits_for_nothing(self):
        cmd = list(self.CMD)
        cmd[cmd.index("-o") + 1] = os.path.join(self.work, "x.%(ext)s")
        dl, _ = self.run_with(["ok"], lambda: TT.download(cmd, timeout=300))
        self.assertEqual((len(dl.calls), self.waits), (1, []))


class TheChecksDownloads(Base):
    def test_the_frame_sheets_section_is_tried_again(self):
        dl, path = self.run_with(["fail", "ok"], lambda: VP.fetch("vid00000001", 3.18, 8.26, self.work))
        self.assertEqual(path, os.path.join(self.work, "visual", "vid00000001_3180_8260.mp4"))
        self.assertEqual((len(dl.calls), self.waits), (2, [30.0]))

    def test_the_word_checks_audio_window_is_tried_again(self):
        dl, (wav, a) = self.run_with(["fail", "fail", "ok"],
                                     lambda: TT.audio_window("vid00000001", 3.18, 8.26, self.work))
        self.assertTrue(os.path.exists(wav))
        self.assertEqual((a, len(dl.calls), self.waits), (0.0, 3, [30.0, 90.0]))

    def test_a_post_live_whole_stream_is_tried_again(self):
        dl, path = self.run_with(["timeout", "ok"],
                                 lambda: TT.whole_stream("vid00000001", "bestaudio", self.work, "audio"))
        self.assertTrue(path.endswith("vid00000001.whole-audio.m4a"))
        self.assertEqual((dl.calls[0]["timeout"], len(dl.calls), self.waits), (1800, 2, [30.0]))


class TheVisualCheck(Base):
    """visual_for end to end with the real fetch (only the sheet's drawing is stubbed, as in test_visual_pin)."""

    def setUp(self):
        super().setUp()
        self.sheet = os.path.join(self.work, "visual_x.jpg")
        with open(self.sheet, "wb") as f:
            f.write(b"\xff\xd8 not a real jpeg")
        self.saved = VP.sheet
        VP.sheet = lambda v, s, e, wd: (self.sheet, "ab" * 32, [236.69, 253.26])

    def tearDown(self):
        VP.sheet = self.saved
        super().tearDown()

    def test_two_failed_downloads_then_a_fetch_is_measured_and_keeps_its_slot(self):
        h = VFake("heimdall:qwen", "heimdall", answer=json.dumps(CLEAN))
        r = router(self.work, [h], {"visual_check": ["heimdall:qwen", "heimdall:qwen"]})
        dl, rec = self.run_with(["fail", "fail", "ok"], lambda: VP.visual_for(r, M, self.work, {}))
        self.assertTrue(rec["measured"], rec.get("why"))
        self.assertEqual((len(dl.calls), self.waits, h.calls), (3, [30.0, 90.0], 1))

    def test_three_failed_downloads_stay_unmeasured_and_nothing_is_asked(self):
        h = VFake("heimdall:qwen", "heimdall", answer=json.dumps(CLEAN))
        r = router(self.work, [h], {"visual_check": ["heimdall:qwen", "heimdall:qwen"]})
        cache = {}
        dl, rec = self.run_with(["fail", "fail", "fail"], lambda: VP.visual_for(r, M, self.work, cache))
        self.assertIs(rec["measured"], False)
        self.assertTrue(rec["why"].startswith("no contact sheet: DownloadFailed: the downloader failed 3 tries: exit 1: "
                                              "ERROR: [youtube] vid00000001: HTTP Error 403"), rec["why"])
        self.assertEqual((len(dl.calls), self.waits, h.calls, cache), (3, [30.0, 90.0], 0, {}))


class TheWordChecks(Base):
    """The second listen (package.truth_for) and the hook onset (hook_onset._measure) after three failed downloads:
    not measured, never a pass, the reason recorded."""

    def test_the_second_listen_stays_unmeasured_after_three(self):
        import package as PK
        m = {"moment_id": "m1", "video_id": "vid00000001", "start": 3.18, "end": 8.26, "text": "words"}
        _, t = self.run_with(["fail"] * 3, lambda: PK.truth_for(None, m, self.work, {}))
        self.assertIs(t["ok"], False)
        self.assertTrue(t["error"].startswith("DownloadFailed: the downloader failed 3 tries"), t["error"])
        self.assertEqual(self.waits, [30.0, 90.0])

    def test_the_hook_onset_stays_unmeasured_after_three(self):
        import hook_onset as HO
        _, rec = self.run_with(["fail"] * 3,
                               lambda: HO._measure(None, 0, 1, "vid00000001", 3.18, 8.26, self.work, None, None))
        self.assertEqual((rec["pass"], rec["measured"]), (False, False))
        self.assertTrue(rec["why"].startswith("no source audio: DownloadFailed: the downloader failed 3 tries"),
                        rec["why"])


if __name__ == "__main__":
    unittest.main()
