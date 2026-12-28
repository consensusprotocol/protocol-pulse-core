#!/usr/bin/env python3
"""Load pages of the isolated preview in Chromium, check them and take screenshots.

  shoot.py OUT --base http://127.0.0.1:5079 --paths / /articles --views 390 1440 --themes dark light [--full] [--jobs 6] [--no-shots]

Per page, view and theme it records: HTTP status, console and page errors, failed and third-party requests, transfer size
(Chromium's encodedDataLength), FCP / LCP / CLS, horizontal overflow, text contrast (WCAG AA, computed from painted
backgrounds), text printed over other text, text that leaves its frame or is cut through the middle, tap targets under 44 px on phones and tablets, headings order, and leftovers of the old identity
(colours, Bootstrap, Font Awesome). A view is a width (the usual height comes with it) or a window, 1366x650. --text 2 doubles the size of all text first, as a phone's own setting does. Results: OUT/results.json. Exit code 1 when any page fails a hard check.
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


FOCUS = """() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e), r = e.getBoundingClientRect();
  const ring = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2) || (s.boxShadow && s.boxShadow !== 'none'); if (e.tagName === 'IFRAME' || e.closest('.cf-turnstile')) return {key: 'outside', ok: true}; /* Cloudflare's own box */
  const x = Math.min(Math.max(r.left + r.width / 2, 0), innerWidth - 1), y = Math.min(Math.max(r.top + Math.min(r.height / 2, 20), 0), innerHeight - 1), hit = document.elementFromPoint(x, y);
  const seen = r.bottom > 0 && r.top < innerHeight && r.width > 0 && !!hit && (hit === e || e.contains(hit) || hit.contains(e));
  window.__last = e; e.__n = e.__n || (window.__n = (window.__n || 0) + 1); return {key: e.__n, ok: !!ring && seen, what: e.tagName.toLowerCase() + ' ' + (e.getAttribute('aria-label') || e.textContent || e.name || '').trim().slice(0, 40), ring: !!ring, seen}; }"""


AFTER_BOX = """() => { const after = (x, y) => !!(x.compareDocumentPosition(y) & 4), l = window.__last,
    all = [...document.querySelectorAll('a[href],button,input,select,textarea,summary')].filter(e => !e.closest('.cf-turnstile') && e.getBoundingClientRect().height),
    boxes = [...document.querySelectorAll('.cf-turnstile')],
    b = boxes.find(x => x.contains(document.activeElement)) || (l && boxes.find(x => after(l, x) && !all.some(c => after(l, c) && after(c, x)))); /* it may reload and drop the cursor */
  const n = b && all.find(e => after(b, e)); if (n) n.focus({focusVisible: true}); return !!n; }"""


CONTROLS = """() => [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,summary,[tabindex="0"]')].filter(e => !e.disabled && e.tabIndex >= 0 && !e.closest('.cf-turnstile,[inert]')
  && !(e.type === 'radio' && !e.checked) && e.checkVisibility({checkVisibilityCSS: true}) && e.getBoundingClientRect().width > 0).length"""


async def focus(page):
    """Press Tab through the page: every stop must show a ring and be on screen, not covered; and no visible control may be left out."""
    seen, bad, outside, around, f = set(), [], 0, False, None
    want = await page.evaluate(CONTROLS)
    await page.evaluate("document.activeElement && document.activeElement.blur()")
    for _ in range(400):
        await page.keyboard.press('Tab')
        f = await page.evaluate(FOCUS)
        if f and f['key'] == 'outside':  # Cloudflare's box can hold the key: go on with the first control after it
            outside += 1
            if outside % 3 or outside > 30:
                continue
            await page.evaluate(AFTER_BOX)
            f = await page.evaluate(FOCUS)
        if f is None and await page.evaluate(AFTER_BOX):
            f = await page.evaluate(FOCUS)
        if f is None and not around:  # the end of the page: a page that puts the cursor in a field starts in the middle
            around = True
            continue
        if f is None or f['key'] in seen:
            break
        if f['key'] == 'outside':
            continue
        seen.add(f['key'])
        if not f['ok']:  # the page may still be scrolling to it
            await page.wait_for_timeout(250)
            f = await page.evaluate(FOCUS) or f
        if not f['ok']:
            bad.append(f)
    if len(seen) < want * .97 - 1:
        bad.append({'what': f'only {len(seen)} of {want} controls reached', 'ring': None, 'seen': None})
    return {'stops': len(seen), 'controls': want, 'bad': bad}


HEIGHTS = {320: 640, 390: 844, 430: 932, 768: 1024, 1024: 768}


def window(s):
    w, _, h = s.partition('x')
    return int(w), int(h or HEIGHTS.get(int(w), 900)), s


async def one(ctx_factory, a, path, win, theme, out):
    ctx = await ctx_factory(win, theme)
    view, _, label = win
    page = await ctx.new_page()
    rec = {'path': path, 'view': label, 'theme': theme, 'console': [], 'errors': [], 'failed': [], 'http': [], 'hosts': {}, 'bytes': 0, 'requests': 0}
    cdp = await ctx.new_cdp_session(page)
    await cdp.send('Network.enable')
    if a.slow:  # Chrome's "fast 4G" and a mid-range phone: 60 ms, 9 Mbit/s, a quarter of this processor
        await cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 60, 'downloadThroughput': 9e6 / 8, 'uploadThroughput': 1.5e6 / 8})
        await cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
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
        if a.text != 1:
            await page.evaluate(TEXT, a.text)
            await page.wait_for_timeout(250)
        if a.scroll:
            for y in range(300, 12000, 300):
                if not await page.evaluate('y => { scrollTo(0, y); return y < document.documentElement.scrollHeight - innerHeight }', y):
                    break
                await page.wait_for_timeout(420)
            await page.wait_for_timeout(600)
            await page.evaluate('scrollTo(0, 0)')
        rec['audit'] = await page.evaluate(AUDIT, {'mobile': view < 1000})
        rec['links'] = await page.evaluate("[...new Set([...document.querySelectorAll('a[href]')].map(e=>e.href))].filter(h=>/^https?:/.test(h))")
        if not a.no_shots:
            name = re.sub(r'[^a-z0-9]+', '-', path.lower()).strip('-') or 'home'
            f = out / f'{name}_{label}_{theme}.jpg'
            if a.full:  # scroll through once so lazy images load
                await page.evaluate("async()=>{const h=Math.min(document.body.scrollHeight,16000);for(let y=0;y<h;y+=900){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}scrollTo(0,0);await new Promise(r=>setTimeout(r,250))}")
            size = await page.evaluate('[document.documentElement.scrollWidth,document.documentElement.scrollHeight]')
            await page.screenshot(path=str(f), type='jpeg', quality=72, full_page=a.full, clip={'x': 0, 'y': 0, 'width': view, 'height': min(size[1], a.maxh)} if a.full else None)
            rec['shot'] = str(f)
        if a.focus:  # after the picture: the walk scrolls the page and its menus
            rec['focus'] = await focus(page)
    except Exception as e:  # a page that cannot be measured is a failure, not a skipped row
        rec['errors'].append(f'{type(e).__name__}: {str(e)[:200]}')
    await ctx.close()
    return rec


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--base', default='http://127.0.0.1:5079'); ap.add_argument('--paths', nargs='+', default=['/'])
    ap.add_argument('--views', nargs='+', type=window, default=[window('390'), window('1440')]); ap.add_argument('--themes', nargs='+', default=['dark'])
    ap.add_argument('--full', action='store_true'); ap.add_argument('--jobs', type=int, default=6); ap.add_argument('--settle', type=int, default=1200)
    ap.add_argument('--no-shots', action='store_true'); ap.add_argument('--maxh', type=int, default=9000); ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--focus', action='store_true', help='press Tab through every control: each needs a visible ring, on screen')
    ap.add_argument('--scroll', action='store_true', help='scroll to the end at reading pace first: what loads on the way must not move the page either')
    ap.add_argument('--slow', action='store_true', help='throttled phone; use with --jobs 1')
    ap.add_argument('--text', type=float, default=1, help='make all text this many times as large before the checks')
    ap.add_argument('--storage', help='signed-in browser state from session.py')
    ap.add_argument('--expect', type=int, default=200, help='the status these pages should answer with, e.g. 404')
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--force-color-profile=srgb'])

        async def ctx_factory(win, theme):
            view, h, _ = win
            c = await b.new_context(viewport={'width': view, 'height': h}, device_scale_factor=1, is_mobile=view < 700, has_touch=view < 1000,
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
        hard = bool(r['errors'] or r['console'] or r['http'] or r.get('status') != a.expect or au.get('overflow') or au.get('contrast') or au.get('legacy') or au.get('small') or au.get('tinyDisplay') or au.get('hollow') or au.get('overlap') or au.get('spill') or au.get('cut') or au.get('headings') or au.get('monoText') or au.get('noName') or au.get('noAlt') or au.get('label') or au.get('hole') or (r.get('focus') or {}).get('bad')
                    or (a.text == 1 and (au.get('cls') or 0) > .1))  # the page jumped while it filled
        bad += hard
        if a.quiet and not hard:
            continue
        print(f"{'FAIL' if hard else 'ok  '} {r['path']:<30} {r['view']:>8} {r['theme']:<5} {r.get('status')} {r.get('initial_bytes', 0) / 1024:6.0f}KB {r.get('initial_requests', 0):>3}req "
              f"fcp {au.get('fcp')} lcp {au.get('lcp')} cls {au.get('cls')} ovf {au.get('overflow')} contrast {len(au.get('contrast', []))} small {len(au.get('small', []))} legacy {len(au.get('legacy', []))} "
              f"head {len(au.get('headings', []))} tiny {len(au.get('tinyDisplay', []))} mono {len(au.get('monoText', []))} hollow {len(au.get('hollow', []))} overlap {len(au.get('overlap', []))} spill {len(au.get('spill', []))} cut {len(au.get('cut', []))} noname {len(au.get('noName', []))} noalt {au.get('noAlt', 0)} label {len(au.get('label', []))} hole {len(au.get('hole', []))} err {len(r['errors']) + len(r['console'])} http {len(r['http'])}" + (f" focus {r['focus']['stops'] - len(r['focus']['bad'])}/{r['focus']['controls']}" if r.get('focus') else ''))
    print(f'{len(res)} loads, {bad} with a hard finding -> {out}/results.json')
    return 1 if bad else 0


TEXT = """times => { const all = [...document.querySelectorAll('body *')].filter(e => !e.closest('svg')).map(e => [e, parseFloat(getComputedStyle(e).fontSize)]);
  for (const [e, size] of all) if (size) e.style.setProperty('font-size', size * times + 'px', 'important'); }"""

# Every jump counts, also one that Chrome marks as "after an input": nobody touches the page before it is measured, but the test browser sets the size of the
# window at the start, and Chrome takes that for an input for half a second. That is when the fonts arrive.
VITALS = """;window.__v={cls:0,lcp:0,moved:[]};try{new PerformanceObserver(l=>{for(const e of l.getEntries()){window.__v.cls+=e.value;
if(e.value>.02)window.__v.moved.push(Math.round(e.startTime)+' ms: '+e.sources.slice(0,3).map(s=>{const n=s.node&&(s.node.nodeType===1?s.node:s.node.parentElement),p=s.previousRect,c=s.currentRect;
return(n?n.tagName.toLowerCase()+'.'+(n.className.baseVal??n.className):'?')+' '+[p.x,p.y,p.width,p.height].map(Math.round)+' to '+[c.x,c.y,c.width,c.height].map(Math.round)}).join('; '))}}).observe({type:'layout-shift',buffered:true});
new PerformanceObserver(l=>{for(const e of l.getEntries())window.__v.lcp=Math.round(e.startTime)}).observe({type:'largest-contentful-paint',buffered:true})}catch(e){}"""

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
