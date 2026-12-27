# 10 — Prototype E: QA (D's criteria re-run, light surfaces, brand kit)

Generated 2026-11-25 11:53 EST by `tools/qa_e_report.py` from the recorded evidence. Every number below is read from a file named in its row; the state assertions are in `evidence/E/state_checks.json` (31 cases, one fresh browser context each, colour scheme emulated per case, checked 2026-11-25 11:53:40 EST).

**Build.** `prototypes/E/index.html` (101,448 bytes; last commit `6cf53c739`), built from `prototypes/_src/E.html` with `core_e.css`, `core_e.js`, `icons_e.svg` and `chrome_{top,bottom}_e.html`. A, B, C and D rebuild byte-identical. Preview: `http://127.0.0.1:5078/E/` (localhost only); theme follows the OS setting, the toggle, or `?theme=light|dark`.

**Result: 36 of 36 checks pass** (8/8 acceptance criteria, 13/13 of D's checks re-run on E, 7/7 E checks, 8/8 brand-kit checks). Forced-state captures: all clean.

## 1. Acceptance criteria, both themes

| ID | Criterion | Result | Measured | Evidence |
|---|---|---|---|---|
| AC1 | WCAG AA contrast on all text, dark and light surfaces | **PASS** | mobile dark: 153 of 162 measured, 0 below AA, lowest p05 5.25:1; se dark: 149 of 162 measured, 0 below AA, lowest p05 5.25:1; ipad dark: 150 of 162 measured, 0 below AA, lowest p05 5.25:1; desktop dark: 174 of 183 measured, 0 below AA, lowest p05 4.64:1; desktop_xl dark: 174 of 183 measured, 0 below AA, lowest p05 4.64:1; mobile light: 153 of 162 measured, 0 below AA, lowest p05 4.61:1; se light: 149 of 162 measured, 0 below AA, lowest p05 4.61:1; ipad light: 150 of 162 measured, 0 below AA, lowest p05 4.61:1; desktop light: 174 of 183 measured, 0 below AA, lowest p05 4.61:1; desktop_xl light: 174 of 183 measured, 0 below AA, lowest p05 4.61:1 | `evidence/E/a11y_<viewport>_<theme>.json` |
| AC2 | Visible focus on 100 % of tab stops, both themes | **PASS** | mobile dark: 46/46; se dark: 46/46; ipad dark: 46/46; desktop dark: 49/49; desktop_xl dark: 49/49; mobile light: 46/46; se light: 46/46; ipad light: 46/46; desktop light: 49/49; desktop_xl light: 49/49 | `evidence/E/a11y_<viewport>_<theme>.json` |
| AC3 | Zero dead links (200, existing in-page anchor, or marked placeholder) | **PASS** | 46 unique links checked 2026-11-25 11:27:22 EST, 0 failing | `evidence/E/links.json` |
| AC4 | Every asset inline or tracked in git | **PASS** | result: 3 local files, 3 tracked in git; no untracked local asset | `evidence/E/assets.txt` |
| AC5 | Zero console and page errors at all 5 viewports and mobile_4g, both themes | **PASS** | dark mobile: 0/0/0; dark se: 0/0/0; dark ipad: 0/0/0; dark desktop: 0/0/0; dark desktop_xl: 0/0/0; dark mobile_4g: 0/0/0; light mobile: 0/0/0; light se: 0/0/0; light ipad: 0/0/0; light desktop: 0/0/0; light desktop_xl: 0/0/0; light mobile_4g: 0/0/0 (console / page / HTTP) | `screenshots/E_<theme>/metrics.json` |
| AC6 | Category filters populated from real data or absent | **PASS** | no filter UI in prototypes/E/index.html (absent) | `prototypes/E/index.html` |
| AC7 | Zero paid inference per request (prototype) | **PASS** | hosts contacted: 127.0.0.1:5078, fonts.googleapis.com, fonts.gstatic.com, i.ytimg.com, images.pexels.com, mempool.space. Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration). | `screenshots/E_<theme>/metrics.json (hosts)` |
| AC8 | Initial mobile transfer under 400 KB (cold, video excluded), both themes | **PASS** | dark: 291.0 KB in 23 requests; light: 291.1 KB in 23 requests (390×844, cold; counted through the full-page scroll, so lazy images are included) | `screenshots/E_<theme>/metrics.json (mobile)` |

**Light surfaces.** AC1 and AC2 were measured separately in each theme at every viewport. On the 390 px phone, the light theme measured 153 text elements with 0 below AA (lowest 5th-percentile ratio 4.61:1), the dark theme 153 with 0 (lowest 5.25:1). The token-level table for both surfaces is `brand/contrast.md`.

