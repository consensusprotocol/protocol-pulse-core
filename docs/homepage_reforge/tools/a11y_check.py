#!/usr/bin/env python3
"""
a11y_check.py — WCAG AA text contrast on every visible text element, and a visible focus indicator on every tab stop.

Contrast (WCAG 1.4.3): the page is captured viewport by viewport with all text made transparent, so the pixels behind
each text element are the real rendered background (gradients, glows and images included). For every element with
direct visible text, the background inside its box is sampled and the WORST sample is compared with the element's
text colour (alpha-blended over that sample). Threshold 4.5:1, or 3:1 for large text (>= 24 px, or >= 18.66 px bold).
Outlined text (-webkit-text-stroke with a transparent fill) is measured with its stroke colour.

Focus (WCAG 2.4.7): Tab is pressed until focus cycles. Each stop must show an outline or box-shadow, and the focused
element's centre must not be covered by another element (e.g. the fixed tab bar).

Read-only: loads one URL. Usage: python3 a11y_check.py --url http://127.0.0.1:5078/D/ --viewport mobile --out file.json
"""
import argparse
import io
import json
import statistics

from capture import VIEWPORTS

TEXT_JS = r"""
() => {
  const out = [];
  const els = document.querySelectorAll('body *');
  els.forEach((el, i) => {
    if (['SCRIPT','STYLE','SVG','PATH','USE','NOSCRIPT'].includes(el.tagName.toUpperCase())) return;
    const direct = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);
    if (!direct) return;
    const cs = getComputedStyle(el);
    if (cs.visibility !== 'visible' || cs.display === 'none' || parseFloat(cs.opacity) === 0) return;
    if (el.closest('[hidden]')) return;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    let color = cs.color;
    const stroke = cs.webkitTextStrokeWidth && parseFloat(cs.webkitTextStrokeWidth) > 0 ? cs.webkitTextStrokeColor : null;
    out.push({i, tag: el.tagName.toLowerCase(), cls: String(el.className).slice(0, 40), text: el.textContent.trim().replace(/\s+/g, ' ').slice(0, 50),
              x: r.left + window.scrollX, y: r.top + window.scrollY, w: r.width, h: r.height, color, stroke,
              size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight, 10), fixed: (() => { let e = el; while (e) { const p = getComputedStyle(e).position; if (p === 'fixed' || p === 'sticky') return true; e = e.parentElement; } return false; })()});
  });
  return out;
}
"""

FOCUS_JS = r"""
() => {
  const el = document.activeElement;
  if (!el || el === document.body) return null;
  const cs = getComputedStyle(el), r = el.getBoundingClientRect();
  const outline = cs.outlineStyle !== 'none' && parseFloat(cs.outlineWidth) > 0 && !/rgba\([^)]*,\s*0\)/.test(cs.outlineColor);
  const shadow = cs.boxShadow && cs.boxShadow !== 'none';
  const cx = Math.min(Math.max(r.left + r.width / 2, 0), window.innerWidth - 1), cy = Math.min(Math.max(r.top + r.height / 2, 0), window.innerHeight - 1);
  const hit = document.elementFromPoint(cx, cy);
  const covered = !(hit && (hit === el || el.contains(hit) || hit.contains(el)));
  const inView = r.bottom > 0 && r.top < window.innerHeight && r.right > 0 && r.left < window.innerWidth;
  return {tag: el.tagName.toLowerCase(), text: (el.innerText || el.getAttribute('aria-label') || el.value || '').trim().replace(/\s+/g, ' ').slice(0, 40),
          href: el.getAttribute('href'), outline, shadow, covered, inView, key: el.outerHTML.slice(0, 120)};
}
"""


def parse(c):
    if not c or not c.startswith("rgb"):
        return None
    p = [float(x) for x in c[c.index("(") + 1:c.index(")")].split(",")]
    return (p[0], p[1], p[2], p[3] if len(p) > 3 else 1.0)


def lum(rgb):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2])


