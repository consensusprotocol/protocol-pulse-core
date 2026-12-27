# 01 — Homepage Audit (read-only)

**Workstream:** Homepage Reforge v2 · **Branch:** `homepage-reforge` · **Audited commit:** `aff5e601b` (= production HEAD)
**Audit window:** 2026-11-24, 14:41–15:05 ET · **Method:** source reading with file:line evidence, live HTTP probes of production (GET only), Playwright measurement (Chromium 145, `tools/capture.py`), read-only SQLite queries (`mode=ro`).
**Nothing in production was modified.** Production analytics POSTs fired by the page during measurement were answered locally with an empty 204 and never reached the server (`metrics.json → stubbed_requests`).

---

## 0. Corrections to the pre-audit brief (read this first)

The brief's "verified pre-audit facts" describe the **retired** template tree. Production has served the repo-root `templates/` and `static/` trees since 2026-03-24.

| # | Brief said | Verified fact | Evidence |
|---|---|---|---|
| C1 | Template is `core/templates/index.html` (2,709 lines) extending `core/templates/base.html` (1,085) | Production renders **`templates/index.html` (1,355 lines)** extending **`templates/base.html` (725 lines)**. `core/templates/*` is not used by the running app. | `core/app.py:43` `template_folder=str(_core_dir.parent / "templates")`. Commit `59be4cf44` (2026-03-24): *"fix(site): point template+static to root dirs — was serving old site from core/templates"*. Live HTML contains `pp-homepage.css` and 36 `carousel` markers (root template only) and no Chart.js (core template only). |
| C2 | `core/static/` is served; root `static/` is legacy | **Inverted.** Root `static/` is served (`core/app.py:43` `static_folder=...parent / "static"`). `core/static/` is not served. | `GET /static/css/style.css` returns 89,370 B = `static/css/style.css`; `core/static/css/style.css` is 89,376 B. Same for `protocol-pulse-tokens.css` (4,649 vs 4,626 B). |
| C3 | base.html loads `style.css`, `coindesk-style.css`, `protocol-pulse-tokens.css`, `stealth-alpha.css`, `main.js`, `coindesk.js`, sw | Production base loads Google Fonts (Inter + JetBrains Mono), Bootstrap 5.3.0 CSS + JS bundle, Font Awesome 6.4.0, `pp-main.css`, `pp-style.css`, `pp-coindesk.css`, `pp-fixes.css`, `pp-homepage.css`, `stealth-alpha.css` (**only** for `operative_rank >= 3`), `main.js`, and registers `/static/sw.js`. It does **not** load `style.css`, `coindesk-style.css`, `protocol-pulse-tokens.css` or `coindesk.js`. | `templates/base.html:44-60,100,453-454,645` |
| C4 | `protocol-pulse-tokens.css` (4.6 KB) is "the real token file" | It is referenced only by `core/templates/base.html` (retired). The tokens production actually applies are the `:root` block of `static/css/pp-main.css:28-103`. There, `--pp-teal` is `#CC2222` (red: a teal→red find-and-replace artefact), and `--pp-nav-height`, `--pp-max-width` and `--pp-duration-normal` are each defined twice with different values. | `grep -rl protocol-pulse-tokens` → `core/templates/base.html` only |
| C5 | Homepage calls `/api/intelligence/signal`, `/api/network-data`, `/api/subscribe`, and mempool.space directly | Production calls: `/api/btc-price` (3× on load, then 4 timers), `/api/intelligence/signal/public`, `/api/intelligence/signal` (**402** every 60 s), `/api/media/telemetry`, `/api/sentiment` (**404**), `/api/market-dashboard/history?days=1` (**404**), `/api/proxy/bitnodes/snapshot` (2× duplicate), `/api/articles?limit=1`, `/api/articles/count`, `/static/data/pulse_check.json`, `api.alternative.me/fng` (third-party), `POST /api/track/pageview`. The newsletter posts to `/api/newsletter/subscribe`. The browser makes **no** direct mempool.space call (only a dns-prefetch at `base.html:41`). | `templates/index.html:226,536,805,859,875,910,933,965,1079,1096,1110,1134,1145,1167,1204`; Playwright request log |
| C6 | P0: `data/intelligence/latest_pulse_check.json` missing → embed "silently empty" | File absent: **confirmed**. But no template reads `latest_episode` (0 references in either tree), so `routes_pages.py:197-207` is dead code. The live embed reads `/static/data/pulse_check.json` (`index.html:536`). Its `video_id` has been `null` since `406037633` (2026-11-04, "placeholder … publisher fills on upload"), and nothing writes it. The page therefore falls back to playlist `PLQ4MjCv9OedqD_wCzKxCakoRPNUrEu2wq` (`index.html:534`), which YouTube reports as **"The playlist does not exist."** **Users see a 16:9 player reading "This video is unavailable"**, which is worse than empty. | `screenshots/current/evidence/pulse_check_embed_unavailable.png`; Playwright frame text "This video is unavailable"; youtube.com playlist page alert |
| C7 | `generate_todays_signal()` rotates five stale strings | **Confirmed.** In addition, a sixth "dynamic" string is appended only when `NodeService` returns stats, and is shown only when `utcnow().hour % 6 == 5` (4 hours a day). Its own fallbacks are the same stale `'146.47 T'` / `'~977 EH/s'`. Captured at 14:5x ET: "Hashrate at ~977 EH/s … Current difficulty 146.47 T", while the same page's intel strip and mempool.space read **1,039 EH/s / 134.82 T**. | `core/routes_pages.py:223-251` (240-241, 250) |
| C8 | UserSegment bento ranking | `user_segment` has **0 rows** and the production template never renders `bento_articles` (0 references). Dead path that still runs a query per logged-in render. | `core/routes_pages.py:144-172`; SQLite `user_segment` count |
| C9 | Podcast featured 3 | `podcast` table has **0 rows**; `featured_podcasts` is not referenced by the production template. | `core/routes_pages.py:136` |

