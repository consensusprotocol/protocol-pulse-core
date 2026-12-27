# Final asset manifest and consolidation plan (proposed, 2026-11-25)

**Status: AUTHORISED (owner, 16:10 ET).** The consolidation below is approved exactly as planned in §7. It is written to `brand/canonical/` with its own `MANIFEST.sha256`. The execution and its measurements are in `brand/CONSOLIDATION_REPORT.md`.
- **Prior versions are kept byte-identical.** GPT V2's files stay in `brand/candidates/gpt_v2/`: its own manifest verifies 102 of 102 files. This kit's v1 files stay in `brand/master/` and `brand/export/`. Prototype E and all of its QA evidence are untouched.
- **Where the numbers come from.** Every measurement below was produced by the read-only `brand/tools/identity_checks.py` (output in `brand/IDENTITY_CHECKS.json`). The typography numbers come from `brand/TYPE_metrics.json`.

## 0. Owner rulings (2026-11-25, 16:10 ET), recorded before acting

| # | Ruling | Applied in |
|---|---|---|
| 1 | **Ivory banners.** Remove the faint orange tint from the three ivory banners and keep the clean, premium composition. Re-measure the actual contrast on the result: `#C17003` must pass. | §5.2; steps G5 and G10; `CONSOLIDATION_REPORT.md` |
| 2 | **Lower-third provenance.** A GPT creative session (owner), 2026-11-25 12:58 ET, verified by hash: the operator confirmed that the owner's re-attached files match `ab55d9a1…3099cc` and `61cf4e2c…1c7b3`. They remain creative references, not production-approved overlays. | §3.5; `motion/lower_thirds/METADATA.md`; `motion/REGISTRY.json` |
| 3 | **Outro provenance.** Animated with Hailuo/MiniMax from the owner's GPT creative reference. The original master is preserved unchanged. | §3.5; `motion/outro/METADATA.md`; `motion/REGISTRY.json` |
| 4 | **Consolidation approved** exactly per §7: GPT V2 geometry and the locked lockup, with this kit's templates and tooling. It goes to `brand/canonical/` (not over `brand/master/`), with its own `MANIFEST.sha256`; the v1 and `gpt_v2` files stay byte-identical as prior versions. The determinism check runs twice and the preview sheets are regenerated. | §7; `CONSOLIDATION_REPORT.md` |
| 5 | **Bounded implementation approved:** `prototypes/F/`, derived from E, with E and its evidence untouched. | `13_F_QA.md`; `REPORT.md` |
| 6–9 | F QA, integration prerequisites and lower-third implementation notes (documents only), `REPORT.md`. No production change, push, deployment or Pulse Check change. | `13_F_QA.md`; `14_INTEGRATION_PREREQUISITES.md`; `motion/lower_thirds/IMPLEMENTATION_NOTES.md` |

### 0.1 Motion identity asset #2 (owner, 17:47 ET; amended by the owner and GPT, 17:49 ET)

| # | Ruling | Applied in |
|---|---|---|
| A | **16:9 outro intake.** Preserve the horizontal master byte for byte, record it via ffprobe and ebur128, and measure its consistency with the vertical. Then write the production normalisation spec without modifying either master. | §3.5; `motion/outro/METADATA.md`; `MOTION_INTAKE.md` |
| B | **Both outro masters preserved unchanged.** | §3.5 (sha256 re-checked) |
| C | **Sole tagline.** "The future is happening." is the preferred sole tagline for future cinematic outro derivatives. | decision 13; `BRAND_GUIDELINES.md` §14 |
| D | **Named motion-identity exceptions:** the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment. They are not replaced with website typography, and earlier wording that read as a correction is amended. | decision 13; `BRAND_GUIDELINES.md` §3, §7, §12, §14; `motion/outro/METADATA.md`; `12_INTEGRATION_PROPOSAL.md` §3 |
| E | **Migration spec additions:** a full-duration cinematic version, and an evaluation of a tighter ~2-second derivative for short-form retention. Spec only: no regeneration, normalisation or pipeline integration now. | `motion/outro/METADATA.md`, "Production normalisation spec" |

## 1. Decisions recorded (owner and GPT, 2026-11-25)

