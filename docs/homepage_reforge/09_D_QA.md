# 09 — Prototype D: QA against `08` §10

Generated 2026-11-24 18:10 EST by `tools/qa_d_report.py` from the recorded evidence. Every number below is read from a file named in its row.

**Build.** `prototypes/D/index.html` (79,988 bytes; last commit `770a90329`), built from `prototypes/_src/D.html` with the forked `core_d.css`, `core_d.js` and `icons_d.svg`.
- A, B and C were rebuilt and are byte-identical to the reviewed versions.
- Preview: `http://127.0.0.1:5078/D/`, localhost only.

**Result:** 21 of 21 acceptance criteria and D-checks pass.

## 1. Acceptance criteria (binding, carried from the audit; Amendment 3)

| ID | Criterion | Result | Measured | Evidence |
|---|---|---|---|---|
| AC1 | WCAG AA contrast on all text (small red included) | **PASS** | mobile: 159 of 165 text elements measured, 0 below AA, lowest 5th-percentile ratio 6.12:1; se: 159 of 165 text elements measured, 0 below AA, lowest 5th-percentile ratio 5.89:1; ipad: 159 of 165 text elements measured, 0 below AA, lowest 5th-percentile ratio 5.89:1; desktop: 187 of 190 text elements measured, 0 below AA, lowest 5th-percentile ratio 5.89:1; desktop_xl: 187 of 190 text elements measured, 0 below AA, lowest 5th-percentile ratio 5.89:1. Method: rendered pixels behind the glyphs (text on vs off), pass on the 5th percentile; the worst single pixel is in the JSON | `evidence/D/a11y_<viewport>.json` |
| AC2 | Visible focus on 100 % of tab stops | **PASS** | mobile: 48 of 48 stops visibly focused; se: 48 of 48 stops visibly focused; ipad: 48 of 48 stops visibly focused; desktop: 51 of 51 stops visibly focused; desktop_xl: 51 of 51 stops visibly focused | `evidence/D/a11y_<viewport>.json` |
| AC3 | Zero dead links (200, existing in-page anchor, or marked placeholder) | **PASS** | 46 unique links checked 2026-11-24 18:07:01 EST, 0 failing | `evidence/D/links.json` |
| AC4 | Every asset inline or tracked in git | **PASS** | assets: 3 local files, 3 tracked in git; icons inline; no untracked local asset | `evidence/D/assets.txt` |
| AC5 | Zero console and page errors at all 5 viewports (and mobile_4g) | **PASS** | mobile: 0 console, 0 page, 0 HTTP; se: 0 console, 0 page, 0 HTTP; ipad: 0 console, 0 page, 0 HTTP; desktop: 0 console, 0 page, 0 HTTP; desktop_xl: 0 console, 0 page, 0 HTTP; mobile_4g: 0 console, 0 page, 0 HTTP | `screenshots/D/metrics.json` |
| AC6 | Category filters populated from real data or absent | **PASS** | no filter UI in prototypes/D/index.html (absent) | `prototypes/D/index.html` |
| AC7 | Zero paid inference per request (prototype) | **PASS** | hosts contacted at load: 127.0.0.1:5078, fonts.googleapis.com, fonts.gstatic.com, i.ytimg.com, images.pexels.com, mempool.space. Integration trace of the services behind index() and the read APIs: NOT RUN (needed before integration). | `screenshots/D/metrics.json (hosts)` |
| AC8 | Initial mobile transfer under 400 KB (cold, video excluded) | **PASS** | 314.3 KB in 25 requests (mobile 390×844, cold; YouTube loads nothing before a click) | `screenshots/D/metrics.json (mobile)` |

## 2. D-specific checks (`08` §10, with the owner's amendments)

Assertions are in `evidence/D/state_checks.json`, one fresh browser context per case.

