"""pathc/media_check.py: is a fetched source file whole? Decoded picture, sound, duration, timestamps.

Every figure is measured on the decoded file (ffmpeg / ffprobe on CPU), never read from container metadata alone:
- picture: a video stream that decodes with no decoder error, at least PICTURE_SHARE of its expected frames, and
  frames that are not flat (a luma range of at least FLAT_RANGE on some sampled frame);
- sound: an audio stream whose decoded mean level is above SILENT_DB;
- duration: the file within DURATION_TOL_S of what was asked;
- timestamps: every stream starts within START_TOL_S of 0, video and audio end within AV_END_TOL_S of each other,
  and the video's decode timestamps only ever rise.
validate() returns {"ok": bool, "why": [reasons], ...measurements}. Any check that cannot be measured fails."""
import json
import re
import subprocess

PICTURE_SHARE = 0.95      # decoded frames / (duration x frame rate)
FLAT_RANGE = 12           # 8-bit luma max - min on a sampled frame; below it on every sample = no picture
SILENT_DB = -60.0         # volumedetect mean_volume at or below it = no sound
DURATION_TOL_S = 0.50
START_TOL_S = 0.15
AV_END_TOL_S = 0.20


def _run(cmd, timeout=600):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def _rate(s):
    try:
        a, b = str(s).split("/")
        return float(a) / float(b) if float(b) else None
    except (ValueError, ZeroDivisionError):
        return None


def probe(path):
    r = _run(["ffprobe", "-v", "error", "-show_entries",
              "stream=index,codec_type,codec_name,width,height,avg_frame_rate,r_frame_rate,start_time,duration:"
              "format=duration,start_time,size,format_name", "-of", "json", path], timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def decode_errors(path):
    """Every decoder or demuxer error line of a full decode of every stream."""
    r = _run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0", "-f", "null", "-"])
    return [ln for ln in r.stderr.splitlines() if ln.strip()]


def video_frames(path):
    r = _run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
              "stream=nb_read_frames", "-of", "csv=p=0", path])
    try:
        return int(r.stdout.strip().split(",")[0])
    except ValueError:
        return 0


def luma_ranges(path, every_s=1.0):
    """(YMIN, YMAX) of one decoded frame a second."""
    r = _run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:v:0", "-vf",
              f"fps=1/{every_s},signalstats,metadata=print:file=-", "-f", "null", "-"])
    lo = [float(x) for x in re.findall(r"lavfi\.signalstats\.YMIN=([0-9.]+)", r.stdout)]
    hi = [float(x) for x in re.findall(r"lavfi\.signalstats\.YMAX=([0-9.]+)", r.stdout)]
    return list(zip(lo, hi))


def mean_volume(path):
    r = _run(["ffmpeg", "-nostdin", "-v", "info", "-i", path, "-map", "0:a:0", "-af", "volumedetect", "-f", "null",
              "-"])
    m = re.search(r"mean_volume:\s*(-?[0-9.]+|-inf) dB", r.stderr)
    if not m:
        return None
    return float("-inf") if m.group(1) == "-inf" else float(m.group(1))


def video_dts_rising(path):
    r = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=dts_time", "-of",
              "csv=p=0", path])
    ts = []
    for ln in r.stdout.split():
        try:
            ts.append(float(ln.strip(",")))
        except ValueError:
            continue
    if len(ts) < 2:
        return False, len(ts)
    return all(b > a for a, b in zip(ts, ts[1:])), len(ts)


def validate(path, expect_s=None, need_video=True, need_audio=True):
    out = {"path": path, "why": []}
    why = out["why"]
    try:
        info = probe(path)
    except Exception as e:                                       # noqa: BLE001  unmeasured = not whole
        return {"path": path, "ok": False, "why": [f"unreadable: {type(e).__name__}: {str(e)[:200]}"]}
    streams = info.get("streams") or []
    v = [s for s in streams if s.get("codec_type") == "video"]
    a = [s for s in streams if s.get("codec_type") == "audio"]
    fmt = info.get("format") or {}
    dur = float(fmt.get("duration") or 0.0)
    out.update({"duration_s": round(dur, 3), "bytes": int(fmt.get("size") or 0),
                "video": [{k: s.get(k) for k in ("codec_name", "width", "height", "avg_frame_rate", "start_time",
                                                 "duration")} for s in v],
                "audio": [{k: s.get(k) for k in ("codec_name", "start_time", "duration")} for s in a]})
    errs = decode_errors(path)
    out["decode_errors"] = len(errs)
    out["decode_error_sample"] = errs[:3]
    if errs:
        why.append(f"{len(errs)} decode error line(s), first: {errs[0][:160]}")
    if need_video:
        if not v:
            why.append("no video stream")
        else:
            fps = _rate(v[0].get("avg_frame_rate")) or _rate(v[0].get("r_frame_rate"))
            vdur = float(v[0].get("duration") or dur or 0.0)
            n = video_frames(path)
            want = (fps or 0.0) * vdur
            out["frames_decoded"], out["frames_expected"] = n, round(want, 1)
            if not fps or want <= 0 or n < PICTURE_SHARE * want:
                why.append(f"picture: {n} frame(s) decoded of about {want:.0f} expected")
            ranges = luma_ranges(path)
            out["luma_samples"] = len(ranges)
            out["luma_range_max"] = max((h - lo for lo, h in ranges), default=None)
            if not ranges or out["luma_range_max"] < FLAT_RANGE:
                why.append(f"picture: flat or undecodable frames (luma range {out['luma_range_max']})")
            rising, npk = video_dts_rising(path)
            out["video_packets"] = npk
            if not rising:
                why.append("timestamps: video decode timestamps do not only rise")
    if need_audio:
        if not a:
            why.append("no audio stream")
        else:
            mv = mean_volume(path)
            out["mean_volume_db"] = mv
            if mv is None or mv <= SILENT_DB:
                why.append(f"sound: mean volume {mv} dB (silent or unmeasured)")
    for s in v + a:
        st = float(s.get("start_time") or 0.0)
        if abs(st) > START_TOL_S:
            why.append(f"timestamps: a {s.get('codec_type')} stream starts at {st:.3f} s")
    if v and a and need_video and need_audio:
        ve = float(v[0].get("start_time") or 0.0) + float(v[0].get("duration") or 0.0)
        ae = float(a[0].get("start_time") or 0.0) + float(a[0].get("duration") or 0.0)
        out["av_end_gap_s"] = round(ve - ae, 3)
        if abs(ve - ae) > AV_END_TOL_S:
            why.append(f"timestamps: video ends {ve:.3f} s, audio {ae:.3f} s")
    if expect_s is not None:
        out["expect_s"] = round(float(expect_s), 3)
        if abs(dur - float(expect_s)) > DURATION_TOL_S:
            why.append(f"duration: {dur:.3f} s against {float(expect_s):.3f} s asked")
    out["ok"] = not why
    return out


if __name__ == "__main__":
    import sys
    p, e = sys.argv[1], (float(sys.argv[2]) if len(sys.argv) > 2 else None)
    nv = "--audio-only" in sys.argv
    na = "--video-only" in sys.argv
    print(json.dumps(validate(p, e, need_video=not nv, need_audio=not na), indent=1))
