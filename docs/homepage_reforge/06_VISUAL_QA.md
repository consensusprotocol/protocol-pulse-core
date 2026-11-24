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

The exact batch used for the results below is `tools/run_captures.sh`. Its full output is in `screenshots/run_captures.log`.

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

{{QA_RESULTS}}

## 7. Contact sheets

{{SHEETS}}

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
