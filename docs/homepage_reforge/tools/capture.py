#!/usr/bin/env python3
"""
capture.py — repeatable visual + performance QA for the Protocol Pulse homepage reforge.

Uses the Playwright + Chromium already installed on Ultron (no new dependencies).
For every target URL and every viewport it records:
  * viewport PNG (above the fold, native device pixel ratio)
  * full-page PNG (after a slow scroll that triggers lazy images and scroll-reveal)
  * metrics: DOMContentLoaded, load, FCP, LCP proxy, CLS proxy, request count,
    transferred bytes, failed requests, console errors, uncaught page errors,
    horizontal overflow, small tap targets (touch viewports), screenshot checks
    (dimensions match the viewport x DPR, image is not blank).

Read-only by design: the production page fires analytics beacons (POST
/api/track/pageview, /api/analytics/*). Those requests are answered locally with
an empty 204 so QA visits never write to production analytics. Each blocked
request is listed in metrics.json under "stubbed_requests".

Usage
  python3 capture.py shoot --name current --url https://protocolpulse.io/
  python3 capture.py shoot --name A --url http://127.0.0.1:5078/A/ --viewports mobile,desktop
  python3 capture.py shoot --name A_stale --url 'http://127.0.0.1:5078/A/?demo=stale' --viewports mobile
  python3 capture.py shoot --name current --url https://protocolpulse.io/ --viewports mobile --throttle 4g
  python3 capture.py sheets --sets 'A,B,C' 'current,A,B,C'
  python3 capture.py verify            # re-check every PNG + metrics.json under screenshots/

Outputs go to docs/homepage_reforge/screenshots/<name>/ unless --out is given.
"""
import argparse
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # docs/homepage_reforge
SHOTS = ROOT / "screenshots"
ET = ZoneInfo("America/New_York")

IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
             "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")
IPAD_UA = ("Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
           "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1")

# The five viewports the brief names. "mobile" and "desktop" are the required deliverables.
VIEWPORTS = {
    "mobile":     dict(width=390,  height=844,  dpr=3, mobile=True,  touch=True,  ua=IPHONE_UA, label="iPhone 390x844 @3x"),
    "se":         dict(width=375,  height=667,  dpr=2, mobile=True,  touch=True,  ua=IPHONE_UA, label="iPhone SE 375x667 @2x"),
    "ipad":       dict(width=820,  height=1180, dpr=2, mobile=True,  touch=True,  ua=IPAD_UA,   label="iPad 820x1180 @2x"),
    "desktop":    dict(width=1440, height=900,  dpr=1, mobile=False, touch=False, ua=None,      label="Desktop 1440x900"),
    "desktop_xl": dict(width=1920, height=1080, dpr=1, mobile=False, touch=False, ua=None,      label="Desktop 1920x1080"),
}

# Network/CPU profile for optional throttled runs (Chrome DevTools "Fast 4G"-like).
THROTTLE = {
    "4g": dict(latency=60, down=9_000_000 / 8, up=1_500_000 / 8, cpu=4),
}

# Production analytics endpoints: answered locally with 204, never sent.
ANALYTICS_RE = re.compile(r"/api/(track/pageview|analytics/)")

# Collected before any page script runs: LCP and CLS observers.
PERF_INIT = r"""
(() => {
  window.__ppPerf = {lcp: null, lcpEl: null, cls: 0, shifts: 0};
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        window.__ppPerf.lcp = e.startTime;
        const el = e.element;
        window.__ppPerf.lcpEl = el ? (el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
          (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0,2).join('.') : '')) : (e.url || null);
      }
    }).observe({type: 'largest-contentful-paint', buffered: true});
  } catch (e) {}
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) {
        if (!e.hadRecentInput) { window.__ppPerf.cls += e.value; window.__ppPerf.shifts += 1; }
      }
    }).observe({type: 'layout-shift', buffered: true});
  } catch (e) {}
})();
"""

