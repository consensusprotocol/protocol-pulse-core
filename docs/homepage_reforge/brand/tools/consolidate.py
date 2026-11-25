#!/usr/bin/env python3
"""
consolidate.py — the canonical Protocol Pulse brand kit (owner ruling 4, 2026-11-25 16:10 ET; FINAL_ASSET_MANIFEST.md §7).

Writes brand/canonical/ with its own MANIFEST.sha256. The v1 kit (brand/master, brand/export) and the GPT V2 candidate
(brand/candidates/gpt_v2) are only read and stay byte-identical as prior versions.

Sources, each pinned by sha256 in canonical/kit.json:
- GPT V2: the master path; the outlined lockups and wordmarks; the banner layouts; the dimensional signature (copied byte for
  byte). The icon arithmetic (square(), placed(), the 32/48 px stroke, the 16 px compact path) is parsed from GPT's own
  export_brand.py and reproduced with the same float expressions.
- This kit: tokens.json and contrast tables, the social layout geometry (export_brand.TEMPLATES), the tooling.
- brand/fonts/space-grotesk (2.000, OFL): the approved headline face, 600 with ss02 + ss03.
- brand/fonts/inter (4.001, the Latin file Google Fonts serves the site, OFL): kickers, standfirsts and footers in the social samples.

The only changes from GPT V2 as delivered:
- the light-surface orange #A95808 becomes #C17003 (decision 5);
- the three ivory banners lose the 16 % radial tint (ruling 1).
Every other asset is GPT's geometry and colour unchanged.

Usage: python3 consolidate.py           write brand/canonical/
       python3 consolidate.py --check   render into a temporary folder and compare with brand/canonical/MANIFEST.sha256
"""
import argparse
import hashlib
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import cairosvg
import numpy as np
import PIL
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

import export_brand as eb
import identity_checks as ic

BRAND = eb.BRAND
GPT = BRAND / "candidates" / "gpt_v2"
CANON = BRAND / "canonical"
FONTS = BRAND / "fonts"
GS = (GPT / "export_brand.py").read_text()
O, D, I = "#F7931A", "#141C18", "#F6F3EB"
L_GPT, L_CANON = "#A95808", "#C17003"
P = re.search(r"P='([^']+)'", GS).group(1)
SW = int(re.search(r"\bSW=(\d+)", GS).group(1))
GATE, SMALL = (int(v) for v in re.search(r"SW if n>(\d+) else (\d+)", GS).groups())
COMPACT = re.search(r'body\+=f\'(<path d="M\{n\*\.12\}[^\']+)\'', GS).group(1)
assert P == re.search(r' d="([^"]+)"', (GPT / "master/heartbeat-orange.svg").read_text()).group(1), "GPT's script and master disagree"
SG_TTF, SG_SHA = FONTS / "space-grotesk" / "SpaceGrotesk[wght].ttf", "acad6de1fc93436f5c0f1f4137751ef04f1aea3063e7036535970ffcfbd79f72"
IN_WOFF, IN_SHA = FONTS / "inter" / "Inter-latin-gstatic-v20.woff2", "c940764593d0fe5d"   # prefix check; full sha in kit.json
SG_SUBST = {"g": "g.ss02", "y": "y.ss03"}                       # the approved ss02 + ss03 forms
LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,"
         "U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
# PLATFORM_SPECS.md sizes that GPT V2 does not ship (tools/platform_specs.json export_size), same square() composition
PLATFORM_EXTRA = [("x-profile", 1024), ("youtube-profile", 1024), ("facebook-profile", 320), ("telegram-profile", 1280)]
PLATFORM_AVATARS = [("x", 400), ("youtube", 800), ("linkedin", 400), ("facebook", 1024), ("instagram", 1024), ("tiktok", 1024),
                    ("telegram", 1024), ("nostr", 1024)]


def sha(b):
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------- GPT V2 icon arithmetic (same expressions as its script)
def g_mark(color, sw=SW):
    return f'<path d="{P}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'


