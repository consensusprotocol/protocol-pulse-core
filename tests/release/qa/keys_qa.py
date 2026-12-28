#!/usr/bin/env python3
"""Every button by key, in a real browser: focus it, press Enter, and look where the keyboard is afterwards. A form is filled in first.

  keys_qa.py OUT.json --base http://127.0.0.1:5079 --paths / /map … [--views 390 1440] [--storage state.json] [--jobs 14] [--plant]

  lost  the pressed control is gone or was drawn anew, and the keyboard starts again at the top of the page
  dead  nothing at all happens: no change in the page, no request, no print, no new window
  shut  a menu or window that Escape does not close, or that does not give the keyboard back to its button

Requests that would change something are answered with an error by the browser, so no form or purchase reaches the server.
At most three buttons of a kind are pressed; buttons that appear on the way are pressed too. --plant adds one button for each fault; each must be reported (the test of this checker)."""
import argparse
import asyncio
import json
import sys

from playwright.async_api import async_playwright

WATCH = """(() => { const q = window.__kq = {n: 0, next: 0, seen: {}, idle: null, own: new WeakSet()}; new MutationObserver((l) => { if (q.idle) l.forEach((m) => q.own.add(m.target));  /* what changes by itself is no answer */
    q.n += l.filter((m) => !q.own.has(m.target) && (m.type !== 'attributes' || (m.attributeName !== 'data-kq' && m.oldValue !== m.target.getAttribute(m.attributeName)))).length; })
    .observe(document, {subtree: true, childList: true, attributes: true, attributeOldValue: true, characterData: true});
  const F = window.fetch; window.fetch = function () { q.n++; return F.apply(this, arguments); }; window.print = () => { q.n++; }; window.confirm = () => { q.n++; return true; }; window.open = () => { q.n++; return null; };
  const R = Element.prototype.requestFullscreen; Element.prototype.requestFullscreen = function () { q.n++; return R.apply(this, arguments); }; })()"""
TAG = """() => { const q = window.__kq, out = []; document.querySelectorAll('button,[role=button],summary').forEach((e) => {
    if (e.dataset.kq || e.disabled || !e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) || !e.getBoundingClientRect().width || e.closest('.cf-turnstile,[inert],[aria-disabled="true"]')) return;
    const kind = [e.tagName, e.className, [...e.attributes].map((a) => a.name).sort(), e.parentElement.className].join('|'); if ((q.seen[kind] = (q.seen[kind] || 0) + 1) > 3) return;
    e.dataset.kq = q.next; out.push(q.next++); }); return out; }"""
TAKE = """(i) => { const e = document.querySelector('[data-kq="' + i + '"]'); if (!e || !e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) || e.disabled || e.closest('[aria-disabled="true"]')) return null;
  if (e.type === 'submit' && e.form) { for (const f of e.form.elements) { if (f.type === 'checkbox') f.checked = f.checked || f.required;
      else if (!f.value && /^(text|search|email|tel|url|password|number|textarea)$/.test(f.type)) f.value = {email: 'qa@example.com', url: 'https://example.com', number: f.min || 1, password: 'A long example 1'}[f.type] || 'Example'; }
    const box = e.form.querySelector('.cf-turnstile'); if (box) { let t = e.form.querySelector('[name="cf-turnstile-response"]'); if (!t) { t = document.createElement('input'); t.type = 'hidden'; t.name = 'cf-turnstile-response'; box.append(t); } t.value = 'qa'; } }
  e.focus(); if (document.activeElement !== e) return null; window.__kq.n = 0;
  return {name: (e.getAttribute('aria-label') || e.textContent || e.title || '').trim().replace(/\\s+/g, ' ').slice(0, 50) || e.className, chosen: ['aria-pressed', 'aria-selected', 'aria-checked'].some((a) => e.getAttribute(a) === 'true') || e.hasAttribute('aria-current')}; }"""
SEE = """(i) => { const a = document.activeElement, e = document.querySelector('[data-kq="' + i + '"]');
  const c = e && document.getElementById(e.getAttribute('aria-controls')), over = !c || /absolute|fixed/.test(getComputedStyle(c).position);  /* a text that folds out in its place is no menu */
  return {n: window.__kq.n, fresh: window.__kq.idle === null, lost: !a || a === document.body, same: a === e, open: !!e && over && (e.getAttribute('aria-expanded') === 'true' ||
    e.tagName === 'SUMMARY' && e.parentElement.open && [...e.parentElement.children].some((x) => x !== e && /absolute|fixed/.test(getComputedStyle(x).position))) || !!document.querySelector('dialog[open]')}; }"""
PLANT = """(() => { const add = () => { const d = document.createElement('div'); d.style.cssText = 'position:relative;z-index:99999';
  d.innerHTML = '<button type="button" class="pl-lost">Planted: goes away</button><button type="button" class="pl-dead">Planted: does nothing</button><button type="button" class="pl-shut" aria-expanded="false">Planted: stays open</button><details><summary>Planted: panel stays</summary><p style="position:absolute;z-index:9">Over the page</p></details>';
  document.body.prepend(d); d.children[0].onclick = function () { this.remove(); }; d.children[2].onclick = function () { this.setAttribute('aria-expanded', 'true'); }; };
  addEventListener('DOMContentLoaded', add); })()"""