| # | Decision |
|---|---|
| 1 | **Canonical heartbeat:** GPT V2's optical reconstruction of the waveform. |
| 2 | **Corporate wordmark and lockups:** GPT V2's sans wordmark (outlined Inter Display), horizontal and stacked, unchanged. |
| 3 | **Primary identity:** the GPT V2 flat heartbeat. The dimensional signature is a secondary expression for motion, video and promotion. |
| 4 | **Adopted assets:** GPT V2's flat avatars, app icons, watermark and corrected banner and Open Graph assets. Earlier exports with a horizontal line through the waveform are rejected. |
| 5 | **Functional oranges**, variants of one identity, not separate identities, verified on their actual surfaces: `#F7931A` canonical Protocol Orange; `#C17003` light-surface graphic mark; `#995802` small text on light surfaces. |
| 6 | **Favicons:** compact form at 16 px; a modestly reinforced stroke at 32 and 48 px; the canonical stroke everywhere larger. |
| 7 | **Retained from this kit:** the editable social layout masters and the deterministic generation infrastructure. The consolidation substitutes GPT V2's identity into them. |
| 8 | **Preserved:** prototype E, its QA evidence and every prior asset version. |
| 9 | **Typography (approved at 12:47 ET):** Space Grotesk 600 with ss02 + ss03; tracking from −0.025 em at 56 px to 0 at 17 px; Inter 600 for headings below 17 px; the locked hierarchy in §4. |
| 10 | **Signatures:** the Signal Marker, Evidence Strip and Network Instrument are approved as design directions, subject to real supporting data. A verification badge requires a verification record with checked claims, not merely a source URL. |
| 11 | **Motion identity** (12:54 and 13:05 ET): the cinematic outro is an **approved secondary cinematic motion identity**. Its glow is an intentional exception for that animated asset only, and the flat corporate identity is unchanged. It is archived and not integrated. Extended by decision 13. |
| 12 | **Lower thirds** (13:05 ET): the two lower thirds are **creative references, not production-approved overlays**. All their text is to be rendered by the pipeline, and they are not integrated. |
| 13 | **Cinematic outros** (17:47 and 17:49 ET). The 16:9 outro is the vertical's approved counterpart, and both masters are preserved unchanged. The stacked cinematic wordmark, the italic tagline and the restrained luminous treatment are **named motion-identity exceptions**, never replaced with website typography. "The future is happening." is the preferred **sole tagline** for future cinematic outro derivatives. |

## 2. The canonical identity

**Heartbeat geometry.**
- **Path.** GPT V2's path, verbatim:

  `M35 288 H60 C91 288 102 267 116 239 C126 217 139 215 149 236 C158 254 169 323 178 343 C184 357 192 351 199 326 L240 120 C245 94 258 98 264 122 L306 377 C311 407 320 408 328 378 L355 245 C361 216 374 215 385 236 C400 264 412 288 443 288 H465`

- **Drawing.** viewBox `22 88 456 332`, stroke 20, round caps and joins.
- **Source file.** `candidates/gpt_v2/master/heartbeat-orange.svg`, sha256 `091021b30cadc1653ac282f933aa1a5ef1e01ea15a6252e8013cb5d81dc23cc6`.

**Optical variants.** The values are parsed from GPT V2's own export script, not typed:

