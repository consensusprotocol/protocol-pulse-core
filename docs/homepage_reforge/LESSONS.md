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

## L13 — A read-only SQLite open can still create files in production
**Seen:** at 15:52:36 ET a read-only research task opened `data/video_engine/pipeline_state.db` with `?mode=ro`. That database is in WAL mode and had no sidecars, so SQLite created `pipeline_state.db-wal` (0 bytes) and `pipeline_state.db-shm` (32 KB) in the production tree 1.2 s later (`stat %W` 15:52:37 ET). `prod_state_diff.py` then listed both as "runtime data, writer not found": the path prefix looked like a live pipeline's.
**Avoid:**
- Inspect production SQLite with `?mode=ro&immutable=1`. It reads only the main file: no locks, no shared memory, no sidecars, but it does not see un-checkpointed WAL pages; say so when quoting numbers. Alternatively, copy the file to the scratchpad first.
- Attribute every new production path by its creation time; `prod_state_diff.py` now prints it.
- Removing the two sidecars is the owner's decision, not this branch's (`REPORT.md`, Proof).

## L14 — A killed session loses everything that lived only in memory, buffers or the scratchpad
**Seen:** the session was killed at 16:00 ET while waiting on a capture batch. Lost or stranded:
- a background research report, delivered but never written to a doc; it was recovered from the transcript;
- a second research task that never reported;
- the batch script and log that `06_VISUAL_QA.md` cited, which sat in the scratchpad;
- the batch's last steps: 3 of 20 contact sheets and `verify` never ran, and the buffered log stopped at the last capture.

**Avoid:**
- Write each agent report into the worktree as soon as it arrives.
- Keep batch scripts in `tools/`, never only in the scratchpad.
- Run long batches with `python3 -u` so the log is line-buffered.
- Commit WIP after every step.

## L15 — `*.log` is git-ignored repo-wide
**Seen:** `.gitignore:14` ignores `*.log`, so an evidence log named `run_captures.log` would stay out of every commit without a word.
**Avoid:** name evidence logs `*_log.txt`. Check new evidence paths with `git check-ignore -v` before committing.

## L16 — INCIDENT RECORD: tmux sessions `homepage_reforge` and `homepage_preview` ended at ~16:00 ET on 2026-11-24 (facts and timing only)
**Status: unexplained.** This entry records facts and timing; it attributes the termination to no person, session or workstream. All evidence was captured read-only at 16:55–16:58 ET, with token-like strings redacted, in `evidence/incident_2026-11-24_1600/`:
- `last_x.txt`, `journal_user_*.txt`, `kernel_oom_1540_1610.txt`
- `history_watchdog_grep.txt`, `watchdog_logs_1540_1610.txt`, `crontab_kill_tmux.txt`
- `tmux_cleanup_job.txt`, `tmux_times.txt`, `timeline_facts.txt`

**Timeline (ET)**

| Time | Fact | Source |
|---|---|---|
| 14:40 | tmux pane `%174` opened on pts/22. The interrupted session's transcript begins at 14:40:05. | `last_x.txt`, `timeline_facts.txt` |
| 15:20 | Pane `%176` opened on pts/24. The interrupted session ran `tmux new-session -d -s homepage_preview` at 15:20:25, and again at 15:51:36. | same |
| 15:54 | Pane `%175` (pts/23, opened 14:40) ended; pane `%177` opened on pts/23. Session `book_terminal_r2` was created at 15:54:28. | `last_x.txt`, `tmux_times.txt` |
| 15:57:24 | Last line of the capture-batch log (the batch then built contact sheets). | `timeline_facts.txt` |
| 15:58:53 | The interrupted session's last tool call started: "Wait for capture batch to end". | same |
| 16:00 | Panes `%174` and `%176` ended (`last -x`: "14:40 - 16:00", "15:20 - 16:00"). 17 of 20 contact sheets existed. | `last_x.txt` |
| 16:00 | Cron line `0 */2 * * * /bin/bash ~/protocol_pulse/scripts/tmux_cleanup.sh` ran. Its log, written at 16:00:02: `[2026-11-24 16:00] Tmux cleanup: removed 2 idle sessions. Active: 21`. | `crontab_kill_tmux.txt`, `tmux_cleanup_job.txt` |
| 16:00:02.115 | The interrupted session recorded its last tool result, `Exit code 137` (128 + 9 = SIGKILL; the sender is not recorded). No transcript records follow. | `timeline_facts.txt` |
| 16:00:03 | The staleness watchdog run started (routine; it only reports data ages). | `watchdog_logs_1540_1610.txt` |
| 16:22:30 | The operator's WIP commit `46c0efbaa` preserved the work. | `timeline_facts.txt` |
| 16:23:17 / 16:28:43 | `homepage_reforge` was recreated by the operator; `homepage_preview` by the resumed session. | `tmux_times.txt` |

