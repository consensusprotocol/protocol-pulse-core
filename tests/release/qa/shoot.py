#!/usr/bin/env python3
"""Load pages of the isolated preview in Chromium, check them and take screenshots.

  shoot.py OUT --base http://127.0.0.1:5079 --paths / /articles --views 390 1440 --themes dark light [--full] [--jobs 6] [--no-shots]

Per page, view and theme it records: HTTP status, console and page errors, failed and third-party requests, transfer size
(Chromium's encodedDataLength), FCP / LCP / CLS, horizontal overflow, text contrast (WCAG AA, computed from painted
backgrounds), tap targets under 44 px on mobile, headings order, and leftovers of the old identity (colours, Bootstrap,
Font Awesome). Results: OUT/results.json. Exit code 1 when any page fails a hard check.
"""
import argparse
import asyncio
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
AUDIT = (HERE / 'audit.js').read_text()


async def one(ctx_factory, a, path, view, theme, out):
    ctx = await ctx_factory(view, theme)
    page = await ctx.new_page()
    rec = {'path': path, 'view': view, 'theme': theme, 'console': [], 'errors': [], 'failed': [], 'http': [], 'hosts': {}, 'bytes': 0, 'requests': 0}
    cdp = await ctx.new_cdp_session(page)
    await cdp.send('Network.enable')
    types = {}
    cdp.on('Network.responseReceived', lambda e: types.__setitem__(e['requestId'], (e['response']['url'], e['type'])))

    def done(e):
        rec['bytes'] += int(e['encodedDataLength'])
        rec['requests'] += 1
        u, t = types.get(e['requestId'], ('', ''))
        h = urlsplit(u).hostname or '-'
        rec['hosts'][h] = rec['hosts'].get(h, 0) + int(e['encodedDataLength'])
    cdp.on('Network.loadingFinished', done)
    page.on('console', lambda m: rec['console'].append(m.text[:300]) if m.type == 'error' else None)
    page.on('pageerror', lambda e: rec['errors'].append(str(e)[:300]))
    page.on('requestfailed', lambda r: rec['failed'].append(f'{r.url[:160]} {r.failure}'))
    page.on('response', lambda r: rec['http'].append(f'{r.status} {r.url[:160]}') if r.status >= 400 else None)
    try:
        r = await page.goto(a.base + path, wait_until='load', timeout=40000)
        rec['status'] = r.status
        rec['templates'] = r.headers.get('x-preview-templates', '')
        await page.wait_for_timeout(a.settle)
        rec['initial_bytes'], rec['initial_requests'] = rec['bytes'], rec['requests']
        if r.status == a.expect != 200:  # the page's own status is intended; anything else that fails still counts
            rec['http'] = [x for x in rec['http'] if x != f'{r.status} {(a.base + path)[:160]}']
            rec['console'] = [x for x in rec['console'] if f'status of {r.status}' not in x]
        rec['audit'] = await page.evaluate(AUDIT, {'mobile': view < 700})
        if not a.no_shots:
            name = re.sub(r'[^a-z0-9]+', '-', path.lower()).strip('-') or 'home'
            f = out / f'{name}_{view}_{theme}.jpg'
            if a.full:  # scroll through once so lazy images load
                await page.evaluate("async()=>{const h=Math.min(document.body.scrollHeight,16000);for(let y=0;y<h;y+=900){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}scrollTo(0,0);await new Promise(r=>setTimeout(r,250))}")
            size = await page.evaluate('[document.documentElement.scrollWidth,document.documentElement.scrollHeight]')
            await page.screenshot(path=str(f), type='jpeg', quality=72, full_page=a.full, clip={'x': 0, 'y': 0, 'width': view, 'height': min(size[1], a.maxh)} if a.full else None)
            rec['shot'] = str(f)
    except Exception as e:  # a page that cannot be measured is a failure, not a skipped row
        rec['errors'].append(f'{type(e).__name__}: {str(e)[:200]}')
    await ctx.close()
    return rec


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--base', default='http://127.0.0.1:5079'); ap.add_argument('--paths', nargs='+', default=['/'])
    ap.add_argument('--views', nargs='+', type=int, default=[390, 1440]); ap.add_argument('--themes', nargs='+', default=['dark'])
    ap.add_argument('--full', action='store_true'); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--settle', type=int, default=1200)
    ap.add_argument('--no-shots', action='store_true'); ap.add_argument('--maxh', type=int, default=9000); ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--storage', help='signed-in browser state from session.py')
    ap.add_argument('--expect', type=int, default=200, help='the status these pages should answer with, e.g. 404')
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--force-color-profile=srgb'])

        async def ctx_factory(view, theme):
            h = {320: 640, 390: 844, 430: 932, 768: 1024, 1024: 768}.get(view, 900)
            c = await b.new_context(viewport={'width': view, 'height': h}, device_scale_factor=1, is_mobile=view < 700, has_touch=view < 700,
                                    color_scheme=theme, reduced_motion='reduce', storage_state=a.storage, locale='en-US', timezone_id='America/New_York')
            await c.add_init_script(f"try{{localStorage.setItem('pp-theme','{theme}')}}catch(e){{}}" + VITALS)
            return c
        sem = asyncio.Semaphore(a.jobs)

        async def job(*x):
            async with sem:
                return await one(ctx_factory, a, *x, out)
        res = await asyncio.gather(*(job(p_, v, t) for p_ in a.paths for v in a.views for t in a.themes))
        await b.close()
    (out / 'results.json').write_text(json.dumps(res, indent=1))
    bad = 0
    for r in res:
        au = r.get('audit') or {}
        hard = bool(r['errors'] or r['console'] or r['http'] or r.get('status') != a.expect or au.get('overflow') or au.get('contrast') or au.get('legacy') or au.get('small'))
        bad += hard
        if a.quiet and not hard:
            continue
        print(f"{'FAIL' if hard else 'ok  '} {r['path']:<30} {r['view']:>4} {r['theme']:<5} {r.get('status')} {r.get('initial_bytes', 0) / 1024:6.0f}KB {r.get('initial_requests', 0):>3}req "
              f"fcp {au.get('fcp')} lcp {au.get('lcp')} cls {au.get('cls')} ovf {au.get('overflow')} contrast {len(au.get('contrast', []))} small {len(au.get('small', []))} legacy {len(au.get('legacy', []))} "
              f"head {len(au.get('headings', []))} tiny {len(au.get('tinyDisplay', []))} mono {len(au.get('monoText', []))} err {len(r['errors']) + len(r['console'])} http {len(r['http'])}")
    print(f'{len(res)} loads, {bad} with a hard finding -> {out}/results.json')
    return 1 if bad else 0


VITALS = """;window.__v={cls:0,lcp:0};try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__v.cls+=e.value}).observe({type:'layout-shift',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries())window.__v.lcp=Math.round(e.startTime)}).observe({type:'largest-contentful-paint',buffered:true})}catch(e){}"""

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
