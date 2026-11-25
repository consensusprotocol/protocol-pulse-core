# Consolidation report: the canonical brand kit (2026-11-25)

**Ruling.** Owner ruling 4, 16:10 ET: consolidate exactly per `FINAL_ASSET_MANIFEST.md` §7, into `brand/canonical/` with its own `MANIFEST.sha256`. The v1 and `gpt_v2` files are kept byte-identical as prior versions.

**Built by.** `brand/tools/consolidate.py`; the record is in `brand/canonical/kit.json`. Report written 2026-11-25 16:36 EST from that record, with the check lines below run in the same command.

**Scope.** Nothing was uploaded, published or deployed, and no production, Pulse Check or E file changed.

## Inputs (pinned by sha256)

| Source | Path | sha256 |
|---|---|---|
| gpt_v2_master | `candidates/gpt_v2/master/heartbeat-orange.svg` | `091021b30cadc1653ac282f933aa1a5ef1e01ea15a6252e8013cb5d81dc23cc6` |
| gpt_v2_script | `candidates/gpt_v2/export_brand.py` | `f8b692e5e86b825c0ea23ee98ccce13a1507f9e4f847f67d106ea1a90d8cb550` |
| space_grotesk | `fonts/space-grotesk/SpaceGrotesk[wght].ttf` | `acad6de1fc93436f5c0f1f4137751ef04f1aea3063e7036535970ffcfbd79f72` |
| inter | `fonts/inter/Inter-latin-gstatic-v20.woff2` | `c940764593d0fe5d596be327ca7558855e018039fb78509aa21921fd3644c3e4` |
| tokens | `tokens.json` | `4833e868cd7b8c23d4d5c54826aaa8a24bc427722769e4ecb900bc6a914af8cb` |

**Geometry.** GPT V2's path verbatim, with stroke 20 in viewBox `22 88 456 332`. The favicons follow GPT's own script, parsed rather than typed:
- 16 px: the compact form, stroke 0.095 × size (1.52 px);
- 32 and 48 px: stroke 29;
- larger: the canonical 20.

**The only changes from GPT V2 as delivered:** light-surface orange #A95808 -> #C17003 (decision 5); ivory banners: 16 % radial tint removed (ruling 1).

## Outputs: 115 files (7.3 MB) plus `MANIFEST.sha256`

| Folder | Files |
|---|---|
| `(root)/` | 3 |
| `avatars/` | 12 |
| `banners/` | 20 |
| `fonts/` | 2 |
| `logos/` | 16 |
| `master/` | 18 |
| `platform/` | 5 |
| `previews/` | 4 |
| `signature/` | 5 |
| `social/` | 8 |
| `web/` | 22 |

**Storage.** This follows the v1 convention: large rasters stay local.
- **Committed:** SVG masters, `kit.json`, `MANIFEST.sha256`, tokens, contrast, the web font and its OFL, `favicon.ico`, `site.webmanifest`, the social SVG masters and the preview sheets.
- **Local only:** the PNG rasters (`brand/.gitignore`: `canonical/**/*.png`). They re-render byte for byte from `consolidate.py`.
- **The dimensional signature** is the exception: it is a byte copy of GPT's local raster.

Every file's sha256 is in `canonical/MANIFEST.sha256`.

## Determinism (run twice, as ruled) and prior versions

| Check | Result |
|---|---|
| `consolidate.py --check`, run 1 | 115 files rendered, 115 in the manifest, 0 differ |
| `consolidate.py --check`, run 2 | 115 files rendered, 115 in the manifest, 0 differ |
| v1 kit (`export_brand.py --check`) | 93 files rendered, 93 in the manifest, 0 differ: unchanged |
| GPT V2 candidate (`candidates/gpt_v2/MANIFEST.sha256`) | 102 of 102 verify: unchanged |

## Fidelity to GPT V2 (step G9)

**Unchanged assets** (53) are compared pixel for pixel with GPT's own rasters:
- pixel size identical in every case;
- shape (ink) IoU at least **0.9928**;
- at most **0.29 %** of pixels differ by more than 8 levels;
- 2 are pixel-identical. The rest differ only in anti-aliasing at the stroke edges; the median mean difference is 0.0002 levels, from the renderer version.

**Changed by ruling** (10): the light-surface recolour and the three ivory banners without the tint.

