"""Icons for the migrated pages: {{ icon_css('bolt check') }} in a page's head, then <i class="ic ic-bolt"></i>.

Only the icons a page names are sent, as CSS masks that take the text colour. Shapes: icons.json, written by
scripts/design/build_icons.py from Lucide (ISC) and Simple Icons (CC0).
"""
import json
from functools import lru_cache
from pathlib import Path

from markupsafe import Markup

_ICONS = json.loads(Path(__file__).with_name('icons.json').read_text())
_BASE = ('.ic{display:inline-block;width:1em;height:1em;flex:none;vertical-align:-.125em;background:currentColor;'
         '-webkit-mask:var(--ic) center/contain no-repeat;mask:var(--ic) center/contain no-repeat}'
         '.ic-spin{animation:icSpin 1.2s linear infinite}@keyframes icSpin{to{transform:rotate(360deg)}}'
         '.ic-sm{font-size:.875em}.ic-lg{font-size:1.25em}.ic-2x{font-size:2em}.ic-3x{font-size:3em}.ic-4x{font-size:4em}')


@lru_cache(maxsize=256)
def css(names):
    rules = [_BASE]
    for name in names.split():
        kind, body = _ICONS[name]  # an unknown name is a mistake in the template: fail loudly
        attr = "fill='black'" if kind == 'fill' else "fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'"
        svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' {attr}>{body}</svg>".replace('"', "'")
        rules.append('.ic-%s{--ic:url("data:image/svg+xml,%s")}' % (name, svg.replace('<', '%3C').replace('>', '%3E').replace('#', '%23')))
    return Markup('<style>' + ''.join(rules) + '</style>')
