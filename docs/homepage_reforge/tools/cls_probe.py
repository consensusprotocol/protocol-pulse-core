#!/usr/bin/env python3
"""
cls_probe.py — load one URL N times in a capture.py viewport and list every layout shift with its source nodes.

Why: capture.py records one CLS value per run. Prototype A measured CLS 0.0043 at iPad size in the 15:50 ET batch and
0.2838 in the resumed check at 16:29 ET (one shift), so a single sample cannot gate CLS. This probe gives the worst of N
loads and names the elements that moved. Read-only: it only loads the page (localhost preview or any URL).

Usage:  python3 cls_probe.py --url http://127.0.0.1:5078/A/ --viewport ipad --runs 5
"""
import argparse
import datetime as dt
from zoneinfo import ZoneInfo

from capture import VIEWPORTS  # same device emulation as the measured runs

INIT = r"""window.__s=[];new PerformanceObserver(l=>{for(const e of l.getEntries()){if(e.hadRecentInput)continue;
window.__s.push({t:Math.round(e.startTime),v:+e.value.toFixed(4),src:(e.sources||[]).map(s=>{const n=s.node;
const el=n&&(n.nodeType===1?n:n.parentElement);return {n:el?(el.tagName.toLowerCase()+'.'+String(el.className).slice(0,40)):'?',
from_y:Math.round(s.previousRect.y),to_y:Math.round(s.currentRect.y),h:Math.round(s.currentRect.height)}})})}})
.observe({type:'layout-shift',buffered:true});"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--viewport", default="mobile", choices=sorted(VIEWPORTS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--settle-ms", type=int, default=4000)
    ap.add_argument("--color-scheme", choices=["light", "dark"], default=None, help="emulate prefers-color-scheme (prototype E themes)")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    v = VIEWPORTS[a.viewport]
    kw = dict(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=v["dpr"], is_mobile=v["mobile"],
              has_touch=v["touch"], locale="en-US", timezone_id="America/New_York")
    if v["ua"]:
        kw["user_agent"] = v["ua"]
    if a.color_scheme:
        kw["color_scheme"] = a.color_scheme
    print(f"cls_probe {dt.datetime.now(ZoneInfo('America/New_York')):%Y-%m-%d %H:%M:%S %Z} url={a.url} viewport={a.viewport} runs={a.runs}" + (f" color_scheme={a.color_scheme}" if a.color_scheme else ""))
    worst = 0.0
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for i in range(a.runs):
            c = b.new_context(**kw)
            c.add_init_script(INIT)
            pg = c.new_page()
            pg.goto(a.url, wait_until="load")
            pg.wait_for_timeout(a.settle_ms)
            shifts = pg.evaluate("window.__s")
            cls = round(sum(s["v"] for s in shifts), 4)
            worst = max(worst, cls)
            print(f"run {i}: CLS {cls} ({len(shifts)} shift{'s' if len(shifts) != 1 else ''})")
            for s in shifts:
                moved = ", ".join(f"{x['n']} y {x['from_y']}→{x['to_y']}" for x in s["src"][:4])
                print(f"    t={s['t']} ms value={s['v']}: {moved}")
            c.close()
        b.close()
    print(f"worst CLS over {a.runs} loads: {worst}")


if __name__ == "__main__":
    main()
