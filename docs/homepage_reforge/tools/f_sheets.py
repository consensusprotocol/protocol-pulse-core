#!/usr/bin/env python3
"""
f_sheets.py — compact JPEG contact sheets for prototype F (EVIDENCE_RETENTION.md: <= 1600 px wide, quality 82), built with
e_sheets.py's layout functions. Reads the full-resolution captures (local only) and writes screenshots/contact_jpg/:
  D_E_F__<mobile|desktop>_<viewport|full>.jpg     D | E dark | F dark | F light
  F_viewports__<dark|light>.jpg                   F at the five viewports (first screen)
  F_states__<mobile|desktop>_<dark|light>.jpg     every forced state (first screen), labelled with its query
Usage: python3 f_sheets.py
"""
import json

from PIL import Image

from e_sheets import SH, grid_sheet, label_sheet, save


def main():
    lab = {"D": "D  LIVING NEWSROOM (baseline)", "E_dark": "E  dark", "F_dark": "F  FINAL CONSOLIDATION · dark", "F_light": "F · light"}
    for vk in ("mobile", "desktop"):
        for kind in ("viewport", "full"):
            cols = [(lab[n], Image.open(SH / n / f"{vk}_{kind}.png")) for n in ("D", "E_dark", "F_dark", "F_light")]
            save(label_sheet(f"D | E | F, {vk}, {'first screen' if kind == 'viewport' else 'full page'}", cols, 380 if vk == "mobile" else 384,
                             note="D captured 2026-11-24, E 2026-11-25 morning, F 2026-11-25 evening. Live network values differ between runs."), f"D_E_F__{vk}_{kind}.jpg")
    for t in ("dark", "light"):
        cols = [(f"{v}", Image.open(SH / f"F_{t}" / f"{v}_viewport.png")) for v in ("mobile", "se", "ipad", "desktop", "desktop_xl")]
        hh = 520
        cols = [(l, im.resize((max(1, round(im.width * hh / im.height)), hh), Image.LANCZOS)) for l, im in cols]
        save(grid_sheet(f"F · {t}: first screen at the five viewports", cols, 5, 300), f"F_viewports__{t}.jpg")
    states = sorted(p.parent.name[:-5] for p in (SH / "states").glob("F_*_dark/metrics.json"))
    for vk in ("mobile", "desktop"):
        for t in ("dark", "light"):
            cells = []
            for s in states:
                d = SH / "states" / f"{s}_{t}"
                m = json.loads((d / "metrics.json").read_text())["runs"][vk]
                q = m["url"].split("/F/")[1] or "(default)"
                cells.append((f"{s[2:]}  {q}", Image.open(d / f"{vk}_viewport.png")))
            save(grid_sheet(f"F · forced states · {vk} · {t}", cells, 4 if vk == "mobile" else 3, 360 if vk == "mobile" else 500,
                            note="Each state is labelled on the page with 'QA STATE … (forced)'."), f"F_states__{vk}_{t}.jpg")


if __name__ == "__main__":
    main()
