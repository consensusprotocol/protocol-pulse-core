#!/usr/bin/env python3
"""
lower_third_record.py — read-only record of the two owner-supplied lower-third creative references (motion identity, 2026-11-25).

The PNGs in brand/motion/lower_thirds/ are only read. It writes:
- brand/motion/lower_thirds/METADATA.json, for each reference:
  - the sha256 check;
  - transparency: fully transparent share, the panel's alpha, stray alpha outside the panel;
  - the panel's box and margins;
  - text-like pixels;
  - the palette;
  - the heartbeat icon's geometry against GPT V2's canonical path (the locked identity), with the
    same functions and definitions as motion_record.py and compare_candidates.py.
- brand/previews/MOTION_03_lower_thirds.jpg: both references on Forest Charcoal with the measured boxes, and the icons
  against GPT V2's centre line.
Usage: python3 lower_third_record.py
"""
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

import export_brand as eb
import motion_record as mr

BRAND = eb.BRAND
LT = BRAND / "motion" / "lower_thirds"
REFS = {"horizontal": ("pp_lower_third_reference_16x9_1672x941.png", "ab55d9a1c0d29daef19fd8635f5a2c64d08b886a40acf6ed48b313ab1f3099cc", (1920, 1080)),
        "vertical": ("pp_lower_third_reference_9x16_941x1672.png", "61cf4e2ccb106315016b3c8e2e783946feee4ed8d4be78c99ea41e6317f1c7b3", (1080, 1920))}
F_B, F_R = mr.F_B, mr.F_R


def icon_mask(rgba, panel_box):
    """The heartbeat icon: orange pixels in the panel's left section, the component shaped like the waveform
    (bounding-box aspect 0.9-2.5, which excludes the section's slanted orange edge and the long divider)."""
    a = rgba.astype(float)
    r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    x0, y0, x1, y1 = panel_box
    left = np.zeros(al.shape, bool)
    left[y0:y1 + 1, x0:x0 + int(0.2 * (x1 - x0))] = True
    m = left & (al > 128) & (r > 170) & (g > 80) & (g < 200) & (b < 110) & (r - b > 110)
    lab, n = ndimage.label(m, structure=np.ones((3, 3)))
    best, area = None, 0
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        comp = lab[sl] == i
        if 0.9 <= w / max(h, 1) <= 2.5 and comp.sum() > area:
            best, area = (i, sl), int(comp.sum())
    i, sl = best
    mask = np.zeros(al.shape, bool)
    mask[sl] = lab[sl] == i
    return ndimage.binary_fill_holes(mask), sl


