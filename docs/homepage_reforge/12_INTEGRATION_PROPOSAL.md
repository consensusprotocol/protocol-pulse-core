# 12 — Integration proposal: brand kit and prototype E (proposal only)

**Status: proposal for the owner and GPT.** The brand identity and the typography were locked on 2026-11-25 (§0). Nothing in this document has been applied. No shared file, production template, stylesheet, nav, favicon, manifest or social account was changed. Line numbers refer to the live tree at `/home/ultron/protocol_pulse` (read only on 2026-11-25, HEAD `aff5e601b` plus the operator's uncommitted `scripts/tmux_cleanup.sh`). Integration needs separate authorisation, and Pulse Check stays frozen throughout.

## 0. Locked identity and approved typography (owner, 2026-11-25)

This section records decisions. Nothing in it has been applied. Details: `brand/BRAND_GUIDELINES.md` (locked canonical identity), `brand/FINAL_ASSET_MANIFEST.md` (every asset, its source, its variants, generation and contrast) and `brand/TYPOGRAPHY_RECOMMENDATION.md` (approved).

**Identity (locked).**
- **Heartbeat.** GPT V2's optical reconstruction is the canonical heartbeat. The flat mark is primary; the dimensional signature is secondary, for motion and promotion.
- **Wordmark and lockups.** GPT V2's outlined sans wordmark and lockups, unchanged.
- **Adopted assets.** GPT V2's flat avatars, app icons, watermark and corrected banner and Open Graph assets.
- **Functional oranges.** `#F7931A` canonical; `#C17003` for light-surface marks; `#995802` for small text on light surfaces.
- **Favicons.** Compact at 16 px; a reinforced stroke at 32 and 48 px; the canonical stroke above that.
- **Where the files come from.** Every file that §1.1 and §1.4–1.5 would place on the site comes from the consolidated kit (`FINAL_ASSET_MANIFEST.md` §7), not from this kit's v1 exports. The consolidation itself is separately authorised.

**Typography (approved 12:47 ET).**

| Role | Face |
|---|---|
| Hero, major section headings, news headlines | Space Grotesk 600 with ss02 + ss03. Tracking −0.025 em at 56 px tapering to 0 at 17 px; Inter 600 below 17 px. |
| Selective features, the Sovereign Library | Fraunces |
| Interface, metadata, body | Inter |
| Numerical intelligence | JetBrains Mono |
| Corporate wordmark | the GPT V2 lockup, unchanged |

- **Cost.** One self-hosted Latin WOFF2 at 600 (12.7 KB) with a metric-matched Arial fallback.
- **In E.** The selector-by-selector change is in `TYPOGRAPHY_RECOMMENDATION.md` → "What would change in E".

**Verification badges (owner rule, 2026-11-25).** A verification badge, such as "Source-checked" in the Evidence Strip, requires actual supporting verification evidence: a verification record with checked claims. That means each claim, the source it was checked against, who checked it and when.
- **A source URL alone is not verification.** It earns attribution, never a badge.
- **Without a record,** the item says "Not yet source-checked".
- **The other signatures** (Signal Marker, Network Instrument) are approved as design directions, subject to real supporting data.

**Motion identity** (`brand/motion/`, `brand/BRAND_GUIDELINES.md` §14). Nothing here is integrated; see §3.
- **The cinematic outro** (sha256 `2357fe052d0b49ac…`) is an **approved secondary cinematic motion identity**. Its glow is an intentional exception for that animated asset only; the flat corporate identity is unchanged.
- **The two lower thirds** are **creative references, not production-approved overlays**. All their text is to be rendered dynamically by the pipeline.

## 1. Shared components affected

### 1.1 `templates/base.html` (725 lines; the base every page extends)
| Line(s) | Today | Proposed |
|---|---|---|
| 6 | `<meta name="theme-color" content="#CC2222">` | `#141C18`; a second meta with `media="(prefers-color-scheme: light)"` set to `#F6F3EB`; updated by the theme toggle |
| 11 | manifest link | unchanged link; new manifest contents (§1.4) |
| 12–14 | apple-touch-icon `img/brand/favicon_180.png`, icons `favicon_32.png` and `favicon_512.png` (`v=20261124`) | the kit's `apple-touch-icon-180.png` (opaque charcoal), `favicon-32.png`, `icon-any-512.png`, plus `<link rel="icon" type="image/svg+xml" href="…/favicon.svg">`; new file names, so no cache-bust collision with today's files |
| 19–20 | robots and googlebot metas hard-coded to `index, follow` | wrap in a `{% block robots %}` that defaults to today's values (Book Terminal needs `noindex` on its prototype routes; their `INTEGRATION_NOTES.md` §3) |
| 28, 32, 69 | `og:image`, `twitter:image` and the JSON-LD `logo` all point to `img/brand/og_default.png` (red lockup on black) | the kit's `og-default-1200x630.png`; the JSON-LD logo a square mark (`avatar-400.png`); keep `summary_large_image` |
| 36–44 | Google Fonts: Inter 400–700 and JetBrains Mono 400–700 | add the approved Space Grotesk 600 as a self-hosted Latin WOFF2 (12.7 KB, `font-display: swap`, metric-matched fallback; §0) and Fraunces (wght 600, opsz 36, SOFT 0, WONK 0). Better: self-host all four (`08` §8's dependency plan; Book Terminal already ships `static/fonts/fraunces/*.woff2`, the same Fraunces 1.000) |
| 47–59, 100 | `pp-main.css`, `pp-style.css`, `pp-coindesk.css`, `pp-fixes.css`, `stealth-alpha.css`, plus `pp-homepage.css`; Bootstrap 5.3 and Font Awesome 6.4 from CDNs | token changes in `pp-main.css` (§1.2); the homepage CSS replaced by E's (inline in the prototype; a static file at integration) |
| 127–217 | `pp-nav`: line 131 `<img src="img/brand/pp_pulse_line_500.png">` plus the `Protocol<span>Pulse</span>` text in JetBrains Mono | the locked GPT V2 lockup as inline SVG, from the consolidated kit (`export_brand.py`; E's current `e-lockup` symbol is the superseded v1 Fraunces lockup), and a theme-toggle button; **the link set unchanged** (E keeps it; D-Q11) |
| 364–370 | footer: line 370 loads the same untracked PNG | the same inline lockup |
| 460–475 | theme script: `localStorage 'pp-theme'` and `data-theme` on `<html>` | keep the site's key and attribute. E uses `pp.hp.v2.theme` in the prototype only; at integration it moves to `pp-theme`, so one preference serves the whole site |
| 696 | `#ppMobileBanner`, a fixed mobile Commander banner (39 px on a 390 × 844 screen, measured by Book Terminal) | conflicts with E's fixed tab bar: drop it on pages with the tab bar, or stack it above the bar. Owner decision |

**The untracked logo.** `static/img/brand/pp_pulse_line_500.png` (94,916 bytes) was never committed (`db6ca41c7` added the references only). It exists only in the live tree, so every worktree preview gets a 404. Replacing both `<img>` tags with the inline SVG removes the dependency. Committing the PNG instead would make the live tree's fast-forward refuse.

### 1.2 Global CSS
- **Where the tokens live.** `static/css/pp-main.css` holds the site tokens: dark at lines 30–59, light at 107 onwards.
  - The red brand colour is named `--pp-teal: #CC2222` (lines 38–41).
  - Other tokens include `--pp-red: #ff4757`, `--pp-green: #00e676` and `--pp-bitcoin: #f7931a`.
  - `pp-core.css` repeats the same block.
- **Proposal.** Add the brand tokens (`brand/tokens.json`, names as in `core_e.css`) for both themes, and map today's names onto them: `--pp-teal` to `--mark` / `--accent`, the surfaces to charcoal or ivory, text to ivory or charcoal. Then remove the misleading names in a second pass.
- **Red needs a decision per page, not a find-and-replace** (owner directive §3).
  - Brand accents become orange.
  - Up and down values become neutral.
  - Errors keep the derived red.
- **Check.** `tools/check_brand.py` should run over every stylesheet. The light-theme text `#1a1a2e` (a navy, `pp-core.css:126`) falls in the banned blue range.

### 1.3 Navigation
- **Desktop.** The link set is unchanged. The brand lockup replaces the PNG and text, and a theme toggle is added.
- **Mobile.**
  - E adds the persistent bottom tab bar: Home, News, Intel, Media, Books, at 64 px plus the safe area.
  - The menu sheet keeps today's links.
  - Pages without the tab bar need `padding-bottom` only where the bar renders.
  - The Commander banner question is in §1.1, line 696.

### 1.4 Favicon, manifest and app icons
| File | Today | Proposed (consolidated kit file, GPT V2 identity: `FINAL_ASSET_MANIFEST.md`) |
|---|---|---|
| `static/favicon.ico` | red, 16/32/48 (`aff5e601b`) | `favicon.ico`: transparent orange. 16 px uses the compact form; 32 and 48 px use the reinforced stroke (29 against the canonical 20). |
| `static/img/brand/favicon_{32,180,512}.png` | red ribbon | `favicon/favicon-32.png`, `app-icons/apple-touch-icon-180.png`, `app-icons/icon-any-512.png` (new names) |
| SVG favicon | none | `favicon/favicon.svg` |
| `static/manifest.json` | `theme_color "#00d4aa"` (teal, a banned colour); `background_color "#0a0a0a"`; eight icons in `static/icons/` with `"purpose": "any maskable"` | `theme_color` and `background_color` `#141C18`; separate `any` and `maskable` entries at 192 and 512 (web.dev advises against combining purposes; `PLATFORM_SPECS.md`); template in `app-icons/site.webmanifest.example.json` |
| `static/icons/icon-*.png` | old icon set (72–512) | superseded by the four kit icons; keep the old files until caches expire |

### 1.5 Open Graph and social
- GPT V2's corrected Open Graph image (1200 × 630) replaces `og_default.png` (§1.1 lines 28, 32, 69). Use the dark variant, or the ivory variant with its radial tint removed (`FINAL_ASSET_MANIFEST.md` §5.2).
- Social-account images (avatars, banners for X, YouTube, Facebook, LinkedIn and Nostr) are **owner actions on each platform**, after approval. Nothing is uploaded by this branch.
- X, Instagram and TikTok sizes are UNVERIFIED: check them in each upload dialog.

### 1.6 The homepage route
- `templates/index.html` and the services behind `index()` would serve E's markup.
- **Before then, carried from D:**
  - the snapshot reads become live read APIs;
  - `source_url` is added to the article feed, so E1 checks the cited source rather than the Protocol Pulse page;
  - a verification-record store backs "Sources checked". **A badge needs a record with checked claims; a source URL alone is attribution, not verification** (§0);
  - the publication record (`07`) is served with the three gates;
  - the zero-inference trace of the read APIs runs (AC7 is only a prototype check today).
- **P1 needs a server-side twin.** The same term screen, or better, a verification requirement, applied before an item is offered for the lead.
- **Freshness.** The prototype judges lead freshness against the snapshot's clock; production must use the request time.

## 2. Book Terminal coordination

**Source:** the Book Terminal branch's `docs/books/INTEGRATION_NOTES.md` (round 3, 2026-11-25), read from git objects; that worktree was not touched. It assigns `templates/base.html`, the site nav and footer, `static/css/pp-*.css`, `protocol-pulse-tokens.css` and the logo to Homepage Reforge.

| Point | Book Terminal today | Proposal |
|---|---|---|
| Logo in nav and footer | asks Reforge to replace the untracked PNG with its inline SVG logo (it cites D's `#i-logo`) | use E's `#e-lockup` / `#i-logo` with the brand colours (§1.1) |
| Serif | `books.css` self-hosts Fraunces 1.000 [b76b70a41] (OFL, wght 400–700 variable, SOFT 0, WONK 0) | E and the kit use the same version and axes; self-host once and share |
| Colours (`books.css` `--bt-*`) | `--bt-bg #0b0b0b`, `--bt-surface #141414`, `--bt-red #e02424`, `--bt-red-text #ff5a52` for kickers and taglines, `--bt-gold #f8c15c` | map onto the brand tokens: surfaces to charcoal, kickers and taglines to the orange accent, red only for errors, gold for stale only. **The Library's serif and its editorial identity stay** (owner §8); only the accent colour moves. |
| Robots metas | needs `noindex` on `/books` while prototyping | the `{% block robots %}` change in §1.1 |
| `#ppMobileBanner` | covers the bottom of phone screens | §1.1, line 696 |
| Homepage shelf | `/books` exists only on the Book Terminal branch | E links to `/media#books`, which works in production today; switch to `/books` when that branch merges |

## 3. Pulse Check (frozen)

- **No change now.** Sources, discovery, fact-checking, clip selection, gates, rendering, voice, budgets and publication stay as they are.
- **What the homepage does.** It only reads the publication record (`07_PULSE_CHECK_CONTRACT.md`), exactly as D did.
- **A later, separately authorised video brand migration** could use:
  - GPT V2's watermark;
  - the dimensional signature;
  - the archived cinematic outros (`brand/motion/outro/`): the 9:16 and 16:9 masters, with the normalisation spec in its `METADATA.md`;
  - the banner and avatar files.
- **When.** That migration comes **after the current pipeline acceptance milestone**. Until then both outro masters stay archived, not integrated.
- **Lower thirds.** The two creative references (`brand/motion/lower_thirds/`) follow the same milestone and a separate authorisation. Before production:
  - production resolution;
  - a placement clear of mobile interface zones and of captions;
  - the canonical vector heartbeat;
  - pipeline-rendered live text (`METADATA.md` there).
- **No change to the active Pulse Check pipeline.**
- **Observations for it** (`brand/motion/outro/METADATA.md`). They are recorded only; the asset is not altered:
  - true peak −0.1 dBTP (9:16) and −0.5 dBTP (16:9), against the pipeline's −1.5 dBTP target;
  - ~~an end card that differs from the locked lockup and typography;~~ **amended 17:49 ET (owner + GPT):** the end card's stacked cinematic wordmark and italic tagline are named motion-identity exceptions. Keep them, and do not composite the web lockup or Space Grotesk over the end card. "The future is happening." is the preferred sole tagline for future cinematic outro derivatives;
  - an embedded generator label to confirm.

## 4. Suggested order (each step separately authorised and reversible)

1. Brand approval: **done 2026-11-25** (identity locked; typography approved at 12:47 ET). Next comes the consolidation pass (`FINAL_ASSET_MANIFEST.md` §7), separately authorised.
2. Assets only: favicon, manifest, Open Graph image and logo swap in `base.html` (§1.1 lines 6, 11–14, 28/32/69, 131, 370). New file names; the old files stay until caches expire.
3. Tokens: add the brand tokens to `pp-main.css`, map the old names, run `check_brand.py`, then capture visual QA of the top pages in both themes.
4. Homepage: E behind a flag, with the approved typography applied (`TYPOGRAPHY_RECOMMENDATION.md`), after the read APIs, `source_url`, verification records (badges only with a checked-claims record) and the Turnstile fix (`SECURITY_FLAG_TURNSTILE.md`). Hold back the newsletter form until then.
5. Book Terminal alignment (§2), then the social accounts (owner actions).

**Rollback at every step:** revert the template or CSS commit. Asset files are added under new names, so nothing has to be restored.
