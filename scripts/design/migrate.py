#!/usr/bin/env python3
"""Move old pages onto the design: templates/<page> -> templates/f/<page>.

  migrate.py page.html [page.html ...]      write (or overwrite) templates/f/<page>
  migrate.py --globals                      rebuild static/css/pp-legacy.css from the old site sheets, for the migrated pages

What it does to a page, all of it mechanical and reviewable in the output:
  * extends _legacy.html (the design's header, footer, tabs, fonts and tokens);
  * replaces every colour, font and colour variable in CSS, style attributes, SVG attributes and scripts by the design's
    tokens, by what the colour is used for (text, fill, line), so both themes work;
  * drops glows, gradient text, light-theme patches, infinite decoration and third-party font, icon and framework links;
  * scopes the page's CSS to <main>, so it cannot restyle the site's header or footer.
The markup, wording, forms, addresses and script logic stay as they are. The output is then owned by hand: running this
again overwrites edits, so it refuses unless --force is given. Pages that paint on a canvas keep a dark panel (DARK).
"""
import colorsys
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD, NEW, CSS = ROOT / 'templates', ROOT / 'templates' / 'f', ROOT / 'static' / 'css'
GLOBAL_SHEETS = ('pp-main.css', 'pp-style.css', 'pp-coindesk.css', 'pp-fixes.css', 'stealth-alpha.css', 'pp-homepage.css')
DARK = {'bitcoin_wall.html', 'charts.html', 'commander_onboarding.html', 'intelligence_page.html', 'intelligence_terminal.html', 'live_terminal.html',
        'mining_risk.html', 'nodes.html', 'panopticon.html', 'sentiment_dashboard.html', 'signal_terminal.html', 'charts_embed.html', 'sponsor_dashboard.html',
        'predictive_hud.html', 'sovereign_money.html'}

# ── Colours ──────────────────────────────────────────────────────────────────────────────────────────────────────────
NAMED = {'white': (255, 255, 255), 'black': (0, 0, 0), 'red': (220, 38, 38), 'orange': (247, 147, 26), 'gold': (247, 147, 26), 'green': (34, 197, 94),
         'yellow': (234, 179, 8), 'blue': (59, 130, 246), 'cyan': (6, 182, 212), 'purple': (168, 85, 247), 'gray': (128, 128, 128), 'grey': (128, 128, 128),
         'silver': (192, 192, 192), 'crimson': (220, 38, 38), 'lime': (34, 197, 94), 'whitesmoke': (245, 245, 245)}
NEGATIVE = {(239, 68, 68), (248, 113, 113), (255, 68, 68), (255, 139, 160), (255, 71, 87), (255, 100, 100), (255, 138, 160), (252, 165, 165), (229, 72, 72)}
GOLD = {(248, 193, 92), (255, 215, 0), (201, 166, 107), (251, 191, 36), (212, 175, 55), (255, 219, 132), (243, 201, 105), (255, 200, 80)}
COLOR = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])|rgba?\(\s*[\d.]+%?[\s,]+[\d.]+%?[\s,]+[\d.]+%?(?:\s*[,/]\s*[\d.]+%?)?\s*\)")
DOWN = re.compile(r'down|neg|loss|bear|danger|error|crit|sell|offline|dead|fail|short|offense|invalid|remove|delete', re.I)


def parse(c):
    c = c.strip()
    if c.startswith('#'):
        h = c[1:]
        if len(h) in (3, 4):
            h = ''.join(x * 2 for x in h)
        return int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), (int(h[6:8], 16) / 255 if len(h) == 8 else 1.0)
    if c.lower() in NAMED:
        return (*NAMED[c.lower()], 1.0)
    n = re.findall(r'[\d.]+%?', c)
    v = [round(float(x[:-1]) * 2.55) if x.endswith('%') else round(float(x)) for x in n[:3]]
    a = n[3] if len(n) > 3 else '1'
    return v[0], v[1], v[2], float(a[:-1]) / 100 if a.endswith('%') else float(a)


def role(r, g, b, hint=''):
    """What a colour of the old site stood for."""
    h, lum, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    hue, chroma = h * 360, max(r, g, b) - min(r, g, b)
    if chroma < 26 or s < .24 or (lum < .15 and chroma < 52) or (lum > .87 and chroma < 60):
        return 'white' if lum > .82 else 'black' if lum < .19 else 'grey'
    if hue <= 14 or hue >= 338:
        return 'negative' if (r, g, b) in NEGATIVE or DOWN.search(hint) else 'mark'
    if (r, g, b) in GOLD or 14 < hue <= 34:
        return 'mark'
    if hue <= 72:
        return 'caution'
    return 'live' if hue <= 171 else 'sage'


