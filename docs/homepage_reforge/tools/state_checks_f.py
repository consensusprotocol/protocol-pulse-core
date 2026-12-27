#!/usr/bin/env python3
"""
state_checks_f.py — DOM assertions for prototype F (owner ruling 6, 2026-11-25): E's checks re-run on F (D-Q1..D-Q13 and
E-Q1..E-Q7 probes, with F's evidence-strip markup in place of E's meta line), plus F's own:
- typography: the faces actually loaded, and the computed families per role;
- Signal Marker: count, placement, aria-hidden, not animated;
- Evidence Strip: present under every headline, in the fixed order;
- badges: each links to a verification record with checked claims; amber only on a record;
- Network Instrument: bars equal the intervals of the data the page holds, which are checked against an independent read of
  mempool.space; a forced STALE (the second blocks poll fails);
- the reserved motion slot, the favicon and manifest links, and flat marks (no glow).
One fresh browser context per case; colour scheme emulated per case. Read-only: loads the localhost preview, and reads
mempool.space's public blocks endpoint once.
Usage: python3 state_checks_f.py --base http://127.0.0.1:5078/F/ --out ../evidence/F/state_checks.json
"""
import argparse
import datetime as dt
import json
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

from capture import VIEWPORTS
import state_checks_e as sce

ROOT = Path(__file__).resolve().parent.parent
TOKEN_VARS = sce.TOKEN_VARS

# E's probe, with F's verification markup: "Not yet source-checked" is .ev__v, a badge is .ev__v--ok
PROBE_E = (sce.PROBE.replace("a.closest('article').querySelector('.uv')", "a.closest('article').querySelector('.ev__v:not(.ev__v--ok)')")
           .replace("a.closest('article').querySelector('.vb')", "a.closest('article').querySelector('.ev__v--ok')")
           .replace("verifiedBandFixture: qa('[data-devs] .dv .fx').length", "verifiedBandFixture: qa('[data-devs] .dv .fx').length, verifiedBandBadges: qa('[data-devs] .dv .ev__v--ok').length"))
assert PROBE_E.count(".ev__v--ok") == 3 and ".uv" not in PROBE_E and ".vb" not in PROBE_E

PROBE_F = r"""
() => {
  const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
  const vis = e => !!e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[hidden]') && e.getBoundingClientRect().height > 0;
  const cs = s => { const e = q(s); return e ? getComputedStyle(e) : null; };
  const fam = s => { const c = cs(s); return c ? c.fontFamily.split(',')[0].replace(/["']/g, '').trim() : null; };
  const heads = [...qa('[data-lead] .lc').map(e => ['lead', e]), ...qa('[data-devs] .it, [data-devs] .dv').map(e => ['band', e]), ...qa('[data-river] .it').map(e => ['river', e]),
                 ...qa('.clipc').map(e => ['clip', e]), ...qa('[data-lead] .ps__cap').map(e => ['poster', e]), ...qa('.pcc').filter(e => /previous edition/.test(e.textContent)).map(e => ['pcc', e]),
                 ...qa('.srow').map(e => ['saved', e])];
  const order = ev => [...ev.children].map(c => c.classList.contains('ev__s') ? 'S' : /^(Filed|Published)/.test(c.textContent.trim()) ? 'T'
                       : (c.classList.contains('ev__v') || c.querySelector('.ev__v')) ? 'V' : c.classList.contains('ev__t') ? 'P' : 'X').join('');
  const strips = heads.map(([k, e]) => { const ev = e.querySelector('.ev'); return {kind: k, has: !!ev, order: ev ? order(ev) : ''}; });
  const badges = qa('.ev__v--ok').map(a => { const t = document.getElementById((a.getAttribute('href') || '').slice(1));
    const rows = t ? [...t.querySelectorAll('tbody tr')] : []; return {href: a.getAttribute('href'), target: !!t, claims: rows.length,
    complete: rows.length > 0 && rows.every(r => r.querySelectorAll('td').length === 4 && [...r.querySelectorAll('td')].every(td => td.textContent.trim())), fixture: !!a.closest('.ev').querySelector('.fx')}; });
  const amber = qa('.ev__u').map(u => ({onRecord: !!u.parentElement.querySelector('.ev__v--ok')}));
  const bars = qa('[data-ni-chart] rect').map(r => parseFloat((r.querySelector('title') || {}).textContent));
  const rec = window.PP && PP.rec('blocks');
  const markers = qa('.sm');
  const ms = q('[data-motion-slot]');
  const pm = q('.poster__mark'), po = q('.poster');
  const pub = (() => { const m = q('main').cloneNode(true); m.querySelectorAll('[data-qa-panel],[data-vrecs]').forEach(x => x.remove()); return m.innerText; })();
  return {
    fontsLoaded: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family + '|' + f.weight),
    families: {h1: fam('.hero h1'), tagline: fam('.tagline'), section: fam('.sh h2'), lead: fam('[data-lead] h3'), band: fam('[data-devs] h3'), river: fam('[data-river] h3'),
               clip: fam('.clipc .ti'), library: fam('.shelf .cap'), body: fam('.stand'), meta: fam('.ev'), strip: fam('.si .val')},
    h1: {size: (cs('.hero h1') || {}).fontSize, ls: (cs('.hero h1') || {}).letterSpacing, ffs: (cs('.hero h1') || {}).fontFeatureSettings, weight: (cs('.hero h1') || {}).fontWeight},
    sectionSize: (cs('.sh h2') || {}).fontSize,
    markers: {count: markers.filter(vis).length, total: markers.length, hidden: markers.every(m => m.getAttribute('aria-hidden') === 'true'),
              animated: markers.some(m => m.getAnimations && m.getAnimations({subtree: true}).length > 0),
              where: markers.map(m => (m.closest('h2,h3') || {}).textContent ? m.closest('h2,h3').textContent.trim().slice(0, 40) : '?'),
              inChart: markers.some(m => !!m.closest('[data-ni-chart]'))},
    strips, badges, amber,
    ni: {bars, target: !!q('[data-ni-chart] line'), state: (q('[data-ni-state]') || {}).textContent, st: (q('.ni') || {getAttribute: () => null}).getAttribute('data-st'),
         cap: (q('[data-ni-cap]') || {}).textContent, fresh: (q('[data-ni-fresh]') || {}).textContent, age: (q('.ni [data-age]') || {}).textContent,
         data: rec ? rec.data.slice(0, 13).map(b => [b.height, b.t]) : null, source: rec ? rec.source : null},
    motion: {exists: !!ms, visible: vis(ms), animated: !!ms && ms.getAnimations({subtree: true}).length > 0, rect: ms ? (b => [Math.round(b.width), Math.round(b.height)])(ms.getBoundingClientRect()) : null},
    links: qa('link[rel~="icon"], link[rel="apple-touch-icon"], link[rel="manifest"], link[rel="preload"]').map(l => l.rel + ' ' + l.getAttribute('href')),
    glow: {posterMarkFilter: pm ? getComputedStyle(pm).filter : null, posterBefore: po ? getComputedStyle(po, '::before').backgroundImage : null},
    logoPath: q('#i-logo path') ? q('#i-logo path').getAttribute('d') : null,
    internalWords: (pub.match(/eligibility screen|\bP1\b|pipeline|fixture-checker/gi) || [])
  };
}
"""

