#!/usr/bin/env python3
"""
state_checks.py — DOM assertions for prototype D's checks D-Q1..D-Q8, D-Q12, D-Q13 (08 §10), one fresh browser context
per case. Read-only: loads the localhost preview; localStorage is seeded per case where a case needs a previous visit.
Usage: python3 state_checks.py --base http://127.0.0.1:5078/D/ --out ../evidence/D/state_checks.json
"""
import argparse
import datetime as dt
import json
import re
import time
from pathlib import Path
from zoneinfo import ZoneInfo

from capture import VIEWPORTS

PROBE = r"""
() => {
  const q = s => document.querySelector(s), qa = s => [...document.querySelectorAll(s)];
  const vis = e => !!e && getComputedStyle(e).display !== 'none' && !e.closest('[hidden]') && e.getBoundingClientRect().height > 0;
  const dots = qa('[data-state]').filter(e => e.querySelector(':scope .st-dot') || e.querySelector('.st-dot')).map(e => {
    const d = e.querySelector('.st-dot'), cs = getComputedStyle(d);
    return {id: e.getAttribute('data-state'), st: e.getAttribute('data-st'), bg: cs.backgroundColor, border: cs.borderTopColor + ' ' + cs.borderTopWidth};
  });
  const UNIT = /^[\s\d$,.:%+\-−▲▼~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-−▲▼~]*(sat\/vB|EH\/s|tx|vMB|h|n\/a)?[\s\d$,.:%+\-−▲▼~]*$/;
  const mono = qa('body *').filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && vis(e) && /JetBrains|JBM/.test(getComputedStyle(e).fontFamily))
    .map(e => [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join('').trim()).filter(t => !UNIT.test(t));
  const pub = (() => { const m = q('main').cloneNode(true); m.querySelectorAll('[data-qa-panel]').forEach(x => x.remove()); return m.innerText + ' ' + q('.strip').innerText; })();
  const river = q('[data-river]'), rail = q('.rail'), dev = q('.dev');
  const r = e => e ? (b => ({top: Math.round(b.top), bottom: Math.round(b.bottom)}))(e.getBoundingClientRect()) : null;
  return {
    latest: vis(q('.badge-latest')), play: vis(q('[data-play]')), watchCta: vis(q('[data-watch-cta]')),
    gateChips: qa('.gate').filter(vis).length, qaPanel: vis(q('[data-qa-panel]')), qaGatesTable: !!q('[data-qa-body] table') && /editorial_approval/.test(q('[data-qa-body]').innerText),
    fixtureLabel: vis(q('.pslot .fx')) || qa('.fx').some(vis), unavailableCard: vis(q('.ps__una')), psEyebrow: (q('#ps-h') || {}).textContent || '',
    devTitle: q('[data-dev-title]').textContent, verifiedItems: qa('[data-devs] .dv').length, verifiedFixtureItems: qa('[data-devs] .dv .fx').length,
    unverifiedRows: qa('[data-devs] .rows .it').length, shownHrefs: qa('[data-devs] .rows .it h3 a, [data-river] .it h3 a').map(a => a.getAttribute('href')),
    unverifiedMarkers: qa('[data-devs] .rows .it .uv, [data-river] .it .uv').length,
    dots, details: qa('.srcs--strip [data-detail]').map(e => e.textContent), mono,
    vocab: (pub.match(/editorial approval|telegram|authori[sz]|\bgates?\b/gi) || []),
    sywh: (q('[data-sywh]') || {}).innerText || '',
    order: {devBeforeRiver: !!(dev.compareDocumentPosition(river) & 4), riverBeforeRail: !!(river.compareDocumentPosition(rail) & 4)},
    rects: {strip: r(q('.strip')), h1: r(q('.hero h1')), poster: r(q('[data-ps-poster]')), psCap: r(q('[data-ps-cap]')), devHead: r(q('#dev-h')), firstHeadline: r(q('[data-devs] h3')), tabbar: r(q('.tabbar'))},
    innerHeight: window.innerHeight
  };
}
"""