HEX = {'--accent': (247, 147, 26), '--button': (247, 147, 26), '--mark': (247, 147, 26), '--live': (103, 216, 160), '--live-text': (103, 216, 160),
       '--caution': (248, 193, 92), '--negative': (248, 102, 94), '--text': (246, 243, 235), '--text-2': (164, 184, 173), '--text-3': (138, 154, 145),
       '--bg': (20, 28, 24), '--surface': (30, 38, 33), '--surface-2': (40, 47, 43), '--line': (52, 58, 54), '--line-strong': (113, 120, 115),
       '--on-accent': (20, 28, 24), '--data-line': (164, 184, 173), '--hover': (246, 243, 235)}
CHANNEL = {'white': 'text', 'grey': 'text', 'black': 'bg', 'mark': 'mark', 'live': 'live', 'caution': 'caution', 'negative': 'negative', 'sage': 'sage'}
CH_HEX = {'text': HEX['--text'], 'bg': HEX['--bg'], 'mark': HEX['--mark'], 'live': HEX['--live'], 'caution': HEX['--caution'], 'negative': HEX['--negative'], 'sage': HEX['--text-2']}


class Paint:
    """Writes a role as a design token for one kind of use. In 'hex' mode (canvas pages, always dark) as a plain colour."""

    def __init__(self, hexes=False):
        self.hexes = hexes

    def tok(self, name):
        if not self.hexes:
            return f'var({name})'
        return '#%02X%02X%02X' % HEX[name]

    def tint(self, ch, a):
        a = f'{max(a, .02):.2f}'.rstrip('0').rstrip('.').lstrip('0')
        return 'rgba(%d,%d,%d,%s)' % (*CH_HEX[ch], a) if self.hexes else f'rgb(var(--c-{ch}) / {a})'

    def __call__(self, rgba, kind, hint='', hover=False, on=None):
        r, g, b, a = rgba
        if a == 0:
            return 'transparent'
        ro, lum = role(r, g, b, hint), colorsys.rgb_to_hls(r / 255, g / 255, b / 255)[1]
        if kind == 'text':
            if ro == 'black':
                return self.tok('--bg' if on == 'white' else '--on-accent' if on else '--text-2')
            if on:  # any light text on a solid coloured fill
                return self.tok('--on-accent' if on != 'white' else '--bg')
            if ro in ('white', 'grey'):
                level = lum * (a if ro == 'white' else 1)
                return self.tok('--text' if level >= .8 else '--text-2' if level >= .52 else '--text-3')
            if ro == 'sage':
                return self.tok('--text-2')
            return self.tok({'mark': '--accent', 'live': '--live-text', 'caution': '--caution', 'negative': '--negative'}[ro])
        if kind == 'line':
            if ro in ('white', 'grey', 'black'):
                return self.tok('--line-strong' if (ro == 'white' and a > .17) or (ro == 'grey' and lum > .3) else '--line')
            if ro == 'sage':
                return self.tok('--line-strong' if a >= .35 else '--line')
            return self.tok('--' + ro) if a >= .7 else self.tok('--line') if a < .3 and not hover else self.tint(ro, .5)
        if kind == 'fill':
            return self.tok({'white': '--text', 'grey': '--text-3', 'black': '--surface-2', 'sage': '--data-line'}.get(ro, '--' + ro)) if a >= .5 else self.tint(CHANNEL[ro], a)
        # background
        if ro == 'white':
            if a >= .85:
                return self.tok('--text')
            if hover:
                return self.tint('text', max(a, .06))
            return self.tok('--surface') if a <= .05 else self.tok('--surface-2') if a <= .12 else self.tint('text', a)
        if ro == 'black':
            if a < .75:
                return self.tint('bg', a)
            return self.tok('--bg' if lum < .045 else '--surface' if lum < .1 else '--surface-2')
        if ro == 'grey':
            return self.tok('--surface-2') if lum < .36 and a > .5 else self.tint('text', .3 if a > .5 else a)
        if ro == 'sage':
            return self.tok('--data-line') if a >= .6 else self.tint('sage', min(a, .16))
        return self.tok('--button' if ro == 'mark' else '--' + ro) if a >= .6 else self.tint(ro, min(a, .2 if hover else .14))


def kind_of(prop):
    prop = prop.lower()
    if prop in ('color', '-webkit-text-fill-color', 'caret-color', 'accent-color'):
        return 'text'
    if prop.startswith(('border', 'outline', 'column-rule', 'text-decoration', '-webkit-text-stroke')):
        return 'line'
    if prop in ('fill', 'stroke', 'stop-color', 'fillstyle', 'strokestyle'):
        return 'fill'
    return 'bg'