async def page_of(browser, a, path, view, theme):
    ctx = await browser.new_context(viewport={'width': view, 'height': 844 if view < 700 else 900}, color_scheme=theme, has_touch=view < 1000, is_mobile=view < 700, storage_state=a.storage)
    await ctx.route('**/*', lambda r: r.fulfill(status=503, content_type='application/json', body='{"error": "refused by the test"}') if r.request.method not in ('GET', 'HEAD') else r.continue_())
    page = await ctx.new_page()
    await page.add_init_script(WATCH + (';' + PLANT if a.plant else ''))
    await page.goto(a.base + path, wait_until='load', timeout=40000)
    await page.wait_for_timeout(a.settle)
    await page.evaluate('window.__kq.idle = true')  # one full second of the page's own clock
    await page.wait_for_timeout(1100)
    await page.evaluate('window.__kq.idle = false')
    return ctx, page


async def press(page, a, i, found, done, depth=0):
    """Press button number i. Returns 'left' when the page went somewhere else, None when the button cannot be reached now or has had its turn."""
    e, here = await page.evaluate(TAKE, i), page.url.split('#')[0]
    if not e or e['name'] in done:
        return None
    done.add(e['name'])
    await page.keyboard.press('Enter')
    await page.wait_for_timeout(150)
    try:
        quick = await page.evaluate(SEE, i)
        await page.wait_for_timeout(750)  # what a request brings may draw a list anew
        s = await page.evaluate(SEE, i)
    except Exception:  # noqa: BLE001 - the page is being left
        s = None
    if s is None or s['fresh'] or page.url.split('#')[0] != here:
        return 'left'
    if s['lost']:
        found.append(['lost', e['name']])
    for _ in range(0 if quick['n'] or not quick['same'] or e['chosen'] else 2):  # twice more: while a page is still loading, an answer can be missed
        if not await page.evaluate(TAKE, i):
            break
        await page.keyboard.press('Enter')
        await page.wait_for_timeout(150)
        none = not (await page.evaluate(SEE, i))['n']
        await page.wait_for_timeout(700)
        if none:
            found.append(['dead', e['name']])
            break
    if s['open']:
        if depth == 0:
            for j in await page.evaluate(TAG):
                if await press(page, a, j, found, done, 1) == 'left':
                    return 'left'
                if not (await page.evaluate(SEE, i))['open']:  # that one closed it
                    await page.evaluate(TAKE, i)
                    await page.keyboard.press('Enter')
                    await page.wait_for_timeout(350)
        await page.keyboard.press('Escape')
        await page.wait_for_timeout(450)
        s = await page.evaluate(SEE, i)
        if s['open'] or not s['same']:
            found.append(['shut', e['name'] + (' (stays open)' if s['open'] else ' (the keyboard is elsewhere)')])
            if s['open'] and await page.evaluate(TAKE, i):
                await page.keyboard.press('Enter')
    return 'ok'


async def one(browser, a, path, view, theme, gate):
    rec = {'path': path, 'view': view, 'pressed': [], 'found': []}
    async with gate:
        done, again = set(), True
        while again and len(done) < 80:  # a button that leaves the page: open the page again and go on with the next one
            again, ctx = False, None
            try:
                ctx, page = await page_of(browser, a, path, view, theme)
                todo = await page.evaluate(TAG)
                while todo and len(done) < 80 and not again:
                    again = await press(page, a, todo.pop(0), rec['found'], done) == 'left'
                    todo += [] if again else await page.evaluate(TAG)
            except Exception as e:  # noqa: BLE001 - a page that cannot be walked is a finding
                rec['found'].append(['error', f'{type(e).__name__}: {str(e).splitlines()[0][:160]}'])
            if ctx:
                await ctx.close()
        rec['pressed'] = sorted(done)
    return rec


async def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out')
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--paths', nargs='+', default=['/'])
    ap.add_argument('--views', nargs='+', type=int, default=[390, 1440])
    ap.add_argument('--storage')
    ap.add_argument('--jobs', type=int, default=14, help='a browser page holds up to six connections, and the server accepts 100')
    ap.add_argument('--settle', type=int, default=1500)
    ap.add_argument('--plant', action='store_true')
    a = ap.parse_args()
    gate = asyncio.Semaphore(a.jobs)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        rows = await asyncio.gather(*(one(browser, a, path, v, 'dark' if v < 700 else 'light', gate) for path in a.paths for v in a.views))
        await browser.close()
    json.dump(rows, open(a.out, 'w'), indent=1)
    if a.plant:
        want = {'lost Planted: goes away', 'dead Planted: does nothing', 'shut Planted: stays open', 'shut Planted: panel stays'}
        bad = [r for r in rows if {f'{kind} {what}'.split(' (')[0] for kind, what in r['found'] if 'Planted' in what} != want]
        for r in bad:
            print('MISSED', r['path'], r['view'], r['found'])
        print(f'{len(rows) - len(bad)} of {len(rows)} pages: all four planted faults were noticed')
        return 1 if bad else 0
    for r in rows:
        for kind, what in r['found']:
            print(f"FAIL {kind:5} {r['path']:32} {r['view']:4} {what}")
    print(f"{len(rows)} loads, {sum(len(r['pressed']) for r in rows)} buttons pressed, {sum(len(r['found']) for r in rows)} findings -> {a.out}")
    return 1 if any(r['found'] for r in rows) else 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
