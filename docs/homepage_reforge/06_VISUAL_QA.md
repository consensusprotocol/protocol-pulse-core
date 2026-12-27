# 06 — Visual QA: repeatable process, criteria, results, reviewer checklist

## 1. Tools (all in `docs/homepage_reforge/tools/`, no new dependencies)

| Tool | Purpose |
|---|---|
| `capture.py shoot` | Playwright (installed Chromium 145). For one URL, captures a viewport PNG and a full-page PNG at each viewport and records metrics in `screenshots/<name>/metrics.json`. |
| `capture.py sheets` | Contact sheets per viewport (`A|B|C` and `current|A|B|C`, viewport and full page). Every column is scaled to one width, so device proportions are preserved (390:844 stays 390:844). |
| `capture.py verify` | Re-opens every PNG listed in every `metrics.json` (recursively). Checks it exists, is non-blank (greyscale σ > 4) and has the expected pixel size. |
| `snapshot_feeds.py` | Read-only GET snapshot of site content for the localhost prototypes (no CORS on protocolpulse.io). Checks every image URL it keeps. |
| `build_prototypes.py` | Inlines `prototypes/_src/*` into the three self-contained `index.html` files. |
| `check_brand.py` | Fails on any colour literal in the banned hue band (170°–300°, sat ≥ 25 %): blue, cyan, purple. |
| `run_captures.sh` | The batch that produced every capture in §6 (production, A/B/C at all viewports, forced states, sheets, verify). |
| `qa_tables.py` | Builds the §6 and §7 tables and the `04_CONCEPTS.md` performance table from the recorded `metrics.json` files, so no number is typed by hand. |
| `cls_probe.py` | Loads one URL N times in a `capture.py` viewport and lists every layout shift with the nodes that moved; reports the worst CLS of N. Added in the resumed session (§6). |
| `prod_state_diff.py` | Read-only, unfiltered before/after proof for the production tree: git status, stash, worktrees, tmux, pip, HTTP. Every new path is listed with its creation time, so it can be attributed. |

## 2. Repeatable run

```bash
cd ~/worktrees/homepage-reforge/docs/homepage_reforge/tools
python3 snapshot_feeds.py                     # refresh site snapshot (optional)
python3 build_prototypes.py                   # rebuild A/B/C
tmux new-session -d -s homepage_preview 'cd ../prototypes && python3 -m http.server 5078 --bind 127.0.0.1'
python3 capture.py shoot --name current --url https://protocolpulse.io/
python3 capture.py shoot --name current --url https://protocolpulse.io/ --viewports mobile --throttle 4g
for n in A B C; do
  python3 capture.py shoot --name $n --url http://127.0.0.1:5078/$n/
  python3 capture.py shoot --name $n --url http://127.0.0.1:5078/$n/ --viewports mobile --throttle 4g
done
# forced states (mobile + desktop where useful)
python3 capture.py shoot --name A_mixed --url 'http://127.0.0.1:5078/A/?demo=mixed' --viewports mobile,desktop --out ../screenshots/states/A_mixed
#   … same for A_stale, A_unavailable, B_mixed, B_pulse_absent, C_returning, C_unavailable_absent
python3 capture.py sheets --sets 'A,B,C' 'current,A,B,C'
python3 capture.py verify
python3 check_brand.py
```

The exact batch used for the results below is `tools/run_captures.sh`. It was recovered from the interrupted session's scratchpad on 2026-11-24 (it had not been committed); its body is unchanged apart from a three-line provenance comment. Its output is in `screenshots/run_captures_log.txt` (`.txt` because `*.log` is git-ignored repo-wide). The batch was killed at 16:00 ET during the contact-sheet step, so that log ends after the last capture: 17 of the 20 contact sheets had been written and `verify` had not run. The resumed session rebuilt all 20 sheets from the same screenshots (the 17 came out byte-identical) and ran `verify` and `check_brand.py`: `screenshots/run_captures_resume_log.txt`.

## 3. Viewports

