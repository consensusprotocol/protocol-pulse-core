#!/usr/bin/env python3
"""
check_brand.py — flag banned colours (blue, cyan, purple; CONSTITUTION.md §4 / §11.7) in built prototypes.

Scans every #rgb / #rrggbb / rgb()/rgba() literal in prototypes/{A,B,C}/index.html (and any path given)
and reports colours whose hue is 170°–300° with saturation ≥ 25 % and lightness 12–92 %
(i.e. a visible cyan, blue, indigo or purple). Greys, reds, oranges, golds and greens pass.
Exit code 1 if any banned colour is found.

Usage:  python3 check_brand.py [files...]
"""
import colorsys
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "prototypes"
HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
RGB = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")


def classify(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    hue = h * 360
    banned = 170 <= hue <= 300 and s >= 0.25 and 0.12 <= l <= 0.92
    return hue, s, l, banned


def scan(path):
    text = Path(path).read_text(errors="replace")
    found = []
    for m in HEX.finditer(text):
        v = m.group(1)
        if len(v) == 3:
            v = "".join(c * 2 for c in v)
        r, g, b = (int(v[i:i + 2], 16) for i in (0, 2, 4))
        hue, s, l, banned = classify(r, g, b)
        if banned:
            line = text.count("\n", 0, m.start()) + 1
            found.append((line, "#" + m.group(1), round(hue), round(s, 2), round(l, 2)))
    for m in RGB.finditer(text):
        r, g, b = (int(x) for x in m.groups())
        hue, s, l, banned = classify(r, g, b)
        if banned:
            line = text.count("\n", 0, m.start()) + 1
            found.append((line, m.group(0) + ")", round(hue), round(s, 2), round(l, 2)))
    return found


def main():
    files = sys.argv[1:] or [str(ROOT / n / "index.html") for n in ("A", "B", "C")]
    bad = 0
    for f in files:
        hits = scan(f)
        total = len(HEX.findall(Path(f).read_text(errors="replace"))) + len(RGB.findall(Path(f).read_text(errors="replace")))
        print(f"{f}: {total} colour literals scanned, {len(hits)} banned")
        for h in hits:
            print("   line %d %s hue=%d sat=%.2f light=%.2f" % h)
        bad += len(hits)
    print("brand check:", "PASS" if not bad else f"FAIL ({bad})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
