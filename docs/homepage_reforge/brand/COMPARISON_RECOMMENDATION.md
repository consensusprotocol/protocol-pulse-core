# Heartbeat comparison: original, this kit, GPT V2 (recommendation, 2026-11-25)

**Status: comparison only.** On the owner's decision, nothing was regenerated in either kit and no new master was traced. No production file or account was touched.

**Sheets** (2000 px wide), rendered by `brand/tools/compare_candidates.py` from the files named in them:
- `previews/COMPARE_01_heartbeat_3way.jpg`
- `previews/COMPARE_02_wordmarks.jpg`
- `previews/COMPARE_03_banners.jpg`

The measured proportions are in `brand/COMPARE_metrics.json`.

## Inputs (verified)

| Candidate | Source | Check |
|---|---|---|
| **1 Original** | `static/img/brand/pp_pulse_line_500.png` (the live nav "pulse ribbon", a 500 px raster, never committed), `static/favicon.ico` (16/32/48), and for reference the earlier badge logos `static/images/protocol-pulse-logo-transparent.png` and `static/img/logo_protocol_pulse.png` (a different ECG line with dot terminals). The live site has no inline SVG heartbeat: `base.html` loads the PNG. | read-only |
| **2 This kit** | `brand/master/heartbeat.svg`: the prototypes' path, drawn by eye on 2026-11-24 (`BRAND_GUIDELINES.md` §1) | v1, committed `1d5639b77` |
| **3 GPT V2** | `brand/candidates/gpt_v2/` | copied byte-identical (`diff -r` clean); its own `MANIFEST.sha256` verifies 102 of 102; the source zip's sha256 is 00bce6b8…366be, as stated |

GPT's path is an optical reconstruction of the 500 px ribbon, with a stroke of 20 in a 500-unit space (its README). Its PNG and JPG rasters stay local (`brand/.gitignore`). Its SVG masters, README, tokens, script and manifest are committed.

## Measured proportions

The three centre lines are compared directly. For the raster ribbon this is its skeleton; for the two vectors it is the sampled path. Heights are measured above the flat baseline, as a fraction of the centre-line width.

| | Original ribbon | This kit | GPT V2 |
|---|---|---|---|
| Peak height | 0.413 | 0.341 | 0.432 |
| Trough depth | 0.220 | 0.205 | 0.260 |
| Left hump / right hump | 0.125 / 0.125 | 0.148 / 0.125 | 0.155 / 0.155 |
| Left dip | 0.098 | 0.091 | 0.145 |
| Peak position / trough position (of width) | 0.502 / 0.658 | 0.482 / 0.598 | 0.502 / 0.652 |
| Flat ends, left / right | 0.112 / 0.113 | 0.183 / 0.222 | 0.107 / 0.098 |
| Stroke ÷ width | 0.064 | 0.077 | 0.047 |
| Stroked aspect (w ÷ h) | 1.53 | 1.73 | 1.42 |

GPT's reconstruction keeps the original's rhythm: the peak is centred (0.502 in both), the trough sits at 0.652 against 0.658, the humps are symmetric, and the flat ends are short and even. Its features are a little taller and deeper.

This kit's path is compressed toward the centre. Its peak is 17 % lower than the original's, its flat ends are long and uneven (0.183 against 0.222), and its humps are unequal (0.148 against 0.125). COMPARE_01 panel B shows all three on one baseline.

## Scores (1 = poor, 5 = excellent)

The scores are judgements made from the sheets, with the measurements above where a number applies. The owner's priorities are visual excellence, recognisable continuity and optical balance; mathematical identity with the legacy file is not the goal.

| Criterion | Original | This kit | GPT V2 | Why |
|---|---|---|---|---|
| Waveform proportions and symmetry | 4 | 2 | **5** | **GPT** is symmetric (humps 0.155 / 0.155, peak centred, flat ends 0.107 / 0.098) and keeps the original's rhythm. **This kit** reads as a blip on a long line: asymmetric flat ends and humps, a low peak. |
| Smoothness of curves and terminals | 3 | 3 | **4** | **GPT:** straight, precise rises and falls with rounded peaks; round caps and joins; clean at every size. **This kit:** smooth cubics, but the heavy stroke fills the inner corners of the dips. **Original:** smooth, but raster only, with a glossy tube that pixelates when scaled. |
| Intermediate stroke weight (neither chunky nor thin) | 4 | 2 | **4** | **GPT** (0.047) is restrained and elegant, at the lighter end. Its favicons rightly go heavier at 32 and 48 px. **This kit** (0.077) is chunky at avatar and hero sizes. **Original** (0.064) is medium. |
| Premium corporate appearance | 2 | 3 | **5** | **GPT** looks confident, calm and contemporary, and pairs naturally with a sans wordmark. **Original:** a glossy red 3D ribbon that the owner has rejected as alarming and dated. **This kit:** friendly but heavy, more icon than logo. |
| Favicon legibility at actual size (16 / 32 / 48 px) | 4 | **4** | 3 | **All three** simplify the 16 px icon to one spike, and all read. **This kit's** 32 and 48 px (stroke 4.6) are the punchiest. **GPT's** are lighter, so less emphatic on a light tab. **Original:** legible, but red. |
| Social avatar (circular crop, 400 / 98 / 48 px) | 3 | 3 | **4** | **GPT** is well proportioned in the circle and still reads at 48 px. **This kit** reads but is heavy. **Original:** no avatar exists; the one shown was constructed for comparison. |
| Wordmark compatibility (sans and serif) | 3 | 3 | **5** | **GPT's** restrained mark matches the stroke of the Inter Display wordmark and also sits well with Fraunces. **This kit's** heavy mark suits the bolder serif but competes with the sans (COMPARE_01 F). |
| Dark (Forest Charcoal) and light (Warm Ivory) surfaces | 2 | **4** | **4** | **Both vector marks** work on both surfaces. On ivory, **GPT's** #A95808 is a little browner than this kit's #C17003. **Original:** its red conflicts with the new palette, where red now means errors. |
| **Total (of 40)** | **25** | **24** | **34** | |