**Consequence for this workstream:** the shared-file list and any integration plan must name the **root** files (`templates/base.html`, `static/css/pp-*.css`, `static/js/main.js`, `static/sw.js`, `static/manifest.json`). The brief's `core/...` paths are the retired copies. Since 2026-03-24, sessions have kept editing `core/templates/index.html` (e.g. `b40632a71`, 2026-04-15, "replace orb barometer with mini signal terminal panel on homepage"). Those edits never reached users. Recorded in `LESSONS.md` (L1).

---

## 1. What production renders, top to bottom

Status legend: **WORKS** = live and correct · **BROKEN** = visibly fails · **FAKE** = invented or hardcoded number/label presented as live · **STALE** = real once, now wrong · **DEAD** = code that cannot run.

| Section | Source | Data | Status |
|---|---|---|---|
| Nav ticker (desktop) | `base.html:136-143,559-584` | `/api/btc-price` every 60 s | WORKS (hidden on mobile) |
| Hero "convergence score" spans | `index.html:69-76` | filled only by `static/js/signal_orb.js`, which the homepage does not load | DEAD (empty spans + ~20 px gap) |
| Hero H1 "The network doesn't lie…", subtitle, 2 CTAs | `index.html:86-104` | static marketing copy | WORKS (no intelligence above the fold on mobile) |
| Hero proof strip "1,300+ intelligence briefs" | `index.html:108` | hardcoded | FAKE: 3,822 published (`/api/articles/count`) |
| Hero BTC block + "LIVE" badge + sparkline | `index.html:128-148,959-1012,1108-1125` | price from `/api/btc-price`; sparkline from `/api/market-dashboard/history` → **404** → flat line | BROKEN sparkline under a "LIVE" badge; `index.html:1122` rewrites the change pill's class to a different BEM block |
| Signal panel (score, class, delta, component breakdown) | `index.html:170-229` | `/api/intelligence/signal/public` every 120 s | Score/class WORK; **component breakdown never renders**: `index.html:223` `typeof comps[k]==object` throws `ReferenceError: object is not defined` inside a promise; `.catch(function(){})` swallows it (verified: `#hp-components` has 0 children). "UPDATED HH:MM" is the browser's clock at fetch time, not the data's `computed_at`, and not ET (`:222`). "80 sources · 2-min refresh" is an unverified claim (`:179,:202`). |
| Intel strip (block, mempool fee, F&G, hashrate, halving, BTC) | `index.html:235-260,858-924` | `/api/media/telemetry`, alternative.me, `/api/btc-price` | WORKS, but no timestamps and no stale handling |
| Today's Signal | `index.html:265-279` ← `routes_pages.py:223-251` | hardcoded rotation | FAKE / STALE numbers (C7) |
| "Top Stories — Highest-signal intelligence" carousel | `index.html:284-337` ← `routes_pages.py:118-134` | `featured=0` for all 3,877 articles → importance fallback, where **every** non-null `importance_score` in 30 days is exactly 50 (478 rows) → effectively the newest 3 | MISLABELED ("highest-signal" is "newest"). Inactive slides' links stay focusable. Dots are `<div onclick>`, not keyboard-reachable. |
| Live proof strip (BTC, last brief ET, count) | `index.html:342-370,1131-1174` | APIs | WORKS (count overwrites the hardcoded 1,300 → the page shows 1,300+ and 3,822+ at once) |
| Stats counters 977 EH/s · 146 T · nodes · 24/7 | `index.html:377-394,1030-1054` | **hardcoded** `data-count="977"`, `"146"` with a count-up animation | FAKE (P0). Nodes from `/api/proxy/bitnodes/snapshot`, fetched twice (`:1075-1088` and `:1090-1106`). |
| Latest Intelligence grid + filter bar | `index.html:401-480` | 12 newest articles | Filters BROKEN: all 200 most recent articles have category `Bitcoin` → `cat_key='intel'` → Markets/Mining/Layer 2/Regulation/Macro each show **0 cards and no empty state** (verified). Every card shows "◆ Neutral" because `articles.sentiment` is NULL for all 3,822 published rows (FAKE label). 5 of the 12 current stories are not Bitcoin stories (OpenAI, Z.ai, Google AI, AI math…), all labelled `BITCOIN`. |
| Signal Intelligence teaser | `index.html:485-513,858-874,932-954` | `/api/intelligence/signal` → **402**; `/api/sentiment` → **404** | FAKE: "Dominant Narrative" shows the hardcoded fallback "Bitcoin fundamentals strong" (`:952`; a second fake list sits at `:866`). "Signal Score 11/100" is actually the Fear & Greed value from alternative.me (`:921`), while the signal panel above shows **59**. "Market Sentiment" stays empty. |
| Pulse Check | `index.html:517-553` | `/static/data/pulse_check.json` (video_id null) → dead playlist | BROKEN (C6). No date, duration or episode title (caption is the generic title). |
| Intelligence Tools grid (8 cards) | `index.html:555-620` | static | WORKS; 3 links are redirects (`/nostr-signal`→`/nostr`, `/network-health`→`/live`, `/intelligence`→`/terminal`) |
| Commander CTA "$29/mo" | `index.html:628-669` | static | WORKS |
| Newsletter | `index.html:671-686,1193-1216` | `POST /api/newsletter/subscribe` | Turnstile **sitekey is empty** in production (`data-sitekey=""`) → page error on every load. Server-side `verify_turnstile` **passes when the token is empty** (`core/routes_helpers.py:35-37`), so the captcha offers no protection. Error path writes to `#smsMsg`, which does not exist (`:1213`): failures are silent. |
| Pre-footer links | `index.html:689-708` | static | `/newsletter` → **404** (`:697,:704`) |
| Footer + mobile banner | `base.html:364-443,695-703` | static | Feed links `/feed`, `/feed/rss`, `/feed/atom`, `/feed/json` → **404** (`base.html:94-96,437`). Mobile banner "1,300+ briefs" hardcoded (`:699`). Halving clock uses a hardcoded date 2028-04-15 (`:589`) while the strip computes 504 days from block height. Malformed HTML: orphan `</a>` at `base.html:293-295` and `:700-702`. Empty `<li>` at `:397-399,:407,:410`. |
| Orb + "live intelligence feed" | `index.html:1240-1353` | `sovereign_orb.js` (21 KB) loaded; canvas `#sovereign-orb-canvas` and `#live-feed-inner` **do not exist** | DEAD. `bootOrb` polls 40× at 250 ms for a canvas that is never there. The dead feed contains a `Math.random()` "heartbeat" that invents hashrate, mempool and flow ticks (`:1337-1351`) and uses **banned colours** `#8b5cf6`, `#a855f7` (purple) and `#06b6d4` (cyan) (`:1313-1318,1342-1343`). Must not be resurrected. |
| Lazy video loader `ppLoadVideo` | `index.html:1017-1025` | attribute `data-video-url` never set | DEAD |
| SMS subscribe `smsSub` | `index.html:1218-1237` | no `#smsForm` in markup | DEAD |

