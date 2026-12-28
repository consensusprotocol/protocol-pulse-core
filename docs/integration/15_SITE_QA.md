# 15. Site QA of web-rc10

Tested: commit `689054e2b`, the code in the release files. Measured on 27 Dec 2026 between 23:06 and 23:55 ET, on an isolated copy of the site with a copy of the database and live market data. Production was only read.

**Result: every check of the brief passes.** About 2,700 page loads ended without an error, a contrast fault, a dead link of ours or a page that jumps. Small cosmetic points that stay open are in section 9. What was not tested is in section 10.

## 1. The criteria of the brief

| Criterion | Result | Measured |
|---|---|---|
| All 44 criteria of Prototype F on the homepage | **PASS** | 47 of 47: the 44, and three from the brief. Table: `15_HOME_CRITERIA.md` |
| Every public page at five sizes and in two themes | **PASS** | 91 pages, 375, 390, 820, 1440 and 1920 px, dark and light: 910 loads, 0 findings. `/contact` was tested on its own (dark, 390 and 1440 px), because its limit counts page views |
| Forced states: live, stale, unavailable | **PASS** | State engine 9 of 9. Every source down: 91 pages, 0 findings. A page left open for four days: 91 pages, 0 findings |
| Homepage on a phone under 400 KB | **PASS** | 317 KB light, 349 KB dark, fonts included, cold, read to the end |
| Every other page under 600 KB | **PASS** | Largest 499 KB (`/clips`), middle value 122 KB |
| Layout shift | **PASS** | Homepage 0.0009 at most (limit 0.05). All other pages 0.041 at most (limit 0.1) |
| No console, page or HTTP error | **PASS** | 0 in all loads |
| No dead link | **PASS** | 187 addresses of ours: 0 dead. Outside: section 6 |
| Contrast, focus, tap targets | **PASS** | Section 4 |
| Sitemap, robots, preview pictures | **PASS** | Section 6 |
| 404 and 500 pages | **PASS** | New design. They also appear when the database is down |
| No paid model on a page view | **PASS** | A test opens the pages and fails if any model is called |
| Nothing of the old look | **PASS** | No old red, no Bootstrap, no Font Awesome on any page |

**Pages wrapped only in the new frame: none.** Every public page was rebuilt. Admin pages keep their old look, as ordered.

## 2. More sizes and conditions

| Condition | Loads | Findings |
|---|---|---|
| Other windows: 320, 768, 844 x 390, 1024 x 700, 1100 x 600 | 455 | 0 |
| Text at double size, 390 px | 91 | 0 |
| Slower phone (9 Mbit/s, 60 ms delay, processor four times slower): 320, 390, 820, 1440 px | 364 | 0 |
| Read to the end at reading pace, 390 px, both themes | 182 | 0 |
| Signed in as a Commander: 13 pages, three sizes, both themes | 78 | 0 |
| Firefox 162: 14 pages at 1440 and 500 px | 28 | 0 |

In Firefox our checker remarked on the 36 px range buttons in the narrow window. That window had a mouse. With a mouse our rule is 24 px, by touch 44 px.

## 3. Weight and speed

Phone, dark theme, page read to the end. "Live today" was measured on the live site on 27 Dec between 23:40 and 23:44 ET, one visit per page, with the same program.

| Page | Live today | New design |
|---|---|---|
| Homepage | 347 KB, 14 requests | **340 KB**, 27 requests |
| News | 8,140 KB, 59 requests | **448 KB**, 28 requests |
| An article | 944 KB, 24 requests | **178 KB**, 12 requests |
| Terminal | 750 KB, 34 requests | **167 KB**, 14 requests |
| Media | 22,937 KB, 77 requests, 20 hosts | **414 KB**, 27 requests, 2 hosts |
| Books | 1,227 KB, 25 requests | **445 KB**, 37 requests |
| Charts | 657 KB, 23 requests | **172 KB**, 14 requests |
| Podcasts | 2,310 KB, 65 requests, 14 hosts | **392 KB**, 19 requests, 3 hosts |
| About | 633 KB, 19 requests | **125 KB**, 7 requests |
| Join | 639 KB, 19 requests | **96 KB**, 6 requests |