| Key | Size | DPR | Emulation | Required deliverable |
|---|---|---|---|---|
| `mobile` | 390 × 844 | 3 | iPhone UA (iOS 17.5 Safari), `is_mobile`, touch | **yes** |
| `se` | 375 × 667 | 2 | iPhone UA, `is_mobile`, touch | |
| `ipad` | 820 × 1180 | 2 | iPad UA, `is_mobile`, touch | |
| `desktop` | 1440 × 900 | 1 | desktop Chromium | **yes** |
| `desktop_xl` | 1920 × 1080 | 1 | desktop Chromium | |
| `mobile_4g` | 390 × 844 @3 | 3 | as `mobile` + CDP throttling: 60 ms RTT, 9 Mbps down, 1.5 Mbps up, CPU ×4 | |

Timezone `America/New_York` and locale `en-US` for every context, so ET rendering is exercised.

## 4. Method details (and why)

- **Fresh context per viewport.** Network caches are per-context, so every measured page loads every resource cold.
- **Warm-up page** per browser before measuring. The first page in a fresh Chromium pays ~0.5–1 s of process and font-enumeration cost (`LESSONS.md` L8).
- **Production analytics are stubbed.** Requests to `/api/track/pageview` and `/api/analytics/*` are answered locally with an empty 204 and listed under `stubbed_requests`, so QA visits never write to production analytics.
- **Measurement window.** Load, then a 4 s settle; then metrics and the viewport PNG.
  - LCP and CLS come from `PerformanceObserver` (buffered) installed before any page script. They are lab **proxies** for this window only, before any scroll.
  - FCP is the browser's `first-contentful-paint`.
  - Transferred bytes are Playwright's encoded body + headers per request.
- **Full-page capture.** Scroll in 85 %-viewport steps (fires lazy images and scroll-reveal), wait up to 15 s for `document.images` to complete, then capture.
  - Chromium cannot rasterise one surface taller than ~16k device px, so taller pages are captured at CSS scale; `metrics.json` records `scale`.
- **Overflow.** `scrollWidth − device width`, measured at settle **and** after the full scroll. `innerWidth` is not used: mobile emulation widens it to fit overflow (`LESSONS.md` L7).
- **Small touch targets** (touch viewports only): visible `a[href]`, `button`, `input`, `select`, `textarea`, `[role=button|tab]`, `summary` with a box under 44 CSS px in either dimension. Inline text links in running text are exempt (WCAG 2.5.8 inline exception).

## 5. Pass / fail criteria

| # | Criterion | Threshold | Applies to |
|---|---|---|---|
| Q1 | Console errors | 0 | all |
| Q2 | Uncaught page errors | 0 | all |
| Q3 | HTTP 4xx/5xx responses | 0 | all |
| Q4 | Horizontal overflow (settle and after scroll) | 0 px | all |
| Q5 | Touch targets < 44 px (non-inline) | 0 | touch viewports |
| Q6 | Screenshot checks | non-blank; viewport = w×DPR by h×DPR; full-page width = w×DPR (or w at CSS scale) | all |
| Q7 | FCP (skeleton visible) | ≤ 1.0 s | mobile, lab |
| Q8 | CLS proxy | < 0.10 | all |
| Q9 | Requests / transfer | ≤ 25 / ≤ 500 KB | prototypes, mobile |
| Q10 | Banned colours (`check_brand.py`) | 0 | prototypes |
| Q11 | Honesty (manual) | every number has a state + time; every snapshot / illustrative / placeholder element is labelled; no plausible fakes | prototypes |
| Q12 | Three states demonstrated | LIVE, STALE and UNAVAILABLE each visible in the `states/` captures | prototypes |

## 6. Results

