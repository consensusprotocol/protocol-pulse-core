#!/usr/bin/env python3
"""
identity_checks.py — read-only checks behind brand/FINAL_ASSET_MANIFEST.md (locked identity, owner decision 2026-11-25).

Nothing is regenerated or modified. It reads this kit's tokens (brand/tokens.json) and GPT V2's kit as copied
(brand/candidates/gpt_v2/), and writes brand/IDENTITY_CHECKS.json:
1. site_pairs: the three locked oranges (#F7931A, #C17003, #995802) and their button/focus pairings on every site surface.
2. banners, for each V2 banner and brand-card SVG:
   - no horizontal-rule element;
   - none of the V1 line colours named in GPT's script;
   - its PNG equals a fresh render of its SVG.
3. banner_marks: the orange elements' contrast against the pixels actually behind them. Each banner is rendered with
   cairosvg, with and without its 16 % radial tint. Ivory banners are tested in the delivered #A95808 and the locked #C17003.
4. tint_limit: the largest tint opacity at which #C17003 keeps 3:1 on each ivory banner.
5. favicon: the optical variants as GPT's script defines them (stroke values parsed, not typed), and the stroke-to-width
   ratio measured in its PNGs.
6. tabs: #F7931A on typical browser-tab colours (information only: favicons are browser UI, outside WCAG 1.4.11).
Usage: python3 identity_checks.py
"""
import io
import json
import re
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image
from skimage.morphology import skeletonize

BRAND = Path(__file__).resolve().parent.parent
GPT = BRAND / "candidates" / "gpt_v2"
TOK = json.loads((BRAND / "tokens.json").read_text())
GPT_SCRIPT = (GPT / "export_brand.py").read_text()
CANON, LIGHT_MARK, LIGHT_TEXT, GPT_LIGHT = "#F7931A", "#C17003", "#995802", "#A95808"


def lum(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]


def rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def ratio(a, b):
    la, lb = lum(np.array([rgb(a)]))[0], lum(np.array([rgb(b)]))[0]
    return round(float((max(la, lb) + 0.05) / (min(la, lb) + 0.05)), 2)


def render(svg, w, h):
    return np.asarray(Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(), output_width=w, output_height=h))).convert("RGB")).astype(float)


def site_pairs():
    out = []
    for theme in ("dark", "light"):
        t = TOK[theme]
        surf = {k: t[k] for k in ("bg", "surface", "surface-2")}
        rows = [("accent", "orange text: links, kickers, any size", 4.5), ("mark", "heartbeat, rules, logotype accent", 3.0),
                ("focus", "focus ring", 3.0)]
        for tok, role, need in rows:
            for s, h in surf.items():
                r = ratio(t[tok], h)
                out.append({"theme": theme, "token": tok, "colour": t[tok], "role": role, "surface": f"{s} {h}", "ratio": r, "need": need, "pass": r >= need})
        for fill in ("button", "button-hover"):
            r = ratio(t["on-accent"], t[fill])
            out.append({"theme": theme, "token": f"on-accent on {fill}", "colour": t["on-accent"], "role": "button label", "surface": f"{fill} {t[fill]}",
                        "ratio": r, "need": 4.5, "pass": r >= 4.5})
    for s in ("bg", "surface", "surface-2"):   # why the canonical orange is never a mark or text on light surfaces
        h = TOK["light"][s]
        out.append({"theme": "light", "token": "(not permitted)", "colour": CANON, "role": "canonical orange as mark on light", "surface": f"{s} {h}",
                    "ratio": ratio(CANON, h), "need": 3.0, "pass": ratio(CANON, h) >= 3.0})
    return out


def banner_checks():
    line_cols = list(re.search(r"line='(#\w{6})' if light else '(#\w{6})'", GPT_SCRIPT).groups())
    out = []
    for svg in sorted((GPT / "banners").glob("*.svg")) + sorted((GPT / "templates").glob("*.svg")):
        s = svg.read_text()
        thin = [t for t in re.findall(r"<rect\b[^>]*>", s) if (m := re.search(r'height="([\d.]+)"', t)) and float(m.group(1)) <= 6]
        hpath = [d for d in re.findall(r' d="([^"]+)"', s) if re.fullmatch(r"\s*M\s*[-\d.]+[ ,]+[-\d.]+\s*[Hh]\s*[-\d.]+\s*", d)]
        im = np.asarray(Image.open(svg.with_suffix(".png")).convert("RGB")).astype(float)
        d = np.abs(im - render(s, im.shape[1], im.shape[0]))
        out.append({"file": svg.relative_to(GPT).as_posix(), "line_elements": len(re.findall(r"<line\b", s)), "thin_rects": len(thin),
                    "horizontal_only_paths": len(hpath), "v1_line_colours_present": [c for c in line_cols if c.lower() in s.lower()],
                    "png_vs_render_mean_abs": round(float(d.mean()), 3), "png_vs_render_pixels_over_8": int((d.max(axis=2) > 8).sum())})
    return {"v1_line_colours_in_gpt_script": line_cols, "files": out}