| ID | Check | Result | Measured |
|---|---|---|---|
| D-Q1 | Pulse Check states: LATEST only for an authorised episode ≤ 36 h; play for approved/stale/old only; no gate chips outside ?qa=gates; FIXTURE labelled | **PASS** | pulse=absent: LATEST=False, play=False, chips=0; pulse=approved: LATEST=True, play=True, chips=0; pulse=stale: LATEST=False, play=True, chips=0; pulse=old: LATEST=False, play=True, chips=0; pulse=pending: LATEST=False, play=False, chips=0; pulse=rejected: LATEST=False, play=False, chips=0; pulse=withdrawn: LATEST=False, play=False, chips=0; pulse=invalid: LATEST=False, play=False, chips=0; default: Watch CTA shown=False; qa=gates diagnostics table=True |
| D-Q2 | Only verified items featured | **PASS** | default: 'Latest reporting', 0 verified, 3 rows each marked; ?verify=fixture: 3 verified, 3 FIXTURE-labelled |
| D-Q3 | State colours: live green, stale amber, unavailable grey ring; no red dot | **PASS** | ?demo=mixed: 10 state dots across states ['live', 'stale', 'unavailable']; colour rule held for all: True; red dots: 0 |
| D-Q4 | Two times on every metric (source time or 'no timestamp', and the checked time) | **PASS** | 7 metric details; example: “BTC / USD — https://mempool.space/api/v1/prices — source time 18:05 ET — checked 18:06 ET” |
| D-Q5 | Monospace only for numeric data | **PASS** | 0 non-numeric monospace strings |
| D-Q6 | Mobile first screen: strip, two-line thesis, Pulse slot, and the brief's head above the tab bar | **PASS** | 390×844: strip {'top': 79, 'bottom': 146}, thesis {'top': 162, 'bottom': 224}, poster {'top': 240, 'bottom': 460}, brief head {'top': 609, 'bottom': 624}, first headline {'top': 646, 'bottom': 689}; tab bar starts at 780 |
| D-Q7 | Network below editorial on mobile | **PASS** | DOM order: {'devBeforeRiver': True, 'riverBeforeRail': True} |
| D-Q8 | Since You Were Here only with enough to say | **PASS** | sywh first visit: “”; sywh returning <30 min: “”; sywh returning 2 h (live): “Since 16:08 ET · 17 blocks found · BTC ▲ 0.7%”; sywh seeded (?demo=returning): “Since 15:33 ET · 17 blocks found · BTC ▲ 0.7%
QA seed: previous visit taken from the snaps”; sywh 2 h, metrics forced STALE: “Since 16:08 ET · nothing new to report yet” |
| D-Q9 | CLS worst of 3 loads < 0.05 at every viewport | **PASS** | mobile: worst 0.0 (0.0, 0.0, 0.0); se: worst 0.0 (0.0, 0.0, 0.0); ipad: worst 0.0 (0.0, 0.0, 0.0); desktop: worst 0.0039 (0.0026, 0.0039, 0.0031); desktop_xl: worst 0.0047 (0.0001, 0.0034, 0.0047) |
| D-Q10 | Red only on brand and warning elements | **PASS** | state dots: no red (D-Q3); red appears on the logo accent, section rules, the thesis second line and the primary CTA: manual review of the contact sheets |
| D-Q11 | Nav link set unchanged; books link only to Book Terminal routes | **PASS** | nav: shared chrome_top.html (same file as A/B/C); 6 shelf links: ['https://protocolpulse.io/media#books'] |
| D-Q12 | Eligibility: only items with all four recorded checks passing are shown | **PASS** | shown but not eligible: 0; ?qa=eligibility panel shown: True; screen: prototypes/_data/eligibility.json |
| D-Q13 | No workflow vocabulary in public states | **PASS** | cases with editorial/Telegram/authorisation/gate words outside ?qa=: 0 |

## 3. Measurements at the five viewports (and throttled mobile)

`screenshots/D/metrics.json`; Q1–Q8 as defined in `06_VISUAL_QA.md` §5:

| Viewport | Requests | Transferred | FCP | LCP | CLS | Console / page / HTTP errors | Overflow | Taps < 44 | Q1–Q8 |
|---|---|---|---|---|---|---|---|---|---|
| mobile | 25 | 314 KB | 580 ms | 580 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| se | 25 | 314 KB | 256 ms | 328 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| ipad | 25 | 314 KB | 464 ms | 756 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |
| desktop | 25 | 314 KB | 328 ms | 484 ms | 0.0031 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| desktop_xl | 25 | 314 KB | 560 ms | 1032 ms | 0.0058 | 0 / 0 / 0 | 0 / 0 px | n/a | **PASS** |
| mobile_4g | 25 | 314 KB | 868 ms | 1468 ms | 0 | 0 / 0 / 0 | 0 / 0 px | 0 | **PASS** |

## 4. Forced QA states

Each state is labelled on the page with a "QA STATE … (forced)" tag. Captured at mobile and desktop.

| State | Query | What it shows |
|---|---|---|
| no episode (true state) | none, or `?pulse=absent` | the polished "Our next Pulse Check is not yet available." card; no gate chips |
| authorised, fresh | `?pulse=approved` | a FIXTURE episode 2 h old: LATEST, play facade, ET date and duration |
| authorised, stale | `?pulse=stale` | a FIXTURE episode 50 h old: playable, "last authorised episode", **no LATEST** |
| authorised, old | `?pulse=old` | a FIXTURE episode 9 days old: shown dated; with `&verify=fixture`, the verified feature takes the slot |
| pending / rejected / withdrawn / invalid | `?pulse=pending` (or `rejected`, `withdrawn`, `invalid`) | the same as the true state: unavailable card, no play, no chips |
| all data unavailable | `?demo=unavailable` | every metric shows a grey ring and "unavailable", with no numbers |
| mixed data | `?demo=mixed` | live, stale (snapshot reading) and unavailable at once |
| stale data | `?demo=stale` | every metric from the 15:33 ET snapshot reading, amber |
| Since You Were Here populated | `?demo=returning` | the previous visit seeded from the snapshot (labelled QA seed) |
| gate diagnostics (internal) | `?qa=gates` | the internal table of the three gates for the current record |
| eligibility diagnostics (internal) | `?qa=eligibility` | E1–E4 per snapshot article, and whether it is shown |
| verified features | `?verify=fixture` | three FIXTURE verified developments with "Sources checked" badges |

