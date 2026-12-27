#!/usr/bin/env python3
"""
export_brand.py — the Protocol Pulse brand kit, rendered deterministically from vector masters.

Staged for owner approval. Nothing here is uploaded, installed or published anywhere.

Geometry  brand/master/heartbeat.svg holds the heartbeat path, copied once and verbatim from the prototypes'
          #i-logo symbol (prototypes/_src/icons.svg). Every mark in the kit is derived from that one path.
Type      Fraunces, Version 1.000;[b76b70a41] (SIL Open Font License 1.1; the Sovereign Library's serif), read from
          the local font file (sha256 pinned below), instanced at wght 600 / opsz 36 / SOFT 0 / WONK 0, and converted
          to outlines. No export depends on fonts installed at render time.
Colour    The six master tokens from the owner's directive, plus functional variants derived here (same OKLCH hue,
          lightness moved until WCAG AA holds against every surface of the theme). Written to brand/tokens.json and
          brand/contrast.md.
Specs     brand/tools/platform_specs.json: platform sizes with source URL, fetch date and verbatim quote; UNVERIFIED
          where the official page could not be read.

Writes    brand/master/*.svg, master/social/*.svg   derived vector masters (committed)
          brand/tokens.json, contrast.md, kit.json   tokens, contrast table, kit record (committed)
          brand/previews/*.jpg                       compact contact sheets, <= 1600 px wide (committed)
          brand/MANIFEST.sha256                      sha256 of every file above and every export (committed)
          brand/export/**                            per-platform PNG / ICO / SVG / JPG (local, git-ignored)
          brand/export/protocol-pulse-brand-kit.zip  the archive (local; fixed timestamps, so its hash is stable)

Usage     python3 export_brand.py            render everything into brand/
          python3 export_brand.py --check    render into a temporary folder and compare every file with MANIFEST.sha256
Needs     cairosvg, Pillow, fontTools, numpy (all already installed). Nothing is downloaded.
"""
import argparse
import hashlib
import io
import json
import math
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import cairosvg
import fontTools
import numpy as np
import PIL
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from fontTools.misc.bezierTools import calcCubicParameters, solveCubic, splitCubicAtT
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = Path(__file__).resolve().parent
BRAND = HERE.parent
REPO_PROTOTYPES = BRAND.parent / "prototypes" / "_src"
SPECS = json.loads((HERE / "platform_specs.json").read_text())
FONT_PATH = Path.home() / ".fonts" / "Fraunces.ttf"
FONT_SHA256 = "177ff6c0f14e5550a3c624247cd1189611d4eb65d000b14944c63d967958abbb"
FONT_AXES = {"wght": 600, "opsz": 36, "SOFT": 0, "WONK": 0}
PROD = Path("/home/ultron/protocol_pulse/static")   # read-only: provenance comparison only
LABEL_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
LABEL_FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
WORD, WORD_TRACK = "Protocol Pulse", -0.004
HEADLINE, BRANDLINE = "The future is happening.", "Money. Technology. Freedom."

# ----------------------------------------------------------------------------------------------- colour
MASTER_TOKENS = {"protocol-orange": "#F7931A", "forest-charcoal": "#141C18", "warm-ivory": "#F6F3EB",
                 "living-green": "#67D8A0", "mineral-sage": "#A4B8AD", "signal-red": "#D94A45"}
GOLD = "#F8C15C"   # the site's existing --gold (prototype D, Book Terminal): STALE data state and QA labels only
O, K, I, G, S, R = (MASTER_TOKENS[k] for k in MASTER_TOKENS)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(c):
    return "#%02X%02X%02X" % tuple(c)


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lum(h):
    r, g, b = (_lin(v) for v in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def mix(a, b, t):
    A, B = hex_rgb(a), hex_rgb(b)
    return rgb_hex(round(A[i] + (B[i] - A[i]) * t) for i in range(3))


def _oklab(h):
    r, g, b = (_lin(v) for v in hex_rgb(h))
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def _oklab_lin(L, a, b):
    l, m, s = ((L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3,
               (L - 0.0894841775 * a - 1.2914855480 * b) ** 3)
    return (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
            -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
            -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)


def _enc(c):
    c = min(1.0, max(0.0, c))
    return round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))


def _oklch_hex(L, C, H):
    while C > 0:   # reduce chroma until the colour is inside sRGB
        v = _oklab_lin(L, C * math.cos(H), C * math.sin(H))
        if all(-1e-7 <= x <= 1 + 1e-7 for x in v):
            break
        C -= 0.001
    return rgb_hex(_enc(x) for x in _oklab_lin(L, C * math.cos(H), C * math.sin(H)))


def derive(base, surfaces, target, step=0.002):
    """Keep base's OKLCH hue and chroma; move its lightness away from the surfaces (lighter on dark, darker on light)
    in small steps until the contrast against every surface is at least target. Returns the first passing colour."""
    L, a, b = _oklab(base)
    C, H = math.hypot(a, b), math.atan2(b, a)
    d = 1 if all(lum(x) < 0.18 for x in surfaces) else -1
    cur = base
    for _ in range(600):
        if all(ratio(cur, x) >= target for x in surfaces):
            return cur
        L += d * step
        cur = _oklch_hex(L, C, H)
    raise ValueError(f"cannot derive {base} to {target}:1")


def build_tokens():
    dark = {"bg": K, "surface": mix(K, I, 0.045), "surface-2": mix(K, I, 0.09), "line": mix(K, I, 0.14)}
    light = {"bg": I, "surface": mix(I, "#FFFFFF", 0.6), "surface-2": mix(I, K, 0.045), "line": mix(I, K, 0.13)}
    sd, sl = [dark["bg"], dark["surface"], dark["surface-2"]], [light["bg"], light["surface"], light["surface-2"]]
    dark.update({
        "line-strong": derive(dark["line"], sd, 3.0), "text": I, "text-2": S, "text-3": derive(mix(S, K, 0.3), sd, 4.6),
        "accent": O, "mark": O, "wm-text": I, "wm-accent": O, "live": G, "caution": GOLD, "negative": derive(R, sd, 4.6),
        "button": O, "button-hover": mix(O, I, 0.18), "on-accent": K, "focus": O, "data-line": S,
    })
    light.update({
        "line-strong": derive(light["line"], sl, 3.0), "text": K, "text-2": derive(S, sl, 7.0), "text-3": derive(S, sl, 4.6),
        "accent": derive(O, sl, 4.6), "mark": derive(O, sl, 3.1), "wm-text": K, "wm-accent": derive(O, sl, 3.1),
        "live": derive(G, sl, 3.1), "live-text": derive(G, sl, 4.6), "caution": derive(GOLD, sl, 4.6),
        "negative": derive(R, sl, 4.6), "button": O, "button-hover": mix(O, K, 0.06), "on-accent": K,
        "focus": derive(O, sl, 4.6), "data-line": derive(S, sl, 3.1),
    })
    return {"master": dict(MASTER_TOKENS), "support": {"gold": GOLD}, "dark": dark, "light": light}


TOK = build_tokens()

# what each functional token is for, and the WCAG threshold it must meet on every surface of its theme
USES = [
    ("text", 4.5, "body text and headlines"), ("text-2", 4.5, "secondary text, standfirsts"),
    ("text-3", 4.5, "metadata, timestamps, captions"), ("accent", 4.5, "orange text at any size: links, kickers"),
    ("mark", 3.0, "heartbeat and other brand graphics; orange text only at >= 24 px, or >= 18.66 px bold"),
    ("wm-accent", 3.0, "the 'Pulse' half of the wordmark (a logo graphic)"),
    ("live", 3.0, "LIVE state dot (graphic)"), ("live-text", 4.5, "green text (light theme only)"),
    ("caution", 4.5, "STALE dot and 'stale' text"), ("negative", 4.5, "error and negative-state text"),
    ("line-strong", 3.0, "input and control borders"), ("focus", 3.0, "keyboard focus ring"),
    ("data-line", 3.0, "chart lines and sparklines (graphics)"),
]


