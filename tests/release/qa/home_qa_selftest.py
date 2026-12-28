#!/usr/bin/env python3
"""Does home_qa.py notice a fault? Each line breaks the homepage in one way, in the browser only, and names the criterion
that must then fail. Uses the loads recorded by the last home_qa.py run.   home_qa_selftest.py OUT --base URL --box BOX"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

import home_qa as q

css = lambda s: lambda h: h.replace('</head>', f'<style>{s}</style></head>', 1)  # noqa: E731
body = lambda s: lambda h: h.replace('</main>', s + '</main>', 1)  # noqa: E731


def swap(a, b):
    def f(h):
        assert a in h, a
        return h.replace(a, b, 1)
    return f


FAULTS = [  # criterion that must fail, the recorded load that is replaced (name, view, theme), what is broken, further settings
    ('AC1', ('default', 'desktop', 'dark'), css('.stand{color:#3a3a3a!important}'), {}),
    ('AC2', ('default', 'desktop', 'dark'), css('*:focus-visible{outline:none!important;box-shadow:none!important}'), {}),
    ('AC3', ('default', 'desktop', 'dark'), body('<a href="#nowhere">x</a>'), {}),
    ('AC5', ('default', 'desktop', 'dark'), body('<script>throw new Error("broken")</script>'), {}),
    ('AC8', ('default', 'mobile', 'dark'), body(''.join(f'<img alt="" width="10" height="10" src="/static/brand/open-graph-1200x630.png?n={i}">' for i in range(5))), {}),
    ('D-Q1', ('pulse pending', 'desktop', 'dark'), None, {'state': 'pulse approved'}),
    ('D-Q2', ('default', 'desktop', 'dark'), swap('<span class="ev__v">Not yet source-checked</span>', '<span class="ev__v ev__v--ok">Source-checked</span>'), {}),
    ('D-Q3', ('default', 'desktop', 'dark'), css('.is-live .st-dot{background:#F7931A!important}'), {}),
    ('D-Q5', ('default', 'desktop', 'dark'), css('.stand{font-family:"JetBrains Mono"!important}'), {}),
    ('D-Q6', ('default', 'mobile', 'dark'), css('.hero{padding-top:420px!important}'), {}),
    ('D-Q8', ('back after 10 min', 'mobile', 'dark'), None, {'visit': 120, 'wait': 7200}),
    ('D-Q9', ('default', 'desktop', 'dark'), body('<script>setTimeout(function(){document.querySelector("main").style.marginTop="400px"},700)</script>'), {}),
    ('D-Q10', ('default', 'desktop', 'dark'), css('.tagline{color:var(--negative)!important}'), {}),
    ('D-Q12', ('blocked lead', 'desktop', 'dark'), None, {'state': 'fresh report'}),
    ('D-Q13', ('default', 'desktop', 'dark'), body('<p>Waiting for editorial approval</p>'), {}),
    ('E-Q1', ('default', 'desktop', 'dark'), lambda h: q.re.sub(r'(<h3><a href="/articles/[^"]+">)[^<]+', r'\1Bitcoin exchange hacked, coins stolen', h, count=1), {}),
    ('E-Q2', ('default', 'desktop', 'dark'), swap('The future is happening.</h1>', 'The future.</h1>'), {}),
    ('E-Q3', ('no lead', 'mobile', 'dark'), None, {'state': 'fresh report'}),
    ('E-Q5', ('default', 'desktop', 'dark'), css('[data-theme=dark]{--text-2:#ffffff!important}'), {}),
    ('F-Q2', ('default', 'desktop', 'dark'), body('<h2>x<svg class="sm" width="20" height="20" aria-hidden="true"></svg></h2>'), {}),
    ('F-Q3', ('default', 'desktop', 'dark'), swap('<div class="ev"><span class="ev__s">Protocol Pulse</span>', '<div class="ev">'), {}),
    ('F-Q5', ('default', 'desktop', 'dark'), None, {'shift': True}),
    ('F-Q6', ('default', 'desktop', 'dark'), lambda h: h.replace(q.re.findall(r' d="([^"]+)"', (q.CANON / 'master/lockup-horizontal-dark-surface.svg').read_text())[-1], 'M0 0h1'), {}),
    ('G-1', ('all unavailable', 'mobile', 'dark'), css('.is-unavailable .val{display:inline!important}'), {'net': 'down'}),
    ('G-2', ('default', 'mobile', 'dark'), css('.btn{min-height:20px!important;height:20px!important;padding:0!important}'), {}),
    ('G-3', ('default', 'desktop', 'dark'), css('.river>.it:nth-of-type(n+9){display:none!important}'), {}),
    ('G-3', ('default', 'mobile', 'dark'), css('.river>.it{display:grid!important}'), {}),
]


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--base', default='http://127.0.0.1:5086')
    ap.add_argument('--box', required=True)
    a = ap.parse_args()
    from playwright.async_api import async_playwright
    cases, real, lead = json.loads((a.out / 'home_states.json').read_text())
    pages = json.loads((a.out / 'home_pages.json').read_text())
    moved = json.dumps([{**b, 'timestamp': b['timestamp'] + 60 * (i % 3)} for i, b in enumerate(json.loads(real['blocks']))])
    box, sem = q.Box(a.box), asyncio.Semaphore(16)
    q.read = lambda url, timeout=20: (200, real['blocks'].encode())  # links were opened in the real run
    clean = {r['id'] for r in q.judge(cases, real, lead, box, a) if not r['pass']}
    bad = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--force-color-profile=srgb'])

        async def one(crit, key, change, more):
            state = more.get('state') or next(c['state'] for c in cases if (c['name'], c['view'], c['theme']) == key and c.get('state')) if key[0] != 'default' else 'fresh report'
            html = pages[state]
            case = {'name': key[0], 'view': key[1], 'theme': key[2], 'net': 'real', 'audit': key[0] == 'default', **more, 'html': change(html) if change else html}
            if change:
                assert case['html'] != html, crit
            async with sem:
                return crit, key, await q.visit(b, a, {**real, 'blocks': moved} if more.get('shift') else real, case)
        for crit, key, r in await asyncio.gather(*(one(*f) for f in FAULTS)):
            r['state'] = next((c['state'] for c in cases if (c['name'], c['view'], c['theme']) == key), None)
            cs = [r if (c['name'], c['view'], c['theme']) == key else c for c in cases]
            failed = {x['id'] for x in q.judge(cs, real, lead, box, a) if not x['pass']} - clean
            ok = crit in failed
            bad += not ok
            print(f"{'noticed' if ok else 'MISSED '} {crit:6} {' '.join(key):34} failed: {' '.join(sorted(failed)) or 'nothing'}")
        await b.close()
    print(f'{len(FAULTS) - bad} of {len(FAULTS)} faults noticed' + (f'; failing before any fault: {sorted(clean)}' if clean else ''))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
