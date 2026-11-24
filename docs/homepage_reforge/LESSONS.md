# LESSONS — failure patterns found during the Homepage Reforge v2

New patterns found in this workstream. Not copied into the shared `QWEN_CONTEXT_BIBLE`: that file is shared and is flagged for the integration branch. Each entry: what happened, why it matters, how to avoid it.

## L1 — Editing the retired template tree
**Seen:** the brief, and later sessions after 2026-03-24 (e.g. `b40632a71`, 2026-04-15), treated `core/templates/index.html` and `core/static/` as production. Since `59be4cf44`, `core/app.py:43` serves the **repo-root** `templates/` and `static/`. Edits to `core/templates/*` have no user-visible effect.
**Avoid:** before editing any page, confirm the served file. Read `core/app.py:43`, then grep the live HTML (`curl -s https://protocolpulse.io/<page>`) for a marker unique to the file you are about to change.

## L2 — Silent data rot on the homepage
**Seen:** `/api/sentiment` and `/api/market-dashboard/history` were not carried into the blueprints at the 2026-04-01 split (`f930adfd2`). The homepage kept calling them for ~8 months. Every fetch ends in `.catch(function(){})`, and the fallbacks print plausible text ("Bitcoin fundamentals strong") or a flat sparkline under a LIVE badge. Nobody noticed.
**Avoid:** every data widget gets three explicit states (LIVE / STALE / UNAVAILABLE) and never a plausible fallback. Visual QA fails on any 4xx/5xx or console error (`tools/capture.py` records `http_errors`, `console_errors`, `page_errors` per viewport).

## L3 — A "data-driven" embed shipped without a producer
**Seen:** `406037633` made the Pulse Check embed read `static/data/pulse_check.json`, but committed it with `video_id: null` and wrote no producer. The fallback playlist later stopped existing. The flagship slot now shows "This video is unavailable".
**Avoid:** a consumer and its producer land together, or the consumer ships with a visible ABSENT state. Fallback targets (playlists, URLs) are verified when they are added and monitored afterwards. See `07_PULSE_CHECK_CONTRACT.md`.

## L4 — Read-only git in the production tree
**Seen:** plain `git status` can refresh the index stat cache, which is an optional write to `.git/index`. My first baseline (14:41 ET) used plain `git status --short`. From 15:03 ET every production git read used `--no-optional-locks`.
**Avoid:** `git --no-optional-locks -C /home/ultron/protocol_pulse status --short` for any read of the live tree.

## L5 — Preview origins cannot read protocolpulse.io APIs
**Seen:** protocolpulse.io API responses carry no `Access-Control-Allow-Origin`; mempool.space sends `*`. A prototype on `127.0.0.1:5078` that fetches `https://protocolpulse.io/api/...` fails CORS and logs a console error.
**Avoid:** prototype data adapters declare their source explicitly. Site content comes from a captured, timestamped snapshot labelled as such; network data comes live from CORS-enabled sources. At integration the same adapter switches to same-origin paths.

## L6 — Full-page screenshots and lazy images
**Seen:** the first production full-page capture showed empty article image boxes. They were lazy images still downloading, not broken thumbnails.
**Avoid:** `capture.py` scrolls the page, waits for `document.images` to complete (15 s cap), then captures. Check a suspected missing image against its URL before calling it a defect.

## L7 — Horizontal-overflow checks lie in mobile emulation
**Seen:** with `is_mobile=True`, Chromium widens the layout viewport to fit overflowing content, so `innerWidth` grew to 473 px and `scrollWidth − innerWidth` read 0 on a page that overflowed a 390 px phone by 83 px. Some overflow also appeared only after late content rendered.
**Avoid:** compare `scrollWidth` with the **device** width, measure again after a full scroll (`capture.py` records `horizontal_overflow_px` and `horizontal_overflow_after_scroll_px`), and check that the full-page PNG width equals width × DPR (`full_ok`).

## L8 — The first page in a fresh browser pays a cold start
**Seen:** whichever viewport ran first had FCP ~0.9–1.3 s; the same page in the second context painted in ~0.4–0.6 s. Process spin-up and system font enumeration for `local()` faces account for it.
**Avoid:** `capture.py` loads an untimed warm-up page per browser before measuring. Compare runs captured the same way.

## L9 — mempool.space Lightning statistics are stale and inconsistent
**Seen:** within one hour on 2026-11-24, `/api/v1/lightning/statistics/latest` returned records dated 2026-08-30 (3,754 BTC), 2026-11-02 (3,195 BTC) and 2024-06-01 (4,940 BTC), depending on the backend that answered.
**Avoid:** never show Lightning capacity without its date. Treat it as STALE by rule, or find a fresher source before it goes on a homepage.

## L10 — Flex and grid children grow to their min-content
**Seen:** a mobile flex column (`min-width:auto` by default) grew to 384 px inside a 362 px content box and pushed the page 8 px wide.
**Avoid:** `min-width:0` (and `max-width:100%`) on flex/grid children that hold text, media or grids.

## L11 — Styling classes reused as state hooks collide
**Seen:** `white-space:nowrap` added for big numbers via `.tile .val` also hit sub-lines and a block strip that carried the `val` class for state styling. A tile grew to 458 px.
**Avoid:** keep state hooks (`data-state`, `.val` for greying/hiding) separate from layout classes. Scope typography rules to a dedicated class (`.big`).

## L12 — The pre-bash hook matches a stream editor plus the env-file name anywhere in one command
**Seen:** twice, a shell command was blocked as an env-file edit: a stream-editor (s-e-d) substitution on a Markdown line that mentioned the env file, and a heredoc whose prose named both. The hook is a substring check on the whole command text.
**Avoid:** edit or append to docs that mention env files with the Edit/Write tools, never in a shell command.
