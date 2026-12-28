"""The design's own files: colours, fonts, templates. Needs no app."""
import colorsys
import re

import pytest

import design_box as box

ROOT = box.ROOT
CSS = [ROOT / 'static' / 'css' / f'pp-{name}.css' for name in ('system', 'pages', 'books')]
JS = [p for p in sorted((ROOT / 'static' / 'js').glob('pp-*.js')) if p.name != 'pp-article.js']
HTML = sorted((ROOT / 'templates' / 'f').rglob('*.html'))
HEX = re.compile(r'(?<![\w&/#-])#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])')
RGB = re.compile(r'rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})')
BRAND_RED = {'c03130', 'f8665e'}


def _colours(text):
    for h in HEX.findall(text):
        h = h.lower()
        h = ''.join(c * 2 for c in h) if len(h) in (3, 4) else h
        yield h[:6]
    for r, g, b in RGB.findall(text):
        yield '%02x%02x%02x' % (min(int(r), 255), min(int(g), 255), min(int(b), 255))


def _banned(h):
    """Blue, cyan, purple, or the old red. Greys, the greens, sage and the oranges pass."""
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    hue *= 360
    if sat < .22 or light < .07 or light > .96:
        return False
    if 172 <= hue <= 335:
        return True
    return (hue <= 12 or hue > 335) and sat > .5 and h not in BRAND_RED


@pytest.mark.parametrize('path', CSS + JS + HTML, ids=lambda p: str(p.relative_to(ROOT)))
def test_colours(path):
    bad = sorted({h for h in _colours(path.read_text()) if _banned(h)})
    assert not bad, bad


@pytest.mark.parametrize('path', HTML, ids=lambda p: str(p.relative_to(ROOT)))
def test_template(path):
    s = path.read_text()
    assert not re.search(r'\{%-?\s*extends\s+[\'"](base|pp26)\.html', s), 'extends the old base'
    assert not re.search(r'\son(click|load|submit|change|input|error|mouse\w+|key\w+)\s*=', s), 'inline handler'
    assert not re.search(r'fa[srb]? fa-|class="[^"]*\b(col-(md|lg|sm)-|btn-danger|text-danger)', s), 'old library class'


def test_every_file_a_page_asks_for_exists():
    asked = {u for p in CSS for u in re.findall(r'url\([\'"]?/static/([^)\'"?#]+)', p.read_text())}
    asked |= {u for p in HTML for u in re.findall(r'asset_url\([\'"]([^\'"{]+)[\'"]\)', p.read_text())}
    asked |= {u for p in HTML + JS for u in re.findall(r'[\'"(]/static/([\w./-]+\.\w{2,5})', p.read_text())}
    assert len(asked) > 40 and not [u for u in sorted(asked) if not (ROOT / 'static' / u).is_file()]


def _tokens(theme):
    css = (ROOT / 'static' / 'css' / 'pp-system.css').read_text()
    block = re.search(r'\[data-theme="%s"\]\{(.*?)\n\}' % theme, css, re.S)[1]
    return dict(re.findall(r'--([\w-]+):(#[0-9A-F]{6});', block))


def _contrast(a, b):
    def light(h):
        return sum(w * (c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4) for w, c in zip((.2126, .7152, .0722), (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))))
    x, y = sorted((light(a), light(b)))
    return (y + .05) / (x + .05)


@pytest.mark.parametrize('theme', ['dark', 'light'])
def test_text_colours_are_readable(theme):
    """WCAG 2.2 AA: 4.5 for text, 3 for marks and controls, on each of our surfaces. The pages themselves are measured by qa/audit.js."""
    t = _tokens(theme)
    low = [(ink, on, round(_contrast(t[ink], t[on]), 2)) for on in ('bg', 'surface', 'surface-2', 'strip-bg')
           for ink, least in (('text', 4.5), ('text-2', 4.5), ('text-3', 4.5), ('accent', 4.5), ('live-text', 4.5), ('caution', 4.5), ('negative', 4.5), ('live', 3), ('mark', 3), ('focus', 3))
           if _contrast(t[ink], t[on]) < least]
    assert not low and _contrast(t['on-accent'], t['button']) >= 4.5 and _contrast(t['on-accent'], t['button-hover']) >= 4.5, low


def test_fonts_cover_what_we_write():
    from fontTools.ttLib import TTFont
    need = set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?\'"()-&%$/+\u2019\u201c\u201d\u2013\u2014\u2026\u00e9')
    for name in ('inter-latin-var.woff2', 'space-grotesk-600-latin.woff2', 'fraunces-600-latin.woff2'):
        have = set(map(chr, TTFont(ROOT / 'static' / 'fonts' / name).getBestCmap()))
        assert need <= have, (name, sorted(need - have))
    digits = set(map(chr, TTFont(ROOT / 'static' / 'fonts' / 'jetbrains-mono-data.woff2').getBestCmap()))
    assert set('0123456789.,%$+-') <= digits


def test_fonts_are_ours_and_licensed():
    css = (ROOT / 'static' / 'css' / 'pp-system.css').read_text()
    urls = re.findall(r'url\(([^)]+)\)', css)
    assert urls and all(u.strip('\'"').startswith(('/static/', 'data:')) for u in urls)
    assert len(list((ROOT / 'static' / 'fonts').glob('OFL-*.txt'))) == 4
    assert sum(p.stat().st_size for p in (ROOT / 'static' / 'fonts').glob('*.woff2')) < 260_000


def test_no_width_follows_the_digits_of_a_font():
    """1ch is the width of a "0". It changes when our font replaces the fallback: lines break anew and the page jumps. em does not."""
    wide = [f'{p.name}: {m[0]}' for p in CSS + HTML for m in re.finditer(r'[\w-]+:[^;{}"]*\d(?:ch|ex)\b', p.read_text())]
    assert not wide, wide


def test_no_style_rule_opens_a_comment():
    """In a template "{#" opens a comment, also in front of an id: "@media(max-width:520px){#price{…" swallows the rest of the page."""
    odd = [f'{p.name}: {m[0]}' for p in HTML for m in re.finditer(r'\{#(?![ \n-]).{0,30}', p.read_text())]
    assert not odd, odd


def test_every_reading_named_on_a_page_exists():
    """data-state="hash price" names readings of pp-system.js, one space apart. A wrong name would leave the figure on "loading" for good."""
    js = (ROOT / 'static' / 'js' / 'pp-system.js').read_text()
    known = set(re.findall(r'^ {4}(\w+): \{label:', js[js.index('var DEFS = {'):], re.M))
    used = {(p.name, v) for p in HTML + JS for v in re.findall(r'data-(?:state|age|detail)="([^"{\']*)"', p.read_text())}
    assert len(known) == 7 and len(used) > 9
    assert not [u for u in used if not set(u[1].split(' ')) <= known], used


def test_both_themes_define_the_same_tokens():
    css = (ROOT / 'static' / 'css' / 'pp-system.css').read_text()
    dark = css[css.index(':root,[data-theme="dark"]{'):]
    light = css[css.index('[data-theme="light"]{'):]
    names = lambda s: set(re.findall(r'(--[\w-]+):', s[:s.index('}')]))  # noqa: E731
    assert names(dark) == names(light)


def test_no_key_or_private_path_in_the_design():
    for p in CSS + JS + HTML + sorted((ROOT / 'core' / 'design_f').glob('*.py')):
        s = p.read_text()
        assert not re.search(r'sk-[A-Za-z0-9]{16}|xai-[A-Za-z0-9]{16}|AIza[\w-]{20}|sk_live_|whsec_|/home/ultron', s), p.name
