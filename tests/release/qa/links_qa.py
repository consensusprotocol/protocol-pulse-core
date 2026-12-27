#!/usr/bin/env python3
"""Open every link the browser found on the site (shoot.py's results.json files), ours and outside.

  links_qa.py OUT.json --base http://127.0.0.1:5079 RESULTS.json ...

One request at a time per outside host. What does not answer a program with 200 is opened again in a real browser. Statuses that only
mean "no robots" there too are listed apart, not counted as dead."""
import argparse
import asyncio
import json
import re
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
SKIP = re.compile(r'/logout|/checkout|/subscribe/(?!terminal)|/go/|/out/|/unsubscribe|/login/|/oauth|/join/|/api/')  # acts, or leaves the site through a counter: followed by hand
ROBOTS = {401, 402, 403, 405, 406, 429, 503, 999}


class Follow(urllib.request.HTTPRedirectHandler):
    def http_error_308(self, req, fp, code, msg, headers):  # Python 3.10 does not follow this one by itself
        return self.http_error_302(req, fp, 307, msg, headers)


urllib.request.install_opener(urllib.request.build_opener(Follow))


async def browse(urls):
    from playwright.async_api import async_playwright
    out, gate = {}, asyncio.Semaphore(6)

    async def one(browser, url):
        async with gate:
            page = await browser.new_page(user_agent=UA)
            try:
                out[url] = (await page.goto(url, wait_until='domcontentloaded', timeout=40000)).status
            except Exception as e:  # noqa: BLE001
                out[url] = f'{type(e).__name__}: {str(e).splitlines()[0][:70]}'
            await page.close()
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        await asyncio.gather(*(one(browser, u) for u in urls))
        await browser.close()
    return out


def get(url):
    try:
        req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'text/html,*/*', 'Accept-Language': 'en-US,en;q=0.8'})
        with urllib.request.urlopen(req, timeout=20) as r:
            r.read(2048)
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f'{type(e).__name__}: {str(e)[:70]}'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('results', nargs='+')
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--inside', action='store_true', help='our own pages only')
    a = ap.parse_args()
    where = defaultdict(set)
    for f in a.results:
        for r in json.load(open(f)):
            for h in r.get('links', []):
                h = h.split('#')[0]
                h = re.sub(r'^(https://(www\.)?protocolpulse\.io|http://127\.0\.0\.1:\d+)(?=/|$)', a.base, h)
                where[h].add(r['path'])
    ours = sorted(h for h in where if h.startswith(a.base) and not SKIP.search(h))
    outside = defaultdict(list)
    for h in where:
        if not h.startswith(a.base) and not a.inside:
            outside[urlsplit(h).netloc].append(h)
    res = {}
    with ThreadPoolExecutor(8) as ex:
        res.update(zip(ours, ex.map(get, ours)))
        for part in ex.map(lambda hs: {h: get(h) for h in sorted(hs)}, outside.values()):
            res.update(part)
    res.update(asyncio.run(browse([h for h, s in res.items() if s != 200 and not h.startswith(a.base)])))
    dead = {h: s for h, s in res.items() if s != 200 and s not in ROBOTS}
    blocked = {h: s for h, s in res.items() if s in ROBOTS}
    json.dump({'checked': len(res), 'dead': {h: [str(s), sorted(where[h])[:5]] for h, s in dead.items()}, 'no_robots': blocked, 'not_opened': sorted(h for h in where if h not in res)}, open(a.out, 'w'), indent=1)
    for h, s in sorted(dead.items()):
        print('DEAD', s, h, 'on', sorted(where[h])[:3])
    print(f"{len(ours)} of ours, {len(res) - len(ours)} outside on {len(outside)} hosts: {len(dead)} dead, {len(blocked)} refuse programs, {len(where) - len(res)} not opened -> {a.out}")
    return 1 if dead else 0


if __name__ == '__main__':
    sys.exit(main())