def g_placed(x, y, w, color=O, sw=SW):
    scale = w / 456
    return f'<g transform="translate({x} {y}) scale({scale}) translate(-22 -88)">{g_mark(color, sw)}</g>'


def g_svg(w, h, body, vb=None):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{vb or f"0 0 {w} {h}"}">{body}</svg>'


def g_square(n, compact=False, back=None, maskable=False):
    body = f'<rect width="{n}" height="{n}" fill="{back}"/>' if back else ''
    if compact:
        # GPT's compact path, its {n*.xx} expressions evaluated as Python formats them (str of the same float product)
        body += re.sub(r"\{n\*(\.\d+)\}", lambda m: str(n * float(m.group(1))), COMPACT).replace("{O}", O)
    else:
        w = n * (.70 if maskable else .76 if back else .90)
        body += g_placed((n - w) / 2, (n - w * 332 / 456) / 2, w, O, SW if n > GATE else SMALL)
    return g_svg(n, n, body)


def render(svg, w=None, h=None):
    return cairosvg.svg2png(bytestring=svg.encode(), output_width=w, output_height=h)


# ----------------------------------------------------------------------------------------- text faces for the samples
class TFace(eb.Face):
    """eb.Face over any pinned font: instanced at `axes`, single substitutions applied in the cmap, GPOS kern from eb.Face."""

    def __init__(self, path, sha_prefix, axes, subst=None):
        data = path.read_bytes()
        assert sha(data).startswith(sha_prefix), f"{path}: sha256 changed"
        src = TTFont(io.BytesIO(data))
        self.version, self.license = src["name"].getDebugName(5), src["name"].getDebugName(13)
        self.f = instancer.instantiateVariableFont(src, dict(axes))
        self.upm = self.f["head"].unitsPerEm
        self.cmap = dict(self.f.getBestCmap())
        for ch, g in (subst or {}).items():
            assert g in self.f.getGlyphOrder(), g
            self.cmap[ord(ch)] = g
        self.gs, self.hmtx = self.f.getGlyphSet(), self.f["hmtx"]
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


def text_el(face, text, size, x, y, fill, tracking=0.0):
    d, w = face.path(text, size, x, y, tracking)
    return f'<path d="{d}" fill="{fill}"/>', w


def wrap(face, text, size, width, tracking=0.0):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if cur and face.layout(t, size, tracking)[2] > width:
            lines.append(cur)
            cur = word
        else:
            cur = t
    return lines + ([cur] if cur else [])


def track(px):
    """The approved tracking ramp (em): -0.025 at 56 px to 0 at 17 px, linear between the recommendation's anchors."""
    a = ((17, 0.0), (23, -0.008), (36, -0.016), (56, -0.025))
    if px <= a[0][0]:
        return 0.0
    for (p0, t0), (p1, t1) in zip(a, a[1:]):
        if px <= p1:
            return t0 + (t1 - t0) * (px - p0) / (p1 - p0)
    return a[-1][1]


# ------------------------------------------------------------------------------------------------------ lockup group
def lockup_inner(theme):
    s = (GPT / f"master/lockup-horizontal-{theme}-surface.svg").read_text()
    inner = s[s.index(">") + 1:s.rindex("</svg>")]
    return inner.replace(L_GPT, L_CANON) if theme == "light" else inner


def lockup_group(theme, F, x, top):
    """GPT's horizontal lockup (built at type size 100, mark box at 28, 38) placed with its mark's top-left at (x, top)."""
    k = F / 100
    return f'<g transform="translate({x - 28 * k:.3f} {top - 38 * k:.3f}) scale({k})">{lockup_inner(theme)}</g>'


# ---------------------------------------------------------------------------------------------------- social masters
SAMPLE = dict(kicker="KICKER · TOPIC", head="Headline placeholder: up to four lines in Space Grotesk SemiBold",
              stand="Standfirst placeholder: one or two sentences that say why the story matters.", foot="protocolpulse.io")