def contrast_rows():
    rows = []
    for theme in ("dark", "light"):
        T = TOK[theme]
        for key, need, use in USES:
            if key not in T:
                continue
            for surf in ("bg", "surface", "surface-2"):
                r = ratio(T[key], T[surf])
                rows.append(dict(theme=theme, fg=key, fg_hex=T[key], bg=surf, bg_hex=T[surf], ratio=round(r, 2), need=need,
                                 ok=r >= need, use=use))
        r = ratio(T["on-accent"], T["button"])
        rows.append(dict(theme=theme, fg="on-accent", fg_hex=T["on-accent"], bg="button", bg_hex=T["button"], ratio=round(r, 2),
                         need=4.5, ok=r >= 4.5, use="button label on Protocol Orange"))
        r = ratio(T["on-accent"], T["button-hover"])
        rows.append(dict(theme=theme, fg="on-accent", fg_hex=T["on-accent"], bg="button-hover", bg_hex=T["button-hover"],
                         ratio=round(r, 2), need=4.5, ok=r >= 4.5, use="button label, hover"))
    return rows


def master_matrix():
    names = list(MASTER_TOKENS) + ["gold (support)"]
    vals = list(MASTER_TOKENS.values()) + [GOLD]
    return names, vals, [[round(ratio(a, b), 2) for b in vals] for a in vals]


def write_contrast_md(out):
    rows = contrast_rows()
    names, vals, M = master_matrix()
    L = ["# Contrast table (generated by `brand/tools/export_brand.py`; do not edit by hand)", "",
         "WCAG 2.x relative-luminance contrast. Thresholds: **4.5:1** normal text, **3:1** large text (>= 24 px, or >= 18.66 px bold) "
         "and graphics / UI boundaries. Every functional token is checked against all three surfaces of its theme. "
         "Prototype E uses only the pairs marked PASS, each for the use named in its row.", "",
         "## 1. Master tokens against each other", "",
         "Ratios for every pairing of the six master tokens (and the support gold). Pairs below 4.5:1 are not used for "
         "normal text; pairs below 3:1 are not used at all.", "",
         "| fg \\ bg | " + " | ".join(f"{n} `{v}`" for n, v in zip(names, vals)) + " |",
         "|---|" + "---|" * len(names)]
    for n, v, row in zip(names, vals, M):
        L.append(f"| **{n}** `{v}` | " + " | ".join(("—" if a == b else f"{r:.2f}" + ("" if r >= 4.5 else " (large/graphic only)" if r >= 3 else " **fail**"))
                                                    for a, b, r in zip([v] * len(vals), vals, row)) + " |")
    L += ["", "## 2. Functional tokens on their surfaces", "",
          "| Theme | Token | Hex | Surface | Surface hex | Ratio | Needs | Result | Use |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['theme']} | `{r['fg']}` | `{r['fg_hex']}` | {r['bg']} | `{r['bg_hex']}` | {r['ratio']:.2f} | {r['need']} | "
                 f"{'PASS' if r['ok'] else '**FAIL**'} | {r['use']} |")
    fails = [r for r in rows if not r["ok"]]
    L += ["", f"**{len(rows) - len(fails)} of {len(rows)} functional pairings pass.**" + (" Failing pairs are not used in E." if fails else "")]
    out.write_text("\n".join(L) + "\n")
    return rows


# ----------------------------------------------------------------------------------------------- geometry
def read_master():
    svg = (BRAND / "master" / "heartbeat.svg").read_text()
    m = re.search(r'<path id="heartbeat" d="([^"]+)"[^>]*stroke-width="([\d.]+)"', svg)
    return m.group(1), float(m.group(2)), hashlib.sha256(svg.encode()).hexdigest()


HB_D, HB_SW, HB_SHA = read_master()


def segments(d):
    rec = RecordingPen()
    parse_path(d, rec)
    return rec.value


def bounds(d):
    bp = BoundsPen(None)
    rec = RecordingPen()
    parse_path(d, rec)
    rec.replay(bp)
    return bp.bounds


HB_B = bounds(HB_D)                      # (2, 4, 46, 28) for the master
HB_BASELINE = segments(HB_D)[0][1][0][1]  # the flat line's y (19)


def stroked(d, sw):
    x0, y0, x1, y1 = bounds(d)
    return x0 - sw / 2, y0 - sw / 2, x1 + sw / 2, y1 + sw / 2


def sample(d, n=64):
    pts, cur = [], None
    for op, p in segments(d):
        if op == "moveTo":
            cur = p[0]
            pts.append(cur)
        elif op == "lineTo":
            pts += [(cur[0] + (p[0][0] - cur[0]) * i / n, cur[1] + (p[0][1] - cur[1]) * i / n) for i in range(1, n + 1)]
            cur = p[0]
        elif op == "curveTo":
            (x1, y1), (x2, y2), (x3, y3) = p
            for i in range(1, n + 1):
                t = i / n
                u = 1 - t
                pts.append((u ** 3 * cur[0] + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t ** 3 * x3,
                            u ** 3 * cur[1] + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t ** 3 * y3))
            cur = p[-1]
    return pts


def fmtn(v, p=3):
    s = f"{v:.{p}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "", "-") else s


def compact_d(sw, aspect=1.1):
    """The compact mark for <= 24 px: the master's central spike, cut at its two baseline crossings, with the master's
    own baseline extended so the stroked mark is `aspect` times wider than tall. Cut from the master, not redrawn."""
    curves, cur = [], None
    for op, p in segments(HB_D):
        if op in ("moveTo", "lineTo"):
            cur = p[0]
        elif op == "curveTo":
            curves.append((cur,) + tuple(p))
            cur = p[-1]
    k = min(range(len(curves)), key=lambda i: curves[i][3][1])          # the curve that ends at the peak
    rise, fall, back = curves[k], curves[k + 1], curves[k + 2]

    def cross(c):
        a, b, cc, dd = calcCubicParameters(*c)
        return [t for t in solveCubic(a[1], b[1], cc[1], dd[1] - HB_BASELINE) if 0 < t < 1][0]

    r = splitCubicAtT(*rise, cross(rise))[1]
    bk = splitCubicAtT(*back, cross(back))[0]
    xa, xb, yb = r[0][0], bk[3][0], HB_BASELINE
    height = max(p[1] for p in fall) - min(p[1] for p in rise)
    flat = max(0.0, (aspect * (height + sw) - sw - (xb - xa)) / 2)
    P = lambda pt: f"{fmtn(pt[0])} {fmtn(pt[1])}"
    return (f"M{fmtn(xa - flat)} {fmtn(yb)}L{P(r[0])}C{P(r[1])} {P(r[2])} {P(r[3])}C{P(fall[1])} {P(fall[2])} {P(fall[3])}"
            f"C{P(bk[1])} {P(bk[2])} {P(bk[3])}L{fmtn(xb + flat)} {fmtn(yb)}")


def fit(d, sw, box):
    """Uniform scale and translation that centre the stroked path inside box = (x, y, w, h)."""
    x0, y0, x1, y1 = stroked(d, sw)
    bx, by, bw, bh = box
    s = min(bw / (x1 - x0), bh / (y1 - y0))
    return s, bx + (bw - (x1 - x0) * s) / 2 - x0 * s, by + (bh - (y1 - y0) * s) / 2 - y0 * s


def fit_circle(d, sw, cx, cy, r):
    """Scale so that every stroked point lies within radius r of (cx, cy), centred on the stroked bounds."""
    x0, y0, x1, y1 = stroked(d, sw)
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    reach = max(math.hypot(px - c[0], py - c[1]) for px, py in sample(d)) + sw / 2
    s = r / reach
    return s, cx - c[0] * s, cy - c[1] * s


def mark(color, s, tx, ty, d=None, sw=None, extra=""):
    return (f'<path d="{d or HB_D}" transform="matrix({fmtn(s, 6)} 0 0 {fmtn(s, 6)} {fmtn(tx)} {fmtn(ty)})" fill="none" '
            f'stroke="{color}" stroke-width="{fmtn(sw or HB_SW)}" stroke-linecap="round" stroke-linejoin="round"{extra}/>')


