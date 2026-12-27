#!/usr/bin/env python3
"""
type_compare.py — display-typography comparison for "Intelligent Optimism" (owner + GPT art direction, 2026-11-25).
Comparison only: no font is added to prototype E or to any page. The candidate TTFs stay in brand/fonts/candidates/
(local; brand/fonts/CANDIDATES.md records URL, version, licence and sha256).

For each display candidate (Space Grotesk, Sora, Manrope and IBM Plex Sans from the official google/fonts files, and Inter
with optical sizing as Google Fonts serves it), the sheets set the same content at E's real CSS sizes:
- the nav lockup (GPT V2, locked) at 24 and 22 px, beside the same words set in the candidate;
- desktop hero 56 px (the maximum of E's clamp) with the brand line at 20 px;
- mobile hero 28 px with the brand line at 15 px, in a 390 px frame;
- lead headline 36 / 23 px and list headline 21 / 17 px.
They also show Fraunces (feature headline, Library caption), Inter (standfirst, metadata) and JetBrains Mono (figures),
on Forest Charcoal and on Warm Ivory. Headlines, filing times and figures come from E's development snapshot
(prototypes/_data/snapshot.json), labelled as a snapshot on the sheets.

Measures:
- Latin WOFF2 subsets made here with fontTools, and the bytes Google Fonts serves for the same requests (in Chromium);
- glyph metrics (x-height, stem);
- line counts at the real sizes, read in the browser;
- the font faces the browser actually loaded;
- metric-compatible fallback overrides against Liberation Sans Bold (Arial's metrics).
Writes brand/previews/TYPE_01_comparison_dark.jpg, TYPE_02_comparison_light.jpg and brand/TYPE_metrics.json.
Usage: python3 type_compare.py
"""
import base64
import datetime as dt
import io
import json
import math
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BRAND = HERE.parent
ROOT = BRAND.parent
FONTS = BRAND / "fonts" / "candidates"
GPT = BRAND / "candidates" / "gpt_v2"
PREV = BRAND / "previews"
SNAP = ROOT / "prototypes" / "_data" / "snapshot.json"
LIB_BOLD = Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")
ET = ZoneInfo("America/New_York")
GF = "https://fonts.googleapis.com/css2?family="
LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,"
         "U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")      # Google Fonts' "latin" unicode-range
BASE_FEATURES = ["kern", "liga", "calt", "ccmp", "locl", "mark", "mkmk", "case", "lnum", "tnum"]
WIDTH_SAMPLE = "The future is happening. Money. Technology. Freedom. UniCredit's Bitcoin Bond: A Game of Patience in Italy"

# E's real sizes in px: prototypes/_src/E.html inline style (.hero h1, .tagline, .lc h3, .rows h3, .ps__title, .shelf .cap,
# each with its max-width:900px override) and core_e.css (.brand .lockup 24 px; 22 px on mobile).
S = dict(nav_d=24, nav_m=22, hero_d=56, hero_m=28, brand_d=20, brand_m=15, lead_d=36, lead_m=23, list_d=21, list_m=17,
         feature=26, library=14)