def template_svgs(name, t, sg, inter, inter_k):
    T = eb.TOK[t["theme"]]
    lx, ly, lF = t["lock"]
    kx, ky, kF = t["kicker"]
    hx, hy, hF, hw, hmax, hlh = t["head"]
    fx, fy, fF = t["foot"]
    kick_col = T["accent"] if t["theme"] == "dark" else T["text-2"]
    lock = lockup_group(t["theme"], lF, lx, ly)
    rule = f'<rect x="{t["margin"]}" y="{fy - fF * 2.2:.0f}" width="{t["W"] - 2 * t["margin"]}" height="2" fill="{T["line-strong"]}"/>'
    hs = "font-family=\"'Space Grotesk', 'Space Grotesk Fallback', Arial, sans-serif\" font-weight=\"600\" style=\"font-feature-settings:'ss02','ss03'\""
    ins = "font-family=\"Inter, Arial, sans-serif\""
    tr = track(hF)
    live = [f'<text id="kicker" x="{kx}" y="{ky}" {ins} font-weight="700" font-size="{kF}" letter-spacing="{kF * 0.14:.1f}" fill="{kick_col}">{SAMPLE["kicker"]}</text>',
            f'<text id="headline" x="{hx}" y="{hy + sg.cap * hF:.1f}" {hs} font-size="{hF}" letter-spacing="{tr * hF:.2f}" fill="{T["text"]}" '
            f'data-wrap-width="{hw}" data-max-lines="{hmax}" data-line-height="{hlh}">Headline placeholder</text>',
            f'<text id="footer" x="{fx}" y="{fy}" {ins} font-weight="500" font-size="{fF}" fill="{T["text-2"]}">{SAMPLE["foot"]}</text>']
    prev = [text_el(inter_k, SAMPLE["kicker"], kF, kx, ky, kick_col, 0.14)[0]]
    y = hy + sg.cap * hF
    for ln in wrap(sg, SAMPLE["head"], hF, hw, tr)[:hmax]:
        prev.append(text_el(sg, ln, hF, hx, y, T["text"], tr)[0])
        y += hF * hlh
    if t["stand"]:
        sx, sF, sw_, smax, slh = t["stand"]
        y += sF * 0.6
        live.append(f'<text id="standfirst" x="{sx}" y="{y:.1f}" {ins} font-weight="400" font-size="{sF}" fill="{T["text-2"]}" '
                    f'data-wrap-width="{sw_}" data-max-lines="{smax}" data-line-height="{slh}">Standfirst placeholder</text>')
        for ln in wrap(inter, SAMPLE["stand"], sF, sw_)[:smax]:
            prev.append(text_el(inter, ln, sF, sx, y, T["text-2"])[0])
            y += sF * slh
    prev.append(text_el(inter, SAMPLE["foot"], fF, fx, fy, T["text-2"])[0])
    guides = "".join(f'<rect x="{a}" y="{b}" width="{c}" height="{d}" fill="none" stroke="{T["negative"]}" stroke-dasharray="12 8"/>'
                     for a, b, c, d in t.get("zones", []))
    guide_g = (f'<g id="guides" style="display:none"><rect x="{t["margin"]}" y="{t["margin"]}" width="{t["W"] - 2 * t["margin"]}" '
               f'height="{t["H"] - 2 * t["margin"]}" fill="none" stroke="{T["negative"]}" stroke-dasharray="12 8"/>{guides}</g>')
    master = eb.svg_doc(t["W"], t["H"], lock + rule + "".join(live) + guide_g, bg=T["bg"], title=f"Protocol Pulse social layout master: {name}")
    preview = eb.svg_doc(t["W"], t["H"], lock + rule + "".join(prev), bg=T["bg"])
    return master, preview


# ------------------------------------------------------------------------------------------------------- web font
def webfont():
    f = TTFont(SG_TTF, lazy=False, recalcTimestamp=False)
    opts = subset.Options()
    opts.flavor, opts.hinting = "woff2", False
    opts.layout_features = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "case", "lnum", "tnum", "ss02", "ss03"]
    uni = []
    for part in LATIN.split(","):
        a, _, b = part[2:].partition("-")
        uni += list(range(int(a, 16), int(b or a, 16) + 1))
    s = subset.Subsetter(opts)
    s.populate(unicodes=uni)
    s.subset(f)
    f = instancer.instantiateVariableFont(f, {"wght": 600})
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return buf.getvalue()