| Forced state (query) | Viewport | Console / page / HTTP errors | Overflow | Taps < 44 | Screenshot |
|---|---|---|---|---|---|
| `D_all_unavailable` (`?demo=unavailable`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_all_unavailable/mobile_viewport.png` |
| `D_all_unavailable` (`?demo=unavailable`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_all_unavailable/desktop_viewport.png` |
| `D_authorized_fresh` (`?pulse=approved`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_authorized_fresh/mobile_viewport.png` |
| `D_authorized_fresh` (`?pulse=approved`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_authorized_fresh/desktop_viewport.png` |
| `D_eligibility` (`?qa=eligibility`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_eligibility/mobile_viewport.png` |
| `D_eligibility` (`?qa=eligibility`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_eligibility/desktop_viewport.png` |
| `D_gates_diagnostics` (`?qa=gates`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_gates_diagnostics/mobile_viewport.png` |
| `D_gates_diagnostics` (`?qa=gates`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_gates_diagnostics/desktop_viewport.png` |
| `D_mixed_data` (`?demo=mixed`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_mixed_data/mobile_viewport.png` |
| `D_mixed_data` (`?demo=mixed`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_mixed_data/desktop_viewport.png` |
| `D_no_episode` (`?pulse=absent`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_no_episode/mobile_viewport.png` |
| `D_no_episode` (`?pulse=absent`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_no_episode/desktop_viewport.png` |
| `D_old_episode` (`?pulse=old`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_old_episode/mobile_viewport.png` |
| `D_old_episode` (`?pulse=old`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_old_episode/desktop_viewport.png` |
| `D_stale_episode` (`?pulse=stale`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_stale_episode/mobile_viewport.png` |
| `D_stale_episode` (`?pulse=stale`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_stale_episode/desktop_viewport.png` |
| `D_sywh_populated` (`?demo=returning`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_sywh_populated/mobile_viewport.png` |
| `D_sywh_populated` (`?demo=returning`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_sywh_populated/desktop_viewport.png` |
| `D_verified_fixture` (`?verify=fixture`) | mobile | 0 / 0 / 0 | 0 / 0 px | 0 | `screenshots/states/D_verified_fixture/mobile_viewport.png` |
| `D_verified_fixture` (`?verify=fixture`) | desktop | 0 / 0 / 0 | 0 / 0 px | n/a | `screenshots/states/D_verified_fixture/desktop_viewport.png` |

## 5. Contact sheets

- `screenshots/contact/desktop_full__A_B_C_D.png`
- `screenshots/contact/desktop_full__current_B_D.png`
- `screenshots/contact/desktop_viewport__A_B_C_D.png`
- `screenshots/contact/desktop_viewport__current_B_D.png`
- `screenshots/contact/mobile_full__A_B_C_D.png`
- `screenshots/contact/mobile_full__current_B_D.png`
- `screenshots/contact/mobile_viewport__A_B_C_D.png`
- `screenshots/contact/mobile_viewport__current_B_D.png`

## 6. Evidence manifest (pilot of `EVIDENCE_RETENTION.md`)

`evidence/D/MANIFEST.json` covers 52 PNG files (50.1 MB). Each entry records SHA-256, size in bytes, pixel size and the capture metadata of its run. Tool: `tools/capture.py@daae26a41`.

## 7. Build decisions that differ from the letter of `08`

- **Strip:** "mined X min ago" appears in the Network Pulse block strip, not in the top strip. With it, the desktop strip wrapped to two lines and shifted the page (CLS 0.105, `cls_probe` during the build); without it, the strip is one line. The block's freshness is still shown next to the blocks and in "Sources & times".
- **Sources & times on mobile:** the panel sits at the top of the Network Pulse rail on mobile. In the strip it overflowed the 390 px width by 44 px.
- **Since You Were Here:** when a stored visit qualifies by age, the line's space is reserved at load, so returning visitors see no layout shift. If fewer than two live deltas arrive within 6 s, the line says "nothing new to report yet" instead of collapsing.
- **Fixes from this QA run:**
  - `scroll-padding` keeps keyboard focus clear of the sticky nav and the fixed tab bar (AC2 had failed on mobile and SE);
  - placeholder cover titles start below the PLACEHOLDER badge (contrast 1.3 where they overlapped);
  - the mobile unavailable-episode line is 19 px bold, which is WCAG large text (it measured 4.37 at 17 px over the poster glow);
  - 'previous edition' replaces 'last authorised episode' (D-Q13);
  - two hover colour rules were removed to keep the page HTML under 80 KB.
- **Eligibility check E1 in the prototype:** checks the Protocol Pulse article page the homepage links to. The cited source link needs `source_url` in the feed: integration item I1/I6 (`08` §6.5).

## 8. What this QA does not judge

- Chromium emulation only: no real iOS Safari, Android or screen-reader run.
- Contrast is measured on rendered pixels, against the worst background sample behind each text element. Text whose box never fits a viewport is counted as unmeasured.
- Network values are live, so they differ from shot to shot. Site content is the 15:33 ET snapshot.
- The integration-time trace for zero paid inference (AC7) has not been run. It needs the services behind the read APIs.