| Target | Viewport | Q1 console | Q2 page errors | Q3 HTTP 4xx/5xx | Q4 overflow | Q5 taps<44 | Q6 screenshots | Q7 FCP ≤ 1 s (phones) | Q8 CLS < 0.1 | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| Production (current) | mobile | ❌ 3 | ❌ 1 | ❌ 3 | ✅ 0/0 | ❌ 29 | ✅ ok | ❌ 3172 ms | ✅ 0.0008 | FAIL |
| Production (current) | se | ❌ 2 | ❌ 1 | ❌ 2 | ✅ 0/0 | ❌ 29 | ✅ ok | ❌ 5600 ms | ✅ 0 | FAIL |
| Production (current) | ipad | ❌ 3 | ❌ 1 | ❌ 3 | ✅ 0/0 | ❌ 30 | ✅ ok | — | ✅ 0.011 | FAIL |
| Production (current) | desktop | ❌ 3 | ❌ 1 | ❌ 3 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0214 | FAIL |
| Production (current) | desktop_xl | ❌ 2 | ❌ 1 | ❌ 2 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0009 | FAIL |
| Production (current) | mobile_4g | ❌ 3 | ❌ 1 | ❌ 3 | ✅ 0/0 | ❌ 29 | ✅ ok | — | ✅ 0 | FAIL |
| A · Terminal | mobile | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 532 ms | ✅ 0.0592 | PASS |
| A · Terminal | se | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 332 ms | ✅ 0 | PASS |
| A · Terminal | ipad | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0.0043 | PASS |
| A · Terminal | desktop | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0223 | PASS |
| A · Terminal | desktop_xl | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0146 | PASS |
| A · Terminal | mobile_4g | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0.0288 | PASS |
| B · Newsroom | mobile | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 728 ms | ✅ 0 | PASS |
| B · Newsroom | se | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 368 ms | ✅ 0 | PASS |
| B · Newsroom | ipad | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0 | PASS |
| B · Newsroom | desktop | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0114 | PASS |
| B · Newsroom | desktop_xl | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.0066 | PASS |
| B · Newsroom | mobile_4g | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0 | PASS |
| C · Superapp | mobile | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 616 ms | ✅ 0.0005 | PASS |
| C · Superapp | se | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | ✅ 288 ms | ✅ 0.0002 | PASS |
| C · Superapp | ipad | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0.008 | PASS |
| C · Superapp | desktop | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.029 | PASS |
| C · Superapp | desktop_xl | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ n/a | ✅ ok | — | ✅ 0.03 | PASS |
| C · Superapp | mobile_4g | ✅ 0 | ✅ 0 | ✅ 0 | ✅ 0/0 | ✅ 0 | ✅ ok | — | ✅ 0.0167 | PASS |

**Q9 budget (prototypes, mobile 390):** A: 21 requests, 336 KB (✅); B: 23 requests, 360 KB (✅); C: 21 requests, 422 KB (✅).

**Forced states (Q12)** (`screenshots/states/`):

| State capture | Viewport | Console errors | Overflow | Taps < 44 | Live / stale / unavailable shown |
|---|---|---|---|---|---|
| `A_mixed` | mobile | 0 | 0/0 px | 0 | see `A_mixed/mobile_viewport.png` |
| `A_mixed` | desktop | 0 | 0/0 px | n/a | see `A_mixed/desktop_viewport.png` |
| `A_stale` | mobile | 0 | 0/0 px | 0 | see `A_stale/mobile_viewport.png` |
| `A_unavailable` | mobile | 0 | 0/0 px | 0 | see `A_unavailable/mobile_viewport.png` |
| `B_mixed` | mobile | 0 | 0/0 px | 0 | see `B_mixed/mobile_viewport.png` |
| `B_mixed` | desktop | 0 | 0/0 px | n/a | see `B_mixed/desktop_viewport.png` |
| `B_pulse_absent` | mobile | 0 | 0/0 px | 0 | see `B_pulse_absent/mobile_viewport.png` |
| `B_pulse_absent` | desktop | 0 | 0/0 px | n/a | see `B_pulse_absent/desktop_viewport.png` |
| `C_returning` | mobile | 0 | 0/0 px | 0 | see `C_returning/mobile_viewport.png` |
| `C_returning` | desktop | 0 | 0/0 px | n/a | see `C_returning/desktop_viewport.png` |
| `C_unavailable_absent` | mobile | 0 | 0/0 px | 0 | see `C_unavailable_absent/mobile_viewport.png` |

