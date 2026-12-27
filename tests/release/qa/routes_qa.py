#!/usr/bin/env python3
"""Every address of the app that a person can open, for a visitor and for each signed-in state.

  routes_qa.py OUT.json --base http://127.0.0.1:5079 [--storage free.json commander.json]

The list comes from the app itself (/__preview/routes), not from a file somebody has to keep up to date. Left out: /admin, /api and
addresses that act when they are opened (checkout, sign-out, tips). /offline carries its styles itself. An address with a variable part needs an example in EXAMPLES or
found on the site; one without an example is reported. A finding is: an answer of 500 or more, an HTML page drawn from a template
outside the new design, a plain "Not Found", a detour that ends in an error or does not end, and an address without an example.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlsplit

ACTS = re.compile(r'^/(admin|api|static|__preview|media/cover|logout|force-logout|oauth|auth/|tip/|terminal/checkout|checkout/|subscribe/premium)'
                  r'|^/v1/|/replies$')
EXAMPLES = {
    '/bitcoin-boomers/episode/<slug>': ['nobody'], '/bitcoin-boomers/social-card/<slug>': ['nobody'],
    '/category/<category>': ['bitcoin', 'regulation', 'mining', 'nosuch'],
    '/charts/embed/<chart_id>': ['price', 'hashrate', 'nosuch'],
    '/data/stage_briefs/<path:filename>': ['nosuch.json'],
    '/go/<string:partner_key>': ['nobody'],
    '/intelligence/scenarios/snapshot/<snapshot_id>': ['nosuch'],
    '/launch-console/<int:seq_id>': ['1'], '/og/<og_type>.png': ['home', 'nosuch'], '/operative/<slug>': ['nobody'],
    '/series/<series_slug>': ['bitcoin-for-beginners', 'nosuch'], '/sponsor/dashboard/<token>': ['nosuch'], '/video/<filename>': ['nosuch.mp4'],
}


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(Stay)


def get(url, cookie=''):
    try:
        r = OPEN.open(urllib.request.Request(url, headers={'Accept': 'text/html', 'Cookie': cookie}), timeout=40)
    except urllib.error.HTTPError as e:
        r = e
    except Exception as e:
        return {'status': type(e).__name__}
    body = r.read(3_000_000).decode('utf8', 'replace')
    return {'status': r.status if hasattr(r, 'status') else r.code, 'type': r.headers.get('Content-Type', '').split(';')[0], 'to': r.headers.get('Location', ''),
            'templates': [t for t in r.headers.get('X-Preview-Templates', '').split(',') if t], 'new': 'pp-system.css' in body or 'class="lockup"' in body, 'size': len(body), 'body': body}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--storage', nargs='*', default=[])
    ap.add_argument('--old', action='store_true', help='the design is off: do not ask for the new look')
    a = ap.parse_args()
    rules = sorted({r['rule'] for r in json.load(urllib.request.urlopen(a.base + '/__preview/routes')) if 'GET' in r['methods'] and not ACTS.search(r['rule'])})
    found = {k: list(v) for k, v in EXAMPLES.items()}
    listing = get(a.base + '/articles')['body'] + get(a.base + '/')['body']
    slugs = list(dict.fromkeys(re.findall(r'href="/articles/([a-z0-9-]*[a-z][a-z0-9-]*)"', listing)))
    found['/articles/<slug>'], found['/intel/<slug>'] = slugs[:4] + ['no-such-article'], slugs[:1]
    found['/articles/<int:article_id>'] = ['1', '999999999']
    found['/bitcoin-boomers/episode/<slug>'] += list(dict.fromkeys(re.findall(r'/bitcoin-boomers/episode/([\w-]+)', get(a.base + '/bitcoin-boomers')['body'])))[:2]
    paths, faults = [], []
    for r in rules:
        if '<' not in r:
            paths.append(r)
        elif found.get(r):
            paths += [re.sub(r'<[^>]+>', x, r) for x in found[r]]
        else:
            faults.append(f'{r}: no example')
    who = {'visitor': ''}
    for f in a.storage:
        who[f.split('/')[-1].split('.')[0]] = '; '.join(f"{c['name']}={c['value']}" for c in json.load(open(f))['cookies'])
    rows = []
    for name, cookie in who.items():
        with ThreadPoolExecutor(6) as ex:
            for p, r in zip(paths, ex.map(lambda p: get(a.base + p, cookie), paths)):
                r['path'], r['who'], hops, end = p, name, 0, r
                while str(end['status']).startswith('30') and hops < 6:
                    url = urljoin(a.base + p, end['to'])
                    if urlsplit(url).netloc != urlsplit(a.base).netloc:
                        r['ends'] = 'outside: ' + url
                        break
                    if ACTS.search(urlsplit(url).path):
                        break
                    end, hops = get(url, cookie), hops + 1
                    r['ends'] = f"{end['status']} {url[len(a.base):]}"
                say = f'{name} {p}'
                if not isinstance(end['status'], int) or end['status'] >= 500:
                    faults.append(f"{say}: {end['status']} {r.get('ends', '')}")
                elif hops and end['status'] != 200 and p != '/newsletter/unsubscribe':  # without its token the page answers 400 and says so
                    faults.append(f"{say}: detour ends at {r['ends']}")
                elif '<html' in end.get('body', '')[:400].lower() and not end['new'] and not 300 <= end['status'] < 400 and not a.old:
                    faults.append(f"{say}: old look, {end['templates']}")
                r.pop('body', None)
                rows.append(r)
    json.dump({'rows': rows, 'findings': faults}, open(a.out, 'w'), indent=1)
    for name in who:
        mine = [r for r in rows if r['who'] == name]
        by = {}
        for r in mine:
            by.setdefault(str(r['status']), []).append(r['path'] + (' > ' + r['ends'] if r.get('ends') else ''))
        print(f'{name}: {len(mine)} addresses; ' + ', '.join(f'{k}: {len(v)}' for k, v in sorted(by.items())))
        for k, v in sorted(by.items()):
            if k != '200':
                print('  ', k, ' | '.join(v))
    print('\n'.join(['findings: %d' % len(faults), *faults]))
    return 1 if faults else 0


if __name__ == '__main__':
    sys.exit(main())
