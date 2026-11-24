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