# ── Variables of the old sheets ──────────────────────────────────────────────────────────────────────────────────────
def variables(*sheets):
    out = {}
    for text in sheets:
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        for m in re.finditer(r'([^{}]*)\{([^{}]*)\}', text):
            if re.search(r'light', m[1]):
                continue
            for k, v in re.findall(r'(--[\w-]+)\s*:\s*([^;]+)', m[2]):
                out.setdefault(k, v.strip())
    return out


def resolve(name, table, depth=0):
    v = table.get(name)
    m = re.fullmatch(r'var\((--[\w-]+)(?:\s*,[^)]*)?\)', v or '')
    return resolve(m[1], table, depth + 1) if m and depth < 6 else v


FIGURES = re.compile(r'(val|num|price|stat|count|amount|sats|pct|percent|metric|score|height|hash|fee|clock|timer|countdown|ticker|code|pre\b|kbd|addr|npub|figure|digit'
                     r'|balance|rate|usd|btc|change|delta|total|odds|time\b|year|cost)', re.I)
WORDS = re.compile(r'(label|title|name|desc|sub\b|subtitle|text|btn|button|badge|tag|note|head|nav|tab|link|copy|quote|source|hint|input|disclaimer|foot|legend|status|kicker|eyebrow)', re.I)


def font(value, sel='', props=()):
    v = value.lower()
    if 'inherit' in v:
        return 'inherit'
    if 'mono' in v or 'courier' in v or 'code' in v:
        last = re.split(r'[\s>+~]+', sel.split(',')[0].strip())[-1]
        label = 'uppercase' in props.get('text-transform', '') or 'letter-spacing' in props if props else False
        return 'var(--mono)' if FIGURES.search(last) and not WORDS.search(last) and not label else 'var(--font)'
    return 'var(--font)'


# ── CSS ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
def split(text, sep):
    """Split at sep outside brackets and quotes."""
    out, depth, quote, start = [], 0, '', 0
    for i, ch in enumerate(text):
        if quote:
            quote = '' if ch == quote and text[i - 1] != '\\' else quote
        elif ch in '"\'':
            quote = ch
        elif ch in '([':
            depth += 1
        elif ch in ')]':
            depth -= 1
        elif ch == sep and depth <= 0:
            out.append(text[start:i])
            start = i + 1
    return out + [text[start:]]