def record_one(key, fname, expect_sha, prod):
    p = LT / fname
    data = p.read_bytes()
    im = Image.open(p)
    rgba = np.asarray(im.convert("RGBA"))
    H, W = rgba.shape[:2]
    al = rgba[..., 3].astype(int)
    panel = al > 128
    lab, n = ndimage.label(panel)
    panel = lab == (1 + int(np.argmax(ndimage.sum(panel, lab, range(1, n + 1)))))
    ys, xs = np.where(panel)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    box = np.zeros(panel.shape, bool)
    box[y0:y1 + 1, x0:x1 + 1] = True
    outside = ~ndimage.binary_dilation(box, iterations=4)
    stray = outside & (al > 0)
    inner = ndimage.binary_erosion(panel, iterations=12)
    rgb = rgba[..., :3].astype(float)
    v, c = rgb.max(axis=2), rgb.max(axis=2) - rgb.min(axis=2)
    textlike = inner & (v > 215) & (c < 40)                                # light, unsaturated pixels inside the panel
    orange = panel & (rgb[..., 0] > 170) & (rgb[..., 2] < 110) & (rgb[..., 0] - rgb[..., 2] > 110)
    base = inner & ~ndimage.binary_dilation(orange, iterations=6) & (v < 90)
    med = lambda m: [int(x) for x in np.median(rgb[m], axis=0)]
    L3 = mr.lab(rgb)
    chroma, hue = np.hypot(L3[..., 1], L3[..., 2]), np.degrees(np.arctan2(L3[..., 2], L3[..., 1])) % 360
    banned = panel & (chroma > 12) & (hue >= 200) & (hue < 330)
    imask, sl = icon_mask(rgba, (x0, y0, x1, y1))
    fo, geo = mr.envelope_features(imask)
    gs = (BRAND / "candidates/gpt_v2/master/heartbeat-orange.svg").read_text()
    gd, gsw = re.search(r' d="([^"]+)"', gs).group(1), float(re.search(r'stroke-width="([\d.]+)"', gs).group(1))
    gpts = np.array(eb.sample(gd, 4000))
    fg = mr.features(gpts, gsw)
    ng = mr.normalise(gpts)
    mo, mgm = mr.outro_mask_normalised(imask, geo), mr.stroke_mask(ng, fo["stroke_over_width"])
    iou = float((mo & mgm).sum() / (mo | mgm).sum())
    cx = np.clip((50 + ng[:, 0] * 900).round().astype(int), 0, 999)
    cy = np.clip((500 - ng[:, 1] * 900).round().astype(int), 0, 999)
    ih, iw = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    g_aspect = round(float((gpts[:, 0].max() - gpts[:, 0].min() + gsw) / (gpts[:, 1].max() - gpts[:, 1].min() + gsw)), 3)
    v1 = eb.HB_D, eb.HB_SW
    v1p = np.array(eb.sample(v1[0], 4000))
    v1_aspect = round(float((v1p[:, 0].max() - v1p[:, 0].min() + v1[1]) / (v1p[:, 1].max() - v1p[:, 1].min() + v1[1])), 3)
    mid_y, mid_x = (y0 + y1) // 2, (x0 + x1) // 2
    ramp = lambda v: int(((v > 2) & (v < 250)).sum())        # anti-aliased edge pixels along one line through the panel
    inbox = al[y0:y1 + 1, x0:x1 + 1]
    edges = {"edge_ramp_px_row_through_middle": ramp(al[mid_y]), "edge_ramp_px_column_through_middle": ramp(al[:, mid_x]),
             "semi_transparent_share_in_panel_box": round(float(((inbox > 2) & (inbox < 250)).mean()), 4)}
    rec = {"file": f"motion/lower_thirds/{fname}", "sha256": hashlib.sha256(data).hexdigest(), "sha256_matches_owner_record":
           hashlib.sha256(data).hexdigest() == expect_sha, "bytes": len(data), "pixels": [W, H], "mode": im.mode, "frames": getattr(im, "n_frames", 1),
           "production_resolution": {"pipeline_size": list(prod), "is_production_size": [W, H] == list(prod), "scale_needed": round(prod[0] / W, 3)},
           "transparency": {"has_alpha": im.mode in ("RGBA", "LA") or "transparency" in im.info,
                            "fully_transparent_share": round(float((al == 0).mean()), 4),
                            "panel_alpha_median": int(np.median(al[panel])), "panel_alpha_min_inner": int(al[inner].min()),
                            "stray_alpha_pixels_outside_panel": int(stray.sum()), "stray_alpha_max": int(al[outside].max()), **edges},
           "panel_box_pct": {"left": round(100 * x0 / W, 1), "right": round(100 * (W - 1 - x1) / W, 1), "top": round(100 * y0 / H, 1),
                             "bottom_margin": round(100 * (H - 1 - y1) / H, 1), "height_share": round(100 * (y1 - y0 + 1) / H, 1),
                             "width_share": round(100 * (x1 - x0 + 1) / W, 1), "panel_spans_height_pct": [round(100 * y0 / H, 1), round(100 * (y1 + 1) / H, 1)]},
           "text_like_pixels_inside_panel": int(textlike.sum()),
           "palette": {"panel_base": "#%02X%02X%02X" % tuple(med(base)), "panel_base_de76_vs_charcoal": round(mr.de76(med(base), eb.hex_rgb("#141C18")), 1),
                       "panel_base_de76_vs_surface": round(mr.de76(med(base), eb.hex_rgb("#1E2621")), 1),
                       "orange_elements": "#%02X%02X%02X" % tuple(med(orange)), "orange_de76_vs_protocol_orange": round(mr.de76(med(orange), eb.hex_rgb("#F7931A")), 1),
                       "cyan_blue_purple_pixels_in_panel": int(banned.sum())},
           "icon": {"bbox_px": [iw, ih], "stroked_aspect": round(iw / ih, 3), "stroke_px": round(geo["sw"], 1),
                    "features": fo, "gpt_v2_features": fg, "gpt_v2_stroked_aspect": g_aspect, "v1_master_stroked_aspect": v1_aspect,
                    "stroke_ratio_vs_gpt_v2": round(fo["stroke_over_width"] / fg["stroke_over_width"], 2),
                    "iou_vs_gpt_v2_at_icon_stroke": round(iou, 3), "gpt_centreline_inside_icon": round(float(mo[cy, cx].mean()), 3),
                    "note": "the icon is small: its centre line is read from about " + str(iw) + " px, so features carry roughly ±" +
                            f"{1 / max(geo['W'], 1):.3f} of width per pixel"}}
    return rec, rgba, (x0, y0, x1, y1), imask, geo, ng