### Resumed session (2026-11-24): render check, contact sheets, verify

The preview was restarted after the interruption, and A, B and C were captured again at the five viewports into the scratchpad, so that the committed 15:48–15:57 ET evidence above stays untouched. The metrics are committed in `evidence/resume_render_check/` (`capture_log.txt`, `{A,B,C}_metrics.json`). The PNGs of this check were not committed.

| Target | Viewport | Captured (ET) | Console errors | Page errors | HTTP ≥ 400 | Overflow (settle / after scroll) | Taps < 44 | CLS proxy | Requests | Transferred |
|---|---|---|---|---|---|---|---|---|---|---|
| A | mobile | 16:29:09 | 0 | 0 | 0 | 0 / 0 px | 0 | 0.0592 | 21 | 337 KB |
| A | se | 16:29:21 | 0 | 0 | 0 | 0 / 0 px | 0 | 0.0626 | 21 | 329 KB |
| A | ipad | 16:29:35 | 0 | 0 | 0 | 0 / 0 px | 0 | 0.2838 | 21 | 337 KB |
| A | desktop | 16:29:44 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0194 | 21 | 337 KB |
| A | desktop_xl | 16:29:54 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0185 | 21 | 338 KB |
| B | mobile | 16:30:14 | 0 | 0 | 0 | 0 / 0 px | 0 | 0 | 23 | 362 KB |
| B | se | 16:30:29 | 0 | 0 | 0 | 0 / 0 px | 0 | 0 | 23 | 362 KB |
| B | ipad | 16:30:46 | 0 | 0 | 0 | 0 / 0 px | 0 | 0 | 23 | 362 KB |
| B | desktop | 16:30:59 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0115 | 23 | 362 KB |
| B | desktop_xl | 16:31:10 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0067 | 23 | 362 KB |
| C | mobile | 16:31:30 | 0 | 0 | 0 | 0 / 0 px | 0 | 0.0011 | 21 | 424 KB |
| C | se | 16:31:44 | 0 | 0 | 0 | 0 / 0 px | 0 | 0.0013 | 21 | 424 KB |
| C | ipad | 16:32:00 | 0 | 0 | 0 | 0 / 0 px | 0 | 0 | 21 | 424 KB |
| C | desktop | 16:32:10 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0323 | 21 | 423 KB |
| C | desktop_xl | 16:32:21 | 0 | 0 | 0 | 0 / 0 px | n/a | 0.0318 | 21 | 423 KB |

- **Q1–Q6: pass** on all 15 runs.
- **Q8 (CLS): one failure.** A on iPad measured CLS 0.2838 in this check, against 0.0043 in the 15:50 ET batch.
  - The single shift's source is not recorded by `capture.py`. `tools/cls_probe.py` was added to name the nodes that move.
  - Across 15 further loads of A at iPad size (`evidence/resume_render_check/cls_probe_A_ipad.txt`), the worst CLS was 0.0489. The recurring 0.0489 shift (3 of 15 loads) moves the second instrument row and the column grid up 6 px at 0.7–0.9 s.
  - **Likely cause (UNVERIFIED):** in the ≤ 900 px layout the price cell has no reserved height (`prototypes/_src/A.html:146`; compare the reservations at `:149`).
  - A single CLS sample per viewport is therefore not a reliable gate. The D brief (`08`) gates on the worst of several loads.
- **Contact sheets:** 20 built. The 3 missing at the interruption are now present, and the other 17 were rebuilt byte-identical.
- **`capture.py verify`:** PASS (70 screenshot checks).
- **`check_brand.py`:** PASS.
- **Log:** `screenshots/run_captures_resume_log.txt`.

## 7. Contact sheets

