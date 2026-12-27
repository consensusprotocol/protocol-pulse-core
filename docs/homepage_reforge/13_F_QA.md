# 13 — Prototype F: QA (E's 36 checks re-run on F, and F's own)

**Status: QA of the bounded implementation** (owner ruling 6, 2026-11-25).
- Generated 2026-11-25 18:06 EST by `tools/qa_f_report.py` from the recorded evidence. Every number below is read from a file named in its row.
- The state assertions are in `evidence/F/state_checks.json`: 35 cases, one fresh browser context each, with the colour scheme emulated per case, checked 2026-11-25 18:02:16 EST.

**Build.** `prototypes/F/index.html`: 109,256 bytes, last commit `b85806fa0`, plus the QA fixes of §9 (Evidence Strip spacing, no per-second rewrites), committed with this report: `index.html, F.html, core_f.css`.
- **Sources:** built from `prototypes/_src/F.html` with `core_f.css`, `core_f.js`, `icons_f.svg` and `chrome_{top,bottom}_f.html`, all derived from E's.
- **Assets:** `prototypes/F/assets/` holds byte copies of `brand/canonical`.
- **Unchanged:** A, B, C, D and E rebuild byte-identical, and E's sources and evidence are untouched.
- **Preview:** `http://127.0.0.1:5078/F/` (localhost only).

**Result: 44 of 44 checks pass.**

| Group | Passed |
|---|---|
| Acceptance criteria | 8/8 |
| D's checks | 13/13 |
| E's checks | 7/7 |
| Brand-kit checks, canonical kit | 8/8 |
| F's checks | 8/8 |

Forced-state captures: see §7.

## 1. Acceptance criteria, both themes

| ID | Criterion | Result | Measured | Evidence |
|---|---|---|---|---|
| AC1 | WCAG AA contrast on all text, dark and light surfaces | **PASS** | mobile dark: 173 of 190 measured, 0 below AA, lowest p05 5.25:1; se dark: 169 of 190 measured, 0 below AA, lowest p05 5.25:1; ipad dark: 172 of 190 measured, 0 below AA, lowest p05 5.25:1; desktop dark: 198 of 211 measured, 0 below AA, lowest p05 4.64:1; desktop_xl dark: 198 of 211 measured, 0 below AA, lowest p05 4.64:1; mobile light: 173 of 190 measured, 0 below AA, lowest p05 4.61:1; se light: 169 of 190 measured, 0 below AA, lowest p05 4.61:1; ipad light: 172 of 190 measured, 0 below AA, lowest p05 4.61:1; desktop light: 198 of 211 measured, 0 below AA, lowest p05 4.61:1; desktop_xl light: 198 of 211 measured, 0 below AA, lowest p05 4.61:1 | `evidence/F/a11y_<viewport>_<theme>.json` |
| AC2 | Visible focus on 100 % of tab stops, both themes | **PASS** | mobile dark: 46/46; se dark: 46/46; ipad dark: 46/46; desktop dark: 49/49; desktop_xl dark: 49/49; mobile light: 46/46; se light: 46/46; ipad light: 46/46; desktop light: 49/49; desktop_xl light: 49/49 | `evidence/F/a11y_<viewport>_<theme>.json` |
| AC3 | Zero dead links (200, existing in-page anchor, or marked placeholder) | **PASS** | 46 unique links checked 2026-11-25 17:55:05 EST, 0 failing | `evidence/F/links.json` |
| AC4 | Every asset inline or tracked in git | **PASS** | result: 12 local files, 12 tracked in git; no untracked local asset | `evidence/F/assets.txt` |
| AC5 | Zero console, page and HTTP errors at all 5 viewports and mobile_4g, both themes | **PASS** | dark mobile: 0/0/0; dark se: 0/0/0; dark ipad: 0/0/0; dark desktop: 0/0/0; dark desktop_xl: 0/0/0; dark mobile_4g: 0/0/0; light mobile: 0/0/0; light se: 0/0/0; light ipad: 0/0/0; light desktop: 0/0/0; light desktop_xl: 0/0/0; light mobile_4g: 0/0/0 (console / page / HTTP) | `screenshots/F_<theme>/metrics.json` |
| AC6 | Category filters populated from real data or absent | **PASS** | no filter UI in prototypes/F/index.html (absent) | `prototypes/F/index.html` |
| AC7 | Zero paid inference per request (prototype) | **PASS** | hosts contacted: 127.0.0.1:5078, fonts.googleapis.com, fonts.gstatic.com, i.ytimg.com, images.pexels.com, mempool.space. Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration; 14_INTEGRATION_PREREQUISITES.md). | `screenshots/F_<theme>/metrics.json (hosts)` |
| AC8 | Initial mobile transfer under 400 KB (cold, video excluded), both themes, display font included | **PASS** | dark: 311.5 KB in 24 requests, of which Space Grotesk 12.9 KB; light: 311.6 KB in 24 requests, of which Space Grotesk 12.9 KB (390×844, cold; counted through the full-page scroll, so lazy images are included) | `screenshots/F_<theme>/metrics.json (mobile)` |

