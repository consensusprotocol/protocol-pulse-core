"""pathc/fetch.py: path C's source fetch, the STEP 1 fix (docs/pathc/STEP1_SOURCE_PICTURE.md).

The cause of the missing picture was the FORMAT REQUEST, not the downloader version: a request that admits a
"Premium" VP9 HLS stream (itag 616, m3u8_native) gets, through a section download (ffmpeg 4.4.2, -ss on the HLS
input), ZERO video packets, and yt-dlp still exits 0 with an audio-only mp4. Both downloader versions select it and
fail identically; the renderer's own request (PIPELINE_LAWS section 4) selects 137+140 and is whole.

So path C:
- runs ITS OWN downloader by explicit path (YTDLP, pinned in pathc/tools/make_venv.sh), never the shared
  /usr/bin/yt-dlp, and gives the existing modules that call `yt-dlp` from PATH (transcript_truth.audio_window,
  visual_pin.fetch, select_passages._download_window) the same binary through shim_dir();
- asks with FORMAT: section 4's order (avc1 + mp4a first), never an HLS stream;
- accepts a fetched file only when pathc.media_check.validate() finds it whole (decoded picture, sound, duration,
  timestamps). Anything else raises FetchRefused: never a pass."""
import os
import subprocess

from pathc import media_check

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YTDLP = os.path.join(REPO, ".venv", "bin", "yt-dlp")
YTDLP_VERSION = "2026.10.21"
SHARED = "/usr/bin/yt-dlp"
NO_HLS = "[protocol!*=m3u8]"
FORMAT = (f"bv*[height<=1080][vcodec^=avc1]{NO_HLS}+ba[acodec^=mp4a]{NO_HLS}/"
          f"bv*[height<=1080]{NO_HLS}+ba{NO_HLS}")


class FetchRefused(Exception):
    """A source that is not whole, or a downloader that is not path C's own."""


def ytdlp():
    """Path C's downloader, by its explicit path; refused when absent or not the pinned version."""
    if not os.access(YTDLP, os.X_OK):
        raise FetchRefused(f"path C's downloader is missing: {YTDLP} (build it with pathc/tools/make_venv.sh)")
    v = subprocess.run([YTDLP, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()
    if v != YTDLP_VERSION:
        raise FetchRefused(f"path C's downloader is {v!r}, not the pinned {YTDLP_VERSION}")
    return YTDLP


def shim_dir(base):
    """A folder holding only `yt-dlp`, which execs path C's downloader by its explicit path. Put it first on PATH
    for any existing module that runs `yt-dlp` by name."""
    exe = ytdlp()
    d = os.path.join(base, "pathc_bin")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "yt-dlp")
    body = f"#!/bin/sh\nexec {exe} \"$@\"\n"
    if not os.path.exists(p) or open(p).read() != body:
        with open(p + ".tmp", "w") as f:
            f.write(body)
        os.chmod(p + ".tmp", 0o755)
        os.replace(p + ".tmp", p)
    return d


def fetch_window(video_id, start, end, out_dir, need_video=True, timeout=600):
    """[start, end] of the video as a whole mp4 (section download, keyframes forced at the cuts) -> (path, check).
    out_dir must be a new, empty folder (downloads are untrusted data)."""
    if os.path.exists(out_dir) and os.listdir(out_dir):
        raise FetchRefused(f"{out_dir} is not empty")
    os.makedirs(out_dir, exist_ok=True)
    cmd = [ytdlp(), "-q", "--no-warnings", "--no-progress", "--no-playlist", "-f", FORMAT, "--download-sections",
           f"*{float(start):.2f}-{float(end):.2f}", "--force-keyframes-at-cuts", "--merge-output-format", "mp4",
           "-o", os.path.join(out_dir, "src.%(ext)s"), f"https://www.youtube.com/watch?v={video_id}"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    files = sorted(f for f in os.listdir(out_dir) if f.startswith("src.") and not f.endswith(".part"))
    if r.returncode != 0 or not files:
        raise FetchRefused(f"no file for {video_id} {start}-{end}: exit {r.returncode}: {r.stderr.strip()[-300:]}")
    path = os.path.join(out_dir, files[0])
    check = media_check.validate(path, float(end) - float(start), need_video=need_video)
    if not check["ok"]:
        raise FetchRefused(f"{video_id} {start}-{end} is not whole: {'; '.join(check['why'])}")
    return path, check