| Sheet | Size (px) |
|---|---|
| `screenshots/contact/desktop_full__A_B_C.png` | 2256 × 1906 |
| `screenshots/contact/desktop_full__current_A_B_C.png` | 3000 × 3761 |
| `screenshots/contact/desktop_viewport__A_B_C.png` | 2976 × 688 |
| `screenshots/contact/desktop_viewport__current_A_B_C.png` | 3960 × 688 |
| `screenshots/contact/desktop_xl_full__A_B_C.png` | 2256 × 1451 |
| `screenshots/contact/desktop_xl_full__current_A_B_C.png` | 3000 × 2876 |
| `screenshots/contact/desktop_xl_viewport__A_B_C.png` | 2976 × 628 |
| `screenshots/contact/desktop_xl_viewport__current_A_B_C.png` | 3960 × 628 |
| `screenshots/contact/ipad_full__A_B_C.png` | 2256 × 4417 |
| `screenshots/contact/ipad_full__current_A_B_C.png` | 3000 × 7582 |
| `screenshots/contact/ipad_viewport__A_B_C.png` | 2556 × 1268 |
| `screenshots/contact/ipad_viewport__current_A_B_C.png` | 3400 × 1268 |
| `screenshots/contact/mobile_full__A_B_C.png` | 1851 × 7324 |
| `screenshots/contact/mobile_full__current_A_B_C.png` | 2460 × 14088 |
| `screenshots/contact/mobile_viewport__A_B_C.png` | 1851 × 1354 |
| `screenshots/contact/mobile_viewport__current_A_B_C.png` | 2460 × 1354 |
| `screenshots/contact/se_full__A_B_C.png` | 1785 × 7375 |
| `screenshots/contact/se_full__current_A_B_C.png` | 2372 × 14088 |
| `screenshots/contact/se_viewport__A_B_C.png` | 1785 × 1089 |
| `screenshots/contact/se_viewport__current_A_B_C.png` | 2372 × 1089 |

## 8. Review checklist for GPT, Grok and Gemini

Please review the **contact sheets first** (real device proportions), then open individual screenshots. Answer each item with PASS / FAIL / COMMENT and cite the file.

**Honesty and data**
1. Find any number, headline or thumbnail that is neither live-with-time nor labelled SNAPSHOT / ILLUSTRATIVE / PLACEHOLDER.
2. In `states/A_mixed`, `states/B_mixed`, `states/A_stale` and `states/A_unavailable`: are LIVE, STALE and UNAVAILABLE each unmistakable at a glance, including in greyscale?
3. In `states/B_pulse_absent` and `states/C_unavailable_absent`: does the ABSENT Pulse Check state read as deliberate rather than broken?

**Hierarchy and composition**
4. For each direction, what does a first-time visitor understand in 5 seconds on `mobile_viewport.png`?
5. Is Pulse Check a centrepiece in each direction? Rank A/B/C for Pulse Check prominence and say whether that is right for the brand.
6. Are desktop and mobile genuinely different compositions in each direction, rather than a shrunk desktop?

**Brand**
7. Is red used as signal and structure, not wallpaper? Flag any element that feels like a red wash.
8. Typography: is the hierarchy (thesis, section heads, headlines, data) consistent and premium? Name the weakest typographic moment per direction.

**Mobile quality**
9. Thumb reach: are primary actions in the lower two-thirds? Is the tab bar clear and are its labels right (Home / News / Intel / Media / Books)?
10. Anything that would feel non-native on iOS (spacing, tap targets, scroll behaviour)?

**Risk**
11. Which direction is most fragile when the data layer degrades (`?demo=unavailable`)?
12. One change per direction that would most improve it.

## 9. Known limits of this QA

- Chromium emulation only: no real iOS Safari, Android or desktop Safari/Firefox runs, and no screen reader pass.
- Lab network on the same LAN as the server: production timings include Cloudflare and origin variance (TTFB 104–1,135 ms across baseline runs), so compare bytes and requests more than milliseconds.
- Prototypes are served by `python3 -m http.server` (no compression); production is gzip/br through Cloudflare. Prototype byte counts are therefore pessimistic for HTML.
- Network data in the prototypes is live, so values differ from shot to shot. Site content is a fixed snapshot (`prototypes/_data/snapshot.json`).