**Facts about the environment**
- **The tmux server did not restart.** It is pid 6334, started 2026-11-06 15:26:37, and sessions from 2026-11-06 still exist.
- **No kernel OOM kill.** The kernel journal for 15:40–16:10 has 15 lines, none matching oom / killed process / out of memory.
- **Nothing in the user journal.** Between 15:59:50 and 16:00:19 it holds only two unrelated systemd restart loops (`boomers-gdrive-mount`, `pulse_intel`), dashboard errors and HTTP GET lines: no tmux or session entries.
- **The session watchdog took no action.** It logged "14 sessions, 0 findings, 0 lines sent" at 15:56:28 and again at 16:01:29.
- **What `tmux_cleanup.sh` does** (`scripts/tmux_cleanup.sh`, last commit `d77380df9`, 2026-11-01):
  - it runs `tmux kill-session` on every session whose name does not match `KEEP_SESSIONS`, unless that session's last three pane lines contain "Running", "running", "bypass permissions", "Rendering", "Encoding" or "Auditing";
  - neither `homepage_reforge` nor `homepage_preview` matches `KEEP_SESSIONS`;
  - its header says "idle sessions older than 2 hours", but the code has no age check (flagged per K2, not edited).
- **Dated lines only.** The `[15:52:55] … AUTO-RESTART` lines in `history_watchdog_grep.txt` and `watchdog_logs_1540_1610.txt` come from `watchdog_pulse.log`, last modified 2026-03-22. They carry no date and are **not** from 2026-11-24.

**Not established**
- Which two sessions the 16:00 cleanup run removed: its log does not name them.
- Which session each ended pane belonged to: no record maps pane ids to session names. The match above is by time only.
- What sent the SIGKILL behind `Exit code 137`.

**Risk while this is open.** The same job runs again at 18:00, 20:00 and every even hour, with the same rules, against the recreated `homepage_reforge` and `homepage_preview` sessions.

**Avoid**
- Commit after every step (L14). Owner decisions are proposed in `02_ISOLATION.md` §7.
- This workstream does not edit the cleanup job, the crontab or any watchdog.

## L17 — The production state diff overwrote committed proof files
Running `tools/prod_state_diff.py` on 2026-11-25 rewrote `evidence/PROD_STATE_DIFF.md` and three files in `evidence/prod_git_final/`, all committed on 2026-11-24. They were restored from git, and today's run was kept as `evidence/E/PROD_STATE_DIFF_2026-11-25.md`. **Fix:** the tool now takes `--out DIR`, so later runs write beside the committed proof instead of over it.

## L18 — Some official platform help pages refuse automated reads
`help.x.com` answered HTTP 403 and `developer.x.com` HTTP 402 to the web-fetch agent. `help.instagram.com` and `support.tiktok.com` returned pages with no article text. A retry with a browser user-agent was refused by the permission classifier, which was correct: a site's refusal is not to be worked around. Those specs are marked **UNVERIFIED** in `brand/PLATFORM_SPECS.md`, and the export sizes for them are documented working choices.

## L19 — The feed's article images are automatic stock photographs
The lead story about a bank's Bitcoin bond came with a photograph of people playing a video game. Enlarged as a hero image, it made the page less credible. E's lead is typographic with a thumbnail on desktop only. Purposeful imagery needs editorial image selection; it cannot come from the feed.

## L20 — Sweep the forced states for tap targets before a long capture batch
The first E batch was stopped after its default captures showed one 36 px button (the "Media hub" link in the compact Pulse Check card, `btn--sm`). A three-minute sweep of every forced state on phone and iPad in both themes (`TAP_JS`, overflow, page errors) found nothing else, and the 30-minute batch then ran once.

## L21 — Throttled CLS needs the capture tool's warm-up to reproduce
E's throttled phone run (`mobile_4g`) first measured CLS 0.147 (dark) and 0.165 (light). A standalone probe read 0 six times, because it skipped `capture.warm_up()`. A cold browser paints late, on loaded fonts and data; a warm one paints early, on skeletons. With the warm-up, the shift reproduced (0.156) and its sources were attributed:
- the lead skeleton was 184 px against a 150 px reservation, so the band jumped up 34 px when the snapshot arrived;
- the band reserved 300 px but rendered 550 px, pushing the next section off screen.

Skeletons now fit their reservations, and every reservation was set from measured heights per breakpoint. Eight throttled runs then measured CLS of 0.005 or less. **How to apply:** probe layout shifts with the same warm-up and throttling as the capture, and keep skeleton height no larger than the reserved height.

## L22 — The contrast checker measured through E's light tab bar
In E's light theme, `a11y_check.py` failed the clip thumbnails' "VIDEO" and "SHORT" tags at 1.12:1. In isolation the tags measure 11.8–15.5:1. The cause: at one scroll step the tags sat under the fixed tab bar, which is translucent ivory in the light theme. Its own labels changed when text was hidden, so they fell inside the tags' glyph mask and read against ivory. D's dark bar had hidden the bug.

The checker now does three things:
- skips an element at any step where a fixed or sticky bar overlaps it (the 0.8-viewport step guarantees another, unobstructed step);
- re-reads element positions at every step instead of once at load;
- waits for in-view images before the two screenshots.

`--rows` records every measured element, so coverage can be checked. **How to apply:** when a contrast failure contradicts the CSS, reproduce the two screenshots for that element before changing the page.