| File | Mean difference (levels) | Pixels differing > 8 |
|---|---|---|
| `banners/open-graph-ivory-1200x630.png` | 3.1169 | 39.78 % |
| `banners/x-header-ivory-1500x500.png` | 3.0999 | 39.47 % |
| `banners/youtube-banner-ivory-2560x1440.png` | 3.1102 | 40.07 % |
| `logos/heartbeat-light-surface-1024.png` | 2.1117 | 15.92 % |
| `logos/heartbeat-light-surface-2048.png` | 2.0868 | 15.74 % |
| `logos/heartbeat-light-surface-4096.png` | 2.0739 | 15.65 % |
| `logos/heartbeat-light-surface-512.png` | 2.1607 | 16.27 % |
| `master/lockup-horizontal-light-surface.png` | 0.7693 | 5.80 % |
| `master/lockup-stacked-light-surface.png` | 0.5374 | 4.05 % |
| `master/wordmark-light-surface.png` | 0.8982 | 6.77 % |

**SVG change proof.** 16 of 16 lockup, wordmark and banner SVGs equal GPT V2's text with exactly the documented changes applied, and nothing else.

## Contrast on the actual surfaces (step G10; ruling 1 re-measured, not assumed)

**Banners.** Each banner's orange elements were measured against the pixels actually behind them (cairosvg render, every fully covered pixel):

| Banner | Colour | Minimum | Median | Tint | 3:1 |
|---|---|---|---|---|---|
| facebook-cover-1920x1080.svg | `#F7931A` | 4.86:1 | 5.22:1 | 16 % | pass |
| linkedin-company-cover-1512x256.svg | `#F7931A` | 4.53:1 | 4.98:1 | 16 % | pass |
| nostr-banner-1500x500.svg | `#F7931A` | 4.84:1 | 5.27:1 | 16 % | pass |
| open-graph-1200x630.svg | `#F7931A` | 4.78:1 | 5.17:1 | 16 % | pass |
| open-graph-ivory-1200x630.svg | `#C17003` | 3.14:1 | 3.17:1 | none | pass |
| universal-header-3000x1000.svg | `#F7931A` | 4.84:1 | 5.27:1 | 16 % | pass |
| x-header-1500x500.svg | `#F7931A` | 4.84:1 | 5.27:1 | 16 % | pass |
| x-header-ivory-1500x500.svg | `#C17003` | 3.14:1 | 3.17:1 | none | pass |
| youtube-banner-2560x1440.svg | `#F7931A` | 5.06:1 | 5.37:1 | 16 % | pass |
| youtube-banner-ivory-2560x1440.svg | `#C17003` | 3.17:1 | 3.18:1 | none | pass |

**Site surfaces** (E's tokens, unchanged): 22 of 22 pairings in use pass. `#F7931A` is never a mark or text on a light surface.

**Rule elements.** No line elements or thin rectangles appear in any canonical banner: 0 found.

## Web font (for prototype F)

`canonical/fonts/space-grotesk-600-latin.woff2`: 12,700 bytes.
- Contents: static 600, Latin subset, unhinted, ss02/ss03 kept.
- Repeatable byte for byte.
- `OFL-SpaceGrotesk.txt` sits beside it.

## Previews (regenerated)

`canonical/previews/`:
- `C01_identity.jpg`
- `C02_favicons_icons.jpg`
- `C03_banners.jpg`
- `C04_social_masters.jpg`

## Deviations from §7, and open items

1. **Output folder.** Step G1 wrote the master to `brand/canonical/master/heartbeat.svg`, not `brand/master/` (ruling 4: the v1 master stays as the prior version).
2. **Nostr banner.** The 4:3 banner at the NIP-24 size (1024 × 768; `PLATFORM_SPECS.md`, PARTIAL) is **not generated**: GPT V2 has no 4:3 layout, and composing one would be new design. GPT V2's 1500 × 500 Nostr banner is in `canonical/banners/`. Owner decision.
3. **Platform sizes added.** The other `PLATFORM_SPECS.md` sizes GPT V2 lacks were added with GPT's square composition (`canonical/platform/`):
   - avatars X 1024, YouTube 1024, Facebook 320 and Telegram 1280;
   - a square 512 YouTube watermark.
4. **Social samples.** Kickers, standfirsts and footers are outlined in Inter, from the exact Latin file Google Fonts serves the site (`fonts/inter/`, OFL, pinned). Headlines use Space Grotesk 600 with ss02 + ss03 and the approved tracking. The editable masters keep live text.
5. **Watermark.** GPT V2's flat watermarks replace v1's haloed watermark, which is superseded.
