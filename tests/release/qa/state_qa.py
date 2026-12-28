#!/usr/bin/env python3
"""The state engine (static/js/pp-system.js) in a real browser: what counts as a reading, and by which clock its age is measured.
Two more things that only a browser shows: where the keyboard is, and how the page looks in high contrast and on paper.

  state_qa.py --base http://127.0.0.1:5079 [--plant]

  answer   a source that says 200 without a usable value never replaces a good reading, nor its time
  stalled  a source whose answer stops half-way is asked again
  copy     a page that the browser takes from its own copy five hours later does not call its old figures live
  fast, slow   a visitor's clock that is an hour wrong changes nothing
  together a figure made of two readings is only as good as the worse one
  replaced a chart that is no longer in the page stops listening
  focus    a pressed button that disappears leaves the keyboard at the next one, or at the start of the page's content
  modes    high contrast keeps the coloured dots; paper gets no bars that belong to the screen

--plant serves the script (or the style sheet) with one fault for each check; every check must then fail (the test of this checker)."""
import argparse
import asyncio
import json
import sys
import time

from playwright.async_api import async_playwright

PLANTS = {
    'answer': ("if (!d.ok(data)) throw new Error('unusable answer: ' + id);", ''),
    'stalled': (".then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).finally(function () { clearTimeout(to); });",
                ".then(function (r) { clearTimeout(to); if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); });"),
    'fast': ('skew = ahead;', 'skew = 0;'), 'slow': ('skew = ahead;', 'skew = 0;'),
    'together': ('return RANK[b] - RANK[a];', 'return 0;'), 'replaced': ('=== GONE)', '=== null)'), 'focus': ('if (!b.offsetParent) {', 'if (false) {'), 'modes': (',.readbar,.pbar{display:none!important}', '{display:none!important}'),
}
STALL = """window.__stall = false; const real = window.fetch;
window.fetch = (u, o) => !(window.__stall && String(u).includes('/api/v1/prices')) ? real(u, o) : (window.__stalled = (window.__stalled || 0) + 1,
  Promise.resolve(new Response(new ReadableStream({start(c) { o.signal.addEventListener('abort', () => c.error(new DOMException('aborted', 'AbortError'))); }}))));"""


def shift(hours):
    """A browser whose clock is wrong by some hours. (Playwright's own clock also replaces `performance`, which the script asks where the page came from.)"""
    return f"""{{ const D = Date, off = {hours * 3600_000}; window.Date = class extends D {{ constructor(...a) {{ a.length ? super(...a) : super(D.now() + off); }} static now() {{ return D.now() + off; }} }}; }}"""


class Source:
    """mempool.space as this test wants it; its clock runs with the browser's."""
    def __init__(self):
        self.ahead, self.usd, self.bad, self.asked, self.no = 0, 90000, None, 0, None

    async def answer(self, route):
        path, t = route.request.url.split('mempool.space')[1].split('?')[0], int(time.time() + self.ahead)
        good = {
            '/api/v1/prices': {'time': t, 'USD': self.usd}, '/api/v1/historical-price': {'prices': [{'time': t - 86400, 'USD': 89000}]},
            '/api/v1/blocks': [{'height': 930000 - i, 'timestamp': t - 60 - 600 * i, 'tx_count': 3000, 'extras': {'medianFee': 2, 'pool': {'name': 'A pool'}}} for i in range(15)],
            '/api/v1/fees/recommended': {'fastestFee': 3, 'halfHourFee': 2, 'hourFee': 1, 'economyFee': 1, 'minimumFee': 1},
            '/api/v1/difficulty-adjustment': {'progressPercent': 40, 'difficultyChange': 1.2, 'remainingBlocks': 1200, 'estimatedRetargetDate': (t + 700000) * 1000, 'previousRetarget': .5, 'timeAvg': 590000},
            '/api/v1/mining/hashrate/1m': {'currentHashrate': 1.1e21, 'hashrates': [{'timestamp': t - 86400 * i, 'avgHashrate': 1e21} for i in range(30, 0, -1)]},
            '/api/mempool': {'count': 50000, 'vsize': 4e7, 'fee_histogram': [[2, 3e7], [1, 1e7]]}}
        self.asked += path == '/api/v1/prices'
        await route.fulfill(status=200, headers={'Access-Control-Allow-Origin': '*'}, content_type='application/json', body=json.dumps({} if path == self.no else self.bad if self.bad is not None else good.get(path, {})))


