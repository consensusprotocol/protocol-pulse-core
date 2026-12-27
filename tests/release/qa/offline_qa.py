#!/usr/bin/env python3
"""Every page with every outside source down, for the server (preview.sh with PP_PREVIEW_OFFLINE=1) and for the browser.

  offline_qa.py OUT --base http://127.0.0.1:5087 --paths / /terminal ... [--storage member.json]

A page passes when it answers, raises no script error, shows nothing half-filled (NaN, undefined, null, Infinity, a
placeholder that never went away, "Loading" after ten seconds) and marks no outside number as live."""
import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

PROBE = r"""() => {
  const vis = e => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && e.getBoundingClientRect().height > 0, out = {broken: [], waiting: [], live: [], skeleton: 0, unavailable: 0, zero: []};
  const w = document.createTreeWalker(document.querySelector('main') || document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const e = w.currentNode.parentElement, t = w.currentNode.nodeValue.trim(); if (!t || /^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT)$/.test(e.tagName) || !vis(e)) continue;
    if (/\bNaN\b|\bundefined\b|\bInfinity\b|\[object |\{\{|\bnull\b/.test(t)) out.broken.push(t.slice(0, 60));
    if (/^(loading|reading|checking|connecting|fetching)\b[^.]*(\u2026|\.\.\.)$|^loading\b/i.test(t)) out.waiting.push(t.slice(0, 60));
    if (/^\$0(\.0+)?$|^0 (EH\/s|sat\/vB|tx)$/.test(t) && !e.closest('.plan')) out.zero.push(t); }
  const main = document.querySelector('main') || document.body;
  main.querySelectorAll('.sk').forEach(e => { if (vis(e)) out.skeleton++; });
  document.querySelectorAll('.is-live,.state--live').forEach(e => { if (vis(e)) out.live.push((e.dataset.state || e.className) + ' ' + e.textContent.trim().replace(/\s+/g, ' ').slice(0, 50)); });
  document.querySelectorAll('.is-unavailable,.state--unavailable,.unav').forEach(e => { if (vis(e)) out.unavailable++; });
  return out; }"""


# our own recorded readings, kept on this server: not an outside source
OWN = re.compile(r'is-live (Unusual today|Morning brief|Network monitor|On the network|On the chain|Options|Futures|Mood|Outside Bitcoin|Today|On the Terminal now|Filings at the SEC)|^state state--live live$')


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--base', default='http://127.0.0.1:5087')
    ap.add_argument('--paths', nargs='+', required=True)
    ap.add_argument('--view', type=int, default=1280)
    ap.add_argument('--theme', default='light')
    ap.add_argument('--jobs', type=int, default=10)
    ap.add_argument('--wait', type=int, default=10500)
    ap.add_argument('--storage')
    ap.add_argument('--shots', action='store_true')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    from playwright.async_api import async_playwright
    host = urlsplit(a.base).netloc
    async with async_playwright() as p:
        b, sem = await p.chromium.launch(), asyncio.Semaphore(a.jobs)

        async def one(path):
            async with sem:
                c = await b.new_context(viewport={'width': a.view, 'height': 900}, color_scheme=a.theme, storage_state=a.storage, locale='en-US', timezone_id='America/New_York')
                g = await c.new_page()
                r = {'path': path, 'errors': [], 'http': []}
                await g.route(lambda u: urlsplit(u).netloc != host, lambda route: route.abort())
                g.on('pageerror', lambda e: r['errors'].append(str(e)[:200]))
                g.on('response', lambda x: r['http'].append(f'{x.status} {urlsplit(x.url).path}') if x.status >= 500 else None)
                try:
                    r['status'] = (await g.goto(a.base + path, wait_until='load', timeout=40000)).status
                    await g.wait_for_timeout(a.wait)
                    r.update(await g.evaluate(PROBE))
                    if a.shots:
                        await g.screenshot(path=str(a.out / (re.sub(r'[^a-z0-9]+', '-', path.lower()).strip('-') or 'home')) + '.jpg', type='jpeg', quality=70, full_page=True)
                except Exception as e:
                    r['errors'].append(f'{type(e).__name__}: {str(e)[:160]}')
                await c.close()
                return r
        res = await asyncio.gather(*(one(x) for x in a.paths))
        await b.close()
    (a.out / 'offline.json').write_text(json.dumps(res, indent=1))
    bad = 0
    for r in res:
        r['live'] = [x for x in r.get('live', []) if not OWN.search(x)]
        why = {k: r[k] for k in ('errors', 'http', 'broken', 'waiting', 'live', 'zero') if r.get(k)}
        if r.get('skeleton'):
            why['skeleton'] = r['skeleton']
        if r.get('status') != 200:
            why['status'] = r.get('status')
        bad += bool(why)
        print(f"{'FAIL' if why else 'ok  '} {r['path']:<34} unavailable marks {r.get('unavailable', 0):>2} {json.dumps(why, ensure_ascii=False)[:420] if why else ''}")
    print(f'{len(res)} pages, {bad} with a finding')
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
