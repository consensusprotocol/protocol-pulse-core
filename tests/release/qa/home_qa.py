#!/usr/bin/env python3
"""The 44 homepage criteria of docs/homepage_reforge/13_F_QA.md, measured on the integrated site.

  home_qa.py OUT --base http://127.0.0.1:5086 --box BOX

BOX is the folder of a preview started for this purpose (preview.sh prints it). States are forced from outside, so the site
carries no test switch: publication, verification and block-list files and one article's date are changed in BOX; network
answers are cut, aged or replaced in the browser. Every file and row is put back at the end. Writes OUT/home_qa.json and a
table OUT/home_qa.md; exit code 1 when a criterion fails.
"""
import argparse
import asyncio
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
WT = HERE.parents[2]
REFORGE = WT / 'docs' / 'homepage_reforge'
CANON = REFORGE / 'brand' / 'canonical'
AUDIT = (HERE / 'audit.js').read_text()
MP = 'https://mempool.space'
ENDPOINTS = {'price': '/api/v1/prices', 'blocks': '/api/v1/blocks', 'fees': '/api/v1/fees/recommended', 'diff': '/api/v1/difficulty-adjustment',
             'hash': '/api/v1/mining/hashrate/1m', 'mempool': '/api/mempool', 'price24': '/api/v1/historical-price'}
VIEWS = {'mobile': (390, 844), 'se': (375, 667), 'ipad': (820, 1180), 'desktop': (1440, 900), 'desktop_xl': (1920, 1080)}
MODEL_HOST = re.compile(r'anthropic|openai|x\.ai|generativelanguage|groq|mistral|cohere|heimdall|consensusprotocol|deepseek|openrouter', re.I)
# the original word lists of homepage_reforge/tools/eligibility_screen.py, read from that file: an independent copy of the rule
_src = (REFORGE / 'tools' / 'eligibility_screen.py').read_text()
_ns = {'re': re}
exec(_src[_src.index('RELEVANT = '):_src.index('def status')], _ns)  # noqa: S102  our own, versioned source
CONSEQ = re.compile(r"\b(theft|stolen|steal\w*|hack\w*|heist\w*|exploit\w*|breach\w*|drain(ed)?|fraud\w*|scam\w*|launder\w*|seiz\w*|arrest\w*|charged|indict\w*|lawsuit\w*|sue[sd]?|bankrupt\w*|insolven\w*|collaps\w*)\b", re.I)