# Small-tap-target heuristic (touch viewports): visible interactive elements whose
# box is under 44 CSS px in either dimension. Inline text links inside running text
# are excluded (WCAG 2.5.8 inline exception).
TAP_JS = r"""
() => {
  const out = [];
  const els = document.querySelectorAll('a[href], button, input, select, textarea, [role=button], [role=tab], summary');
  for (const el of els) {
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || cs.pointerEvents === 'none') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (el.tagName === 'A' && cs.display === 'inline') continue;
    if (el.type === 'hidden') continue;
    if (r.width < 44 || r.height < 44) {
      out.push({tag: el.tagName.toLowerCase(), text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().slice(0, 40),
                w: Math.round(r.width), h: Math.round(r.height)});
    }
  }
  return out;
}
"""

STATE_JS = r"""
() => {
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const fcp = performance.getEntriesByName('first-contentful-paint')[0];
  const de = document.documentElement;
  const h1s = [...document.querySelectorAll('h1')].map(h => h.innerText.trim().slice(0, 80));
  const heads = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => h.tagName);
  return {
    dcl_ms: nav.domContentLoadedEventEnd != null ? Math.round(nav.domContentLoadedEventEnd - nav.startTime) : null,
    load_ms: nav.loadEventEnd ? Math.round(nav.loadEventEnd - nav.startTime) : null,
    ttfb_ms: nav.responseStart != null ? Math.round(nav.responseStart - nav.startTime) : null,
    html_transfer_bytes: nav.transferSize || null,
    fcp_ms: fcp ? Math.round(fcp.startTime) : null,
    lcp_ms: window.__ppPerf && window.__ppPerf.lcp != null ? Math.round(window.__ppPerf.lcp) : null,
    lcp_element: window.__ppPerf ? window.__ppPerf.lcpEl : null,
    cls: window.__ppPerf ? Math.round(window.__ppPerf.cls * 10000) / 10000 : null,
    layout_shifts: window.__ppPerf ? window.__ppPerf.shifts : null,
    inner_width: window.innerWidth,
    scroll_width: de.scrollWidth,
    doc_height: Math.max(de.scrollHeight, document.body ? document.body.scrollHeight : 0),
    dom_nodes: document.getElementsByTagName('*').length,
    h1: h1s,
    heading_sequence: heads.join(' '),
    title: document.title,
  };
}
"""


def now_et():
    return dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S %Z")