async def open_page(browser, name, a, path, hours=None):
    ctx = await browser.new_context(viewport={'width': 1280, 'height': 900}, service_workers='block')
    page, src = await ctx.new_page(), Source()
    await (page.clock.install() if hours is None else page.add_init_script(shift(hours)))
    await page.route('https://mempool.space/**', src.answer)
    if a.plant:
        async def broken(route):
            r = await route.fetch()
            js, (good, bad) = await r.text(), PLANTS[name]
            assert js.count(good) == 1, f'{name}: the planted fault does not fit the script'
            await route.fulfill(response=r, body=js.replace(good, bad))
        await page.route('**/pp-system*.css*' if name == 'modes' else '**/pp-system*.js*', broken)
    if name == 'stalled':
        await page.add_init_script(STALL)
    await page.goto(a.base + path, wait_until='load')
    await page.wait_for_timeout(1500)
    return page, src


async def ahead(page, src, minutes):
    """Minute by minute, so that every read that falls due is made and answered."""
    for _ in range(minutes):
        src.ahead += 60
        await page.clock.run_for(60_000)
        await page.wait_for_timeout(60)


GET = "id => { const r = PP.rec(id); return {state: PP.state(id), at: r && r.polledAt, usd: r && r.data.USD, now: PP.now()}; }"


async def answer(browser, a):
    out = []
    for bad in ({'time': 1}, {'USD': 0, 'time': 1}, [], {'error': 'busy'}):
        page, src = await open_page(browser, 'answer', a, '/terminal')
        before = await page.evaluate(GET, 'price')
        src.bad = bad
        try:
            await ahead(page, src, 12)
        except Exception as e:  # an error inside a timer of the page
            out.append(f'{bad}: the page broke: {str(e).splitlines()[0][:90]}')
            await page.context.close()
            continue
        after = await page.evaluate(GET, 'price')
        if before['state'] != 'live' or src.asked < 3:
            out.append(f'not tested with {bad}: {before["state"]}, asked {src.asked} times')
        elif after['usd'] != before['usd'] or after['at'] > before['at'] + 60_000 or after['state'] != 'stale':
            out.append(f'{bad}: {before["usd"]} became {after["usd"]}, state {after["state"]}')
        await page.context.close()
    return out


async def stalled(browser, a):
    page, src = await open_page(browser, 'stalled', a, '/terminal')
    await page.evaluate('window.__stall = true')
    await ahead(page, src, 3)
    hung = await page.evaluate('window.__stalled || 0')
    await page.evaluate('window.__stall = false')
    src.usd = 91000
    await ahead(page, src, 8)
    now = await page.evaluate(GET, 'price')
    await page.context.close()
    return ([] if hung else ['not tested: no read was held up']) + ([] if now['usd'] == 91000 and now['state'] == 'live' else [f'after the source recovered: {now["usd"]}, {now["state"]}'])


async def together(browser, a):
    page, src = await open_page(browser, 'together', a, '/mining')
    states = "() => { const e = document.querySelector('[data-out=ph]'); return [e ? e.closest('.np').dataset.st : 'no such tile', PP.state('hash'), PP.state('price')]; }"
    before = await page.evaluate(states)
    src.no = '/api/v1/prices'
    await ahead(page, src, 12)
    after = await page.evaluate(states)
    await page.context.close()
    return [] if (before, after) == (['live'] * 3, ['stale', 'live', 'stale']) else [f'tile, hashrate, price: {before} became {after}']


async def copy(browser, a):
    """In a browser of its own without network: Playwright switches the browser's cache off as soon as a request is routed."""
    ctx = await browser.new_context(service_workers='block')
    page = await ctx.new_page()
    if a.plant:
        await page.add_init_script("performance.getEntriesByType = () => [{transferSize: 1}]")
    for _ in range(3):  # a kept copy counts only for the same cookie, and the first two answers still change it
        await page.goto(a.base + '/charts', wait_until='load')
    await page.wait_for_timeout(1000)
    first = await page.evaluate("() => ({now: +document.documentElement.dataset.now, live: document.querySelectorAll('[data-panel][data-st=live]').length})")
    for last in (False, True):  # the first way back asks the server once more
        await page.goto(a.base + '/about', wait_until='load')
        if not last:
            await page.go_back(wait_until='load')
            first['now'] = await page.evaluate("+document.documentElement.dataset.now")
    await page.add_init_script(shift(5))
    await page.evaluate('history.back()')
    await page.wait_for_timeout(2500)
    then = await page.evaluate("""() => ({now: +document.documentElement.dataset.now, size: performance.getEntries().find(e => e.entryType === 'navigation').transferSize, off: PP.now() - Date.now(), price: PP.state('price'),
      live: [...document.querySelectorAll('[data-panel][data-at]')].filter(e => e.dataset.st === 'live' && Date.now() - e.dataset.at > +e.dataset.max).map(e => e.id)})""")
    await page.context.close()
    if then['now'] != first['now'] or then['size']:
        return [f'not tested: the page came from the server again ({then["size"]} bytes)']
    return ([f'clock moved by {then["off"] / 60000:.0f} min to fit an old page'] if abs(then['off']) > 1000 else []) + ([f'price {then["price"]} five hours later'] if then['price'] == 'live' else []) + [f'{i} still live' for i in then['live']]


