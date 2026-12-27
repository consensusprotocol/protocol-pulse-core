#!/usr/bin/env python3
"""
compare_candidates.py — the three-way heartbeat comparison (owner decision, 2026-11-25). Renders comparison sheets only;
it regenerates nothing in either kit and changes no production file.

Inputs (all read-only)
  1 ORIGINAL  production: static/img/brand/pp_pulse_line_500.png (the live nav "pulse ribbon", 500 px raster),
              static/favicon.ico (16/32/48), and the earlier badge logos static/images/protocol-pulse-logo-transparent.png and
              static/img/logo_protocol_pulse.png. The live site has no inline SVG heartbeat (base.html loads the PNG).
  2 THIS KIT  brand/master/heartbeat.svg (+ v1 lockups, favicon, avatar and banner exports in brand/export/)
  3 GPT V2    brand/candidates/gpt_v2/ (byte-identical copy of the staged kit; its own SVGs and PNGs, nothing re-rendered)
Writes      brand/previews/COMPARE_01_heartbeat_3way.jpg, COMPARE_02_wordmarks.jpg, COMPARE_03_banners.jpg (2000 px wide)
            brand/COMPARE_metrics.json: the measured proportions quoted in COMPARISON_RECOMMENDATION.md
Usage       python3 compare_candidates.py
"""
import io
import json
import re
import sys
from pathlib import Path

import cairosvg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from skimage.morphology import skeletonize

import export_brand as eb

BRAND = eb.BRAND
PREV = BRAND / "previews"
GPT = BRAND / "candidates" / "gpt_v2"
PROD = Path("/home/ultron/protocol_pulse/static")
W_SHEET = 2000
K, I, O = eb.hex_rgb("#141C18"), eb.hex_rgb("#F6F3EB"), "#F7931A"
LIGHT_MINE, LIGHT_GPT = eb.TOK["light"]["mark"], "#A95808"
F_B, F_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
NAMES = {"orig": "1  ORIGINAL (production ribbon, raster)", "mine": "2  THIS KIT (prototype path, v1)", "gpt": "3  GPT V2 (optical reconstruction)"}


def font(size, bold=False):
    return ImageFont.truetype(F_B if bold else F_R, size)


def svg_png(text, width=None, height=None):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=text.encode(), output_width=width, output_height=height))).convert("RGBA")


def gpt_path():
    s = (GPT / "master" / "heartbeat-orange.svg").read_text()
    return re.search(r' d="([^"]+)"', s).group(1), float(re.search(r'stroke-width="([\d.]+)"', s).group(1))


G_D, G_SW = gpt_path()