def image_check(path, expect_w=None, expect_h=None):
    """Dimensions + non-blank test (grayscale standard deviation over a sample grid)."""
    from PIL import Image
    with Image.open(path) as im:
        w, h = im.size
        g = im.convert("L")
        step_x = max(1, w // 120)
        step_y = max(1, h // 200)
        px = [g.getpixel((x, y)) for y in range(0, h, step_y) for x in range(0, w, step_x)]
    sd = statistics.pstdev(px) if px else 0.0
    res = {"size": [w, h], "stddev": round(sd, 2), "nonblank": sd > 4.0}
    if expect_w is not None:
        res["size_ok"] = (w == expect_w and (expect_h is None or h == expect_h))
        res["expected"] = [expect_w, expect_h]
    return res


def slow_scroll(page, step_px, pause_ms=180, max_steps=80):
    """Scroll to the bottom in viewport-sized steps so IntersectionObserver reveals
    and lazy images fire, then return to the top."""
    last = -1
    for _ in range(max_steps):
        y = page.evaluate("() => window.scrollY")
        h = page.evaluate("() => document.documentElement.scrollHeight")
        if y + step_px >= h or y == last:
            break
        last = y
        page.evaluate(f"() => window.scrollBy(0, {step_px})")
        page.wait_for_timeout(pause_ms)
    page.evaluate("() => window.scrollTo(0, document.documentElement.scrollHeight)")
    page.wait_for_timeout(600)
    # Give lazy images a fair chance to finish before the full-page capture.
    try:
        page.wait_for_function("() => [...document.images].every(i => i.complete)", timeout=15_000)
    except Exception:
        pass
    page.evaluate("() => window.scrollTo(0, 0)")
    page.wait_for_timeout(700)


WARMUP_HTML = ("data:text/html,<html><head><style>@font-face{font-family:W;src:local('Arial'),local('Liberation Sans')}"
               "body{font-family:W,sans-serif}</style></head><body><p>warm</p><p style='font-family:monospace'>warm</p>"
               "<p style='font-family:serif'>warm</p></body></html>")


def warm_up(browser):
    """Untimed throwaway page: pays the browser's cold-start cost (process spin-up, system font
    enumeration for local() faces) so the FIRST measured viewport is not penalised. Network caches
    are per-context, so measured pages still load every resource cold."""
    ctx = browser.new_context()
    pg = ctx.new_page()
    pg.goto(WARMUP_HTML)
    pg.wait_for_timeout(300)
    ctx.close()


def shoot_one(pw, browser, name, url, vkey, out_dir, settle_ms, throttle=None, color_scheme=None):
    v = VIEWPORTS[vkey]
    ctx_kwargs = dict(viewport={"width": v["width"], "height": v["height"]},
                      device_scale_factor=v["dpr"], is_mobile=v["mobile"], has_touch=v["touch"],
                      locale="en-US", timezone_id="America/New_York")
    if v["ua"]:
        ctx_kwargs["user_agent"] = v["ua"]
    if color_scheme:                      # prototype E: emulate the OS light/dark preference
        ctx_kwargs["color_scheme"] = color_scheme
    context = browser.new_context(**ctx_kwargs)
    stubbed = []

    def _stub(route):
        stubbed.append(route.request.method + " " + route.request.url)
        route.fulfill(status=204, body="")

    context.route(ANALYTICS_RE, _stub)
    context.add_init_script(PERF_INIT)
    page = context.new_page()

    if throttle:
        t = THROTTLE[throttle]
        cdp = context.new_cdp_session(page)
        cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": t["latency"],
                                                      "downloadThroughput": t["down"], "uploadThroughput": t["up"]})
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": t["cpu"]})

    requests, failed, bad_status = [], [], []
    console_errors, console_warnings, page_errors = [], [], []
    page.on("request", lambda r: requests.append(r))
    page.on("requestfailed", lambda r: failed.append({"url": r.url[:200], "failure": (r.failure or "")[:120]}))
    page.on("response", lambda r: bad_status.append({"url": r.url[:200], "status": r.status}) if r.status >= 400 else None)
    page.on("console", lambda m: (console_errors if m.type == "error" else console_warnings if m.type == "warning" else []).append(
        {"text": m.text[:300], "location": (m.location or {}).get("url", "")[:160]}))
    page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    t0 = time.time()
    nav_error = None
    try:
        page.goto(url, wait_until="load", timeout=90_000)
    except Exception as e:  # record, still try to capture whatever rendered
        nav_error = str(e)[:300]
    page.wait_for_timeout(settle_ms)
    state = page.evaluate(STATE_JS)
    taps = page.evaluate(TAP_JS) if v["touch"] else []

    stem = out_dir / f"{vkey}{'_' + throttle if throttle else ''}"
    vp_path = Path(str(stem) + "_viewport.png")
    page.screenshot(path=str(vp_path), full_page=False)

    slow_scroll(page, step_px=int(v["height"] * 0.85))
    post_scroll_sw = page.evaluate("() => document.documentElement.scrollWidth")
    doc_h = page.evaluate("() => Math.max(document.documentElement.scrollHeight, document.body ? document.body.scrollHeight : 0)")
    # Chromium cannot rasterise one surface taller than ~16k device pixels; fall back to CSS scale.
    scale = "device" if doc_h * v["dpr"] <= 16000 else "css"
    fp_path = Path(str(stem) + "_full.png")
    page.screenshot(path=str(fp_path), full_page=True, scale=scale)

    total_bytes, by_type, hosts, per_req = 0, {}, {}, []
    for r in requests:
        try:
            s = r.sizes()
            b = (s.get("responseBodySize") or 0) + (s.get("responseHeadersSize") or 0)
        except Exception:
            b = 0
        total_bytes += max(b, 0)
        by_type[r.resource_type] = by_type.get(r.resource_type, 0) + max(b, 0)
        per_req.append({"url": r.url[:160], "type": r.resource_type, "bytes": max(b, 0)})
        host = re.sub(r"^https?://([^/]+).*$", r"\1", r.url) if r.url.startswith("http") else r.url.split(":")[0]
        hosts[host] = hosts.get(host, 0) + 1

    vp_check = image_check(vp_path, v["width"] * v["dpr"], v["height"] * v["dpr"])
    exp_w = v["width"] * (v["dpr"] if scale == "device" else 1)
    fp_check = image_check(fp_path, exp_w, None)
    rec = {
        "target": name, "url": url, "viewport": vkey, "label": v["label"],
        "width": v["width"], "height": v["height"], "dpr": v["dpr"], "touch": v["touch"],
        "throttle": throttle, "captured_at_et": now_et(), "wall_s": round(time.time() - t0, 1),
        "settle_ms": settle_ms, "nav_error": nav_error,
        **state,
        # Compare with the DEVICE width: in mobile emulation Chromium widens the layout viewport
        # (innerWidth) to fit overflowing content, so scrollWidth - innerWidth would read 0.
        "horizontal_overflow_px": max(0, state["scroll_width"] - v["width"]),
        "layout_viewport_width": state["inner_width"],
        "horizontal_overflow_after_scroll_px": max(0, post_scroll_sw - v["width"]),
        "requests": len(requests), "transfer_bytes": total_bytes,
        "transfer_by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1])),
        "hosts": dict(sorted(hosts.items(), key=lambda kv: -kv[1])),
        "heaviest_requests": sorted(per_req, key=lambda x: -x["bytes"])[:15],
        # every request, heaviest first: lets a dependency (Bootstrap, Font Awesome, ...) be priced from the record
        "all_requests": sorted(per_req, key=lambda x: -x["bytes"]),
        "failed_requests": failed, "http_errors": bad_status,
        "console_errors": console_errors, "console_warnings_count": len(console_warnings),
        "console_warnings_sample": console_warnings[:5],
        "page_errors": page_errors, "stubbed_requests": stubbed,
        "small_tap_targets": len(taps), "small_tap_samples": taps[:12],
        "screens": {"viewport": {"path": vp_path.name, **vp_check},
                    "full": {"path": fp_path.name, "scale": scale, **fp_check}},
    }
    context.close()
    return rec


