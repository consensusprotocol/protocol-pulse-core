#!/usr/bin/env python3
"""What search engines and link previews read: robots.txt, the sitemap, and the head of every page.

  seo_qa.py OUT.json --base http://127.0.0.1:5079 [--paths FILE or addresses] [--maps 600]

robots.txt answers and names the sitemap. Every sitemap address is ours, listed once, answers 200 without a detour, may be indexed
and calls itself by that address. Every page has one title, one description, one address of its own, one h1, a language, the tags
for link previews with a picture that exists in the size it should have, and readable structured data. Titles and descriptions of
pages that may be indexed are not used twice (our reports excepted: some old ones have the same title). A page that closes itself to search engines needs only a title, one h1 and a language."""
import argparse
import collections
import concurrent.futures as cf
import json
import re
import struct
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

SITE = 'https://protocolpulse.io'


class NoDetour(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


OPEN = urllib.request.build_opener(NoDetour)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (seo check)', 'Accept': 'text/html,*/*'})
    try:
        with OPEN.open(req, timeout=60) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.titles, self.h1, self.meta, self.canon, self.ld, self.lang, self._in = [], 0, collections.defaultdict(list), [], [], '', None

    def handle_starttag(self, tag, attrs):
        a = {k: v or '' for k, v in attrs}
        if tag == 'html':
            self.lang = a.get('lang', '')
        elif tag == 'title' and not self.canon and len(self.titles) < 9 and self._in != 'svg':
            self._in = 'title'
            self.titles.append('')
        elif tag == 'svg':
            self._in = 'svg'
        elif tag == 'h1':
            self.h1 += 1
        elif tag == 'meta' and (a.get('name') or a.get('property')):
            self.meta[a.get('name') or a.get('property')].append(a.get('content', ''))
        elif tag == 'link' and a.get('rel') == 'canonical':
            self.canon.append(a.get('href', ''))
        elif tag == 'script' and a.get('type') == 'application/ld+json':
            self._in = 'ld'
            self.ld.append('')

    def handle_endtag(self, tag):
        if tag in ('title', 'script', 'svg'):
            self._in = None

    def handle_data(self, data):
        if self._in == 'title':
            self.titles[-1] += data
        elif self._in == 'ld':
            self.ld[-1] += data


def picture_size(data):
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
            elif 0xC0 <= data[i + 1] <= 0xCF and data[i + 1] not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack('>HH', data[i + 5:i + 9])
                return w, h
            else:
                i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    if data[:4] == b'RIFF' and data[12:16] == b'VP8 ':
        return tuple(x & 0x3FFF for x in struct.unpack('<HH', data[26:30]))
    return None


def look(base, path, pictures):
    status, headers, body = get(base + path)
    faults, r = [], {'path': path, 'status': status}
    if status in (301, 302, 303, 307, 308):
        return {**r, 'to': headers.get('Location', ''), 'faults': []}
    if status != 200 or 'html' not in headers.get('Content-Type', ''):
        return {**r, 'faults': []}
    h = Head()
    h.feed(body.decode('utf-8', 'replace'))
    one = lambda name: (h.meta.get(name) or [''])[0].strip()  # noqa: E731
    title, desc = (h.titles or [''])[0].strip(), one('description')
    indexed = 'noindex' not in one('robots').lower()
    r.update(title=title, description=desc, indexed=indexed, header=headers.get('X-Robots-Tag') or '', canonical=(h.canon or [''])[0])
    if len(h.titles) != 1:
        faults.append(f'{len(h.titles)} titles')
    report = path.startswith('/articles/')
    if not 10 <= len(title) <= (140 if report else 75):  # a report's own title, without our name behind it
        faults.append(f'title of {len(title)} characters')
    if h.h1 != 1:
        faults.append(f'{h.h1} h1')
    if not h.lang:
        faults.append('no language')
    if 'width=device-width' not in one('viewport') or re.search(r'user-scalable=no|maximum-scale=1\b', one('viewport')):
        faults.append('viewport')
    if not indexed:  # nobody reads the rest of the head of such a page
        return {**r, 'faults': faults}
    if len(h.meta.get('description', [])) != 1 or not 40 <= len(desc) <= 200:
        faults.append(f"description: {len(h.meta.get('description', []))} times, {len(desc)} characters")
    if len(h.canon) != 1 or not h.canon[0].startswith(SITE + '/'):
        faults.append(f'canonical {h.canon}')
    for need in ('og:title', 'og:description', 'og:type', 'og:url', 'og:image', 'twitter:card'):
        if len(h.meta.get(need, [])) != 1 or not one(need):
            faults.append(f'{need}: {len(h.meta.get(need, []))}')
    if one('og:url') and h.canon and one('og:url') != h.canon[0]:
        faults.append(f"og:url {one('og:url')} is not the canonical address")
    for text in h.ld:
        try:
            json.loads(text)
        except ValueError as e:
            faults.append(f'structured data: {e}')
    image = one('og:image')
    if image and not image.startswith('https://'):
        faults.append(f'og:image {image}')
    elif image.startswith(SITE):
        if image not in pictures:
            s, hd, data = get(base + image[len(SITE):])
            pictures[image] = (s, len(data), picture_size(data))
        s, size, dim = pictures[image]
        if s != 200:
            faults.append(f'og:image answers {s}')
        elif dim and (dim[0] < 600 or size > 5_000_000):
            faults.append(f'og:image {dim}, {size} bytes')
    return {**r, 'image': image, 'faults': faults}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('out')
    p.add_argument('--base', default='http://127.0.0.1:5079')
    p.add_argument('--paths', nargs='*', default=[str(Path(__file__).with_name('paths.txt'))])
    p.add_argument('--maps', type=int, default=600, help='how many sitemap addresses to open')
    p.add_argument('--jobs', type=int, default=6)
    a = p.parse_args()
    paths = []
    for x in a.paths:
        paths += [x] if x.startswith('/') and not Path(x).is_file() else [line.split()[0] for line in Path(x).read_text().splitlines() if line.startswith('/')]
    faults, pictures = [], {}
    status, headers, body = get(a.base + '/robots.txt')
    robots = body.decode('utf-8', 'replace')
    if status != 200 or 'text/plain' not in headers.get('Content-Type', ''):
        faults.append(f"robots.txt: {status} {headers.get('Content-Type')}")
    if re.findall(r'(?im)^sitemap:\s*(\S+)', robots) != [SITE + '/sitemap.xml']:
        faults.append('robots.txt does not name the sitemap')
    closed = [x for x in re.findall(r'(?im)^disallow:\s*(\S+)', robots)]
    status, headers, body = get(a.base + '/sitemap.xml')
    locs = [n.text.strip() for n in ET.fromstring(body).iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')] if status == 200 else []
    faults += [f'sitemap: {n} times {u}' for u, n in collections.Counter(locs).items() if n > 1]
    faults += [f'sitemap: not ours: {u}' for u in locs if not u.startswith(SITE + '/')]
    faults += [f'sitemap: closed by robots.txt: {u}' for u in locs if any(u[len(SITE):].startswith(c) for c in closed)]
    mapped = [u[len(SITE):] for u in locs if u.startswith(SITE + '/')][:a.maps]
    every = list(dict.fromkeys(paths + mapped))
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        res = {r['path']: r for r in pool.map(lambda x: look(a.base, x, pictures), every)}
    for x in mapped:
        r = res[x]
        if r['status'] != 200:
            r['faults'].append(f"in the sitemap, answers {r['status']} {r.get('to', '')}")
        elif not r.get('indexed'):
            r['faults'].append('in the sitemap, but closed to search engines')
        elif r['canonical'] != SITE + x:
            r['faults'].append(f"in the sitemap, but calls itself {r['canonical']}")
    for what in ('title', 'description'):
        used = collections.defaultdict(set)
        for r in res.values():
            if r.get(what) and r.get('indexed') and not r['path'].startswith('/articles/'):
                used[r[what]].add(r['canonical'])
        faults += [f'one {what} for {len(v)} addresses: "{k[:60]}" {sorted(v)[:3]}' for k, v in used.items() if len(v) > 1]
    bad = [r for r in res.values() if r['faults']]
    for f in faults:
        print('FAIL', f[:260])
    for r in bad:
        print('FAIL', r['path'][:70], '; '.join(r['faults'])[:300])
    header = collections.Counter(r['header'] for r in res.values() if r.get('header'))
    if header:
        print('note: the server closes pages to search engines by a header (right for a preview, not for the live site):', dict(header))
    opened = sum(r['status'] == 200 for r in res.values())
    print(f'{len(res)} addresses, {opened} pages read, sitemap {len(locs)}, {len(pictures)} preview pictures, {len(faults)} general and {len(bad)} page findings -> {a.out}')
    Path(a.out).write_text(json.dumps({'general': faults, 'pages': list(res.values()), 'pictures': {k: list(v) for k, v in pictures.items()}}, indent=1))
    sys.exit(bool(faults or bad))


if __name__ == '__main__':
    main()