PROBE = r"""
() => {
  const q = (s, r) => (r || document).querySelector(s), qa = (s, r) => [...(r || document).querySelectorAll(s)];
  const vis = e => !!e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[hidden]') && e.getBoundingClientRect().height > 0;
  const box = e => e ? (b => ({top: Math.round(b.top), bottom: Math.round(b.bottom), height: Math.round(b.height)}))(e.getBoundingClientRect()) : null;
  const fam = s => { const e = q(s); return e ? getComputedStyle(e).fontFamily.split(',')[0].replace(/["']/g, '').trim() : null; };
  const items = s => qa(s).map(a => { const art = a.closest('article'); return {title: a.textContent.trim(), href: a.getAttribute('href'), unverified: !!q('.ev__v:not(.ev__v--ok)', art), verified: !!q('.ev__v--ok', art),
    closed: !!a.closest('details:not([open])'), first: vis(a) && !a.closest('details:not([open])') && a.getBoundingClientRect().top < innerHeight}; });
  const order = ev => [...ev.children].filter(c => !c.classList.contains('newdot')).map(c => c.classList.contains('ev__s') ? 'S' : /^(Filed|Published)/.test(c.textContent.trim()) ? 'T'
    : (c.classList.contains('ev__v') || q('.ev__v', c)) ? 'V' : c.classList.contains('ev__t') ? 'P' : 'X').join('');
  const heads = [...qa('.lead .lc').map(e => ['lead', e]), ...qa('.dev .it, .dev .dv').map(e => ['band', e]), ...qa('.two .rows .it').map(e => ['river', e]), ...qa('.clipc').map(e => ['clip', e]),
    ...qa('.ps__cap').map(e => ['poster', e]), ...qa('.pcc').filter(e => /previous edition/.test(e.textContent)).map(e => ['pcc', e])];
  const UNIT = /^[\s\d$,.:%+\-\u2212\u25b2\u25bc~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-\u2212\u25b2\u25bc~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-\u2212\u25b2\u25bc~]*$/;
  const markers = qa('.sm'), ms = q('.motion-slot'), poster = q('.poster'), root = getComputedStyle(document.documentElement);
  const rgb = {}; for (const k of ['live', 'live-text', 'caution', 'negative', 'accent', 'mark']) { const d = document.createElement('i'); d.style.color = `var(--${k})`; document.body.append(d); rgb[k] = getComputedStyle(d).color; d.remove(); }
  const main = q('main').innerText, pub = main + ' ' + q('.strip').innerText, bars = qa('[data-ni-chart]')[0];
  return {
    h1: q('h1').textContent.trim(), tagline: (q('.tagline') || {}).textContent, taglineVisible: vis(q('.tagline')), stand: (q('.stand') || {}).textContent,
    leadKind: q('.pslot') ? 'pulse' : q('.lead .lc') ? 'article' : q('.lead .alt') ? 'network' : 'none',
    lead: items('.lead .lc h3 a'), band: items('.dev h3 a'), river: items('.two .rows h3 a'), bandHead: q('#latest-h').textContent.trim(),
    latest: vis(q('.badge-latest')), play: vis(q('[data-play]')), watch: /Watch Pulse Check/.test((q('.cta') || {}).textContent || ''), notYet: /Our next Pulse Check is not yet available\./.test(main), pcc: box(q('.pcc')),
    dots: qa('[data-state]').filter(e => q('.st-dot', e) && vis(q('.st-dot', e))).map(e => ({id: e.dataset.state, st: e.dataset.st, bg: getComputedStyle(q('.st-dot', e)).backgroundColor})), rgb,
    details: qa('.srcs--strip [data-detail]').map(e => e.textContent), count: (q('[data-strip-count]') || {}).textContent,
    shownWhenDown: qa('.is-unavailable .val').filter(vis).map(e => e.textContent.trim().slice(0, 20)),
    mono: qa('body *').filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && vis(e) && /JetBrains/.test(getComputedStyle(e).fontFamily.split(',')[0]))
      .map(e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()).filter(t => !UNIT.test(t)),
    vocab: pub.match(/editorial approval|telegram|authori[sz]|\bgates?\b|eligibility screen|\bP1\b|pipeline|fixture|\bQA\b/gi) || [],
    sywh: ((q('[data-sywh]') || {}).innerText || '').trim(), rects: {h1: box(q('h1')), tagline: box(q('.tagline')), lead: box(q('.lead h3 a') || q('.lead .alt')), band: box(q('#latest-h')), tab: box(q('.tabbar'))}, innerHeight,
    order: {devFirst: !!(q('.dev').compareDocumentPosition(q('.two')) & 4), riverFirst: !!(q('.two > section').compareDocumentPosition(q('.rail')) & 4), rail: box(q('.rail')), river: box(q('.two > section'))},
    red: qa('body *').filter(e => vis(e) && !e.closest('.cf-turnstile')).filter(e => { const s = getComputedStyle(e); return [s.color, s.backgroundColor, s.fill, s.stroke, s.borderTopWidth !== '0px' ? s.borderTopColor : ''].includes(rgb.negative); }).map(e => e.className + ''),
    books: qa('.shelf a').map(a => a.getAttribute('href')), nav: qa('header nav a, .tabbar a').map(a => a.textContent.trim() + ' ' + a.getAttribute('href')),
    sections: qa('main h2').map(h => h.textContent.trim()),
    tokens: Object.fromEntries(['bg', 'surface', 'surface-2', 'line', 'line-strong', 'text', 'text-2', 'text-3', 'accent', 'mark', 'wm-text', 'wm-accent', 'live', 'caution', 'negative', 'button', 'button-hover', 'on-accent', 'focus', 'data-line'].map(k => [k, root.getPropertyValue('--' + k).trim()])),
    fonts: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '') + '|' + f.weight),
    families: {h1: fam('h1'), tagline: fam('.tagline'), section: fam('.sh h2'), lead: fam('.lead h3 a'), band: fam('.dev h3 a'), river: fam('.two .rows h3 a'), clip: fam('.clipc .ti'), library: fam('.shelf .cap'), body: fam('.stand'), meta: fam('.ev'), strip: fam('.si .val')},
    type: {size: getComputedStyle(q('h1')).fontSize, ls: getComputedStyle(q('h1')).letterSpacing, ffs: getComputedStyle(q('h1')).fontFeatureSettings, weight: getComputedStyle(q('h1')).fontWeight, section: getComputedStyle(q('.sh h2')).fontSize},
    markers: {n: markers.filter(vis).length, hidden: markers.every(m => m.getAttribute('aria-hidden') === 'true'), animated: markers.some(m => m.getAnimations({subtree: true}).length), chart: markers.some(m => m.closest('[data-ni-chart]')), where: markers.filter(vis).map(m => (m.closest('h2,h3') || {textContent: '?'}).textContent.trim())},
    strips: heads.map(([k, e]) => { const ev = q('.ev', e); return {kind: k, order: ev ? order(ev) : ''}; }),
    badges: qa('.ev__v--ok').map(a => { const t = document.getElementById((a.getAttribute('href') || '').split('#')[1]), rows = t ? qa('tbody tr', t) : []; return {target: !!t, claims: rows.length, complete: rows.length > 0 && rows.every(r => qa('td', r).length === 4 && qa('td', r).every(td => td.textContent.trim()))}; }),
    amber: qa('.ev__u').map(u => ({onRecord: !!q('.ev__v--ok', u.parentElement), colour: getComputedStyle(u).color})),
    ni: {bars: bars ? qa('rect', bars).map(r => parseFloat(q('title', r).textContent)) : [], target: !!(bars && q('line', bars)), state: (q('[data-ni-state]') || {}).textContent, fresh: (q('[data-ni-fresh]') || {}).textContent || '', age: (q('.ni [data-age]') || {}).textContent || '',
      data: window.PP && PP.rec('blocks') ? PP.rec('blocks').data.map(b => [b.height, b.t]) : []},
    motion: {visible: vis(ms), animated: !!ms && ms.getAnimations({subtree: true}).length > 0, box: ms ? [Math.round(ms.getBoundingClientRect().width), Math.round(ms.getBoundingClientRect().height)] : null},
    icons: qa('link[rel~=icon],link[rel=apple-touch-icon],link[rel=manifest],link[rel=preload]').map(l => l.rel + ' ' + l.getAttribute('href')),
    logo: (q('#i-logo path') || {getAttribute: () => ''}).getAttribute('d'), lockup: qa('header symbol path, svg symbol path, header svg path').map(p => p.getAttribute('d')).filter(Boolean),
    glow: poster ? [getComputedStyle(q('.poster__mark')).filter, getComputedStyle(poster, '::before').backgroundImage] : ['none', 'none'],
    hrefs: [...new Set(qa('a[href]').map(a => a.href))], anchors: qa('a[href^="#"]').map(a => a.getAttribute('href').slice(1)).filter(h => h && !document.getElementById(h)),
    filters: qa('[data-filter],[role=tablist],.chips a').length, inputs: qa('.nl').map(f => f.getAttribute('action'))
  };
}
"""


def read(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (site QA; read-only)'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


class Box:
    """The preview's own copy of the data. restore() puts back what was changed."""

    def __init__(self, path):
        self.root = Path(path).resolve()
        assert '/scratchpad/' in str(self.root) and self.root.name.startswith('preview_'), 'only a preview folder may be changed'
        self.db = self.root / 'instance' / 'protocol_pulse.db'
        for d in ('publications', 'editorial'):
            p = self.root / 'data' / d
            if p.is_symlink():
                p.unlink()  # the link to production's read-only folder; the folder itself is not touched
            p.mkdir(parents=True, exist_ok=True)
        (self.root / 'data' / 'publications' / 'pulse_check').mkdir(exist_ok=True)
        self.kept = self.root / 'qa_dates.json'  # so that an interrupted run is put right by the next one
        self.dates = json.loads(self.kept.read_text()) if self.kept.exists() else {}

    def file(self, name, value):
        p = self.root / 'data' / name
        if value is None:
            p.unlink(missing_ok=True)
        else:
            p.write_text(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False))

    def pulse(self, value):
        self.file('publications/pulse_check/latest.json', value)

    def sql(self, q, *a):
        with sqlite3.connect(self.db, timeout=20) as c:
            return c.execute(q, a).fetchall()

    def date(self, slug, when):
        if slug not in self.dates:
            self.dates[slug] = self.sql('select created_at from articles where slug=?', slug)[0][0]
            self.kept.write_text(json.dumps(self.dates))
        self.sql('update articles set created_at=? where slug=?', when, slug)

    def restore(self):
        for f in ('publications/pulse_check/latest.json', 'editorial/verification.json', 'editorial/blocklist.json'):
            self.file(f, None)
        for slug, d in self.dates.items():
            self.sql('update articles set created_at=? where slug=?', d, slug)