# ------------------------------------------------------------------------------------------------------------ build
def build(out):
    files = {}                                   # relative path -> bytes

    def put(rel, data):
        files[rel] = data.encode() if isinstance(data, str) else data

    VB = "22 88 456 332"
    for name, c in (("orange", O), ("charcoal", D), ("ivory", I), ("light-surface", L_CANON)):
        s = g_svg(456, 332, g_mark(c), VB)
        put(f"master/heartbeat-{name}.svg", s)
        for w in (512, 1024, 2048, 4096):
            put(f"logos/heartbeat-{name}-{w}.png", render(s, w, round(w * 332 / 456)))
    put("master/heartbeat.svg", files["master/heartbeat-orange.svg"])
    put("master/heartbeat-compact.svg", g_square(100, compact=True))
    for kind, (w, h) in (("lockup-horizontal", (2000, 360)), ("lockup-stacked", (2000, 1360)), ("wordmark", (1600, 310))):
        for theme in ("dark", "light"):
            s = (GPT / f"master/{kind}-{theme}-surface.svg").read_text()
            s = s.replace(L_GPT, L_CANON) if theme == "light" else s
            put(f"master/{kind}-{theme}-surface.svg", s)
            put(f"master/{kind}-{theme}-surface.png", render(s, w, h))
    fav = {}
    for n in (16, 32, 48, 64, 96, 128, 180, 192, 256, 512):
        put(f"web/favicon-{n}.png", render(g_square(n, n == 16)))
        fav[n] = Image.open(io.BytesIO(files[f"web/favicon-{n}.png"]))
    put("web/favicon.svg", g_square(64))
    ico = io.BytesIO()
    fav[48].save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48)], append_images=[fav[16], fav[32]])
    put("web/favicon.ico", ico.getvalue())
    for n in (180, 192, 512):
        put(f"web/icon-{n}.png", render(g_square(n, back=D)))
        put(f"web/icon-maskable-{n}.png", render(g_square(n, back=D, maskable=True)))
    put("web/site.webmanifest", json.dumps({"name": "Protocol Pulse", "short_name": "Protocol Pulse", "theme_color": D, "background_color": D,
        "display": "standalone", "icons": [{"src": f"icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "any"} for n in (192, 512)] +
        [{"src": f"icon-maskable-{n}.png", "sizes": f"{n}x{n}", "type": "image/png", "purpose": "maskable"} for n in (192, 512)]}, indent=1) + "\n")
    for c, n in ((O, "orange"), (I, "ivory"), (D, "charcoal")):
        put(f"web/watermark-{n}.png", render(g_svg(456, 332, g_mark(c), VB), 1024, 746))
    for n in (400, 800, 1024, 2048):
        put(f"avatars/avatar-flat-{n}.png", render(g_square(n, back=D)))
    for name, n in PLATFORM_AVATARS:
        put(f"avatars/{name}-profile-{n}.png", render(g_square(n, back=D)))
    for name, n in PLATFORM_EXTRA:
        put(f"platform/{name}-{n}.png", render(g_square(n, back=D)))
    put("platform/youtube-watermark-512.png", render(g_square(512)))     # square, transparent, canonical stroke
    for p in sorted((GPT / "banners").glob("*.svg")):
        s = p.read_text()
        if "ivory" in p.name:
            s2 = re.sub(r'<radialGradient id="sun">.*?</radialGradient>', "", s)
            s2 = re.sub(r'<ellipse[^>]*fill="url\(#sun\)"/>', "", s2).replace(L_GPT, L_CANON)
            assert s2 != s and "#sun" not in s2 and L_GPT not in s2, p.name
            s = s2
        w, h = (int(v) for v in re.search(r'viewBox="0 0 (\d+) (\d+)"', s).groups())
        put(f"banners/{p.name}", s)
        put(f"banners/{p.stem}.png", render(s, w, h))
    for p in sorted((GPT / "signature").glob("*.png")) + [GPT / "avatars/OPTIONAL-dimensional-avatar-2048.png"]:
        put(f"signature/{p.name}", p.read_bytes())
    sg = TFace(SG_TTF, SG_SHA[:16], {"wght": 600}, SG_SUBST)
    inter, inter_k = TFace(IN_WOFF, IN_SHA, {"wght": 400}), TFace(IN_WOFF, IN_SHA, {"wght": 700})
    for name, t in eb.TEMPLATES.items():
        m, pv = template_svgs(name, t, sg, inter, inter_k)
        put(f"social/{name}.svg", m)
        put(f"social/{name}-sample.png", render(pv))
    put("fonts/space-grotesk-600-latin.woff2", webfont())
    put("fonts/OFL-SpaceGrotesk.txt", (FONTS / "space-grotesk/OFL.txt").read_bytes())
    put("tokens.json", (BRAND / "tokens.json").read_bytes())
    put("contrast.md", (BRAND / "contrast.md").read_bytes())
    checks = run_checks(files)
    put("previews/C01_identity.jpg", sheet_identity(files))
    put("previews/C02_favicons_icons.jpg", sheet_icons(files))
    put("previews/C03_banners.jpg", sheet_banners(files))
    put("previews/C04_social_masters.jpg", sheet_social(files))
    kit = {"ruling": "owner ruling 4, 2026-11-25 16:10 ET; FINAL_ASSET_MANIFEST.md section 7",
           "sources": {"gpt_v2_master": {"path": "candidates/gpt_v2/master/heartbeat-orange.svg", "sha256": sha((GPT / "master/heartbeat-orange.svg").read_bytes())},
                       "gpt_v2_script": {"path": "candidates/gpt_v2/export_brand.py", "sha256": sha(GS.encode())},
                       "space_grotesk": {"path": "fonts/space-grotesk/SpaceGrotesk[wght].ttf", "sha256": sha(SG_TTF.read_bytes()), "version": sg.version},
                       "inter": {"path": "fonts/inter/Inter-latin-gstatic-v20.woff2", "sha256": sha(IN_WOFF.read_bytes()), "version": inter.version,
                                 "served_by": "https://fonts.gstatic.com/s/inter/v20/UcC73FwrK3iLTeHuS_nVMrMxCp50SjIa1ZL7W0Q5nw.woff2"},
                       "tokens": {"path": "tokens.json", "sha256": sha((BRAND / "tokens.json").read_bytes())}},
           "geometry": {"path_d": P, "viewBox": VB, "stroke": SW, "small_stroke_up_to_px": GATE, "small_stroke": SMALL,
                        "compact_px": 16, "compact_stroke_of_size": 0.095},
           "changes_from_gpt_v2": ["light-surface orange #A95808 -> #C17003 (decision 5)", "ivory banners: 16 % radial tint removed (ruling 1)"],
           "renderers": {"cairosvg": cairosvg.__version__, "Pillow": PIL.__version__, "numpy": np.__version__},
           "checks": checks}
    put("kit.json", json.dumps(kit, indent=1) + "\n")
    if out.exists():
        shutil.rmtree(out)
    for rel, data in files.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(data)
    lines = [f"{sha(files[r])}  {r}" for r in sorted(files)]
    (out / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    return files, lines, kit


# ------------------------------------------------------------------------------------------------------------ checks
def run_checks(files):
    c = {}
    # G9 fidelity: every rendered asset with a GPT V2 counterpart, compared pixel for pixel
    pairs = {**{f"logos/{p.name}": p for p in (GPT / "logos").glob("*.png")}, **{f"web/{p.name}": p for p in (GPT / "web").glob("*.png")},
             **{f"avatars/{p.name}": p for p in (GPT / "avatars").glob("*.png") if not p.name.startswith("OPTIONAL")},
             **{f"master/{p.name}": p for p in (GPT / "master").glob("*.png")}, **{f"banners/{p.name}": p for p in (GPT / "banners").glob("*.png")}}
    fid = []
    for rel, gp in sorted(pairs.items()):
        if rel not in files:
            fid.append({"file": rel, "missing": True})
            continue
        a = np.asarray(Image.open(io.BytesIO(files[rel])).convert("RGBA")).astype(int)
        b = np.asarray(Image.open(gp).convert("RGBA")).astype(int)
        if a.shape != b.shape:
            fid.append({"file": rel, "size_mismatch": [a.shape[:2], b.shape[:2]]})
            continue
        changed = ("light-surface" in rel) or ("ivory" in rel and rel.startswith("banners/"))
        ink_a, ink_b = a[..., 3] > 127, b[..., 3] > 127
        if a[..., 3].min() == 255:                   # opaque: compare structure by difference from the corner colour
            ink_a = np.abs(a[..., :3] - a[2, 2, :3]).sum(axis=2) > 60
            ink_b = np.abs(b[..., :3] - b[2, 2, :3]).sum(axis=2) > 60
        iou = float((ink_a & ink_b).sum() / max(1, (ink_a | ink_b).sum()))
        d = np.abs(a - b)
        fid.append({"file": rel, "changed_by_ruling": changed, "identical_pixels": bool(d.max() == 0), "max_abs_diff": int(d.max()),
                    "mean_abs_diff": round(float(d.mean()), 4), "ink_iou": round(iou, 4),
                    "pixels_over_8_share": round(float((d.max(axis=2) > 8).mean()), 6)})
    c["fidelity"] = fid
    # proof that the SVG changes are exactly the documented ones
    proof = []
    for rel in sorted(r for r in files if r.endswith(".svg") and (r.startswith("banners/") or r.startswith("master/lockup") or r.startswith("master/wordmark"))):
        g = (GPT / rel).read_text()
        exp = g
        if "light" in rel or "ivory" in rel:
            exp = re.sub(r'<ellipse[^>]*fill="url\(#sun\)"/>', "", re.sub(r'<radialGradient id="sun">.*?</radialGradient>', "", g)) if "ivory" in rel else g
            exp = exp.replace(L_GPT, L_CANON)
        proof.append({"file": rel, "equals_gpt_with_documented_changes_only": exp == files[rel].decode()})
    c["svg_change_proof"] = proof
    # G10 contrast on the actual surfaces of the canonical banners, and rule elements
    marks, rules = [], []
    for rel in sorted(r for r in files if r.startswith("banners/") and r.endswith(".svg")):
        s = files[rel].decode()
        w, h = (int(v) for v in re.search(r'viewBox="0 0 (\d+) (\d+)"', s).groups())
        col = L_CANON if "ivory" in rel else O
        r = ic.mark_pixels_contrast(s, col, (col,), w, h)
        marks.append({"file": rel, "colour": col, "min": r[col]["min"], "median": r[col]["median"], "need": 3.0, "pass": r[col]["min"] >= 3.0,
                      "pixels": r["pixels"], "tint": "#sun" in s})
        rules.append({"file": rel, "line_elements": len(re.findall(r"<line\b", s)),
                      "thin_rects": len([t for t in re.findall(r"<rect\b[^>]*>", s) if (m := re.search(r'height="([\d.]+)"', t)) and float(m.group(1)) <= 6])})
    c["banner_mark_contrast"] = marks
    c["banner_rule_elements"] = rules
    c["site_pairs"] = ic.site_pairs()
    c["webfont_bytes"] = len(files["fonts/space-grotesk-600-latin.woff2"])
    return c


# ------------------------------------------------------------------------------------------------------------ sheets
def _im(b):
    return Image.open(io.BytesIO(b)).convert("RGBA")


def _jpg(im):
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
    return buf.getvalue()


def _fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    return im


def sheet_identity(f):
    cells = []
    for rel, bg in (("logos/heartbeat-orange-1024.png", D), ("logos/heartbeat-light-surface-1024.png", I), ("master/lockup-horizontal-dark-surface.png", D),
                    ("master/lockup-horizontal-light-surface.png", I), ("master/lockup-stacked-dark-surface.png", D), ("master/lockup-stacked-light-surface.png", I)):
        cells.append((rel, eb.on(_fit(_im(f[rel]), 700, 300), bg)))   # RGB
    return _jpg(eb.contact("Canonical identity: GPT V2 heartbeat and lockups (light surfaces in #C17003)", cells, 2, 760))


def sheet_icons(f):
    cells = []
    for n in (16, 32, 48):
        z = 192 // n
        cells.append((f"favicon {n} px, actual pixels x{z}, light and dark tab",
                      _pair(_im(f[f"web/favicon-{n}.png"]).resize((n * z, n * z), Image.NEAREST)).convert("RGB")))
    for rel in ("web/icon-512.png", "web/icon-maskable-512.png", "avatars/avatar-flat-1024.png"):
        cells.append((rel, _fit(_im(f[rel]), 300, 300).convert("RGB")))
    return _jpg(eb.contact("Favicons: 16 compact, 32/48 stroke 29, larger canonical 20; app icons and avatar", cells, 3, 460))


def _pair(im):
    out = Image.new("RGBA", (im.width * 2 + 24, im.height + 8), (60, 60, 60, 255))
    for i, bg in enumerate(("#FFFFFF", "#202124")):
        out.alpha_composite(eb.on(im, bg).convert("RGBA"), (i * (im.width + 24), 4))
    return out


def sheet_banners(f):
    cells = [(rel, _fit(_im(f[rel]), 900, 300).convert("RGB")) for rel in sorted(r for r in f if r.startswith("banners/") and r.endswith(".png"))
             if any(k in rel for k in ("open-graph", "x-header", "youtube"))]
    return _jpg(eb.contact("Banners: GPT V2 corrected layouts; ivory variants in #C17003 without the radial tint (ruling 1)", cells, 2, 940))


def sheet_social(f):
    cells = [(rel, _fit(_im(f[rel]), 420, 560).convert("RGB")) for rel in sorted(r for r in f if r.startswith("social/") and r.endswith(".png"))]
    return _jpg(eb.contact("Social layout masters (this kit's layouts) with the GPT V2 lockup; headlines Space Grotesk 600, labels Inter", cells, 4, 440))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        want = dict(reversed(l.split("  ", 1)) for l in (CANON / "MANIFEST.sha256").read_text().splitlines() if l.strip())
        with tempfile.TemporaryDirectory(prefix="canoncheck_") as td:
            _, lines, _ = build(Path(td) / "canonical")
        got = dict(reversed(l.split("  ", 1)) for l in lines)
        diff = sorted(k for k in set(want) | set(got) if want.get(k) != got.get(k))
        print(f"canonical determinism check: {len(got)} files rendered, {len(want)} in the manifest, {len(diff)} differ")
        for k in diff[:20]:
            print("  DIFF", k)
        return 1 if diff else 0
    files, lines, kit = build(CANON)
    ch = kit["checks"]
    fid = ch["fidelity"]
    same = sum(1 for x in fid if x.get("identical_pixels"))
    print(f"canonical: {len(lines)} files in brand/canonical/MANIFEST.sha256")
    print(f"fidelity: {len(fid)} assets with a GPT V2 counterpart; {same} pixel-identical; min ink IoU {min(x.get('ink_iou', 0) for x in fid):.4f}; "
          f"problems: {[x['file'] for x in fid if x.get('missing') or x.get('size_mismatch')]}")
    print(f"svg change proof: {sum(p['equals_gpt_with_documented_changes_only'] for p in ch['svg_change_proof'])} of {len(ch['svg_change_proof'])}")
    print("banner marks:", [(m["file"].split("/")[1], m["colour"], m["min"], m["pass"]) for m in ch["banner_mark_contrast"]])
    print(f"webfont: {ch['webfont_bytes']} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