def flat_mark(which, color, W, H, pad=0.06, sw=None):
    """A candidate mark, flat colour, fitted into W x H. 'orig' uses the production ribbon's own silhouette (alpha)."""
    if which == "orig":
        rib = Image.open(PROD / "img/brand/pp_pulse_line_500.png").convert("RGBA")
        a = np.asarray(rib)[..., 3]
        ys, xs = np.where(a > 127)
        crop = rib.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        sil = Image.new("RGBA", crop.size, eb.hex_rgb(color) + (0,))
        sil.putalpha(crop.getchannel("A"))
        sc = min(W * (1 - 2 * pad) / crop.width, H * (1 - 2 * pad) / crop.height)
        sil = sil.resize((max(1, round(crop.width * sc)), max(1, round(crop.height * sc))), Image.LANCZOS)
        out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        out.alpha_composite(sil, ((W - sil.width) // 2, (H - sil.height) // 2))
        return out
    d, sw0 = (eb.HB_D, eb.HB_SW) if which == "mine" else (G_D, G_SW)
    sw = sw or sw0
    s, tx, ty = eb.fit(d, sw, (W * pad, H * pad, W * (1 - 2 * pad), H * (1 - 2 * pad)))
    return eb.png(eb.svg_doc(W, H, eb.mark(color, s, tx, ty, d=d, sw=sw)))


def ribbon_as_is(W, H, pad=0.06):
    rib = Image.open(PROD / "img/brand/pp_pulse_line_500.png").convert("RGBA")
    a = np.asarray(rib)[..., 3]
    ys, xs = np.where(a > 127)
    crop = rib.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    sc = min(W * (1 - 2 * pad) / crop.width, H * (1 - 2 * pad) / crop.height)
    crop = crop.resize((round(crop.width * sc), round(crop.height * sc)), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(crop, ((W - crop.width) // 2, (H - crop.height) // 2))
    return out


def on(im, rgb):
    base = Image.new("RGBA", im.size, tuple(rgb) + (255,))
    base.alpha_composite(im)
    return base.convert("RGB")


# ------------------------------------------------------------------------------------------ geometry and metrics
def centre_points(which, n=400):
    """Centre-line points in the candidate's own units, plus its stroke thickness in the same units."""
    if which == "orig":
        a = np.asarray(Image.open(PROD / "img/brand/pp_pulse_line_500.png").convert("RGBA"))[..., 3] > 127
        sk = skeletonize(a)
        ys, xs = np.nonzero(sk)
        pts = np.stack([xs, ys], 1).astype(float)
        x0 = pts[:, 0].min()
        col = a[:, int(x0 + 0.04 * (pts[:, 0].max() - x0))]
        rows = np.where(col)[0]
        return pts, float(rows.max() - rows.min() + 1)
    d, sw = (eb.HB_D, eb.HB_SW) if which == "mine" else (G_D, G_SW)
    return np.array(eb.sample(d, n)), sw


def metrics(which):
    pts, sw = centre_points(which)
    xL, xR = pts[:, 0].min(), pts[:, 0].max()
    W = xR - xL
    left = pts[pts[:, 0] < xL + 0.03 * W]
    base = float(np.median(left[:, 1]))
    bins = np.linspace(xL, xR, 201)
    up, lo, xc = [], [], []
    for i in range(200):
        m = (pts[:, 0] >= bins[i]) & (pts[:, 0] <= bins[i + 1])
        if m.any():
            up.append(pts[m, 1].min())
            lo.append(pts[m, 1].max())
            xc.append((bins[i] + bins[i + 1]) / 2)
    up, lo, xc = np.array(up), np.array(lo), np.array(xc)
    ip, it = int(up.argmin()), int(lo.argmax())
    idip = int(lo[:ip].argmax()) if ip > 0 else 0
    ilh = int(up[:max(1, idip)].argmin())
    irh = it + int(up[it:].argmin())
    rel = lambda y: (base - y) / W                       # height above the baseline as a fraction of the width
    flat_l = (xc[up < base - 0.01 * W].min() - xL) / W if (up < base - 0.01 * W).any() else 0
    flat_r = (xR - xc[up < base - 0.01 * W].max()) / W if (up < base - 0.01 * W).any() else 0
    span = (lo.max() - up.min())
    return {"centreline_width": round(float(W), 2), "stroke": round(float(sw), 2), "stroke_over_width": round(float(sw / W), 4),
            "stroke_over_span": round(float(sw / span), 4), "peak": round(float(rel(up[ip])), 3), "trough": round(float(-rel(lo[it])), 3),
            "left_hump": round(float(rel(up[ilh])), 3), "left_dip": round(float(-rel(lo[idip])), 3), "right_hump": round(float(rel(up[irh])), 3),
            "peak_x": round(float((xc[ip] - xL) / W), 3), "trough_x": round(float((xc[it] - xL) / W), 3),
            "flat_left": round(float(flat_l), 3), "flat_right": round(float(flat_r), 3),
            "span_over_width": round(float(span / W), 3), "stroked_aspect": round(float((W + sw) / (span + sw)), 3)}


# ------------------------------------------------------------------------------------------ sheet helpers
class Sheet:
    def __init__(self, title, note=None):
        self.blocks = [("title", title, note)]

    def add(self, im, label=None):
        self.blocks.append(("img", im.convert("RGB"), label))

    def render(self):
        pad = 28
        parts = []
        for kind, a, b in self.blocks:
            if kind == "title":
                h = 64 + (36 if b else 0)
                im = Image.new("RGB", (W_SHEET, h), K)
                d = ImageDraw.Draw(im)
                d.text((pad, 18), a, fill=I, font=font(32, True))
                if b:
                    d.text((pad, 64), b, fill=eb.hex_rgb("#A4B8AD"), font=font(19))
                parts.append(im)
            else:
                im = a if a.width <= W_SHEET - 2 * pad else a.resize((W_SHEET - 2 * pad, round(a.height * (W_SHEET - 2 * pad) / a.width)), Image.LANCZOS)
                lab_h = 40 if b else 0
                blk = Image.new("RGB", (W_SHEET, im.height + lab_h + 18), K)
                if b:
                    ImageDraw.Draw(blk).text((pad, 8), b, fill=eb.hex_rgb("#A4B8AD"), font=font(21, True))
                blk.paste(im, (pad, lab_h))
                parts.append(blk)
        H = sum(p.height for p in parts)
        out = Image.new("RGB", (W_SHEET, H), K)
        y = 0
        for p in parts:
            out.paste(p, (0, y))
            y += p.height
        return out


def row(cells, cell_w, cell_h, labels=None, bg=K, gap=16, label_h=34, label_rgb=None, frame=None):
    n = len(cells)
    W = n * cell_w + (n - 1) * gap
    im = Image.new("RGB", (W, cell_h + (label_h if labels else 0)), bg)
    d = ImageDraw.Draw(im)
    for i, c in enumerate(cells):
        x = i * (cell_w + gap)
        if labels:
            d.text((x, 4), labels[i], fill=label_rgb or eb.hex_rgb("#A4B8AD"), font=font(19, True))
        c = c.convert("RGB")
        if c.size != (cell_w, cell_h):
            c = c.resize((cell_w, cell_h), Image.LANCZOS)
        im.paste(c, (x, label_h if labels else 0))
        if frame:
            y0 = label_h if labels else 0
            d.rectangle([x, y0, x + cell_w - 1, y0 + cell_h - 1], outline=frame, width=2)
    return im


# ------------------------------------------------------------------------------------------ sheet 1
def sheet1(M):
    S = Sheet("COMPARE 1 · The heartbeat, three candidates",
              "1 the production ribbon (raster, read-only) · 2 this kit's prototype path (eye-drawn, v1) · 3 GPT's optical reconstruction (v2). Flat orange unless marked.")
    cw, ch = 640, 300
    # A. as delivered, dark and light
    dark = [on(ribbon_as_is(cw, ch), K), on(flat_mark("mine", O, cw, ch), K), on(flat_mark("gpt", O, cw, ch), K)]
    light = [on(ribbon_as_is(cw, ch), I), on(flat_mark("mine", LIGHT_MINE, cw, ch), I), on(flat_mark("gpt", LIGHT_GPT, cw, ch), I)]
    S.add(row(dark, cw, ch, [NAMES["orig"] + ", as served", NAMES["mine"], NAMES["gpt"]]), "A · As each candidate looks today, on Forest Charcoal")
    S.add(row(light, cw, ch, ["original on Warm Ivory", f"this kit, orange-600 {LIGHT_MINE}", f"GPT, orange_on_light {LIGHT_GPT}"]), "A · … and on Warm Ivory")
    others = []
    for f in ("img/brand/favicon_512.png", "images/protocol-pulse-logo-transparent.png", "img/logo_protocol_pulse.png"):
        im = Image.open(PROD / f).convert("RGBA")
        im.thumbnail((300, 300), Image.LANCZOS)
        c = Image.new("RGBA", (640, 320), K + (255,))
        c.alpha_composite(im, ((640 - im.width) // 2, (320 - im.height) // 2))
        others.append(c)
    S.add(row(others, 640, 320, ["static/img/brand/favicon_512.png (the ribbon)", "static/images/protocol-pulse-logo-transparent.png", "static/img/logo_protocol_pulse.png"]),
          "A · Other production marks (read-only): the ribbon as served at 512 px, and the earlier badge logos with a different ECG line")
    # B. centre lines normalised to one width, baselines aligned
    Wn, Hn, yb = 1000, 840, 520
    x0 = (W_SHEET - 56 - Wn) // 2
    ov = Image.new("RGB", (W_SHEET - 56, Hn), K)
    d = ImageDraw.Draw(ov)
    d.line([(x0 - 40, yb), (x0 + Wn + 40, yb)], fill=(60, 70, 64), width=1)
    cols = {"orig": (227, 27, 27), "mine": eb.hex_rgb(O), "gpt": eb.hex_rgb("#67D8A0")}
    for which in ("orig", "mine", "gpt"):
        pts, sw = centre_points(which, 1400)
        xL, xR = pts[:, 0].min(), pts[:, 0].max()
        base = float(np.median(pts[pts[:, 0] < xL + 0.03 * (xR - xL)][:, 1]))
        sc = Wn / (xR - xL)
        P = [(x0 + (x - xL) * sc, yb + (y - base) * sc) for x, y in pts]
        if which == "orig":
            for px, py in P:
                d.ellipse([px - 2.4, py - 2.4, px + 2.4, py + 2.4], fill=cols[which])
        else:
            d.line(P, fill=cols[which], width=5, joint="curve")
    for i, (which, txt) in enumerate((("orig", "original (skeleton of the raster ribbon)"), ("mine", "this kit (v1 path)"), ("gpt", "GPT v2 path"))):
        d.rectangle([40 + i * 560, 18, 70 + i * 560, 30], fill=cols[which])
        d.text((80 + i * 560, 12), txt, fill=I, font=font(20))
    d.text((40, Hn - 40), "All three scaled to the same centre-line width; flat baselines aligned. Up is up.", fill=eb.hex_rgb("#A4B8AD"), font=font(18))
    S.add(ov, "B · Centre lines, normalised to the same width")
    # C. stroke weight at the same width (flat orange, same box)
    wcells = [on(flat_mark(w, O, 620, 280, pad=0.07), K) for w in ("orig", "mine", "gpt")]
    S.add(row(wcells, 620, 280, [f"original: stroke/width {M['orig']['stroke_over_width']}", f"this kit: {M['mine']['stroke_over_width']}", f"GPT: {M['gpt']['stroke_over_width']}"]),
          "C · Stroke weight at the same width (the original recoloured flat from its own silhouette)")
    # D. favicons at actual size and 8x, light and dark tab
    fav = {"orig": [], "mine": [], "gpt": []}
    ico = Image.open(PROD / "favicon.ico")
    for n in (16, 32, 48):
        ico.size = (n, n)
        fav["orig"].append(ico.convert("RGBA"))
        fav["mine"].append(Image.open(BRAND / f"export/favicon/favicon-{n}.png").convert("RGBA"))
        fav["gpt"].append(Image.open(GPT / f"web/favicon-{n}.png").convert("RGBA"))
    cells = []
    for which in ("orig", "mine", "gpt"):
        c = Image.new("RGB", (640, 420), (60, 60, 60))
        dd = ImageDraw.Draw(c)
        for j, (tab, lab) in enumerate((((241, 243, 244), "light tab"), ((53, 54, 58), "dark tab"))):
            y0 = j * 210
            dd.rectangle([0, y0, 639, y0 + 205], fill=tab)
            x = 12
            for im in fav[which]:
                n = im.width
                z = 8 if n == 16 else 4 if n == 32 else 3
                big = Image.new("RGBA", im.size, tab + (255,))
                big.alpha_composite(im)
                big = big.resize((n * z, n * z), Image.NEAREST)
                c.paste(big.convert("RGB"), (x, y0 + 14))
                x += n * z + 22
            xx = 12
            for im in fav[which]:
                b1 = Image.new("RGBA", im.size, tab + (255,))
                b1.alpha_composite(im)
                c.paste(b1.convert("RGB"), (xx, y0 + 172))
                xx += im.width + 18
            dd.text((xx + 14, y0 + 176), f"actual pixels (16 / 32 / 48), {lab}", fill=(90, 90, 90) if j == 0 else (190, 190, 190), font=font(16))
        cells.append(c)
    S.add(row(cells, 640, 420, ["original favicon.ico (16 / 32 / 48)", "this kit favicon (16 compact; 32 and 48 at stroke 4.6)", "GPT favicon-16/32/48.png"]),
          "D · Favicons: magnified (16 px at 8x, 32 at 4x, 48 at 3x) and at actual size")
    # E. avatars, circular crop
    av = {}
    base_o = Image.new("RGBA", (400, 400), K + (255,))
    base_o.alpha_composite(flat_mark("orig", O, 400, 400, pad=0.17))
    av["orig"] = base_o
    av["mine"] = Image.open(BRAND / "export/avatar/avatar-400.png").convert("RGBA")
    av["gpt"] = Image.open(GPT / "avatars/avatar-flat-400.png").convert("RGBA")
    cells = []
    for which in ("orig", "mine", "gpt"):
        c = Image.new("RGB", (640, 430), (255, 255, 255))
        mask = Image.new("L", (400, 400), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 399, 399], fill=255)
        c.paste(av[which].convert("RGB"), (10, 15), mask)
        x = 430
        for n in (98, 48):
            sm = av[which].convert("RGB").resize((n, n), Image.LANCZOS)
            mk = mask.resize((n, n), Image.LANCZOS)
            c.paste(sm, (x, 60), mk)
            ImageDraw.Draw(c).text((x, 60 + n + 6), f"{n} px", fill=(80, 80, 80), font=font(15))
            x += n + 30
        cells.append(c)
    S.add(row(cells, 640, 430, ["original (constructed: no production avatar)", "this kit: avatar-400.png", "GPT: avatar-flat-400.png"], bg=(255, 255, 255), label_rgb=(70, 70, 70)),
          "E · Social avatar: circular crop at 400 px, then 98 and 48 px")
    # F. wordmark compatibility: each mark beside the sans (GPT Inter Display) and the serif (this kit Fraunces) wordmark
    for surf, bg in (("dark", K), ("light", I)):
        cells, labels = [], []
        for wm_name, wm_file in (("sans", GPT / f"master/wordmark-{surf}-surface.svg"), ("serif", BRAND / f"master/wordmark-{surf}-surface.svg")):
            wm = svg_png(wm_file.read_text(), width=1600)
            a = np.asarray(wm)[..., 3]
            ys, xs = np.where(a > 20)
            wm = wm.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
            wm = wm.resize((round(wm.width * 70 / wm.height), 70), Image.LANCZOS)
            for which in ("orig", "mine", "gpt"):
                col = O if surf == "dark" else (LIGHT_GPT if wm_name == "sans" else LIGHT_MINE)
                mh = 112
                mk = flat_mark(which, col, 300, mh, pad=0.02)
                a2 = np.asarray(mk)[..., 3]
                ys2, xs2 = np.where(a2 > 20)
                mk = mk.crop((xs2.min(), ys2.min(), xs2.max() + 1, ys2.max() + 1))
                mk = mk.resize((round(mk.width * 96 / mk.height), 96), Image.LANCZOS)
                c = Image.new("RGBA", (640, 170), bg + (255,))
                tot = mk.width + 26 + wm.width
                sc = min(1.0, 600 / tot)
                mk2 = mk.resize((round(mk.width * sc), round(mk.height * sc)), Image.LANCZOS)
                wm2 = wm.resize((round(wm.width * sc), round(wm.height * sc)), Image.LANCZOS)
                x = (640 - (mk2.width + round(26 * sc) + wm2.width)) // 2
                c.alpha_composite(mk2, (x, (170 - mk2.height) // 2))
                c.alpha_composite(wm2, (x + mk2.width + round(26 * sc), (170 - wm2.height) // 2))
                cells.append(c)
                labels.append(f"{ {'orig': 'original', 'mine': 'this kit', 'gpt': 'GPT'}[which]} mark + {'sans (GPT Inter Display)' if wm_name == 'sans' else 'serif (this kit Fraunces)'}")
        S.add(row(cells[:3], 640, 170, labels[:3], bg=bg, label_rgb=(164, 184, 173) if surf == "dark" else (63, 80, 71)), f"F · Wordmark compatibility on {'Forest Charcoal' if surf == 'dark' else 'Warm Ivory'}: sans")
        S.add(row(cells[3:], 640, 170, labels[3:], bg=bg, label_rgb=(164, 184, 173) if surf == "dark" else (63, 80, 71)), f"F · … and serif ({surf})")
    return S.render()


# ------------------------------------------------------------------------------------------ sheet 2
def sheet2():
    S = Sheet("COMPARE 2 · Corporate wordmark: this kit (Fraunces serif) against GPT V2 (Inter Display sans)",
              "Each kit's own lockup files, unchanged. The owner prefers a sans corporate wordmark; Fraunces stays the editorial display face.")
    for surf, bg in (("dark", K), ("light", I)):
        for stacked in (False, True):
            mine_f = BRAND / f"master/{'lockup-stacked' if stacked else 'lockup'}-{surf}-surface.svg"
            gpt_f = GPT / f"master/lockup-{'stacked' if stacked else 'horizontal'}-{surf}-surface.svg"
            cells = []
            for f in (mine_f, gpt_f):
                im = svg_png(f.read_text(), width=1400)
                a = np.asarray(im)[..., 3]
                ys, xs = np.where(a > 10)
                im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
                box_w, box_h = 940, (300 if stacked else 200)
                sc = min((box_w - 80) / im.width, (box_h - 50) / im.height)
                im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
                c = Image.new("RGBA", (box_w, box_h), bg + (255,))
                c.alpha_composite(im, ((box_w - im.width) // 2, (box_h - im.height) // 2))
                cells.append(c)
            S.add(row(cells, 940, 300 if stacked else 200, [f"this kit: {mine_f.name}", f"GPT: {gpt_f.name}"], bg=bg,
                      label_rgb=(164, 184, 173) if surf == "dark" else (63, 80, 71)), f"{'Stacked' if stacked else 'Horizontal'} lockup, {'Forest Charcoal' if surf == 'dark' else 'Warm Ivory'}")
    # nav size
    for surf, bg in (("dark", K), ("light", I)):
        cells = []
        for f in (BRAND / f"master/lockup-{surf}-surface.svg", GPT / f"master/lockup-horizontal-{surf}-surface.svg"):
            im = svg_png(f.read_text(), width=1400)
            a = np.asarray(im)[..., 3]
            ys, xs = np.where(a > 10)
            im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
            c = Image.new("RGBA", (940, 120), bg + (255,))
            for k_, h in enumerate((24, 48)):
                sm = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
                c.alpha_composite(sm, (30 + k_ * 380, (120 - h) // 2))
            cells.append(c)
        S.add(row(cells, 940, 120, ["this kit at 24 and 48 px tall", "GPT at 24 and 48 px tall"], bg=bg, label_rgb=(164, 184, 173) if surf == "dark" else (63, 80, 71)),
              f"Navigation sizes, actual pixels ({surf})")
    return S.render()


# ------------------------------------------------------------------------------------------ sheet 3
def sheet3():
    S = Sheet("COMPARE 3 · Banners: this kit (v1) against GPT V2 (dark and ivory)",
              "Each kit's own exports, unchanged. Dashed gold on YouTube: the stated safe area (1544 x 423 at 2560 x 1440).")
    sets = [("X header 1500 x 500", BRAND / "export/social/x-header-1500x500.png", GPT / "banners/x-header-1500x500.png", GPT / "banners/x-header-ivory-1500x500.png", None),
            ("YouTube 2560 x 1440", BRAND / "export/social/youtube-banner-2560x1440.png", GPT / "banners/youtube-banner-2560x1440.png", GPT / "banners/youtube-banner-ivory-2560x1440.png",
             ((2560 - 1544) / 2, (1440 - 423) / 2, 1544, 423)),
            ("Open Graph 1200 x 630", BRAND / "export/og/og-default-1200x630.png", GPT / "banners/open-graph-1200x630.png", GPT / "banners/open-graph-ivory-1200x630.png", None)]
    for title, a, b, c, safe in sets:
        cells = []
        for f in (a, b, c):
            im = Image.open(f).convert("RGB")
            if safe:
                d = ImageDraw.Draw(im)
                eb.dashed_rect(d, (safe[0], safe[1], safe[0] + safe[2], safe[1] + safe[3]), eb.hex_rgb(eb.GOLD), dash=24, width=5)
            cells.append(im)
        cw = 640
        ch = round(cells[0].height * cw / cells[0].width)
        S.add(row(cells, cw, ch, ["this kit (v1)", "GPT V2, dark", "GPT V2, ivory"], frame=(74, 84, 78)), title)
    return S.render()


def main():
    M = {w: metrics(w) for w in ("orig", "mine", "gpt")}
    (BRAND / "COMPARE_metrics.json").write_text(json.dumps({"method": "centre lines: the raster ribbon's skeleton (skimage), the two vector paths sampled; heights relative to the flat baseline as a fraction of the centre-line width",
                                                          "candidates": M}, indent=1) + "\n")
    for name, fn in (("COMPARE_01_heartbeat_3way.jpg", lambda: sheet1(M)), ("COMPARE_02_wordmarks.jpg", sheet2), ("COMPARE_03_banners.jpg", sheet3)):
        im = fn()
        im.save(PREV / name, "JPEG", quality=86, optimize=True)
        print(f"wrote previews/{name} {im.size} {(PREV / name).stat().st_size:,} bytes")
    print(json.dumps(M, indent=1))


if __name__ == "__main__":
    main()