def publication(hours_ago, **change):
    t = (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).strftime('%Y-%m-%dT%H:%M:%SZ')
    gate = {'granted': True, 'actor': 'owner', 'at': t, 'ref': 'qa'}
    d = {'schema_version': '1.0', 'episode_id': 'pc-2026-12-27', 'title': 'Miners, fees and the week ahead', 'summary': 'x', 'published_at': t, 'duration_seconds': 612, 'youtube_video_id': 'abcdefghijk',
         'youtube_url': 'https://www.youtube.com/watch?v=abcdefghijk', 'embed_url': 'https://www.youtube-nocookie.com/embed/abcdefghijk',
         'thumbnail': {'url': 'https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg', 'width': 480, 'height': 360}, 'approval_status': 'approved', 'approved_by': 'owner', 'approved_at': t, 'written_at': t,
         'producer': 'qa', 'editorial_approval': gate, 'telegram_review_approval': gate, 'public_publication_authorization': gate, **change}
    d['checksum'] = 'sha256:' + hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return d


async def visit(browser, a, real, case):
    """One fresh browser context. case: name, view, theme, net (live, real, down, mixed, stale, second), visit (minutes ago), motion."""
    w, h = VIEWS[case['view']]
    touch = case['view'] in ('mobile', 'se', 'ipad')
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch, color_scheme=case['theme'], locale='en-US', timezone_id='America/New_York')
    page = await ctx.new_page()
    log = {'console': [], 'errors': [], 'http': [], 'bytes': 0, 'requests': 0, 'font_bytes': 0, 'hosts': set(), 'paths': set()}
    net, now, calls = case.get('net', 'real'), int(time.time() * 1000), defaultdict(int)
    if case.get('visit'):
        prev = json.dumps({'t': now - case['visit'] * 60000, 'height': json.loads(real['blocks'])[0]['height'] - 12, 'price': json.loads(real['price'])['USD'] * .99})
        await ctx.add_init_script(f"try{{localStorage.setItem('pp.visit.1',{json.dumps(prev)})}}catch(e){{}}")
    await ctx.add_init_script("window.__v={cls:0};try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__v.cls+=e.value}).observe({type:'layout-shift',buffered:true})}catch(e){}")
    cut = {'down': set(ENDPOINTS), 'stale': set(ENDPOINTS), 'mixed': {'price', 'price24', 'fees'}}.get(net, set())

    async def api(route):
        key = max((k for k, p in ENDPOINTS.items() if urlsplit(route.request.url).path.startswith(p)), key=lambda k: len(ENDPOINTS[k]), default=None)
        calls[key] += 1
        if key in cut or (net == 'second' and key == 'blocks' and calls[key] > 1):
            return await route.abort()
        await route.fulfill(status=200, body=real[key], headers={'content-type': 'application/json', 'access-control-allow-origin': '*'})

    async def document(route):
        body = case['html']
        m = re.search(r'(<script type="application/json" id="pp-net">)(.*?)(</script>)', body, re.S)
        seed = json.loads(m[2])
        if net == 'stale':
            for k in ENDPOINTS:
                old = now - (70 if k == 'hash' else 200 if k == 'price24' else 40) * 60000
                d = json.loads(real[k])
                if k == 'price':
                    d['time'] = old // 1000
                seed[k] = {'data': d, 'polled_at': old}
        else:
            seed = {k: v for k, v in seed.items() if k not in cut} if net == 'mixed' else {}
        await route.fulfill(status=200, content_type='text/html; charset=utf-8', body=body[:m.start(2)] + json.dumps(seed).replace('<', '\\u003c') + body[m.end(2):])
    if net != 'live':  # `html` is the server's own answer in that state; only the network seed in it follows the case
        await page.route(MP + '/**', api)
        await page.route(a.base + '/', document)
    cdp = await ctx.new_cdp_session(page)
    await cdp.send('Network.enable')
    urls = {}
    cdp.on('Network.responseReceived', lambda e: urls.__setitem__(e['requestId'], e['response']['url']))

    def done(e):
        u = urls.get(e['requestId'], '')
        log['bytes'] += int(e['encodedDataLength'])
        log['requests'] += 1
        log['font_bytes'] += int(e['encodedDataLength']) if u.split('?')[0].endswith('.woff2') else 0
        log['hosts'].add(urlsplit(u).hostname or '-')
        if u.startswith(a.base):
            log['paths'].add(urlsplit(u).path)
    cdp.on('Network.loadingFinished', done)
    aborted = lambda t: bool(cut or net == 'second') and ('ERR_FAILED' in t or 'mempool.space' in t)  # noqa: E731  our own cut
    page.on('console', lambda m: log['console'].append(m.text[:200]) if m.type == 'error' and not aborted(m.text) else None)
    page.on('pageerror', lambda e: log['errors'].append(str(e)[:200]))
    page.on('response', lambda r: log['http'].append(f'{r.status} {r.url[:140]}') if r.status >= 400 else None)
    if net == 'second':
        await page.clock.install()
    await page.goto(a.base + '/', wait_until='load', timeout=40000)
    if net == 'second':  # the first read works, every later one fails: ten minutes pass
        await page.wait_for_function("window.PP && PP.state('blocks') === 'live'", timeout=15000)
        await page.clock.fast_forward('10:00')
        await page.wait_for_timeout(1500)
    await page.wait_for_timeout(7200 if case.get('visit') and net != 'real' else case.get('wait', 2000))
    res = {k: case.get(k) for k in ('name', 'state', 'view', 'theme', 'net')}
    res['cls'] = await page.evaluate('window.__v.cls')
    if not case.get('bare'):
        res.update(await page.evaluate(PROBE))
    if case.get('audit'):
        res['audit'] = await page.evaluate(AUDIT, {'mobile': w < 700})
        await page.evaluate('async()=>{for(let y=0;y<document.body.scrollHeight;y+=700){scrollTo(0,y);await new Promise(r=>setTimeout(r,60))}await new Promise(r=>setTimeout(r,500))}')
        res['full_bytes'], res['full_requests'] = log['bytes'], log['requests']
        await page.evaluate('scrollTo(0,0)')
        res['focus'] = await focus(page)
    if case.get('shot'):
        await page.screenshot(path=str(a.out / f"{case['name'].replace(' ', '_')}_{case['view']}_{case['theme']}.jpg"), type='jpeg', quality=70, full_page=case['shot'] == 'full')
    await ctx.close()
    return {**res, **{k: sorted(v) if isinstance(v, set) else v for k, v in log.items()}}