def main():
    out, panels = {}, {}
    for key, (fname, sha, prod) in REFS.items():
        rec, rgba, box, imask, geo, ng = record_one(key, fname, sha, prod)
        out[key] = rec
        panels[key] = (rgba, box, imask, geo, ng)
    (LT / "METADATA.json").write_text(json.dumps(out, indent=1) + "\n")
    # preview: both references on Forest Charcoal, measured boxes; the two icons enlarged with GPT V2's centre line
    K = (20, 28, 24)
    def on(rgba):
        b = Image.new("RGBA", (rgba.shape[1], rgba.shape[0]), K + (255,)); b.alpha_composite(Image.fromarray(rgba)); return b.convert("RGB")
    hz = on(panels["horizontal"][0]).resize((960, 540), Image.LANCZOS)
    vt = on(panels["vertical"][0]).resize((304, 540), Image.LANCZOS)
    sheet = Image.new("RGB", (1572, 870), K)
    d = ImageDraw.Draw(sheet)
    d.text((12, 10), "MOTION 03 · lower-third creative references (NOT production-approved overlays) · panel boxes measured · icons against GPT V2",
           fill=(246, 243, 235), font=ImageFont.truetype(F_B, 16))
    for (img, (x, y), key, sc) in ((hz, (12, 40), "horizontal", 960 / 1672), (vt, (990, 40), "vertical", 304 / 941)):
        sheet.paste(img, (x, y))
        d.rectangle((x, y, x + img.width - 1, y + img.height - 1), outline=(113, 120, 115))
        x0, y0, x1, y1 = panels[key][1]
        d.rectangle((x + x0 * sc, y + y0 * sc, x + x1 * sc, y + y1 * sc), outline=(103, 216, 160), width=2)
        b = out[key]["panel_box_pct"]
        d.text((x, y + img.height + 6), f"{key} {out[key]['pixels'][0]} × {out[key]['pixels'][1]} · panel top {b['top']} %, bottom margin {b['bottom_margin']} %,"
               f" {b['height_share']} % of height", fill=(164, 184, 173), font=ImageFont.truetype(F_R, 13))
    for j, key in enumerate(("horizontal", "vertical")):
        rgba, box, imask, geo, ng = panels[key]
        ys, xs = np.where(imask)
        pad = int(geo["sw"] * 4)
        crop = on(rgba).crop((xs.min() - pad, ys.min() - pad, xs.max() + pad, ys.max() + pad))
        zoom = 230 / crop.height
        crop = crop.resize((int(crop.width * zoom), 230), Image.LANCZOS)
        dc = ImageDraw.Draw(crop)
        for x, y in ng[::3]:
            px = (geo["xL"] + x * geo["W"] - (xs.min() - pad)) * zoom
            py = (geo["base"] - y * geo["W"] - (ys.min() - pad)) * zoom
            dc.ellipse((px - 1.5, py - 1.5, px + 1.5, py + 1.5), fill=(255, 0, 255))
        X = 12 + j * 790
        sheet.paste(crop, (X, 610))
        ic = out[key]["icon"]
        d.text((X, 846), f"{key} icon, {ic['bbox_px'][0]} px wide, GPT V2 centre line in magenta: IoU {ic['iou_vs_gpt_v2_at_icon_stroke']},"
               f" stroke {ic['stroke_ratio_vs_gpt_v2']} × canonical", fill=(164, 184, 173), font=ImageFont.truetype(F_R, 13))
    sheet.save(BRAND / "previews" / "MOTION_03_lower_thirds.jpg", "JPEG", quality=82, optimize=True)
    print(json.dumps({k: {x: out[k][x] for x in ("sha256_matches_owner_record", "pixels", "transparency", "panel_box_pct", "text_like_pixels_inside_panel", "palette")}
                      | {"icon": {x: out[k]["icon"][x] for x in out[k]["icon"] if x not in ("gpt_v2_features",)}} for k in out}, indent=1))


if __name__ == "__main__":
    main()
