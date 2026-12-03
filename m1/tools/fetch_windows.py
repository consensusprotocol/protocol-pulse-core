"""Download only (no Scribe, no paid call): every window in WINDOWS.json through the RELEASE's post_live_prefetch.prefetch
(the lock service's and the render's acquisition), the service's PATH, a private copy of the cookies; plus, for the
windows labelled in FORCE, the two M1 routes called directly (the private downloader's section; the whole source cut).
Each into its own new, empty folder under OUT. Prints one line a window: route, seconds, streams, duration."""
import json, os, shutil, subprocess, sys, time
REL = "/home/ultron/worktrees/pp-m1-release/pipeline"
SERVICE_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:/usr/games:/usr/local/games:/snap/bin"
windows, OUT, force = json.load(open(sys.argv[1])), sys.argv[2], set(sys.argv[3:])
os.makedirs(OUT, exist_ok=True)
root = os.path.join(OUT, "_cookie_root")
if not os.path.exists(root):
    os.makedirs(os.path.join(root, "data"))
    shutil.copyfile("/home/ultron/protocol_pulse/data/yt_cookies.txt", os.path.join(root, "data", "yt_cookies.txt"))
    os.chmod(os.path.join(root, "data", "yt_cookies.txt"), 0o600)
os.environ["PATH"] = SERVICE_PATH
sys.path.insert(0, REL)
import select_passages as SPX, post_live_prefetch as PLP
SPX.PIPELINE_DIR = os.path.join(root, "pipeline")
SPX.POST_LIVE_DIR = os.path.join(root, "data", "post_live_cache")
PLP.COOKIES = os.path.join(root, "data", "yt_cookies.txt")
print(f"first route: {shutil.which('yt-dlp')} | M1 routes: {PLP.YTDLP_PRIVATE} "
      f"{subprocess.run([PLP.YTDLP_PRIVATE, '--version'], capture_output=True, text=True).stdout.strip()}", flush=True)

def streams(p):
    d = PLP._probe(p)
    return ",".join(f"{s.get('codec_type')}" for s in d.get("streams") or []), float((d.get("format") or {}).get("duration") or 0)

done = {}
for w in windows:
    key = f"{w['video_id']}.{w['start']:.3f}-{w['end']:.3f}"
    rd = os.path.join(OUT, key)
    if key in done:
        print(f"{w['label']:12s} {key}: the same window as {done[key]}", flush=True); continue
    done[key] = w["label"]
    assert not os.path.exists(rd), rd
    t = time.time()
    res = PLP.prefetch(w["video_id"], w["start"], w["end"], rd, log=lambda m: print("   " + m, flush=True))
    dt = time.time() - t
    if not res or not res[0]:
        print(f"{w['label']:12s} {key}: NO WINDOW after {dt:.0f} s", flush=True); continue
    route = json.load(open(res[0] + ".route.json"))["route"] if os.path.exists(res[0] + ".route.json") else "first route (_download_window)"
    ok, why = PLP._whole(res[0], (w["end"] + 15) - round(max(0, w["start"] - 15)))
    print(f"{w['label']:12s} {key}: {route}; {dt:.0f} s; start {res[1]:g}; {why}; whole={ok}; {res[0]}", flush=True)
    if w["label"] in force:
        dl_start, dl_end = float(round(max(0, w["start"] - 15))), w["end"] + 15
        for name, fn in (("section, private downloader", PLP._section_retry), ("whole source, cut", PLP._whole_source)):
            fd = os.path.join(OUT, f"{key}.forced_{name.split(',')[0].replace(' ', '_')}")
            os.makedirs(os.path.join(fd, "sources"))
            out, tries, t = os.path.join(fd, "sources", f"{w['video_id']}.mp4"), [], time.time()
            ok = fn(w["video_id"], dl_start, dl_end, out, PLP.COOKIES, tries)
            print(f"   FORCED M1 route '{name}': ok={ok} in {time.time() - t:.0f} s; "
                  f"{[(x['route'], x.get('format', '')[:40], x.get('exit'), x.get('why')) for x in tries]}; {out}", flush=True)
