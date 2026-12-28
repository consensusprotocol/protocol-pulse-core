#!/usr/bin/env python3
"""A page left open while its sources stop answering: load it, cut every outside host, then move the browser's clock forward
(Playwright's clock, "like closing the laptop lid") by 2 hours, 30 hours and 4 days.

  aging_qa.py OUT.json --base http://127.0.0.1:5079 --paths ... [--shots DIR]

A finding: something still marked live past its time, or a number that a script wrote from live data and that is still on show, without
a label, after the data has expired."""
import argparse
import asyncio
import json
import re
import sys
from pathlib import Path

from playwright.async_api import async_playwright

HOUR = 3600
HIDE = ':is(.is-unavailable,[data-none]) .val{display:none!important}'
STALE = {'price': HOUR / 6, 'price24': 3 * HOUR, 'blocks': HOUR / 12, 'fees': HOUR / 12, 'diff': HOUR / 2, 'hash': 3 * HOUR, 'mempool': HOUR / 12}
# left out by the watcher: headings, and [data-stats], where every figure has its dates beside it
# FINE: numbers a script writes that do not come from an outside source: the clock, a date, our own records, what a visitor typed
WATCH = r"""() => {  // from the moment the parser is done, which is before the first deferred script runs
  window.__wrote = new Set();
  const skip = n => { const e = n.nodeType === 1 ? n : n.parentElement; return !e || !!e.closest('svg,script,style,title,h1,h2,h3,pre,[data-path],[data-stats],[aria-live]'); };
  const note = n => { if (skip(n)) return; if (n.nodeType === 3) return void window.__wrote.add(n); const w = document.createTreeWalker(n, 4); while (w.nextNode()) if (!skip(w.currentNode)) window.__wrote.add(w.currentNode); };
  document.addEventListener('readystatechange', () => {
    if (document.readyState === 'interactive') new MutationObserver(list => list.forEach(m => { if (m.type === 'characterData') note(m.target); else m.addedNodes.forEach(note); })).observe(document.documentElement, {subtree: true, childList: true, characterData: true});
  });
}"""
LOOK = r"""() => {
  const out = {marks: [], numbers: []}, seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && s.display !== 'none' && parseFloat(s.fontSize) > 0; };
  const now = window.PP && PP.now ? PP.now() : Date.now();
  document.querySelectorAll('[data-state]').forEach(e => { if (seen(e)) out.marks.push([e.dataset.state, e.dataset.st || '', null]); });
  document.querySelectorAll('[data-panel][data-at]').forEach(e => { if (seen(e)) out.marks.push(['panel', e.dataset.st || '', +e.dataset.at ? (now - e.dataset.at) / 1000 / (e.dataset.max / 1000) : 99]); });
  (window.__wrote || new Set()).forEach(n => {
    const e = n.parentElement; if (!n.isConnected || !e || !/\d/.test(n.data) || !seen(e)) return;
    const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (b.width < 1 || b.height < 1) return;
    const holder = e.closest('[data-state],[data-panel]'), st = holder ? holder.dataset.st || '' : 'none';
    out.numbers.push([n.data.trim().slice(0, 400), st, e.closest('[id]') ? e.closest('[id]').id : '', (e.className && e.className.baseVal === undefined ? e.className : '') + ' ' + [...e.attributes].filter(a => a.name.startsWith('data-')).map(a => a.name).join(' ')]);
  });
  return out;
}"""
FINE = re.compile(r'\d\d:\d\d|\bET\b|^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d|unavailable|not checked', re.I)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--paths', nargs='+', required=True)
    ap.add_argument('--shots')
    ap.add_argument('--storage', help='signed-in browser state from session.py')
    ap.add_argument('--jobs', type=int, default=6)
    ap.add_argument('--plant', action='store_true', help='test of this checker: serve the style sheet without the rule that hides expired values; every page must fail')
    a = ap.parse_args()
    res = []
    if a.shots:
        Path(a.shots).mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        async def one(path):
            ctx = await b.new_context(storage_state=a.storage, viewport={'width': 1280, 'height': 900}, color_scheme='light', service_workers='block')
            page = await ctx.new_page()
            errors, steps = [], {}
            page.on('pageerror', lambda e: errors.append(str(e)[:160]))
            await page.clock.install()
            await page.add_init_script(f'({WATCH})()')
            if a.plant:
                async def without(route):
                    r = await route.fetch()
                    css = await r.text()
                    assert HIDE in css
                    await route.fulfill(response=r, body=css.replace(HIDE, ''))
                await page.route('**/pp-system*.css*', without)
            await page.goto(a.base + path, wait_until='load')
            await page.wait_for_timeout(2500)
            steps['now'] = await page.evaluate(LOOK)

            async def cut(route):
                await (route.continue_() if route.request.url.startswith((a.base, 'data:', 'blob:')) else route.abort())
            await page.route('**/*', cut)
            at = 0
            for name, hours in (('2 h', 2), ('30 h', 30), ('4 days', 96)):
                await page.clock.fast_forward(int((hours - at) * HOUR * 1000))
                at = hours
                await page.wait_for_timeout(1700)
                steps[name] = await page.evaluate(LOOK)
                if a.shots:
                    f = re.sub(r'[^a-z0-9]+', '-', path.lower()).strip('-') or 'home'
                    await page.screenshot(path=f"{a.shots}/{f}_{name.replace(' ', '')}.jpg", type='jpeg', quality=70, full_page=True)
            await ctx.close()
            res.append({'path': path, 'errors': errors, 'steps': steps})
        gate = asyncio.Semaphore(a.jobs)

        async def gated(p):
            async with gate:
                await one(p)
        await asyncio.gather(*(gated(p) for p in a.paths))
        await b.close()
    bad = 0
    for r in sorted(res, key=lambda r: a.paths.index(r['path'])):
        faults = list(r['errors'])
        for name, hours in (('2 h', 2), ('30 h', 30), ('4 days', 96)):
            s = r['steps'][name]
            for kind, st, age in s['marks']:
                late = age > 1 if kind == 'panel' else hours * HOUR > STALE.get(kind, 0)
                if st == 'live' and late:
                    faults.append(f'{name}: {kind} still marked live')
                if hours == 96 and st != 'unavailable' and (kind != 'panel' or age > 12):
                    faults.append(f'{name}: {kind} is {st or "without a state"}, not unavailable')
        left = [n for n in r['steps']['4 days']['numbers'] if not FINE.search(n[0]) and n in [x for x in r['steps']['now']['numbers']] or n[1] == 'unavailable' and re.search(r'\d', n[0]) and not FINE.search(n[0])]
        r['left'] = left
        faults += [f'4 days: "{t[:60]}" still on show ({i or c.strip()})' for t, st, i, c in left]
        r['faults'] = sorted(set(faults), key=faults.index)
        bad += bool(faults)
        live = sum(m[1] == 'live' for m in r['steps']['now']['marks'])
        print('ok  ' if not faults else 'FAIL', f"{r['path']:26} live at first {live:2} of {len(r['steps']['now']['marks']):2}, script numbers {len(r['steps']['now']['numbers']):3}", '; '.join(r['faults'][:6])[:420])
    json.dump(res, open(a.out, 'w'), indent=1)
    print(f'{len(res)} pages, {bad} with a finding -> {a.out}')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
