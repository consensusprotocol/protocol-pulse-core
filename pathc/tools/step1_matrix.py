"""STEP 1 harness: which of downloader version and format request takes the picture away?

Every trial runs in its own new, empty folder under OUT (default /home/ultron/pp_pathc_out/step1/trials) and writes
RESULT.json there (the command, the downloader, the format it selected, exit code, and pathc.media_check.validate()).

  factorial   the hand-made cut's own download line (cut.sh / cut3.sh flags), for each downloader x format request
  render      the renderer's own source fetch: select_passages._download_window, imported from this checkout
  visual      the builder's contact-sheet fetch: visual_pin.fetch then visual_pin.sheet (no model is asked)

The downloader for `render` and `visual` is chosen the only way that code allows: the first `yt-dlp` on PATH. The
private one is put first on PATH through a folder holding one `yt-dlp` that execs it by its explicit path. No cookies
are used (yt-dlp writes its cookie jar back into the file it is given). Nothing here calls a paid vendor."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
from pathc import media_check  # noqa: E402

SYSTEM = "/usr/bin/yt-dlp"
PRIVATE = os.path.join(REPO, ".venv", "bin", "yt-dlp")
FORMATS = {
    "A_cut1": "bv*[height<=1080]+ba/b[height<=1080]/b",                                   # cut.sh (first cut)
    "B_cut3": "bv*[height<=1080][vcodec^=avc]+ba[ext=m4a]/bv*[height<=1080]+ba/b",        # cut3.sh (the one that worked)
    "C_cut2": "137+140/136+140/bv*[ext=mp4][height<=1080]+ba[ext=m4a]/18",                # cut2.sh
}
SPANS = {"ohVQyjeedyc": (2.04, 13.98), "l4GRgbXyQJU": (310.61, 319.67), "0EemGc9ml5o": (291.38, 296.16)}


def tool_version(y):
    return subprocess.run([y, "--version"], capture_output=True, text=True, timeout=60).stdout.strip()


def selected(y, fmt, vid):
    r = subprocess.run([y, "-s", "--no-playlist", "--no-warnings", "-f", fmt, "--print",
                        "%(format_id)s|%(vcodec)s|%(acodec)s|%(height)s|%(protocol)s|%(format_note)s",
                        f"https://www.youtube.com/watch?v={vid}"], capture_output=True, text=True, timeout=120)
    return (r.stdout.strip().splitlines() or [r.stderr.strip()[-200:]])[-1]


def new_dir(out, name):
    d = os.path.join(out, name)
    if os.path.exists(d):
        raise SystemExit(f"REFUSED: {d} exists (evidence is never overwritten)")
    os.makedirs(d)
    return d


def shim(out, y):
    """A folder whose only file is `yt-dlp`, exec'ing `y` by its explicit path."""
    d = os.path.join(out, "_shim_" + ("system" if y == SYSTEM else "private"))
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "yt-dlp")
    with open(p, "w") as f:
        f.write(f"#!/bin/sh\nexec {y} \"$@\"\n")
    os.chmod(p, 0o755)
    return d


def factorial(out, vids, ylist, fkeys):
    rows = []
    for vid in vids:
        a, b = SPANS[vid]
        for y in ylist:
            for k in fkeys:
                tag = "system" if y == SYSTEM else "private"
                d = new_dir(out, f"factorial_{vid}_{tag}_{k}")
                cmd = [y, "-v", "--no-progress", "--no-playlist", "-f", FORMATS[k], "--download-sections",
                       f"*{a}-{b}", "--force-keyframes-at-cuts", "--merge-output-format", "mp4", "-o",
                       os.path.join(d, "raw.%(ext)s"), f"https://www.youtube.com/watch?v={vid}"]
                t0 = time.time()
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
                with open(os.path.join(d, "ytdlp.log"), "w") as f:
                    f.write(r.stdout + "\n--- stderr\n" + r.stderr)
                files = sorted(x for x in os.listdir(d) if x.startswith("raw."))
                res = {"trial": "factorial", "video_id": vid, "span": [a, b], "downloader": tag,
                       "version": tool_version(y), "format_key": k, "format": FORMATS[k],
                       "selected": selected(y, FORMATS[k], vid), "exit": r.returncode,
                       "seconds": round(time.time() - t0, 1), "files": files,
                       "check": (media_check.validate(os.path.join(d, files[0]), b - a) if files else
                                 {"ok": False, "why": ["no file written"]})}
                with open(os.path.join(d, "RESULT.json"), "w") as f:
                    json.dump(res, f, indent=1)
                rows.append(res)
                print(f"{vid} {tag:7s} {k:7s} sel={res['selected'][:40]:40s} ok={res['check']['ok']} "
                      f"{'; '.join(res['check']['why'])[:150]}", flush=True)
    return rows


