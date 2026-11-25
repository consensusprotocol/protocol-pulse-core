#!/usr/bin/env python3
"""
motion_pair_record.py: a read-only record of the 16:9 outro master and its consistency with the 9:16 master (motion identity
asset #2, owner 2026-11-25 17:47 ET, amended 17:49 ET). Neither master is modified; both are only decoded.

Writes:
- brand/motion/outro/METADATA_16x9.json, which holds:
  - the sha256 check, ffprobe streams, the embedded AI-content label;
  - volumedetect and EBU R128 loudness;
  - palette samples;
  - the final frame's waveform against GPT V2's canonical path and against the vertical's final frame;
  - the end-card type lines;
  - the pair comparison: duration, frame rate, animation timing, palette, loudness, audio level per frame.
- brand/motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4.manifest.json (the asset record);
- brand/previews/MOTION_04_outro_16x9_frames.jpg: five frames, at most 1600 px wide, JPEG quality 82;
- brand/previews/MOTION_05_outro_pair.jpg: the three waveform overlays and the timing small multiples.

Timing method. Both masters are decoded so the waveform has the same pixel width (about 212 px).
- Heartbeat complete. The final frame's tube, eroded to a band along its centre line, is registered to each frame over scale
  (0.80-1.60) and position. A frame is complete when at least 99 % of that band is lit (bright orange pixels); the first frame
  from which this holds is reported. Registration ignores the camera move, the entry streak and glow flares, which add lit
  pixels without completing the waveform. The threshold is 99 % rather than 95 %: at 95 % a flare let a shrunken template pass
  in 16:9 frames 32-33, at the scale-search bound 0.80. The first frame at 95 % is also recorded.
- Final look. The frame's tube, normalised to its own ends and baseline, matches the final frame's at IoU >= 0.9 (glow settled).
- Settled. The raw tube matches the final frame's at IoU >= 0.95 (no further movement).
- A type line is fully visible when the 95th-percentile brightness of its light pixels is at least 97 % of the final frame's
  and its pixel count at least 95 %. Light pixels are those with brightness > 60 and saturation < 0.4, so a fade is followed
  from its start. The wordmark is its two lines.
Usage: python3 motion_pair_record.py
"""
import hashlib
import io
import json
import re
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.signal import fftconvolve

import export_brand as eb
import motion_record as mr

BRAND = eb.BRAND
OUT = BRAND / "motion" / "outro"
H_MP4 = OUT / "Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4"
V_MP4 = mr.MP4
H_SHA, H_BYTES = "b244adda2fd1c20aff73bac79954a6674a461dd5500e58f9b7edf1f47dd3ed17", 1123405
FRAMES = (0, 26, 53, 80, 106)
DECODE_W = {"16x9": 810, "9x16": 360}            # equal waveform width in pixels after scaling (about 212 px)
TARGET_LUFS, TARGET_TP = -14.0, -1.5              # pipeline targets the owner stated for the migration (17:47 ET)
FPS = 24
ORANGE, IVORY, MUTED, GRID, SURFACE = (247, 147, 26), (246, 243, 235), (164, 184, 173), (43, 54, 49), (20, 28, 24)


def run(args, text=True):
    return subprocess.run(args, capture_output=True, text=text, check=True)


def probe(mp4):
    return json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4)]).stdout)


def decode(mp4, width):
    """Every frame, scaled to `width` (aspect kept), as uint8 RGB arrays (rawvideo from ffmpeg, deterministic)."""
    v = next(s for s in probe(mp4)["streams"] if s["codec_type"] == "video")
    h = round(v["height"] * width / v["width"] / 2) * 2
    raw = run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-vf", f"scale={width}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], text=False).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, width, 3)


def frame_full(mp4, n):
    raw = run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-vf", f"select='eq(n\\,{n})'", "-vsync", "0", "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], text=False).stdout
    return Image.open(io.BytesIO(raw)).convert("RGB")


