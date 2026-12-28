#!/usr/bin/env python3
"""Every line chart on the site, in a real browser: it draws, each range button redraws it, the arrow keys read out
the value that is in the data, and the figures beside it belong to the chosen range. One series of its own ends in the
evening, when it is already tomorrow in UTC: no label may name that day.

  charts_qa.py OUT.json --base http://127.0.0.1:5079 [--paths ...]"""
import argparse
import asyncio
import json
import sys

from playwright.async_api import async_playwright

PATHS = ['/terminal', '/charts', '/sentiment', '/mining', '/nodes', '/sovereign-money', '/wall', '/charts/embed/price', '/charts/embed/hashrate', '/charts/embed/fear-greed']
LOOK = r"""async (fig) => {
  const id = fig.dataset.chart, d = JSON.parse(document.getElementById(id).textContent), out = [], plot = fig.querySelector('.ch__plot');
  const wait = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
  const press = async (k, shift) => { plot.dispatchEvent(new KeyboardEvent('keydown', {key: k, shiftKey: !!shift, bubbles: true, cancelable: true})); await wait(); };
  const num = t => { const m = t.replace(/\u2212/g, '-').match(/-?[\d,]*\.?\d+/); return m ? parseFloat(m[0].replace(/,/g, '')) : NaN; };
  const views = [...document.querySelectorAll(`[data-ranges="${id}"] button`)];
  for (const b of (views.length ? views : [null])) {
    if (b) b.click(); await wait();
    const name = b ? b.textContent.trim() : 'whole', bad = [], days = b ? +b.dataset.days : d.days || 0;
    const line = fig.querySelector('path.l'), pts = d.series[0].p.slice(); if (!line) { out.push([name, 'no line']); continue; }
    if (/NaN|Infinity|undefined/.test(fig.innerHTML)) bad.push('broken number in the drawing');
    const box = plot.getBoundingClientRect(), l = line.getBoundingClientRect();
    if (l.left < box.left - 3 || l.right > box.right + 3 || l.top < box.top - 3 || l.bottom > box.bottom + 3) bad.push('line leaves its frame');
    const ticks = [...fig.querySelectorAll('text.tick')], base = ticks.filter(t => t.getAttribute('y') > box.height - 10).map(t => t.getBoundingClientRect()).sort((a, c) => a.left - c.left);
    if (base.length < 2) bad.push('fewer than two dates'); if (base.some((r, i) => i && r.left < base[i - 1].right + 2)) bad.push('dates overlap');
    if (b && b.getAttribute('aria-pressed') !== 'true') bad.push('button not marked as chosen');
    const inData = v => d.series.some(s => s.p.some(p => Math.abs(p[1] - v) <= Math.max(Math.abs(p[1]) * .0051, d.y === 'usd' ? .51 : .051)));
    for (const [k, shift] of [['End', 0], ['ArrowLeft', 1], ['ArrowLeft', 0], ['Home', 0]]) {
      await press(k, shift); const said = fig.querySelector('.ch__tip b'), tip = fig.querySelector('.ch__tip');
      if (!said || tip.hidden) { bad.push(k + ': no readout'); continue; }
      const v = num(said.textContent), live = k === 'End' && d.live; if (!live && !inData(v)) bad.push(`${k}: says ${said.textContent}, not in the data`);
      const t = tip.getBoundingClientRect(), f = fig.getBoundingClientRect(); if (t.left < f.left - 1 || t.right > f.right + 1) bad.push(k + ': readout leaves the chart');
    }
    if (!fig.querySelector('[aria-live]').textContent) bad.push('nothing said to a screen reader');
    const s = document.querySelector(`[data-stats="${id}"]`);
    if (s && !d.live) { const end = pts[pts.length - 1][0], cut = pts.filter(p => !days || p[0] >= end - days).map(p => p[1]), hi = s.querySelector('[data-s=high]');
      if (hi && Math.abs(num(hi.textContent) - Math.max(...cut)) > Math.max(...cut) * .006) bad.push(`highest says ${hi.textContent}, data ${Math.max(...cut)}`); }
    await press('Escape'); if (!fig.querySelector('.ch__tip').hidden) bad.push('Escape leaves the readout open');
    out.push([name, bad.join('; ')]);
  }
  return [id, out];
}"""