# Each candidate at the weight that gives comparable colour (stem / x-height; see TYPE_metrics.json): Manrope's 600 is
# visibly lighter than the others, so it is shown at 700. Tracking is interpolated between the (px, em) anchors.
CANDS = [
    dict(key="space-grotesk", label="Space Grotesk 2.000", file="spacegrotesk/SpaceGrotesk[wght].ttf", gf="Space+Grotesk",
         weight=600, ffs="'ss02','ss03'", feat_note="ss02 + ss03 (conventional g and y)", keep=["ss02", "ss03"],
         track=((17, 0.0), (23, -0.008), (36, -0.016), (56, -0.025))),
    dict(key="sora", label="Sora 2.000", file="sora/Sora[wght].ttf", gf="Sora", weight=600, ffs="normal",
         feat_note="default forms", keep=[], track=((17, -0.005), (23, -0.015), (36, -0.025), (56, -0.035))),
    dict(key="manrope", label="Manrope 4.505", file="manrope/Manrope[wght].ttf", gf="Manrope", weight=700, ffs="normal",
         feat_note="default forms; 700 because its 600 is lighter than the others", keep=[],
         track=((17, 0.0), (23, -0.01), (36, -0.02), (56, -0.03))),
    dict(key="ibm-plex-sans", label="IBM Plex Sans 3.201", file="ibmplexsans/IBMPlexSans[wdth,wght].ttf", gf="IBM+Plex+Sans",
         weight=600, ffs="normal", feat_note="default forms; width axis 100", keep=[], extra={"wdth": 100},
         track=((17, 0.0), (23, -0.005), (36, -0.012), (56, -0.02))),
    dict(key="inter-tuned", label="Inter, tuned (Google Fonts Inter, optical size following the px size: Display cut from 32 px)",
         file=None, gf="Inter", weight=600, ffs="normal", feat_note="font-optical-sizing auto (opsz 14-32)", keep=[],
         track=((17, -0.01), (23, -0.014), (36, -0.018), (56, -0.022))),
]
THEMES = {
    "dark": dict(bg="#141C18", surface="#1E2621", surface2="#282F2B", line="#343A36", line_strong="#717873", text="#F6F3EB",
                 text2="#A4B8AD", text3="#8A9A91", accent="#F7931A", mark="#F7931A", caution="#F8C15C"),
    "light": dict(bg="#F6F3EB", surface="#FBFAF7", surface2="#ECE9E2", line="#D9D7D0", line_strong="#9AA39D", text="#141C18",
                  text2="#3F5047", text3="#5A6C62", accent="#995802", mark="#C17003", caution="#886101"),
}


def track(c, px):
    a = c["track"]
    if px <= a[0][0]:
        return a[0][1]
    for (p0, t0), (p1, t1) in zip(a, a[1:]):
        if px <= p1:
            return round(t0 + (t1 - t0) * (px - p0) / (p1 - p0), 4)
    return a[-1][1]


def snapshot():
    """Headlines, filing times and figures from E's development snapshot, formatted as E formats them."""
    s = json.loads(SNAP.read_text())
    arts = {str(a["id"]): a for a in s["site"]["articles"]}
    stamp = lambda iso: (lambda t: f"{t:%b} {t.day}, {t:%H:%M} ET")(
        dt.datetime.fromisoformat(iso).replace(tzinfo=dt.timezone.utc).astimezone(ET))
    m = s["mempool"]
    usd, usd24 = m["prices"]["USD"], m["price_24h"]["prices"][0]["USD"]
    chg = (usd - usd24) / usd24 * 100
    return {"captured_et": s["captured_at_et"],
            "lead": (arts["3877"]["title"], stamp(arts["3877"]["published_at_utc"])),
            "list": (arts["3875"]["title"], stamp(arts["3875"]["published_at_utc"])),
            "price": f"${usd:,}", "change": f"{'▲' if chg >= 0 else '▼'} {abs(chg):.1f}%", "block": f"{m['blocks'][0]['height']:,}",
            "fee": f"{m['fees']['fastestFee']} sat/vB", "hash": f"{m['hashrate_1m']['currentHashrate'] / 1e18:,.0f} EH/s"}


def latin_unicodes():
    out = []
    for part in LATIN.split(","):
        a, _, b = part[2:].partition("-")
        out += list(range(int(a, 16), int(b or a, 16) + 1))
    return out


def load(src):
    # recalcTimestamp=False: head.modified would otherwise take the clock time and change the compressed bytes run to run
    return TTFont(io.BytesIO(src) if isinstance(src, bytes) else src, lazy=False, recalcTimestamp=False)


