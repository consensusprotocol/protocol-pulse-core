#!/usr/bin/env python3
"""
e_sheets.py — compact JPEG contact sheets for prototype E (EVIDENCE_RETENTION.md: <= 1600 px wide, quality 82).
Reads the full-resolution captures (local only) and writes screenshots/contact_jpg/:
  D_vs_E__<mobile|desktop>_<viewport|full>.jpg    D | E dark | E light
  E_viewports__<dark|light>.jpg                   E at the five viewports (first screen)
  E_states__<mobile|desktop>_<dark|light>.jpg     every forced state (first screen), labelled with its query
Usage: python3 e_sheets.py
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

H = Path(__file__).resolve().parent.parent
SH = H / "screenshots"
OUT = SH / "contact_jpg"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BG, FG, SUB = (20, 28, 24), (246, 243, 235), (164, 184, 173)
MAXW, MAXH = 1600, 12000


def label_sheet(title, cols, col_w, max_h=None, note=None):
    """cols: list of (label, PIL image). Each column is scaled to col_w; output capped at MAXW wide."""
    pad, head = 16, 58 + (24 if note else 0)
    scaled = [(l, im.convert("RGB").resize((col_w, max(1, round(im.height * col_w / im.width))), Image.LANCZOS)) for l, im in cols]
    h = max(im.height for _, im in scaled)
    if max_h:
        h = min(h, max_h)
    W = pad + len(scaled) * (col_w + pad)
    sheet = Image.new("RGB", (W, head + h + 30 + pad), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), title, fill=FG, font=ImageFont.truetype(FONT, 20))
    if note:
        d.text((pad, 42), note, fill=SUB, font=ImageFont.truetype(FONT_R, 13))
    for i, (l, im) in enumerate(scaled):
        x = pad + i * (col_w + pad)
        d.text((x, head - 4), l, fill=SUB, font=ImageFont.truetype(FONT, 13))
        sheet.paste(im.crop((0, 0, im.width, min(im.height, h))), (x, head + 16))
    if sheet.width > MAXW:
        sheet = sheet.resize((MAXW, round(sheet.height * MAXW / sheet.width)), Image.LANCZOS)
    if sheet.height > MAXH:
        sheet = sheet.crop((0, 0, sheet.width, MAXH))
    return sheet


def grid_sheet(title, cells, cols, cell_w, note=None):
    pad, lab = 14, 34
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    sc = [[(l, im.convert("RGB").resize((cell_w, max(1, round(im.height * cell_w / im.width))), Image.LANCZOS)) for l, im in r] for r in rows]
    hs = [max(im.height for _, im in r) + lab for r in sc]
    W = pad + cols * (cell_w + pad)
    head = 56 + (22 if note else 0)
    sheet = Image.new("RGB", (W, head + sum(h + pad for h in hs)), BG)
    d = ImageDraw.Draw(sheet)
    d.text((pad, 12), title, fill=FG, font=ImageFont.truetype(FONT, 20))
    if note:
        d.text((pad, 40), note, fill=SUB, font=ImageFont.truetype(FONT_R, 13))
    y = head
    for r, h in zip(sc, hs):
        for i, (l, im) in enumerate(r):
            x = pad + i * (cell_w + pad)
            d.text((x, y), l, fill=SUB, font=ImageFont.truetype(FONT, 12))
            sheet.paste(im, (x, y + lab - 12))
        y += h + pad
    if sheet.width > MAXW:
        sheet = sheet.resize((MAXW, round(sheet.height * MAXW / sheet.width)), Image.LANCZOS)
    return sheet


def save(im, name):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / name
    im.save(p, "JPEG", quality=82, optimize=True)
    print(f"wrote {p.relative_to(H)} {im.size} {p.stat().st_size:,} bytes")
    return p


def main():
    lab = {"D": "D  LIVING NEWSROOM (baseline)", "E_dark": "E  THE FUTURE IS HAPPENING · dark", "E_light": "E · light"}
    for vk in ("mobile", "desktop"):
        for kind in ("viewport", "full"):
            cols = [(lab[n], Image.open(SH / n / f"{vk}_{kind}.png")) for n in ("D", "E_dark", "E_light")]
            w = {"mobile": 500, "desktop": 512}[vk]
            save(label_sheet(f"D | E, {vk}, {'first screen' if kind == 'viewport' else 'full page'}", cols, w,
                             note="D captured 2026-11-24 (commit 268e953ca); E captured 2026-11-25. Live network values differ between runs."), f"D_vs_E__{vk}_{kind}.jpg")
    for t in ("dark", "light"):
        cols = [(f"{v}", Image.open(SH / f"E_{t}" / f"{v}_viewport.png")) for v in ("mobile", "se", "ipad", "desktop", "desktop_xl")]
        hh = 520
        cols = [(l, im.resize((max(1, round(im.width * hh / im.height)), hh), Image.LANCZOS)) for l, im in cols]
        save(grid_sheet(f"E · {t}: first screen at the five viewports", cols, 5, 300), f"E_viewports__{t}.jpg")
    states = sorted(p.parent.name[:-5] for p in (SH / "states").glob("E_*_dark/metrics.json"))
    for vk in ("mobile", "desktop"):
        for t in ("dark", "light"):
            cells = []
            for s in states:
                d = SH / "states" / f"{s}_{t}"
                m = json.loads((d / "metrics.json").read_text())["runs"][vk]
                q = m["url"].split("/E/")[1] or "(default)"
                cells.append((f"{s[2:]}  {q}", Image.open(d / f"{vk}_viewport.png")))
            save(grid_sheet(f"E · forced states · {vk} · {t}", cells, 4 if vk == "mobile" else 3, 360 if vk == "mobile" else 500,
                            note="Each state is labelled on the page with 'QA STATE … (forced)'."), f"E_states__{vk}_{t}.jpg")


if __name__ == "__main__":
    main()
