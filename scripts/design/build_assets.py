#!/usr/bin/env python3
"""Build the design's fonts, icons and share image from the committed brand sources. Deterministic; no network.

  python3 scripts/design/build_assets.py           write static/fonts/ and static/brand/
  python3 scripts/design/build_assets.py --check   rebuild in memory and compare with the committed files

Sources: docs/homepage_reforge/brand (canonical kit, Inter), static/pp26/fonts (Fraunces), and scripts/design/src
(JetBrains Mono 2.211 latin variable, as served by Google Fonts; SIL OFL 1.1). Needs fontTools, brotli, cairosvg, Pillow.
"""
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / 'docs/homepage_reforge/brand'
PROTO = ROOT / 'docs/homepage_reforge/prototypes/F/assets'
OUT = {}


def subset(src, unicodes=None, pin=None, layout=('kern', 'liga', 'calt', 'ccmp', 'locl', 'mark', 'mkmk', 'tnum', 'pnum', 'zero')):
    from fontTools import subset as sub
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    f = TTFont(src, recalcTimestamp=False)
    o = sub.Options()
    o.layout_features = list(layout)
    o.flavor = 'woff2'
    o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]
    o.recalc_timestamp = False
    s = sub.Subsetter(o)
    s.populate(unicodes=unicodes or sorted(f.getBestCmap()))
    s.subset(f)
    if pin:  # after subsetting: the subsetter needs a variation record for every glyph it keeps
        f = instancer.instantiateVariableFont(f, pin)
    f.flavor = 'woff2'
    b = io.BytesIO()
    f.save(b)
    return b.getvalue()


def build():
    # Fonts. Inter, JetBrains Mono (latin) and Space Grotesk are the upstream latin files, unchanged.
    OUT['fonts/space-grotesk-600-latin.woff2'] = (PROTO / 'space-grotesk-600-latin.woff2').read_bytes()
    OUT['fonts/inter-latin-var.woff2'] = (BRAND / 'fonts/inter/Inter-latin-gstatic-v20.woff2').read_bytes()
    OUT['fonts/jetbrains-mono-latin-var.woff2'] = (ROOT / 'scripts/design/src/JetBrainsMono-latin-gstatic-v24.woff2').read_bytes()
    # Figures: the characters the live instruments use, so most pages never need the 31 KB file.
    data = '0123456789$,.%+-/~:()# satvBEHhnxMGTkKmdbwu' + '\u2212\u00b7\u2191\u2193'
    OUT['fonts/jetbrains-mono-data.woff2'] = subset(ROOT / 'scripts/design/src/JetBrainsMono-latin-gstatic-v24.woff2',
                                                   [ord(c) for c in data], {'wght': (500, 700)}, layout=('tnum', 'zero'))
    OUT['fonts/fraunces-600-latin.woff2'] = subset(ROOT / 'static/pp26/fonts/fraunces/fraunces-roman.woff2',
                                                  [*range(0x20, 0x7f), *range(0xa0, 0x100), 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d, 0x2022, 0x2026, 0x20ac],
                                                  {'opsz': 36, 'wght': 600})
    OUT['fonts/OFL-SpaceGrotesk.txt'] = (PROTO / 'OFL-SpaceGrotesk.txt').read_bytes()
    OUT['fonts/OFL-Inter.txt'] = (BRAND / 'fonts/inter/OFL.txt').read_bytes()
    OUT['fonts/OFL-JetBrainsMono.txt'] = (ROOT / 'scripts/design/src/OFL-JetBrainsMono.txt').read_bytes()
    OUT['fonts/OFL-Fraunces.txt'] = (ROOT / 'static/pp26/fonts/fraunces/OFL.txt').read_bytes()
    # Icons: byte for byte from prototype F (rendered from the canonical masters).
    OUT['brand/favicon.ico'] = (BRAND / 'canonical/web/favicon.ico').read_bytes()
    for n in ('icon-180', 'icon-192', 'icon-512', 'icon-maskable-192', 'icon-maskable-512'):
        OUT[f'brand/{n}.png'] = (PROTO / f'{n}.png').read_bytes()
    for n in ('lockup-horizontal-dark-surface', 'lockup-horizontal-light-surface', 'heartbeat-orange'):
        OUT[f'brand/{n}.svg'] = (BRAND / f'canonical/master/{n}.svg').read_bytes()
    # Share image, from the canonical Open Graph layout.
    import cairosvg
    from PIL import Image
    png = cairosvg.svg2png(bytestring=(BRAND / 'canonical/banners/open-graph-1200x630.svg').read_bytes(), output_width=1200, output_height=630)
    b = io.BytesIO()
    Image.open(io.BytesIO(png)).convert('RGB').save(b, 'PNG', optimize=True)
    OUT['brand/open-graph-1200x630.png'] = b.getvalue()
    man = {'id': '/', 'name': 'Protocol Pulse', 'short_name': 'Protocol Pulse',
           'description': 'Independent intelligence on the technologies reshaping money, power and freedom.',
           'start_url': '/', 'scope': '/', 'display': 'standalone', 'background_color': '#141C18', 'theme_color': '#141C18',
           'icons': [{'src': f'/static/brand/{n}.png', 'sizes': f'{s}x{s}', 'type': 'image/png', 'purpose': p}
                     for n, s, p in (('icon-192', 192, 'any'), ('icon-512', 512, 'any'),
                                     ('icon-maskable-192', 192, 'maskable'), ('icon-maskable-512', 512, 'maskable'))],
           'categories': ['news', 'finance'],
           'shortcuts': [{'name': n, 'url': u, 'icons': [{'src': '/static/brand/icon-192.png', 'sizes': '192x192'}]}
                         for n, u in (('News', '/articles'), ('Intelligence', '/terminal'), ('The Sovereign Library', '/books'))]}
    OUT['brand/site.webmanifest'] = (json.dumps(man, indent=1) + '\n').encode()


if __name__ == '__main__':
    build()
    bad = 0
    for rel, data in sorted(OUT.items()):
        p = ROOT / 'static' / rel
        if '--check' in sys.argv:
            same = p.is_file() and p.read_bytes() == data
            bad += not same
            print('ok  ' if same else 'DIFF', rel, len(data))
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
            print(f'{len(data):7d} {rel}')
    sys.exit(1 if bad else 0)
