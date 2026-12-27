#!/usr/bin/env python3
"""Write core/design_f/icons.json: the icons that pages used from Font Awesome, redrawn from two open sets.

  build_icons.py LUCIDE.tgz SIMPLE.tgz     the npm packages lucide-static and simple-icons

Lucide is ISC, Simple Icons is CC0 (src/LICENSE-lucide.txt, src/LICENSE-simple-icons.md). The class name keeps the old
icon name (fa-bolt -> ic-bolt), so scripts that switch an icon only change the prefix. core/design_f/icons.py turns the
names a page asks for into a few lines of CSS.
"""
import json
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / 'core' / 'design_f' / 'icons.json'

SAME = '''arrow-down arrow-left arrow-right atom bell bitcoin book book-open brain calculator calendar chart-area chart-line chart-network
 chart-pie check chevron-down chevron-right chevron-up circle clipboard-list clock cloud code coins copy crown download dumbbell eye
 feather film fish folder-open github globe graduation-cap hammer handshake headphones heart history image inbox infinity instagram key
 landmark leaf lightbulb link lock lock-open minus moon music newspaper pause phone play plug plus podcast rocket rss satellite-dish search
 server shopping-bag shopping-cart signal star store sun tag target terminal trophy user user-plus users utensils video wallet'''.split()
LUCIDE = {
    'balance-scale': 'scale', 'bed': 'bed-double', 'bolt': 'zap', 'box-open': 'package-open', 'broadcast-tower': 'radio-tower', 'bullseye': 'target',
    'calendar-alt': 'calendar-days', 'capsules': 'pill', 'cash-register': 'receipt', 'chart-bar': 'chart-column', 'chart-network': 'chart-network',
    'check-circle': 'circle-check', 'circle-notch': 'loader-circle', 'code-branch': 'git-branch', 'comment': 'message-circle',
    'comments': 'messages-square', 'crosshairs': 'crosshair', 'crystal-ball': 'orbit', 'cube': 'box', 'cubes': 'boxes', 'dice': 'dices', 'dice-d20': 'dices',
    'directions': 'signpost', 'dollar-sign': 'dollar-sign', 'edit': 'square-pen', 'envelope': 'mail', 'exchange-alt': 'arrow-left-right',
    'exclamation-circle': 'circle-alert', 'exclamation-triangle': 'triangle-alert', 'expand': 'maximize', 'external-link-alt': 'external-link',
    'eye-slash': 'eye-off', 'feather-alt': 'feather', 'file-alt': 'file-text', 'file-pdf': 'file-down', 'fire': 'flame', 'fire-alt': 'flame',
    'gas-pump': 'fuel', 'globe-americas': 'earth', 'grip-lines': 'grip-horizontal', 'hashtag': 'hash', 'heartbeat': 'heart-pulse', 'home': 'house',
    'info-circle': 'info', 'layer-group': 'layers', 'life-ring': 'life-buoy', 'magic': 'wand-sparkles', 'map-marked-alt': 'map', 'map-marker-alt': 'map-pin',
    'microchip': 'cpu', 'microphone': 'mic', 'microphone-alt': 'mic', 'mobile-alt': 'smartphone', 'money-bill-wave': 'banknote', 'network-wired': 'network',
    'paint-brush': 'paintbrush', 'paper-plane': 'send', 'play-circle': 'circle-play', 'project-diagram': 'workflow', 'qrcode': 'qr-code',
    'question-circle': 'circle-question-mark', 'quote-left': 'quote', 'quote-right': 'quote', 'redo': 'redo-2', 'retweet': 'repeat-2', 'robot': 'bot',
    'search-plus': 'zoom-in', 'share': 'share-2', 'share-alt': 'share-2', 'shield-alt': 'shield', 'shield-halved': 'shield-half', 'skull-crossbones': 'skull',
    'spinner': 'loader-circle', 'stopwatch': 'timer', 'stream': 'text-align-start', 'sync-alt': 'refresh-cw', 'tachometer-alt': 'gauge', 'tasks': 'list-checks',
    'thumbtack': 'pin', 'ticket-alt': 'ticket', 'times': 'x', 'times-circle': 'circle-x', 'tshirt': 'shirt', 'unlock-alt': 'lock-open', 'user-shield': 'shield-user',
    'user-tie': 'user-round', 'video-slash': 'video-off', 'volume-mute': 'volume-x', 'volume-up': 'volume-2', 'water': 'waves', 'amazon': 'shopping-cart', 'linkedin': 'link',
}
SIMPLE = {'apple': 'apple', 'apple-pay': 'applepay', 'bandcamp': 'bandcamp', 'brave': 'brave', 'cc-mastercard': 'mastercard', 'cc-visa': 'visa',
          'chrome': 'googlechrome', 'firefox': 'firefoxbrowser', 'github': 'github', 'instagram': 'instagram', 'soundcloud': 'soundcloud', 'spotify': 'spotify',
          'telegram': 'telegram', 'twitter': 'x', 'x-twitter': 'x', 'youtube': 'youtube'}
SAFE = re.compile(r'''^(<(path|circle|rect|line|polyline|polygon|ellipse)( [a-z0-9-]+="[A-Za-z0-9 .,+-]*")+/>)+$''')


def read(tgz):
    out = {}
    with tarfile.open(tgz) as t:
        for m in t:
            if m.isfile() and m.name.startswith('package/icons/') and m.name.endswith('.svg') and m.size < 20000:
                out[m.name[14:-4]] = t.extractfile(m).read().decode()
    return out


def shapes(svg):
    body = re.sub(r'<!--.*?-->|<title>.*?</title>', '', re.search(r'<svg[^>]*>(.*)</svg>', svg, re.S)[1], flags=re.S)
    body = re.sub(r'\s*/>', '/>', re.sub(r'\s+', ' ', body)).replace('/> <', '/><').strip()
    if not SAFE.match(body):
        raise SystemExit('unexpected markup in an icon: ' + body[:200])
    return body


def refresh(lucide, simple):
    lu, si, out, gone = read(lucide), read(simple), {}, []
    for name in sorted(set(SAME) | set(LUCIDE) | set(SIMPLE)):
        if name in SIMPLE and SIMPLE[name] in si:
            out[name] = ['fill', shapes(si[SIMPLE[name]])]
        elif LUCIDE.get(name, name) in lu:
            out[name] = ['line', shapes(lu[LUCIDE.get(name, name)])]
        else:
            gone.append(name)
    print(len(out), 'icons;', 'not found:', gone)
    OUT.write_text(json.dumps(out, indent=0, sort_keys=True) + '\n')


if __name__ == '__main__':
    refresh(*sys.argv[1:3])