CASES = sce.CASES + [("verify=updated", "?verify=updated", "desktop", "dark", None, 3500), ("verify=url-only", "?verify=url-only", "desktop", "light", None, 3500),
                     ("verify=fixture", "?verify=fixture", "mobile", "dark", None, 3500), ("ni stale (2nd blocks poll fails)", "", "desktop", "dark", None, 40000)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    elig = json.loads((ROOT / "prototypes/_data/eligibility.json").read_text())["items"]
    snap = json.loads((ROOT / "prototypes/_data/snapshot.json").read_text())
    eligible_urls = {x["url"] for x in snap["site"]["articles"] if elig.get(str(x["id"]), {}).get("eligible")}
    results = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, query, vk, scheme, prev_min, wait in CASES:
            v = VIEWPORTS[vk]
            kw = dict(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=1, is_mobile=v["mobile"], has_touch=v["touch"],
                      locale="en-US", timezone_id="America/New_York", color_scheme=scheme)
            if v["ua"]:
                kw["user_agent"] = v["ua"]
            ctx = b.new_context(**kw)
            if prev_min is not None:
                m = snap["mempool"]
                ctx.add_init_script("try{localStorage.setItem('pp.hp.v2.visit', JSON.stringify({t: Date.now() - %d*60000, height: %d, price: %f}))}catch(e){}"
                                    % (prev_min, m["blocks"][0]["height"], m["prices"]["USD"]))
            pg = ctx.new_page()
            if name.startswith("ni stale"):
                calls = [0]

                def blocks_route(route):                     # one parameter: Playwright then passes the route only
                    calls[0] += 1
                    route.continue_() if calls[0] == 1 else route.abort()
                pg.route("**/api/v1/blocks", blocks_route)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(a.base + query, wait_until="load")
            pg.wait_for_timeout(wait)
            res = pg.evaluate(PROBE_E, TOKEN_VARS)
            res["f"] = pg.evaluate(PROBE_F)
            res.update({"case": name, "url": a.base + query, "viewport": vk, "scheme": scheme, "page_errors": errs})
            shown = [x["href"] for x in res["lead"] + res["band"] + res["river"]]
            res["shown_not_eligible"] = [h for h in shown if h not in eligible_urls]
            results.append(res)
            ctx.close()
        b.close()
    # independent read of the same public endpoint, to check the page's block data is the source's (no fabricated values)
    try:
        api = json.loads(urllib.request.urlopen("https://mempool.space/api/v1/blocks", timeout=20).read())
        independent = {"read_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%H:%M:%S %Z"), "blocks": [[x["height"], x["timestamp"] * 1000] for x in api]}
    except Exception as e:                                   # recorded, never guessed
        independent = {"error": str(e)[:200]}
    out = {"checked_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z"), "independent_mempool_blocks": independent, "cases": results}
    Path(a.out).write_text(json.dumps(out, indent=1))
    for r in results:
        f = r["f"]
        print(f"{r['case']:34s} {r['viewport']:10s} {r['scheme']:5s} lead={r['leadKind']:8s} markers={f['markers']['count']} strips={sum(s['has'] for s in f['strips'])}/{len(f['strips'])} "
              f"badges={len(f['badges'])} ni={f['ni']['state']}/{len(f['ni']['bars'])} vocab={len(r['vocab'])}+{len(f['internalWords'])} red={len(r['redEls'])} "
              f"notelig={len(r['shown_not_eligible'])} err={len(r['page_errors'])}")


if __name__ == "__main__":
    main()