def orange_mask(a):
    """The tube: bright, saturated orange pixels (motion_record's thresholds), the largest component, holes filled. Whole frame."""
    a = a.astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    v = a.max(axis=2)
    s = (v - a.min(axis=2)) / np.maximum(v, 1)
    m = (v > 170) & (r >= g) & (g >= b) & ((s > 0.55) | (v > 235))
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    core = lab == (1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1)))))
    return ndimage.binary_fill_holes(ndimage.binary_closing(core, iterations=2))


def light_mask(a, below):
    """Light type at any opacity: pixels brighter than the background (> 60) with low saturation (< 0.4), below row `below`.
    Returns the mask and the brightness."""
    a = a.astype(float)
    v = a.max(axis=2)
    s = (v - a.min(axis=2)) / np.maximum(v, 1)
    m = (v > 60) & (s < 0.4)
    m[:below] = False
    return m, v


def text_lines(mask):
    """Bands of rows containing type, separated by empty rows: [(top, bottom, pixels)]."""
    rows = mask.sum(axis=1)
    on = rows > max(2, 0.002 * mask.shape[1])
    lines, start = [], None
    for y, o in enumerate(on):
        if o and start is None:
            start = y
        if not o and start is not None:
            lines.append((start, y - 1, int(rows[start:y].sum())))
            start = None
    if start is not None:
        lines.append((start, len(on) - 1, int(rows[start:].sum())))
    return [l for l in lines if l[1] - l[0] >= 2]


def first_sustained(ok):
    """The first index from which every value is true (None if the last is not)."""
    i = len(ok)
    while i > 0 and ok[i - 1]:
        i -= 1
    return i if i < len(ok) else None