## Recommendation

**Adopt GPT V2's waveform as the canonical flat heartbeat.** Retire this kit's eye-drawn path as a master.
- **Brand continuity.** GPT's waveform is the closest to the recognised production ribbon: the centre lines nearly coincide in panel B.
- **Visual quality.** It is the most balanced and premium of the three, and its restrained stroke is the one the owner already prefers.
- **Small sizes.** Keep a heavier treatment for favicons at 32 and 48 px, and the one-spike simplification at 16 px. Both kits already do this. If the owner finds GPT's 32 and 48 px tabs too light, try a modestly heavier stroke there. That is a small-size weight, not a geometry change.

## Pick-list: which asset from which collection

| Asset | Take from | Note |
|---|---|---|
| Canonical waveform (flat master) | **GPT V2** `master/heartbeat-orange.svg` | as above |
| Primary flat logo exports | **GPT V2** `logos/` | |
| Corporate wordmark and lockups (horizontal, stacked, dark, light) | **GPT V2** `master/lockup-*`, `wordmark-*` | The owner prefers the sans. Inter Display is outlined to paths, so no font file ships. |
| Favicon set (ICO, PNG, SVG) | **GPT V2** `web/` | Optional: check the 32 and 48 px weight on light tabs. |
| App icons, PWA, maskable | **GPT V2** `web/icon-*`, `icon-maskable-*`, `site.webmanifest.example.json` | |
| Profile avatars (default, flat) | **GPT V2** `avatars/avatar-flat-*` and the platform avatars | |
| Dimensional signature (secondary) | **GPT V2** `signature/` | Same geometry. This kit's v1 "luminous" heartbeat is superseded. |
| Optional dimensional avatar | **GPT V2** `avatars/OPTIONAL-dimensional-avatar-2048.png` | Optional only; never the default. |
| Banners and Open Graph (dark and ivory) | **GPT V2** `banners/` | Clean gradients. The YouTube copy sits inside the stated safe area (COMPARE_03). |
| Video watermark | **GPT V2** `web/watermark-*` | flat mark |
| Editorial social layout masters (editable SVG with live text) | **this kit** `master/social/*.svg`, regenerated with GPT's mark and sans lockup | GPT ships fixed brand cards. This kit's masters are editable templates. |
| Colour: master tokens | identical in both | |
| Colour: light-surface functional variants | **this kit** (`tokens.json`, `contrast.md`: 79 of 79 pairings pass; used in E, which passes 36 of 36 checks) | GPT's #A95808 passes for text on ivory (4.63) and cards (4.92), but not on the darker inset surface #ECE9E2 (4.24). This kit pairs #C17003 for marks (≥ 3.10) with #995802 for small text (≥ 4.62). Owner choice: keep this pair, or use #A95808 for marks on light. |
| Platform specifications | **this kit** `PLATFORM_SPECS.md` | Quotes and URLs; X, Instagram and TikTok marked UNVERIFIED. GPT's README says it checked X's help page, but our automated reads were refused, so that claim is not re-verified here. |
| Brand guidelines | **this kit** `BRAND_GUIDELINES.md` | Update §1, §2 and §4 for the chosen geometry and wordmark. |
| Export pipeline | **this kit** `tools/export_brand.py`, fed GPT's path and outlined wordmark paths | Byte-deterministic (`--check`). GPT's own script needs Inter Display OTFs, which are not installed, and its README says raster bytes may vary between library versions. |

## What would need regenerating once the owner chooses

1. **Master.**
   - Replace `brand/master/heartbeat.svg` with GPT's path.
   - Rewrite `BRAND_GUIDELINES.md` §1 provenance: GPT's optical reconstruction of the 500 px ribbon.
   - Re-run `export_brand.py`. It rebuilds every v1 export from the new path, refreshes `MANIFEST.sha256`, and `--check` proves the result.
   - Alternatively, adopt GPT's files as delivered and keep its manifest.
2. **Wordmark.**
   - Static use: take GPT's outlined Inter Display paths as they are. New text, such as a banner with other copy, needs Inter Display (OFL) installed, which is an owner decision about a font file, or the installed Plus Jakarta Sans as a fallback.
3. **Prototype E.**
   - Swap the `#i-logo` path and the `#e-lockup` symbol in `prototypes/_src/icons_e.svg`, and the inline favicon in `E.html`.
   - Rebuild, then re-run E's QA (`tools/run_captures_e.sh`, `qa_e_report.py`). Layout, tokens and editorial logic are unaffected; only the nav lockup's width changes.
4. **Social layout masters** (if kept from this kit): regenerate with the new mark and lockup.
5. **Nothing regenerates for A–D,** which stay preserved as built.