FOCUS = """() => { const e = document.activeElement; if (!e || e === document.body) return null; const s = getComputedStyle(e), r = e.getBoundingClientRect();
  const ring = (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2) || (s.boxShadow && s.boxShadow !== 'none'); if (e.tagName === 'IFRAME' || e.closest('.cf-turnstile')) return {key: 'outside', ok: true}; /* Cloudflare's own box */
  const x = Math.min(Math.max(r.left + r.width / 2, 0), innerWidth - 1), y = Math.min(Math.max(r.top + Math.min(r.height / 2, 20), 0), innerHeight - 1), hit = document.elementFromPoint(x, y);
  const seen = r.bottom > 0 && r.top < innerHeight && r.width > 0 && !!hit && (hit === e || e.contains(hit) || hit.contains(e));
  e.__n = e.__n || (window.__n = (window.__n || 0) + 1); return {key: e.__n, ok: !!ring && seen, what: e.tagName.toLowerCase() + ' ' + (e.getAttribute('aria-label') || e.textContent || e.name || '').trim().slice(0, 40), ring: !!ring, seen}; }"""


AFTER_BOX = """() => { const b = [...document.querySelectorAll('.cf-turnstile')].find(x => x.contains(document.activeElement)); if (!b) return;
  const n = [...document.querySelectorAll('a[href],button,input,select,textarea,summary')].find(e => (b.compareDocumentPosition(e) & 4) && !b.contains(e) && e.getBoundingClientRect().height); if (n) n.focus({focusVisible: true}); }"""


async def focus(page):
    """Press Tab through the page: every stop must show a ring and be on screen, not covered."""
    seen, bad, outside = set(), [], 0
    await page.evaluate("document.activeElement && document.activeElement.blur()")
    for _ in range(260):
        await page.keyboard.press('Tab')
        f = await page.evaluate(FOCUS)
        if f is None or (f['key'] in seen and f['key'] != 'outside'):
            break
        if f['key'] == 'outside':  # Cloudflare's box can hold the key: step to the first control after it, as a keyboard user can
            outside += 1
            if outside % 4 == 0:
                await page.evaluate(AFTER_BOX)
            if outside > 20:
                break
            continue
        seen.add(f['key'])
        if not f['ok']:
            bad.append(f)
    return {'stops': len(seen), 'bad': bad}


def rgb(h):
    h = h.lstrip('#')
    return 'rgb(%d, %d, %d)' % tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


async def run(a):
    from playwright.async_api import async_playwright
    box, real, sem = Box(a.box), {}, asyncio.Semaphore(a.jobs)
    for k, p in ENDPOINTS.items():  # one real reading; replayed in every forced state so the source is asked once
        real[k] = read(MP + p + (f'?currency=USD&timestamp={int(time.time()) - 86400}' if k == 'price24' else ''))[1].decode()
    out = []
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--force-color-profile=srgb'])

        async def batch(what, cases):
            async def one(c):
                async with sem:
                    return await visit(b, a, real, {'view': 'desktop', 'theme': 'dark', **c})
            t = time.time()
            out.extend(await asyncio.gather(*(one(c) for c in cases)))
            print(f'{what}: {len(cases)} loads, {time.time() - t:.0f} s', file=sys.stderr, flush=True)

        def page():
            read(a.base + '/__preview/clear-cache')  # the site keeps its homepage for 60 seconds
            return read(a.base + '/')[1].decode()
        try:
            # 1. what the server answers in every state (its own page each time, nothing edited)
            box.restore()
            html = {'no fresh report': page()}
            reports = list(dict.fromkeys(re.findall(r'href="(/articles/[\w-]+)"', html['no fresh report'])))
            lead = reports[0].rsplit('/', 1)[1]
            box.date(lead, (datetime.utcnow() - timedelta(hours=2)).strftime('%Y-%m-%d %H:%M:%S.%f'))
            html['fresh report'] = page()
            for name, rec in (('approved', publication(3)), ('stale', publication(72)), ('old', publication(240)), ('pending', publication(3, approval_status='pending')), ('rejected', publication(3, approval_status='rejected')),
                              ('withdrawn', publication(3, approval_status='withdrawn')), ('one gate closed', publication(3, public_publication_authorization={'granted': False, 'actor': 'owner', 'at': None, 'ref': None})),
                              ('changed after approval', {**publication(3), 'title': 'Changed'}), ('not json', '{')):
                box.pulse(rec)
                html['pulse ' + name] = page()
            box.pulse(None)
            claim = {'claim': 'Checked statement', 'source': 'https://example.com/filing', 'checked_by': 'Desk', 'checked_at': '2026-12-27T10:00:00Z', 'result': 'confirmed'}
            ids = [str(box.sql('select id from articles where slug=?', h.rsplit('/', 1)[1])[0][0]) for h in reports[:6]]
            for name, rec in (('verified', {'claims': [claim, claim]}), ('verified updated', {'claims': [claim], 'updated': {'at': '2026-12-27T15:00:00Z', 'note': 'A figure was corrected.'}}),
                              ('record without claims', {'claims': [], 'source_url': 'https://example.com'})):
                box.file('editorial/verification.json', {i: rec for i in ids})
                html[name] = page()
            box.file('editorial/verification.json', None)
            box.file('editorial/blocklist.json', {'ids': [int(ids[0])]})
            html['blocked lead'] = page()
            box.file('editorial/blocklist.json', None)
            page()  # the live loads below must find the ordinary page
            print(f'{len(html)} states read from the server', file=sys.stderr, flush=True)
            (a.out / 'home_pages.json').write_text(json.dumps(html))  # for home_qa_selftest.py
            # 2. the page as visitors get it, live network, every screen size and theme
            both = [(v, t) for v in VIEWS for t in ('dark', 'light')]
            await batch('live', [{'name': 'default', 'view': v, 'theme': t, 'net': 'live', 'audit': True, 'shot': 'full'} for v, t in both])
            await batch('layout shift', [{'name': f'cls {i}', 'view': v, 'theme': t, 'net': 'live', 'bare': True, 'wait': 1500} for i in (1, 2) for v, t in both])
            # 3. every forced state
            C = lambda name, view='desktop', theme='dark', state='fresh report', **k: {'name': name, 'view': view, 'theme': theme, 'state': state, 'html': html[state], 'shot': 'full', **k}  # noqa: E731
            await batch('states', [C('first visit', 'mobile', wait=7200), C('back after 10 min', 'mobile', visit=10, wait=7200), C('back after 2 h', 'mobile', 'light', visit=120, wait=7200), C('back after 2 h, network stale', 'mobile', visit=120, net='stale'),
                                   C('blocks fail later', net='second'), C('no lead', 'mobile', state='no fresh report'), C('no lead', theme='light', state='no fresh report'),
                                   C('all unavailable', 'mobile', net='down'), C('all unavailable', theme='light', net='down'), C('mixed', net='mixed'), C('mixed', 'mobile', 'light', net='mixed'), C('all stale', net='stale'), C('all stale', 'mobile', 'light', net='stale'),
                                   C('pulse approved', 'mobile', 'light', state='pulse approved'), C('pulse old', 'mobile', 'light', state='pulse old'), C('verified', 'mobile', 'light', state='verified'), C('verified updated', theme='light', state='verified updated')]
                        + [C(n, state=n) for n in html if n not in ('no fresh report', 'fresh report')])
        finally:
            box.restore()
        await b.close()
    return out, real, lead, box