## 2. D's checks, re-run on F

| ID | Check | Result | Measured |
|---|---|---|---|
| D-Q1 | Pulse Check states: LATEST only for an authorised episode ≤ 36 h; play for approved/stale/old only; no gate chips outside ?qa=gates; FIXTURE labelled; public fallback text | **PASS** | pulse=absent: LATEST=False, play=False, hero=False, chips=0; pulse=approved: LATEST=True, play=True, hero=True, chips=0; pulse=stale: LATEST=False, play=True, hero=True, chips=0; pulse=old: LATEST=False, play=True, hero=False, chips=0; pulse=pending: LATEST=False, play=False, hero=False, chips=0; pulse=rejected: LATEST=False, play=False, hero=False, chips=0; pulse=withdrawn: LATEST=False, play=False, hero=False, chips=0; pulse=invalid: LATEST=False, play=False, hero=False, chips=0; default: Watch CTA=False, “Our next Pulse Check is not yet available.” shown=True; ?qa=gates table=True |
| D-Q2 | Verified badge only with a verification record; every other item shown says “Not yet source-checked” (F: a record of checked claims; see F-Q4) | **PASS** | default: 7 items shown, all marked not yet source-checked: True, any badge: False; ?verify=fixture: lead=verified, 3 band items, 3 with a badge, 3 FIXTURE-labelled |
| D-Q3 | State colours: live green, stale gold, unavailable grey ring; no red or orange dot (per theme tokens) | **PASS** | demo=mixed|desktop|dark: 10 dots in states ['live', 'unavailable'], colour rule held: True, red or orange dots: 0; demo=mixed|mobile|light: 10 dots in states ['live', 'unavailable'], colour rule held: True, red or orange dots: 0; ni stale (2nd blocks poll fails)|desktop|dark: 10 dots in states ['live', 'stale'], colour rule held: True, red or orange dots: 0; states covered: ['live', 'stale', 'unavailable']. Method note: E checked the two ?demo=mixed cases only. Their stale metric comes from the 2026-11-24 15:33:14 EST snapshot, now past the 24 h expiry (it reads unavailable), so stale gold is checked on the forced-stale case |
| D-Q4 | Two times on every metric (source time or 'no timestamp', and the checked time) | **PASS** | 7 metric details; example: “BTC / USD — https://mempool.space/api/v1/prices — source time 17:55 ET — checked 17:58 ET” |
| D-Q5 | Monospace only for numeric data | **PASS** | 0 non-numeric monospace strings across 35 cases |
| D-Q6 | Mobile first screen: strip, one-line thesis and brand line, a lead headline (and on 390×844 the next band's head) above the tab bar; no Pulse Check panel when none is authorised | **PASS** | default|mobile|dark: thesis 162–191, brand line to 216, lead headline 292–344, band head 434–456, tab bar at 780, Pulse Check card in first screen: False; default|mobile|light: thesis 162–191, brand line to 216, lead headline 292–344, band head 434–456, tab bar at 780, Pulse Check card in first screen: False; default|se|dark: thesis 162–191, brand line to 216, lead headline 292–344, band head 434–456, tab bar at 603, Pulse Check card in first screen: False |
| D-Q7 | Network below editorial on mobile | **PASS** | DOM order: {'devBeforeRiver': True, 'riverBeforeRail': True} |
| D-Q8 | Since You Were Here only with enough to say | **PASS** | sywh first visit: “”; sywh returning <30 min: “”; sywh returning 2 h (live): “Since 16:00 ET · 171 blocks found · BTC ▲ 1.0%”; sywh seeded (?demo=returning): “Since Nov 24, 15:33 ET · 171 blocks found · BTC ▲ 1.0%
QA seed: previous visit taken from ”; sywh 2 h, metrics forced STALE: “Since 16:01 ET · nothing new to report yet” |
| D-Q9 | CLS worst of 3 loads < 0.05 at every viewport, both themes | **PASS** | mobile dark: 0.0; se dark: 0.0; ipad dark: 0.0; desktop dark: 0.0026; desktop_xl dark: 0.0012; mobile light: 0.0; se light: 0.0; ipad light: 0.0; desktop light: 0.0028; desktop_xl light: 0.0009 |
| D-Q10 | Red only for errors and negative states: no red element in any public or forced state | **PASS** | 35 cases, elements drawn in Signal Red or its derived variants: 0 |
| D-Q11 | Nav link set unchanged; books link only to Book Terminal routes | **PASS** | chrome_top_f.html / chrome_bottom_f.html link lists identical to the shared chrome: True; shelf links: ['https://protocolpulse.io/media#books'] |
| D-Q12 | Eligibility (E1–E4, unchanged from D): only items with all four recorded checks passing are shown | **PASS** | shown but not eligible: 0; ?qa=eligibility table shown: True; screen: prototypes/_data/eligibility.json |
| D-Q13 | No workflow vocabulary in public states (F adds: eligibility screen, P1, pipeline) | **PASS** | cases with editorial/Telegram/authorisation/gate/eligibility-screen/P1/pipeline words outside ?qa= and the fixture records: 0 |

## 3. E's checks, re-run on F

| ID | Check | Result | Measured |
|---|---|---|---|
| E-Q1 | Prominence (P1): no unverified consequential claim in the lead, the latest band or any first screen; the Coldcard theft headline never prominent | **PASS** | consequential-claim items in the snapshot: 4; found in lead or band: 0; in a first screen: 0 (all 35 cases); the Coldcard item appears only in: more reporting, collapsed |
| E-Q2 | Locked copy in every state: “The future is happening.” and “Money. Technology. Freedom.” | **PASS** | 35 cases; h1 values: ['The future is happening.'] |
| E-Q3 | Lead never manufactured: default = newest eligible item passing P1 (labelled not yet source-checked); no eligible item = the live network; authorised Pulse Check = hero | **PASS** | default: article “UniCredit's Bitcoin Bond: A Game of Patience in Italy”; ?lead=none: alt, article headlines in the lead: 0; ?pulse=approved: pulse, play in hero: True |
| E-Q4 | No oversized unavailable panel: with no authorised episode, Pulse Check is a single compact card outside the hero | **PASS** | default desktop: card height 74 px, in hero: False |
| E-Q5 | F's CSS colour tokens equal brand/tokens.json in both themes | **PASS** | 20 tokens × 2 themes compared; mismatches: 0 |
| E-Q6 | Favicon and app icons are the canonical kit's (F: transparent orange ICO 16 compact / 32-48 reinforced, apple-touch and manifest icons) | **PASS** | byte-identical to brand/canonical/web: {'favicon.ico': True, 'icon-180.png': True, 'icon-192.png': True, 'icon-512.png': True, 'icon-maskable-192.png': True, 'icon-maskable-512.png': True}; ICO frames [(16, 16), (32, 32), (48, 48)]; head links: ['icon assets/favicon.ico', 'apple-touch-icon assets/icon-180.png', 'manifest site.webmanifest', 'preload assets/space-grotesk-600-latin.woff2'] |
| E-Q7 | No implied verticals: Bitcoin is the only coverage area named; no section claims AI, energy or other desks; the non-Bitcoin snapshot stories stay hidden (E2) | **PASS** | section headings: ['Internal QA diagnostics (forced state, not public)', 'More reporting', 'Network Pulse', 'Original &amp; amplified', 'Recent reporting', 'Saved on this device', 'The Sovereign Library', 'Verification records']; headings naming another vertical: 0; standfirst names Bitcoin as the starting coverage: True |

## 4. Brand-kit checks, against the canonical kit (`brand/canonical/`)

| ID | Check | Result | Measured |
|---|---|---|---|
| B-1 | Heartbeat geometry: F's #i-logo, the canonical master and GPT V2's master are the same path, verbatim | **PASS** | page = canonical: True; canonical = GPT V2: True; GPT V2 master sha256 091021b30cadc165… |
| B-2 | Every canonical asset has its platform size: GPT V2's sizes where V2 ships the asset, PLATFORM_SPECS.md sizes otherwise | **PASS** | 63 assets at GPT V2's pixel sizes, mismatches 0; PLATFORM_SPECS sizes: {'x-profile-1024': True, 'youtube-profile-1024': True, 'facebook-profile-320': True, 'telegram-profile-1280': True, 'youtube-watermark-512': True}; Nostr 4:3 banner not generated (CONSOLIDATION_REPORT.md, open item) |
| B-3 | Contrast: every functional pairing in use meets its threshold, including the canonical banners' marks on their actual pixels | **PASS** | site pairs 22 of 22; banner marks 10 of 10 (ivory #C17003 minimum 3.14:1, no tint) |
| B-4 | Deterministic canonical kit: a fresh render matches canonical/MANIFEST.sha256 byte for byte | **PASS** | 115 files rendered, 115 in the manifest, 0 differ |
| B-5 | Manifest integrity: every listed canonical file on disk matches its sha256 | **PASS** | sha256sum -c over 115 entries: all OK |
| B-6 | Favicon: transparent orange; ICO holds 16, 32 and 48 px; 16 px compact, 32/48 px stroke 29, larger canonical 20 | **PASS** | ICO frames [(16, 16), (32, 32), (48, 48)]; transparent px 16: 188, 32: 810; strokes: 16 px compact 0.095 × size, ≤48 px 29, larger 20 |
| B-7 | Platform specs: every number traceable to an official page fetched 2026-11-25, or marked UNVERIFIED | **PASS** | 19 specs; UNVERIFIED: X Profile header, X Profile photo, X summary_large_image card image, Instagram Profile photo, TikTok Profile photo (brand/PLATFORM_SPECS.md) |
| B-8 | Provenance measured against the production mark (read-only): the canonical path is GPT V2's optical reconstruction of the production ribbon | **PASS** | peak 0.432 vs ribbon 0.413; trough 0.26 vs 0.22; peak position 0.502 vs 0.502; trough position 0.652 vs 0.658 (brand/COMPARE_metrics.json) |

## 5. F's own checks

| ID | Check | Result | Measured |
|---|---|---|---|
| F-Q1 | Typography as approved: Space Grotesk 600 (ss02 + ss03) for the hero, section heads and news headlines; Inter for interface and video titles; Fraunces for the Library; JetBrains Mono for figures; the approved tracking | **PASS** | Space Grotesk 600 loaded in 35 of 35 cases; role mismatches 0; desktop h1 53.28px at -1.27872px (−0.024 em), features "ss02", "ss03"; mobile h1 28px at -0.308px (−0.011 em); section heads 20px / 18px |
| F-Q2 | Signal Marker: at most three per page, only on Protocol Pulse's own output, aria-hidden, never a chart line, never animated | **PASS** | default: 3 on ['Recent reporting', 'Network Pulse', 'Pulse Check']; ?pulse=approved: ['Pulse Check · latest edition', 'Recent reporting', 'Network Pulse']; cases breaking the rule: 0 |
| F-Q3 | Evidence Strip under every headline: source · filed or published time ET · verification state · topic, in that order everywhere | **PASS** | 406 headlines checked across 35 cases (lead, bands, river, clips, Pulse Check, saved); missing or out of order: 0 |
| F-Q4 | Verification badge only with a record of checked claims, linked to it; a source URL alone gives no badge; absence stated neutrally; amber only for a record-supported update | **PASS** | badges by state: {'pulse=old&verify=fixture|desktop|dark': 4, 'verify=fixture|desktop|light': 4, 'verify=updated|desktop|dark': 4, 'verify=fixture|mobile|dark': 4}; every badge links to a record with complete claim rows: True; ?verify=url-only badges: 0; amber marks: 1, all on records: True |
| F-Q5 | Network Instrument: minutes between the last 12 blocks against the 10-minute target, from live mempool.space data; block time and polling time shown apart; honest LIVE, STALE and UNAVAILABLE | **PASS** | default|desktop|dark: 12 bars = the page's own intervals: True; block heights and times equal an independent mempool.space read for 13 overlapping blocks: True; LIVE; “Newest block 977,582, mined 3 min ago (block time, mempool.space)” / “checked 17:58:42 ET”; default|mobile|light: 12 bars = the page's own intervals: True; block heights and times equal an independent mempool.space read for 13 overlapping blocks: True; LIVE; “Newest block 977,582, mined 3 min ago (block time, mempool.space)” / “checked 17:58:37 ET”; default|desktop|light: 12 bars = the page's own intervals: True; block heights and times equal an independent mempool.space read for 13 overlapping blocks: True; LIVE; “Newest block 977,582, mined 3 min ago (block time, mempool.space)” / “checked 17:58:48 ET”; second poll failing: STALE, “stale · last update 18:01 ET”; ?demo=unavailable: UNAVAILABLE, 0 bars |
| F-Q6 | Canonical identity in the page: GPT V2 heartbeat and locked lockup inline, canonical favicon set, flat marks (no glow) | **PASS** | #i-logo = GPT V2 path: True; lockup glyph outlines from canonical/master/lockup-horizontal: True; icons byte-identical: True; ?pulse=approved poster mark filter: none, poster glow layer: none |
| F-Q7 | Display font delivery: one self-hosted Latin WOFF2 (600), OFL beside it, preloaded, font-display swap, metric-compatible fallback; Google Fonts only for Inter, Fraunces and JetBrains Mono | **PASS** | file 12,700 bytes, equal to the canonical subset: True; OFL beside it: True; preload: True; fallback size-adjust 101 %: True; Google font requests: 4 (Inter, Fraunces, JetBrains Mono) |
| F-Q8 | Animated-hero region reserved, not implemented: a fixed desktop slot holding the static canonical mark; hidden on phones; nothing animated | **PASS** | desktop: visible True, 118 × 86 px, animations False; phone: visible False; CLS covered by D-Q9 |

## 6. Measurements at the five viewports (and throttled mobile), both themes

**Source:** `screenshots/F_<theme>/metrics.json`. Q1–Q8 are as defined in `06_VISUAL_QA.md` §5. Transfer counts every request through the full-page scroll, so the display font and lazy images are included.

| Theme | Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |
|---|---|---|---|---|---|---|---|---|---|---|
| dark | mobile | 24 | 311.5 KB | 596 ms | 596 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | se | 24 | 311.6 KB | 392 ms | 796 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | ipad | 24 | 311.5 KB | 416 ms | 792 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | desktop | 25 | 320.5 KB | 444 ms | 816 ms | 0.0014 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| dark | desktop_xl | 25 | 320.4 KB | 368 ms | 768 ms | 0.0007 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| dark | mobile_4g | 24 | 311.5 KB | 1204 ms | 1960 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | mobile | 24 | 311.6 KB | 568 ms | 636 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | se | 24 | 311.6 KB | 396 ms | 696 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | ipad | 24 | 311.6 KB | 376 ms | 620 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | desktop | 25 | 320.5 KB | 460 ms | 880 ms | 0.0021 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| light | desktop_xl | 25 | 320.5 KB | 560 ms | 772 ms | 0.0011 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| light | mobile_4g | 24 | 311.5 KB | 996 ms | 1908 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |

## 7. Forced QA states, both themes

Each state is labelled on the page with a "QA STATE … (forced)" tag. F adds two states to E's:
- `?verify=updated`: a verified fixture whose record notes a change after filing, shown in amber;
- `?verify=url-only`: every item carries a source URL but no checked claims, so no badge appears and the records section explains why.

| Forced state | Query | Theme | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 |
|---|---|---|---|---|---|---|
| `F_all_unavailable` | `?demo=unavailable` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_all_unavailable` | `?demo=unavailable` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_all_unavailable` | `?demo=unavailable` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_all_unavailable` | `?demo=unavailable` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_authorized_fresh` | `?pulse=approved` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_authorized_fresh` | `?pulse=approved` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_authorized_fresh` | `?pulse=approved` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_authorized_fresh` | `?pulse=approved` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_eligibility` | `?qa=eligibility` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_eligibility` | `?qa=eligibility` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_eligibility` | `?qa=eligibility` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_eligibility` | `?qa=eligibility` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_gates_diagnostics` | `?qa=gates` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_gates_diagnostics` | `?qa=gates` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_gates_diagnostics` | `?qa=gates` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_gates_diagnostics` | `?qa=gates` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_mixed_data` | `?demo=mixed` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_mixed_data` | `?demo=mixed` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_mixed_data` | `?demo=mixed` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_mixed_data` | `?demo=mixed` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_no_episode` | `?pulse=absent` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_no_episode` | `?pulse=absent` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_no_episode` | `?pulse=absent` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_no_episode` | `?pulse=absent` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_no_lead` | `?lead=none` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_no_lead` | `?lead=none` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_no_lead` | `?lead=none` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_no_lead` | `?lead=none` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_old_episode` | `?pulse=old` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_old_episode` | `?pulse=old` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_old_episode` | `?pulse=old` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_old_episode` | `?pulse=old` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_stale_episode` | `?pulse=stale` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_stale_episode` | `?pulse=stale` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_stale_episode` | `?pulse=stale` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_stale_episode` | `?pulse=stale` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_sywh_populated` | `?demo=returning` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_sywh_populated` | `?demo=returning` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_sywh_populated` | `?demo=returning` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_sywh_populated` | `?demo=returning` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verified_fixture` | `?verify=fixture` | dark | mobile | 0 / 0 / 0 | 23 / 23 px | 4 |
| `F_verified_fixture` | `?verify=fixture` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verified_fixture` | `?verify=fixture` | light | mobile | 0 / 0 / 0 | 23 / 23 px | 4 |
| `F_verified_fixture` | `?verify=fixture` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verify_updated` | `?verify=updated` | dark | mobile | 0 / 0 / 0 | 23 / 23 px | 4 |
| `F_verify_updated` | `?verify=updated` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verify_updated` | `?verify=updated` | light | mobile | 0 / 0 / 0 | 23 / 23 px | 4 |
| `F_verify_updated` | `?verify=updated` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verify_url_only` | `?verify=url-only` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_verify_url_only` | `?verify=url-only` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `F_verify_url_only` | `?verify=url-only` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `F_verify_url_only` | `?verify=url-only` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |

## 8. Contact sheets (compact JPEG, committed) and evidence manifest

- `screenshots/contact_jpg/D_E_F__desktop_full.jpg`
- `screenshots/contact_jpg/D_E_F__desktop_viewport.jpg`
- `screenshots/contact_jpg/D_E_F__mobile_full.jpg`
- `screenshots/contact_jpg/D_E_F__mobile_viewport.jpg`
- `screenshots/contact_jpg/F_states__desktop_dark.jpg`
- `screenshots/contact_jpg/F_states__desktop_light.jpg`
- `screenshots/contact_jpg/F_states__mobile_dark.jpg`
- `screenshots/contact_jpg/F_states__mobile_light.jpg`
- `screenshots/contact_jpg/F_viewports__dark.jpg`
- `screenshots/contact_jpg/F_viewports__light.jpg`

**Full-resolution captures** stay local under:
- `screenshots/F_dark/`
- `screenshots/F_light/`
- `screenshots/states/F_*`

They are git-ignored (`EVIDENCE_RETENTION.md`). `evidence/F/MANIFEST.json` records 128 PNG files (94.4 MB) with SHA-256, pixel size and capture metadata (tool `tools/capture.py@6cf53c739`).

## 9. Remaining limitations

- **Verification.** No item in the snapshot has a verification record, so nothing on the default page carries a badge. The badge, the record link and the amber update mark exist only as labelled fixtures. A real verification-record store is an integration prerequisite (`14_INTEGRATION_PREREQUISITES.md`).
- **Data.** Site content is E's development snapshot of 2026-11-24 15:33 ET; network data is live. The lead and band reservations (CLS) were tuned with E's snapshot, and D-Q9 re-measures them for F.
- **Stale snapshot.** The stale-snapshot demo (`?demo=stale`) shows the block instrument as UNAVAILABLE, not STALE. Under E's unchanged freshness rule, block data older than 6 hours is unavailable, and the snapshot is a day old. STALE is shown with a forced failed refresh (F-Q5).
- **Fonts.** Inter, Fraunces and JetBrains Mono still come from Google Fonts, as in E. Self-hosting them is an integration task. Space Grotesk is self-hosted, as approved.
- **Inline marks.** Marks under 48 px use the canonical path at stroke 29, mirroring the approved favicon rule. Above that they use the canonical stroke 20.
- **D-Q3's evidence set.** `?demo=mixed` draws two metrics from E's snapshot of 2026-11-24 15:33:14 EST. After 24 hours the difficulty metric reads unavailable rather than stale, so that fixture alone no longer shows all three states; E's own check would now fail the same way. F's D-Q3 therefore adds the forced-stale case, which renders real stale dots, to E's two cases. The criterion is unchanged.
- **Link timeout in run 2.** Run 2's link check, at 2026-11-25 17:54:04 EST, reported 1 failure: a read timeout (25 s) on `https://protocolpulse.io/media#books`, the live site, and not an error status. That result is kept in `evidence/F/links_run2_timeout.json`. The full check was re-run at 2026-11-25 17:55:05 EST: 0 failures (AC3). Production response times are outside this assignment.
- **QA run 1 (kept in `evidence/F/run1_before_strip_fix/`).**
  - **What it found.** The first batch recorded 2 contrast readings below AA, all in a11y_mobile_light: {'a11y_mobile_light': [('Not yet source-checked', 2.15), ('BTC price 24 h ago — https://mempool.spa', 3.3)]}.
  - **Retest.** An immediate re-run of the same check on the same build measured 0 failures. The readings were intermittent.
  - **Diagnosis and fix.** Diagnosing them found a real defect. The Evidence Strip drew a separator dot at the start of a wrapped line, outside the text column. F now separates fields by space, as E's meta line did. The instrument's text is also no longer rewritten every second when unchanged.
  - **Rerun.** The whole batch was re-run on the final build, and every figure in this document comes from that run.
  - **Tool change.** `tools/a11y_check.py` now records each measured element's box and scroll position, so a future reading can be located.
- **Not judged:** Chromium emulation only (no real Safari, Android or screen reader); live network values differ between shots; the zero-inference trace of the production read APIs is an integration task.