def woff2_size(src, limits, keep=()):
    """Subset the full variable font first (fontTools needs the complete gvar), then instance or limit the axes."""
    f = load(src)
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.hinting = False
    opts.layout_features = BASE_FEATURES + list(keep)
    s = subset.Subsetter(opts)
    s.populate(unicodes=latin_unicodes())
    s.subset(f)
    f = instancer.instantiateVariableFont(f, limits)
    f.flavor = "woff2"
    buf = io.BytesIO()
    f.save(buf)
    return len(buf.getvalue())


def instance_bytes(src, limits):
    buf = io.BytesIO()
    instancer.instantiateVariableFont(load(src), limits).save(buf)
    return buf.getvalue()


def glyph_metrics(ttf_bytes):
    f = TTFont(io.BytesIO(ttf_bytes))
    upm = f["head"].unitsPerEm
    px = 400
    font = ImageFont.truetype(io.BytesIO(ttf_bytes), px)
    im = Image.new("L", (2 * px, 2 * px), 0)
    ImageDraw.Draw(im).text((px // 4, px // 4), "n", font=font, fill=255)
    a = np.asarray(im) > 127
    ys, _ = np.where(a)
    row = a[ys.min() + int((ys.max() - ys.min()) * 0.6)]
    x0 = int(np.argmax(row))
    stem = (x0 + int(np.argmin(row[x0:])) - x0) / px
    xh = f["OS/2"].sxHeight / upm
    return {"x_height_em": round(xh, 3), "cap_height_em": round(f["OS/2"].sCapHeight / upm, 3), "n_stem_em": round(stem, 3),
            "stem_per_x_height": round(stem / xh, 3), "hhea_ascent_em": round(f["hhea"].ascent / upm, 3),
            "hhea_descent_em": round(-f["hhea"].descent / upm, 3)}


def fallback(ttf_bytes):
    """size-adjust and ascent/descent overrides that make Liberation Sans Bold / Arial Bold occupy the candidate's space."""
    f, fb = TTFont(io.BytesIO(ttf_bytes)), TTFont(LIB_BOLD)

    def adv(ft):
        cm, hm = ft.getBestCmap(), ft["hmtx"]
        return sum(hm[cm[ord(c)]][0] for c in WIDTH_SAMPLE if ord(c) in cm) / ft["head"].unitsPerEm
    r = adv(f) / adv(fb)
    upm = f["head"].unitsPerEm
    return {"size_adjust": f"{r * 100:.1f}%", "ascent_override": f"{f['hhea'].ascent / upm / r * 100:.1f}%",
            "descent_override": f"{-f['hhea'].descent / upm / r * 100:.1f}%", "line_gap_override": "0%"}


def gpt_lockup_uri(theme):
    """GPT V2's horizontal lockup with its viewBox tightened to the drawing. On Warm Ivory its #A95808 is shown as #C17003,
    the light-surface mark colour locked on 2026-11-25 (the file itself is untouched)."""
    import cairosvg
    src = (GPT / f"master/lockup-horizontal-{theme}-surface.svg").read_text()
    if theme == "light":
        src = src.replace("#A95808", "#C17003")
    m = re.search(r'viewBox="([\d.\s-]+)"', src)
    x0, y0, w, h = (float(v) for v in m.group(1).split())
    im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=src.encode(), output_width=int(w)))).convert("RGBA")
    ys, xs = np.where(np.asarray(im)[..., 3] > 8)
    vb = f'viewBox="{x0 + xs.min() - 1} {y0 + ys.min() - 1} {xs.max() - xs.min() + 3} {ys.max() - ys.min() + 3}"'
    tight = re.sub(r'(<svg[^>]*?) width="[\d.]+" height="[\d.]+"', r"\1", src.replace(m.group(0), vb, 1), count=1)
    return "data:image/svg+xml;base64," + base64.b64encode(tight.encode()).decode()