class Page:
    def __init__(self, name, table, hexes):
        self.name, self.table, self.paint, self.css_paint = name, table, Paint(hexes), Paint(False)
        self.decor, self.log = set(), []

    def unvar(self, value):
        """Old variables become the value they stood for; the colour step then writes tokens for the use at hand."""
        def one(m):
            v = resolve(m[1], self.table)
            if v is None:
                return m[0] if m[1].startswith(('--c-', '--i')) or not m[2] else m[2].lstrip(', ')
            return v
        for _ in range(4):
            new = re.sub(r'var\((--[\w-]+)(\s*,\s*(?:[^()]|\([^()]*\))*)?\)', one, value)
            if new == value:
                break
            value = new

        def mix(m):
            try:
                r, g, b, a = parse(m[1])
            except (ValueError, IndexError):
                return m[0]
            return f'rgba({r},{g},{b},{a * float(m[2]) / 100:.3f})'
        value = re.sub(r'color-mix\(in \w+,\s*(#[0-9a-fA-F]{3,8}|rgba?\([^()]*\))\s+([\d.]+)%\s*,\s*transparent\)', mix, value)
        return re.sub(r'rgba?\(\s*(\d+\s*,\s*\d+\s*,\s*\d+)\s*\)\s*,\s*([\d.]+)\)', r'rgba(\1,\2)', value)

    def colours(self, value, kind, hint='', hover=False, on=None, paint=None):
        p = paint or self.css_paint
        value = COLOR.sub(lambda m: p(parse(m[0]), kind, hint, hover, on), value)
        if kind in ('text', 'line', 'fill') or re.fullmatch(r'\s*[a-z]+\s*(!important)?\s*', value):
            value = re.sub(r'(?<![\w#(-])(white|black|red|orange|gold|green|yellow|blue|cyan|purple|gr[ae]y|silver|crimson|lime)(?![\w-])',
                           lambda m: p((*NAMED[m[1]], 1.0), kind, hint, hover, on), value)
        return value

    def gradient(self, value, hint, hover):
        """Gradients become flat: a fill keeps its main colour, a faint wash goes away. Scales of status colours stay."""
        layers = []
        for layer in split(value, ','):
            g = re.match(r'\s*(repeating-)?(linear|radial|conic)-gradient\(', layer)
            if not g:
                layers.append(layer)
                continue
            stops = [parse(c) for c in COLOR.findall(layer)]
            solid = [s for s in stops if s[3] >= .45]
            roles = {role(*s[:3], hint) for s in solid}
            if g[1] or not solid:
                continue
            if len(roles & {'live', 'caution', 'negative', 'mark'}) >= 2 and 'to' not in layer[:40] or g[2] == 'conic':
                layers.append(layer)
                continue
            best = next((s for s in solid if role(*s[:3], hint) not in ('black', 'grey', 'white')), solid[0])
            layers.append(' rgba(%d,%d,%d,%s)' % best)
        return ','.join(layers).strip()

    def decls(self, body, prelude=''):
        hint, hover = prelude, bool(re.search(r':(hover|focus|active)', prelude))
        rows = []
        for d in split(body, ';'):
            m = re.match(r'\s*([\w-]+)\s*:\s*(.+?)\s*$', d, re.S)
            if m:
                rows.append([m[1], ' '.join(self.unvar(m[2]).split())])
            elif d.strip():
                rows.append([None, d.strip()])
        props = {k: v for k, v in rows if k}
        clip = any(k and 'background-clip' in k and 'text' in v for k, v in rows)
        # a solid coloured fill decides the text colour that goes with it
        on = None
        for k in ('background', 'background-color'):
            cs = COLOR.findall(props.get(k, ''))
            if cs and not clip:
                r, g, b, a = parse(cs[0])
                ro = role(r, g, b, hint)
                if a >= .6 and ro in ('mark', 'live', 'caution', 'negative', 'sage', 'white'):
                    on = ro
            elif re.match(r'(white|#fff)\b', props.get(k, '')):
                on = 'white'
        out = []
        for k, v in rows:
            if k is None:
                out.append(v)
                continue
            p, bang = k.lower(), ' !important' if '!important' in v else ''
            if clip and (p.startswith('background') or p in ('-webkit-background-clip', '-webkit-text-fill-color', 'color')):
                continue
            if p == 'text-shadow' or (p == 'filter' and 'drop-shadow' in v) or p == '-webkit-font-smoothing':
                continue
            if p.startswith('--'):
                if resolve(k, self.table) is not None and (COLOR.search(v) or re.search(r"sans-serif|monospace|serif", v)):
                    continue  # every use of it has been replaced
                out.append(f'{k}:{v}')
                continue
            if p == 'box-shadow':
                keep = [x for x in split(v.replace('!important', ''), ',') if not COLOR.search(x) or role(*parse(COLOR.search(x)[0])[:3]) in ('black',)]
                if not keep or not COLOR.search(v):
                    if hover or 'none' in v or ':focus' in prelude:
                        out.append('box-shadow:none' + bang)
                    continue
                out.append('box-shadow:var(--shadow)' + bang if any(int(float(n)) >= 24 for n in re.findall(r'([\d.]+)px', v)) else 'box-shadow:0 1px 2px rgb(0 0 0 / .18)' + bang)
                continue
            if p == 'font-family':
                out.append(f'font-family:{font(v, prelude, props)}{bang}')
                continue
            if p == 'font':
                m = re.match(r'(.*?[\d.]+(?:px|rem|em|vw|%)?(?:/[\d.]+\w*)?)\s+(.+)$', v.replace('!important', ''))
                if m:
                    v = f'{m[1]} {font(m[2], prelude, props)}{bang}'
                out.append(f'font:{v}')
                continue
            if p == 'font-size':
                m = re.match(r'([\d.]+)(px|rem|em)\b', v)
                if m and ((m[2] == 'px' and float(m[1]) < 11) or (m[2] == 'rem' and float(m[1]) < .6875)):
                    v = '11px' + bang
            if p == 'letter-spacing':
                m = re.match(r'([\d.]+)(px|em|rem)\b', v)
                if m and float(m[1]) >= (1.6 if m[2] == 'px' else .12):
                    v = '.1em' + bang
            if p == 'font-weight' and re.match(r'(800|900|bolder)', v):
                v = '700' + bang
            if p in ('animation', 'animation-name') and 'infinite' in v and any(re.search(r'\b' + re.escape(n) + r'\b', v) for n in self.decor):
                continue
            kind = kind_of(p)
            if p.startswith('background') and 'gradient(' in v:
                v = self.gradient(v, hint, hover)
                if not v.strip(' ,'):
                    if p == 'background-image':
                        continue
                    v = 'rgba(255,255,255,.03)' if any(x in props for x in ('padding', 'border', 'border-radius')) else 'none'
                    v += bang
            if COLOR.search(v) or kind != 'bg' or p in ('background', 'background-color'):
                v = self.colours(v, kind, hint, hover, on)
            out.append(f'{k}:{v}')
        if clip:
            out.append('color:var(--text)')
        elif on and on != 'white' and 'color' not in props and prelude:
            out.append('color:var(--on-accent)')
        return ';'.join(out)

    def selector(self, sel):
        """Keep the page's CSS inside <main>, at the same specificity."""
        out = []
        for s in split(sel, ','):
            s = ' '.join(s.split())
            if not s or re.search(r'light|prefers-color|::-webkit-scrollbar|^::selection', s):
                continue
            s = re.sub(r'^(html|body|:root)(?=$|[\s.:#\[>])', '', s).strip()
            if s in ('', '::before', '::after', '*'):
                out.append({'': '.legacy', '*': ':where(.legacy) *'}.get(s, '.legacy' + s))
                continue
            s = s.lstrip('> ')
            out.append(s if s.startswith('.legacy') else ':where(.legacy) ' + s)
        return ','.join(out)

    def css(self, text, keep=None):
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        text = re.sub(r'@import[^;]+;', '', text)
        if keep is None:  # a decorative loop: only light, glow, scale or position of a background changes
            for m in re.finditer(r'@(?:-webkit-)?keyframes\s+([\w-]+)\s*\{((?:[^{}]|\{[^{}]*\})*)\}', text):
                body = m[2]
                props = set(re.findall(r'([\w-]+)\s*:', re.sub(r'\S+\s*\{', '{', body)))
                used = re.findall(r'animation(?:-name)?\s*:\s*([^;}]*\b' + re.escape(m[1]) + r'\b[^;}]*)', text)
                if used and all('infinite' in u for u in used) and props <= {'opacity', 'box-shadow', 'text-shadow', 'filter', 'background-position', 'background', 'background-color', 'color', 'border-color', 'transform', 'stroke-dashoffset'} \
                        and not re.search(r'rotate|translate(X|3d)', body):
                    self.decor.add(m[1])
        return self._block(text, keep, True)

    def _block(self, text, keep, top):
        out, i = [], 0
        while True:
            j = text.find('{', i)
            if j < 0:
                break
            depth, k = 1, j + 1
            while k < len(text) and depth:
                depth += {'{': 1, '}': -1}.get(text[k], 0)
                k += 1
            prelude, body, i = ' '.join(text[i:j].split()).lstrip(';} '), text[j + 1:k - 1], k
            if prelude.startswith('@'):
                if re.match(r'@(media|supports|container|layer)', prelude):
                    if 'prefers-color-scheme' in prelude:
                        continue
                    inner = self._block(body, keep, False)
                    if inner:
                        out.append(f'{prelude}{{{inner}}}')
                elif 'keyframes' in prelude:
                    name = prelude.split()[-1]
                    if name in self.decor or prelude.startswith('@-webkit') or (keep is not None and name not in keep['anim']):
                        continue
                    frames = re.sub(r'\{([^{}]*)\}', lambda m: '{' + self.decls(m[1], name) + '}', ' '.join(body.split()))
                    out.append(f'{prelude}{{{frames}}}')
                continue
            if keep is not None:
                prelude = ','.join(s for s in split(prelude, ',') if keep['sel'](s))
            sel = self.selector(prelude) if prelude else ''
            if not sel:
                continue
            page = sel == '.legacy'
            d = self.decls(body, prelude)
            if page:  # body {...}: the design sets these for the whole site
                d = ';'.join(x for x in split(d, ';') if not re.match(r'\s*(background|color|font|margin|padding|overflow|min-height|line-height|height|position|display|width|max-width)', x))
            if d.strip(' ;'):
                out.append(f'{sel}{{{d}}}')
        return '\n'.join(out) if top else ''.join(out)