- **The homepage is not lighter than today's.** The homepage of the brief (3.5 MB, 62 requests, measured on 24 Nov) has been replaced on the live site since then. The new one weighs the same and carries live data, pictures and books.
- With the design off, web-rc10 shows web-rc9's homepage. That one weighs 1,024 KB, because it has a shelf of books.
- In the criteria run the homepage weighed 317 KB (light) and 349 KB (dark). Pictures and live data change a little from visit to visit.
- **First content on the slower phone:** 1.4 seconds in the middle, 2.6 seconds at worst.
- **Fonts** come from our own server: 84 to 116 KB on the homepage.

What else these ten live pages show today on a phone, all of it gone in the new design:
- Texts with too little contrast on eight pages, 8 to 32 on each.
- Tap targets that are too small on all ten, 6 to 20 on each.
- A page that jumps while it loads: Terminal 0.31, Join 0.24. The new design stays at or below 0.041 everywhere.

## 4. Accessibility

Target: WCAG 2.2 AA in both themes.

| Check | Result |
|---|---|
| Contrast | 99,466 texts measured, 0 below AA |
| Tab key | 91 pages at 390 and 1440 px: 9,348 stops, each with a visible ring and on screen; no control left out |
| Buttons pressed by key, up to three of each kind on a page | 1,161 presses: each does something, and the keyboard's place is never lost |
| Tap targets | 44 px by touch, on every page |
| Names | No control without a name. The spoken name contains the words the button shows |
| Headings, landmarks, pictures | One main heading per page, no level skipped, no picture without a description |
| Reduced motion | Respected. Without that setting, only placeholders move, until their number arrives |
| High contrast mode and print | Looked at on pictures |

All of this is judged by programs and by eye. Nobody has listened to the site with a screen reader yet.

## 5. Numbers and states

- Every live figure says where it comes from and when it was read. It is LIVE, STALE or UNAVAILABLE.
- The time of the source and the time of our last check are shown separately.
- With every source cut off, no page shows an old number as current, and none shows an empty panel that says LIVE.
- 66 chart views were redrawn, read out by arrow key and compared with their data: 0 faults.
- Consumer prices match the Bureau of Labor Statistics in 40 of 40 years. House prices match FRED.

## 6. Links, search engines and addresses

| Check | Result |
|---|---|
| Own addresses linked from any page | 187, 0 dead |
| Outside links | 453 on 177 hosts. One answers 404 to programs but opens in a browser (`application.meanwhile.bm`). 22 refuse programs. 10 were not opened on purpose, for example payment links |
| Every address the application knows, as visitor, free member and Commander | 0 findings, no error 500 |
| Old addresses that must lead on | 25 of 25 (`pages/old-addresses.md`) |
| Titles, descriptions, sitemap, robots, structured data, preview pictures | Final commit: 638 addresses, 0 findings. Complete run earlier the same evening: 1,092 addresses, 0 findings |

`/books` stays closed to search engines, as in web-rc9. That is a question for the owner (`REPORT.md`).

## 7. Tests

| Suite | Design off | Design on |
|---|---|---|
| web-rc9's own tests | 359 of 359 | 343 of 359 |
| Tests of the design | 631 of 631 | 631 of 631 |
| Drills with the release tool | 103 of 103 | |
| Rehearsal on copies of production's files | 28 of 28 | |
| Release commands (`ops/PACKAGE.md` in the release folder) | 182 of 182 | |
| Interruption drills of these commands | 380 of 380, and 32 of 32 with the real app | |

**The 16 that fail with the design on** look for the markup and the scripts of the old pages, which are not shown then. What still matters has its own tests for the new design: only published articles, fingerprinted files, no script from another server.

| File | Tests |
|---|---|
| `test_eligibility.py` | `test_published_only_eligibility`, six cases with "on" (`empty`, `draft_only`, `withdrawn`, `unknown`, `mixed`, `published_only`) |
| `test_phase0.py` | `test_pp26_pages_reference_hashed_assets`, for `/` and `/books` |
| `test_rc8_assets.py` | `test_flags_off_media_uses_the_vendored_copy` |
| `test_web1.py` | `test_media_v2_production_flag`, `test_articles_v2_production_flag`, `test_home_library_flag`, `test_terminal_flags_off_keeps_legacy_poller`, `test_terminal_commander_v2_shared_budget`, `test_terminal_adapters_against_server_payloads`, `test_terminal_contrast_only_with_commander_v2` |