CSS = """
*{box-sizing:border-box}
body{margin:0;width:2000px;background:%bg%;color:%text%;font-family:'Inter',sans-serif;font-optical-sizing:none;-webkit-font-smoothing:antialiased}
header{padding:28px 40px 4px}header h1{margin:0;font:700 30px/1.2 'Inter';letter-spacing:-.01em}
header p{margin:8px 0 0;font:500 15px/1.5 'Inter';color:%text2%}
.cand{margin:20px 40px 0;padding:16px 0 26px;border-top:2px solid %mark%}
.tag{font:500 14.5px/1.5 'Inter';color:%text2%;margin-bottom:12px}.tag b{color:%text%;font-weight:700}
.row{display:grid;grid-template-columns:1fr 390px;gap:48px;align-items:start}
.nav{display:flex;flex-wrap:wrap;gap:14px 32px;align-items:center;padding:10px 16px;border:1px solid %line%;border-radius:8px;background:%surface%}
.nav>div{display:flex;align-items:center;gap:10px}.lbl{font:500 11.5px/1.25 'Inter';color:%text3%;letter-spacing:.02em}
.ref{display:block;width:auto}
.lk{display:inline-flex;align-items:center;gap:.42em;line-height:1;white-space:nowrap}
.wm b{font-weight:700;color:%text%}.wm i{font-style:normal;font-weight:700;color:%mark%}.hb{height:1.28em;width:auto;color:%mark%}
.strip,.mstrip{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;font:600 11.5px/1.2 'Inter';color:%text2%}
.strip{margin-top:12px;padding:9px 14px;border:1px solid %line%;border-radius:6px}
.k{letter-spacing:.06em;text-transform:uppercase}.num{font:600 13.5px/1.2 'JetBrains Mono';color:%text%;font-variant-numeric:tabular-nums}
.chg{font:600 12.5px/1.2 'JetBrains Mono';color:%text2%}
.snap{margin-left:auto;display:inline-flex;align-items:center;padding:3px 8px;border:1px solid %caution%;border-radius:999px;font:600 10.5px/1.2 'Inter';letter-spacing:.08em;color:%caution%;text-transform:uppercase;white-space:nowrap}
.hero{margin-top:24px}.kick{margin:0;font:700 12px/1.2 'Inter';letter-spacing:.14em;text-transform:uppercase;color:%text3%}.acc{color:%accent%}
.hero h1{margin:12px 0 0;line-height:1.02}.bline{margin:14px 0 0;line-height:1.3;color:%text2%}
.stand{margin:14px 0 0;max-width:56ch;font:400 17px/1.55 'Inter';color:%text2%}
.pair{display:grid;grid-template-columns:1.3fr 1fr;gap:40px;margin-top:26px;padding-top:16px;border-top:1px solid %line%}
.lead{margin:10px 0 0;line-height:1.12}.list{margin:18px 0 0;padding-top:14px;border-top:1px solid %line%;line-height:1.25}
.meta{margin:8px 0 0;font:500 12.5px/1.4 'Inter';color:%text3%}.meta span+span:before{content:" · "}
.feat h3{margin:10px 0 0;font:600 26px/1.2 'Fraunces',serif;font-variation-settings:'opsz' 36,'SOFT' 0,'WONK' 0}
.lib{display:flex;gap:14px;margin-top:16px;align-items:flex-start}.cover{flex:none;width:54px;height:78px;border-radius:3px;background:%surface2%;border:1px solid %line%}
.lib .cap{font:600 14px/1.3 'Fraunces',serif;font-variation-settings:'opsz' 36,'SOFT' 0,'WONK' 0}.lib .cap span{display:block;font:500 12px/1.3 'Inter';color:%text3%;margin-top:3px}
.note{margin:12px 0 0;font:500 12px/1.45 'Inter';color:%text3%}
.mob{width:390px;border:1px solid %line%;border-radius:18px;padding:0 16px 18px;background:%bg%;overflow:hidden}
.mnav{height:56px;display:flex;align-items:center;border-bottom:1px solid %line%;margin:0 -16px;padding:0 16px}
.mstrip{gap:6px 10px;padding:10px 0;border-bottom:1px solid %line%;font-size:11px}.mstrip .num{font-size:12.5px}
.mob h1{margin:16px 0 0;line-height:1.05}.mob .bline{margin-top:6px}
.mob .kick{margin-top:20px;padding-top:12px;border-top:2px solid %mark%}.mob .lead{margin-top:8px}
.inset{margin-top:16px;padding:10px 14px;border:1px dashed %line_strong%;border-radius:6px;display:flex;gap:10px 30px;align-items:baseline;flex-wrap:wrap}
"""