# ── Pages ────────────────────────────────────────────────────────────────────────────────────────────────────────────
LIBS = [(r'chart\.js|chart\.umd', 'vendor/chart.umd.min.js'), (r'topojson', 'vendor/topojson-client.min.js'), (r'/d3[/@.]', 'vendor/d3.min.js'),
        (r'markercluster[^"\']*\.js', 'vendor/leaflet.markercluster.js'), (r'leaflet[^"\']*\.js', 'vendor/leaflet.js'), (r'qrcode-svg', 'vendor/qrcode-svg.min.js'), (r'qrcode', 'vendor/qrcode.min.js')]
FA_MOD = {'solid', 'brands', 'regular', 'light', 'pulse', 'stack', 'fade', 'beat', '1x', 'rotate', 'flip-horizontal'}


def headings(s):
    """One h1 and no skipped level: aria-level states the level where the old tag was chosen for its size."""
    head, sep, body = s.partition('{% block content %}')
    if not sep:
        return s
    parts = re.split(r'(<script.*?</script>|<style>.*?</style>)', body, flags=re.S)
    if not any(re.search(r'<h1[\s>]', p) for p in parts[::2]):
        parts[0] = '\n<h1 class="sr-only">{{ self.title()|replace(" | Protocol Pulse", "")|replace(" - Protocol Pulse", "")|replace(" \u2014 Protocol Pulse", "") }}</h1>' + parts[0]
    last = 0

    def level(m):
        nonlocal last
        was = int(m[1])
        now = 1 if not last else max(2, min(was, last + 1))
        last = now
        return f'<h{was}' + (f' aria-level="{now}"' if now != was else '') + m[2]
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'<h([1-6])([\s>])', level, parts[i])
    return head + sep + ''.join(parts)


