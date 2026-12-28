#!/usr/bin/env python3
"""The three checks after a web-rc10 step, against the public address: does it answer, is it the right version, does it look
right. Reads only (about 60 page views). Exit code 0 only when everything is as expected.

  python3 check_live.py https://protocolpulse.io OUT --design off --facts BUILD/FACTS.json     after the install
  python3 check_live.py https://protocolpulse.io OUT --design on  --facts BUILD/FACTS.json     after the switch
  python3 check_live.py URL OUT --design off --facts BUILD/FACTS.json --release r1             after the recovery release

Pictures of five pages, phone and desktop, go to OUT. Look at them: a check like this cannot see that a page is ugly.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parents[2]
MOVED = json.loads((REPO / 'tests/release/design/moved.json').read_text())
PAGES = ('/', '/articles', '/media', '/books', '/terminal', '/podcasts', '/charts', '/mining', '/nodes', '/join', '/login', '/about', '/contact', '/search?q=bitcoin', '/sitemap.xml', '/robots.txt')
OLD_LOOK = re.compile(r'#dc2626|bootstrap(?:\.min)?\.css|font-awesome|cdnjs\.cloudflare\.com|fonts\.googleapis\.com', re.I)


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(Stay)


def get(url):
    """Status, address of a redirect, text. Redirects are answers here and are not followed."""
    try:
        with OPEN.open(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (release check)'}), timeout=40) as r:
            return r.status, '', r.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get('Location', ''), e.read().decode('utf-8', 'replace')
    except OSError as e:
        return 0, '', type(e).__name__


def pictures(base, out, article):
    """Opens five pages at two widths: (page, width, what went wrong)."""
    from playwright.sync_api import sync_playwright
    found = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for width, height in ((390, 844), (1440, 900)):
            c = b.new_context(viewport={'width': width, 'height': height}, color_scheme='dark')
            for name, path in (('home', '/'), ('article', article), ('media', '/media'), ('books', '/books'), ('terminal', '/terminal')):
                if not path:
                    continue
                page, bad = c.new_page(), []
                page.on('pageerror', lambda e: bad.append(f'script error: {str(e)[:120]}'))
                page.on('response', lambda r: r.status >= 400 and r.url.startswith(base) and bad.append(f'{r.status} {r.url[len(base):][:90]}'))
                try:
                    page.goto(base + path, wait_until='load', timeout=60000)
                    page.wait_for_timeout(2500)
                    page.screenshot(path=str(out / f'{name}_{width}.jpg'), type='jpeg', quality=80)
                    wide = page.evaluate('document.documentElement.scrollWidth - innerWidth')
                    if wide > 0:
                        bad.append(f'{wide} px wider than the screen')
                except Exception as e:
                    bad.append(type(e).__name__)
                found.append((path, width, bad))
                page.close()
            c.close()
        b.close()
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('base')
    ap.add_argument('out', type=Path)
    ap.add_argument('--design', choices=('on', 'off'), required=True)
    ap.add_argument('--facts', type=Path, help='FACTS.json of the build: the version the site must report')
    ap.add_argument('--release', choices=('rc10', 'r1'), default='rc10')
    ap.add_argument('--no-pictures', action='store_true')
    a = ap.parse_args()
    base, on, bad = a.base.rstrip('/'), a.design == 'on', 0
    a.out.mkdir(parents=True, exist_ok=True)

    def note(ok, what, detail=''):
        nonlocal bad
        bad += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {what}" + (f'\n       {detail}' if detail and not ok else ''), flush=True)

    # 1. does it answer
    status, _, text = get(base + '/health')
    try:
        health = json.loads(text)
    except ValueError:
        health = {}
    seen = ' '.join(str(health.get(k)) for k in ('release', 'release_digest', 'release_integrity'))
    if a.facts:
        facts = json.loads(a.facts.read_text())
        want = facts['startup_r1' if a.release == 'r1' else 'startup']
        note(status == 200 and seen == want, f'/health reports {want}', f'{status} {seen}')
    else:
        note(status == 200 and health.get('release_integrity') == 'ok', f'/health answers: {seen}', f'{status} {seen}')
    with ThreadPoolExecutor(3) as pool:  # the site has four threads: leave one for its visitors
        got = dict(zip(PAGES, pool.map(lambda p: get(base + p), PAGES)))
        note(all(v[0] == 200 for v in got.values()), f'{len(PAGES)} main pages answer 200', str({p: v[0] for p, v in got.items() if v[0] != 200}))
        links = re.findall(r'href="(/articles?/[^"?#]+)"', got['/articles'][2])
        article = links[0] if links else ''
        shown = get(base + article) if article else (0, '', '')
        note(shown[0] == 200, f'an article answers 200 ({article or "no link to an article on /articles"})', str(shown[0]))
        old = dict(zip(MOVED, pool.map(lambda p: get(base + p)[:2], MOVED)))
        note(all(v == (301, MOVED[p]) or v == (301, urljoin(base, MOVED[p])) for p, v in old.items()), f'{len(MOVED)} old addresses lead on',
             str({p: v for p, v in old.items() if v not in ((301, MOVED[p]), (301, urljoin(base, MOVED[p])))})[:600])
    note(get(base + '/no-such-page-' + 'x' * 8)[0] == 404, 'an address that does not exist answers 404')

    # 2. is it the right look, in the code of the pages
    design = {p: 'pp-system.css?v=' in v[2] and 'id="i-logo"' in v[2] for p, v in {**got, article or '/article': shown}.items() if '<html' in v[2]}
    if on:
        note(all(design.values()), f'{len(design)} pages carry the new style sheet and logo', str([p for p, ok in design.items() if not ok]))
        rest = {p: sorted(set(OLD_LOOK.findall(v[2]))) for p, v in {**got, article: shown}.items() if OLD_LOOK.search(v[2])}
        note(not rest, 'no trace of the old look (its red, Bootstrap, Font Awesome, outside fonts)', str(rest))
        files = sorted(set(re.findall(r'(?:href|src)="(/static/[^"]+\.(?:css|js|woff2)[^"]*)"', got['/'][2])))
        gone = {f: s for f in files if (s := get(base + f)[0]) != 200}
        note(files and not gone, f'{len(files)} style sheets, scripts and fonts of the homepage are there', str(gone))
    else:
        note(not any(design.values()), 'the new design does not show yet', str([p for p, ok in design.items() if ok]))

    # 3. does it look right
    if not a.no_pictures:
        found = pictures(base, a.out, article)
        counts = [(p, w, [x for x in bad_ if on or not x.startswith('4')]) for p, w, bad_ in found]  # the old pages ask for things they may not have (401, 404), as before the release
        note(not any(x for *_, x in counts), f'{len(found)} pictures without a script error, a failing request or a page wider than the screen', str([f for f in counts if f[2]])[:900])
        if not on and any(x for *_, x in found):
            print('       old pages, as before the release:', sorted({x for *_, l in found for x in l if x.startswith('4')}))
        print(f'       now look at them: {a.out}')
    print('LIVE CHECK: ' + ('all as expected' if not bad else f'{bad} not as expected'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
