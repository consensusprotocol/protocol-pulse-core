#!/usr/bin/env python3
"""
state_checks_e.py — DOM assertions for prototype E: D's checks D-Q1..D-Q13 re-run on E, plus E's own checks
(prominence screen P1, first-screen content, locked copy, theme tokens against brand/tokens.json, no red in default
states). One fresh browser context per case; colour scheme emulated per case. Read-only: loads the localhost preview.
Usage: python3 state_checks_e.py --base http://127.0.0.1:5078/E/ --out ../evidence/E/state_checks.json
"""
import argparse
import datetime as dt
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from capture import VIEWPORTS

ROOT = Path(__file__).resolve().parent.parent
TOKEN_VARS = ["bg", "surface", "surface-2", "line", "line-strong", "text", "text-2", "text-3", "accent", "mark", "wm-text", "wm-accent",
              "live", "caution", "negative", "button", "button-hover", "on-accent", "focus", "data-line"]

PROBE = r"""
(tokenVars) => {
  const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
  const vis = e => !!e && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden' && !e.closest('[hidden]') && e.getBoundingClientRect().height > 0;
  const r = e => e ? (b => ({top: Math.round(b.top), bottom: Math.round(b.bottom), height: Math.round(b.height)}))(e.getBoundingClientRect()) : null;
  const dots = qa('[data-state]').filter(e => e.querySelector('.st-dot')).map(e => {
    const d = e.querySelector('.st-dot'), cs = getComputedStyle(d);
    return {id: e.getAttribute('data-state'), st: e.getAttribute('data-st'), bg: cs.backgroundColor, border: cs.borderTopColor + ' ' + cs.borderTopWidth, visible: vis(d)};
  });
  const UNIT = /^[\s\d$,.:%+\-−▲▼~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-−▲▼~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-−▲▼~]*$/;
  const mono = qa('body *').filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && vis(e) && /JetBrains|JBM/.test(getComputedStyle(e).fontFamily))
    .map(e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()).filter(t => !UNIT.test(t));
  const pub = (() => { const m = q('main').cloneNode(true); m.querySelectorAll('[data-qa-panel]').forEach(x => x.remove()); return m.innerText + ' ' + q('.strip').innerText; })();
  const arts = sel => qa(sel).map(a => ({href: a.getAttribute('href'), title: (a.textContent || '').trim(),   /* textContent: collapsed rows render no innerText */ top: Math.round(a.getBoundingClientRect().top), vis: vis(a),
    unverified: !!a.closest('article') && !!a.closest('article').querySelector('.uv'), verified: !!a.closest('article') && !!a.closest('article').querySelector('.vb'),
    collapsed: !!a.closest('details:not([open])')}));
  const lead = arts('[data-lead] article h3 a'), band = arts('[data-devs] .it h3 a'), river = arts('[data-river] .it h3 a');
  const allArticleTitles = qa('main article h3, main .dv h3').filter(vis).map(h => ({title: h.innerText.trim(), top: Math.round(h.getBoundingClientRect().top)}));
  const pcc = q('[data-pcc] .pcc');
  const red = ['rgb(217, 74, 69)', 'rgb(248, 102, 94)', 'rgb(192, 49, 48)'];
  const redEls = qa('body *').filter(vis).filter(e => { const cs = getComputedStyle(e); return [cs.color, cs.backgroundColor, cs.borderTopColor, cs.fill, cs.stroke].some(c => red.includes(c)) &&
    (e.innerText || '').trim() !== '' ; }).map(e => e.tagName + '.' + (e.className && e.className.baseVal === undefined ? e.className : '')).slice(0, 10);
  const root = getComputedStyle(document.documentElement);
  const tokens = Object.fromEntries(tokenVars.map(k => [k, root.getPropertyValue('--' + k).trim()]));
  const nav = sel => qa(sel).map(a => a.getAttribute('href'));
  const river_el = q('[data-river]'), rail = q('.rail'), dev = q('.dev');
  return {
    theme: document.documentElement.getAttribute('data-theme'), innerHeight: window.innerHeight,
    h1: (q('h1') || {}).innerText || '', tagline: (q('.tagline') || {}).innerText || '', taglineVisible: vis(q('.tagline')),
    leadKind: q('[data-lead]').getAttribute('data-lead-kind'), lead, band, river, firstScreen: allArticleTitles.filter(a => a.top < window.innerHeight),
    latest: vis(q('.badge-latest')), play: qa('[data-play]').some(vis), playInHero: !!q('[data-lead] [data-play]') && vis(q('[data-lead] [data-play]')),
    watchCta: vis(q('[data-watch-cta]')), gateChips: qa('.gate').filter(vis).length, qaPanel: vis(q('[data-qa-panel]')),
    qaGatesTable: !!q('[data-qa-body] table') && /editorial_approval/.test(q('[data-qa-body]').innerText),
    qaEligTable: !!q('[data-qa-body] table') && /P1 prominence/.test(q('[data-qa-body]').innerText),
    fixtureLabel: qa('.fx').some(vis), pccText: pcc ? pcc.innerText : '', pccRect: r(pcc), unavailableLine: !!pcc && /Our next Pulse Check is not yet available\./.test(pcc.innerText) && vis(pcc),
    devTitle: q('[data-dev-title]').textContent, verifiedBand: qa('[data-devs] .dv').length, verifiedBandFixture: qa('[data-devs] .dv .fx').length,
    dots, details: qa('.srcs--strip [data-detail]').map(e => e.textContent), mono,
    vocab: (pub.match(/editorial approval|telegram|authori[sz]|\bgates?\b/gi) || []),
    sywh: (q('[data-sywh]') || {}).innerText || '',
    order: {devBeforeRiver: !!(dev.compareDocumentPosition(river_el) & 4), riverBeforeRail: !!(river_el.compareDocumentPosition(rail) & 4)},
    rects: {strip: r(q('.strip')), h1: r(q('.hero h1')), tagline: r(q('.tagline')), leadHead: r(q('[data-lead] h3') || q('[data-lead] .poster') || q('[data-lead] .alt')),
            leadBox: r(q('[data-lead]')), poster: r(q('[data-lead] .poster')), bandHead: r(q('#latest-h')), firstBandHeadline: r(q('[data-devs] h3')), tabbar: r(q('.tabbar'))},
    redEls, tokens,
    nav: {top: nav('.topnav a[href^="https"], .sheet a[href^="https"]'), bottom: nav('.foot a[href^="https"], .tabbar a[href^="https"]')},
    books: nav('[data-books] a'),
  };
}
"""