---

## 2. P0 findings (credibility or visibly broken; fix before or with any redesign)

1. **P0-1 Hardcoded network statistics presented as live.** `index.html:379,383` (977 EH/s, 146 T, animated), `routes_pages.py:229-233,240-241` (Today's Signal). Live values at audit time: 1,039 EH/s, 134.82 T. The same page shows both numbers.
2. **P0-2 Pulse Check, the flagship, is a broken player.** `index.html:534-548` + `static/data/pulse_check.json` (null since 2026-11-04) + a nonexistent playlist. No producer writes any homepage-facing Pulse Check artifact (see `07_PULSE_CHECK_CONTRACT.md`).
3. **P0-3 Fabricated intelligence labels.** "Dominant Narrative: Bitcoin fundamentals strong" is a hardcoded fallback (`index.html:952`, also `:866-867`). The API's real `dominant_narrative` is the empty string. "Signal Score" displays the Fear & Greed index (`:921`). "◆ Neutral" is shown on every card from a NULL column (`:445-451`). "Top Stories / Highest-signal" are simply the newest three.
4. **P0-4 Silent failures on every page view.** 3 console errors (404 `/api/sentiment`, 404 `/api/market-dashboard/history`, 402 `/api/intelligence/signal`) and 1 uncaught page error (Turnstile empty sitekey), on all five viewports (`screenshots/current/metrics.json`). The signal component breakdown is dead due to a `ReferenceError` (`index.html:223`). Cause of the two 404s: both endpoints exist only in the **repo-root `routes.py` monolith** (`routes.py:8807`, `:11076`). The running app never imports that file: `core/app.py:295` `import routes` resolves to the 193-line blueprint registrar `core/routes.py`. The 2026-04-01 split (`f930adfd2`) did not carry them over.

## 3. P1 findings

1. **Cache and flash messages.** `index()` is cached 60 s per user (`routes_pages.py:115`, key `index_<user_id>` or `index_anon`, `routes_helpers.py:188-191`; SimpleCache per process, `core/app.py:27`). `templates/base.html:304-315` renders flash messages inside the cached body. `POST /newsletter/subscribe` (`routes_pages.py:1827-1846`) and the GHL fallback (`:2434`) flash and redirect to `/`. On a **cold** anonymous cache, one visitor's flash ("Successfully subscribed…" or an error) is baked into `index_anon` and shown to every anonymous visitor for up to 60 s. On a **warm** cache, the subscriber never sees their confirmation. *Code-path analysis; not exercised, since that would need a POST to production.* No CSRF token is rendered on the homepage, so no token leaks via the cache. For logged-in users the per-user key prevents cross-user leakage, but it multiplies cache entries (SimpleCache default threshold 500) and runs the bento/segment query per user.
2. **Weight.** 3.65 MB transferred on mobile, 62 requests, 11 hosts. 0.85 MB is YouTube player JS for a video that does not exist. 1.9 MB is Pexels images requested at `dpr=2&w=940` for ~330 px cards (one is a 2.5 MB PNG at source). A 93 KB PNG logo is shown at 36 px tall. 0.46 MB of fonts includes Font Awesome solid + brands (258 KB) for a handful of icons. Bootstrap 5.3 CSS + JS is loaded "for backward compat" (`base.html:49-50,453`).
3. **No honest data states.** No metric on the page has a timestamp, a stale state or an unavailable state. Failures render as "—", flat lines, hardcoded fallbacks or nothing.
4. **Mobile.** Above the fold on a 390×844 phone holds marketing copy and two buttons; no market data at all (the nav ticker is hidden on mobile). The page is 11,387 CSS px tall (13.5 screens). 29 touch targets are under 44 px (menu button 40×40, carousel arrows 40×40, filter chips 34 px tall, "FULL TERMINAL ↗" 15 px tall). A fixed "Join Commander" banner covers the bottom 46 px.
5. **Accessibility** (section 6): small red text fails AA, invisible keyboard focus on 19 of 30 sampled tab stops, carousel dots not keyboard-operable, hidden slides focusable, headings jump H2 → H6 in the footer, light mode renders the hero price unreadable.
6. **Dead links on the homepage:** `/newsletter`, `/feed`, `/feed/rss`, `/feed/atom`, `/feed/json`, `/developers` (command palette) all return 404.
7. **Editorial relevance:** 5 of the 12 newest "Bitcoin" stories are general AI/tech stories (`/api/articles?limit=12` at 14:5x ET). Category is `Bitcoin` for 200/200 recent articles, so no category taxonomy exists to drive labels such as "01 / MARKETS".

## 4. P2 findings

- `routes_pages.py:189-190` checks local header images with `os.path.exists(url.lstrip("/"))` relative to the process CWD (`core/`), i.e. against the **unserved** `core/static` tree. Valid root-static images can be replaced with the default header.
- `routes_pages.py:139` `price_service.get_prices()` can block an uncached render for up to 3 s (`requests.get(..., timeout=3)`, `core/services/price_service.py`), only to pick the CSS class of the 24 h change pill.
- Three to four concurrent `/api/btc-price` pollers on one page (`base.html:583-584`, `index.html:840-843,1110,1141-1142`) and two CTA click trackers (`base.html:706-722` and `index.html:1179-1191`), so every CTA click is counted twice.
- Comment/code drift: `index.html:839` says "30s delay", code waits 10 s.
- `--pp-*` token duplication and misnaming (`pp-main.css:38,77-81,95-100`). `#00d68f` is used for the "Intelligence" nav link (`base.html:148,155,229`) and `#00d4aa` for the up-sparkline (`index.html:977,1000`); both are blue-green, close to the banned cyan.
- Production YouTube error screen renders a purple radial glow inside the page (YouTube's own UI; disappears with P0-2).

---

## 5. Everything hardcoded or fake (complete list for the homepage)

| What | Where | Shown as | Truth |
|---|---|---|---|
| Hashrate 977 EH/s (counter) | `index.html:379` | live stat with count-up | 1,039 EH/s at audit time |
| Difficulty 146 T (counter) | `index.html:383` | live stat | 134.82 T |
| "~977 EH/s", "146.47 T" in Today's Signal (5 strings + fallbacks) | `routes_pages.py:229-233,240-241` | "Today's Signal" | stale |
| "1,300+ intelligence briefs" | `index.html:108`, `base.html:699`, `index.html:367` (initial) | social proof | 3,822 published |
| "Bitcoin fundamentals strong" (+ 4 more fallback narratives) | `index.html:866,952` | "Dominant Narrative" | API returns `""` |
| Signal score default 50 | `index.html:863` (`|| 50`) | "Signal Score" if API fails | invented |
| "Signal Score" = Fear & Greed value | `index.html:921` | signal score | mislabelled |
| "◆ Neutral" sentiment on every card | `index.html:445-451` | per-article sentiment | column NULL for all rows |
| "Top Stories — Highest-signal intelligence" | `index.html:290-291` | ranking claim | newest 3 (featured=0; importance all 50) |
| "80 sources · 2-min refresh", "Five live signal components synthesized from 80 sources" | `index.html:179,202` | methodology claim | unverified |
| "LIVE" badges (hero block, signal header) | `index.html:142-145,187` | live state | always shown, even with a flat 404 sparkline |
| "UPDATED HH:MM" | `index.html:222` | data time | browser clock at fetch, not ET, not data time |
| Halving date 2028-04-15 | `base.html:589` | countdown D:H:M | estimate shown to the minute |
| "24/7 Live Coverage" | `index.html:391` | stat | slogan in a stat slot |
| "X Spaces monitoring", "Daily Pulse Check", "24/7 signal engine" | `index.html:110-114` | proof strip | Daily Pulse Check currently has no playable episode on the homepage |
| "Welcome. Your first brief arrives tomorrow at 6:45 AM ET." | `index.html:1208` | promise after subscribe | not verified against the sender schedule |
| Random "heartbeat" ticks (hashrate ±4, mempool 29–32k, flows) | `index.html:1337-1351` | live feed (SIM) | `Math.random()`; currently dead because the element is missing |

---

## 6. Accessibility basics

Contrast (WCAG 2.x, computed; AA requires 4.5:1 for normal text, 3:1 for large text and UI components):

| Pair | Ratio | Verdict | Used for |
|---|---|---|---|
| `#CC0000` on `#000` | 3.57:1 | large text only | small red labels (`PP SIGNAL INTELLIGENCE` 0.65 rem, `FULL TERMINAL ↗` 0.58 rem) → **fail** at those sizes |
| `#dc2626` on `#000` | 4.35:1 | large text only | red text and badges |
| `#CC2222` on `#000` | 3.82:1 | large text only | Pulse Check caption 0.75 rem → **fail** |
| `#FF4444` on `#000` | 6.16:1 | AA | constitution's "Light Red": the accessible text red already in the brand |
| white on `#CC0000` | 5.89:1 | AA | primary buttons |
| `#888` on `#000` | 5.92:1 | AA | muted text |
| `#555` on `#000` | 2.82:1 | **fail** | `orb-thesis` |
| `#444` / `#333` on `#000` | 2.16 / 1.66:1 | **fail** | separators, feed timestamps |
| rgba(255,255,255,.45) on `#000` | 4.43:1 | large only | signal panel body copy (0.875 rem) → **fail** |
| rgba(255,255,255,.30) / .25 | 2.45 / 2.03:1 | **fail** | labels, footer meta |

Rule for the redesign: red is for **structure and fills** (rules, bars, dots, buttons). Small red **text** uses `#FF4444`-class values (≥ 4.5:1) or sits on red fills in white.

- **Focus:** in a 30-press Tab walk on desktop, **19 of 30** focused elements showed neither an outline (width 0 or `none`) nor a box-shadow: nav links, theme toggle, search, hero CTAs, carousel arrows, filter chips. The skip link exists (`base.html:106`) but uses `#0a0a0a` on `#CC0000` (3.57:1).
- **Keyboard:** carousel dots are `<div onclick>` with no role or tabindex (`index.html:331`). Links inside hidden carousel slides remain in the tab order (verified in the Tab walk).
- **Headings:** H1 → H2 … H3 → **H6 H6 H6** (footer headings, `base.html:392,405,416`): skipped levels.
- **Motion:** `prefers-reduced-motion` appears once (`pp-main.css`), and not in `pp-homepage.css` or the homepage's inline animations (count-ups, flashes, carousel autoplay every 5 s with no pause control except hover).
- **Light mode:** `localStorage pp-theme=light` turns the page light, but the hero price card keeps a dark background with dark text, so the price is unreadable. See `screenshots/current/evidence/light_mode_desktop.png`.

---

## 7. Performance baseline (Playwright, production, 2026-11-24)

Lab numbers from one machine on the LAN, through Cloudflare. TTFB varied 104–1,135 ms between runs, so treat single-run timings as ±1 s. Byte and request counts are stable.

| Run | TTFB | FCP | LCP proxy (element) | DCL | load | CLS proxy | requests | transferred | console errors | page errors | doc height | taps <44 px |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mobile (iPhone 390x844 @3x) | 757 ms | 2280 ms | 3216 ms (`p.pp-hero__subtitle.pp-animate-in`) | 3074 ms | 3222 ms | 0.0009 | 62 | 3.65 MB | 3 | 1 | 11,387 px | 29 |
| se (iPhone SE 375x667 @2x) | 383 ms | 1088 ms | 1664 ms (`p.pp-hero__subtitle.pp-animate-in`) | 1923 ms | 2002 ms | 0 | 61 | 3.65 MB | 3 | 1 | 11,498 px | 29 |
| ipad (iPad 820x1180 @2x) | 405 ms | 1460 ms | 2444 ms (`h1.pp-hero__title.pp-animate-in`) | 2315 ms | 2591 ms | 0.0298 | 60 | 3.65 MB | 3 | 1 | 8,535 px | 30 |
| desktop (Desktop 1440x900) | 1135 ms | 2364 ms | 3444 ms (`h1.pp-hero__title.pp-animate-in`) | 3688 ms | 4918 ms | 0.0038 | 62 | 3.74 MB | 3 | 1 | 7,346 px | n/a |
| desktop_xl (Desktop 1920x1080) | 104 ms | 1344 ms | 2356 ms (`h1.pp-hero__title.pp-animate-in`) | 2527 ms | 3782 ms | 0.0424 | 62 | 3.74 MB | 3 | 1 | 7,436 px | n/a |
| mobile_4g (iPhone 390x844 @3x, throttled 4G + 4x CPU) | 284 ms | 2024 ms | 2960 ms (`p.pp-hero__subtitle.pp-animate-in`) | 3686 ms | 4110 ms | 0.0009 | 62 | 3.80 MB | 3 | 1 | 11,387 px | 29 |

Mobile (390x844) bytes by type: image 1,955 KB, script 941 KB, font 460 KB, stylesheet 184 KB, document 100 KB, fetch 8 KB, xhr 1 KB.

Heaviest requests (mobile run):

| KB | type | URL |
|---|---|---|
| 499 | script | `https://www.youtube-nocookie.com/s/player/b485e332/player_embed_es6.vflset/en_US/base.js` |
| 352 | script | `https://www.youtube-nocookie.com/s/_/ytembeds/_/js/k=ytembeds.base.en_US.ePISCACLtdk.2021.O/am=AAAAAAAAABwAAAE` |
| 273 | image | `https://images.pexels.com/photos/32442906/pexels-photo-32442906.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=9` |
| 261 | image | `https://images.pexels.com/photos/6863278/pexels-photo-6863278.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940` |
| 245 | image | `https://images.pexels.com/photos/17504471/pexels-photo-17504471.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=9` |
| 184 | image | `https://images.pexels.com/photos/10410019/pexels-photo-10410019.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=9` |
| 176 | image | `https://images.pexels.com/photos/34166619/pexels-photo-34166619.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=9` |
| 161 | image | `https://images.pexels.com/photos/6686134/pexels-photo-6686134.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940` |
| 153 | image | `https://images.pexels.com/photos/29464866/pexels-photo-29464866.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=9` |
| 151 | font | `https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/webfonts/fa-solid-900.woff2` |
| 131 | image | `https://images.pexels.com/photos/8617727/pexels-photo-8617727.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940` |
| 129 | image | `https://images.pexels.com/photos/18068462/pexels-photo-18068462.png?auto=compress&cs=tinysrgb&dpr=2&h=650&w=94` |

Hosts contacted (mobile run, request count): protocolpulse.io 25, images.pexels.com 12, www.youtube-nocookie.com 10, fonts.gstatic.com 4, cdnjs.cloudflare.com 3, cdn.jsdelivr.net 2, challenges.cloudflare.com 2, fonts.googleapis.com 1, api.alternative.me 1, www.google.com 1, jnn-pa.googleapis.com 1.

Captured 2026-11-24 14:55:39 EST (first run) to 2026-11-24 14:57:20 EST (throttled run).

Screenshots (viewport + full page, all 5 viewports, plus the throttled mobile run): `screenshots/current/`. Full-page images at 2×/3× DPR exceed Chromium's ~16k-px surface limit, so they were captured at CSS scale (390/375/820 px wide); `metrics.json` records the scale per image.

---

## 8. Static trees and dead files

- **Served:** `static/` (repo root, 368 MB on disk), `templates/` (171 files). **Not served:** `core/static/` (68 MB), `core/templates/` (110 files).
- `static/css` files referenced by **no** template in either tree: `articles-terminal.css`, `light-mode-fix.css`, `pp-fix.css`, `pp-lightfix.css` (the three 1,370 B files are identical sizes), `media_unified.css`, `media_unified_v3.css`, `media_unified_v4.css`, `news-layout.css`, `oracle_widget.css`, `pp-core.css`, `pulse.css`. Referenced only by retired `core/templates`: `coindesk-style.css`, `protocol-pulse-tokens.css`. *"No template reference" is strong evidence, not proof: a JS or Python reference was not searched for every file.* Deletion is out of scope; listed for the integration branch.
- Repo-root `routes.py` (12,319 lines) is not imported by the running app (see P0-4). It still defines `/api/sentiment` and `/api/market-dashboard*`, which the homepage expects.

---

## 9. Prior attempts

### 9.1 `feature/session15-homepage` — merged; its structure is today's homepage, and its data has rotted
- **Tip `b96d8d006`** (2026-03-10 04:14, Sonnet 4.6), single commit: *"SESSION 15 — HOMEPAGE — world-class upgrade, live BTC hero, intel strip, carousel, filter grid"*. It touched `routes.py` (+16) and **root** `templates/index.html` (+1,053 / −219).
- **Reached production:** yes. `git rev-list aff5e601b..feature/session15-homepage` is empty (the tip is an ancestor of production), and `combo-letterbox-quoteonly-v2` is among the branches containing it. Its sections are still recognisable at `aff5e601b`: intel strip, BTC hero with count-up and sparkline, carousel, category filter with sentiment badges, Signal Intelligence teaser, pre-footer bar. The file has since changed by +566/−1,213 lines across 78 commits.
- **Why its improvements did not stick:**
  1. Its data sources died. `/api/sentiment` and `/api/market-dashboard/history` were not carried into the blueprints at the 2026-04-01 split (`f930adfd2`), so the teaser and sparkline fell back to hardcoded text and a flat line.
  2. It assumed data that never existed: per-article sentiment (column NULL), categories beyond `Bitcoin`, and a meaningful `importance_score` (all 50).
  3. No test or monitor watched the homepage's endpoints, so every failure was swallowed by `.catch(function(){})`.
- **Harvest:** the intel-strip idea (dense, mono, above the fold), the ET-formatted "last brief" timestamp (`index.html:1155`) and the category-filter concept, once a real taxonomy exists.

### 9.2 `feature/n15-homepage` — never merged; edited the tree that was about to be retired
- 77 commits on top of merge-base `729c0e5e3` (2026-03-09); 2,373 production commits are not on it. Local (`ac22b740c`) and `origin` (`cb49e6aac`) carry the same 77 commits with different hashes: the local copy was rewritten (`Former-commit-id:` trailers), consistent with the repo's LFS clean-up.
- The homepage commit `d9895eb02` / `a9c769180` (2026-03-11 00:45, Opus 4.6) *"homepage world-class upgrade — live price, intel strip, glassmorphic cards, glitch hero"* changed **only `core/templates/index.html`** (+969/−184): a `glitch-text` hero, a scrolling intel-strip ticker, "System Status", a volume signal **estimated from mempool count** (`volumeSignal`, an invented metric), and direct mempool.space / alternative.me calls. Nine minutes later came `3f46109a7` "register terminal_bp" and `ac22b740c` "revert: remove duplicate blueprint registrations (app.py handles this)".
- **Reached production:** no. `git branch -a --contains d9895eb02` lists only the n15 branches. `git log -S 'glitch-text'` on the production line finds nothing, and none of its marker strings (`glitch-text`, `intel-strip-track`, `hero-btc-price`, `System Status`, `volumeSignal`, `intel-feed-row`) exist at `aff5e601b` in either tree.
- **Why it did not stick:**
  1. It was a catch-all branch (658 files, +305k lines including TTS `.m4a` caches and scraper caches), not a mergeable homepage change.
  2. It edited `core/templates/index.html`. Thirteen days later production switched to root templates (`59be4cf44`), so even a merge would have been invisible.
  3. The blueprint registration it added was reverted the same night.
  4. The branch was abandoned. Its features are either banned now (glitch effects) or invented (mempool-derived "volume").
- **Harvest:** nothing to port as code. Lesson: one homepage change per branch, against the served tree, with a visual check of the live page.

### 9.3 Production "site rescue" passes (2026-11-04)
`d043146ac` (rescue pass 3, "Pulse Check cleanup"), `406037633` (data-driven embed + null placeholder JSON), `bfc37cdbb` ("homepage dead data fixed"). These swapped some fake data for live endpoints but left the Pulse Check feed without a producer, and left the counters, Today's Signal and teaser fallbacks in place.

---

## 10. Noticed in passing (outside homepage scope; flagged, not touched)

- `CONSTITUTION.md:71` contains the relay token in plain text in a tracked file. Recommend rotating it and moving it to the environment. (Value not reproduced here.)
- `core/app.py:46` and `core/routes_helpers.py:197` carry hardcoded fallback secrets for `SESSION_SECRET` and `JWT_SECRET_KEY`. They are safe only if production always sets the env vars. Not checked, because checking would require reading `.env`.
- `verify_turnstile` passes on an empty token (`core/routes_helpers.py:35-37`): every form "protected" by Turnstile accepts bots that omit the field.
- `/api/intelligence/signal` returns 402 "Lightning temporarily unavailable" to the homepage's own polling every 60 s.

---

## 11. Reproduce

```bash
cd ~/worktrees/homepage-reforge/docs/homepage_reforge/tools
python3 capture.py shoot --name current --url https://protocolpulse.io/
python3 capture.py shoot --name current --url https://protocolpulse.io/ --viewports mobile --throttle 4g
python3 capture.py verify
```