def mark_pixels_contrast(s, src, colours, w, h):
    bg = render(s.replace(f'stroke="{src}"', 'stroke="none"').replace(f'fill="{src}"', 'fill="none"'), w, h)
    probe = render(s.replace(f'stroke="{src}"', 'stroke="#FF00FF"').replace(f'fill="{src}"', 'fill="#FF00FF"'), w, h)
    core = np.abs(probe - np.array([255, 0, 255])).sum(axis=2) < 6          # pixels fully covered by the orange elements
    lb = lum(bg[core])
    res = {"pixels": int(core.sum())}
    for c in colours:
        lc = float(lum(np.array([rgb(c)]))[0])
        r = (np.maximum(lc, lb) + 0.05) / (np.minimum(lc, lb) + 0.05)
        res[c] = {"min": round(float(r.min()), 2), "median": round(float(np.median(r)), 2)}
    return res


def banner_marks():
    out, limits = [], {}
    for svg in sorted((GPT / "banners").glob("*.svg")):
        s0 = svg.read_text()
        light = "ivory" in svg.name
        src = GPT_LIGHT if light else CANON
        w, h = (int(x) for x in re.search(r'viewBox="0 0 (\d+) (\d+)"', s0).groups())
        cols = (GPT_LIGHT, LIGHT_MARK) if light else (CANON,)
        notint = re.sub(r'<ellipse[^>]*fill="url\(#sun\)"/>', "", s0)
        assert notint != s0, svg.name
        out.append({"file": svg.name, "surface": "ivory" if light else "charcoal", "with_tint": mark_pixels_contrast(s0, src, cols, w, h),
                    "without_tint": mark_pixels_contrast(notint, src, cols, w, h)})
        if light:
            lo, hi = 0.0, 0.16
            for _ in range(10):
                mid = (lo + hi) / 2
                ok = mark_pixels_contrast(s0.replace('stop-opacity=".16"', f'stop-opacity="{mid:.4f}"'), src, (LIGHT_MARK,), w, h)[LIGHT_MARK]["min"] >= 3.0
                lo, hi = (mid, hi) if ok else (lo, mid)
            limits[svg.name] = round(lo, 3)
    return out, limits


def favicon():
    sw = float(re.search(r"\bSW=(\d+)", GPT_SCRIPT).group(1))
    gate, small = re.search(r"SW if n>(\d+) else (\d+)", GPT_SCRIPT).groups()
    compact = float(re.search(r'stroke-width="\{n\*(\.\d+)\}"', GPT_SCRIPT).group(1))
    measured = {}
    for n in (16, 32, 48, 64, 128, 512):
        a = np.asarray(Image.open(GPT / f"web/favicon-{n}.png").convert("RGBA"))[..., 3].astype(float) / 255
        xs = np.where(a > 0.5)[1]
        measured[str(n)] = round(float(a.sum() / max(int(skeletonize(a > 0.5).sum()), 1)) / (xs.max() - xs.min() + 1), 4)
    return {"canonical_stroke": sw, "reinforced_stroke": float(small), "reinforced_up_to_px": int(gate),
            "reinforcement": round(float(small) / sw, 2), "compact_px": 16, "compact_stroke_factor_of_size": compact,
            "measured_stroke_over_ink_width": measured,
            "note": "units are the mark's 456 x 332 viewBox; area / skeleton length overstates small sizes (anti-aliasing)"}


def main():
    marks, limits = banner_marks()
    out = {"site_pairs": site_pairs(), "banners": banner_checks(), "banner_marks": marks, "tint_limit_for_C17003": limits,
           "favicon": favicon(), "tabs": [{"tab": n, "hex": h, "ratio": ratio(CANON, h)} for n, h in (("white light tab", "#FFFFFF"), ("dark tab", "#202124"))]}
    (BRAND / "IDENTITY_CHECKS.json").write_text(json.dumps(out, indent=1) + "\n")
    fails = [p for p in out["site_pairs"] if not p["pass"] and p["token"] != "(not permitted)"]
    print(f"site pairs: {len(out['site_pairs'])}, failing in use: {len(fails)}")
    for b in out["banners"]["files"]:
        print(f"{b['file']:42s} rules {b['line_elements'] + b['thin_rects'] + b['horizontal_only_paths']} v1 colours {b['v1_line_colours_present']} "
              f"png=render mean {b['png_vs_render_mean_abs']} px>8 {b['png_vs_render_pixels_over_8']}")
    for m in marks:
        print(m["file"], {k: (m["with_tint"][k]["min"], m["without_tint"][k]["min"]) for k in m["with_tint"] if k != "pixels"})
    print("tint limit:", limits)
    print("favicon:", out["favicon"])


if __name__ == "__main__":
    main()
