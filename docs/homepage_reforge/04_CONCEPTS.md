# 04 — Three design directions (for review; no recommendation)

**Status:** three self-contained prototypes, presented side by side for GPT (design director) and the owner. This document does **not** pick one; each is described with its strongest case and its honest weaknesses.

**View (localhost only):**
- Directions: `http://127.0.0.1:5078/A/`, `/B/`, `/C/`. A landing page with QA links is at `http://127.0.0.1:5078/`.
- QA states: append `?demo=stale`, `?demo=unavailable` or `?demo=mixed` (all three states in one frame), `?pulse=absent` (the true Pulse Check state today), and for C `?demo=returning`.
- External access needs an owner-authorised tunnel (`02_ISOLATION.md`).

**Screenshots and contact sheets:** `screenshots/{A,B,C}/`, `screenshots/states/`, `screenshots/contact/` (see `06_VISUAL_QA.md`).

---

## Shared foundations (identical in A, B and C, so the comparison is about composition)

| Foundation | What it does | Evidence / source |
|---|---|---|
| **Honest data layer** (`prototypes/_src/core.js`) | Every metric is **LIVE** (value + "updated Xs ago" from the data's own timestamp where the API gives one), **STALE** (value greyed + "stale · last update HH:MM ET") or **UNAVAILABLE** (no number at all). A failed refresh never leaves a plausible number behind: it turns STALE immediately. No fallbacks, no defaults, no rotation of canned text. | Metrics: mempool.space `prices`, `historical-price` (24 h reference, shown with its time), `blocks`, `fees/recommended`, `difficulty-adjustment`, `mining/hashrate/1m`, `mempool`, `lightning/statistics/latest`, all CORS `*` |
| **Site content = labelled snapshot** | protocolpulse.io sends no CORS headers, so a localhost preview cannot read its APIs. Articles, excerpts, categories, the signal engine, clips and the podcast feed come from `prototypes/_data/snapshot.json`, captured read-only by `tools/snapshot_feeds.py`. Every such section carries a gold `SNAPSHOT HH:MM ET` badge. At integration the same slots read same-origin endpoints server-side. | `LESSONS.md` L5 |
| **Pulse Check gating** | The card renders an episode only when `editorial_approval`, `telegram_review_approval` and `public_publication_authorization` are all granted with actor and time (`07_PULSE_CHECK_CONTRACT.md`). No such record exists today, so the default view is a clearly labelled **ILLUSTRATIVE** card (designed fallback poster, placeholder title / date / duration tokens) and `?pulse=absent` shows the real ABSENT state. | `core.js publishable()` |
| **Book Terminal shelf** | Rendered from a JSON list `{title, author, cover_url, href}` (`prototypes/_data/books_placeholder.json`, all PLACEHOLDER). Links only to the Book Terminal route `/media#books`. No real titles hardcoded. | Book Terminal registry v2 has no `cover_url`/`href` yet (`02_ISOLATION.md` §2) |
| **Global nav** | Current link set reused verbatim (Briefs, Intelligence, Panopticon, Media, More ▾ groups, Login, Join Commander; mobile sheet with the current mobile links). Only its styling differs; no links added or removed. | `templates/base.html:146-256` |
| **Mobile shell** | Fixed bottom tab bar Home / News / Intel / Media / Books mapped to existing routes, ≥ 44 px targets (verified: 0 undersized targets in every final mobile capture), no horizontal scroll (verified before and after a full scroll), skeleton in static HTML. | `06_VISUAL_QA.md` |
| **Brand** | Black field, red as signal and structure (rules, slashes, LIVE dots, play, fills); small red text uses `#ff4d4d` (6.4:1 on black) instead of `#CC0000` (3.57:1). No blue, cyan or purple; no glitch, particles or Three.js. Inline SVG icons replace Font Awesome (−258 KB). | `01_AUDIT.md` §6 |
| **No dependencies** | One inline `<style>`, one inline `<script>` per page (built from `_src/` by `tools/build_prototypes.py`). The only external stylesheet is the Google Fonts CSS the live site already loads (Inter + JetBrains Mono), loaded non-blocking with metric-matched fallback faces so the swap does not shift layout. | `prototypes/_src/core.css` |

Honesty labels visible on every page: a slim **PROTOTYPE** ribbon at the top, a **SNAPSHOT** badge on site content, **ILLUSTRATIVE** on the Pulse Check card, **PLACEHOLDER** on book covers, and a `QA STATE … (forced)` tag whenever a demo state is forced.

---

## A — Intelligence Terminal

**Thesis:** the homepage *is* the instrument panel. You land inside live Bitcoin data, and the editorial is ranked beneath it.

- **Audience:** daily operators, miners, traders and analysts who check the network before they read: the mempool.space and Clark Moody crowd, plus institutions that want numbers before narrative.
- **Hero logic:** a 12-column instrument grid is the hero.
  - Price (with its 24 h reference price and time), block height (time since last block, pool, tx count) and the next-block fee ladder.
  - 3-day hashrate with a 30-day sparkline, and difficulty epoch (estimated change, progress bar, blocks left, ETA date).
  - A **last-8-blocks strip** (height, age, median fee, pool; solo-mined blocks flagged), plus mempool backlog and Lightning capacity.
  - A terminal bar above carries the one thesis line, an ET clock and a live **status count** ("7 LIVE · 1 STALE · 0 UNAVAILABLE").
- **Below the panel:** three columns.
  - Pulse Check (compact cinematic card) above the PP Signal Engine (composite plus five components, with its `computed_at`).
  - The Intelligence Brief (01–03) and a dense ET-timestamped "Latest" list.
  - Amplified clips and podcast, Book Terminal, newsletter.
- **Mobile strategy:** instrument cells re-flow into a 2-column grid with price full-width. The blocks strip shows the last 3. Editorial stacks beneath, and the tab bar handles navigation. Same information density, different arrangement; nothing is shrunk desktop.
- **Borrows:** mempool.space (blocks as the visual unit, fee ladder, epoch progress), Bloomberg Terminal (status line, mono numerics, dense disciplined grid), Clark Moody (many live metrics, each labelled).
- **Distinctly Protocol Pulse:**
  - The red-slash section language and the Pulse Check video card inside the terminal.
  - The PP Signal Engine with its component bars.
  - Every number carrying provenance on hover (source URL and fetch time).
- **Risks:**
  1. Most demanding on data reliability: the panel is the hero, so an outage is front and centre. The honest states make outages visible, by design.
  2. Can read as "tool, not publication" to casual readers.
  3. The Lightning tile depends on mempool.space statistics that are stale and **inconsistent between their backends**: during this build the same endpoint returned records dated 2026-08-30, 2026-11-02 and 2024-06-01. It renders correctly as STALE, but it is a candidate for removal until a fresher source exists.
- **Self-critique:**
  - Desktop above the fold is ~70 % numbers. Editorial starts below 520 px, so a news-first visitor must scroll.
  - The difficulty sub-line is wordy on mobile.
  - The signal engine's "Narrative sentiment" component is a flat 50, and the engine's `dominant_narrative` is empty. The panel says so instead of hiding it, but it shows a weak spot in the data.

## B — Cinematic Newsroom

**Thesis:** Protocol Pulse as a daily publication. The day's Pulse Check is the lead story, framed like a broadcaster's flagship, and the market is a thin, trustworthy strip.

- **Audience:** readers and viewers who want the day's verdict and the context behind it: the Bloomberg.com / FT reader, the Bitcoin Magazine audience, the older high-net-worth segment (Bitcoin Boomers) and first-time visitors.
- **Hero logic:**
  - A thin instrument strip (BTC + 24 h, block, next-block fee, hashrate, next adjustment) with per-item state dots and a live/stale/unavailable count.
  - An **edition masthead** (ET date, edition time) with the thesis as H1.
  - The **cinematic Pulse Check lead** (8/12 columns, 16:9 designed poster, LATEST badge, play, title/date/duration line, gate chips) beside **The Intelligence Brief** as large numbered headlines with excerpts (4/12).
- **Below:**
  - A "Latest" editorial river (image, headline, excerpt, ET time) beside a compact **Markets & Network** box and the newsletter.
  - Then a full-width Amplified row and a 6-cover Book Terminal shelf.
- **Mobile strategy:** an editorial-app composition.
  - The strip becomes a 2-column grid.
  - The masthead tightens.
  - Pulse Check goes full-bleed (edge to edge).
  - The brief stays numbered; the river becomes headline rows with thumbnails on the right.
  - Clips go into a 2×2 grid, covers into a 3-up shelf.
- **Borrows:** Bloomberg.com and FT (masthead, editorial rule above section heads, numbered lead list, generous whitespace), broadcaster flagship framing (lead video with a title card).
- **Distinctly Protocol Pulse:**
  - Red editorial rules.
  - Pulse Check as the publication's front page rather than a widget.
  - The instrument strip keeps the data DNA without letting it dominate.
- **Risks:**
  1. **Most dependent on Pulse Check existing.** With no approved episode, the lead slot is ILLUSTRATIVE or ABSENT, and an empty flagship is the most visible failure of the three. B ships well only after the `07` contract has a producer.
  2. Leans heavily on article quality. The real feed currently mixes general AI/tech stories into "Bitcoin" (`01_AUDIT.md` P1-7), and B puts headlines at the largest size.
  3. The heaviest images of the three.
- **Self-critique:**
  - The desktop masthead (thesis H1 plus two CTAs) spends ~240 px before the lead.
  - The strip's status text wraps on narrower desktops.
  - Excerpts come from `/api/media/highlights`, which hard-cuts them at 200 characters: 6 of the 15 in the snapshot are exactly 200 characters and stop mid-sentence (e.g. "…refuses to block funds s").
  - Category lines read "Bitcoin" everywhere, because that is the true category today.

## C — Sovereign Superapp

**Thesis:** a native-feeling daily app for Bitcoiners. It opens on *today*, remembers you without an account, and keeps everything one thumb away.

- **Audience:** mobile-first daily users who want a ritual (check price and network, watch today's Pulse, skim three stories, save one for later), plus Commander prospects who value a product feel.
- **Hero logic:** "Today" with ET date and time and the thesis line, then:
  - a **wallet-style live card** (price + 24 h chip + age; block, fee, hashrate and epoch minis, each with its own state dot);
  - the **"Since you were here" ledger**, computed entirely in the browser from a `localStorage` timestamp: blocks found, price change, fee change, epoch progress, new briefs. A first visit shows an explainer instead of numbers;
  - **Today's Pulse** (cinematic card with Watch / Watch later);
  - **Your brief** cards with **save** buttons;
  - **Saved & continue**, **Amplified** (2×2), **Network** tiles, **Library**, newsletter.
- **Pull-to-refresh** gesture on touch, a Refresh button and the **R** shortcut on desktop.
- **Mobile strategy:** designed at 390 px first. Single column, 16–18 px radius cards with gradient hairline borders, thumb-zone actions, bottom tab bar. Saved items and the ledger are device-local (no account, no tracking).
- **Desktop strategy (expansion of the app):** three panes. A left rail with the same five app sections plus Saved count and shortcut hint; the centre feed (680 px) with ledger, Pulse, brief, saved and Amplified; a sticky right rail with the live wallet card, network tiles, library and newsletter. At 820–1180 px the left rail collapses.
- **Borrows:** Linear.app (hairline-gradient cards, calm density, keyboard shortcut, restrained motion), wallet and banking apps (balance card, mini stats), native iOS patterns (Today title, pull-to-refresh, tab bar).
- **Distinctly Protocol Pulse:**
  - The **since-you-were-here ledger**: sovereign personalisation with no account and nothing sent anywhere.
  - Bitcoin-native units (blocks found, sat/vB, epoch).
  - Pulse Check as "Today's Pulse".
- **Risks:**
  1. The interaction model (save, continue, ledger, pull-to-refresh) is new product surface that must be built, tested and maintained. It is the most engineering of the three.
  2. `display:contents` re-orders the two rails into one mobile column. Some older Safari versions drop such elements from the accessibility tree, so integration should use explicit per-breakpoint markup instead.
  3. Device-local memory means nothing syncs across devices, by design. Some users will expect sync.
- **Self-critique:**
  - The desktop left rail duplicates the global nav's job; the global nav was kept to respect the "do not redesign nav" rule.
  - "Continue watching" cannot show real progress until approved episodes exist.
  - The ledger's "new briefs" count is computed against the snapshot in this preview, so it reads 0 in the seeded demo.

---

## Measured on this machine (Playwright, Chromium 145, localhost preview, cold caches)

| Target | Viewport | Requests | Transferred | FCP | LCP proxy | CLS proxy | Console errors | Page errors | Overflow (settle / after scroll) | Taps < 44 px |
|---|---|---|---|---|---|---|---|---|---|---|
| Production (current) | mobile | 62 | 3,507 KB | 3172 ms | 3748 ms | 0.0008 | 3 | 1 | 0 / 0 px | 29 |
| Production (current) | se | 49 | 2,418 KB | 5600 ms | 6476 ms | 0 | 2 | 1 | 0 / 0 px | 29 |
| Production (current) | ipad | 61 | 3,507 KB | 7276 ms | 8608 ms | 0.011 | 3 | 1 | 0 / 0 px | 30 |
| Production (current) | desktop | 62 | 3,566 KB | 4576 ms | 6088 ms | 0.0214 | 3 | 1 | 0 / 0 px | n/a |
| Production (current) | desktop_xl | 62 | 3,597 KB | 5868 ms | 7104 ms | 0.0009 | 2 | 1 | 0 / 0 px | n/a |
| Production (current) | mobile_4g | 61 | 3,667 KB | 1988 ms | 3048 ms | 0 | 3 | 1 | 0 / 0 px | 29 |
| A · Terminal | mobile | 21 | 336 KB | 532 ms | 532 ms | 0.0592 | 0 | 0 | 0 / 0 px | 0 |
| A · Terminal | se | 21 | 336 KB | 332 ms | 332 ms | 0 | 0 | 0 | 0 / 0 px | 0 |
| A · Terminal | ipad | 21 | 336 KB | 508 ms | 508 ms | 0.0043 | 0 | 0 | 0 / 0 px | 0 |
| A · Terminal | desktop | 21 | 336 KB | 580 ms | 580 ms | 0.0223 | 0 | 0 | 0 / 0 px | n/a |
| A · Terminal | desktop_xl | 21 | 336 KB | 580 ms | 580 ms | 0.0146 | 0 | 0 | 0 / 0 px | n/a |
| A · Terminal | mobile_4g | 21 | 336 KB | 520 ms | 520 ms | 0.0288 | 0 | 0 | 0 / 0 px | 0 |
| B · Newsroom | mobile | 23 | 360 KB | 728 ms | 900 ms | 0 | 0 | 0 | 0 / 0 px | 0 |
| B · Newsroom | se | 23 | 360 KB | 368 ms | 1236 ms | 0 | 0 | 0 | 0 / 0 px | 0 |
| B · Newsroom | ipad | 23 | 360 KB | 580 ms | 1076 ms | 0 | 0 | 0 | 0 / 0 px | 0 |
| B · Newsroom | desktop | 23 | 360 KB | 524 ms | 524 ms | 0.0114 | 0 | 0 | 0 / 0 px | n/a |
| B · Newsroom | desktop_xl | 23 | 360 KB | 500 ms | 500 ms | 0.0066 | 0 | 0 | 0 / 0 px | n/a |
| B · Newsroom | mobile_4g | 23 | 359 KB | 600 ms | 2028 ms | 0 | 0 | 0 | 0 / 0 px | 0 |
| C · Superapp | mobile | 21 | 422 KB | 616 ms | 1088 ms | 0.0005 | 0 | 0 | 0 / 0 px | 0 |
| C · Superapp | se | 21 | 422 KB | 288 ms | 764 ms | 0.0002 | 0 | 0 | 0 / 0 px | 0 |
| C · Superapp | ipad | 21 | 422 KB | 600 ms | 600 ms | 0.008 | 0 | 0 | 0 / 0 px | 0 |
| C · Superapp | desktop | 21 | 422 KB | 196 ms | 1044 ms | 0.029 | 0 | 0 | 0 / 0 px | n/a |
| C · Superapp | desktop_xl | 21 | 422 KB | 284 ms | 1336 ms | 0.03 | 0 | 0 | 0 / 0 px | n/a |
| C · Superapp | mobile_4g | 21 | 422 KB | 1172 ms | 1912 ms | 0.0167 | 0 | 0 | 0 / 0 px | 0 |

Runs captured 2026-11-24 15:48:13 EST – 2026-11-24 15:54:33 EST by `tools/run_captures.sh` (one run per row; lab numbers, ±1 s for timings).

Budgets set for all three: ≤ 25 requests (excluding lazily loaded thumbnails beyond the first screen), ≤ 500 KB transferred on mobile, FCP ≤ 1.0 s (skeleton), CLS < 0.1, 0 console errors, 0 horizontal overflow, 0 touch targets under 44 px. Production today: 61–62 requests, ~3.65 MB, 3 console errors + 1 page error on every viewport (`01_AUDIT.md` §7).

## Neutral comparison

| | A · Terminal | B · Newsroom | C · Superapp |
|---|---|---|---|
| First screen on a phone | 6 live instruments | thin strip + masthead + lead video | Today + wallet card + ledger |
| Pulse Check prominence | secondary (column 1) | **lead story** | second card |
| Editorial weight | medium | **high** | medium |
| Data density | **highest** | lowest | medium |
| Depends most on | network data reliability | an approved Pulse Check + article quality | new device-local features |
| New product surface to build | low | low | **highest** (save, ledger, pull-to-refresh) |
| Who it serves best | operators, analysts | readers, viewers, newcomers | daily mobile ritual users |

## Data realities discovered while building (apply to every direction)

1. No approved Pulse Check record exists anywhere the homepage can read (`07`).
2. Category taxonomy is flat ("Bitcoin" on 200/200 recent articles), so "01 / MARKETS"-style labels need an editorial taxonomy first.
3. No editorial ranking field exists. "Ranked" lists are newest-first and labelled PLACEHOLDER.
4. mempool.space Lightning statistics are stale and inconsistent across backends (three different "latest" dates observed on Nov 24).
5. PP's own podcast feed (`/api/latest-episodes`) was last updated 2026-04-10. All three directions show that date instead of implying freshness.
6. The signal engine's `dominant_narrative` is empty and its sentiment component reads 50: shown as such.

## What this document does not judge

- Real iOS Safari, real Android devices and screen readers were not tested: the prototypes were checked in Chromium emulation only.
- Light mode was not designed: all three are dark-only, like the brand system.
- Copywriting is minimal by design and not final.
- Business decisions (the Commander CTA's place, monetisation) are out of scope.
- The ILLUSTRATIVE Pulse Check card shows layout only; real thumbnails and titles will change its weight.

---

## Recorded verdicts: GPT independent design review (Amendment 2, relayed by the owner on 2026-11-24)

Recorded verbatim in substance; the sections above are unchanged.

- **A · Intelligence Terminal:** the strongest quantitative intelligence presentation. Keep its compact instruments and network visualisations for dedicated intelligence tools and selected homepage components.
- **B · Cinematic Newsroom:** the strongest brand identity, typography and editorial presentation. **B is the foundational visual direction.**
- **C · Sovereign Superapp:** the strongest retention concepts: Since You Were Here, browser-local saves, personalised catch-up.

Next step defined by the review: a synthesis, **D · The Living Newsroom**, specified in `08_D_LIVING_NEWSROOM_BRIEF.md`. It is not to be built until the owner authorises it.