def render_path(out, vids, ylist):
    """select_passages._download_window, exactly as pinned.prepare:278 calls it (vid, lo, hi, run_dir)."""
    rows = []
    sys.path.insert(0, os.path.join(REPO, "pipeline"))
    for y in ylist:
        tag = "system" if y == SYSTEM else "private"
        env_path = shim(out, y) + os.pathsep + os.environ.get("PATH", "")
        for vid in vids:
            a, b = SPANS[vid]
            d = new_dir(out, f"render_{vid}_{tag}")
            code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import select_passages as SP; "
                    "r = SP._download_window(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]); "
                    "print(json.dumps(r))")
            t0 = time.time()
            r = subprocess.run([sys.executable, "-B", "-c", code, os.path.join(REPO, "pipeline"), vid, str(a), str(b),
                                d], capture_output=True, text=True, timeout=900,
                               env=dict(os.environ, PATH=env_path))
            got = None
            try:
                got = json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                pass
            path, dl_start = (got if isinstance(got, list) else (None, None))
            dl_end = round(b + 15.0)
            res = {"trial": "render", "video_id": vid, "span": [a, b], "downloader": tag, "version": tool_version(y),
                   "format": "select_passages._download_window (PIPELINE_LAWS section 4)",
                   "selected": selected(y, "bestvideo[height<=1080][vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
                                           "bestvideo[height<=1080]+bestaudio/best[height<=1080]", vid),
                   "returned": got, "stderr_tail": r.stderr[-600:], "seconds": round(time.time() - t0, 1)}
            if path:
                res["check"] = media_check.validate(path, dl_end - float(dl_start))
            else:
                res["check"] = {"ok": False, "why": ["_download_window returned no file"]}
            with open(os.path.join(d, "RESULT.json"), "w") as f:
                json.dump(res, f, indent=1)
            rows.append(res)
            print(f"render {vid} {tag:7s} ok={res['check']['ok']} {'; '.join(res['check']['why'])[:160]}", flush=True)
    return rows


def visual_path(out, vids, ylist):
    """visual_pin.fetch then visual_pin.sheet: visual_for's steps before its model call."""
    rows = []
    for y in ylist:
        tag = "system" if y == SYSTEM else "private"
        env_path = shim(out, y) + os.pathsep + os.environ.get("PATH", "")
        for vid in vids:
            a, b = SPANS[vid]
            d = new_dir(out, f"visual_{vid}_{tag}")
            code = ("import sys, json; sys.path.insert(0, sys.argv[1]); import visual_pin as VP; "
                    "v = VP.fetch(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]); "
                    "p, sha, ts = VP.sheet(v, float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]); "
                    "print(json.dumps({'video': v, 'sheet': p, 'sha256': sha, 'stills': len(ts)}))")
            t0 = time.time()
            r = subprocess.run([sys.executable, "-B", "-c", code, os.path.join(REPO, "pipeline"), vid, str(a), str(b),
                                d], capture_output=True, text=True, timeout=900,
                               env=dict(os.environ, PATH=env_path))
            got = None
            try:
                got = json.loads(r.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                pass
            res = {"trial": "visual", "video_id": vid, "span": [a, b], "downloader": tag, "version": tool_version(y),
                   "format": "visual_pin.FORMAT", "selected": selected(
                       y, "bv*[height<=480][ext=mp4]/bv*[height<=480]/b[height<=480]", vid),
                   "returned": got, "stderr_tail": r.stderr[-600:], "seconds": round(time.time() - t0, 1)}
            res["check"] = (media_check.validate(got["video"], b - a, need_audio=False) if got else
                            {"ok": False, "why": ["visual_pin.fetch/sheet raised: " + r.stderr.strip()[-300:]]})
            with open(os.path.join(d, "RESULT.json"), "w") as f:
                json.dump(res, f, indent=1)
            rows.append(res)
            print(f"visual {vid} {tag:7s} ok={res['check']['ok']} {'; '.join(res['check']['why'])[:160]}", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("factorial", "render", "visual"))
    ap.add_argument("--out", default="/home/ultron/pp_pathc_out/step1/trials")
    ap.add_argument("--videos", default=",".join(SPANS))
    ap.add_argument("--downloaders", default="system,private")
    ap.add_argument("--formats", default="A_cut1,B_cut3")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    vids = [v for v in a.videos.split(",") if v]
    ylist = [{"system": SYSTEM, "private": PRIVATE}[x] for x in a.downloaders.split(",") if x]
    if shutil.which("ffprobe") is None:
        raise SystemExit("ffprobe missing")
    if a.what == "factorial":
        rows = factorial(a.out, vids, ylist, [k for k in a.formats.split(",") if k])
    elif a.what == "render":
        rows = render_path(a.out, vids, ylist)
    else:
        rows = visual_path(a.out, vids, ylist)
    with open(os.path.join(a.out, f"SUMMARY_{a.what}_{time.strftime('%Y%m%dT%H%M%S')}.json"), "w") as f:
        json.dump(rows, f, indent=1)


if __name__ == "__main__":
    main()