EVENING = r"""([end, step]) => {  /* a week of hourly prices, or 90 daily values, up to the moment `end` (seconds) */
  const p = []; for (let t = end - (step < 86400 ? 7 : 90) * 86400; t <= end; t += step) p.push([t / 86400, 100 + p.length % 7]);
  const box = document.createElement('div'); box.style.width = '700px'; document.querySelector('main').prepend(box);
  box.innerHTML = '<figure class="ch" data-chart="qa-eve"><div class="ch__plot" tabindex="0" role="img" aria-label="x"></div></figure><script type="application/json" id="qa-eve">' +
    JSON.stringify({x: 'date', y: 'num', series: [{name: 'x', hue: 'mark', p}]}) + '</' + 'script>';
  PP.charts(); const plot = box.querySelector('.ch__plot'), out = [...box.querySelectorAll('text.tick')].map(t => t.textContent).filter(t => /[A-Z]/.test(t));
  plot.dispatchEvent(new KeyboardEvent('keydown', {key: 'End', bubbles: true})); const last = box.querySelector('.ch__tt').textContent; box.remove(); return [out, last]; }"""
#        ends (UTC)            step   day labels end with   the last point says
EVES = ((1798419600,           3600,  'Dec 27',             'Dec 27, 2026'),    # Dec 28 01:00 = Dec 27 20:00 ET
        (1798434000 + 3600,    3600,  'Dec 28',             'Dec 28, 2026'),    # Dec 28 06:00 = Dec 28 01:00 ET
        (1782878400 - 1800,    3600,  'Jun 30',             'Jun 30, 2026'),    # Jul 1 03:30 = Jun 30 23:30 ET (summer)
        (1782878400 + 1800,    3600,  'Jul 1',              'Jul 1, 2026'),     # Jul 1 04:30 = Jul 1 00:30 ET
        (1798416000,           86400, 'Dec 27',             'Dec 28, 2026'))    # daily values keep the source's day (UTC)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--paths', nargs='+', default=PATHS)
    a = ap.parse_args()
    res = []
    async with async_playwright() as pw:
        b = await pw.chromium.launch()

        async def one(path, width):
            page = await b.new_page(viewport={'width': width, 'height': 900})
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)[:150]))
            await page.goto(a.base + path, wait_until='load')
            await page.wait_for_timeout(1200)
            figs = await page.query_selector_all('[data-chart]')
            charts = [await f.evaluate(LOOK) for f in figs]
            await page.close()
            res.append({'path': path, 'width': width, 'charts': charts, 'errors': errors})
        page = await b.new_page(viewport={'width': 1440, 'height': 900})
        await page.goto(a.base + '/charts', wait_until='load')
        evening = []
        for end, step, tick, last in EVES:
            ticks, said = await page.evaluate(EVENING, [end, step])
            if (ticks[0], said) != (tick, last):
                evening.append(f'a series that ends at {end} says {ticks[0]} and {said}, not {tick} and {last}')
        await page.close()
        gate = asyncio.Semaphore(6)

        async def gated(*x):
            async with gate:
                await one(*x)
        await asyncio.gather(*(gated(p, w) for p in a.paths for w in (390, 1440)))
        await b.close()
    res.sort(key=lambda r: (r['path'], r['width']))
    json.dump(res, open(a.out, 'w'), indent=1)
    bad = views = 0
    for r in res:
        faults = [f'{c} {v}: {f}' for c, vs in r['charts'] for v, f in vs if f] + r['errors'] + ([] if r['charts'] else ['no chart on the page'])
        views += sum(len(vs) for _, vs in r['charts'])
        bad += bool(faults)
        print('ok  ' if not faults else 'FAIL', f"{r['path']:28} {r['width']:5} {len(r['charts'])} charts", '; '.join(faults)[:400])
    print('ok  ' if not evening else 'FAIL', f'{len(EVES)} planted series that end in the evening', '; '.join(evening))
    print(f'{views} chart views, {bad} pages with a fault -> {a.out}')
    return 1 if bad or evening else 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