def cmd_shoot(a):
    from playwright.sync_api import sync_playwright
    out_dir = Path(a.out) if a.out else SHOTS / a.name
    out_dir.mkdir(parents=True, exist_ok=True)
    vkeys = [k.strip() for k in a.viewports.split(",") if k.strip()]
    for k in vkeys:
        if k not in VIEWPORTS:
            sys.exit(f"unknown viewport {k}; choose from {', '.join(VIEWPORTS)}")
    mpath = out_dir / "metrics.json"
    existing = json.loads(mpath.read_text()) if mpath.exists() else {"runs": {}}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        warm_up(browser)
        for k in vkeys:
            rec = shoot_one(pw, browser, a.name, a.url, k, out_dir, a.settle_ms, a.throttle, a.color_scheme)
            rec["color_scheme"] = a.color_scheme
            key = k + ("_" + a.throttle if a.throttle else "")
            existing["runs"][key] = rec
            print(f"[{a.name}:{key}] dcl={rec['dcl_ms']}ms load={rec['load_ms']}ms fcp={rec['fcp_ms']}ms "
                  f"lcp={rec['lcp_ms']}ms cls={rec['cls']} req={rec['requests']} "
                  f"bytes={rec['transfer_bytes']:,} console_errors={len(rec['console_errors'])} "
                  f"page_errors={len(rec['page_errors'])} overflow={rec['horizontal_overflow_px']}px "
                  f"overflow_after_scroll={rec['horizontal_overflow_after_scroll_px']}px taps<44={rec['small_tap_targets']} vp={rec['screens']['viewport']['size']} "
                  f"vp_ok={rec['screens']['viewport'].get('size_ok')} nonblank={rec['screens']['viewport']['nonblank']} "
                  f"full={rec['screens']['full']['size']}({rec['screens']['full']['scale']}) full_ok={rec['screens']['full'].get('size_ok')}")
        browser.close()
    existing["updated_at_et"] = now_et()
    mpath.write_text(json.dumps(existing, indent=2))
    print("metrics ->", mpath)


