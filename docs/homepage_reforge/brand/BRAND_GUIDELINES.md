# Protocol Pulse brand guidelines (identity locked 2026-11-25; v1 files pending consolidation)

**The future is happening.** Money. Technology. Freedom.

Protocol Pulse is an independent intelligence and media network. Bitcoin is its foundation and its first active editorial vertical; the brand's territory is broader (money, technology, AI, energy, sovereignty, freedom, entrepreneurship), and the products say only what is operational today. Pulse Check stays Bitcoin-first until its mechanics are proven.

Nothing has been uploaded, published or changed on a live site or account. The canonical identity was locked by the owner on 2026-11-25 (next section). Sections 1, 2 and 4 describe the v1 files as built: they are superseded where the locked identity differs and are kept as the record of v1. The kit is rebuilt by one command, `python3 brand/tools/export_brand.py`; `--check` proves every file re-renders byte for byte (`brand/MANIFEST.sha256`).

Files: masters in `brand/master/` (committed), exports in `brand/export/` (local, git-ignored, archived in `brand/export/protocol-pulse-brand-kit.zip`), previews in `brand/previews/`, tokens in `brand/tokens.json`, contrast in `brand/contrast.md`, platform sizes in `brand/PLATFORM_SPECS.md`.

## Locked canonical identity (owner and GPT, 2026-11-25)

**Approval.** The owner approved this identity on 2026-11-25, after the three-way comparison (`COMPARISON_RECOMMENDATION.md`). The typography was approved at 12:47 ET.
- **Where it governs.** It governs wherever the v1 sections below differ.
- **Where the files are.** Until a separately authorised consolidation pass regenerates `brand/master/` and `brand/export/`, the approved source files are GPT V2's, in `brand/candidates/gpt_v2/`. `FINAL_ASSET_MANIFEST.md` gives every asset's source, its optical variants, its generation step and its contrast evidence.

**1. Heartbeat (the primary identity, flat).**
- **Geometry.** GPT V2's optical reconstruction of the waveform: viewBox `22 88 456 332`, stroke 20, round caps and joins. The path, verbatim: `M35 288 H60 C91 288 102 267 116 239 C126 217 139 215 149 236 C158 254 169 323 178 343 C184 357 192 351 199 326 L240 120 C245 94 258 98 264 122 L306 377 C311 407 320 408 328 378 L355 245 C361 216 374 215 385 236 C400 264 412 288 443 288 H465`.
- **Small sizes.** The values come from GPT V2's export script:

  | Size | Form | Stroke |
  |---|---|---|
  | 16 px | the compact one-spike form | 0.095 × size |
  | 32 and 48 px | the full waveform | 29, a modest reinforcement of 1.45 × |
  | everything larger | the full waveform | the canonical 20 |