#        name                         query                     viewport      scheme   previous visit (min)  wait ms
CASES = [("default", "", "mobile", "dark", None, 4500), ("default", "", "mobile", "light", None, 4500),
         ("default", "", "desktop", "dark", None, 4500), ("default", "", "desktop", "light", None, 4500),
         ("default", "", "se", "dark", None, 4500), ("default", "", "desktop_xl", "light", None, 4500), ("default", "", "ipad", "dark", None, 4500),
         ("pulse=absent", "?pulse=absent", "desktop", "dark", None, 3500), ("pulse=approved", "?pulse=approved", "desktop", "dark", None, 3500),
         ("pulse=approved", "?pulse=approved", "mobile", "light", None, 3500), ("pulse=stale", "?pulse=stale", "desktop", "dark", None, 3500),
         ("pulse=old", "?pulse=old", "desktop", "dark", None, 3500), ("pulse=pending", "?pulse=pending", "desktop", "dark", None, 3500),
         ("pulse=rejected", "?pulse=rejected", "desktop", "dark", None, 3500), ("pulse=withdrawn", "?pulse=withdrawn", "desktop", "dark", None, 3500),
         ("pulse=invalid", "?pulse=invalid", "desktop", "dark", None, 3500), ("pulse=old&verify=fixture", "?pulse=old&verify=fixture", "desktop", "dark", None, 3500),
         ("verify=fixture", "?verify=fixture", "desktop", "light", None, 3500), ("qa=gates", "?qa=gates", "desktop", "dark", None, 3500),
         ("qa=eligibility", "?qa=eligibility", "desktop", "light", None, 3500), ("lead=none", "?lead=none", "mobile", "dark", None, 4500),
         ("lead=none", "?lead=none", "desktop", "light", None, 4500), ("demo=mixed", "?demo=mixed", "desktop", "dark", None, 4500),
         ("demo=mixed", "?demo=mixed", "mobile", "light", None, 4500), ("demo=unavailable", "?demo=unavailable", "desktop", "light", None, 3500),
         ("demo=stale", "?demo=stale", "mobile", "dark", None, 3500),
         ("sywh first visit", "", "mobile", "dark", None, 7500), ("sywh returning <30 min", "", "mobile", "dark", 10, 7500),
         ("sywh returning 2 h (live)", "", "mobile", "light", 120, 7500), ("sywh seeded (?demo=returning)", "?demo=returning", "mobile", "dark", None, 7500),
         ("sywh 2 h, metrics forced STALE", "?demo=stale", "mobile", "dark", 120, 7500)]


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
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
            pg.goto(a.base + query, wait_until="load")
            pg.wait_for_timeout(wait)
            res = pg.evaluate(PROBE, TOKEN_VARS)
            res.update({"case": name, "url": a.base + query, "viewport": vk, "scheme": scheme, "page_errors": errs})
            shown = [x["href"] for x in res["lead"] + res["band"] + res["river"]]
            res["shown_not_eligible"] = [h for h in shown if h not in eligible_urls]
            results.append(res)
            ctx.close()
        b.close()
    out = {"checked_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z"), "cases": results}
    Path(a.out).write_text(json.dumps(out, indent=1))
    for r in results:
        print(f"{r['case']:30s} {r['viewport']:10s} {r['scheme']:5s} lead={r['leadKind']:8s} latest={r['latest']!s:5} play={r['play']!s:5} hero={r['playInHero']!s:5} "
              f"cta={r['watchCta']!s:5} chips={r['gateChips']} una={r['unavailableLine']!s:5} band={len(r['band'])} river={len(r['river'])} "
              f"first={len(r['firstScreen'])} vocab={len(r['vocab'])} mono_bad={len(r['mono'])} red={len(r['redEls'])} notelig={len(r['shown_not_eligible'])} "
              f"err={len(r['page_errors'])} sywh={r['sywh'][:50]!r}")


if __name__ == "__main__":
    main()