def enshell(raw):
    """A page that was its own <html> document: title, description, styles and body move into the shell's blocks."""
    if re.search(r'\{%-?\s*extends', raw):
        return raw
    head, body = re.search(r'<head[^>]*>(.*?)</head>', raw, re.S)[1], re.search(r'<body[^>]*>(.*)</body>', raw, re.S)[1]
    title = re.search(r'<title>(.*?)</title>', head, re.S)
    head = re.sub(r'\s*<title>.*?</title>|\s*<meta\s+(?:charset|name="(?:viewport|theme-color|robots|apple-[^"]*|mobile-[^"]*)")[^>]*>|\s*<link[^>]+rel="(?:icon|shortcut icon|apple-touch-icon|manifest)"[^>]*>',
                  '', head, flags=re.S)
    return ('{% extends "base.html" %}\n{% block title %}' + title[1].strip() + '{% endblock %}\n{% block head %}' + head + '\n{% endblock %}\n'
            '{% block content %}\n' + body.strip() + '\n{% endblock %}\n')


def migrate(name):
    raw = enshell((OLD / name).read_text(encoding='utf-8'))
    raw = re.sub(r'\{% block title %\}\s*(\{% block head %\}.*?\{% endblock %\})(.*?)\{% endblock %\}', r'{% block title %}\2{% endblock %}\n\1', raw, flags=re.S)
    table = variables(*re.findall(r'<style[^>]*>(.*?)</style>', raw, re.S), *GLOBALS)
    page = Page(name, table, name in DARK)
    jinja = []

    def hide(m):
        jinja.append(m[0])
        return f'\u27e6{len(jinja) - 1}\u27e7'

    def show(t):
        return re.sub('\u27e6(\\d+)\u27e7', lambda m: jinja[int(m[1])], t)
    s = re.sub(r'\{#.*?#\}', '', raw, flags=re.S)
    s = re.sub(r'<!--(?!\[if).*?-->', '', s, flags=re.S)
    s = re.sub(r'\{\{.*?\}\}|\{%.*?%\}', hide, s, flags=re.S)

    # links and libraries
    s = re.sub(r'\s*<link[^>]+(?:fonts\.g|font-?awesome|bootstrap|preconnect|dns-prefetch|alternate|/pp-(?:main|style|coindesk|fixes)\.css)[^>]*>', '', s, flags=re.I)

    def lib(m):
        for pat, local in LIBS:
            if re.search(pat, m[1], re.I):
                return '<script src="{{ asset_url(\'%s\') }}"%s></script>' % (local, ' defer' if ' defer' in m[0] else '')
        return m[0]
    s = re.sub(r'<script[^>]+src="(https?://[^"]+)"[^>]*>\s*</script>', lib, s)
    s = re.sub(r'<link[^>]+href="https?://[^"]*leaflet\.css[^>]*>', '<link rel="stylesheet" href="{{ asset_url(\'vendor/leaflet.css\') }}">', s)
    s = re.sub(r'\s*<link[^>]+href="https?://[^"]*MarkerCluster[^>]*>', '', s)

    # styles
    s = re.sub(r'<style[^>]*>(.*?)</style>', lambda m: '<style>\n' + page.css(m[1]) + '\n</style>', s, flags=re.S)

    # scripts: colours by use; a red next to a green is a loss, not the brand
    def script(m):
        head, body = m[1], m[2]
        if 'src=' in head or 'json' in head:
            return m[0]

        def colour(c):
            before, line = body[max(0, c.start() - 60):c.start()], body[body.rfind('\n', 0, c.start()) + 1:body.find('\n', c.end()) if body.find('\n', c.end()) > 0 else len(body)]
            k = re.findall(r'(background|border|outline|fillStyle|strokeStyle|fill|stroke|shadowColor|color)[\w-]*["\']?\s*[:=,(]', before, re.I)
            kind = kind_of(k[-1].lower() if k else 'color')
            rgba = parse(c[0])
            hint = 'down' if any(role(*parse(x)[:3]) == 'live' for x in COLOR.findall(line)) or DOWN.search(line[max(0, c.start() - body.rfind('\n', 0, c.start()) - 60):][:90]) else ''
            return page.paint(rgba, kind, hint)
        body = page.unvar(body) if 'var(--' in body else body
        # HTML entities (&#9650;) are not colours
        body = re.sub(r'&#(\d+);', lambda m: '&\u0001' + m[1] + ';', body)
        body = COLOR.sub(colour, body).replace('\u0001', '#')
        body = re.sub(r"font-family:\s*(?:\\?['\"]|\\x27)?(?:JetBrains Mono|IBM Plex Mono|Geist Mono)[^;\"}]*", 'font-family:var(--mono)', body)
        if not page.paint.hexes:
            body = re.sub(r"font-family:\s*(?:\\?['\"]|\\x27)?(?:Inter|DM Sans|Outfit)[^;\"}]*", 'font-family:var(--font)', body)
        body = re.sub(r'document\.body\.(appendChild|insertAdjacentHTML|append)\(', r"document.getElementById('main').\1(", body)
        return f'<script{head}>{body}</script>'
    s = re.sub(r'<script([^>]*)>(.*?)</script>', script, s, flags=re.S)

    # attributes outside scripts and styles
    parts = re.split(r'(<style>.*?</style>|<script.*?</script>)', s, flags=re.S)
    for i in range(0, len(parts), 2):
        t = parts[i]
        t = re.sub(r'(\sstyle=)"([^"]*)"', lambda m: f'{m[1]}"{page.decls(m[2]).replace(chr(34), chr(39))}"', t)
        t = re.sub(r'\sstyle=""', '', t)
        t = re.sub(r'(\s(?:fill|stroke|stop-color|color))="(#[0-9a-fA-F]{3,8}|rgba?\([^"]*\)|white|black|red|orange)"', lambda m: f'{m[1]}="{page.colours(m[2], "fill")}"', t)
        parts[i] = t
    s = show(''.join(parts))

    # colours the passes above cannot see: inside Jinja expressions, and "rgba(220,38,38," + alpha built in scripts
    s = re.sub(r'\{\{.*?\}\}|\{%.*?%\}', lambda m: COLOR.sub(lambda c: page.paint(parse(c[0]), 'text'), m[0]), s, flags=re.S)
    s = re.sub(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,(?=\s*['\"`$])", lambda m: 'rgba(%d,%d,%d,' % CH_HEX[CHANNEL[role(int(m[1]), int(m[2]), int(m[3]))]], s)

    s = headings(s)

    # icons
    s = re.sub(r'\bfa[srbl]?\s+(?=fa-)', 'ic ', s)
    s = re.sub(r'\bfa-(%s)\b\s*' % '|'.join(sorted(FA_MOD, key=len, reverse=True)), '', s)
    s = re.sub(r'\bfa-(?=[a-z0-9$\'"{])', 'ic-', s)
    icons = sorted(set(re.findall(r'\bic-([a-z0-9-]+)', s)) & ICONS)
    odd = sorted(set(re.findall(r'\bic-([a-z0-9-]+)', s)) - ICONS - {'spin', 'sm', 'lg', '2x', '3x', '4x', 'xs', 'fw', '5x'})
    s = re.sub(r'(<i class="ic [^"]*")(>)', r'\1 aria-hidden="true"\2', s)

    # share tags and the description belong to the shell's own blocks, so a page never sends them twice
    m = re.search(r'\{% block head %\}(.*?)\{% endblock %\}', s, re.S)
    if m:
        body, extra = m[1], ''
        og = re.findall(r'[ \t]*<meta\s+(?:property="(?:og|article):|name="twitter:)[^>]*>\n?', body)
        if og and '{% block og_meta %}' not in s:
            extra += '{% block og_meta %}\n' + ''.join(og).rstrip() + '\n{% endblock %}\n'
        body = re.sub(r'[ \t]*<meta\s+(?:property="(?:og|article):|name="twitter:)[^>]*>\n?', '', body)
        d = re.search(r'[ \t]*<meta\s+name="description"\s+content="([^"]*)"[^>]*>\n?', body)
        if d:
            body = body.replace(d[0], '')
            if '{% block meta_description %}' not in s:
                extra = '{% block meta_description %}' + d[1] + '{% endblock %}\n' + extra
        body = re.sub(r'[ \t]*<link[^>]+rel="canonical"[^>]*>\n?', '', body)
        s = s.replace(m[0], extra + ('{% block head %}' + body + '{% endblock %}' if body.strip() else ''))
    s = s.replace("content=\"{{ asset_url('brand/open-graph", "content=\"https://protocolpulse.io{{ asset_url('brand/open-graph")

    # shell
    s = re.sub(r"\{%-?\s*extends\s+['\"](?:base|pp26)\.html['\"]\s*-?%\}", '{% extends "_legacy.html" %}', s)
    s = re.sub(r'https://(?:www\.)?protocolpulse\.io/static/[\w/.-]*og[\w.-]*\.(?:png|jpg)', "https://protocolpulse.io{{ asset_url('brand/open-graph-1200x630.png') }}", s)
    s = re.sub(r"\{\{\s*url_for\('static',\s*filename='[^']*og[\w-]*\.(?:png|jpg)'[^}]*\}\}", "{{ asset_url('brand/open-graph-1200x630.png') }}", s)
    dark = "{% block theme_scope %} data-theme=\"dark\"{% endblock %}\n" if name in DARK else ''
    if icons:
        dark += "{% block icons %}{{ icon_css('" + ' '.join(icons) + "') }}{% endblock %}\n"
    s = re.sub(r'(\{% extends "_legacy.html" %\}\s*\n?)', lambda m: m[1].rstrip() + '\n' + dark, s, count=1)
    s = re.sub(r'\n\s*\n+', '\n', s)
    left = sorted(set(x for x in COLOR.findall(s) if x.upper() not in {'#%02X%02X%02X' % v for v in HEX.values()} and not x.startswith('rgba(')))
    return s, icons, odd, left


BOOT = None


def globals_sheet(pages):
    """The old site-wide sheets and Bootstrap, reduced to the rules the migrated pages still use."""
    text = ' '.join(p.read_text() for p in pages)
    words = set(re.findall(r'[\w-]+', re.sub(r'<style>.*?</style>', ' ', text, flags=re.S)))
    anim = set(re.findall(r'[\w-]+', ' '.join(re.findall(r'animation[^;"}]*', text))))

    def sel(s):
        names = re.findall(r'[.#]([A-Za-z_][\w-]*)', re.sub(r':not\([^)]*\)', '', s))
        return bool(names) and all(n in words for n in names)
    table = variables(*GLOBALS)
    out = ['/* What the migrated pages still use of the old site sheets, in the design\'s tokens (built by scripts/design/migrate.py --globals).\n'
           '   Grid and utility classes: Bootstrap 5.3, MIT licence, Copyright 2011-2023 The Bootstrap Authors. */']
    boot = Path(BOOT).read_text() if BOOT else ''
    for text in ([boot] if boot else []) + GLOBALS:
        page = Page('globals', table, False)
        for _ in range(2):
            css = page.css(text, {'sel': sel, 'anim': anim})
        out.append(css)
    out.append(TITLES)
    return '\n'.join(x for x in out if x.strip()) + '\n'


TITLES = """/* Titles take the display face; it is never used below 17px. */
main.legacy :is(h1,h2):not(.sr-only){font-family:var(--display)!important;font-weight:600!important;font-feature-settings:'ss02','ss03';letter-spacing:-.015em;text-wrap:balance}
main.legacy h2{font-size:max(1em,17px)}
main.legacy{min-height:60vh;padding-bottom:24px}"""

if __name__ == '__main__':
    import json
    ICONS = set(json.loads((ROOT / 'core' / 'design_f' / 'icons.json').read_text()))
    GLOBALS = [(CSS / f).read_text() for f in GLOBAL_SHEETS]
    base = (OLD / 'base.html').read_text()
    GLOBALS += re.findall(r'<style[^>]*>(.*?)</style>', base, re.S)
    args = sys.argv[1:]
    if '--globals' in args:
        BOOT = args[args.index('--globals') + 1] if len(args) > args.index('--globals') + 1 else None
        pages = [p for p in NEW.rglob('*.html') if '_legacy.html' in p.read_text()]
        sheet = globals_sheet(pages)
        (CSS / 'pp-legacy.css').write_text(sheet)
        print(f'pp-legacy.css {len(sheet)} bytes for {len(pages)} pages')
    else:
        for name in [a for a in args if not a.startswith('--')]:
            dst = NEW / name
            if dst.exists() and ('--force' not in args or '_legacy.html' not in dst.read_text().split('\n', 1)[0]):
                print(f'{name}: exists' + (' (built by hand)' if '--force' in args else '') + ', not overwritten')
                continue
            text, icons, odd, left = migrate(name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(text)
            print(f'{name}: {(OLD / name).stat().st_size} -> {len(text)} bytes, {len(icons)} icons' + (f', unknown icons {odd}' if odd else '') + (f', raw colours left {left[:8]}' if left else ''))
