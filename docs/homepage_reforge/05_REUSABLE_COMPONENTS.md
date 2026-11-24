# 05 — Reusable components: inventory and classification

**Scope:** what the homepage and the served site already have, classified for the rebuild, plus the new prototype parts that are worth keeping. Everything refers to the **served** tree (`templates/`, `static/`; see `01_AUDIT.md` C1–C3). Evidence is file:line at `aff5e601b`.

**Classes:**
- **FUNCTIONAL-REUSE:** works, keep as is.
- **REUSE-WITH-FIXES:** keep the idea or code after named fixes.
- **DEAD:** cannot run, or renders nothing.
- **REPLACE:** works but is wrong for the new homepage.

**Scope tag:**
- **BTC:** Bitcoin-specific, so a future vertical swaps it out.
- **GEN:** generic, so the same engine serves any vertical.

This is a document of interfaces, not a multi-tenant platform.

## 1. Homepage components (`templates/index.html`, `templates/base.html`)

| Component | Where | Data | Class | Scope | Evidence / notes |
|---|---|---|---|---|---|
| Global nav (desktop links + More dropdown) | `base.html:127-217` | static | REUSE-WITH-FIXES | GEN | Link set reused by all prototypes. Fixes: invisible focus on 19/30 tab stops (`01` §6); `#00d68f` link colour; orphan `</a>` at `:293-295`. **Shared file: coordinate.** |
| Nav BTC ticker | `base.html:136-143,559-584` | `/api/btc-price` / 60 s | REUSE-WITH-FIXES | BTC | Works; hidden on mobile; no timestamp or state. Should use the three-state model. |
| Mobile nav panel | `base.html:220-256` | static | REUSE-WITH-FIXES | GEN | Link set reused in the prototypes' bottom sheet; 34–40 px targets need 44 px. |
| Command palette (⌘K) | `base.html:261-298,512-557` | static list | REUSE-WITH-FIXES | GEN | Works; `/developers` → 404; malformed `Value Stream` item. |
| Flash messages | `base.html:304-315` | session | REUSE-WITH-FIXES | GEN | Rendered inside the cached homepage body: broadcast or swallow bug (`01` P1-1). |
| Footer + halving clock | `base.html:364-443,586-605` | hardcoded date | REUSE-WITH-FIXES | footer GEN / clock BTC | Empty `<li>` items; `/feed` 404; halving date hardcoded (`:589`) and disagrees with the block-based estimate. |
| Mobile "Join Commander" banner | `base.html:695-703` | hardcoded "1,300+ briefs" | REPLACE | GEN | Fake count; orphan `</a>`; covers the bottom 46 px. The prototypes' tab bar replaces it. |
| Theme toggle (light mode) | `base.html:197-200,457-478` | localStorage | REUSE-WITH-FIXES | GEN | Light mode breaks the hero price card (`screenshots/current/evidence/light_mode_desktop.png`). |
| Service worker | `static/sw.js` | none | FUNCTIONAL-REUSE | GEN | Pass-through; deletes caches; no client cache risk. |
| Pageview + CTA analytics | `base.html:651-665,705-723` + `index.html:1179-1191` | POST | REUSE-WITH-FIXES | GEN | CTA tracker runs twice, so every click is counted twice. Remove the homepage copy. |
| Hero (slogan H1, CTAs, proof strip, "New here?") | `index.html:59-155` | static + hardcoded "1,300+" | REPLACE | GEN | Marketing copy with no intelligence above the fold on mobile; fake count. |
| Convergence-score spans | `index.html:69-76` | needs `signal_orb.js` (not loaded) | DEAD | BTC | Always empty. |
| Hero BTC block + sparkline | `index.html:128-148,959-1012,1108-1125` | `/api/btc-price`, `/api/market-dashboard/history` (404) | REPLACE | BTC | Flat line under a LIVE badge; class-name clash at `:1122`. Replaced by the instrument rail. |
| Signal Intelligence panel | `index.html:170-229` | `/api/intelligence/signal/public` | REUSE-WITH-FIXES | BTC | Fix the `ReferenceError` at `:223`; show `computed_at` in ET instead of the browser clock; drop unverified "80 sources". Prototype A shows the corrected panel. |
| Intel strip (block, fee, F&G, hashrate, halving, BTC) | `index.html:235-260,858-924` | `/api/media/telemetry`, alternative.me | REUSE-WITH-FIXES | BTC | Concept kept (B's strip); needs states and timestamps; the browser call to alternative.me should go through the server. |
| Today's Signal | `index.html:265-279` ← `routes_pages.py:223-251` | hardcoded rotation | DEAD-on-arrival / REPLACE | BTC | P0 fake numbers. Delete. |
| Featured carousel "Top Stories" | `index.html:284-337,714-752` | newest 3 (labelled "highest-signal") | REPLACE | GEN | Misleading label; inaccessible dots; hidden slides focusable. The Intelligence Brief replaces it. |
| Live proof strip | `index.html:342-370,1131-1174` | APIs | REUSE-WITH-FIXES | GEN | The ET "last brief" timestamp logic (`:1144-1160`) is worth keeping. |
| Stats counters (977 / 146 / nodes / 24/7) | `index.html:375-396,1030-1054,1075-1106` | hardcoded + Bitnodes (~30 h old) | DEAD-on-arrival / REPLACE | BTC | P0 fakes; duplicate node fetch; the node count shown as live is ~30 h old (snapshot `timestamp`). |
| Category filter + article grid | `index.html:401-480,754-772` | 12 newest | REUSE-WITH-FIXES | GEN | The card markup is fine. Filters always empty (flat taxonomy); "◆ Neutral" from a NULL column must go; no empty state. |
| Signal teaser | `index.html:485-513,858-874,932-954` | 402 / 404 endpoints | DEAD / REPLACE | BTC | Fabricated narrative; mislabelled score. |
| Pulse Check embed | `index.html:517-553` | placeholder JSON + dead playlist | REPLACE | GEN (show-specific) | Replaced by the gated card fed by the `07` contract, with a click-to-load facade. |
| Intelligence Tools grid | `index.html:555-620` | static | REPLACE | mixed | A sitemap in card form; 3 links redirect. |
| Commander CTA | `index.html:628-669` | static | FUNCTIONAL-REUSE | GEN | Kept out of the prototypes' scope; the business decision is the owner's. |
| Newsletter form | `index.html:671-686,1193-1216` | POST `/api/newsletter/subscribe` | REUSE-WITH-FIXES | GEN | Empty Turnstile sitekey (page error); server fails open on an empty token; error target `#smsMsg` is missing. |
| Pre-footer links | `index.html:689-708` | static | REUSE-WITH-FIXES | GEN | `/newsletter` → 404. |
| `sovereign_orb.js` + `bootOrb` + live feed with `Math.random` heartbeat | `index.html:1240-1353` | canvas and feed elements absent | DEAD | BTC | Never resurrect: the feed invents ticks and uses banned purple/cyan (`check_brand.py` flags `index.html:1313-1343`). |
| `ppLoadVideo`, `smsSub` | `index.html:1017-1025,1218-1237` | elements absent | DEAD | GEN | Remove. |
| `index()` view | `core/routes_pages.py:114-221` | DB + services | REUSE-WITH-FIXES | GEN | Remove the dead bento/segment query (0 rows), podcasts (0 rows), the `latest_pulse_check.json` read and `generate_todays_signal`; read the `07` artifact; fix image-path check against the served tree (`:189-190`). **Shared file with Book Terminal: coordinate.** |
| `_index_cache_key` + `@cache.cached(60)` | `core/routes_helpers.py:188-191`, `routes_pages.py:115` | SimpleCache | REUSE-WITH-FIXES | GEN | Keep per-user keys; move flashes out of the cached body. |

## 2. Site-wide building blocks (served tree)

**NOT COMPLETED.** This inventory was being gathered by a read-only background research task when the session was killed at 16:00 ET on 2026-11-24. The task delivered no report, and the resumed session did not redo it.

What is covered elsewhere:
- §1 lists every `templates/base.html` component the homepage itself uses.
- §3 lists every prototype part.

What is still missing: the reusable blocks of the rest of the served site:
- the card, button and badge patterns in `static/css/pp-*.css`;
- the `static/js/main.js` modules;
- partials shared by other templates.

Not needed to authorise prototype D, which draws only on §1 and §3 (`08_D_LIVING_NEWSROOM_BRIEF.md` §3). Needed before integration, so that the D stylesheet reuses rather than duplicates site patterns. Listed as an open item in `REPORT.md`.

## 3. New parts from the prototypes worth keeping (`prototypes/_src/`)

| Part | Interface | Class | Scope |
|---|---|---|---|
| **Honest data layer** `core.js` | `DEFS[id] = {label, src: url or fn, every: ms, staleAfter: ms, ts?: (json)→ms, norm?: (json)→data}`; `PP.start(ids)`, `PP.on(id, (state, data, rec) => …)`, `PP.state(id)` → `live/stale/unavailable/loading`, `PP.ageText(id)`; DOM hooks `[data-state=id]` (classes `is-live/is-stale/is-unavailable`) and `[data-age=id]` | new, FUNCTIONAL-REUSE | **GEN engine**; the `DEFS` registry is the **BTC plug-in** (mempool.space endpoints). A future vertical supplies its own `DEFS`. |
| State styling `core.css` (`.st-dot`, `.is-stale`, `.unav`, `[data-age]`, `.snap-badge`, `.ill-badge`) | CSS classes | new | GEN |
| Metric-matched font fallbacks | `@font-face 'Inter Fallback'`, `'JBM Fallback'` | new | GEN (cut CLS from the font swap) |
| Pulse Check gate check | `PP.publishable(record)`: all three gates granted with actor + time (mirrors `07` §5) | new | GEN (any gated publication) |
| Designed fallback poster | `.poster`, `.poster__horizon`, `.poster__word`, `.play` (pure CSS) | new | show-specific, GEN mechanism |
| Book shelf | input `[{title, author, cover_url, href}]`; `.cover-ph` for `cover_url: null` | new | GEN (any registry-driven shelf) |
| Mobile shell | `.tabbar` (5 destinations), `.sheet` (dialog with focus return and Esc), `.toast` (`aria-live`) | new | GEN |
| Device-local memory | `PP.saved` (`all/has/toggle`), `PP.lsGet/lsSet` (`pp.hp.v1.*` keys) | new (C only) | GEN |
| "Since you were here" ledger | `current()` snapshot `{t, price, height, fee, epoch, articles}` → deltas | new (C only) | BTC fields over a GEN mechanism |
| Inline SVG sprite | `#i-*` symbols (21 icons; corrected from 17 on 2026-11-24 by `grep -c "<symbol" prototypes/_src/icons.svg`) | new | GEN (replaces Font Awesome, −258 KB) |
| QA tools | `capture.py`, `check_brand.py`, `snapshot_feeds.py`, `build_prototypes.py`, `prod_state_diff.py` | new | GEN |

## 4. Remove at integration (evidence above)

`generate_todays_signal` · stats counters · Today's Signal block · signal teaser fallbacks · `sovereign_orb.js` include and boot loop · live-feed and heartbeat script · `ppLoadVideo` · `smsSub` · duplicate node-count fetch · duplicate CTA tracker · dead `latest_pulse_check.json` read · bento/segment query · featured-podcasts query · YouTube playlist fallback. Removing them (with the hero sparkline) deletes ~370 lines from `templates/index.html` (counted from the line ranges above). It also removes at least 5 requests per page view: two 404s, one 402, the orb script and the duplicate node-count call. The click-to-load Pulse Check facade removes a further 10 YouTube requests (~850 KB) from page load (`01_AUDIT.md` §7).