# ----------------------------------------------------------------------------------------------- type
class Face:
    def __init__(self):
        data = FONT_PATH.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if sha != FONT_SHA256:
            sys.exit(f"{FONT_PATH}: sha256 {sha} is not the pinned {FONT_SHA256}; the outlines would not be reproducible.")
        src = TTFont(io.BytesIO(data))
        self.version = src["name"].getDebugName(5)
        self.license = src["name"].getDebugName(13)
        self.f = instancer.instantiateVariableFont(src, dict(FONT_AXES))
        self.upm = self.f["head"].unitsPerEm
        self.cmap, self.gs, self.hmtx = self.f.getBestCmap(), self.f.getGlyphSet(), self.f["hmtx"]
        self.cap = self.f["OS/2"].sCapHeight / self.upm
        self.desc = -self.f["hhea"].descent / self.upm
        gpos = self.f["GPOS"].table
        idx = sorted({i for fr in gpos.FeatureList.FeatureRecord if fr.FeatureTag == "kern" for i in fr.Feature.LookupListIndex})
        self.kern_lookups = []
        for i in idx:
            lk = gpos.LookupList.Lookup[i]
            subs = [st.ExtSubTable if lk.LookupType == 9 else st for st in lk.SubTable]
            self.kern_lookups.append([st for st in subs if type(st).__name__ == "PairPos"])
        self._kc = {}

    def kern(self, a, b):
        if (a, b) in self._kc:
            return self._kc[(a, b)]
        total = 0
        for subs in self.kern_lookups:
            for st in subs:
                cov = st.Coverage.glyphs
                if a not in cov:
                    continue
                if st.Format == 1:
                    hit = next((r for r in st.PairSet[cov.index(a)].PairValueRecord if r.SecondGlyph == b), None)
                    if hit is None:
                        continue
                    total += (getattr(hit.Value1, "XAdvance", 0) or 0) if hit.Value1 else 0
                else:
                    c1 = st.ClassDef1.classDefs.get(a, 0) if st.ClassDef1 else 0
                    c2 = st.ClassDef2.classDefs.get(b, 0) if st.ClassDef2 else 0
                    v = st.Class1Record[c1].Class2Record[c2].Value1
                    total += (getattr(v, "XAdvance", 0) or 0) if v else 0
                break
        self._kc[(a, b)] = total
        return total

    def layout(self, text, size, tracking=0.0):
        s = size / self.upm
        gl = [self.cmap.get(ord(ch), ".notdef") for ch in text]
        xs, x = [], 0.0
        for i, g in enumerate(gl):
            xs.append(x)
            if i + 1 < len(gl):
                x += (self.hmtx[g][0] + self.kern(g, gl[i + 1])) * s + tracking * size
            else:
                x += self.hmtx[g][0] * s
        return gl, xs, x

    def path(self, text, size, x0, y0, tracking=0.0, sel=None, prec=2):
        gl, xs, w = self.layout(text, size, tracking)
        s = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: fmtn(v, prec))
        for i, (g, x) in enumerate(zip(gl, xs)):
            if sel is None or i in sel:
                self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x0 + x, y0)))
        return pen.getCommands(), w


FACE = None


def face():
    global FACE
    if FACE is None:
        FACE = Face()
    return FACE


def text_el(text, size, x, y, fill, tracking=0.0, anchor="start", prec=2):
    w = face().layout(text, size, tracking)[2]
    x = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
    d, _ = face().path(text, size, x, y, tracking, prec=prec)
    return f'<path d="{d}" fill="{fill}"/>', w


def wrap(text, size, width, tracking=0.0):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and face().layout(t, size, tracking)[2] > width:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + ([cur] if cur else [])


def wordmark(size, x, baseline, c_protocol, c_pulse, prec=2):
    d1, w = face().path(WORD, size, x, baseline, WORD_TRACK, sel=set(range(0, 8)), prec=prec)
    d2, _ = face().path(WORD, size, x, baseline, WORD_TRACK, sel=set(range(9, 14)), prec=prec)
    return f'<path d="{d1}" fill="{c_protocol}"/><path d="{d2}" fill="{c_pulse}"/>', w


SX0, SY0, SX1, SY1 = stroked(HB_D, HB_SW)
HB_W, HB_H = SX1 - SX0, SY1 - SY0       # stroked size in path units (47.4 x 27.4)


def lockup_metrics(F, stacked=False):
    cap = face().cap * F
    tw = face().layout(WORD, F, WORD_TRACK)[2]
    if stacked:
        hb_w = 0.62 * tw
        hb_h = hb_w * HB_H / HB_W
        gap = 0.42 * F
        return dict(cap=cap, hb_w=hb_w, hb_h=hb_h, gap=gap, tw=tw, w=max(tw, hb_w), h=hb_h + gap + cap)
    hb_h = 1.65 * cap
    hb_w = hb_h * HB_W / HB_H
    gap = 0.36 * F
    return dict(cap=cap, hb_w=hb_w, hb_h=hb_h, gap=gap, tw=tw, w=hb_w + gap + tw, h=hb_h)


def lockup(F, x, top, theme, stacked=False, prec=2):
    """Heartbeat + wordmark. Row: the mark's centre sits on the wordmark's cap-height midline. Stacked: mark centred
    above the wordmark."""
    T, m = TOK[theme], lockup_metrics(F, stacked)
    if stacked:
        s, tx, ty = fit(HB_D, HB_SW, (x + (m["w"] - m["hb_w"]) / 2, top, m["hb_w"], m["hb_h"]))
        wm, _ = wordmark(F, x + (m["w"] - m["tw"]) / 2, top + m["hb_h"] + m["gap"] + m["cap"], T["wm-text"], T["wm-accent"], prec)
    else:
        s, tx, ty = fit(HB_D, HB_SW, (x, top, m["hb_w"], m["hb_h"]))
        wm, _ = wordmark(F, x + m["hb_w"] + m["gap"], top + m["hb_h"] / 2 + m["cap"] / 2, T["wm-text"], T["wm-accent"], prec)
    return mark(T["mark"], s, tx, ty) + wm, m


def svg_doc(w, h, body, bg=None, title=None):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmtn(w)}" height="{fmtn(h)}" viewBox="0 0 {fmtn(w)} {fmtn(h)}">'
            + (f"<title>{title}</title>" if title else "") + (f'<rect width="100%" height="100%" fill="{bg}"/>' if bg else "")
            + body + "</svg>\n")


def png(svg):
    return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")


# ----------------------------------------------------------------------------------------------- compositions
def stack(cx, cy, F, theme, with_lockup=True):
    """Centred stack: lockup, headline, brand line. Returns (svg, (x0, y0, x1, y1))."""
    T, f = TOK[theme], face()
    lw, lineF = 0.40 * F, 0.34 * F
    lm = lockup_metrics(lw)
    g1, g2 = 0.50 * F, 0.40 * F
    h = (lm["h"] + g1 if with_lockup else 0) + f.cap * F + g2 + f.cap * lineF
    top = cy - h / 2
    out, xs = "", []
    if with_lockup:
        el, _ = lockup(lw, cx - lm["w"] / 2, top, theme)
        out += el
        xs.append(lm["w"])
        top += lm["h"] + g1
    el, w1 = text_el(HEADLINE, F, cx, top + f.cap * F, T["text"], anchor="middle")
    el2, w2 = text_el(BRANDLINE, lineF, cx, top + f.cap * F + g2 + f.cap * lineF, T["text-2"], tracking=0.02, anchor="middle")
    xs += [w1, w2]
    return out + el + el2, (cx - max(xs) / 2, cy - h / 2, cx + max(xs) / 2, cy + h / 2)


def stack_factor(with_lockup=True):
    f, F = face(), 100.0
    lm = lockup_metrics(0.40 * F)
    h = (lm["h"] + 0.50 * F if with_lockup else 0) + f.cap * F + 0.40 * F + f.cap * 0.34 * F
    w = max(lm["w"] if with_lockup else 0, f.layout(HEADLINE, F)[2], f.layout(BRANDLINE, 0.34 * F, 0.02)[2])
    return w / F, h / F


def banner(W, H, safe, theme="dark", with_lockup=True):
    """safe = (x, y, w, h): every glyph and the mark stay inside it."""
    wf, hf = stack_factor(with_lockup)
    F = min(safe[2] / wf, safe[3] / hf)
    body, bb = stack(safe[0] + safe[2] / 2, safe[1] + safe[3] / 2, F, theme, with_lockup)
    return svg_doc(W, H, body, bg=TOK[theme]["bg"], title=f"Protocol Pulse: {HEADLINE} {BRANDLINE}"), bb


