"""STEP 1: path C's source fetch (pathc/fetch.py) and the whole-file check (pathc/media_check.py). Network blocked.

The format tables are the real ones of 29 Nov 2026 (tests/pathc/fixtures/formats_*.json, frozen without URLs by
pathc/tools/freeze_formats.py); selection runs offline in path C's own yt-dlp (pathc/tools/select_offline.py)."""
import json
import os
import socket
import subprocess
import tempfile
import unittest
from unittest import mock

from pathc import fetch, media_check, netguard

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FIX = os.path.join(HERE, "fixtures")
SELECT = os.path.join(REPO, "pathc", "tools", "select_offline.py")
FIRST_CUT = "bv*[height<=1080]+ba/b[height<=1080]/b"                        # /home/ultron/pp_offline_proof/cut.sh
RENDERER = ("bestvideo[height<=1080][vcodec^=avc1]+bestaudio[acodec^=mp4a]/bestvideo[height<=1080]+bestaudio/"
            "best[height<=1080]")                                            # select_passages._download_window


def select(fixture, spec, formats=None):
    path = os.path.join(FIX, fixture)
    if formats is not None:                                   # a variant of the real table
        with open(path) as f:
            info = json.load(f)
        info["formats"] = formats(info["formats"])
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
        json.dump(info, tmp)
        tmp.close()
        path = tmp.name
    py = os.path.join(REPO, ".venv", "bin", "python")
    r = subprocess.run([py, "-B", "-W", "ignore", SELECT, path, spec], capture_output=True, text=True, timeout=120,
                       env=netguard.child_env())
    if r.returncode != 0:
        raise AssertionError(f"offline selection crashed: {r.stderr[-400:]}")
    return r.stdout.strip().splitlines()[-1]


def make(path, video="testsrc2=size=320x240:rate=30", audio="sine=frequency=440:sample_rate=48000", seconds=2.0):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
    if video:
        cmd += ["-f", "lavfi", "-i", f"{video}:duration={seconds}"]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"{audio}:duration={seconds}"]
    cmd += (["-c:v", "libx264", "-pix_fmt", "yuv420p"] if video else []) + (["-c:a", "aac"] if audio else [])
    subprocess.run(cmd + [path], check=True, timeout=60)
    return path


class TheGuard(unittest.TestCase):
    def test_sockets_are_blocked_in_this_process(self):
        with self.assertRaises(netguard.NetBlocked) as e:
            socket.getaddrinfo("www.youtube.com", 443)
        self.assertTrue(str(e.exception).startswith(netguard.PREFIX))
        with self.assertRaises(netguard.NetBlocked):
            socket.gethostbyaddr("8.8.8.8")
        with self.assertRaises(netguard.NetBlocked):
            socket.getnameinfo(("8.8.8.8", 53), 0)

    def test_and_in_a_child_python(self):
        r = subprocess.run(["python3", "-B", "-c", "import socket; socket.create_connection(('example.com', 443))"],
                           capture_output=True, text=True, env=netguard.child_env(), timeout=60)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(netguard.PREFIX + ": create_connection", r.stderr)


class TheDownloader(unittest.TestCase):
    def test_path_c_runs_its_own_pinned_downloader_by_explicit_path(self):
        exe = fetch.ytdlp()
        self.assertTrue(os.path.isabs(exe))
        self.assertEqual(exe, os.path.join(REPO, ".venv", "bin", "yt-dlp"))
        self.assertNotEqual(os.path.realpath(exe), os.path.realpath(fetch.SHARED))

    def test_the_shim_execs_it_by_that_path(self):
        with tempfile.TemporaryDirectory() as d:
            sd = fetch.shim_dir(d)
            self.assertEqual(sorted(os.listdir(sd)), ["yt-dlp"])
            body = open(os.path.join(sd, "yt-dlp")).read()
            self.assertIn(f"exec {fetch.YTDLP} ", body)
            r = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True, timeout=60,
                               env=netguard.child_env(PATH=sd + os.pathsep + os.environ["PATH"]))
            self.assertEqual(r.stdout.strip(), fetch.YTDLP_VERSION)

    def test_a_missing_or_other_version_downloader_is_refused(self):
        with mock.patch.object(fetch, "YTDLP", "/nonexistent/yt-dlp"):
            with self.assertRaises(fetch.FetchRefused) as e:
                fetch.ytdlp()
            self.assertIn("missing", str(e.exception))
        with mock.patch.object(fetch, "YTDLP_VERSION", "1999.01.01"):
            with self.assertRaises(fetch.FetchRefused) as e:
                fetch.ytdlp()
            self.assertIn("not the pinned", str(e.exception))


