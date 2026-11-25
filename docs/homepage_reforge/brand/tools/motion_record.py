#!/usr/bin/env python3
"""
motion_record.py — read-only record of the owner-supplied cinematic outro (motion identity, 2026-11-25).

The master, brand/motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4, is only read: never transcoded, re-muxed
or modified. The .mp4 stays local (brand/.gitignore). Frames are decoded into a temporary folder.

Writes:
- brand/motion/outro/METADATA.json: the sha256 check, ffprobe streams, volumedetect and EBU R128 loudness, palette samples,
  and the final frame's waveform against GPT V2's canonical path;
- brand/previews/MOTION_01_outro_frames.jpg: five frames, ≤ 1600 px wide, JPEG quality 82 (EVIDENCE_RETENTION.md §2).
Usage: python3 motion_record.py
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

import export_brand as eb

BRAND = eb.BRAND
MP4 = BRAND / "motion" / "outro" / "Protocol_Pulse_cinematic_branded_outro_vertical.mp4"
EXPECT_SHA, EXPECT_BYTES = "2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c", 1557621
GPT_SVG = BRAND / "candidates" / "gpt_v2" / "master" / "heartbeat-orange.svg"
FRAMES = (0, 26, 53, 80, 106)                      # first, quarter, half, three-quarter, last of 107
F_B, F_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def run(args):
    return subprocess.run(args, capture_output=True, text=True, check=True)


def lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T / np.array([0.95047, 1.0, 1.08883])
    x, y, z = np.moveaxis(xyz, -1, 0)                                     # keeps an image's (H, W) layout
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16 / 116)
    L, a, b = 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))
    return np.stack([L, a, b], -1)


def lch(rgb):
    L, a, b = lab(rgb)
    return float(L), float(np.hypot(a, b)), float(np.degrees(np.arctan2(b, a)) % 360)


def de76(p, q):
    return float(np.linalg.norm(lab(p) - lab(q)))


def features(pts, sw):
    """Waveform features with the definitions of compare_candidates.metrics(): heights above the flat baseline as a
    fraction of the centre-line width, y pointing down."""
    xL, xR = pts[:, 0].min(), pts[:, 0].max()
    W = xR - xL
    base = float(np.median(pts[pts[:, 0] < xL + 0.03 * W][:, 1]))
    bins = np.linspace(xL, xR, 201)
    up, lo, xc = [], [], []
    for i in range(200):
        m = (pts[:, 0] >= bins[i]) & (pts[:, 0] <= bins[i + 1])
        if m.any():
            up.append(pts[m, 1].min()); lo.append(pts[m, 1].max()); xc.append((bins[i] + bins[i + 1]) / 2)
    up, lo, xc = np.array(up), np.array(lo), np.array(xc)
    ip, it = int(up.argmin()), int(lo.argmax())
    idip = int(lo[:ip].argmax()) if ip > 0 else 0
    ilh = int(up[:max(1, idip)].argmin())
    irh = it + int(up[it:].argmin())
    rel = lambda y: (base - y) / W
    above = up < base - 0.01 * W
    return {"peak": round(float(rel(up[ip])), 3), "trough": round(float(-rel(lo[it])), 3), "left_hump": round(float(rel(up[ilh])), 3),
            "left_dip": round(float(-rel(lo[idip])), 3), "right_hump": round(float(rel(up[irh])), 3),
            "peak_x": round(float((xc[ip] - xL) / W), 3), "trough_x": round(float((xc[it] - xL) / W), 3),
            "flat_left": round(float((xc[above].min() - xL) / W), 3), "flat_right": round(float((xR - xc[above].max()) / W), 3),
            "stroke_over_width": round(float(sw / W), 4)}


def normalise(pts):
    """Ends at x = 0 and 1, flat baseline at y = 0, y up, both axes in units of the centre-line width."""
    xL, xR = pts[:, 0].min(), pts[:, 0].max()
    W = xR - xL
    base = float(np.median(pts[pts[:, 0] < xL + 0.03 * W][:, 1]))
    return np.stack([(pts[:, 0] - xL) / W, (base - pts[:, 1]) / W], 1)


def stroke_mask(npts, sw_rel, W=1000, H=1000):
    """Normalised centre points drawn as discs of diameter sw_rel × width (order-free, so a skeleton's unordered pixels and a
    sampled path are treated alike), on a W × H canvas with the baseline at H / 2."""
    sc, ox, oy, r = W * 0.9, W * 0.05, H / 2, sw_rel * W * 0.9 / 2
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    for x, y in npts:
        cx, cy = ox + x * sc, oy - y * sc
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
    return np.asarray(im) > 127


def tube_mask(frame):
    """The tube in the final frame: bright, saturated orange pixels above the wordmark, the largest component, holes filled
    (the shaded inner side of the tube is part of it)."""
    a = np.asarray(frame).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    v = a.max(axis=2)
    s = (v - a.min(axis=2)) / np.maximum(v, 1)
    region = np.zeros(r.shape, bool)
    region[: int(0.45 * r.shape[0])] = True                       # the mark sits above the wordmark
    m = region & (v > 170) & (r >= g) & (g >= b) & ((s > 0.55) | (v > 235))
    lab_, n = ndimage.label(m)
    core = lab_ == (1 + int(np.argmax(ndimage.sum(m, lab_, range(1, n + 1)))))
    return ndimage.binary_fill_holes(ndimage.binary_closing(core, iterations=2))


def envelope_features(core):
    """Features of the tube's centre line from its envelopes: where the centre line is level (every extremum, the flat ends)
    it lies half a stroke inside the tube's top and bottom edges, so the extremes are exact without a skeleton.
    Same definitions as features(); returns the features plus the frame-space geometry used to normalise."""
    cols = np.where(core.any(axis=0))[0]
    xs = np.arange(cols.min(), cols.max() + 1)
    top = np.array([np.argmax(core[:, x]) for x in xs], float)
    bot = np.array([core.shape[0] - 1 - np.argmax(core[::-1, x]) for x in xs], float)
    span_m = xs[-1] - xs[0]
    flat = np.r_[np.arange(int(0.03 * span_m), int(0.06 * span_m)), np.arange(len(xs) - int(0.06 * span_m), len(xs) - int(0.03 * span_m))]
    sw = float(np.median(bot[flat] - top[flat] + 1))                # thickness where the tube is horizontal
    base = float(np.median((top[flat] + bot[flat]) / 2))
    xL, xR = xs[0] + sw / 2, xs[-1] - sw / 2                        # round caps: the centre line ends half a stroke inside
    W = xR - xL
    up, lo = top + sw / 2, bot - sw / 2
    ip, it = int(up.argmin()), int(lo.argmax())
    idip = int(lo[:ip].argmax())
    ilh = int(up[:idip].argmin())
    irh = it + int(up[it:].argmin())
    rel = lambda y: (base - y) / W
    above = up < base - 0.01 * W
    f = {"peak": round(float(rel(up[ip])), 3), "trough": round(float(-rel(lo[it])), 3), "left_hump": round(float(rel(up[ilh])), 3),
         "left_dip": round(float(-rel(lo[idip])), 3), "right_hump": round(float(rel(up[irh])), 3),
         "peak_x": round(float((xs[ip] - xL) / W), 3), "trough_x": round(float((xs[it] - xL) / W), 3),
         "flat_left": round(float((xs[above].min() - xL) / W), 3), "flat_right": round(float((xR - xs[above].max()) / W), 3),
         "stroke_over_width": round(float(sw / W), 4)}
    return f, {"xL": float(xL), "W": float(W), "base": base, "sw": sw}


def outro_mask_normalised(core, geo, Wc=1000, Hc=1000):
    """The tube mask mapped to the stroke_mask() canvas: ends at x = 0 and 1, baseline at Hc / 2, scale 0.9 Wc per width."""
    sc, ox, oy = Wc * 0.9 / geo["W"], Wc * 0.05, Hc / 2
    # inverse affine: canvas (u, v) -> frame (x, y)
    inv = (1 / sc, 0, geo["xL"] - ox / sc, 0, 1 / sc, geo["base"] - oy / sc)
    im = Image.fromarray((core * 255).astype(np.uint8)).transform((Wc, Hc), Image.AFFINE, inv, resample=Image.BILINEAR)
    return np.asarray(im) > 127


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--debug", help="folder for a segmentation overlay (not part of the record)")
    args = ap.parse_args()
    data = MP4.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    rec = {"file": MP4.relative_to(BRAND).as_posix(), "sha256": sha, "bytes": len(data), "sha256_matches_owner_record": sha == EXPECT_SHA,
           "bytes_match_owner_record": len(data) == EXPECT_BYTES}
    pr = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(MP4)]).stdout)
    f = pr["format"]
    tags = dict(f.get("tags", {}))
    aigc = tags.pop("AIGC", None)
    rec["container"] = {"format_name": f["format_name"], "duration_s": float(f["duration"]), "bit_rate": int(f["bit_rate"]), "tags": tags}
    if aigc:
        j = json.loads(aigc)
        rec["container"]["aigc_label"] = {k: j[k] for k in ("Label", "ContentProducer", "ProduceID", "ContentPropagator", "PropagateID") if k in j}
        rec["container"]["aigc_label"]["signed_security_data"] = "TC260PG" in aigc
    keep = ("codec_name", "profile", "level", "pix_fmt", "width", "height", "sample_aspect_ratio", "display_aspect_ratio", "r_frame_rate",
            "avg_frame_rate", "duration", "nb_frames", "bit_rate", "has_b_frames", "color_range", "color_space", "color_transfer", "color_primaries",
            "sample_rate", "channels", "channel_layout", "sample_fmt")
    rec["streams"] = [{"type": s["codec_type"], **{k: s[k] for k in keep if k in s}} for s in pr["streams"]]
    vd = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(MP4), "-map", "0:a:0", "-af", "volumedetect", "-f", "null", "-"]).stderr
    eb_ = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(MP4), "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    summ = eb_[eb_.rfind("Summary:"):]
    rec["loudness"] = {"mean_volume_db": float(re.search(r"mean_volume: ([-\d.]+) dB", vd).group(1)),
                       "max_volume_db": float(re.search(r"max_volume: ([-\d.]+) dB", vd).group(1)),
                       "integrated_lufs": float(re.search(r"I:\s+([-\d.]+) LUFS", summ).group(1)),
                       "lra_lu": float(re.search(r"LRA:\s+([-\d.]+) LU", summ).group(1)),
                       "true_peak_dbtp": float(re.search(r"Peak:\s+([-\d.]+) dBFS", summ).group(1))}
    with tempfile.TemporaryDirectory(prefix="motion_frames_") as td:
        sel = "+".join(f"eq(n\\,{n})" for n in FRAMES)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(MP4), "-map", "0:v:0", "-vf", f"select='{sel}'", "-vsync", "0",
             str(Path(td) / "f_%02d.png")])
        frames = [Image.open(Path(td) / f"f_{i + 1:02d}.png").convert("RGB") for i in range(len(FRAMES))]
    assert sha == hashlib.sha256(MP4.read_bytes()).hexdigest()          # reading did not alter the master
    last = frames[-1]
    a = np.asarray(last).astype(float)
    core = tube_mask(last)
    fo, geo = envelope_features(core)
    sw = geo["sw"]
    # palette: background away from glow and text (outer 8 % border), the tube core, the glow ring, the two text colours
    h, w = a.shape[:2]
    border = np.zeros((h, w), bool); bw = int(0.08 * w)
    border[:bw] = border[-bw:] = True; border[:, :bw] = border[:, -bw:] = True
    grown = ndimage.binary_dilation(core, iterations=int(sw * 2))
    v0 = a.max(axis=2)
    halo = grown & ~core & (v0 > 60)                              # the visible glow around the tube
    mid = np.zeros((h, w), bool); mid[int(0.2 * h):int(0.8 * h), int(0.15 * w):int(0.85 * w)] = True
    v = a.max(axis=2)
    bg_mid = mid & ~grown & (v < 60)
    text = np.zeros((h, w), bool); text[int(0.45 * h):int(0.75 * h)] = True
    ivory = text & (v > 200) & ((a.max(axis=2) - a.min(axis=2)) < 40)
    med = lambda m: [int(x) for x in np.median(a[m], axis=0)]
    pal = {"background_border": med(border), "background_centre": med(bg_mid), "tube_core": med(core), "glow_ring": med(halo), "light_text": med(ivory)}
    rec["palette"] = {k: {"rgb_median": c, "hex": "#%02X%02X%02X" % tuple(c), "lch": [round(x, 1) for x in lch(c)]} for k, c in pal.items()}
    rec["palette"]["reference"] = {n: {"hex": hx, "lch": [round(x, 1) for x in lch(eb.hex_rgb(hx))]} for n, hx in
                                   (("forest_charcoal", "#141C18"), ("protocol_orange", "#F7931A"), ("warm_ivory", "#F6F3EB"))}
    rec["palette"]["delta_e76"] = {"background_centre_vs_charcoal": round(de76(pal["background_centre"], eb.hex_rgb("#141C18")), 1),
                                   "background_border_vs_charcoal": round(de76(pal["background_border"], eb.hex_rgb("#141C18")), 1),
                                   "tube_core_vs_orange": round(de76(pal["tube_core"], eb.hex_rgb("#F7931A")), 1),
                                   "glow_ring_vs_orange": round(de76(pal["glow_ring"], eb.hex_rgb("#F7931A")), 1),
                                   "light_text_vs_ivory": round(de76(pal["light_text"], eb.hex_rgb("#F6F3EB")), 1)}
    L3 = lab(a)
    chroma, hue = np.hypot(L3[..., 1], L3[..., 2]), np.degrees(np.arctan2(L3[..., 2], L3[..., 1])) % 360
    banned = (chroma > 12) & (hue >= 200) & (hue < 330)          # CIELAB hue band of cyan, blue and purple (CONSTITUTION §4)
    rec["palette"]["cyan_blue_purple_pixels"] = {"count": int(banned.sum()), "share": round(float(banned.mean()), 5), "rule": "chroma > 12, hue 200-330°"}
    # geometry against GPT V2
    s = GPT_SVG.read_text()
    gd, gsw = re.search(r' d="([^"]+)"', s).group(1), float(re.search(r'stroke-width="([\d.]+)"', s).group(1))
    gpts = np.array(eb.sample(gd, 4000))
    fg = features(gpts, gsw)
    ng = normalise(gpts)
    mo, mg = outro_mask_normalised(core, geo), stroke_mask(ng, fo["stroke_over_width"])
    iou = float((mo & mg).sum() / (mo | mg).sum())
    cx = np.clip((1000 * 0.05 + ng[:, 0] * 900).round().astype(int), 0, 999)
    cy = np.clip((500 - ng[:, 1] * 900).round().astype(int), 0, 999)
    inside = float(mo[cy, cx].mean())
    rec["geometry"] = {"outro_final_frame": fo, "gpt_v2": fg, "iou_tube_vs_gpt_at_outro_stroke": round(iou, 3),
                       "gpt_centreline_inside_outro_tube": round(inside, 3), "outro_stroke_px": round(sw, 1), "outro_centreline_width_px": round(geo["W"], 1),
                       "method": "final frame (106): the tube = bright saturated orange pixels above the wordmark, largest component, holes filled. "
                                 "Its centre line is read from the tube's top and bottom envelopes half a stroke inside, which is exact wherever "
                                 "the line is level (every extremum and the flat ends); stroke = the tube's height on the flat ends; centre-line "
                                 "ends half a stroke inside the round caps. GPT V2: its path sampled (4000 points). Both normalised to ends 0..1 and "
                                 "the flat baseline. IoU: the outro's tube against GPT's path stroked at the outro's own stroke-to-width ratio. "
                                 "Containment: share of GPT's centre-line samples that fall inside the outro's tube."}
    # palette verdicts: token match = CIE76 colour difference <= 5 from the locked token (stated tolerance)
    de = rec["palette"]["delta_e76"]
    rec["palette"]["verdict"] = {
        "tolerance": "token match: delta E76 <= 5",
        "orange_on_forest_charcoal": "FAIL" if max(de["tube_core_vs_orange"], de["background_centre_vs_charcoal"]) > 5 else "PASS",
        "ivory_type": "PASS" if de["light_text_vs_ivory"] <= 5 else "FAIL",
        "no_cyan_blue_purple": "PASS" if rec["palette"]["cyan_blue_purple_pixels"]["share"] < 0.001 else "FAIL"}
    # overlay preview: GPT V2's centre line on the final frame, normalised to the outro's ends and baseline
    x0, x1 = int(geo["xL"] - geo["sw"] * 3), int(geo["xL"] + geo["W"] + geo["sw"] * 3)
    ys_ = np.where(core.any(axis=1))[0]
    y0 = int(ys_.min() - geo["sw"] * 2)
    y1 = int(max(ys_.max(), geo["base"] + fg["trough"] * geo["W"] + geo["sw"] / 2) + geo["sw"] * 0.1)   # just below the deeper trough
    ov = last.copy(); od = ImageDraw.Draw(ov)
    for x, y in ng[::2]:
        px, py = geo["xL"] + x * geo["W"], geo["base"] - y * geo["W"]
        od.ellipse((px - 2.5, py - 2.5, px + 2.5, py + 2.5), fill=(255, 0, 255))
    crop = ov.crop((x0, y0, x1, y1))
    pan = Image.new("RGB", (crop.width, crop.height + 64), (20, 28, 24))
    pan.paste(crop, (0, 0))
    pd = ImageDraw.Draw(pan)
    g = rec["geometry"]
    pd.text((12, crop.height + 8), f"MOTION 02 · final frame (106) with GPT V2's canonical centre line (magenta), same ends and baseline · IoU {g['iou_tube_vs_gpt_at_outro_stroke']}"
            f" · {g['gpt_centreline_inside_outro_tube'] * 100:.1f} % of the line inside the tube", fill=(246, 243, 235), font=ImageFont.truetype(F_R, 15))
    pd.text((12, crop.height + 34), f"peak {fo['peak']} vs {fg['peak']} · trough {fo['trough']} vs {fg['trough']} · humps {fo['left_hump']} vs {fg['left_hump']}"
            f" · stroke/width {fo['stroke_over_width']} vs {fg['stroke_over_width']} (outro vs GPT V2, fractions of the centre-line width)",
            fill=(164, 184, 173), font=ImageFont.truetype(F_R, 14))
    pan.save(BRAND / "previews" / "MOTION_02_outro_waveform_vs_gpt_v2.jpg", "JPEG", quality=82, optimize=True)
    if args.debug:
        ov = np.asarray(last).copy()
        ov[core] = (ov[core] * 0.3 + np.array([0, 255, 255]) * 0.7).astype(np.uint8)
        Image.fromarray(ov).save(Path(args.debug) / "motion_core_overlay.png")
        Image.fromarray(((mo.astype(np.uint8) * 2 + mg.astype(np.uint8)) * 80).astype(np.uint8)).save(Path(args.debug) / "motion_iou.png")
        sh = last.copy(); dd = ImageDraw.Draw(sh)
        for x, y in ng:
            px, py = geo["xL"] + x * geo["W"], geo["base"] - y * geo["W"]
            dd.ellipse((px - 2, py - 2, px + 2, py + 2), fill=(255, 0, 255))
        sh.save(Path(args.debug) / "motion_gpt_on_frame.png")
    (MP4.parent / "METADATA.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False) + "\n")
    # contact sheet
    tw, th, gap, top, lab_h = 300, 533, 12, 74, 30
    sheet = Image.new("RGB", (5 * tw + 6 * gap, top + th + lab_h + gap), (20, 28, 24))
    d = ImageDraw.Draw(sheet)
    d.text((gap, 12), "MOTION 01 · Protocol Pulse cinematic branded outro (vertical) · owner-supplied master · archived, not integrated",
           fill=(246, 243, 235), font=ImageFont.truetype(F_B, 17))
    d.text((gap, 40), f"sha256 {sha[:16]}… · {len(data):,} bytes · 1440 × 2560 · 24 fps · {rec['streams'][0].get('nb_frames')} frames · frames shown "
           f"{', '.join(str(n) for n in FRAMES)}", fill=(164, 184, 173), font=ImageFont.truetype(F_R, 14))
    for i, (n, fr) in enumerate(zip(FRAMES, frames)):
        x = gap + i * (tw + gap)
        sheet.paste(fr.resize((tw, th), Image.LANCZOS), (x, top))
        d.text((x, top + th + 6), f"frame {n} · {n / 24:.2f} s", fill=(164, 184, 173), font=ImageFont.truetype(F_R, 14))
    out = BRAND / "previews" / "MOTION_01_outro_frames.jpg"
    sheet.save(out, "JPEG", quality=82, optimize=True)
    print(json.dumps({k: rec[k] for k in ("sha256_matches_owner_record", "bytes_match_owner_record", "loudness", "palette", "geometry")}, indent=1))
    print("wrote", out.relative_to(BRAND), sheet.size, out.stat().st_size)


if __name__ == "__main__":
    main()