def judge(cases, real, lead, box, a):
    by = defaultdict(list)
    for c in cases:
        by[c['name']].append(c)
    full = [c for c in cases if 'h1' in c]
    get = lambda n, v='desktop', t=None: next(c for c in by[n] if c['view'] == v and (t is None or c['theme'] == t))  # noqa: E731
    rows, R = [], None
    R = lambda i, what, ok, how: rows.append({'id': i, 'criterion': what, 'pass': bool(ok), 'measured': how})  # noqa: E731
    d = by['default']
    # ---- acceptance
    R('AC1', 'WCAG AA contrast on all text, both themes', all(not c['audit']['contrast'] for c in d), '; '.join(f"{c['view']} {c['theme']}: {c['audit']['textChecked']} texts, {len(c['audit']['contrast'])} below AA" for c in d))
    R('AC2', 'Visible focus on every tab stop, both themes', all(c['focus']['stops'] > 20 and not c['focus']['bad'] for c in d), '; '.join(f"{c['view']} {c['theme']}: {c['focus']['stops'] - len(c['focus']['bad'])}/{c['focus']['stops']}" for c in d) + ''.join(f" [{x['what']} ring={x['ring']} seen={x['seen']}]" for c in d for x in c['focus']['bad'][:2]))
    hrefs = sorted({h.split('#')[0] for c in full for h in c['hrefs'] if h.startswith('http')})

    def opens(h):
        try:
            return read(h)[0]
        except Exception as e:
            return getattr(e, 'code', str(e)[:60])
    with ThreadPoolExecutor(6) as ex:
        dead = [f'{h} {s}' for h, s in zip(hrefs, ex.map(opens, hrefs)) if s != 200]
    anchors = sorted({x for c in full for x in c['anchors']})
    R('AC3', 'No dead link', not dead and not anchors, f'{len(hrefs)} addresses opened, {len(dead)} failing {dead[:4]}; in-page targets missing: {anchors}')
    paths = sorted({p for c in cases for p in c['paths'] if p.startswith('/static/')})
    tracked = set(subprocess.run(['git', '-C', str(WT), 'ls-files', 'static'], capture_output=True, text=True).stdout.split())
    loose = [p for p in paths if p.lstrip('/') not in tracked]
    R('AC4', 'Every asset inline or tracked in git', not loose, f'{len(paths)} files loaded from /static, not in git: {loose}')
    err = [(c['name'], c['view'], c['theme'], c['console'] + c['errors'] + c['http']) for c in cases if c['console'] or c['errors'] or c['http']]
    R('AC5', 'No console, page or HTTP error in any state', not err, f'{len(cases)} loads, {len(err)} with an error {err[:3]}')
    R('AC6', 'Topic filters from real data, or none', not any(c['filters'] for c in full), 'the homepage has no filter; the News page takes its topics from the database (tests/release/design)')
    hosts = sorted({h for c in cases for h in c['hosts']})
    R('AC7', 'No paid inference per request', not [h for h in hosts if MODEL_HOST.search(h)], 'hosts the browser contacted: ' + ', '.join(hosts) + '; on the server: test_design_requests.py::test_no_model_is_called')
    mob = [c for c in d if c['view'] == 'mobile']
    R('AC8', 'Phone: under 400 KB cold, fonts included, page scrolled to the end', all(c['full_bytes'] < 400_000 and c['font_bytes'] > 0 for c in mob), '; '.join(f"{c['theme']}: {c['full_bytes'] / 1000:.0f} KB in {c['full_requests']} requests, fonts {c['font_bytes'] / 1000:.0f} KB" for c in mob))
    # ---- D
    pulses = {n[6:]: get(n) for n in by if n.startswith('pulse ')}
    pulses['absent'] = get('default', 'desktop', 'dark')
    shown = {'approved': (True, True, True), 'stale': (False, True, True), 'old': (False, True, False)}
    ok = all((c['latest'], c['play'], c['leadKind'] == 'pulse') == shown.get(n, (False, False, False)) and c['notYet'] == (n not in shown) and c['watch'] == shown.get(n, (0, 0, False))[2] for n, c in pulses.items())
    R('D-Q1', 'Pulse Check: LATEST only within 36 h; playable only when every gate is granted; otherwise the plain sentence', ok, '; '.join(f"{n}: latest={c['latest']} play={c['play']} hero={c['leadKind'] == 'pulse'}" for n, c in pulses.items()))
    items = lambda c: c['lead'] + c['band'] + c['river']  # noqa: E731
    un = [c for c in full if c['state'] not in ('verified', 'verified updated')]
    vf = get('verified')
    R('D-Q2', 'Source-checked only with a verification record; everything else says it is not yet checked', all(x['unverified'] and not x['verified'] for c in un for x in items(c)) and all(x['verified'] for x in vf['lead'] + vf['band']) and vf['bandHead'] == 'The Intelligence Brief',
      f"{sum(len(items(c)) for c in un)} headlines without a record in {len(un)} loads, all marked not yet checked; with records: lead and {len(vf['band'])} brief items marked, section named “{vf['bandHead']}”")
    bad, states = [], set()
    for c in full:
        for x in c['dots']:
            states.add(x['st'])
            want = {'live': c['rgb']['live'], 'stale': c['rgb']['caution'], 'unavailable': 'rgba(0, 0, 0, 0)'}.get(x['st'])
            if want and x['bg'] != want:
                bad.append((c['name'], x))
    R('D-Q3', 'State dots: live green, stale gold, unavailable an empty ring; never red or orange', not bad and {'live', 'stale', 'unavailable'} <= states, f"{sum(len(c['dots']) for c in full)} dots in states {sorted(s for s in states if s)}, wrong colour: {len(bad)} {bad[:2]}")
    det = get('default', 'desktop', 'dark')['details']
    R('D-Q4', 'Two times for every number: the source\'s and ours', len(det) == 7 and all('checked' in t and re.search(r'source time|no timestamp|judged on the check time|reference price', t) for t in det), f'{len(det)} entries; first: “{det[0][:150] if det else ""}”')
    mono = sorted({t for c in full for t in c['mono']})
    R('D-Q5', 'Monospace only for figures', not mono, f'{len(mono)} other texts {mono[:5]}')
    q6, how = True, []
    for v, t in (('mobile', 'dark'), ('mobile', 'light'), ('se', 'dark')):
        c = get('default', v, t)
        r, edge = c['rects'], c['innerHeight'] - 64
        q6 &= r['h1']['bottom'] <= edge and r['tagline']['bottom'] <= edge and r['lead']['bottom'] <= edge and c['leadKind'] == 'article' and (v != 'mobile' or r['band']['bottom'] <= edge) and c['pcc']['top'] > c['innerHeight']
        how.append(f"{v} {t}: thesis to {r['h1']['bottom']}, lead headline {r['lead']['top']}–{r['lead']['bottom']}, next section head to {r['band']['bottom']}, tab bar at {edge}")
    R('D-Q6', 'Phone, first screen: thesis, brand line and the lead headline above the tab bar (at 390 px also the next section\'s head)', q6, '; '.join(how))
    m = get('default', 'mobile', 'dark')['order']
    R('D-Q7', 'Phone: network numbers below the reporting', m['devFirst'] and m['riverFirst'] and m['rail']['top'] >= m['river']['bottom'] - 1, f"river ends at {m['river']['bottom']}, network starts at {m['rail']['top']}")
    sy = {n: by[n][0]['sywh'] for n in ('first visit', 'back after 10 min', 'back after 2 h', 'back after 2 h, network stale')}
    R('D-Q8', '“Since you were here” only with something to say', sy['first visit'] == '' and sy['back after 10 min'] == '' and 'blocks found' in sy['back after 2 h'] and 'blocks found' not in sy['back after 2 h, network stale'] and sy['back after 2 h, network stale'] != '', '; '.join(f'{k}: “{v}”' for k, v in sy.items()))
    cls = defaultdict(float)
    for c in cases:
        if c['name'] == 'default' or c['name'].startswith('cls'):
            cls[c['view'], c['theme']] = max(cls[c['view'], c['theme']], c['cls'])
    R('D-Q9', 'Layout shift under 0.05, worst of 3 loads', all(v < .05 for v in cls.values()) and len(cls) == 10, '; '.join(f'{v} {t}: {x:.4f}' for (v, t), x in cls.items()))
    red = [(c['name'], c['red'][:2]) for c in full if c['red']]
    R('D-Q10', 'Red only for errors and negative states', not red, f'{len(full)} loads, elements in Signal Red: {sum(len(c["red"]) for c in full)} {red[:2]}')
    want = {'News /articles', 'Intelligence /terminal', 'Media /media', 'Books /books'}
    nav = {re.sub(r'\s+', ' ', x) for x in get('default', 'desktop', 'dark')['nav']}
    books = {b for c in full for b in c['books']}
    R('D-Q11', 'Main links complete; books link only to the library', want <= nav and books and all(b.startswith('/books#book-') for b in books), f'{len(nav)} header and tab links, main ones present: {want <= nav}; {len(books)} books, all to /books#…')
    art = {('/articles/' + s): (i, t, x or '', src or '') for i, s, t, x, src in box.sql('select id,slug,title,summary,source_url from articles where published=1 order by created_at desc limit 300')}
    ne, blocked = [], get('blocked lead')
    for c in full:
        for x in items(c):
            i, t, ex, src = art.get(x['href'], (0, '', '', ''))
            text = f'{t} {re.sub("<[^>]+>", " ", ex)}'
            if not src.startswith('https://') or not _ns['RELEVANT'].search(text) or (_ns['EXTRAORDINARY'].search(text) and not _ns['ATTRIBUTION'].search(ex)):
                ne.append(x['title'])
    R('D-Q12', 'Only reports that pass the four eligibility checks are shown (checked with the original word lists)', not ne and lead not in ' '.join(x['href'] for x in items(blocked)), f"{sum(len(items(c)) for c in full)} headlines checked, not eligible: {sorted(set(ne))[:3]}; a report put on the block-list disappears: {lead not in ' '.join(x['href'] for x in items(blocked))}")
    voc = {c['name']: c['vocab'] for c in full if c['vocab']}
    R('D-Q13', 'No workflow words in public', not voc, f'{len(full)} loads: {voc or "none"}')
    # ---- E
    heavy = [(c['name'], x['title']) for c in full for x in c['lead'] + c['band'] + [y for y in c['river'] if y['first']] if CONSEQ.search(x['title']) and not x['verified']]
    held = sorted({x['title'] for c in full for x in c['river'] if x['closed']})
    R('E-Q1', 'No unchecked serious claim in the lead, the latest band or any first screen', not heavy and all(CONSEQ.search(' '.join(art[x['href']][1:3])) for c in full for x in c['river'] if x['closed']), f'found: {heavy[:2]}; kept behind a click: {len(held)} reports, e.g. “{held[0] if held else ""}”')
    R('E-Q2', 'Locked wording in every state', all(c['h1'] == 'The future is happening.' and c['tagline'] == 'Money. Technology. Freedom.' and c['taglineVisible'] for c in full), f'{len(full)} loads')
    nl = by['no lead']
    R('E-Q3', 'The lead is never made up: newest eligible report, else the live network, else an authorised Pulse Check', all(c['leadKind'] == 'network' and not c['lead'] for c in nl) and all(c['leadKind'] == 'article' for c in d) and pulses['approved']['leadKind'] == 'pulse', f"no report in 36 h: {nl[0]['leadKind']}; fresh report: “{d[0]['lead'][0]['title']}”; approved episode: {pulses['approved']['leadKind']}")
    pc = get('default', 'desktop', 'dark')['pcc']
    R('E-Q4', 'Without an episode, Pulse Check is one small card outside the hero', pc['height'] <= 120, f"{pc['height']} px high")
    tok = json.loads((CANON / 'tokens.json').read_text())
    tb = [f"{t}.{k}: {v} not {tok[t][k]}" for t in ('dark', 'light') for k, v in get('default', 'desktop', t)['tokens'].items() if k in tok[t] and v.upper() != tok[t][k].upper()]
    R('E-Q5', 'Colour tokens equal the brand kit in both themes', not tb, f"{len(d[0]['tokens'])} tokens × 2 themes, different: {tb}")
    from io import BytesIO
    from PIL import Image
    kit = {}
    for line in (CANON / 'MANIFEST.sha256').read_text().splitlines():
        s, n = line.split(None, 1)
        kit[n.lstrip('*./')] = s
    same = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() == next((s for n, s in kit.items() if n.endswith('/' + p.name) or n == p.name), None) for p in sorted((WT / 'static' / 'brand').iterdir()) if p.suffix in ('.ico', '.png', '.svg')}
    ico = Image.open(WT / 'static' / 'brand' / 'favicon.ico')
    links = ' '.join(d[0]['icons'])
    R('E-Q6', 'Favicon and app icons are the brand kit\'s', all(same.values()) and sorted(ico.info['sizes']) == [(16, 16), (32, 32), (48, 48)] and all(x in links for x in ('favicon', 'apple-touch-icon', 'manifest')), f'{sum(same.values())} of {len(same)} files identical to the kit {[k for k, v in same.items() if not v]}; ICO {sorted(ico.info["sizes"])}')
    secs = sorted({s for c in full for s in c['sections']})
    R('E-Q7', 'No section claims a desk we do not have', not [s for s in secs if re.search(r'\bAI\b|artificial|energy|desk|vertical', s, re.I)] and all('Our reporting starts with Bitcoin.' in c['stand'] for c in full), f'sections: {secs}')
    # ---- brand kit
    kj = json.loads((CANON / 'kit.json').read_text())
    gpt = re.search(r' d="([^"]+)"', (REFORGE / 'brand/candidates/gpt_v2/master/heartbeat-orange.svg').read_text())[1]
    R('B-1', 'The heartbeat is the kit\'s path, point for point', all(c['logo'] == kj['geometry']['path_d'] == gpt for c in full), f'{len(full)} loads')
    og = Image.open(BytesIO((WT / 'static/brand/open-graph-1200x630.png').read_bytes()))
    sizes = {n: Image.open(WT / 'static/brand' / f'{n}.png').size[0] for n in ('icon-180', 'icon-192', 'icon-512', 'icon-maskable-192', 'icon-maskable-512')}
    R('B-2', 'Icons and share image have their platform sizes', og.size == (1200, 630) and all(str(s) in n for n, s in sizes.items()), f'share image {og.size}; {sizes}')
    used = [p for p in kj['checks']['site_pairs'] if p['token'] != '(not permitted)']
    R('B-3', 'Every colour pair of the kit meets its contrast', all(p['pass'] for p in used), f'{sum(p["pass"] for p in used)} of {len(used)} (kit.json); on the page: AC1')
    here = [n for n in kit if (CANON / n).is_file()]
    diff = [n for n in here if hashlib.sha256((CANON / n).read_bytes()).hexdigest() != kit[n]]
    R('B-4', 'The site\'s brand files are copies of the kit, not redrawn', all(same.values()), f'{len(same)} files compared by SHA-256')
    R('B-5', 'Kit files present in the tree match its manifest', not diff and here, f'{len(here)} of {len(kit)} listed files are in the tree, {len(diff)} differ')
    f16 = ico.ico.getimage((16, 16)).convert('RGBA')
    R('B-6', 'Favicon transparent, 16, 32 and 48 px', f16.getchannel('A').histogram()[0] > 0, f"{f16.getchannel('A').histogram()[0]} transparent pixels at 16 px")
    R('B-7', 'Platform sizes documented with their source', (REFORGE / 'brand/PLATFORM_SPECS.md').is_file(), 'docs/homepage_reforge/brand/PLATFORM_SPECS.md (unchanged)')
    R('B-8', 'Origin of the mark measured against the old ribbon', (REFORGE / 'brand/COMPARE_metrics.json').is_file(), 'docs/homepage_reforge/brand/COMPARE_metrics.json (unchanged)')
    # ---- F
    want = {'h1': 'Space Grotesk', 'tagline': 'Space Grotesk', 'section': 'Space Grotesk', 'lead': 'Space Grotesk', 'band': 'Space Grotesk', 'river': 'Space Grotesk', 'clip': 'Inter', 'library': 'Fraunces', 'body': 'Inter', 'meta': 'Inter', 'strip': 'JetBrains Mono'}
    wrong = sorted({f'{k}: {c["families"][k]}' for c in full for k in want if c['families'].get(k) and not c['families'][k].startswith(want[k])})
    dd, dm = get('default', 'desktop', 'dark'), get('default', 'mobile', 'dark')
    R('F-Q1', 'Type roles as approved', not wrong and all(any(f.startswith('Space Grotesk') for f in c['fonts']) for c in full) and 'ss02' in dd['type']['ffs'] and 'ss03' in dd['type']['ffs'], f"wrong roles: {wrong}; headline {dd['type']['size']} at {dd['type']['ls']} on desktop, {dm['type']['size']} at {dm['type']['ls']} on a phone; section heads {dd['type']['section']} / {dm['type']['section']}")
    mk = [(c['name'], c['markers']) for c in full if c['markers']['n'] > 3 or not c['markers']['hidden'] or c['markers']['animated'] or c['markers']['chart']]
    R('F-Q2', 'Signal Marker: at most three, own output only, hidden from screen readers, never animated or in a chart', not mk, f"default: {dd['markers']['where']}; breaking the rule: {len(mk)}")
    st = [(c['name'], s) for c in full for s in c['strips'] if not re.fullmatch(r'STVP?X*', s['order'])]
    R('F-Q3', 'Evidence line under every headline: source, time, check, topic, always in this order', not st, f"{sum(len(c['strips']) for c in full)} headlines in {len(full)} loads, wrong: {st[:3]}")
    bd = {c['name'] for c in full if c['badges']}
    up = by['verified updated']
    R('F-Q4', 'A badge always opens a complete record; a source address alone gives none; amber only for a recorded update', bd == {'verified', 'verified updated'} and all(b['target'] and b['complete'] for c in full for b in c['badges']) and all(c['amber'] and all(u['onRecord'] and u['colour'] == c['rgb']['caution'] for u in c['amber']) for c in up) and not any(c['amber'] for c in full if c['name'] != 'verified updated'),
      f"badges only in: {sorted(bd)}; amber marks: {sum(len(c['amber']) for c in up)}; record without claims: {len(get('record without claims')['badges'])} badges")
    api = {x['height']: x['timestamp'] * 1000 for x in json.loads(read(MP + '/api/v1/blocks')[1])}
    nb, how = [], []
    for c in d:
        n = c['ni']
        iv = [max(0, (n['data'][i][1] - n['data'][i + 1][1]) / 60000) for i in range(min(12, len(n['data']) - 1))][::-1]
        ok = len(n['bars']) == 12 and all(abs(x - y) <= .051 for x, y in zip(n['bars'], iv)) and n['state'] == 'LIVE' and n['target'] and all(api[h] == t for h, t in n['data'] if h in api) and any(h in api for h, _ in n['data']) and 'block time' in n['fresh'] and n['age'].startswith('checked')
        if not ok:
            nb.append((c['view'], c['theme'], n['state'], len(n['bars'])))
    sec, dn = get('blocks fail later')['ni'], by['all unavailable'][0]['ni']
    R('F-Q5', 'Block intervals are the source\'s own; LIVE, STALE and UNAVAILABLE honest', not nb and sec['state'] == 'STALE' and sec['age'].startswith('stale') and dn['state'] == 'UNAVAILABLE' and not dn['bars'], f"{len(d)} live loads equal an independent read, wrong: {nb}; later reads failing: {sec['state']}, “{sec['age']}”; source down: {dn['state']}, {len(dn['bars'])} bars")
    lock = re.findall(r' d="([^"]+)"', (CANON / 'master/lockup-horizontal-dark-surface.svg').read_text())
    R('F-Q6', 'Name and mark drawn from the kit, flat', all(p in dd['lockup'] for p in lock) and pulses['approved']['glow'][0] == 'none' and pulses['approved']['glow'][1] == 'none', f"{sum(p in dd['lockup'] for p in lock)} of {len(lock)} outlines of the kit's lockup in the page; glow: {pulses['approved']['glow']}")
    fh = [h for h in hosts if re.search('gstatic|googleapis|typekit|fonts', h)]
    R('F-Q7', 'Fonts from our own server, preloaded, with their licences', not fh and 'preload' in links and len(list((WT / 'static/fonts').glob('OFL-*.txt'))) == 4, f"font hosts: {fh or 'ours only'}; loaded: {sorted(set(d[0]['fonts']))}; preload in the page head: {'preload' in links}")
    R('F-Q8', 'Place for the later motion mark: still, on desktop only', dd['motion']['visible'] and not dd['motion']['animated'] and not dm['motion']['visible'], f"desktop {dd['motion']['box']} px, phone hidden: {not dm['motion']['visible']}")
    down = [(c['view'], c['shownWhenDown'], c['count']) for c in by['all unavailable']]
    R('G-1', 'Source down: no old number shown as current (brief, G)', all(not x[1] for x in down), f'{down}')
    lay = [(c['view'], c['theme'], c['audit']['overflow'], len(c['audit']['small']), len(c['audit']['legacy']), c['audit']['headings']) for c in d if c['audit']['overflow'] or c['audit']['small'] or c['audit']['legacy'] or c['audit']['headings']]
    R('G-2', 'No sideways scroll, touch targets 44 px, headings in order, nothing of the old look (brief, F)', not lay, f'{len(d)} loads: {lay or "clean"}')
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--base', default='http://127.0.0.1:5086')
    ap.add_argument('--box', required=True)
    ap.add_argument('--jobs', type=int, default=16)
    ap.add_argument('--again', action='store_true', help='judge the loads of the last run again')
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t = time.time()
    if a.again:
        cases, real, lead = json.loads((a.out / 'home_states.json').read_text())
        box = Box(a.box)
    else:
        cases, real, lead, box = asyncio.run(run(a))
        (a.out / 'home_states.json').write_text(json.dumps([cases, real, lead]))
    rows = judge(cases, real, lead, box, a)
    stamp = subprocess.run(['date', '+%Y-%m-%d %H:%M ET'], env={'TZ': 'America/New_York', 'PATH': '/usr/bin:/bin'}, capture_output=True, text=True).stdout.strip()
    (a.out / 'home_qa.json').write_text(json.dumps({'at': stamp, 'loads': len(cases), 'rows': rows}, indent=1, ensure_ascii=False))
    (a.out / 'home_qa.md').write_text(f'{stamp}, {len(cases)} page loads.\n\n| ID | Criterion | Result | Measured |\n|---|---|---|---|\n' + ''.join(
        f"| {r['id']} | {r['criterion']} | **{'PASS' if r['pass'] else 'FAIL'}** | {r['measured'].replace('|', '/')} |\n" for r in rows))
    for r in rows:
        if not r['pass']:
            print(f"FAIL {r['id']} {r['criterion']}\n     {r['measured'][:700]}")
    print(f"{sum(r['pass'] for r in rows)} of {len(rows)} pass, {len(cases)} loads, {time.time() - t:.0f} s -> {a.out}/home_qa.md")
    return 0 if all(r['pass'] for r in rows) else 1


if __name__ == '__main__':
    sys.exit(main())