- **`regression_test.sh` was not run.** It tests the video pipeline: graphics cards, voices, renders. For the website it only checks the syntax of four files, which our tests load anyway.
- **One oddity:** in about 250 test runs, two test processes ended with "terminate called without an active exception" after their tests had passed. One of them had the design off. The cause is not known.

## 8. Pictures

Home, article, Terminal, Media and Books, from the final commit:
[phone, dark](sheets/phone_dark.jpg) · [phone, light](sheets/phone_light.jpg) · [desktop, dark](sheets/desktop_dark.jpg) · [desktop, light](sheets/desktop_light.jpg)

On the long phone pictures the tab bar stands in the middle. That is how a whole page is photographed. On a phone it stays at the bottom.

## 9. Known, deferred

Cosmetic points, left as they are by the operator's order of 23:05 ET. None of them hides or falsifies a number.

1. **Network strip:** on some desktop widths the time of our last check has no room and is left out (seen at 901, 981 to 1060, and 1201 to 1280 px). The count of live, stale and unavailable readings stays, and so does the time in the list of sources.
2. **Books:** covers grow into their fixed frames as they load (0.041 on phones). Nothing around them moves.
3. **Homepage, returning visitors:** the line "Since …" and the marks for new reports appear after loading. How far they move the page was not measured.
4. **`/commander` at 820 px:** once moved by 0.06 when the font came late. Not seen again.
5. **Terminal, `/live` and `/mining` on phones:** a panel can be one line longer or shorter than its placeholder.
6. **`/charts` and `/curated-mining` on phones:** facts and results below the first screen push down what follows them.
7. **`/hud` at 320 px:** the dollar line under a fee takes two lines.
8. **Terminal at 320 px with double text:** the price is wider than its frame.
9. **Five grids** draw their lines in a way that shows a colored block if a row is not full. Their rows are always full today.
10. **Screen readers** can meet placeholder text for about a second before the first numbers arrive.
11. **Firefox without graphics acceleration** does not blur what lies behind the phone tab bar, so text shines through faintly.
12. **Our own tools:** `offline_qa.py`, `seo_qa.py`, `routes_qa.py`, `links_qa.py` and `charts_qa.py` have no test with planted faults. The page, homepage, state, keyboard and aging checks do. Each noticed its planted faults again tonight.

## 10. Not tested

- **Safari and real phones.** Only Chromium and, more briefly, Firefox. After the design goes live, look at five pages on an iPhone.
- **Real payments and real email.** The copy cannot do either.
- **Load.** The live server has four threads, as before.
- **The way through Cloudflare.** `scripts/release/check_live.py` checks it after the release.

## 11. Limits of the measurements

- Until about 22:20 ET our checker overlooked page jumps in the first half second, because Chrome marks them as caused by the visitor. The figures here are from after that repair.
- Checks named "earlier" were made on commits of the same evening. Everything else was repeated on `689054e2b`.
- The checkers are in `tests/release/qa/`. `DESIGN_SYSTEM.md` says how to run them.

## 12. Where the measurements are

On Ultron, in `/home/ultron/pp_f500_rc10_20261227/evidence/`. `qa/SHA256SUMS` lists the files of the first six rows.

| Check | File |
|---|---|
| Pages at five sizes | `qa/pages_375_390_820.json`, `qa/pages_1440_1920.json`, `qa/contact_page.json` |
| Other windows, double text, slower phone, read to the end | `qa/windows_*.json`, `qa/double_text.json`, `qa/slow_*.json`, `qa/phone_read_to_the_end.json` |
| Homepage criteria and forced states | `qa/homepage_*.json`, `qa/state_engine.log`, `qa/sources_down.json`, `qa/page_left_open.json` |
| Keyboard, charts, member pages, Firefox | `qa/tab_walk.json`, `qa/buttons_by_key.json`, `qa/charts.json`, `qa/member_pages.json`, `qa/firefox.log` |
| Links, addresses, search engines | `qa/links.json`, `qa/routes.json`, `qa/search_engines.json` |
| The live site today; tests; self-tests of the checkers | `qa/live_site_today.json`, `qa/regression_*.log`, `qa/selftest_*` |
| Drills, rehearsal, check against production | `drill.log`, `rehearsal.log`, `verify_production.log` |
| Release commands | `../ops/evidence/` |