async def wrong_clock(browser, a, name, hours):
    page, _ = await open_page(browser, name, a, '/terminal', hours)
    r = await page.evaluate(GET, 'price')
    panels = await page.evaluate("() => [...document.querySelectorAll('[data-panel]')].map(e => e.dataset.st)")
    await page.context.close()
    off = r['now'] / 1000 - time.time()
    return ([f'the page thinks it is {off / 60:.0f} min off'] if abs(off) > 90 else []) + ([f'price {r["state"]}'] if r['state'] != 'live' else []) + ([f'panels {panels}'] if set(panels) - {'live', 'stale'} else [])


async def replaced(browser, a):
    page, src = await open_page(browser, 'replaced', a, '/wall')
    found = await page.evaluate("""() => { const f = document.querySelector('[data-chart]'), plot = f && f.querySelector('.ch__plot'); if (!plot || !plot.firstChild) return false;
      f.remove(); window.__n = 0; Object.defineProperty(plot, 'isConnected', {get() { window.__n++; return false; }}); return true; }""")
    src.usd = 92000
    await ahead(page, src, 4)
    n, usd = await page.evaluate('window.__n'), (await page.evaluate(GET, 'price'))['usd']
    await page.context.close()
    if not found or usd != 92000:
        return [f'not tested: chart {found}, price {usd}']
    return [f'the removed chart was called {n} times'] if n != 1 else []


async def focus(browser, a):
    page, _ = await open_page(browser, 'focus', a, '/')
    out, saved = [], "PP.lsSet('pp.saved.1', {'/articles/a-1': 'First', '/articles/b-2': 'Second', '/articles/c-3': 'Third'})"
    for button, wants in (('[data-unsave]', ('Remove Second', 'Remove First', 'main')), ('[data-clear-saved]', ('main',))):  # the newest is listed first
        await page.evaluate(saved)
        await page.reload(wait_until='load')
        for want in wants:
            await page.locator(button).first.focus()
            await page.keyboard.press('Enter')
            got = await page.evaluate("(e => e.id || e.getAttribute('aria-label') || e.tagName)(document.activeElement)")
            out += [f'{button}: the keyboard is at {got}, not at {want}'] if got != want else []
    await page.context.close()
    return out


async def modes(browser, a):
    page, _ = await open_page(browser, 'modes', a, '/')
    await page.emulate_media(forced_colors='active')
    dots = await page.evaluate("[...document.querySelectorAll('.strip .st-dot')].map(e => getComputedStyle(e).backgroundColor === getComputedStyle(document.body).backgroundColor)")
    await page.goto(a.base + await page.locator('main a[href^="/articles/"]').first.get_attribute('href'), wait_until='load')
    await page.emulate_media(media='print', forced_colors='none')
    left = await page.evaluate("['.topnav', '.tabbar', '.readbar', '.foot'].filter(s => { const e = document.querySelector(s); return !e || getComputedStyle(e).display !== 'none'; })")
    await page.context.close()
    return (['not tested: no dots'] if not dots else []) + (['the dots vanish in high contrast'] if any(dots) else []) + [f'{s} is printed' for s in left]


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='http://127.0.0.1:5079')
    ap.add_argument('--plant', action='store_true')
    a = ap.parse_args()
    async with async_playwright() as pw:
        b, alone = await pw.chromium.launch(), await pw.chromium.launch(args=['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
        jobs = {'answer': answer(b, a), 'stalled': stalled(b, a), 'copy': copy(alone, a), 'fast': wrong_clock(b, a, 'fast', 1), 'slow': wrong_clock(b, a, 'slow', -1), 'replaced': replaced(b, a), 'together': together(b, a),
                'focus': focus(b, a), 'modes': modes(b, a)}
        found = dict(zip(jobs, await asyncio.gather(*jobs.values())))
        await b.close()
        await alone.close()
    bad = 0
    for name, faults in found.items():
        untested = any(f.startswith('not tested') for f in faults)
        ok = (bool(faults) and not untested) if a.plant else not faults
        bad += not ok
        print('ok  ' if ok else 'FAIL', f'{name:9}', '; '.join(faults)[:300])
    print(f'{len(found)} checks, {bad} failed' + (' (each had to notice its planted fault)' if a.plant else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