def avatar_svg(N, theme="dark", reach=0.37):
    T = TOK[theme]
    s, tx, ty = fit_circle(HB_D, HB_SW, N / 2, N / 2, reach * N)
    return svg_doc(N, N, mark(T["mark"], s, tx, ty), bg=T["bg"], title="Protocol Pulse")


def favicon_svg(N, small_sw=4.6, compact=False, pad=0.02):
    d = compact_d(small_sw) if compact else HB_D
    s, tx, ty = fit(d, small_sw, (N * pad, N * pad, N * (1 - 2 * pad), N * (1 - 2 * pad)))
    return svg_doc(N, N, mark(O, s, tx, ty, d=d, sw=small_sw))


def fav16_preview(z=16):
    return png(favicon_svg(16, compact=True)).resize((16 * z, 16 * z), Image.NEAREST)


def favicon_scalable(small_sw=4.6):
    x0, y0, x1, y1 = stroked(HB_D, small_sw)
    side = (x1 - x0) * 1.04
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vb = f"{fmtn(cx - side / 2)} {fmtn(cy - side / 2)} {fmtn(side)} {fmtn(side)}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}"><path d="{HB_D}" fill="none" stroke="{O}" '
            f'stroke-width="{fmtn(small_sw)}" stroke-linecap="round" stroke-linejoin="round"/></svg>\n')


def app_icon_svg(N, kind):
    T = TOK["dark"]
    if kind == "apple":          # opaque, full bleed; iOS applies its own corner mask
        s, tx, ty = fit_circle(HB_D, HB_SW, N / 2, N / 2, 0.36 * N)
        return svg_doc(N, N, mark(T["mark"], s, tx, ty), bg=T["bg"])
    if kind == "maskable":       # opaque, mark inside the 80 % safe circle with margin
        s, tx, ty = fit_circle(HB_D, HB_SW, N / 2, N / 2, 0.40 * N * 0.86)
        return svg_doc(N, N, mark(T["mark"], s, tx, ty), bg=T["bg"])
    rr = 0.22 * N                # "any": charcoal tile with transparent corners
    s, tx, ty = fit_circle(HB_D, HB_SW, N / 2, N / 2, 0.38 * N)
    return svg_doc(N, N, f'<rect width="{N}" height="{N}" rx="{fmtn(rr)}" fill="{T["bg"]}"/>' + mark(T["mark"], s, tx, ty))


