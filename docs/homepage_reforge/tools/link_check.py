#!/usr/bin/env python3
"""
link_check.py — dead-link check for a prototype page (AC3): every href must answer HTTP 200, be an in-page anchor whose
target exists, or be marked placeholder on the page. Read-only: GET requests only (no POST, no form submission).

The page is loaded at mobile and desktop width so links that exist only in one layout are collected too.
Usage: python3 link_check.py --url http://127.0.0.1:5078/D/ --out ../evidence/D/links.json
"""
import argparse
import datetime as dt
import json
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

from capture import VIEWPORTS

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0 Safari/537.36"
LINKS_JS = r"""
() => [...document.querySelectorAll('a[href]')].map(a => ({href: a.href, raw: a.getAttribute('href'),
  text: (a.innerText || a.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 50),
  placeholder: !!a.closest('.shelf') || /placeholder/i.test(a.getAttribute('aria-label') || ''),
  anchorOk: a.getAttribute('href').startsWith('#') ? (a.getAttribute('href') === '#' ? false : !!document.getElementById(a.getAttribute('href').slice(1))) : null}))
"""


def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, url
    except Exception as e:
        return f"error: {str(e)[:80]}", url


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    found = {}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for vk in ("mobile", "desktop"):
            v = VIEWPORTS[vk]
            kw = dict(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=1, is_mobile=v["mobile"], has_touch=v["touch"])
            if v["ua"]:
                kw["user_agent"] = v["ua"]
            ctx = b.new_context(**kw)
            pg = ctx.new_page()
            pg.goto(a.url, wait_until="load")
            pg.wait_for_timeout(3500)
            for l in pg.evaluate(LINKS_JS):
                found.setdefault(l["href"], l)
            ctx.close()
        b.close()
    rows = []
    for href, l in sorted(found.items()):
        if l["raw"].startswith("#"):
            ok = bool(l["anchorOk"])
            rows.append({"href": l["raw"], "text": l["text"], "kind": "in-page anchor", "status": "target found" if ok else "target MISSING", "pass": ok})
            continue
        st, final = get(href)
        ok = st == 200
        rows.append({"href": href, "final": final if final != href else None, "text": l["text"], "kind": "placeholder" if l["placeholder"] else "link",
                     "status": st, "pass": ok or l["placeholder"]})
    out = {"url": a.url, "checked_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z"),
           "unique_links": len(rows), "fail": sum(1 for r in rows if not r["pass"]), "links": rows}
    with open(a.out, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"links: {len(rows)} unique, {out['fail']} failing -> {a.out}")
    for r in rows:
        if not r["pass"] or r["kind"] == "placeholder" or r["status"] != 200:
            print(f"   {'PASS' if r['pass'] else 'FAIL'} {r['status']} {r['kind']}: {r['href'][:90]} ({r['text']})")


if __name__ == "__main__":
    main()