def _font(size):
    from PIL import ImageFont
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def build_sheet(names, vkey, kind, out_path, col_w):
    """Side-by-side sheet. Every column is scaled to col_w, so each screenshot keeps
    its real device proportions (390:844 stays 390:844)."""
    from PIL import Image, ImageDraw
    cols = []
    for n in names:
        p = SHOTS / n / f"{vkey}_{kind}.png"
        if not p.exists():
            return None
        im = Image.open(p).convert("RGB")
        scale = col_w / im.width
        im = im.resize((col_w, max(1, int(im.height * scale))), Image.LANCZOS)
        cols.append((n, im))
    gutter, head = 24, 64
    max_h = max(im.height for _, im in cols)
    if kind == "full":
        max_h = min(max_h, 14000)
    W = gutter + len(cols) * (col_w + gutter)
    H = head + max_h + gutter
    sheet = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    f = _font(26)
    for i, (n, im) in enumerate(cols):
        x = gutter + i * (col_w + gutter)
        label = {"current": "CURRENT (production)", "A": "A  INTELLIGENCE TERMINAL",
                 "B": "B  CINEMATIC NEWSROOM", "C": "C  SOVEREIGN SUPERAPP", "D": "D  LIVING NEWSROOM",
                 "E_dark": "E  THE FUTURE IS HAPPENING · dark", "E_light": "E  THE FUTURE IS HAPPENING · light"}.get(n, n)
        d.text((x, 18), label, fill=(220, 38, 38) if n != "current" else (200, 200, 200), font=f)
        sheet.paste(im.crop((0, 0, im.width, min(im.height, max_h))), (x, head))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, optimize=True)
    return sheet.size


def cmd_sheets(a):
    col_w = {"mobile": 585, "se": 563, "ipad": 820, "desktop": 960, "desktop_xl": 960}
    for set_str in a.sets:
        names = [s.strip() for s in set_str.split(",") if s.strip()]
        tag = "_".join(names)
        for vkey in [k for k in VIEWPORTS if not a.viewports or k in a.viewports.split(",")]:
            for kind in ("viewport", "full"):
                out = SHOTS / "contact" / f"{vkey}_{kind}__{tag}.png"
                size = build_sheet(names, vkey, kind, out, col_w[vkey] if kind == "viewport" else min(col_w[vkey], 720))
                print(("built " if size else "skip  ") + str(out.relative_to(ROOT)) + (f" {size}" if size else " (missing input)"))


def cmd_verify(a):
    bad = 0
    for mpath in sorted(SHOTS.rglob("metrics.json")):
        data = json.loads(mpath.read_text())
        for key, rec in data["runs"].items():
            for kind in ("viewport", "full"):
                s = rec["screens"][kind]
                p = mpath.parent / s["path"]
                if not p.exists():
                    print(f"MISSING {p}"); bad += 1; continue
                chk = image_check(p, *(s.get("expected") or [None, None]))
                ok = chk["nonblank"] and chk.get("size_ok", True)
                bad += 0 if ok else 1
                print(f"{'OK ' if ok else 'BAD'} {mpath.parent.relative_to(SHOTS)}/{s['path']} {chk['size']} sd={chk['stddev']}"
                      f" console_errors={len(rec['console_errors'])} page_errors={len(rec['page_errors'])}")
    print("verify:", "PASS" if bad == 0 else f"{bad} problem(s)")
    return 0 if bad == 0 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("shoot")
    s.add_argument("--name", required=True)
    s.add_argument("--url", required=True)
    s.add_argument("--viewports", default=",".join(VIEWPORTS))
    s.add_argument("--settle-ms", type=int, default=4000)
    s.add_argument("--throttle", choices=sorted(THROTTLE), default=None)
    s.add_argument("--out", default=None)
    s.add_argument("--color-scheme", choices=["light", "dark"], default=None)
    sh = sub.add_parser("sheets")
    sh.add_argument("--sets", nargs="+", default=["A,B,C", "current,A,B,C"])
    sh.add_argument("--viewports", default=None, help="comma list; default every viewport")
    sub.add_parser("verify")
    a = ap.parse_args()
    if a.cmd == "shoot":
        cmd_shoot(a)
    elif a.cmd == "sheets":
        cmd_sheets(a)
    else:
        sys.exit(cmd_verify(a))


if __name__ == "__main__":
    main()