def page(theme, measures, snap, ref):
    T = THEMES[theme]
    css = re.sub(r"%(\w+)%", lambda m: T[m.group(1)], CSS)
    gpt_d = re.search(r' d="([^"]+)"', (GPT / "master/heartbeat-orange.svg").read_text()).group(1)
    mark = (f'<svg class="hb" viewBox="22 88 456 332" aria-hidden="true"><path d="{gpt_d}" fill="none" stroke="currentColor" '
            f'stroke-width="20" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    faces = "".join(f"@font-face{{font-family:'C {c['key']}';src:url(data:font/ttf;base64,"
                    f"{base64.b64encode((FONTS / c['file']).read_bytes()).decode()}) format('truetype');font-weight:100 900;font-display:block}}"
                    for c in CANDS if c["file"])
    lead, lead_meta = snap["lead"]
    lst, lst_meta = snap["list"]
    snapbadge = f'<span class="snap">Snapshot · {snap["captured_et"][5:16].replace("-", "/", 1)} ET</span>'
    secs = []
    for c in CANDS:
        fam = f"'C {c['key']}','Inter'" if c["file"] else "'Inter'"
        opt = "auto" if not c["file"] else "none"

        def st(px, extra="", c=c, fam=fam, opt=opt):
            return (f"font-family:{fam};font-weight:{c['weight']};font-size:{px}px;letter-spacing:{track(c, px)}em;"
                    f"font-feature-settings:{c['ffs']};font-optical-sizing:{opt};{extra}")
        bl = lambda px, c=c, fam=fam, opt=opt: (f"font-family:{fam};font-weight:{c['weight']};font-size:{px}px;letter-spacing:.01em;"
                                                f"font-feature-settings:{c['ffs']};font-optical-sizing:{opt}")
        m = measures["candidates"][c["key"]]
        cost = (f"self-hosted Latin WOFF2 at {c['weight']}: {m['woff2_kb'][str(c['weight'])]} KB" if c["file"] else
                f"Google opsz request adds {m['google_delta_kb']} KB to E's Inter; self-hosted Display {c['weight']} subset {m['woff2_kb'][str(c['weight'])]} KB")
        g = m["glyph"]
        wm = lambda px, c=c, fam=fam: (f'<span class="lk" style="font-family:{fam};font-size:{px}px;letter-spacing:-.015em">{mark}'
                                       f'<span class="wm"><b>Protocol</b><i>Pulse</i></span></span>')
        hero_d = f'<span data-m="{c["key"]}:hero_d">The future is<br>happening.</span>'
        inset = ""
        if c["key"] == "space-grotesk":
            inset = (f'<div class="inset"><span class="lbl">Space Grotesk default forms, for comparison (not recommended for headlines):</span>'
                     f'<span style="{st(20).replace(c["ffs"], "normal")}">Money. Technology. Freedom.</span>'
                     f'<span style="{st(28).replace(c["ffs"], "normal")}">The future is happening.</span>'
                     f'<span style="{st(23).replace(c["ffs"], "normal")}">A Game of Patience in Italy</span></div>')
        secs.append(f"""
<section class="cand">
  <div class="tag"><b>{c['label']}</b> · SIL OFL 1.1 · headings {c['weight']} · {c['feat_note']} · tracking {track(c, 56)} em at 56 px to {track(c, 17)} em at 17 px · x-height {g['x_height_em']} em, stem/x-height {g['stem_per_x_height']} · {cost}</div>
  <div class="row">
    <div class="desk">
      <div class="nav"><div><img class="ref" src="{ref}" alt="" style="height:{S['nav_d']}px"><span class="lbl">GPT V2 lockup (locked) · desktop nav {S['nav_d']} px</span></div>
        <div><img class="ref" src="{ref}" alt="" style="height:{S['nav_m']}px"><span class="lbl">mobile nav {S['nav_m']} px</span></div>
        <div>{wm(20)}<span class="lbl">same words in this face, 700 · comparison only</span></div></div>
      <div class="strip"><span class="k">BTC</span><span class="num">{snap['price']}</span><span class="chg">{snap['change']}</span><span class="k">Block</span><span class="num">{snap['block']}</span><span class="k">Next-block fee</span><span class="num">{snap['fee']}</span><span class="k">Hashrate</span><span class="num">{snap['hash']}</span>{snapbadge}</div>
      <div class="hero"><p class="kick">Protocol Pulse</p><h1 style="{st(S['hero_d'])}">{hero_d}</h1>
        <p class="bline" style="{bl(S['brand_d'])}">Money. Technology. Freedom.</p>
        <p class="stand">Independent intelligence on the technologies reshaping money, power and freedom. Our reporting starts with Bitcoin.</p></div>
      <div class="pair"><div><p class="kick acc">Latest reporting</p><h2 class="lead" style="{st(S['lead_d'])}"><span data-m="{c['key']}:lead_d">{lead}</span></h2>
          <p class="meta"><span>Filed {lead_meta}</span><span>Not yet source-checked</span></p>
          <h3 class="list" style="{st(S['list_d'])}"><span data-m="{c['key']}:list_d">{lst}</span></h3><p class="meta"><span>Filed {lst_meta}</span><span>Not yet source-checked</span></p></div>
        <div class="feat"><p class="kick">Features, essays, Sovereign Library: Fraunces</p><h3>Why self-custody is an engineering problem before it is a political one</h3>
          <div class="lib"><div class="cover"></div><div class="cap">The Bitcoin Standard<span>Saifedean Ammous</span></div></div>
          <p class="note">Sample feature headline, set only to show the pairing. Body and metadata: Inter. Figures: JetBrains Mono.</p></div></div>
    </div>
    <div class="mob"><div class="mnav"><img class="ref" src="{ref}" alt="" style="height:{S['nav_m']}px"></div>
      <div class="mstrip"><span class="k">BTC</span><span class="num">{snap['price']}</span><span class="k">Block</span><span class="num">{snap['block']}</span></div>
      <h1 style="{st(S['hero_m'])}"><span data-m="{c['key']}:hero_m">The future is happening.</span></h1>
      <p class="bline" style="{bl(S['brand_m'])}"><span data-m="{c['key']}:brand_m">Money. Technology. Freedom.</span></p>
      <p class="kick acc">Latest reporting</p><h2 class="lead" style="{st(S['lead_m'])}"><span data-m="{c['key']}:lead_m">{lead}</span></h2>
      <p class="meta"><span>Filed {lead_meta}</span><span>Not yet source-checked</span></p>
      <h3 class="list" style="{st(S['list_m'])}"><span data-m="{c['key']}:list_m">{lst}</span></h3><p class="meta"><span>Filed {lst_meta}</span><span>Not yet source-checked</span></p></div>
  </div>{inset}
</section>""")
    title = f"TYPE {'01' if theme == 'dark' else '02'} · Display candidates at E's real sizes · {'Forest Charcoal' if theme == 'dark' else 'Warm Ivory'}"
    gf = (f"{GF}Inter:opsz,wght@14..32,400..700&family=JetBrains+Mono:wght@600"
          f"&family=Fraunces:opsz,wght,SOFT,WONK@36,600,0,0&display=block")
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><link href="{gf}" rel="stylesheet"><style>{faces}{css}</style></head><body>
<header><h1>{title}</h1><p>E's CSS sizes: nav lockup {S['nav_d']} / {S['nav_m']} px · hero {S['hero_d']} / {S['hero_m']} px · brand line {S['brand_d']} / {S['brand_m']} px · lead headline {S['lead_d']} / {S['lead_m']} px · list headline {S['list_d']} / {S['list_m']} px (desktop / mobile; mobile in a 390 px frame).
The wordmark is GPT V2's lockup, locked by the owner on 2026-11-25{' (shown with the locked light-surface orange #C17003)' if theme == 'light' else ''}; each candidate also sets the same words, for comparison only.
Headlines, filing times and figures are from E's development snapshot (prototypes/_data/snapshot.json, {snap['captured_et']}). Comparison only: no font is added to any page.</p></header>
{''.join(secs)}<div style="height:30px"></div></body></html>"""


def google_bytes(browser, query, sample):
    """Load one css2 request in a fresh context and return [(url, body bytes)] of the font files Chromium fetched."""
    ctx = browser.new_context()
    pg = ctx.new_page()
    got = []
    pg.on("response", lambda r: got.append(r) if "fonts.gstatic.com" in r.url else None)
    pg.set_content(f'<link rel="stylesheet" href="{GF}{query}&display=block">{sample}')
    pg.wait_for_timeout(3000)
    out = []
    for r in got:
        try:
            out.append((r.url, r.body()))
        except Exception:
            pass
    ctx.close()
    return out


def main():
    from playwright.sync_api import sync_playwright
    snap = snapshot()
    meas = {"candidates": {}}
    e_runs = json.loads((ROOT / "screenshots/E_dark/metrics.json").read_text())["runs"]["mobile"]
    meas["e_mobile"] = {"transfer_kb": round(e_runs["transfer_bytes"] / 1000, 1), "requests": e_runs["requests"],
                        "font_requests_kb": {r["url"].split("?")[0][-60:]: round(r["bytes"] / 1000, 1)
                                             for r in e_runs["all_requests"] if r.get("type") == "font"}}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for c in CANDS:
            ex = c.get("extra", {})
            if c["file"]:
                src = (FONTS / c["file"]).read_bytes()
                lims = lambda w, ex=ex: {"wght": w, **ex}
            else:
                files = google_bytes(b, "Inter:opsz,wght@14..32,400..700",
                                     "<p style=\"font-family:Inter;font-weight:600;font-optical-sizing:auto;font-size:40px\">The future 0123</p>")
                src = files[0][1]
                # E's baseline is the exact Inter file E recorded loading (Google can serve a differently subset file per request)
                e_url = next(r["url"] for r in e_runs["all_requests"] if r.get("type") == "font" and "/s/inter/" in r["url"])
                rq = b.new_context()
                e_body = rq.request.get(e_url).body()
                rq.close()
                lims = lambda w: {"wght": w, "opsz": 32}
                c_meas_g = {"google_opsz_files": [(u, len(x)) for u, x in files], "google_e_files": [(e_url, len(e_body))]}
            inst = instance_bytes(src, lims(c["weight"]))
            cm = {"woff2_kb": {str(w): round(woff2_size(src, lims(w), c["keep"]) / 1000, 1) for w in (600, 700)},
                  "glyph": glyph_metrics(inst), "fallback": fallback(inst)}
            if c["file"]:
                cm["woff2_kb"]["var_600_700"] = round(woff2_size(src, {"wght": (600, 700), **ex}, c["keep"]) / 1000, 1)
                q = f"{c['gf']}:wght@{c['weight']}"
                gb = google_bytes(b, q, f"<p style=\"font-family:'{c['gf'].replace('+', ' ')}';font-weight:{c['weight']}\">The future 0123</p>")
                cm["google_one_weight"] = {"query": q, "files": [(u, len(x)) for u, x in gb], "kb": round(sum(len(x) for _, x in gb) / 1000, 1)}
            else:
                cm.update(c_meas_g)
                cm["google_delta_kb"] = round((sum(n for _, n in c_meas_g["google_opsz_files"]) - sum(n for _, n in c_meas_g["google_e_files"])) / 1000, 1)
            meas["candidates"][c["key"]] = cm
        layout, loaded = {}, {}
        for theme in ("dark", "light"):
            ctx = b.new_context(viewport={"width": 2000, "height": 1200}, device_scale_factor=1)
            pg = ctx.new_page()
            sheet_fonts = []
            pg.on("response", lambda r: sheet_fonts.append(r.url) if "fonts.gstatic.com" in r.url else None)
            pg.set_content(page(theme, meas, snap, gpt_lockup_uri(theme)), wait_until="networkidle")
            pg.evaluate("() => document.fonts.ready")
            pg.wait_for_timeout(1500)
            loaded[theme] = pg.evaluate("() => [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + ' ' + f.weight)")
            loaded[theme + "_gstatic"] = sorted({u.split("/s/")[1].rsplit("/", 1)[0] for u in sheet_fonts if "/s/" in u})
            if theme == "dark":
                layout = pg.evaluate("""() => { const o = {}; document.querySelectorAll('[data-m]').forEach(s => {
                    const rs = [...s.getClientRects()].filter(r => r.width > 1); o[s.dataset.m] = {lines: new Set(rs.map(r => Math.round(r.top))).size, max_line_px: Math.round(Math.max(...rs.map(r => r.width)))}; });
                    return o; }""")
            im = Image.open(io.BytesIO(pg.screenshot(full_page=True))).convert("RGB")
            name = "TYPE_01_comparison_dark.jpg" if theme == "dark" else "TYPE_02_comparison_light.jpg"
            im.save(PREV / name, "JPEG", quality=88, optimize=True)
            print(f"wrote previews/{name} {im.size} {(PREV / name).stat().st_size:,} bytes")
            ctx.close()
        b.close()
    for k, v in layout.items():
        key, what = k.split(":")
        meas["candidates"][key].setdefault("layout", {})[what] = v
    meas["snapshot"] = snap
    meas["faces_loaded"] = loaded
    meas["sizes_px"] = S
    meas["tracking_em"] = {c["key"]: {px: track(c, px) for px in sorted({S[k] for k in S if not k.startswith(("nav", "feature", "library", "brand"))})}
                           for c in CANDS}
    meas["method"] = ("WOFF2: google/fonts files (Inter: the file Google Fonts serves for Inter:opsz,wght@14..32,400..700, instanced at "
                      "opsz 32) subset to Google's 'latin' range, unhinted, features " + ",".join(BASE_FEATURES) + " plus each candidate's "
                      "stylistic sets in use, then instanced. Google sizes: bytes Chromium received for the css2 request named. Glyph: "
                      "OS/2 heights; n stem rasterised at 400 px. Layout: getClientRects() of each sample at E's sizes in the dark sheet. "
                      "E's figures from screenshots/E_dark/metrics.json (mobile).")
    (BRAND / "TYPE_metrics.json").write_text(json.dumps(meas, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: {"woff2": v["woff2_kb"], "glyph": v["glyph"], "layout": v.get("layout"), "fallback": v["fallback"],
                          "google": v.get("google_one_weight", {}).get("kb", v.get("google_delta_kb"))}
                      for k, v in meas["candidates"].items()}, indent=1, ensure_ascii=False))
    print("loaded:", json.dumps(loaded, indent=1))


if __name__ == "__main__":
    main()