## 2. D's checks, re-run on E

| ID | Check | Result | Measured |
|---|---|---|---|
| D-Q1 | Pulse Check states: LATEST only for an authorised episode ≤ 36 h; play for approved/stale/old only; no gate chips outside ?qa=gates; FIXTURE labelled; public fallback text | **PASS** | pulse=absent: LATEST=False, play=False, hero=False, chips=0; pulse=approved: LATEST=True, play=True, hero=True, chips=0; pulse=stale: LATEST=False, play=True, hero=True, chips=0; pulse=old: LATEST=False, play=True, hero=False, chips=0; pulse=pending: LATEST=False, play=False, hero=False, chips=0; pulse=rejected: LATEST=False, play=False, hero=False, chips=0; pulse=withdrawn: LATEST=False, play=False, hero=False, chips=0; pulse=invalid: LATEST=False, play=False, hero=False, chips=0; default: Watch CTA=False, “Our next Pulse Check is not yet available.” shown=True; ?qa=gates table=True |
| D-Q2 | Verified badge only with a verification record; every other item shown says “Not yet source-checked” | **PASS** | default: 7 items shown, all marked not yet source-checked: True, any verified badge: False; ?verify=fixture: lead=verified, 3 verified band items, 3 FIXTURE-labelled |
| D-Q3 | State colours: live green, stale gold, unavailable grey ring; no red or orange dot (per theme tokens) | **PASS** | demo=mixed|desktop|dark: 10 dots in states ['live', 'stale', 'unavailable'], colour rule held: True, red or orange dots: 0; demo=mixed|mobile|light: 10 dots in states ['live', 'stale', 'unavailable'], colour rule held: True, red or orange dots: 0 |
| D-Q4 | Two times on every metric (source time or 'no timestamp', and the checked time) | **PASS** | 7 metric details; example: “BTC / USD — https://mempool.space/api/v1/prices — source time 11:45 ET — checked 11:51 ET” |
| D-Q5 | Monospace only for numeric data | **PASS** | 0 non-numeric monospace strings across 31 cases |
| D-Q6 | Mobile first screen: strip, one-line thesis and brand line, a lead headline (and on 390×844 the next band's head) above the tab bar; no Pulse Check panel when none is authorised | **PASS** | default|mobile|dark: thesis 162–191, brand line to 216, lead headline 292–344, band head 425, tab bar at 780, Pulse Check card in first screen: False; default|mobile|light: thesis 162–191, brand line to 216, lead headline 292–344, band head 425, tab bar at 780, Pulse Check card in first screen: False; default|se|dark: thesis 162–191, brand line to 216, lead headline 292–344, band head 425, tab bar at 603, Pulse Check card in first screen: False |
| D-Q7 | Network below editorial on mobile | **PASS** | DOM order: {'devBeforeRiver': True, 'riverBeforeRail': True} |
| D-Q8 | Since You Were Here only with enough to say | **PASS** | sywh first visit: “”; sywh returning <30 min: “”; sywh returning 2 h (live): “Since 09:53 ET · 127 blocks found · BTC ▼ 2.0%”; sywh seeded (?demo=returning): “Since Nov 24, 15:33 ET · 127 blocks found · BTC ▼ 2.3%
QA seed: previous visit taken from ”; sywh 2 h, metrics forced STALE: “Since 09:53 ET · nothing new to report yet” |
| D-Q9 | CLS worst of 3 loads < 0.05 at every viewport, both themes | **PASS** | mobile dark: 0.0; se dark: 0.0; ipad dark: 0.0001; desktop dark: 0.0022; desktop_xl dark: 0.0009; mobile light: 0.0; se light: 0.0; ipad light: 0.0; desktop light: 0.0017; desktop_xl light: 0.0011 |
| D-Q10 | Red only for errors and negative states: no red element in any public or forced state | **PASS** | 31 cases, elements drawn in Signal Red or its derived variants: 0 |
| D-Q11 | Nav link set unchanged; books link only to Book Terminal routes | **PASS** | chrome_top_e.html / chrome_bottom_e.html link lists identical to the shared chrome: True; shelf links: ['https://protocolpulse.io/media#books'] |
| D-Q12 | Eligibility (E1–E4, unchanged from D): only items with all four recorded checks passing are shown | **PASS** | shown but not eligible: 0; ?qa=eligibility table shown: True; screen: prototypes/_data/eligibility.json |
| D-Q13 | No workflow vocabulary in public states | **PASS** | cases with editorial/Telegram/authorisation/gate words outside ?qa=: 0 |

## 3. E's own checks

| ID | Check | Result | Measured |
|---|---|---|---|
| E-Q1 | Prominence (P1): no unverified consequential claim in the lead, the latest band or any first screen; the Coldcard theft headline never prominent | **PASS** | consequential-claim items in the snapshot: 4 (Coldcard's Weak Seeds Led to $242M Bitcoin The; DOJ Cracks Down on $1.1B Stolen USDC; North Korea's $247M Binance Heist Routed Throu; US Seeks to Recover $1.1B in Crypto Stolen in ); found in lead or band: 0; in a first screen: 0 (all 31 cases, five viewports, both themes); the Coldcard item appears only in: more reporting, collapsed |
| E-Q2 | Locked copy in every state: “The future is happening.” and “Money. Technology. Freedom.” | **PASS** | 31 cases; h1 values: ['The future is happening.'] |
| E-Q3 | Lead never manufactured: default = newest eligible item passing P1 (labelled not yet source-checked); no eligible item = the live network; authorised Pulse Check = hero | **PASS** | default: article “UniCredit's Bitcoin Bond: A Game of Patience in Italy”; ?lead=none: alt, article headlines in the lead: 0; ?pulse=approved: pulse, play in hero: True |
| E-Q4 | No oversized unavailable panel: with no authorised episode, Pulse Check is a single compact card outside the hero | **PASS** | default desktop: card height 74 px, in hero: False; mobile card top 2568 px (screen height 844) |
| E-Q5 | E's CSS colour tokens equal brand/tokens.json in both themes | **PASS** | 20 tokens × 2 themes compared; mismatches: 0 |
| E-Q6 | E's favicon is the kit's transparent orange SVG favicon (inline) | **PASS** | inline favicon equals brand/master/favicon.svg: True; stroke #F7931A; no background element: True |
| E-Q7 | No implied verticals: Bitcoin is the only coverage area named; no section claims AI, energy or other desks; the eight AI / non-Bitcoin snapshot stories stay hidden (E2) | **PASS** | section headings: ['Internal QA diagnostics (forced state, not public)', 'More reporting', 'Network Pulse', 'Original &amp; amplified', 'Recent reporting', 'Saved on this device', 'The Sovereign Library']; headings naming another vertical: 0; standfirst names Bitcoin as the starting coverage: True |

## 4. Brand-kit checks

| ID | Check | Result | Measured |
|---|---|---|---|
| B-1 | Heartbeat geometry: brand/master/heartbeat.svg is the prototypes' #i-logo path, verbatim | **PASS** | identical in icons.svg, icons_d.svg; master sha256 22bdcf1d5596b279…; drawn by eye on 2026-11-24, not traced (BRAND_GUIDELINES.md §1) |
| B-2 | Every export passes its platform check (size, bytes, format, transparency or opacity) | **PASS** | 62 of 62 (brand/kit.json) |
| B-3 | Contrast table: every functional pairing meets its WCAG threshold | **PASS** | 79 of 79 (brand/contrast.md) |
| B-4 | Deterministic export: a fresh render matches MANIFEST.sha256 byte for byte | **PASS** | 90 files rendered, 90 in the manifest, 0 differ |
| B-5 | Manifest integrity: every listed file on disk matches its sha256 | **PASS** | sha256sum -c over 90 entries: all OK |
| B-6 | Favicon: transparent orange; ICO holds 16, 32 and 48 px | **PASS** | favicon-16.png: [16, 16], transparent px 218; favicon-32.png: [32, 32], transparent px 906; favicon-48.png: [48, 48], transparent px 1975; favicon.ico: [48, 48], transparent px 1975, sizes [[16, 16], [32, 32], [48, 48]] |
| B-7 | Platform specs: every number traceable to an official page fetched 2026-11-25, or marked UNVERIFIED | **PASS** | 19 specs; UNVERIFIED: X Profile header, X Profile photo, X summary_large_image card image, Instagram Profile photo, TikTok Profile photo; PARTIAL: Telegram Channel / profile photo, Nostr (NIP-24) Profile banner (kind 0 "banner"), Nostr (NIP-01) Profile picture (kind 0 "picture"), Apple (Safari web apps) apple-touch-icon (brand/PLATFORM_SPECS.md) |
| B-8 | Provenance measured against the production marks (read-only) | **PASS** | ribbon overlap (ends and baseline aligned) 0.391, master peak-to-trough height 81 % of the ribbon's; favicon overlap 16/32/48 px: {'16': 0.66, '32': 0.567, '48': 0.539} |

## 5. Measurements at the five viewports (and throttled mobile), both themes

`screenshots/E_<theme>/metrics.json`; Q1–Q8 as defined in `06_VISUAL_QA.md` §5. Transfer counts every request through the full-page scroll.

| Theme | Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |
|---|---|---|---|---|---|---|---|---|---|---|
| dark | mobile | 23 | 291 KB | 588 ms | 724 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | se | 23 | 281 KB | 132 ms | 736 ms | 0.0004 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | ipad | 23 | 291 KB | 420 ms | 736 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| dark | desktop | 24 | 300 KB | 428 ms | 768 ms | 0.0022 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| dark | desktop_xl | 24 | 300 KB | 388 ms | 640 ms | 0.0008 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| dark | mobile_4g | 23 | 291 KB | 368 ms | 2008 ms | 0.0008 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | mobile | 23 | 291 KB | 712 ms | 860 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | se | 23 | 291 KB | 360 ms | 796 ms | 0.0004 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | ipad | 23 | 291 KB | 404 ms | 640 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| light | desktop | 24 | 300 KB | 444 ms | 800 ms | 0.002 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| light | desktop_xl | 24 | 300 KB | 508 ms | 812 ms | 0.001 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| light | mobile_4g | 23 | 291 KB | 412 ms | 1744 ms | 0.0008 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |

## 6. Forced QA states, both themes

Each state is labelled on the page with a "QA STATE … (forced)" tag. Captured at mobile and desktop in dark and light.

| State | Query | What it shows in E |
|---|---|---|
| no episode (true state) | none, or `?pulse=absent` | the lead is editorial; Pulse Check is one compact card under "Original & amplified": "Our next Pulse Check is not yet available." |
| authorised, fresh | `?pulse=approved` | FIXTURE episode 2 h old takes the hero: LATEST, play, ET date and duration; "Watch Pulse Check" appears |
| authorised, stale | `?pulse=stale` | FIXTURE episode 50 h old in the hero, "previous edition", no LATEST |
| authorised, old | `?pulse=old` | FIXTURE episode 9 days old: reduced to the compact card (previous edition, playable); the editorial lead keeps the hero |
| no eligible lead | `?lead=none` | "The network, right now": live block, fee, mempool and hashrate, and the sentence saying nothing cleared the checks |
| all data unavailable | `?demo=unavailable` | every metric shows a grey ring and "unavailable" |
| mixed data | `?demo=mixed` | live, stale and unavailable at once |
| Since You Were Here | `?demo=returning` | previous visit seeded from the snapshot (labelled QA seed) |
| gate diagnostics (internal) | `?qa=gates` | the three gates of the current record |
| verified features | `?verify=fixture` | a FIXTURE verified lead and three FIXTURE verified band items |
| eligibility diagnostics (internal) | `?qa=eligibility` | E1–E4 and P1 per snapshot article, and where each is placed |

| Forced state | Query | Theme | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 |
|---|---|---|---|---|---|---|
| `E_all_unavailable` | `?demo=unavailable` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_all_unavailable` | `?demo=unavailable` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_all_unavailable_` | `?demo=unavailable` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_all_unavailable_` | `?demo=unavailable` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_authorized_fresh` | `?pulse=approved` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_authorized_fresh` | `?pulse=approved` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_authorized_fresh_` | `?pulse=approved` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_authorized_fresh_` | `?pulse=approved` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_eligibility` | `?qa=eligibility` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_eligibility` | `?qa=eligibility` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_eligibility_` | `?qa=eligibility` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_eligibility_` | `?qa=eligibility` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_gates_diagnostics` | `?qa=gates` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_gates_diagnostics` | `?qa=gates` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_gates_diagnostics_` | `?qa=gates` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_gates_diagnostics_` | `?qa=gates` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_mixed_data` | `?demo=mixed` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_mixed_data` | `?demo=mixed` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_mixed_data_` | `?demo=mixed` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_mixed_data_` | `?demo=mixed` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_no_episode` | `?pulse=absent` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_no_episode` | `?pulse=absent` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_no_episode_` | `?pulse=absent` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_no_episode_` | `?pulse=absent` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_no_lead` | `?lead=none` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_no_lead` | `?lead=none` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_no_lead_` | `?lead=none` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_no_lead_` | `?lead=none` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_old_episode` | `?pulse=old` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_old_episode` | `?pulse=old` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_old_episode_` | `?pulse=old` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_old_episode_` | `?pulse=old` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_stale_episode` | `?pulse=stale` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_stale_episode` | `?pulse=stale` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_stale_episode_` | `?pulse=stale` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_stale_episode_` | `?pulse=stale` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_sywh_populated` | `?demo=returning` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_sywh_populated` | `?demo=returning` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_sywh_populated_` | `?demo=returning` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_sywh_populated_` | `?demo=returning` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_verified_fixture` | `?verify=fixture` | dark | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_verified_fixture` | `?verify=fixture` | dark | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |
| `E_verified_fixture_` | `?verify=fixture` | light | mobile | 0 / 0 / 0 | 0 / 0 px | 0 |
| `E_verified_fixture_` | `?verify=fixture` | light | desktop | 0 / 0 / 0 | 0 / 0 px | n/a |

## 7. Contact sheets (compact JPEG, committed) and evidence manifest

- `screenshots/contact_jpg/D_vs_E__desktop_full.jpg`
- `screenshots/contact_jpg/D_vs_E__desktop_viewport.jpg`
- `screenshots/contact_jpg/D_vs_E__mobile_full.jpg`
- `screenshots/contact_jpg/D_vs_E__mobile_viewport.jpg`
- `screenshots/contact_jpg/E_states__desktop_dark.jpg`
- `screenshots/contact_jpg/E_states__desktop_light.jpg`
- `screenshots/contact_jpg/E_states__mobile_dark.jpg`
- `screenshots/contact_jpg/E_states__mobile_light.jpg`
- `screenshots/contact_jpg/E_viewports__dark.jpg`
- `screenshots/contact_jpg/E_viewports__light.jpg`

Full-resolution captures stay local under `screenshots/E_dark/`, `screenshots/E_light/` and `screenshots/states/E_*` (git-ignored, `EVIDENCE_RETENTION.md`). `evidence/E/MANIFEST.json` records 112 PNG files (90.0 MB) with SHA-256, pixel size and capture metadata (tool `tools/capture.py@6cf53c739`).

## 8. Remaining limitations

- **Verification.** No item in the snapshot has a verification record, so nothing on the default page is verified. The lead is the newest eligible item that passes P1, labelled "Not yet source-checked". "Verified" states exist only as FIXTURE records.
- **P1 is a term screen.** It catches theft, hack, heist, exploit, fraud, seizure, lawsuit, insolvency, vulnerability and similar words in the headline and excerpt. It cannot judge claims phrased without those words, and it does not read the article body. A verification record is the real gate; P1 only keeps unverified allegations out of prominent slots.
- **Coldcard and the Binance heist.** Both pass D's eligibility screen (E1–E4), so E still shows them: in the lower "More reporting" list, collapsed behind "Show 2 reports with serious claims we have not yet checked", one click away and never in a first screen. D's eligibility screen itself is unchanged, as instructed. (The first QA run found them in the first screen of the 820 × 1180 iPad layout; collapsing them is the fix.)
- **Freshness clock.** The prototype judges the lead's 36-hour freshness against the snapshot's capture time (2026-11-24 15:33 ET), as production would against its own clock. Production must use the request time.
- **E1 checks the Protocol Pulse page, not the cited source.** The feed has no `source_url` yet. A Protocol Pulse URL is not evidence for its own claims (integration item I1/I6, `08` §6.5).
- **Images.** The feed's images are stock photographs chosen automatically and often unrelated to the story. E keeps them small, and the lead image is a thumbnail that phones do not load. Purposeful imagery needs editorial image selection.
- **AI and general-technology stories.** The snapshot holds seven non-Bitcoin stories (AI, tokenisation, prediction markets). They fail E2 and stay hidden. E does not reclassify them; covering those areas needs its own editorial rules and verification.
- **Fonts.** Fraunces comes from Google Fonts at a single static instance (opsz 36, wght 600, SOFT 0, WONK 0); the brand kit outlines the local file of the same family version. JetBrains Mono is requested as a subset of the digits and unit letters E shows. Integration should self-host both (`12_INTEGRATION_PROPOSAL.md`).
- **Layout reservations are tuned to the snapshot.** The lead (150 px on phones, 335 px on desktop) and the band (550 / 430 / 520 px) reserve the heights measured with this snapshot. Content of a different length can still shift the page a little. Production should reserve from the data it renders, or render the first screen on the server.
- **The contrast checker was corrected during this QA.** `tools/a11y_check.py` now re-reads positions at each scroll step, waits for in-view images, and skips an element at any step where a fixed bar covers it. The first light-theme run had reported two false failures: the clip tags, measured through the translucent tab bar (`LESSONS.md` L22). All ten runs above come from the corrected tool.
- **Not judged:** Chromium emulation only (no real Safari, Android or screen reader); live network values differ between shots; the zero-inference trace of the production read APIs is an integration task.