| Size | Form | Stroke | Measured stroke ÷ ink width in GPT's PNG |
|---|---|---|---|
| 16 px | compact one-spike path (GPT's `square(n, compact)`) | 0.095 × size (1.52 px) | 0.1304 |
| 32 and 48 px | full waveform | 29 units, 1.45 × canonical: the approved modest reinforcement | 0.0996 / 0.0811 |
| 64 px and larger, and every logo, lockup, avatar, app icon, banner and watermark | full waveform | canonical 20 units | 0.0521 (64 px), 0.0487 (512 px) |

Anti-aliasing inflates the measured ratio at the smallest sizes. The script values are the specification.

**Wordmark.**
- **Master.** "ProtocolPulse", taken from GPT V2's outlined Inter Display paths, semibold. Tracking is −0.035 × size, set in GPT's `word()`. The outlines are the master, so no font file ships.
- **Horizontal lockup.** The mark is 1.52 × the type size wide, with a gap of 0.33 × the size (GPT's `word()`).
- **Stacked lockup.** As in GPT's master files.

| Surface | Heartbeat | "Protocol" | "Pulse" |
|---|---|---|---|
| Dark (Forest Charcoal) | `#F7931A` | `#F6F3EB` | `#F7931A` |
| Light (Warm Ivory) | `#C17003` (GPT V2 delivered `#A95808`; replaced by decision 5) | `#141C18` | `#C17003` |

**Clear space.** GPT V2's stated rule: at least one stroke width around the mark (its README). The lockup spacing in its masters is the reference.

## 3. Asset manifest (every asset)

**Source names in the tables.**
- "V2 as delivered": the file is copied byte for byte from `candidates/gpt_v2/`, or regenerated to the same pixels (step G9 proves it).
- "V2 recoloured": the same geometry, with the light-surface orange changed as noted.

### 3.1 Heartbeat, wordmark and lockup masters

| Asset family | Files | Approved source | Optical variant / colour | Generation step | Verification |
|---|---|---|---|---|---|
| Heartbeat masters (SVG) | `heartbeat-orange`, `heartbeat-charcoal`, `heartbeat-ivory` | V2 as delivered | canonical stroke | G1 | G8, G9 |
| | `heartbeat-light-surface` | V2 recoloured | `#A95808` → `#C17003` | G1, G3 | G9, G10 |
| | `heartbeat-compact` (new master; GPT ships the form only inside its script) | V2 compact path | 16 px form | G1, G4 | G9 against `web/favicon-16.png` |
| Heartbeat PNGs | `logos/heartbeat-{orange,charcoal,ivory,light-surface}-{512,1024,2048,4096}.png` (16) | V2; light-surface recoloured | canonical | G5 | G8, G9 |
| Wordmark and lockups | `lockup-horizontal-*`, `lockup-stacked-*`, `wordmark-*`, each dark and light, SVG + PNG (12) | V2; light-surface recoloured | `#C17003` mark and "Pulse" on light | G2, G3 | G9, G10 |

### 3.2 Web and app icons

| Asset family | Files | Approved source | Optical variant / colour | Generation step | Verification |
|---|---|---|---|---|---|
| Favicons | `favicon-{16,32,48,64,96,128,180,192,256,512}.png`, `favicon.svg` (64, canonical), `favicon.ico` (16/32/48) (12) | V2 as delivered | 16 compact; 32/48 stroke 29; larger 20 | G4, G5 | G8, G9 |
| App icons and manifest | `icon-{180,192,512}.png` (mark at 76 % width), `icon-maskable-{180,192,512}.png` (70 %), `site.webmanifest.example.json` (7) | V2 as delivered | charcoal ground, canonical | G5 | G9 |
| Watermark | `watermark-{orange,ivory,charcoal}.png`, 1024 × 746 (3) | V2 as delivered | canonical | G5 | G9 |

### 3.3 Social, banners and signature

| Asset family | Files | Approved source | Optical variant / colour | Generation step | Verification |
|---|---|---|---|---|---|
| Avatars | `avatar-flat-{400,800,1024,2048}.png` plus the platform avatars: X 400, YouTube 800, LinkedIn 400; Facebook, Instagram, TikTok, Telegram and Nostr 1024 (12) | V2 as delivered | charcoal ground, `#F7931A`, mark at 76 % width | G5 | G9, G10 |
| Banners and Open Graph | 10 layouts, SVG + PNG (20 files) | V2, corrected exports | Dark layouts (7): as delivered. Ivory layouts (3: `open-graph-ivory`, `x-header-ivory`, `youtube-banner-ivory`): marks and "Pulse" `#A95808` → `#C17003`, **and the 16 % radial tint removed (required; §5.2)** | G5 | G9, G10 (§5, §6) |
| Dimensional signature (secondary) | `signature/heartbeat-dimensional-{512,1024,2048,4096}.png`, `avatars/OPTIONAL-dimensional-avatar-2048.png` (5) | V2 as delivered, copied byte for byte with sha256 (raster lighting render; not re-rendered) | motion, video and promotion only. Never the default favicon or avatar. | G5 | sha256 against V2's manifest |
| Editable social layout masters | `master/social/{post-square-1080, post-portrait-1080x1350, story-1080x1920, link-card-1200x675}.svg`, plus `export/templates/*-sample.png` (8) | **this kit's layouts** (decision 7), with V2's mark and lockup | headline text Space Grotesk 600 with ss02 + ss03 (news) or Fraunces (features); metadata Inter; figures JetBrains Mono | G6 | G8 |
| Platform-size exports | this kit's `export/social/*` (13) | sizes: this kit's `PLATFORM_SPECS.md` (19 specs, with sources and statuses). Artwork: V2. | where both kits ship a size, `PLATFORM_SPECS.md` decides | G5 | G8, G10 |

### 3.4 Typography, tokens, tools and previews

| Asset family | Files | Approved source | Optical variant / colour | Generation step | Verification |
|---|---|---|---|---|---|
| Web display font (approved typography) | `space-grotesk-600-latin.woff2` (12.7 KB), its `OFL.txt`, and the fallback `@font-face` (`size-adjust` 101.0%, `ascent-override` 97.4%, `descent-override` 28.9%) | `SpaceGrotesk[wght].ttf` 2.000 (sha256 `acad6de1fc93436f5c0f1f4137751ef04f1aea3063e7036535970ffcfbd79f72`, `fonts/CANDIDATES.md`). The consolidation moves the approved TTF out of evaluation storage into a committed `fonts/space-grotesk/` with its OFL. | static 600 instance, Latin subset, unhinted, ss02/ss03 kept | G7 | byte-identical on repeat |
| Tokens and documents | `tokens.json`, `contrast.md`, `kit.json`, `PLATFORM_SPECS.md`, `BRAND_GUIDELINES.md`, `MANIFEST.sha256` | **this kit**: E's tokens. GPT's `master/tokens.json` light orange `#A95808` is retired by decision 5. | n/a | G1 (provenance), G10 (contrast), G8 (manifest) | G8, G10 |
| Generation and verification tools | `tools/export_brand.py` (deterministic, `--check`), `tools/identity_checks.py`, `tools/type_compare.py` | **this kit** (decision 7) | n/a | all | `--check` |
| Previews | `previews/00–07` (kit sheets, regenerated); `COMPARE_01–03` and `TYPE_01–02` (evidence, kept unchanged) | this kit | n/a | G11 | review |

### 3.5 Motion identity library (owner, 12:54, 13:05 and 17:47 ET; `motion/REGISTRY.json`)

**Common to all four.**
- **Copies.** Byte-for-byte copies of the owner's originals in `/home/ultron/brand_library/protocol_pulse/motion_identity/`, each verified by sha256. The 16:9 outro was copied from the operator's staged file. It is `cmp`-identical to the library's `pp_cinematic_outro_16x9_2560x1440_master.mp4`.
- **Listing.** Listed in `MANIFEST.sha256` and `kit.json`. `export_brand.py --check` verifies them in place (94 files rendered, 94 in the manifest, 0 differ; 2026-11-25 18:40 EST).
- **Not integrated.** Pulse Check integration is separately authorised, after pipeline acceptance.
- **The flat corporate identity is unchanged.**

| Asset | File and sha256 | Classification | Status | Record |
|---|---|---|---|---|
| Cinematic branded outro (vertical) | `motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4`, `2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c`, 1,557,621 bytes, 1440 × 2560, 24 fps, 4.458 s. **Local only** (gitignored); tracked by sha256. Embedded metadata kept, including the AI-content label naming MiniMax. **Provenance (ruling 3): animated with Hailuo/MiniMax from the owner's GPT creative reference.** | **APPROVED SECONDARY CINEMATIC MOTION IDENTITY.** Its glow is an **intentional exception for this animated asset only** (`BRAND_GUIDELINES.md` §12). Named exceptions since 17:49 ET: the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment (decision 13). | archived, not integrated | `motion/outro/METADATA.md`, `.json`, library record; `MOTION_01`, `MOTION_02` |
| Cinematic branded outro (horizontal 16:9) | `motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4`, `b244adda2fd1c20aff73bac79954a6674a461dd5500e58f9b7edf1f47dd3ed17`, 1,123,405 bytes, 2560 × 1440, 24 fps, 4.458 s. **Local only** (gitignored); tracked by sha256. The embedded AI-content label naming MiniMax is kept. **Provenance: Hailuo/MiniMax from the owner's GPT creative reference** (owner, 17:47 ET). | **APPROVED SECONDARY CINEMATIC MOTION IDENTITY**, the vertical's counterpart; creative direction approved (owner + GPT, 17:49 ET). Named exceptions: the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment. | archived; not normalised, regenerated or integrated | `motion/outro/METADATA.md` (16:9, pair comparison, spec), `METADATA_16x9.json`, this kit's and the library's records; `MOTION_04`, `MOTION_05` |
| Lower third, horizontal | `motion/lower_thirds/pp_lower_third_reference_16x9_1672x941.png`, `ab55d9a1c0d29daef19fd8635f5a2c64d08b886a40acf6ed48b313ab1f3099cc` (committed). **Provenance (ruling 2): GPT creative session (owner), 2026-11-25 12:58 ET, verified by hash.** | **CREATIVE REFERENCE, NOT A PRODUCTION-APPROVED OVERLAY** | preserved, not integrated | `motion/lower_thirds/METADATA.md`, `.json`, library record; `MOTION_03` |
| Lower third, vertical | `motion/lower_thirds/pp_lower_third_reference_9x16_941x1672.png`, `61cf4e2ccb106315016b3c8e2e783946feee4ed8d4be78c99ea41e6317f1c7b3` (committed). **Provenance (ruling 2): the same session, verified by hash.** | **CREATIVE REFERENCE, NOT A PRODUCTION-APPROVED OVERLAY** | preserved, not integrated | the same |

**Outro: requirements for the future video brand migration.** These are the owner's list, recorded and not acted on:
- ~~no horizontal (16:9) version;~~ superseded 17:47 ET: the 16:9 master is in the table above;
- no silent version;
- audio −11.3 LUFS integrated with a −0.1 dBFS peak (−0.1 dBTP true peak): needs levelling against programme audio;
- no colour tags written;
- no layered or alpha source.

The waveform is recognisably canonical: 92.8 % of GPT V2's centre line lies inside the tube (IoU 0.71). Its right trough is shallower (0.195 against 0.26). The owner approved the asset as is.

**The 16:9 master against the vertical** (`motion/outro/METADATA.md`, "The two masters compared"):
- **Duration and frame rate.** Identical: 107 frames at 24 fps.
- **Waveform.** The same: IoU 0.947 between the two final frames. Against GPT V2: IoU 0.687, with 92.1 % of its centre line inside the tube and the peak at 0.505 of the width (GPT V2 0.502).
- **Timing.**
  - Heartbeat complete: f34 · 1.42 s (16:9) against f37 · 1.54 s (9:16).
  - Wordmark fully visible: f58 · 2.42 s against f48 · 2.00 s.
- **End card.** The stacked wordmark and only "The future is happening."; "Money. Technology. Freedom." is absent. It is the same design at the same scale as the vertical's.
- **Palette.** Within ΔE76 2.0 of the vertical, except the glow ring at 3.5.
- **Loudness.** −12.0 LUFS with a true peak of −0.5 dBTP, against the vertical's −11.3 / −0.1.

**Production normalisation spec** (spec only; `motion/outro/METADATA.md`):
- **Loudness.** A static gain of −2.0 dB (16:9) and −2.7 dB (9:16) reaches −14 LUFS with true peak ≤ −1.5 dBTP.
- **Format.** The pipeline's 1080p/1920p, 30 fps CFR, 48 kHz, BT.709-tagged format, with each master's own timing.
- **End card.** The named exceptions are kept, and "The future is happening." is the sole tagline.
- **Versions.** A full-duration cinematic version; and a ~2-second derivative evaluated by rule. The 16:9 can yield one; the 9:16 only with its second line, or after a regenerated sole-tagline end card. Regeneration is not authorised now.

**Lower thirds: intended implementation (owner).** "a reusable animated background with programmatically rendered speaker names, source attribution and optional editorial metadata. All text must remain editable and dynamically generated by our pipeline."

**Lower thirds: findings.**

| Area | Finding |
|---|---|
| Resolution | Not production resolution. |
| Transparency | Real alpha, but the panels are not fully opaque (alpha 253 of 255), with faint stray alpha. |
| Vertical placement | The panel sits in the bottom 11.5 % (mobile interface zones); it must move up. |
| Horizontal placement | The panel sits in the caption band. |
| Heartbeat icon | Against the **locked GPT V2 master**, the horizontal icon matches: IoU 0.89, aspect 1.43 against 1.416, stroke 1.02 × the canonical. The relayed "1.73" was the superseded v1 path. Production must still render the canonical vector. |
| Animation | None supplied. |
| Text | None baked in, which is correct. |

**Superseded and kept, never deleted (decision 8):**
- **This kit's v1 heartbeat.** The eye-drawn path (`master/heartbeat.svg`, sha256 `22bdcf1d5596b279719b76b354b9f729ebd0936bff95980577c627f597703d6e`) and every v1 export built from it: the local `export/` folder and zip, and the v1 previews in git history (commit `1d5639b77`).
- **The v1 Fraunces wordmark and lockups.**
- **The v1 "luminous" heartbeat**, replaced by GPT V2's dimensional signature.
- **GPT V2's light-surface orange `#A95808`.**
- **GPT V2's brand-card templates** (`templates/brand-card-*`). Decision 7 keeps this kit's editable masters instead, so the cards are not adopted. They stay in `candidates/` as reference.
- **GPT's earlier exports with the horizontal rule.** None exist in this repository; V2 is verified clean in §6.

## 4. Typography, approved 12:47 ET (folded in from `TYPOGRAPHY_RECOMMENDATION.md`)

| Role | Face |
|---|---|
| Corporate wordmark | the approved GPT V2 outlined lockup, unchanged |
| Hero, major section headings, news headlines | Space Grotesk 600, ss02 + ss03; tracking −0.025 em at 56 px tapering to 0 at 17 px; nothing smaller than 17 px |
| Headings below 17 px | Inter 600 |
| Selective editorial features, the Sovereign Library | Fraunces |
| Interface, metadata, body | Inter |
| Numerical intelligence | JetBrains Mono |

**Cost.** One self-hosted file of 12.7 KB. E's mobile load would go from 291.0 KB to about 304.3 KB, against the 400 KB budget.

## 5. Contrast on the actual surfaces (decision 5)

**Thresholds.** Text needs 4.5:1. Graphics, focus rings and the logotype accent need 3:1; WCAG exempts logotypes, but the kit holds them to 3:1 anyway.

### 5.1 Site surfaces (E's tokens: page, raised and inset surfaces)

| Colour | Role | Surface | Ratio | Needs | Result |
|---|---|---|---|---|---|
| `#F7931A` (dark `accent`) | orange text: links, kickers, any size | bg #141C18 | 7.56:1 | 4.5:1 | pass |
| `#F7931A` (dark `accent`) | orange text: links, kickers, any size | surface #1E2621 | 6.75:1 | 4.5:1 | pass |
| `#F7931A` (dark `accent`) | orange text: links, kickers, any size | surface-2 #282F2B | 5.97:1 | 4.5:1 | pass |
| `#F7931A` (dark `mark`) | heartbeat, rules, logotype accent | bg #141C18 | 7.56:1 | 3.0:1 | pass |
| `#F7931A` (dark `mark`) | heartbeat, rules, logotype accent | surface #1E2621 | 6.75:1 | 3.0:1 | pass |
| `#F7931A` (dark `mark`) | heartbeat, rules, logotype accent | surface-2 #282F2B | 5.97:1 | 3.0:1 | pass |
| `#F7931A` (dark `focus`) | focus ring | bg #141C18 | 7.56:1 | 3.0:1 | pass |
| `#F7931A` (dark `focus`) | focus ring | surface #1E2621 | 6.75:1 | 3.0:1 | pass |
| `#F7931A` (dark `focus`) | focus ring | surface-2 #282F2B | 5.97:1 | 3.0:1 | pass |
| `#141C18` (dark `on-accent on button`) | button label | button #F7931A | 7.56:1 | 4.5:1 | pass |
| `#141C18` (dark `on-accent on button-hover`) | button label | button-hover #F7A440 | 8.55:1 | 4.5:1 | pass |
| `#995802` (light `accent`) | orange text: links, kickers, any size | bg #F6F3EB | 5.05:1 | 4.5:1 | pass |
| `#995802` (light `accent`) | orange text: links, kickers, any size | surface #FBFAF7 | 5.36:1 | 4.5:1 | pass |
| `#995802` (light `accent`) | orange text: links, kickers, any size | surface-2 #ECE9E2 | 4.62:1 | 4.5:1 | pass |
| `#C17003` (light `mark`) | heartbeat, rules, logotype accent | bg #F6F3EB | 3.39:1 | 3.0:1 | pass |
| `#C17003` (light `mark`) | heartbeat, rules, logotype accent | surface #FBFAF7 | 3.60:1 | 3.0:1 | pass |
| `#C17003` (light `mark`) | heartbeat, rules, logotype accent | surface-2 #ECE9E2 | 3.10:1 | 3.0:1 | pass |
| `#995802` (light `focus`) | focus ring | bg #F6F3EB | 5.05:1 | 3.0:1 | pass |
| `#995802` (light `focus`) | focus ring | surface #FBFAF7 | 5.36:1 | 3.0:1 | pass |
| `#995802` (light `focus`) | focus ring | surface-2 #ECE9E2 | 4.62:1 | 3.0:1 | pass |
| `#141C18` (light `on-accent on button`) | button label | button #F7931A | 7.56:1 | 4.5:1 | pass |
| `#141C18` (light `on-accent on button-hover`) | button label | button-hover #E98C1A | 6.81:1 | 4.5:1 | pass |
| `#F7931A` (light `(not permitted)`) | not permitted: canonical orange as a mark on light | bg #F6F3EB | 2.07:1 | 3.0:1 | **fail** (not used) |
| `#F7931A` (light `(not permitted)`) | not permitted: canonical orange as a mark on light | surface #FBFAF7 | 2.20:1 | 3.0:1 | **fail** (not used) |
| `#F7931A` (light `(not permitted)`) | not permitted: canonical orange as a mark on light | surface-2 #ECE9E2 | 1.89:1 | 3.0:1 | **fail** (not used) |

`#F7931A` is never a mark or text on a light surface: it measures 2.07:1 / 2.20:1 / 1.89:1 there. On light surfaces it appears only as the button fill, under a charcoal label.

### 5.2 Brand assets

- **Avatars, app icons, watermark on charcoal:** `#F7931A` on `#141C18` measures 7.56:1.
- **Banners.** Each banner's orange elements (both heartbeats and "Pulse") were measured against the pixels actually behind them. The renders use cairosvg at each banner's size, with and without its 16 % radial orange tint. The table gives the minimum over all fully covered pixels.

| Banner | Surface | Colour | With tint (as delivered) | Without tint | Needs |
|---|---|---|---|---|---|
| facebook-cover-1920x1080.svg | charcoal | `#F7931A` | 4.86:1 | 6.02:1 | 3:1 |
| linkedin-company-cover-1512x256.svg | charcoal | `#F7931A` | 4.53:1 | 5.72:1 | 3:1 |
| nostr-banner-1500x500.svg | charcoal | `#F7931A` | 4.84:1 | 6.01:1 | 3:1 |
| open-graph-1200x630.svg | charcoal | `#F7931A` | 4.78:1 | 5.95:1 | 3:1 |
| open-graph-ivory-1200x630.svg | ivory | `#A95808` (delivered) | 3.91:1 | 4.29:1 | 3:1 |
| open-graph-ivory-1200x630.svg | ivory | `#C17003` (locked) | 2.86:1 **below 3:1** | 3.14:1 | 3:1 |
| universal-header-3000x1000.svg | charcoal | `#F7931A` | 4.84:1 | 6.01:1 | 3:1 |
| x-header-1500x500.svg | charcoal | `#F7931A` | 4.84:1 | 6.01:1 | 3:1 |
| x-header-ivory-1500x500.svg | ivory | `#A95808` (delivered) | 3.91:1 | 4.29:1 | 3:1 |
| x-header-ivory-1500x500.svg | ivory | `#C17003` (locked) | 2.86:1 **below 3:1** | 3.14:1 | 3:1 |
| youtube-banner-2560x1440.svg | charcoal | `#F7931A` | 5.06:1 | 6.17:1 | 3:1 |
| youtube-banner-ivory-2560x1440.svg | ivory | `#A95808` (delivered) | 3.98:1 | 4.34:1 | 3:1 |
| youtube-banner-ivory-2560x1440.svg | ivory | `#C17003` (locked) | 2.91:1 **below 3:1** | 3.17:1 | 3:1 |

**What the table shows.**
- **Dark banners pass** with the tint as delivered (`#F7931A`, minimum 4.53:1).
- **Ivory banners fail with the locked `#C17003` while the tint is present** (minimum 2.86:1).
- **Ivory banners pass once the tint is removed** (minimum 3.14:1).
- **The tint ceiling.** The tint keeps `#C17003` at 3:1 only up to 0.07 opacity, against 0.16 as delivered. That leaves no margin.

**Ruled (owner, 16:10 ET, ruling 1).**
- The radial tint is removed from the three ivory layouts, keeping the clean composition.
- The dark layouts keep it; they pass as delivered.
- `#C17003` is re-measured on the consolidated files rather than assumed: `CONSOLIDATION_REPORT.md`.

**Small text.** No banner, avatar or icon carries small orange text, so `#995802` is a site-text colour only.

**Favicons (information).** A favicon is browser chrome, outside WCAG 1.4.11. `#F7931A` measures 2.30:1 on a white tab and 7.01:1 on a dark tab. At small sizes, legibility on light tabs rests on the reinforced 32/48 px stroke (decision 6).

## 6. Banner integrity (decision 4)

**Checks run** on GPT V2's 10 banner SVGs and its 3 brand-card SVGs:

| Check | Result |
|---|---|
| `<line>` elements | 0 |
| Thin rectangles (≤ 6 units tall) | 0 |
| Horizontal-only paths | 0 |
| The V1 line colours `#668675`, `#65947C`, named by the unused `line` variable in GPT's `backdrop()` | present in 0 files |
| Each PNG against a fresh render of its SVG | mean absolute difference 0.0; at most 9 anti-aliased pixels per file differ by more than 8 levels |

**Conclusion.** The delivered V2 banners are clean renders of the corrected layouts, with no line through the waveform. The consolidation regenerates them from the layouts anyway, and must not port the unused `line` variable.

## 7. Deterministic generation process (the consolidation pass, when authorised)

| Step | What | How it is verified |
|---|---|---|
| G0 | **Before.** Record the HEAD. Run `export_brand.py --check` (today: 93 files rendered, 93 in the manifest, 0 differ) and `identity_checks.py`. Confirm `git diff -- prototypes` is empty. Check the motion master against its recorded sha256. | logged output |
| G1 | **Master.** Write GPT V2's path verbatim into `brand/canonical/master/heartbeat.svg` (ruling 4: the canonical kit gets its own folder; v1's `brand/master/heartbeat.svg` stays as the prior version), viewBox `22 88 456 332`, stroke 20. Add `heartbeat-compact.svg` from GPT's compact path. Record the source sha256 in `kit.json` → `provenance`. | path string equals V2's; the sha256 is recorded |
| G2 | **Wordmark.** Import GPT V2's outlined glyph paths from its `wordmark-*` / `lockup-*` masters; no font is needed. `export_brand.py` composes the lockups with GPT's spacing (1.52 / 0.33 × size). | G9 |
| G3 | **Colour map.** Dark surfaces: `#F7931A`. Light surfaces: mark and "Pulse" `#C17003`. `#995802` is for site text only. | G10 |
| G4 | **Optical variants.** 16 px compact (stroke 0.095 × size); 32/48 px stroke 29; 20 everywhere larger. | G9 against V2's favicons |
| G5 | **Families.** Generate every family in §3 at V2's sizes, plus `PLATFORM_SPECS.md` sizes: favicons and ICO, app icons and manifest, avatars, watermark, banners and Open Graph (ivory without the tint). Copy the dimensional signature byte for byte. | G8, G9 |
| G6 | **Social masters.** This kit's four layouts with V2's mark and lockup. Live headline text uses the approved stack; the sample PNGs outline it (Space Grotesk 600 with ss02/ss03, or Fraunces for features). | G8 |
| G7 | **Web font.** `space-grotesk-600-latin.woff2` from the approved TTF: fontTools subset, then instance, with `recalcTimestamp=False`, plus `OFL.txt`. | identical bytes on two runs |
| G8 | **Determinism.** Run `export_brand.py --check` twice: every file re-renders, 0 differ. Regenerate `MANIFEST.sha256`. | `--check` output |
| G9 | **Fidelity to V2 as delivered.** Every regenerated asset with a V2 counterpart: same pixel size; mark IoU ≥ 0.98 against V2's raster; colours exact, except the documented `#A95808` → `#C17003` change and the removed ivory tint. | per-file table in the consolidation report |
| G10 | **Contrast and integrity.** Re-run `identity_checks.py` on the consolidated files. Every pair in use passes, and no rule elements appear. | `IDENTITY_CHECKS.json` |
| G11 | **Close.** Regenerate the previews (00–07). Rewrite `BRAND_GUIDELINES.md` §1–2 to the consolidated files. Commit locally, report status, stop. | review |

**Not in this plan:**
- uploading to live accounts;
- replacing any production favicon, banner, Open Graph image or logo;
- any change to E or a page;
- Prototype F;
- further font or logo exploration.

Website integration stays separately authorised: `12_INTEGRATION_PROPOSAL.md` §4.