**2. Wordmark and lockups.**
- **Wordmark.** GPT V2's sans wordmark "ProtocolPulse": outlined Inter Display, semibold.
- **Lockups.** Horizontal and stacked, unchanged.
- **Colours.** On dark surfaces: mark `#F7931A`, "Protocol" `#F6F3EB`, "Pulse" `#F7931A`. On light surfaces: mark and "Pulse" `#C17003`, "Protocol" `#141C18`. GPT V2 delivered `#A95808` for light surfaces; it is retired.
- **Clear space.** At least one stroke width around the mark (GPT V2's rule).

**3. Hierarchy.**
- **Primary: the flat heartbeat.**
- **Secondary: the dimensional signature**, for motion, video and promotional work. It is never the default favicon or avatar.
- **The cinematic outros** (`motion/outro/`) are an **approved secondary cinematic motion identity** (owner, 2026-11-25): the 9:16 master and, since 17:47 ET, its 16:9 counterpart. They are archived and not integrated.
  - **Named motion-identity exceptions** (owner + GPT, 17:49 ET): the stacked cinematic wordmark, the italic tagline and the restrained luminous treatment, glow included (§12, §14).
  - **Sole tagline.** "The future is happening." is the preferred sole tagline for future cinematic outro derivatives.

**4. Adopted from GPT V2.**
- The flat avatars, app icons and watermark.
- The corrected banner and Open Graph exports. Exports with a horizontal line through the waveform are rejected; V2 is verified clean (`FINAL_ASSET_MANIFEST.md` §6).

**5. Functional oranges.** These are variants of one identity, not separate identities:

| Colour | Role | Lowest measured ratio | Needs |
|---|---|---|---|
| `#F7931A` | canonical Protocol Orange (marks, accents, buttons on dark) | 5.97:1 | 4.5:1 (text) |
| `#C17003` | light-surface graphic mark | 3.10:1 | 3:1 |
| `#995802` | small text, links and focus on light surfaces | 4.62:1 | 4.5:1 |

The ratios are measured on every site surface of the theme (`FINAL_ASSET_MANIFEST.md` §5).
- **Ruled (owner, 16:10 ET).** On GPT V2's ivory banners `#C17003` failed 3:1 under the 16 % radial tint, so the tint is removed from the three ivory layouts in the canonical kit. The dark layouts keep it. The contrast is re-measured on the consolidated files in `CONSOLIDATION_REPORT.md`.

**6. Retained from this kit.**
- the editable social layout masters (`master/social/`), with GPT V2's identity substituted at consolidation;
- the deterministic generation (`tools/export_brand.py --check`);
- the tokens (`tokens.json`, 79 of 79 pairings);
- `PLATFORM_SPECS.md`.

**7. Typography (approved 12:47 ET; `TYPOGRAPHY_RECOMMENDATION.md`).**

| Role | Face |
|---|---|
| Corporate wordmark | the GPT V2 outlined lockup above, unchanged |
| Hero, major section headings, news headlines | **Space Grotesk 600** with ss02 + ss03. Tracking from −0.025 em at 56 px tapering to 0 at 17 px. Never smaller than 17 px; Inter 600 below that. |
| Selective editorial features, the Sovereign Library | Fraunces |
| Interface, metadata, body | Inter |
| Numerical intelligence | JetBrains Mono |

- **Cinematic outro end cards are outside this table** (owner + GPT, 17:49 ET). Their stacked all-caps wordmark and italic serif tagline are named motion-identity exceptions (§12). They are not reset in Space Grotesk, Inter or the web lockup.

**8. Signatures.** The Signal Marker, Evidence Strip and Network Instrument are approved as design directions, subject to real supporting data and the editorial integrity requirements.
- **A verification badge needs a verification record with checked claims.** A source URL alone gets attribution, never a badge.

---

## 1. The heartbeat (v1 as built; superseded by the locked identity above): geometry, provenance, clear space

**Master.** `brand/master/heartbeat.svg`: one open path in a 48 × 32 box, round caps and joins, stroke width 3.4. Its stroked bounds are 47.4 × 27.4 units (aspect 1.73), with the flat baseline at y = 19. Every mark in the kit is generated from this file; nothing is redrawn.

**Provenance (read before approving).**
- **Where the path comes from.** It was copied verbatim from the prototypes' `#i-logo` symbol (`prototypes/_src/icons.svg`, first committed in `46c0efbaa`; identical in `icons_d.svg`).
- **How it was made.** The first Homepage Reforge session wrote it freehand on 2026-11-24 at 15:15 ET, as an approximation of the production "pulse ribbon" logo (`static/img/brand/pp_pulse_line_500.png`, a raster file that was never committed). Its transcript shows no tracing step. **It is not traced and it is not an original vector.**
- **No vector original exists.** The production history holds only raster files: `db6ca41c7` (2026-11-04: PNG logo, favicons, Open Graph image) and `aff5e601b` (2026-11-24: favicon PNG and ICO).
- **Measured against the ribbon.** Placed on the ribbon with its ends and baseline aligned, at the ribbon's own stroke thickness, the master overlaps it at IoU 0.39. Its peak-to-trough height is 81 % of the ribbon's. It has the same five features (hump, dip, tall peak, deep trough, hump), but they are narrower and the flat ends are longer. Evidence: `brand/previews/00_provenance_ribbon.jpg`, `brand/kit.json` → `provenance`.
- **Measured against the production favicon.** The kit's favicon overlaps the production `favicon.ico` frames at IoU 0.66 (16 px), 0.57 (32 px) and 0.54 (48 px) (`00_provenance_favicon.jpg`).
- **Decision for the owner.** The operator designated this path as the geometry. If the owner prefers the ribbon's proportions, a faithful vector must first be traced from the raster or recovered from the original artwork. Re-running the export then rebuilds the whole kit from it.

**Small sizes.**
- **24 px and below:** the *compact form*. It is the master's central spike, cut at its two baseline crossings, with the master's baseline extended so the mark is 1.1× wider than tall (`master/heartbeat-compact.svg`). It is cut from the master, not redrawn, and follows the simplification the production 16 px favicon already uses.
- **Favicons at 32 and 48 px:** the full master at a heavier stroke, 4.6 instead of 3.4, so the line survives the pixel grid.
- **Everything larger** uses the master stroke.

**Clear space.** Keep a margin of half the heartbeat's stroked height on every side, clear of text, edges and other marks. In the lockup the gap between mark and wordmark is 0.36 × the wordmark's font size.

**Minimum sizes.**
| Element | Minimum | Below that |
|---|---|---|
| Heartbeat, full form | 32 px wide | use the compact form |
| Horizontal lockup | 20 px tall | the nav uses 22 px (phone) and 24 px (desktop) |

## 2. Wordmark and lockups (v1 as built; superseded: the locked wordmark is GPT V2's sans)

- **Wordmark.** "Protocol Pulse" in Fraunces SemiBold (Version 1.000 [b76b70a41]), set at `wght 600, opsz 36, SOFT 0, WONK 0`. Tracking is −0.004 em, with GPOS kerning applied from the font. It is outlined to paths, so it renders the same everywhere.
- **Horizontal lockup.** The heartbeat's height is 1.65 × the wordmark's cap height, and its centre sits on the cap-height midline.
- **Stacked lockup.** The heartbeat is 62 % of the wordmark's width, centred above it.

| Surface | Heartbeat | "Protocol" | "Pulse" |
|---|---|---|---|
| Dark (Forest Charcoal) | Protocol Orange `#F7931A` | Warm Ivory `#F6F3EB` | Protocol Orange `#F7931A` |
| Light (Warm Ivory) | orange-600 `#C17003` | Forest Charcoal `#141C18` | orange-600 `#C17003` |

Master orange on ivory measures 2.07:1, below the 3:1 that graphics need. On light surfaces the mark therefore uses orange-600, a derived variant with the same hue that measures at least 3.1:1 on every light surface.

Files: `master/{lockup,lockup-stacked,wordmark,heartbeat}-{dark,light}-surface.svg`, with PNG exports at 1200 and 2400 px wide.

## 3. Colour

**Master tokens** (owner directive):

| Token | Hex | Role |
|---|---|---|
| Protocol Orange | `#F7931A` | the brand: heartbeat, wordmark accent, primary buttons, focus on dark |
| Forest Charcoal | `#141C18` | dark surface base; text on light; label on orange buttons |
| Warm Ivory | `#F6F3EB` | light surface base; text on dark |
| Living Green | `#67D8A0` | LIVE data state and healthy-network accents only; never decoration |
| Mineral Sage | `#A4B8AD` | secondary text on dark, chart lines, quiet structure |
| Signal Red | `#D94A45` | genuine errors, warnings and meaningful negative states only |
| gold (support) | `#F8C15C` | the site's existing STALE-state and QA-label colour (D, Book Terminal); kept for that use only |

**Functional variants.** These are derived in `export_brand.py`: same OKLCH hue, lightness moved until the WCAG threshold holds on every surface of the theme. The full table, **79 of 79 pairings passing**, is `brand/contrast.md`.

| Use | Dark theme | Light theme |
|---|---|---|
| page / raised / inset surface | `#141C18` / `#1E2621` / `#282F2B` | `#F6F3EB` / `#FBFAF7` / `#ECE9E2` |
| text / secondary / metadata | `#F6F3EB` / `#A4B8AD` / `#8A9A91` | `#141C18` / `#3F5047` / `#5A6C62` |
| orange text (links, kickers; any size) | `#F7931A` | orange-700 `#995802` |
| heartbeat, rules, large orange text | `#F7931A` | orange-600 `#C17003` |
| LIVE dot | `#67D8A0` | green-600 `#0F9662` |
| STALE dot and text | `#F8C15C` | gold-700 `#886101` |
| error / negative text | red-300 `#F8665E` | red-700 `#C03130` |
| control borders (≥ 3:1) | `#717873` | `#888680` |
| focus ring | `#F7931A` | `#995802` |
| primary button | `#F7931A` with `#141C18` label (7.56:1) | the same |

**Rules.**
- Orange is the brand accent. Green never replaces it; it marks live and healthy data.
- Red is never decoration. Price falls are shown neutrally: a fall is not an error.
- Do not swap the old red for orange mechanically. Each red element was re-decided: brand marks became orange, and state colours became green, gold or grey.
- No blue, cyan or purple (CONSTITUTION §4 / §11.7; `tools/check_brand.py`).
- Master pairs that fail (`contrast.md` §1) are not used for text. Examples: orange on ivory 2.07:1, sage on ivory 1.89:1, red on charcoal 4.15:1.

## 4. Typography (v1 as built in prototype E; superseded by the approved hierarchy above)

| Role | Face | Where |
|---|---|---|
| Brand and editorial display | **Fraunces** 600 (opsz 36, SOFT 0, WONK 0) | wordmark, the thesis, headlines, features, the Sovereign Library |
| Interface and reading | **Inter** 400–700 | navigation, body, standfirsts, labels, buttons |
| Quantitative data | **JetBrains Mono** 600 | numbers only: prices, heights, fees, rates (the D-Q5 rule) |

**Scale used in E.**
| Element | Desktop | Phone |
|---|---|---|
| Thesis | 40–56 px | 28 px |
| Lead headline | 28–38 px | 23 px |
| Story headlines | 18–22 px | the same |
| Section heads | Inter 12.5 px caps, +0.16 em | the same |
| Body | Inter 15–17 px | the same |
| Data | JetBrains Mono 13–24 px, tabular | the same |

**Licensing.** All three faces are SIL Open Font License 1.1. Fraunces has no Reserved Font Name. The OFL allows use in logos and artwork, and outlined glyphs in a logo are not a redistribution of the font. The kit outlines the local Fraunces file and ships no font file. Prototype E loads the three faces from Google Fonts, as the live site does. For integration, the proposal is to self-host them; Book Terminal already self-hosts a Latin subset of the same Fraunces version under OFL. No new font files were added.

## 5. Dark and light surfaces

- **Both surfaces are designed, not inverted.**
  - **Dark:** Forest Charcoal with raised panels a step lighter. Ivory and sage text; orange marks.
  - **Light:** Warm Ivory with lighter cards and a slightly darker inset band (the instrument strip). Charcoal and dark-sage text; orange-600 marks; orange-700 for small orange text.
- **The Pulse Check poster stays dark** on both surfaces, like a video frame.
- **Choosing the theme:**
  - by default it follows the operating-system setting;
  - a toggle in the header overrides it and remembers the choice in the browser;
  - `?theme=light|dark` forces it for review.
- **At integration** the toggle should reuse the live site's `pp-theme` key and `data-theme` attribute (`templates/base.html:460-475`).

## 6. Editorial imagery

- Purposeful images only. The feed's article images are stock photographs chosen automatically and often unrelated to the story. Show them small, as thumbnails, never as a lead or hero image; E's lead is typographic.
- No generic Bitcoin coins, "number go up" charts, market-crash graphics, robots, glitch effects or particles.
- Video thumbnails, book covers and Pulse Check frames are real content and can carry more visual weight.
- Images get a 8 px radius. Decorative thumbnails take empty `alt`; an image that carries information gets real alt text.

## 7. Data visualisation

- **Numbers.** Set in JetBrains Mono with tabular figures. Every metric shows its source time (or "no timestamp") and the time it was checked.
- **Lines.**
  - Chart lines and sparklines use `data-line` (sage on dark, `#75887E` on light).
  - The latest value or the current state uses the mark orange.
  - Reference lines are dashed in the metadata colour.
- **States.** LIVE is a green dot; STALE is a gold dot with "stale · last update …"; UNAVAILABLE is a grey ring with "unavailable" and no number. There are no red dots and no pulsing animation.
- **The block-cadence chart.** In the Network Pulse rail it shows the minutes between the last ten blocks, newest on the right, against a dashed 10-minute target line.

## 8. Mobile navigation

- A persistent bottom tab bar: Home, News, Intel, Media, Books. It is 64 px plus the safe area, with targets of at least 44 px; the active tab is in the accent colour.
- The top bar holds the lockup (22 px), the theme toggle, search and the menu sheet.
- The first screen gives editorial value before anything else: the strip, a one-line thesis with the brand line, then the lead headline.

## 9. Buttons and interactions

- **Buttons.**
  - Primary: an orange fill with a charcoal label.
  - Secondary: a ghost button with a `line-strong` border.
  - Minimum height 44 px.
- **Focus.** A 2 px ring in the focus colour, offset 2 px, on every tab stop (E: 100 % visible in both themes).
- **Links.** Text colour, with an orange underline on hover. Save toggles use `aria-pressed`.
- **Motion.** Motion is restrained and switched off under `prefers-reduced-motion`.

## 10. Social graphics

- **Banners.** X, YouTube, Facebook, LinkedIn, Nostr and Open Graph each carry the lockup and the locked copy on Forest Charcoal. Text stays inside the safe areas in `PLATFORM_SPECS.md`.
- **Layout masters.** `master/social/*.svg`: a square post, a portrait post (ivory), a story and a link card. They are editable SVG with live Fraunces text placeholders, `data-wrap-width` and `data-max-lines` hints, and a hidden guides layer (v1). At consolidation, news headlines move to Space Grotesk 600 and features keep Fraunces, as in the approved hierarchy.
- **Copy.** Headlines in sentence case, kickers in letter-spaced capitals, the URL in the footer.
- **Avatars.** Forest Charcoal with the orange heartbeat. The heartbeat's farthest point sits at 74 % of the radius, so circular crops never touch it.

## 11. Accessibility

- **Contrast:** text meets 4.5:1; large text, graphics and control boundaries meet 3:1. Every functional token is checked on every surface of its theme.
- **Logos:** WCAG exempts logotypes, but the kit still meets 3:1 on light surfaces (orange-600).
- **Prototype E** passes AA contrast and full focus visibility at five viewports in both themes (`10_E_QA.md`).

## 12. Incorrect treatments

- **The heartbeat.**
  - Do not redraw, stretch, skew, rotate, mirror or re-proportion it, or change its stroke width (except the documented small-size forms).
  - Do not recolour it red, teal, blue or purple, or fill it with a gradient.
  - Do not put the master orange heartbeat on ivory or white; use orange-600.
  - Do not add bevels, outer glows or drop shadows beyond the approved dimensional signature (secondary use only), and no neon effects.
  - **Named exception: the cinematic outros' restrained luminous treatment.** The approved cinematic outros (`motion/outro/`: the 9:16 and 16:9 masters, §14) carry an intentional glow, part of their restrained luminous treatment. The owner approved it as an exception for those animated assets only (relayed 13:05 ET); the owner and GPT named the treatment a motion-identity exception at 17:49 ET. It does not extend to the flat mark, lockups, favicons, avatars, banners, lower thirds or any other asset, so the no-glow and no-neon rule stays true everywhere else.
  - Do not place it on a busy photograph without the watermark halo.
- **Colour.**
  - Do not use orange for small text on light surfaces (use orange-700), green as the brand accent, or red for anything that is not an error or a negative state.
- **The wordmark.**
  - Do not reset it in another font, track it out, outline it, or separate "Protocol" and "Pulse" onto different baselines.
  - **Named exception: the cinematic outro end card** (owner + GPT, 17:49 ET). The outros' stacked, wide-tracked all-caps PROTOCOL / PULSE and their italic serif tagline are named motion-identity exceptions. They apply to the cinematic outros and their future derivatives only.
    - Do not replace them with website typography: no web lockup or Space Grotesk is composited over the end card.
    - Everywhere else the rule above stands.
- **Copy and imagery.**
  - Do not imply coverage areas that are not operational: name only what the newsroom covers today.
  - Do not use crypto clichés: coins, rockets, lambos, candlestick crashes, glowing grids.

---

## 13. Owner direction after v1 (2026-11-25): recorded; resolved by the locked identity at the top

The owner's refinement brief and final clarification set the design intent below. On the owner's later decision, **no asset was regenerated** and no new master was traced. The three-way comparison (original, this kit, GPT's independent V2 kit) comes first: `brand/COMPARISON_RECOMMENDATION.md`.

**Brand hierarchy**
| Level | What | Use |
|---|---|---|
| Primary | **the flat heartbeat**: solid Protocol Orange (a darker functional orange on light surfaces), with no gradients, bevels, shadows or glow | website navigation, favicon (transparent), social profile pictures, app icons, corporate lockups, video watermark, merchandise |
| Official lockup | the corporate wordmark plus the flat heartbeat | headers, documents, partner material |
| Secondary | **the dimensional signature**: the same geometry with sculpted depth, restrained highlights and a soft shadow; no glow, no plastic look (named exception: the approved cinematic outro's glow, that asset only; §12) | animated intros and outros, motion graphics, promotional and campaign art, cinematic branding. Never the default avatar; dimensional avatars only as labelled options |

"The flat mark is the identity. The dimensional mark is the experience."

**Proposed typography hierarchy (superseded by the approval at 12:47 ET, at the top)**
| Role | Face |
|---|---|
| Corporate wordmark | a modern sans "ProtocolPulse" (preferred). GPT V2 sets it in Inter Display, outlined; Inter is not installed on this machine, and Plus Jakarta Sans 2.071 is the installed OFL alternative. |
| Editorial display | Fraunces (headlines, features, the Sovereign Library) |
| Interface | Inter |
| Quantitative data | JetBrains Mono |

**Palette roles.**
- Forest Charcoal is the base, Warm Ivory the light surface, Protocol Orange the main accent.
- Green is only a supporting system accent (live, positive, healthy) and never replaces orange.
- Red is for errors and negative states.

**Scope.** The brand is broader than Bitcoin, while the product, Pulse Check, stays Bitcoin-first. A, B, C and D are preserved; E uses the new palette, the flat primary mark and the transparent orange favicon.

---

## 14. Motion identity library (owner, 2026-11-25)

**Where it lives.** `brand/motion/`, registered in `motion/REGISTRY.json` and listed with its sha256 values in `MANIFEST.sha256` and `kit.json`.
- Every file is a byte-for-byte copy of the owner's original in `/home/ultron/brand_library/protocol_pulse/motion_identity/`.
- No file was transcoded, re-muxed or re-saved, and no metadata was stripped.
- **Nothing here changes the flat corporate identity:** the flat mark, the lockups, the tokens and the favicon are unchanged.
- **Nothing here is integrated into Pulse Check.** Integration is separately authorised, after pipeline acceptance.

**The cinematic outro (vertical): an APPROVED SECONDARY CINEMATIC MOTION IDENTITY.**
- **File.** `motion/outro/Protocol_Pulse_cinematic_branded_outro_vertical.mp4`, sha256 `2357fe052d0b49ac5198cb16fe98d9be0d3a7a9fa19569d09453e3de589c6d3c`, 1,557,621 bytes, 1440 × 2560, 24 fps, 4.458 s.
- **Tracking.** Local only: `.gitignore` excludes `motion/**/*.mp4`. The master is tracked by its sha256 in the registry, `MANIFEST.sha256` and `kit.json`, and `export_brand.py --check` verifies it in place.
- **Provenance (owner ruling, 16:10 ET).** Animated with Hailuo/MiniMax from the owner's GPT creative reference.
- **Embedded metadata.** Kept, including the AI-content label naming MiniMax.
- **Glow.** A named exception (§12): intentional, for this animated asset only.
- **Owner, verbatim:** "Have the homepage session pull the archived master into the canonical brand asset manifest. Classify it as an approved secondary cinematic motion identity. The glow is an intentional exception for this animated asset only. Our flat corporate identity remains unchanged. Preserve the original file, checksum, embedded metadata and technical record. Record the missing horizontal version, silent version and audio levelling requirements for the future video brand migration. No Pulse Check integration yet. That remains separately authorized after pipeline acceptance."

**The cinematic outro (horizontal 16:9): an APPROVED SECONDARY CINEMATIC MOTION IDENTITY, the vertical's counterpart** (owner, 17:47 ET). GPT reviewed the file and approves its creative direction (owner + GPT, 17:49 ET).
- **File.** `motion/outro/Protocol_Pulse_Branded_Animated_Outro_Horizontal.mp4`, sha256 `b244adda2fd1c20aff73bac79954a6674a461dd5500e58f9b7edf1f47dd3ed17`, 1,123,405 bytes, 2560 × 1440, 24 fps, 4.458 s.
  - The owner's library holds the same bytes as `pp_cinematic_outro_16x9_2560x1440_master.mp4` (`cmp`: identical).
- **Tracking.** Local only, like the vertical. It is tracked by sha256 in the registry, `MANIFEST.sha256` and `kit.json`.
- **Provenance.** Hailuo/MiniMax animation from the owner's GPT creative reference. The embedded AI-content label names MiniMax, with its own generation ID.
- **End card.** The stacked PROTOCOL / PULSE and only "The future is happening."; the vertical's "Money. Technology. Freedom." line is absent.
- **Record.** `motion/outro/METADATA.md`: the 16:9 master, the two masters compared, and the production normalisation spec (spec only). Data in `METADATA_16x9.json`; previews `MOTION_04` and `MOTION_05`.

**Named motion-identity exceptions** (owner + GPT, 17:49 ET). They apply to both outros and to future cinematic outro derivatives:
- the stacked cinematic wordmark;
- the italic tagline;
- the restrained luminous treatment, glow included.

Rules that go with them:
- **No website typography.** They are not replaced with website typography, and no web lockup or Space Grotesk is composited over the end card (§12).
- **Sole tagline.** "The future is happening." is the preferred sole tagline for future cinematic outro derivatives. The homepage's locked copy, which shows both lines, is unchanged.
- **Masters.** Both outro masters are preserved unchanged. Nothing is regenerated, normalised or integrated now.

**For the future video brand migration**, recorded and not acted on:
- ~~no horizontal (16:9) version exists;~~ superseded 17:47 ET: the 16:9 master above;
- the normalisation spec for both masters (loudness, format, timing, end card, colour, a full-duration version and the ~2-second evaluation) is in `motion/outro/METADATA.md`, as a spec only;
- no silent (audio-free) version exists;
- the audio is -11.3 LUFS integrated, with a -0.1 dBFS peak (-0.1 dBTP true peak), and needs levelling against programme audio;
- no colour tags are written in the file;
- no layered or alpha source exists;
- it is not integrated into Pulse Check, which is separately authorised after pipeline acceptance.

**The lower thirds (horizontal and vertical): CREATIVE REFERENCES, NOT PRODUCTION-APPROVED OVERLAYS.**

| File | Size | sha256 |
|---|---|---|
| `motion/lower_thirds/pp_lower_third_reference_16x9_1672x941.png` | 503,273 bytes | `ab55d9a1c0d29daef19fd8635f5a2c64d08b886a40acf6ed48b313ab1f3099cc` |
| `motion/lower_thirds/pp_lower_third_reference_9x16_941x1672.png` | 239,312 bytes | `61cf4e2ccb106315016b3c8e2e783946feee4ed8d4be78c99ea41e6317f1c7b3` |

Both are committed. **Provenance (owner ruling, 16:10 ET):** a GPT creative session (owner), 2026-11-25 12:58 ET, verified by hash. Details are in `motion/lower_thirds/METADATA.md`, with the preview `previews/MOTION_03_lower_thirds.jpg`.

**Intended implementation (owner):** "The intended implementation uses a reusable animated background with programmatically rendered speaker names, source attribution and optional editorial metadata. All text must remain editable and dynamically generated by our pipeline."

**Findings to resolve before any production overlay:**

| Area | Finding |
|---|---|
| **Resolution** | Not production resolution: 1672 × 941 and 941 × 1672, against the pipeline's 1920 × 1080 and 1080 × 1920. |
| **Transparency** | A real alpha channel with a fully transparent background. The panels are not fully opaque (median alpha 253 of 255). Faint stray alpha sits outside the panels (at most 3 of 255) and should be cleaned. |
| **Placement** | The vertical panel spans 88.5–98.3 % of the frame height: the bottom 11.5 %, where mobile platforms draw their interface. It must move up before production; the platforms' own zones were not re-verified in this session. The horizontal panel spans 70.1–94.3 %, where bottom-centre captions go. |
| **Heartbeat icon** | Measured against the **locked GPT V2 master**, the horizontal icon matches: stroked aspect 1.43 against 1.416, stroke 1.02 × the canonical, IoU 0.89. The vertical icon is close: IoU 0.769, measured from 102 px. A production overlay must still render the canonical vector, not this raster. |
| **Animation** | None was supplied: still references only. |
| **Text** | No text is baked in (0 text-like pixels). That is right, because all text is to be rendered by the pipeline. |