def registered_coverage(masks, sw):
    """Per frame: the share of the final waveform's centre band that is lit, at the best scale (0.80-1.60) and position."""
    band = ndimage.binary_erosion(masks[-1], iterations=max(1, int(round(0.3 * sw))))
    ys, xs = np.where(band)
    tpl = Image.fromarray((band[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    out = []
    for m in masks:
        best = (0.0, None)
        if m.sum() >= 30:
            mf = m.astype(np.float32)
            for s in np.round(np.arange(0.80, 1.601, 0.02), 2):
                w, h = round(tpl.width * s), round(tpl.height * s)
                if h > mf.shape[0] or w > mf.shape[1]:
                    continue
                t = (np.asarray(tpl.resize((w, h), Image.BILINEAR)) > 127).astype(np.float32)
                k = float(fftconvolve(mf, t[::-1, ::-1], mode="valid").max() / max(1.0, t.sum()))
                if k > best[0]:
                    best = (k, float(s))
        out.append((round(min(best[0], 1.0), 3), best[1]))
    return out


def normalised_iou(masks, fin_geo):
    """Per frame: IoU of the tube normalised to its own ends and baseline with the final frame's (0 when no waveform is measurable)."""
    nfin = mr.outro_mask_normalised(masks[-1], fin_geo, 500, 500)
    out = []
    for m in masks:
        val = 0.0
        if m.sum() >= 30:
            try:
                _, g = mr.envelope_features(m)
                if g["W"] >= 0.25 * fin_geo["W"] and g["sw"] > 0:
                    n = mr.outro_mask_normalised(m, g, 500, 500)
                    val = float((n & nfin).sum() / max(1, (n | nfin).sum()))
            except (ValueError, IndexError):       # a partly drawn tube has no measurable flat ends
                val = 0.0
        out.append(round(val, 3))
    return out


def timing(frames):
    masks = [orange_mask(f) for f in frames]
    _, geo = mr.envelope_features(masks[-1])
    cov = registered_coverage(masks, geo["sw"])
    niou = normalised_iou(masks, geo)
    raw = [round(float((m & masks[-1]).sum() / max(1, (m | masks[-1]).sum())), 3) for m in masks]
    below = int(np.where(masks[-1].any(axis=1))[0].max()) + 2
    fm, fv = light_mask(frames[-1], below)
    lines = text_lines(fm)
    ref = [(float(np.percentile(fv[t:b + 1][fm[t:b + 1]], 95)), int(fm[t:b + 1].sum())) for t, b, _ in lines]
    vis = [[] for _ in lines]
    for a in frames:
        m, v = light_mask(a, below)
        for k, ((t, b, _), (p_ref, n_ref)) in enumerate(zip(lines, ref)):
            t2, b2 = max(0, t - 2), b + 2
            sel = m[t2:b2 + 1]
            n = int(sel.sum())
            p = float(np.percentile(v[t2:b2 + 1][sel], 95)) if n >= 10 else 0.0
            vis[k].append((round(p / p_ref, 3), round(n / n_ref, 3)))
    full = [[p >= 0.97 and n >= 0.95 for p, n in line] for line in vis]
    sec = lambda f: None if f is None else round(f / FPS, 3)
    complete = first_sustained([c >= 0.99 for c, _ in cov])
    final_look = first_sustained([x >= 0.9 for x in niou])
    settled = first_sustained([x >= 0.95 for x in raw])
    wordmark = first_sustained([a and b for a, b in zip(full[0], full[1])]) if len(full) >= 2 else None
    lines_full = [first_sustained(x) for x in full]
    return {"frames": len(frames), "decoded_width_px": int(frames.shape[2]),
            "heartbeat_complete_frame": complete, "heartbeat_complete_s": sec(complete),
            "heartbeat_first_frame_95pct_lit": next((i for i, (c, _) in enumerate(cov) if c >= 0.95), None),
            "final_look_frame": final_look, "final_look_s": sec(final_look), "settled_frame": settled, "settled_s": sec(settled),
            "wordmark_fully_visible_frame": wordmark, "wordmark_fully_visible_s": sec(wordmark),
            "type_lines_fully_visible_frames": lines_full, "type_lines_fully_visible_s": [sec(f) for f in lines_full],
            "type_lines_decoded_rows": [[t, b] for t, b, _ in lines],
            "waveform_lit_share_by_frame": [c for c, _ in cov], "registration_scale_by_frame": [s for _, s in cov],
            "normalised_iou_with_final_by_frame": niou, "raw_iou_with_final_by_frame": raw,
            "wordmark_brightness_share_by_frame": [round(min(a[0], b[0]), 3) for a, b in zip(vis[0], vis[1])] if len(vis) >= 2 else [],
            "type_lines_brightness_and_pixel_share_by_frame": vis,
            "method": "see the docstring of brand/tools/motion_pair_record.py (registered centre-band coverage >= 0.99; normalised IoU >= 0.9; "
                      "raw IoU >= 0.95; type line p95 brightness >= 97 % and pixels >= 95 % of the final frame's); every key frame is the first "
                      "frame from which the condition holds to the end"}


def audio_by_frame(mp4):
    """RMS over both channels per video frame (1/24 s) of the decoded PCM, in dBFS; the audio past the last video frame is not counted."""
    a = next(s for s in probe(mp4)["streams"] if s["codec_type"] == "audio")
    sr, ch = int(a["sample_rate"]), int(a["channels"])
    x = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", str(mp4), "-map", "0:a:0", "-f", "f32le", "-acodec", "pcm_f32le", "-"], text=False).stdout, np.float32).reshape(-1, ch)
    n = sr / FPS
    rms = [round(20 * float(np.log10(max(1e-7, float(np.sqrt(np.mean(x[int(i * n):int((i + 1) * n)].astype(np.float64) ** 2)))))), 1) for i in range(int(len(x) // n))]
    pk = int(np.argmax(rms))
    return {"rms_dbfs_by_frame": rms, "sample_rate_hz": sr, "decoded_s": round(len(x) / sr, 3), "loudest_frame": pk, "loudest_rms_dbfs": rms[pk],
            "last_frame_rms_dbfs": rms[-1], "first_frame_within_20db_of_loudest": next(i for i, r in enumerate(rms) if r >= rms[pk] - 20),
            "method": audio_by_frame.__doc__}


def palette(a, core):
    """motion_record's palette samples, for a frame of any shape."""
    h, w = a.shape[:2]
    af = a.astype(float)
    border = np.zeros((h, w), bool)
    bw = int(0.08 * min(h, w))
    border[:bw] = border[-bw:] = True
    border[:, :bw] = border[:, -bw:] = True
    sw = max(2, int(np.sqrt(core.sum()) * 0.05))
    grown = ndimage.binary_dilation(core, iterations=sw * 2)
    v = af.max(axis=2)
    halo = grown & ~core & (v > 60)
    mid = np.zeros((h, w), bool)
    mid[int(0.2 * h):int(0.8 * h), int(0.15 * w):int(0.85 * w)] = True
    bg_mid = mid & ~grown & (v < 60)
    ys = np.where(core.any(axis=1))[0]
    ivory = light_mask(a, int(ys.max()) + 2)[0] & (v > 200) & ((af.max(axis=2) - af.min(axis=2)) < 40)
    med = lambda m: [int(x) for x in np.median(af[m], axis=0)]
    pal = {"background_border": med(border), "background_centre": med(bg_mid), "tube_core": med(core), "glow_ring": med(halo), "light_text": med(ivory)}
    out = {k: {"hex": "#%02X%02X%02X" % tuple(c), "lch": [round(x, 1) for x in mr.lch(c)]} for k, c in pal.items()}
    out["delta_e76"] = {"background_centre_vs_charcoal": round(mr.de76(pal["background_centre"], eb.hex_rgb("#141C18")), 1),
                        "background_border_vs_charcoal": round(mr.de76(pal["background_border"], eb.hex_rgb("#141C18")), 1),
                        "tube_core_vs_orange": round(mr.de76(pal["tube_core"], eb.hex_rgb("#F7931A")), 1),
                        "light_text_vs_ivory": round(mr.de76(pal["light_text"], eb.hex_rgb("#F6F3EB")), 1)}
    return out


def type_lines_full_res(a, core, waveform_w):
    """End-card type lines in a full-resolution final frame, with each line's height over the waveform's centre-line width."""
    lines = text_lines(light_mask(a, int(np.where(core.any(axis=1))[0].max()) + 2)[0])
    return [{"rows": [t, b], "height_px": b - t + 1, "height_over_waveform_width": round((b - t + 1) / waveform_w, 3)} for t, b, _ in lines]


def panel(d, box, ys, lo, hi, grid, fmt, marks, title, fonts):
    """One small multiple: a 2 px orange series over hairline gridlines, labelled hairlines at the measured frames."""
    x0, y0, w, h = box
    f11, f12 = fonts
    d.text((x0 - 34, y0 - 20), title, fill=IVORY, font=f12)
    for g in grid:
        y = y0 + h - (g - lo) / (hi - lo) * h
        d.line((x0, y, x0 + w, y), fill=GRID, width=1)
        d.text((x0 - 6, y), fmt(g), fill=MUTED, font=f11, anchor="rm")
    last = len(ys) - 1
    for t in range(0, last + 1, FPS):
        x = x0 + t / last * w
        d.line((x, y0 + h, x, y0 + h + 4), fill=GRID, width=1)
        d.text((x, y0 + h + 6), f"{t // FPS} s", fill=MUTED, font=f11, anchor="mt")
    for k, (fr, lab) in enumerate(marks):
        if fr is None:
            continue
        x = x0 + fr / last * w
        left = fr < 0.7 * last
        d.line((x, y0, x, y0 + h), fill=MUTED, width=1)
        d.text((x + 4 if left else x - 4, y0 + 2 + 14 * k), lab, fill=IVORY, font=f11, anchor="la" if left else "ra")
    pts = [(x0 + i / last * w, y0 + h - (min(max(v, lo), hi) - lo) / (hi - lo) * h) for i, v in enumerate(ys)]
    d.line(pts, fill=ORANGE, width=2, joint="curve")


def main():
    data = H_MP4.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    rec = {"file": H_MP4.relative_to(BRAND).as_posix(), "sha256": sha, "bytes": len(data), "sha256_matches_owner_record": sha == H_SHA,
           "bytes_match_owner_record": len(data) == H_BYTES}
    pr = probe(H_MP4)
    f = pr["format"]
    tags = dict(f.get("tags", {}))
    aigc = tags.pop("AIGC", None)
    rec["container"] = {"format_name": f["format_name"], "duration_s": float(f["duration"]), "bit_rate": int(f["bit_rate"]), "tags": tags}
    if aigc:
        j = json.loads(aigc)
        rec["container"]["aigc_label"] = {k: j[k] for k in ("Label", "ContentProducer", "ProduceID", "ContentPropagator", "PropagateID") if k in j}
        rec["container"]["aigc_label"]["signed_security_data"] = "TC260PG" in aigc
    keep = ("codec_name", "profile", "level", "pix_fmt", "width", "height", "sample_aspect_ratio", "display_aspect_ratio", "r_frame_rate", "avg_frame_rate",
            "duration", "nb_frames", "bit_rate", "has_b_frames", "color_range", "color_space", "color_transfer", "color_primaries", "sample_rate", "channels",
            "channel_layout", "sample_fmt")
    rec["streams"] = [{"type": s["codec_type"], **{k: s[k] for k in keep if k in s}} for s in pr["streams"]]
    vd = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(H_MP4), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"]).stderr
    e_ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(H_MP4), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    summ = e_[e_.rfind("Summary:"):]
    rec["loudness"] = {"mean_volume_db": float(re.search(r"mean_volume: ([-\d.]+) dB", vd).group(1)), "max_volume_db": float(re.search(r"max_volume: ([-\d.]+) dB", vd).group(1)),
                       "integrated_lufs": float(re.search(r"I:\s+([-\d.]+) LUFS", summ).group(1)), "lra_lu": float(re.search(r"LRA:\s+([-\d.]+) LU", summ).group(1)),
                       "true_peak_dbtp": float(re.search(r"Peak:\s+([-\d.]+) dBFS", summ).group(1))}
    vmeta = json.loads((OUT / "METADATA.json").read_text())
    hv, vv = next(s for s in rec["streams"] if s["type"] == "video"), next(s for s in vmeta["streams"] if s["type"] == "video")
    nlast = int(hv["nb_frames"]) - 1
    # final frames at full resolution: geometry, palette, type lines
    ha = np.asarray(frame_full(H_MP4, nlast))
    hcore = orange_mask(ha)
    fo, geo = mr.envelope_features(hcore)
    svg = mr.GPT_SVG.read_text()
    gpts = np.array(eb.sample(re.search(r' d="([^"]+)"', svg).group(1), 4000))
    fg, ng = mr.features(gpts, float(re.search(r'stroke-width="([\d.]+)"', svg).group(1))), mr.normalise(gpts)
    hmask = mr.outro_mask_normalised(hcore, geo)
    gmask = mr.stroke_mask(ng, fo["stroke_over_width"])
    iou_g = float((hmask & gmask).sum() / (hmask | gmask).sum())
    cx = np.clip((50 + ng[:, 0] * 900).round().astype(int), 0, 999)
    cy = np.clip((500 - ng[:, 1] * 900).round().astype(int), 0, 999)
    vfin = np.asarray(frame_full(V_MP4, int(vv["nb_frames"]) - 1))
    vcore = mr.tube_mask(Image.fromarray(vfin))
    vfo, vgeo = mr.envelope_features(vcore)
    vmask = mr.outro_mask_normalised(vcore, vgeo)
    iou_v = float((hmask & vmask).sum() / max(1, (hmask | vmask).sum()))
    rec["geometry"] = {"final_frame": nlast, "outro_16x9": fo, "gpt_v2": fg, "iou_tube_vs_gpt_at_outro_stroke": round(iou_g, 3),
                       "gpt_centreline_inside_outro_tube": round(float(hmask[cy, cx].mean()), 3), "iou_tube_vs_9x16_final_frame": round(iou_v, 3),
                       "outro_9x16_features": vfo, "stroke_px": round(geo["sw"], 1), "centreline_width_px": round(geo["W"], 1),
                       "method": "motion_record.envelope_features on the final frame at full resolution; tubes normalised to ends 0..1 and the flat baseline"}
    rec["palette"] = palette(ha, hcore)
    vp = vmeta["palette"]
    keys = ("background_border", "background_centre", "tube_core", "glow_ring", "light_text")
    rec["palette"]["delta_e76_vs_9x16"] = {k: round(mr.de76(eb.hex_rgb(rec["palette"][k]["hex"]), eb.hex_rgb(vp[k]["hex"])), 1) for k in keys}
    hl, vl = type_lines_full_res(ha, hcore, geo["W"]), type_lines_full_res(vfin, vcore, vgeo["W"])
    rec["typography"] = {"lines_16x9": hl, "lines_9x16": vl, "count_16x9": len(hl), "count_9x16": len(vl),
                         "method": "bands of light low-saturation rows below the tube in the final frame at full resolution (the wordmark's two stacked lines, "
                                   "then each tagline line); heights relative to the waveform's centre-line width, so the two masters compare at any size"}
    th = timing(decode(H_MP4, DECODE_W["16x9"]))
    tv = timing(decode(V_MP4, DECODE_W["9x16"]))
    ah, av = audio_by_frame(H_MP4), audio_by_frame(V_MP4)
    rec["pair"] = {"duration_s": {"16x9": round(float(hv["duration"]), 3), "9x16": round(float(vv["duration"]), 3)},
                   "frame_rate": {"16x9": hv["r_frame_rate"], "9x16": vv["r_frame_rate"]}, "frames": {"16x9": int(hv["nb_frames"]), "9x16": int(vv["nb_frames"])},
                   "timing_16x9": th, "timing_9x16": tv, "audio_16x9": ah, "audio_9x16": av,
                   "loudness": {"16x9": rec["loudness"], "9x16": vmeta["loudness"],
                                "integrated_difference_lu": round(rec["loudness"]["integrated_lufs"] - vmeta["loudness"]["integrated_lufs"], 1)},
                   "normalisation_to_targets": {k: {"gain_db": round(TARGET_LUFS - L["integrated_lufs"], 1), "true_peak_after_gain_dbtp": round(L["true_peak_dbtp"] + TARGET_LUFS - L["integrated_lufs"], 1),
                                                    "meets_tp_after_gain": L["true_peak_dbtp"] + TARGET_LUFS - L["integrated_lufs"] <= TARGET_TP}
                                                for k, L in (("16x9", rec["loudness"]), ("9x16", vmeta["loudness"]))},
                   "targets": {"integrated_lufs": TARGET_LUFS, "true_peak_dbtp_max": TARGET_TP}}
    assert sha == hashlib.sha256(H_MP4.read_bytes()).hexdigest()           # reading did not alter the master
    (OUT / "METADATA_16x9.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    L, a_ = rec["loudness"], next(s for s in rec["streams"] if s["type"] == "audio")
    lbl = rec["container"].get("aigc_label", {})
    manifest = {"asset": "Protocol Pulse branded animated outro (horizontal 16:9)", "category": "motion identity",
                "classification": "APPROVED SECONDARY CINEMATIC MOTION IDENTITY: the 16:9 counterpart of the vertical outro; creative direction approved "
                                  "(owner + GPT review, 2026-11-25 17:49 ET)",
                "named_motion_identity_exceptions": ["stacked cinematic wordmark", "italic tagline", "restrained luminous treatment"],
                "preferred_sole_tagline_for_future_derivatives": "The future is happening.",
                "status": "archived and preserved unchanged; not normalised, not regenerated, not integrated into Pulse Check (the video brand migration "
                          "is separately authorised)",
                "provenance": "Hailuo/MiniMax animation from the owner's GPT creative reference (owner, 2026-11-25 17:47 ET); the file's embedded AIGC label "
                              + (f"names ContentProducer {lbl.get('ContentProducer')}, ProduceID {lbl.get('ProduceID')}" if lbl else "is absent"),
                "file": rec["file"], "received": "2026-11-25 17:47 ET, staged read-only at /tmp/homepage_reforge_refs/motion/",
                "sha256": sha, "bytes": len(data), "preservation": "cp, then sha256 verified; no transcode, no remux, metadata untouched; local only (gitignored)",
                "video": {"codec": f"{hv['codec_name']} {hv.get('profile')}", "pixel_format": hv.get("pix_fmt"), "resolution": f"{hv['width']}x{hv['height']}",
                          "frame_rate": hv["r_frame_rate"], "frames": int(hv["nb_frames"]), "duration_s": round(float(hv["duration"]), 3), "bitrate_kbps": round(int(hv["bit_rate"]) / 1000)},
                "audio": {"codec": f"{a_['codec_name']} {a_.get('profile')}", "sample_rate_hz": int(a_["sample_rate"]), "channels": a_.get("channel_layout"),
                          "bitrate_kbps": round(int(a_["bit_rate"]) / 1000), "integrated_loudness_lufs": L["integrated_lufs"], "true_peak_dbtp": L["true_peak_dbtp"]},
                "record": "motion/outro/METADATA_16x9.json; METADATA.md, section 16:9"}
    (OUT / f"{H_MP4.name}.manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    f11, f12, f13, f15 = (ImageFont.truetype(mr.F_R, 11), ImageFont.truetype(mr.F_R, 12), ImageFont.truetype(mr.F_R, 13), ImageFont.truetype(mr.F_B, 15))
    # MOTION_04: five frames
    hfr = decode(H_MP4, 300)
    tw, th_ = 300, hfr.shape[1]
    sheet = Image.new("RGB", (len(FRAMES) * (tw + 12) + 12, 74 + th_ + 40), SURFACE)
    d = ImageDraw.Draw(sheet)
    d.text((12, 12), "MOTION 04 · Protocol Pulse branded animated outro (horizontal 16:9) · owner-supplied master · archived, not integrated", fill=IVORY, font=f15)
    d.text((12, 40), f"sha256 {sha[:16]}… · {len(data):,} bytes · {hv['width']} × {hv['height']} · {hv['r_frame_rate'].split('/')[0]} fps · {hv['nb_frames']} frames",
           fill=MUTED, font=f13)
    for i, n in enumerate(FRAMES):
        x = 12 + i * (tw + 12)
        sheet.paste(Image.fromarray(hfr[n]), (x, 74))
        d.text((x, 74 + th_ + 8), f"frame {n} · {n / FPS:.2f} s", fill=MUTED, font=f13)
    sheet.save(BRAND / "previews" / "MOTION_04_outro_16x9_frames.jpg", "JPEG", quality=82, optimize=True)
    # MOTION_05: three overlays on the normalised canvas, then the timing small multiples (one series per panel)
    W5, TW, TH, CROP = 1560, 480, 326, (0, 60, 1000, 740)
    fig = Image.new("RGB", (W5, 900), SURFACE)
    dd = ImageDraw.Draw(fig)
    dd.text((24, 14), "MOTION 05 · the two outro masters: final-frame waveforms on one canvas (same ends and baseline), and when each part of the end card arrives",
            fill=IVORY, font=f15)
    outline = lambda m: m & ~ndimage.binary_erosion(m, iterations=3)
    tiles = (("16:9 final frame and GPT V2's centre line (magenta)", hmask, None, True,
              f"IoU {rec['geometry']['iou_tube_vs_gpt_at_outro_stroke']} · {rec['geometry']['gpt_centreline_inside_outro_tube'] * 100:.1f} % of the line inside the tube"),
             ("9:16 final frame and GPT V2's centre line (magenta)", vmask, None, True,
              f"IoU {vmeta['geometry']['iou_tube_vs_gpt_at_outro_stroke']} · {vmeta['geometry']['gpt_centreline_inside_outro_tube'] * 100:.1f} % inside (recorded 12:54 ET)"),
             ("16:9 (orange) with the 9:16 outline (ivory)", hmask, outline(vmask), False, f"IoU {rec['geometry']['iou_tube_vs_9x16_final_frame']} between the two masters"))
    for i, (cap, m, ol, gpt, note) in enumerate(tiles):
        tile = Image.new("RGB", (1000, 1000), (30, 38, 33))
        tile.paste(Image.new("RGB", (1000, 1000), ORANGE), (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
        td = ImageDraw.Draw(tile)
        if ol is not None:
            tile.paste(Image.new("RGB", (1000, 1000), IVORY), (0, 0), Image.fromarray((ol * 255).astype(np.uint8)))
        if gpt:
            for x_, y_ in zip(cx[::3], cy[::3]):
                td.ellipse((x_ - 2.5, y_ - 2.5, x_ + 2.5, y_ + 2.5), fill=(255, 0, 255))
        x = 24 + i * (TW + 24)
        fig.paste(tile.crop(CROP).resize((TW, TH), Image.LANCZOS), (x, 66))
        dd.text((x, 66 + TH + 8), cap, fill=IVORY, font=f12)
        dd.text((x, 66 + TH + 26), note, fill=MUTED, font=f12)
    sec = lambda f: "—" if f is None else f"f{f} · {f / FPS:.2f} s"
    for r, (name, t, au) in enumerate((("16:9", th, ah), ("9:16", tv, av))):
        y0 = 470 + r * 205
        tag_marks = [(t["wordmark_fully_visible_frame"], f"wordmark {sec(t['wordmark_fully_visible_frame'])}")]
        tag_marks += [(fr, f"{'tagline' if k == 2 else 'second line'} {sec(fr)}") for k, fr in enumerate(t["type_lines_fully_visible_frames"]) if k >= 2]
        panel(dd, (58, y0, 440, 120), t["waveform_lit_share_by_frame"], 0, 1, (0, 0.5, 1), lambda g: f"{g:g}",
              [(t["heartbeat_complete_frame"], f"complete {sec(t['heartbeat_complete_frame'])}"), (t["final_look_frame"], f"final look {sec(t['final_look_frame'])}"),
               (t["settled_frame"], f"settled {sec(t['settled_frame'])}")],
              f"{name} · heartbeat: share of the final waveform lit (registered)", (f11, f12))
        panel(dd, (578, y0, 440, 120), t["wordmark_brightness_share_by_frame"], 0, 1, (0, 0.5, 1), lambda g: f"{g:g}", tag_marks,
              f"{name} · wordmark brightness, share of the final frame's", (f11, f12))
        panel(dd, (1098, y0, 440, 120), au["rms_dbfs_by_frame"], -80, 0, (-80, -60, -40, -20, 0), lambda g: f"{g:g}",
              [(au["loudest_frame"], f"loudest {sec(au['loudest_frame'])}")], f"{name} · audio level, RMS dBFS per frame", (f11, f12))
    dd.text((24, 878), "Methods: brand/tools/motion_pair_record.py docstring. Values per frame: motion/outro/METADATA_16x9.json (pair.timing_*, pair.audio_*).",
            fill=MUTED, font=f11)
    fig.save(BRAND / "previews" / "MOTION_05_outro_pair.jpg", "JPEG", quality=82, optimize=True)
    show = lambda t: {k: v for k, v in t.items() if not k.endswith("by_frame") and k != "method"}
    print(json.dumps({k: rec[k] for k in ("sha256_matches_owner_record", "bytes_match_owner_record", "loudness", "typography")}, indent=1))
    print(json.dumps({k: v for k, v in rec["geometry"].items() if k != "method"}))
    print(json.dumps({"16x9": show(th), "9x16": show(tv), "audio_16x9": show(ah), "audio_9x16": show(av)}, indent=1))
    print(json.dumps({k: rec["palette"][k] for k in ("delta_e76", "delta_e76_vs_9x16")}), json.dumps(rec["pair"]["normalisation_to_targets"]))


if __name__ == "__main__":
    main()