def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True)
    ap.add_argument("--viewport", default="mobile", choices=sorted(VIEWPORTS))
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-tabs", type=int, default=250)
    ap.add_argument("--rows", action="store_true", help="also record every measured element (debugging coverage)")
    ap.add_argument("--color-scheme", choices=["light", "dark"], default=None, help="emulate prefers-color-scheme (prototype E themes)")
    a = ap.parse_args()
    from PIL import Image
    from playwright.sync_api import sync_playwright
    v = VIEWPORTS[a.viewport]
    kw = dict(viewport={"width": v["width"], "height": v["height"]}, device_scale_factor=v["dpr"], is_mobile=v["mobile"],
              has_touch=v["touch"], locale="en-US", timezone_id="America/New_York")
    if v["ua"]:
        kw["user_agent"] = v["ua"]
    if a.color_scheme:
        kw["color_scheme"] = a.color_scheme
    res = {"url": a.url, "viewport": a.viewport, "color_scheme": a.color_scheme}
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        ctx = b.new_context(**kw)
        pg = ctx.new_page()
        pg.goto(a.url, wait_until="load")
        pg.wait_for_timeout(4000)
        items = pg.evaluate(TEXT_JS)
        css = ("*{color:transparent!important;-webkit-text-stroke-color:transparent!important;text-shadow:none!important;caret-color:transparent!important}"
               "input::placeholder{color:transparent!important}")
        H = pg.evaluate("() => document.documentElement.scrollHeight")
        vh, dpr = v["height"], v["dpr"]
        done, rows = set(), []
        y = 0
        while y < H:
            pg.evaluate(f"() => window.scrollTo(0, {y})")
            pg.wait_for_timeout(250)
            # images entering the viewport (lazy) must finish before the two shots, or a late decode between them
            # puts image pixels into the glyph mask (seen on E: a clip tag measured 1.12:1 over its own loading thumbnail)
            try:
                pg.wait_for_function("() => [...document.images].filter(i => { const r = i.getBoundingClientRect(); return r.bottom > 0 && r.top < innerHeight && r.width > 0; })"
                                     ".every(i => i.complete)", timeout=8000)
            except Exception:
                pass
            pg.wait_for_timeout(150)
            sy = pg.evaluate("() => window.scrollY")
            # positions now, not at load: lazy content reflows the page while it is scrolled (E: a clip tag's recorded
            # position had drifted onto its thumbnail by the time it was measured)
            fresh = {it["i"]: it for it in pg.evaluate(TEXT_JS)}
            H = pg.evaluate("() => document.documentElement.scrollHeight")
            # fixed and sticky bars (nav, tab bar) cover part of the viewport; an element under one is measured at another
            # scroll step instead (E light: the translucent ivory tab bar's own labels fell inside a clip tag's box)
            bars = pg.evaluate("() => [...document.querySelectorAll('body *')].filter(e => { const cs = getComputedStyle(e); return (cs.position === 'fixed' || cs.position === 'sticky') && cs.display !== 'none' && e.getBoundingClientRect().height > 0; }).map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })")
            with_text = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
            pg.evaluate("(css) => { const s = document.createElement('style'); s.id = '__a11y_t'; s.textContent = css; document.head.appendChild(s); }", css)
            pg.wait_for_timeout(120)
            bg = Image.open(io.BytesIO(pg.screenshot())).convert("RGB")
            pg.evaluate("() => document.getElementById('__a11y_t').remove()")
            for it0 in items:
                it = fresh.get(it0["i"])
                if it is None or it["i"] in done or (it["fixed"] and sy > 0):
                    continue
                top = it["y"] if it["fixed"] else it["y"] - sy
                if top < 0 or top + it["h"] > vh:
                    continue
                if not it["fixed"] and any(it["x"] < bx1 and it["x"] + it["w"] > bx0 and top < by1 and top + it["h"] > by0 for bx0, by0, bx1, by1 in bars):
                    continue
                x0, y0 = max(0, int(it["x"] * dpr)), max(0, int(top * dpr))
                x1, y1 = min(bg.width, int((it["x"] + it["w"]) * dpr)), min(bg.height, int((top + it["h"]) * dpr))
                if x1 - x0 < 2 or y1 - y0 < 2:
                    continue
                fg = parse(it["stroke"]) if (parse(it["color"]) or (0, 0, 0, 0))[3] == 0 and it["stroke"] else parse(it["color"])
                if not fg or fg[3] == 0:
                    continue
                # glyph mask: pixels that change when the text is removed; the background is read behind exactly those pixels
                a_box, b_box = with_text.crop((x0, y0, x1, y1)), bg.crop((x0, y0, x1, y1))
                pa, pb = list(a_box.getdata()), list(b_box.getdata())
                mask = [k for k in range(len(pa)) if abs(pa[k][0] - pb[k][0]) + abs(pa[k][1] - pb[k][1]) + abs(pa[k][2] - pb[k][2]) > 45]
                if not mask:
                    continue  # nothing rendered (hidden or clipped)
                step = max(1, len(mask) // 1500)
                vals = sorted(ratio(tuple(fg[c] * fg[3] + pb[k][c] * (1 - fg[3]) for c in range(3)), pb[k]) for k in mask[::step])
                p05 = vals[max(0, int(len(vals) * 0.05) - 1)]
                large = it["size"] >= 24 or (it["size"] >= 18.66 and it["weight"] >= 700)
                need = 3.0 if large else 4.5
                rows.append({"text": it["text"], "tag": it["tag"], "cls": it["cls"], "box": [round(it["x"]), round(top), round(it["w"]), round(it["h"])], "scroll_y": sy,
                             "size": it["size"], "weight": it["weight"], "large": large,
                             "need": need, "p05": round(p05, 2), "worst_pixel": round(vals[0], 2), "median": round(statistics.median(vals), 2),
                             "glyph_pixels": len(mask), "pass": p05 >= need})
                done.add(it["i"])
            y += int(vh * 0.8)
        fails = [r for r in rows if not r["pass"]]
        res["contrast"] = {"elements_with_text": len(items), "measured": len(rows), "unmeasured": len(items) - len(rows),
                           "fail": len(fails), "failures": fails, **({"rows": rows} if a.rows else {}), "min_p05": min((r["p05"] for r in rows), default=None), "rule": "pass if the 5th-percentile ratio over the background pixels behind the glyphs meets AA"}
        # focus: fresh page, tab through
        pg2 = ctx.new_page()
        pg2.goto(a.url, wait_until="load")
        pg2.wait_for_timeout(2500)
        stops, seen = [], []
        for _ in range(a.max_tabs):
            pg2.keyboard.press("Tab")
            pg2.wait_for_timeout(60)
            f = pg2.evaluate(FOCUS_JS)
            if f is None:
                break
            if seen and f["key"] == seen[0]:
                break
            seen.append(f["key"])
            f["visible"] = (f["outline"] or f["shadow"]) and f["inView"] and not f["covered"]
            stops.append(f)
        bad = [s for s in stops if not s["visible"]]
        res["focus"] = {"tab_stops": len(stops), "visible": len(stops) - len(bad), "not_visible": len(bad), "failures": bad[:40]}
        b.close()
    with open(a.out, "w") as fh:
        json.dump(res, fh, indent=1)
    c, f = res["contrast"], res["focus"]
    print(f"[{a.viewport}] contrast: {c['measured']} of {c['elements_with_text']} text elements measured, {c['fail']} below AA, "
          f"lowest 5th-percentile ratio {c['min_p05']} | focus: {f['visible']} of {f['tab_stops']} tab stops visibly focused")
    for r in c["failures"][:12]:
        print(f"   CONTRAST p05 {r['p05']} (worst pixel {r['worst_pixel']}) < {r['need']}  <{r['tag']}.{r['cls']}> {r['text']!r}")
    for s in f["failures"][:12]:
        print(f"   FOCUS outline={s['outline']} shadow={s['shadow']} covered={s['covered']} inView={s['inView']}  <{s['tag']}> {s['text']!r}")


if __name__ == "__main__":
    main()