CASES = [  # (name, query, viewport, previous visit age in minutes or None, wait ms)
    ("default", "", "mobile", None, 4500), ("default", "", "desktop", None, 4500),
    ("pulse=absent", "?pulse=absent", "desktop", None, 3500), ("pulse=approved", "?pulse=approved", "desktop", None, 3500),
    ("pulse=stale", "?pulse=stale", "desktop", None, 3500), ("pulse=old", "?pulse=old", "desktop", None, 3500),
    ("pulse=pending", "?pulse=pending", "desktop", None, 3500), ("pulse=rejected", "?pulse=rejected", "desktop", None, 3500),
    ("pulse=withdrawn", "?pulse=withdrawn", "desktop", None, 3500), ("pulse=invalid", "?pulse=invalid", "desktop", None, 3500),
    ("pulse=old&verify=fixture", "?pulse=old&verify=fixture", "desktop", None, 3500), ("verify=fixture", "?verify=fixture", "desktop", None, 3500),
    ("qa=gates", "?qa=gates", "desktop", None, 3500), ("qa=eligibility", "?qa=eligibility", "desktop", None, 3500),
    ("demo=mixed", "?demo=mixed", "desktop", None, 4500), ("demo=unavailable", "?demo=unavailable", "desktop", None, 3500),
    ("sywh first visit", "", "mobile", None, 7500), ("sywh returning <30 min", "", "mobile", 10, 7500),
    ("sywh returning 2 h (live)", "", "mobile", 120, 7500), ("sywh seeded (?demo=returning)", "?demo=returning", "mobile", None, 7500),
    ("sywh 2 h, metrics forced STALE", "?demo=stale", "mobile", 120, 7500),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    elig = json.loads((Path(__file__).resolve().parent.parent / "prototypes/_data/eligibility.json").read_text())["items"]
    snap = json.loads((Path(__file__).resolve().parent.parent / "prototypes/_data/snapshot.json").read_text())
    eligible_urls = {x["url"] for x in snap["site"]["articles"] if elig.get(str(x["id"]), {}).get("eligible")}
    results = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name, query, vk, prev_min, wait in CASES:
            v = VIEWPORTS[vk]
            kw = dict(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=1, is_mobile=v["mobile"], has_touch=v["touch"],
                      locale="en-US", timezone_id="America/New_York")
            if v["ua"]:
                kw["user_agent"] = v["ua"]
            ctx = b.new_context(**kw)
            if prev_min is not None:
                m = snap["mempool"]  # plausible previous values: the snapshot's own reading
                ctx.add_init_script("try{localStorage.setItem('pp.hp.v2.visit', JSON.stringify({t: Date.now() - %d*60000, height: %d, price: %f}))}catch(e){}"
                                    % (prev_min, m["blocks"][0]["height"], m["prices"]["USD"]))
            pg = ctx.new_page()
            pg.goto(a.base + query, wait_until="load")
            pg.wait_for_timeout(wait)
            res = pg.evaluate(PROBE)
            res.update({"case": name, "url": a.base + query, "viewport": vk})
            res["shown_not_eligible"] = [h for h in res["shownHrefs"] if h not in eligible_urls]
            results.append(res)
            ctx.close()
        b.close()
    out = {"checked_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z"), "cases": results}
    Path(a.out).write_text(json.dumps(out, indent=1))
    for r in results:
        print(f"{r['case']:34s} {r['viewport']:7s} latest={r['latest']!s:5} play={r['play']!s:5} cta={r['watchCta']!s:5} gates={r['gateChips']} qa={r['qaPanel']!s:5} "
              f"una={r['unavailableCard']!s:5} fixture={r['fixtureLabel']!s:5} dev='{r['devTitle']}' v={r['verifiedItems']} u={r['unverifiedRows']} "
              f"vocab={len(r['vocab'])} mono_bad={len(r['mono'])} notelig={len(r['shown_not_eligible'])} sywh={r['sywh'][:60]!r}")


if __name__ == "__main__":
    main()