class TheFormatRequest(unittest.TestCase):
    def test_must_fail_the_first_cuts_request_selects_the_premium_hls_stream(self):
        """The trap the fix removes: on both failing videos the first cut's request takes itag 616 over HLS."""
        for vid in ("l4GRgbXyQJU", "0EemGc9ml5o"):
            got = select(f"formats_{vid}.json", FIRST_CUT)
            self.assertTrue(got.startswith("616:m3u8_native+"), (vid, got))

    def test_path_c_request_takes_avc1_and_mp4a_over_https(self):
        want = {"l4GRgbXyQJU": "137:https+140-20:https", "0EemGc9ml5o": "137:https+140-20:https",
                "ohVQyjeedyc": "137:https+140:https"}
        for vid, w in want.items():
            self.assertEqual(select(f"formats_{vid}.json", fetch.FORMAT), w)
            self.assertEqual(select(f"formats_{vid}.json", RENDERER), w)    # the renderer's own request agrees

    def test_without_avc1_it_still_never_takes_hls(self):
        no_avc = lambda fs: [f for f in fs if not str(f.get("vcodec", "")).startswith("avc1")]  # noqa: E731
        got = select("formats_l4GRgbXyQJU.json", fetch.FORMAT, no_avc)
        self.assertNotIn("m3u8", got)
        self.assertNotEqual(got, "NONE")
        only_hls_video = lambda fs: [f for f in fs if f.get("vcodec") in (None, "none")  # noqa: E731
                                     or "m3u8" in str(f.get("protocol"))]
        self.assertEqual(select("formats_l4GRgbXyQJU.json", fetch.FORMAT, only_hls_video), "NONE")


class TheWholeFileCheck(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def test_a_whole_file_passes(self):
        c = media_check.validate(make(os.path.join(self.d, "ok.mp4")), 2.0)
        self.assertTrue(c["ok"], c["why"])
        self.assertEqual(c["decode_errors"], 0)

    def test_audio_only_is_not_whole(self):
        c = media_check.validate(make(os.path.join(self.d, "a.mp4"), video=None), 2.0)
        self.assertFalse(c["ok"])
        self.assertIn("no video stream", c["why"])

    def test_silence_is_not_whole(self):
        c = media_check.validate(make(os.path.join(self.d, "s.mp4"), audio="anullsrc=r=48000:cl=stereo"), 2.0)
        self.assertFalse(c["ok"])
        self.assertTrue(any(w.startswith("sound:") for w in c["why"]), c["why"])

    def test_a_flat_picture_is_not_whole(self):
        c = media_check.validate(make(os.path.join(self.d, "f.mp4"), video="color=c=black:size=320x240:rate=30"),
                                 2.0)
        self.assertFalse(c["ok"])
        self.assertTrue(any(w.startswith("picture: flat") for w in c["why"]), c["why"])

    def test_the_wrong_length_is_not_whole(self):
        c = media_check.validate(make(os.path.join(self.d, "l.mp4")), 4.0)
        self.assertFalse(c["ok"])
        self.assertTrue(any(w.startswith("duration:") for w in c["why"]), c["why"])


class TheFetchFailsClosed(unittest.TestCase):
    def test_an_audio_only_download_that_exits_0_is_refused(self):
        """yt-dlp exits 0 with an audio-only mp4 (the 616 trap): fetch_window refuses it."""
        d = tempfile.mkdtemp()
        out = os.path.join(d, "w")
        real = subprocess.run

        def fake(cmd, *a, **k):
            if cmd and cmd[0] == fetch.YTDLP and "--version" not in cmd:
                make(os.path.join(out, "src.mp4"), video=None, seconds=3.0)
                return subprocess.CompletedProcess(cmd, 0, "", "")
            return real(cmd, *a, **k)
        with mock.patch.object(fetch.subprocess, "run", side_effect=fake):
            with self.assertRaises(fetch.FetchRefused) as e:
                fetch.fetch_window("l4GRgbXyQJU", 310.0, 313.0, out)
        self.assertIn("no video stream", str(e.exception))

    def test_a_used_folder_is_refused(self):
        d = tempfile.mkdtemp()
        open(os.path.join(d, "x"), "w").close()
        with self.assertRaises(fetch.FetchRefused):
            fetch.fetch_window("l4GRgbXyQJU", 310.0, 313.0, d)


if __name__ == "__main__":
    unittest.main()