def luminous_png(W):
    H = round(W * 0.64)
    pad = 0.09 * W
    s, tx, ty = fit(HB_D, HB_SW, (pad, pad, W - 2 * pad, H - 2 * pad))
    core = png(svg_doc(W, H, mark(O, s, tx, ty)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # two soft layers of saturated orange under the crisp stroke: wide and faint, then close and brighter
    for sw_f, blur, alpha, col in ((2.6, 0.018, 0.30, "#FF9A1F"), (1.5, 0.006, 0.55, "#FFAE45")):
        a = np.array(png(svg_doc(W, H, mark("#000", s, tx, ty, sw=HB_SW * sw_f))))[..., 3]
        a = np.array(Image.fromarray(a).filter(ImageFilter.GaussianBlur(W * blur))).astype(np.float32) * alpha
        layer = Image.new("RGBA", (W, H), hex_rgb(col) + (0,))
        layer.putalpha(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
        out.alpha_composite(layer)
    out.alpha_composite(core)
    return out


def watermark_svg(N):
    s, tx, ty = fit(HB_D, HB_SW, (N * 0.06, N * 0.06, N * 0.88, N * 0.88))
    halo = mark(K, s, tx, ty, sw=HB_SW + 1.8, extra=' stroke-opacity="0.45"')
    return svg_doc(N, N, halo + mark(O, s, tx, ty))


# ----------------------------------------------------------------------------------------------- social layout masters
TEMPLATES = {
    "post-square-1080": dict(W=1080, H=1080, theme="dark", margin=84, lock=(84, 84, 30), kicker=(84, 352, 26),
                             head=(84, 430, 78, 912, 4, 1.08), stand=None, foot=(84, 996, 26)),
    "post-portrait-1080x1350": dict(W=1080, H=1350, theme="light", margin=84, lock=(84, 84, 30), kicker=(84, 420, 26),
                                    head=(84, 500, 80, 912, 4, 1.08), stand=(84, 34, 912, 3, 1.35), foot=(84, 1262, 26)),
    "story-1080x1920": dict(W=1080, H=1920, theme="dark", margin=96, lock=(96, 300, 34), kicker=(96, 720, 28),
                            head=(96, 800, 92, 888, 5, 1.06), stand=(96, 38, 888, 3, 1.35), foot=(96, 1540, 28),
                            zones=[(0, 0, 1080, 250), (0, 1580, 1080, 340)]),
    "link-card-1200x675": dict(W=1200, H=675, theme="dark", margin=72, lock=(72, 64, 28), kicker=(72, 236, 24),
                               head=(72, 304, 66, 1056, 3, 1.08), stand=None, foot=(72, 615, 24)),
}
SAMPLE = dict(kicker="KICKER · TOPIC", head="Headline placeholder: up to four lines, set in Fraunces SemiBold, sentence case",
              stand="Standfirst placeholder: one or two sentences that say why the story matters.", foot="protocolpulse.io")


def template_svgs(name, t):
    """Returns (master SVG with live <text> placeholders, preview SVG with the sample copy outlined)."""
    T, f = TOK[t["theme"]], face()
    lx, ly, lF = t["lock"]
    lock_el, _ = lockup(lF, lx, ly, t["theme"])
    kx, ky, kF = t["kicker"]
    hx, hy, hF, hw, hmax, hlh = t["head"]
    fx, fy, fF = t["foot"]
    kick_col = T["accent"] if t["theme"] == "dark" else T["text-2"]
    rule = f'<rect x="{t["margin"]}" y="{fy - fF * 2.2:.0f}" width="{t["W"] - 2 * t["margin"]}" height="2" fill="{T["line-strong"]}"/>'
    ff = 'font-family="Fraunces, Georgia, serif" font-weight="600" style="font-variation-settings:\'opsz\' 36,\'SOFT\' 0,\'WONK\' 0"'
    live = [f'<text id="kicker" x="{kx}" y="{ky}" {ff} font-size="{kF}" letter-spacing="{kF * 0.14:.1f}" fill="{kick_col}">{SAMPLE["kicker"]}</text>',
            f'<text id="headline" x="{hx}" y="{hy + f.cap * hF:.1f}" {ff} font-size="{hF}" fill="{T["text"]}" data-wrap-width="{hw}" '
            f'data-max-lines="{hmax}" data-line-height="{hlh}">Headline placeholder</text>',
            f'<text id="footer" x="{fx}" y="{fy}" {ff} font-size="{fF}" fill="{T["text-2"]}">{SAMPLE["foot"]}</text>']
    prev = []
    el, _ = text_el(SAMPLE["kicker"], kF, kx, ky, kick_col, tracking=0.14)
    prev.append(el)
    lines = wrap(SAMPLE["head"], hF, hw)[:hmax]
    y = hy + f.cap * hF
    for ln in lines:
        prev.append(text_el(ln, hF, hx, y, T["text"])[0])
        y += hF * hlh
    if t["stand"]:
        sx, sF, sw_, smax, slh = t["stand"]
        y += sF * 0.6
        live.append(f'<text id="standfirst" x="{sx}" y="{y:.1f}" {ff} font-size="{sF}" fill="{T["text-2"]}" data-wrap-width="{sw_}" '
                    f'data-max-lines="{smax}" data-line-height="{slh}">Standfirst placeholder</text>')
        for ln in wrap(SAMPLE["stand"], sF, sw_)[:smax]:
            prev.append(text_el(ln, sF, sx, y, T["text-2"])[0])
            y += sF * slh
    prev.append(text_el(SAMPLE["foot"], fF, fx, fy, T["text-2"])[0])
    guides = "".join(f'<rect x="{a}" y="{b}" width="{c}" height="{d}" fill="none" stroke="{T["negative"]}" stroke-dasharray="12 8"/>'
                     for a, b, c, d in t.get("zones", []))
    guide_g = (f'<g id="guides" style="display:none"><rect x="{t["margin"]}" y="{t["margin"]}" width="{t["W"] - 2 * t["margin"]}" '
               f'height="{t["H"] - 2 * t["margin"]}" fill="none" stroke="{T["negative"]}" stroke-dasharray="12 8"/>{guides}</g>')
    master = svg_doc(t["W"], t["H"], lock_el + rule + "".join(live) + guide_g, bg=T["bg"], title=f"Protocol Pulse social layout master: {name}")
    preview = svg_doc(t["W"], t["H"], lock_el + rule + "".join(prev), bg=T["bg"])
    return master, preview


# ----------------------------------------------------------------------------------------------- previews
def _lf(size, bold=False):
    return ImageFont.truetype(LABEL_FONT_B if bold else LABEL_FONT, size)


def checker(w, h, a=(218, 218, 218), b=(242, 242, 242), step=12):
    im = Image.new("RGB", (w, h), a)
    d = ImageDraw.Draw(im)
    for y in range(0, h, step):
        for x in range(0, w, step):
            if (x // step + y // step) % 2:
                d.rectangle([x, y, x + step - 1, y + step - 1], fill=b)
    return im


def on(im, bg):
    """Composite an RGBA image on a background colour, or on a checkerboard for bg=None."""
    base = checker(im.width, im.height).convert("RGBA") if bg is None else Image.new("RGBA", im.size, hex_rgb(bg) + (255,))
    base.alpha_composite(im)
    return base.convert("RGB")


def contact(title, cells, cols, cell_w, note=None, bg="#1A201C"):
    """cells: (label, RGB image). Images are scaled to cell_w (never up beyond 1x unless tiny). Output <= 1600 px wide."""
    pad, lab = 18, 40
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    scaled = [[(l, im.resize((cell_w, max(1, round(im.height * cell_w / im.width))), Image.LANCZOS)) for l, im in r] for r in rows]
    heights = [max(im.height for _, im in r) + lab for r in scaled]
    W = pad + cols * (cell_w + pad)
    H = 70 + (34 if note else 0) + sum(h + pad for h in heights)
    sh = Image.new("RGB", (W, H), hex_rgb(bg))
    d = ImageDraw.Draw(sh)
    d.text((pad, 20), title, fill=hex_rgb(I), font=_lf(24, True))
    y = 70
    if note:
        d.text((pad, y - 8), note, fill=hex_rgb(S), font=_lf(15))
        y += 34
    for r, h in zip(scaled, heights):
        for i, (l, im) in enumerate(r):
            x = pad + i * (cell_w + pad)
            sh.paste(im, (x, y))
            d.text((x, y + im.height + 8), l, fill=hex_rgb(S), font=_lf(14))
        y += h + pad
    if W > 1600:
        sh = sh.resize((1600, round(H * 1600 / W)), Image.LANCZOS)
    return sh


def dashed_rect(d, box, color, dash=10, width=2):
    x0, y0, x1, y1 = [round(v) for v in box]
    for x in range(x0, x1, dash * 2):
        d.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        d.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
    for y in range(y0, y1, dash * 2):
        d.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        d.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)


def provenance(out_prev):
    """Master path against the production raster ribbon and the production favicon (read-only inputs)."""
    rib, ico_p = PROD / "img/brand/pp_pulse_line_500.png", PROD / "favicon.ico"
    if not rib.exists() or not ico_p.exists():
        return {"measured": False, "why": "production files not readable"}
    res = {"measured": True, "inputs": {}}
    cells = []
    for label, p in (("production nav ribbon pp_pulse_line_500.png", rib),):
        im = Image.open(p).convert("RGBA")
        res["inputs"][str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()
        a = np.array(im)[..., 3] / 255.0
        ys, xs = np.where(a > 0.5)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        rows = np.where(a[:, x0 + max(2, int(0.03 * (x1 - x0)))] > 0.5)[0]   # a column through the ribbon's left flat end
        T = int(rows.max() - rows.min() + 1)                                 # the ribbon's stroke thickness there
        y_flat = (rows.max() + rows.min() + 1) / 2
        s = (x1 - x0 - T) / (HB_B[2] - HB_B[0])     # the master's centre line runs end to end on the ribbon's centre line
        sw = T / s                                   # at the ribbon's own stroke thickness
        tx, ty = x0 + T / 2 - HB_B[0] * s, y_flat - HB_BASELINE * s
        m = np.array(png(svg_doc(im.width, im.height, mark("#000", s, tx, ty, sw=sw))))[..., 3] / 255.0
        iou = float(np.minimum(a, m).sum() / np.maximum(a, m).sum())
        span_ratio = (HB_B[3] - HB_B[1]) * s / ((ys.max() + 1 - ys.min()) - T)
        ov = Image.new("RGBA", im.size, hex_rgb(I) + (255,))
        ov.alpha_composite(im)
        ov.alpha_composite(png(svg_doc(im.width, im.height, mark("#0A7D3C", s, tx, ty, sw=sw * 0.55, extra=' stroke-opacity="0.85"'))))
        res["ribbon"] = {"method": "ends and baseline aligned, ribbon stroke thickness", "iou": round(iou, 3),
                         "peak_to_trough_master_over_ribbon": round(float(span_ratio), 3),
                         "stroked_aspect_master": round(HB_W / HB_H, 3)}
        cells.append((f"{label}: ends and baseline aligned; overlap (IoU) {iou:.2f}; the master's peak-to-trough height is "
                      f"{span_ratio * 100:.0f} % of the ribbon's", ov.convert("RGB")))
    res["inputs"][str(ico_p)] = hashlib.sha256(ico_p.read_bytes()).hexdigest()
    ico = Image.open(ico_p)
    res["favicon"] = {}
    for n in (16, 32, 48):
        ico.size = (n, n)
        fr = ico.convert("RGBA")
        a = np.array(fr)[..., 3] / 255.0
        cand = favicon_svg(n, compact=(n <= 24))
        m = np.array(png(cand))[..., 3] / 255.0
        iou = float(np.minimum(a, m).sum() / np.maximum(a, m).sum())
        res["favicon"][str(n)] = round(iou, 3)
        z = 10
        left = on(fr, I).resize((n * z, n * z), Image.NEAREST)
        right = on(png(cand), I).resize((n * z, n * z), Image.NEAREST)
        pair = Image.new("RGB", (n * z * 2 + 20, n * z), hex_rgb(I))
        pair.paste(left, (0, 0))
        pair.paste(right, (n * z + 20, 0))
        cells.append((f"favicon {n}px: production (left) vs kit (right); overlap {iou:.2f}", pair))
    contact("Provenance: the kit's master path against the production raster ribbon",
            [cells[0]], 1, 1200, note="Green = brand/master/heartbeat.svg, its ends and baseline placed on the ribbon's. The master was drawn by eye on 2026-11-24; it was not traced.").save(out_prev / "00_provenance_ribbon.jpg", quality=82, optimize=True)
    contact("Favicon: production geometry against the kit (10x, nearest neighbour)", cells[1:], 1, 980,
            note="16 px uses the compact form cut from the master; 32 and 48 px use the full master at the small-size stroke.").save(
        out_prev / "00_provenance_favicon.jpg", quality=82, optimize=True)
    return res


# ----------------------------------------------------------------------------------------------- the run
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def save_png(im, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    im.save(p, format="PNG", optimize=True)


def save_jpg(im, p, q=90):
    p.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(p, format="JPEG", quality=q, optimize=True, subsampling=0)


def save_svg(text, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def run(out):
    master, export, prev = out / "master", out / "export", out / "previews"
    for d in (export, master / "social"):
        if d.exists():
            shutil.rmtree(d)
    for p in prev.glob("0[0-7]_*.jpg"):      # only this script's own sheets: the COMPARE_* sheets are not its outputs
        p.unlink()
    for p in master.glob("*.svg"):
        if p.name != "heartbeat.svg":
            p.unlink()
    for d in (master / "social", export, prev):
        d.mkdir(parents=True, exist_ok=True)
    if out != BRAND:
        shutil.copy2(BRAND / "master" / "heartbeat.svg", master / "heartbeat.svg")
    specs = {s["id"]: s for s in SPECS["specs"]}
    exports = []     # (path, spec id or None, expectation)

    def put_png(im, rel, spec=None, expect=None):
        p = export / rel
        save_png(im, p)
        exports.append((p, spec, expect or {}))
        return im

    def put_svg(text, rel, spec=None, expect=None):
        p = export / rel
        save_svg(text, p)
        exports.append((p, spec, expect or {}))

    # --- tokens and contrast
    (out / "tokens.json").write_text(json.dumps(TOK, indent=1) + "\n")
    crow = write_contrast_md(out / "contrast.md")

    # --- vector masters
    f = face()
    for theme in ("dark", "light"):
        T = TOK[theme]
        for stacked, nm in ((False, "lockup"), (True, "lockup-stacked")):
            F = 100
            m = lockup_metrics(F, stacked)
            el, _ = lockup(F, 0, 0, theme, stacked)
            save_svg(svg_doc(m["w"], m["h"] + (f.desc * F if stacked else 0), el, title="Protocol Pulse"), master / f"{nm}-{theme}-surface.svg")
        wm, w = wordmark(100, 0, f.cap * 100, T["wm-text"], T["wm-accent"])
        save_svg(svg_doc(w, f.cap * 100 + f.desc * 100, wm, title="Protocol Pulse"), master / f"wordmark-{theme}-surface.svg")
        s, tx, ty = fit(HB_D, HB_SW, (0, 0, HB_W * 10, HB_H * 10))
        save_svg(svg_doc(HB_W * 10, HB_H * 10, mark(T["mark"], s, tx, ty), title="Protocol Pulse heartbeat"), master / f"heartbeat-{theme}-surface.svg")
    s, tx, ty = fit(compact_d(4.6), 4.6, (0, 0, 320, 320))
    save_svg(svg_doc(320, 320, mark(O, s, tx, ty, d=compact_d(4.6), sw=4.6), title="Protocol Pulse heartbeat, compact form (<= 24 px)"), master / "heartbeat-compact.svg")
    save_svg(avatar_svg(1024), master / "avatar.svg")
    save_svg(favicon_scalable(), master / "favicon.svg")
    for name, t in TEMPLATES.items():
        msvg, _ = template_svgs(name, t)
        save_svg(msvg, master / "social" / f"{name}.svg")

    # --- heartbeat
    for theme, nm in (("dark", "heartbeat-orange"), ("light", "heartbeat-orange-600-for-light-surfaces")):
        col = TOK[theme]["mark"]
        for W in (512, 1024, 2048):
            H = round(W * HB_H / HB_W)
            s, tx, ty = fit(HB_D, HB_SW, (0, 0, W, H))
            put_png(png(svg_doc(W, H, mark(col, s, tx, ty))), f"heartbeat/{nm}-{W}w.png", expect={"transparent": True})
        s, tx, ty = fit(HB_D, HB_SW, (0, 0, HB_W * 10, HB_H * 10))
        put_svg(svg_doc(HB_W * 10, HB_H * 10, mark(col, s, tx, ty)), f"heartbeat/{nm}.svg")
    for nm, col in (("heartbeat-charcoal", K), ("heartbeat-ivory", I)):
        s, tx, ty = fit(HB_D, HB_SW, (0, 0, HB_W * 10, HB_H * 10))
        put_svg(svg_doc(HB_W * 10, HB_H * 10, mark(col, s, tx, ty)), f"heartbeat/{nm}.svg")
    lum_im = put_png(luminous_png(4096), "heartbeat/heartbeat-orange-luminous-4096w.png", expect={"transparent": True})

    # --- wordmarks and lockups
    for theme in ("dark", "light"):
        for nm in ("lockup", "lockup-stacked", "wordmark"):
            src = (master / f"{nm}-{theme}-surface.svg").read_text()
            put_svg(src, f"wordmark/{nm}-{theme}-surface.svg")
            for W in (1200, 2400):
                im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=src.encode(), output_width=W))).convert("RGBA")
                put_png(im, f"wordmark/{nm}-{theme}-surface-{W}w.png", expect={"transparent": True})

    # --- avatars
    for N in (2048, 1024, 400):
        put_png(png(avatar_svg(N)), f"avatar/avatar-{N}.png", expect={"opaque": True})
    plat = [("x_profile", "social/x-profile-1024.png", 1024), ("instagram_profile", "social/instagram-profile-1024.png", 1024),
            ("tiktok_profile", "social/tiktok-profile-1024.png", 1024), ("telegram_profile", "social/telegram-profile-1280.png", 1280),
            ("facebook_profile", "social/facebook-profile-320.png", 320), ("linkedin_logo", "social/linkedin-page-logo-400.png", 400),
            ("youtube_profile", "social/youtube-profile-1024.png", 1024), ("nostr_picture", "social/nostr-picture-1024.png", 1024)]
    for sid, rel, N in plat:
        put_png(png(avatar_svg(N)), rel, sid, {"opaque": True})

    # --- favicon
    fav = {n: png(favicon_svg(n, compact=(n <= 24))) for n in (16, 32, 48)}
    for n, im in fav.items():
        put_png(im, f"favicon/favicon-{n}.png", "favicon", {"transparent": True, "size": [n, n]})
    p = export / "favicon/favicon.ico"
    fav[48].save(p, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)], append_images=[fav[16], fav[32]])
    exports.append((p, "favicon", {"ico_sizes": [16, 32, 48]}))
    put_svg(favicon_scalable(), "favicon/favicon.svg", "favicon")

    # --- app icons
    put_png(png(app_icon_svg(180, "apple")), "app-icons/apple-touch-icon-180.png", "apple_touch_icon", {"opaque": True})
    for N in (192, 512):
        put_png(png(app_icon_svg(N, "any")), f"app-icons/icon-any-{N}.png", "pwa_icons", {"transparent": True, "size": [N, N]})
        put_png(png(app_icon_svg(N, "maskable")), f"app-icons/icon-maskable-{N}.png", "pwa_icons", {"opaque": True, "size": [N, N]})
    man = {"name": "Protocol Pulse", "short_name": "Protocol Pulse", "background_color": K, "theme_color": K, "display": "standalone",
           "icons": [{"src": f"/static/img/brand/icon-any-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any"} for n in (192, 512)]
           + [{"src": f"/static/img/brand/icon-maskable-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "maskable"} for n in (192, 512)]}
    (export / "app-icons/site.webmanifest.example.json").write_text(json.dumps(man, indent=1) + "\n")
    exports.append((export / "app-icons/site.webmanifest.example.json", None, {}))

    # --- banners (all text inside the stated or assumed safe area)
    banners = {}

    def put_banner(rel, sid, W, H, safe, band=None, with_lockup=True, jpg=False):
        svg, bb = banner(W, H, safe, with_lockup=with_lockup)
        im = png(svg)
        if jpg:
            p = export / rel
            save_jpg(im, p, 92)
            exports.append((p, sid, {"opaque": True}))
        else:
            put_png(im, rel, sid, {"opaque": True})
        banners[rel] = (im, safe, band, bb)

    put_banner("social/x-header-1500x500.png", "x_header", 1500, 500, (300, 60, 900, 380))
    yb = (2560 - 1544) / 2, (1440 - 423) / 2
    put_banner("social/youtube-banner-2560x1440.png", "youtube_banner", 2560, 1440, (yb[0] + 40, yb[1] + 30, 1544 - 80, 423 - 60), band=(yb[0], yb[1], 1544, 423))
    put_banner("social/facebook-cover-1920x1080.jpg", "facebook_cover", 1920, 1080, (360, 140 + 120, 1200, 800 - 240), band=(0, 140, 1920, 800), jpg=True)
    put_banner("social/linkedin-page-cover-1512x256.png", "linkedin_cover", 1512, 256, (300, 48, 912, 160), with_lockup=False)
    put_banner("social/nostr-banner-1024x768.png", "nostr_banner", 1024, 768, (112, (768 - 341) / 2 + 36, 800, 341 - 72), band=(0, (768 - 341) / 2, 1024, 341))
    put_banner("og/og-default-1200x630.png", "open_graph", 1200, 630, (150, 15 + 80, 900, 600 - 160), band=(0, 15, 1200, 600))

    # --- video watermark
    put_png(png(watermark_svg(512)), "video/watermark-512.png", "youtube_watermark", {"transparent": True, "square": True})

    # --- social layout master previews
    tpl = {}
    for name, t in TEMPLATES.items():
        _, pv = template_svgs(name, t)
        tpl[name] = put_png(png(pv), f"templates/{name}-sample.png", expect={"opaque": True})

    # --- checks against the platform specs
    checks = []
    for p, sid, exp in exports:
        rec = {"path": str(p.relative_to(out)), "bytes": p.stat().st_size, "spec": sid}
        if p.suffix in (".png", ".jpg", ".ico"):
            im = Image.open(p)
            rec["size"] = list(im.size)
            rec["format"] = im.format
            if p.suffix == ".ico":
                rec["ico_sizes"] = sorted(list(s) for s in im.info.get("sizes", []))
            rgba = im.convert("RGBA")
            alpha = np.array(rgba)[..., 3]
            rec["transparent_px"] = int((alpha < 255).sum())
        ok, why = True, []
        sp = specs.get(sid) if sid else None
        if sp and sp.get("export_size") and "size" in rec and sp["id"] not in ("pwa_icons", "favicon"):
            if rec["size"] != sp["export_size"]:
                ok, why = False, why + [f"size {rec['size']} != spec {sp['export_size']}"]
        if exp.get("size") and rec.get("size") != exp["size"]:
            ok, why = False, why + ["size"]
        if sp and sp.get("max_bytes") and rec["bytes"] > sp["max_bytes"]:
            ok, why = False, why + [f"{rec['bytes']} bytes > {sp['max_bytes']}"]
        if sp and sp.get("min_size") and "size" in rec and (rec["size"][0] < sp["min_size"][0] or rec["size"][1] < sp["min_size"][1]):
            ok, why = False, why + ["below minimum size"]
        if exp.get("transparent") and rec.get("transparent_px", 0) == 0:
            ok, why = False, why + ["expected transparency"]
        if exp.get("opaque") and rec.get("transparent_px", 1) != 0:
            ok, why = False, why + ["expected opaque"]
        if exp.get("square") and rec.get("size") and rec["size"][0] != rec["size"][1]:
            ok, why = False, why + ["not square"]
        if exp.get("ico_sizes") and rec.get("ico_sizes") != [[n, n] for n in exp["ico_sizes"]]:
            ok, why = False, why + [f"ico sizes {rec.get('ico_sizes')}"]
        if sp and sp.get("formats") and p.suffix.lower().lstrip(".") not in [x.lower().replace("jpeg", "jpg") for x in sp["formats"]] + (["svg"] if "SVG" in sp["formats"] else []):
            ok, why = False, why + [f"format {p.suffix} not in {sp['formats']}"]
        rec["status"] = sp["status"] if sp else "kit"
        rec["ok"], rec["why"] = ok, why
        checks.append(rec)

    # --- previews (compact JPEG sheets, committed)
    prov = provenance(prev)
    T_d, T_l = TOK["dark"], TOK["light"]
    m_png = lambda col, W=640: png(svg_doc(W, round(W * HB_H / HB_W), mark(col, *fit(HB_D, HB_SW, (0, 0, W, round(W * HB_H / HB_W))))))
    cells = [("master, Protocol Orange on Forest Charcoal", on(m_png(O), K)), ("light surface: orange-600 " + T_l["mark"] + " on Warm Ivory", on(m_png(T_l["mark"]), I)),
             ("transparent PNG (checkerboard)", on(m_png(O), None)), ("luminous, 4096 px, on Forest Charcoal", on(lum_im.resize((640, round(640 * lum_im.height / lum_im.width)), Image.LANCZOS), K)),
             ("compact form, used only at 16 px (shown at 16x, nearest neighbour)", on(fav16_preview(), K)),
             ("video watermark 512 px on mid grey", on(png(watermark_svg(512)), "#808080"))]
    contact("Heartbeat: master, light-surface variant, luminous, compact, watermark", cells, 3, 500,
            note="Every mark derives from brand/master/heartbeat.svg (path copied from the prototypes' #i-logo).").save(prev / "01_heartbeat.jpg", quality=82, optimize=True)
    fcells = []
    for bgname, bg in (("browser tab, light", "#F1F3F4"), ("browser tab, dark", "#35363A")):
        row = Image.new("RGB", (16 * 8 + 32 * 8 + 48 * 8 + 80, 48 * 8 + 20), hex_rgb(bg))
        x = 10
        for n in (16, 32, 48):
            row.paste(on(fav[n], bg).resize((n * 8, n * 8), Image.NEAREST), (x, 10))
            x += n * 8 + 30
        fcells.append((f"favicon 16 / 32 / 48 px at 8x, {bgname}", row))
        actual = Image.new("RGB", (200, 60), hex_rgb(bg))
        for i, n in enumerate((16, 32, 48)):
            actual.paste(on(fav[n], bg), (10 + i * 62, 6))
        fcells.append((f"actual pixels, {bgname}", actual.resize((600, 180), Image.NEAREST)))
    contact("Favicon: transparent orange, ICO 16/32/48, SVG", fcells, 2, 760).save(prev / "02_favicon.jpg", quality=82, optimize=True)
    wcells = []
    for theme, bg in (("dark", K), ("light", I)):
        for nm in ("lockup", "lockup-stacked", "wordmark"):
            src = (master / f"{nm}-{theme}-surface.svg").read_text()
            im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=src.encode(), output_width=640))).convert("RGBA")
            canvas = Image.new("RGBA", (im.width + 120, im.height + 120), hex_rgb(bg) + (255,))
            canvas.alpha_composite(im, (60, 60))
            wcells.append((f"{nm}, {theme} surface", canvas.convert("RGB")))
    contact("Wordmark and lockups: Fraunces SemiBold, outlined; dark and light surfaces", wcells, 3, 500,
            note=f"Dark: Warm Ivory + Protocol Orange. Light: Forest Charcoal + orange-600 {T_l['wm-accent']} (3:1 graphic contrast on ivory).").save(prev / "03_wordmarks.jpg", quality=82, optimize=True)
    av = png(avatar_svg(1024)).convert("RGB")
    acells = [("square avatar 1024 (as uploaded)", av)]
    circ = Image.new("L", (1024, 1024), 0)
    ImageDraw.Draw(circ).ellipse([0, 0, 1023, 1023], fill=255)
    crop = Image.new("RGB", (1024, 1024), hex_rgb("#FFFFFF"))
    crop.paste(av, (0, 0), circ)
    acells.append(("circular crop (Facebook states it crops to a circle)", crop))
    sizes = Image.new("RGB", (1024, 1024), hex_rgb("#FFFFFF"))
    for n, (x, y) in zip((400, 196, 176, 98, 48, 36), ((40, 60), (500, 60), (500, 330), (40, 560), (190, 585), (290, 591))):
        sizes.paste(crop.resize((n, n), Image.LANCZOS), (x, y))
        ImageDraw.Draw(sizes).text((x, y + n + 8), f"{n} px", fill=(60, 60, 60), font=_lf(22))
    acells.append(("circle crop at display sizes 400 / 196 / 176 / 98 / 48 / 36 px", sizes))
    mk = png(app_icon_svg(512, "maskable")).convert("RGB")
    ov = mk.copy()
    dd = ImageDraw.Draw(ov)
    dd.ellipse([512 * 0.1, 512 * 0.1, 512 * 0.9, 512 * 0.9], outline=hex_rgb(GOLD), width=3)
    acells.append(("maskable 512: gold ring = 80 % safe circle", ov))
    rnd = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(rnd).rounded_rectangle([0, 0, 511, 511], radius=115, fill=255)
    ap = png(app_icon_svg(180, "apple")).convert("RGB").resize((512, 512), Image.LANCZOS)
    apm = Image.new("RGB", (512, 512), (255, 255, 255))
    apm.paste(ap, (0, 0), rnd)
    acells.append(("apple-touch-icon 180, shown with a rounded mask (illustration)", apm))
    anyw = on(png(app_icon_svg(512, "any")), "#FFFFFF")
    acells.append(("PWA 'any' 512 on the white backdrop Android uses for non-maskable icons", anyw))
    contact("Avatar and app icons: circle-safe, maskable-safe", acells, 3, 500,
            note="The mark's farthest point sits at 74 % of the avatar's radius, so circular crops never touch it.").save(prev / "04_avatar_icons.jpg", quality=82, optimize=True)
    bcells = []
    for rel, (im, safe, band, bb) in banners.items():
        rgb = im.convert("RGB")
        d = ImageDraw.Draw(rgb)
        lw = max(2, rgb.width // 600)
        if band:
            dashed_rect(d, (band[0], band[1], band[0] + band[2] - 1, band[1] + band[3] - 1), hex_rgb(GOLD), dash=max(10, rgb.width // 120), width=lw)
        dashed_rect(d, (safe[0], safe[1], safe[0] + safe[2], safe[1] + safe[3]), hex_rgb(G), dash=max(8, rgb.width // 160), width=lw)
        bcells.append((rel.split("/")[-1], rgb))
    contact("Social banners and Open Graph: dashed green = text-safe box; dashed gold = platform safe band",
            bcells, 2, 760, note="YouTube: stated safe area (scaled). Facebook: 2.4:1 smartphone band. Nostr: 3:1 band. OG: 2:1 band. X: UNVERIFIED (centred).").save(prev / "05_banners.jpg", quality=82, optimize=True)
    contact("Social layout masters (placeholder copy; the SVG masters keep live text)", [(n, tpl[n].convert("RGB")) for n in TEMPLATES], 4, 380).save(
        prev / "06_social_templates.jpg", quality=82, optimize=True)
    sw_cells = []
    for title, toks in (("Master tokens", list(MASTER_TOKENS.items()) + [("gold (support)", GOLD)]),
                        ("Dark functional", [(k, v) for k, v in T_d.items()]), ("Light functional", [(k, v) for k, v in T_l.items()])):
        n = len(toks)
        im = Image.new("RGB", (1500, 64 * ((n + 5) // 6) + 10), hex_rgb("#FFFFFF"))
        d = ImageDraw.Draw(im)
        for i, (k, v) in enumerate(toks):
            x, y = 10 + (i % 6) * 248, 10 + (i // 6) * 64
            d.rectangle([x, y, x + 52, y + 52], fill=hex_rgb(v), outline=(180, 180, 180))
            d.text((x + 60, y + 6), k, fill=(20, 20, 20), font=_lf(15, True))
            d.text((x + 60, y + 28), v, fill=(70, 70, 70), font=_lf(15))
        sw_cells.append((title, im))
    contact("Colour: master tokens and derived functional variants (contrast in brand/contrast.md)", sw_cells, 1, 1500).save(
        prev / "07_colour.jpg", quality=82, optimize=True)

    # --- motion identity library: owner-supplied originals, never generated. Copied byte for byte into a check folder,
    # verified against motion/REGISTRY.json, and listed in kit.json and MANIFEST.sha256. A master that is missing locally (the .mp4
    # is gitignored) shows up as a difference in --check rather than being skipped silently.
    reg_file = BRAND / "motion" / "REGISTRY.json"
    motion = json.loads(reg_file.read_text())["assets"] if reg_file.exists() else []
    for m in motion:
        src = BRAND / m["path"]
        if src.exists():
            assert sha(src) == m["sha256"], f"motion original changed: {m['path']}"
            if out != BRAND:
                (out / m["path"]).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out / m["path"])
    motion_paths = {m["path"] for m in motion}

    # --- kit record, manifest, archive
    kit = {"master": {"path": "master/heartbeat.svg", "sha256": HB_SHA, "path_d": HB_D, "stroke_width": HB_SW,
                      "stroked_bounds": [round(v, 3) for v in (SX0, SY0, SX1, SY1)],
                      "source": "prototypes/_src/icons.svg #i-logo (first committed 46c0efbaa); identical in icons_d.svg",
                      "source_check": {f: (f'd="{HB_D}"' in (REPO_PROTOTYPES / f).read_text()) for f in ("icons.svg", "icons_d.svg")}},
           "font": {"file": "~/.fonts/Fraunces.ttf", "sha256": FONT_SHA256, "version": f.version, "license": (f.license or "")[:120], "axes": FONT_AXES},
           "renderers": {"cairosvg": cairosvg.__version__, "Pillow": PIL.__version__, "fontTools": fontTools.version, "numpy": np.__version__},
           "small_size": {"favicon_stroke_width": 4.6, "compact_form_at_or_below_px": 24, "compact_d": compact_d(4.6)},
           "provenance": prov, "contrast": {"pairs": len(crow), "pass": sum(r["ok"] for r in crow)},
           "exports": checks, "exports_ok": sum(c["ok"] for c in checks), "exports_total": len(checks),
           "motion_identity": [{k: m[k] for k in ("path", "sha256", "bytes", "classification", "status", "records")} for m in motion]}
    (out / "kit.json").write_text(json.dumps(kit, indent=1) + "\n")
    def listed(p):   # every generated file, the geometry master and the registered motion originals; not docs, tools, manifest or archive
        rel = p.relative_to(out)
        if rel.parts[0] == "motion":
            return p.is_file() and rel.as_posix() in motion_paths
        return (p.is_file() and p.suffix != ".zip" and p.name not in ("MANIFEST.sha256", ".gitignore")
                and rel.parts[0] not in ("tools", "references", "candidates", "fonts", "motion", "canonical")
                and not p.name.startswith(("COMPARE", "COMPARISON", "TYPE_", "TYPOGRAPHY_", "IDENTITY_", "MOTION_", "FINAL_", "CONSOLIDATION_"))
                and (p.suffix != ".md" or p.name == "contrast.md"))
    files = sorted(p for p in out.rglob("*") if listed(p))
    lines = [f"{sha(p)}  {p.relative_to(out).as_posix()}" for p in files]
    (out / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    z = export / "protocol-pulse-brand-kit.zip"
    members = sorted(p for p in out.rglob("*") if p.is_file() and p != z and p.name != ".gitignore"
                     and not {"previews", "candidates", "references", "fonts", "motion", "canonical"} & set(p.relative_to(out).parts)
                     and not p.name.startswith(("COMPARE", "COMPARISON", "TYPE_", "TYPOGRAPHY_", "IDENTITY_", "MOTION_", "FINAL_", "CONSOLIDATION_")))
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in members:
            zi = zipfile.ZipInfo(p.relative_to(out).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            zi.compress_type, zi.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            zf.writestr(zi, p.read_bytes())
    return kit, lines, z


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--check", action="store_true", help="render into a temporary folder and compare with MANIFEST.sha256")
    a = ap.parse_args()
    if a.check:
        want = dict(reversed(l.split("  ", 1)) for l in (BRAND / "MANIFEST.sha256").read_text().splitlines() if l.strip())
        with tempfile.TemporaryDirectory(prefix="brandcheck_", dir=str(Path(tempfile.gettempdir()))) as td:
            out = Path(td)
            (out / "master").mkdir()
            _, lines, _ = run(out)
            got = dict(reversed(l.split("  ", 1)) for l in lines)
        diff = sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))
        print(f"determinism check: {len(got)} files rendered, {len(want)} in the manifest, {len(diff)} differ")
        for k in diff[:20]:
            print("  DIFF", k)
        return 1 if diff else 0
    kit, lines, z = run(BRAND)
    bad = [c for c in kit["exports"] if not c["ok"]]
    print(f"exports: {kit['exports_ok']} of {kit['exports_total']} pass their checks" + ("" if not bad else "; FAIL: " + "; ".join(f"{c['path']} {c['why']}" for c in bad)))
    print(f"contrast: {kit['contrast']['pass']} of {kit['contrast']['pairs']} functional pairings pass")
    print(f"master source check: {kit['master']['source_check']}")
    print(f"provenance: {json.dumps({k: v for k, v in kit['provenance'].items() if k != 'inputs'})}")
    print(f"manifest: {len(lines)} files; archive {z.relative_to(BRAND)} {z.stat().st_size:,} bytes sha256 {sha(z)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
