#!/usr/bin/env python3
"""
qa_tables.py — build the Markdown result tables for 04_CONCEPTS.md and 06_VISUAL_QA.md from screenshots/**/metrics.json.
Every number in those tables comes from a recorded run; nothing is typed by hand.

Usage:  python3 qa_tables.py perf      # table for 04 (A/B/C vs current)
        python3 qa_tables.py qa        # pass/fail matrix + states for 06
        python3 qa_tables.py sheets    # list of contact sheets for 06
"""
import json
import sys
from pathlib import Path

SHOTS = Path(__file__).resolve().parent.parent / "screenshots"
ORDER = ["mobile", "se", "ipad", "desktop", "desktop_xl", "mobile_4g"]
NAMES = {"current": "Production (current)", "A": "A · Terminal", "B": "B · Newsroom", "C": "C · Superapp"}


def runs(name):
    p = SHOTS / name / "metrics.json"
    return json.loads(p.read_text())["runs"] if p.exists() else {}


def perf():
    out = ["| Target | Viewport | Requests | Transferred | FCP | LCP proxy | CLS proxy | Console errors | Page errors | Overflow (settle / after scroll) | Taps < 44 px |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in ["current", "A", "B", "C"]:
        r = runs(n)
        for v in ORDER:
            if v not in r:
                continue
            x = r[v]
            out.append(f"| {NAMES[n]} | {v} | {x['requests']} | {x['transfer_bytes']/1e3:,.0f} KB | {x['fcp_ms']} ms | {x['lcp_ms']} ms | {x['cls']} | "
                       f"{len(x['console_errors'])} | {len(x['page_errors'])} | {x.get('horizontal_overflow_px', '?')} / {x.get('horizontal_overflow_after_scroll_px', '?')} px | "
                       f"{x['small_tap_targets'] if x['touch'] else 'n/a'} |")
    stamps = sorted(x["captured_at_et"] for n in ["current", "A", "B", "C"] for x in runs(n).values())
    out.append("")
    out.append(f"Runs captured {stamps[0]} – {stamps[-1]} by `tools/run_captures.sh` (one run per row; lab numbers, ±1 s for timings).")
    return "\n".join(out)


def crit(x):
    """Return list of (criterion, ok, detail)."""
    res = [("Q1 console", len(x["console_errors"]) == 0, len(x["console_errors"])),
           ("Q2 page err", len(x["page_errors"]) == 0, len(x["page_errors"])),
           ("Q3 http", len(x["http_errors"]) == 0, len(x["http_errors"])),
           ("Q4 overflow", (x.get("horizontal_overflow_px") or 0) == 0 and (x.get("horizontal_overflow_after_scroll_px") or 0) == 0,
            f"{x.get('horizontal_overflow_px')}/{x.get('horizontal_overflow_after_scroll_px')}"),
           ("Q5 taps", (not x["touch"]) or x["small_tap_targets"] == 0, x["small_tap_targets"] if x["touch"] else "n/a"),
           ("Q6 shots", x["screens"]["viewport"]["nonblank"] and x["screens"]["viewport"].get("size_ok", True)
            and x["screens"]["full"]["nonblank"] and x["screens"]["full"].get("size_ok", True), "ok"),
           ("Q8 CLS", (x["cls"] or 0) < 0.1, x["cls"])]
    if x["viewport"] in ("mobile", "se") and not x["throttle"]:
        res.append(("Q7 FCP", (x["fcp_ms"] or 99999) <= 1000, f"{x['fcp_ms']} ms"))
    return res


def qa():
    out = ["| Target | Viewport | Q1 console | Q2 page errors | Q3 HTTP 4xx/5xx | Q4 overflow | Q5 taps<44 | Q6 screenshots | Q7 FCP ≤ 1 s (phones) | Q8 CLS < 0.1 | Result |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n in ["current", "A", "B", "C"]:
        for v, x in runs(n).items():
            c = {k: (ok, d) for k, ok, d in crit(x)}
            cell = lambda k: ("—" if k not in c else (("✅ " if c[k][0] else "❌ ") + str(c[k][1])))
            allok = all(ok for ok, _ in c.values())
            out.append(f"| {NAMES[n]} | {v} | {cell('Q1 console')} | {cell('Q2 page err')} | {cell('Q3 http')} | {cell('Q4 overflow')} | {cell('Q5 taps')} | "
                       f"{cell('Q6 shots')} | {cell('Q7 FCP')} | {cell('Q8 CLS')} | {'PASS' if allok else 'FAIL'} |")
    out += ["", "**Q9 budget (prototypes, mobile 390):** " + "; ".join(
        f"{n}: {runs(n)['mobile']['requests']} requests, {runs(n)['mobile']['transfer_bytes']/1e3:,.0f} KB "
        f"({'✅' if runs(n)['mobile']['requests'] <= 25 and runs(n)['mobile']['transfer_bytes'] <= 500_000 else '❌'})"
        for n in ["A", "B", "C"]) + "."]
    out += ["", "**Forced states (Q12)** (`screenshots/states/`):", "",
            "| State capture | Viewport | Console errors | Overflow | Taps < 44 | Live / stale / unavailable shown |", "|---|---|---|---|---|---|"]
    for d in sorted((SHOTS / "states").glob("*/metrics.json")):
        for v, x in json.loads(d.read_text())["runs"].items():
            out.append(f"| `{d.parent.name}` | {v} | {len(x['console_errors'])} | {x.get('horizontal_overflow_px')}/{x.get('horizontal_overflow_after_scroll_px')} px | "
                       f"{x['small_tap_targets'] if x['touch'] else 'n/a'} | see `{d.parent.name}/{x['screens']['viewport']['path']}` |")
    return "\n".join(out)


def sheets():
    files = sorted((SHOTS / "contact").glob("*.png"))
    out = ["| Sheet | Size (px) |", "|---|---|"]
    from PIL import Image
    for f in files:
        with Image.open(f) as im:
            out.append(f"| `screenshots/contact/{f.name}` | {im.width} × {im.height} |")
    return "\n".join(out)


if __name__ == "__main__":
    print({"perf": perf, "qa": qa, "sheets": sheets}[sys.argv[1]]())
