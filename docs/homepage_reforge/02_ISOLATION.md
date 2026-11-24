# 02 — Isolation, ownership and landing plan

**Status:** discovery and prototypes only. Nothing in this workstream changes production, and nothing is pushed without owner approval.

## 1. Arrangement

| Item | Value |
|---|---|
| Worktree | `/home/ultron/worktrees/homepage-reforge` |
| Branch | `homepage-reforge`, forked from `aff5e601b` (production HEAD of `combo-letterbox-quoteonly-v2`) |
| Production tree | `/home/ultron/protocol_pulse` on `combo-letterbox-quoteonly-v2`, 632 commits ahead of `origin/main`. **`origin/main` is not production.** |
| Writes | Only under `docs/homepage_reforge/` in this worktree. No writes under `/home/ultron/protocol_pulse`. No `git add/stash/checkout/reset/clean` there. All git reads there use `--no-optional-locks` (`LESSONS.md` L4). |
| Preview | tmux session `homepage_preview` (the only session this workstream creates) running `python3 -m http.server 5078 --bind 127.0.0.1` from `docs/homepage_reforge/prototypes/`. **Bound to localhost only** (Amendment 1). Local URLs: `http://127.0.0.1:5078/A/`, `/B/`, `/C/`. External access needs an owner-authorised mechanism (e.g. an SSH tunnel the owner opens); this workstream sets none up. |
| Preview data | Network metrics live from `mempool.space` (CORS `*`). Site content (articles, signal, Pulse Check JSON) from a timestamped snapshot captured by GET from protocolpulse.io, because protocolpulse.io sends no CORS headers (`LESSONS.md` L5). No POSTs, no server code, no DB access from prototypes. |
| Dependencies | None added. Playwright + Chromium and PIL were already installed. |
| Spend | None. No paid LLM calls (Amendment 1). The cross-LLM product audit is a chat-review packet (`03_PRODUCT_AUDIT.md`). |

## 2. Ownership boundary

| Owner | Owns | Must not be touched by the others |
|---|---|---|
| **Homepage Reforge (this branch)** | Homepage composition, responsive layout, homepage performance, homepage visual identity, the read-only publication-artifact **proposal** (`07_PULSE_CHECK_CONTRACT.md`) | — |
| **Book Terminal** (separate Claude session; worktree `/home/ultron/worktrees/book-terminal`, branch `book-terminal`, at `94c3f5fa8` 15:02 ET) | Book registry (`data/books/registry.json`, `core/books_registry.py`), book metrics (`core/book_metrics.py`, `scripts/refresh_book_metrics.py`, `/api/books/metrics`), book routes/templates (`templates/media_unified.html`, `/media#books`), Book Signal, book analytics | The homepage only **consumes** a shelf feed `{title, author, cover_url, href}` they publish, and links only to their routes. Their registry v2 has no `cover_url`/`href` yet (fields: slug, title, author, isbn13, amazon_id, status, pp_series, rank): a coordination item, see §5. |
| **Pulse Check pipeline team** | `video_pipeline_v3/**`, `services/**`, every data writer, the future publication artifact producer | The homepage reads one approved artifact; it never writes pipeline data. |

## 3. Shared files: coordination required before integration

**Proposed in writing, never edited from this branch.** The brief listed the `core/` copies. The **served** files are the repo-root ones (`01_AUDIT.md` C1–C3), so both columns are listed.

| Shared file (served) | Why it is shared | Retired copy also named in the brief |
|---|---|---|
| `templates/base.html` | Nav, footer, fonts, CSS/JS includes for every page | `core/templates/base.html` |
| `static/css/pp-main.css`, `pp-style.css`, `pp-coindesk.css`, `pp-fixes.css` | Site-wide design system | `core/static/css/*` |
| `static/css/pp-homepage.css` | Named "homepage" but **loaded on every page** by `base.html:100`: effectively global | — |
| `static/js/main.js` | Site-wide JS | `core/static/js/main.js`, `coindesk.js` |
| `static/sw.js`, `static/manifest.json` | PWA shell for every page | `core/static/sw.js`, `manifest.json` |
| `core/routes_pages.py` | Holds `index()` **and** is being edited by Book Terminal right now (149 lines changed on `book-terminal`) → merge-conflict point | — |
| `core/routes_helpers.py` | `_index_cache_key`, `verify_turnstile` | — |
| `core/app.py` | Cache, template/static folders, blueprint registration | — |
| Global nav link set | Not redesigned here: prototypes reuse the current links (`base.html:146-195`) | — |

## 4. Policies

- **No push without approval.** Commits are local, with explicit paths (no `git add -A`). This overrides, for this workstream only, the repo-wide "add + commit + push" rule in `CLAUDE.md` / `CONSTITUTION.md` §11.14 and the session hook, as the workstream brief instructs explicitly. The commit list is in `REPORT.md`.
- **No production deployment, no new features, no shared-file edits.**
- **tmux:** only `homepage_preview` is created; no other session is attached to, sent keys, or killed.
- **Secrets:** no `.env` reads; `CONSTITUTION.md:71`'s plaintext token is flagged, not copied (`01_AUDIT.md` §10).

## 5. How this lands later (after the owner selects a direction)

1. **New branch** `site/homepage-v2` cut from the **then-current production HEAD** (not `origin/main`, not this discovery branch, not via any Pulse Check branch, and never by committing directly to `combo-letterbox-quoteonly-v2`). Only the chosen prototype's decisions are ported; the discovery docs stay on `homepage-reforge`.
2. **Self-contained homepage assets** to minimise shared-file edits:
   - `templates/index.html` rewritten to the chosen design; homepage-only partials under `templates/home/`.
   - One scoped stylesheet `static/css/home-v2.css`, loaded from `index.html`'s `{% block extra_css %}` (not from `base.html`).
   - One script `static/js/home-v2.js` (vanilla, no dependencies).
3. **Server side, proposed and coordinated:**
   - `index()` stops computing dead data (bento, podcasts, the latest_pulse_check read, `generate_todays_signal`).
   - It reads the approved Pulse Check artifact (`07`) and the Book Terminal shelf feed.
   - `templates/base.html:304-315` flashes move out of the cached body, or `/` stops being a flash redirect target (`01_AUDIT.md` P1-1).
   - Every change to `core/routes_pages.py` is sequenced with Book Terminal's open edits to the same file.
4. **Gates before merge:**
   - Cross-LLM code audit per `CROSS_LLM_AUDIT_LAW.md`, once spend is approved or a no-spend reviewer route is ruled acceptable.
   - `tools/capture.py` visual QA on a staging run with zero console errors and zero 4xx/5xx.
   - Contrast and focus checks (`06_VISUAL_QA.md`).
   - Owner sign-off on screenshots.
5. **Merge by the release owner** into the production branch, outside any render lock window (`no-commits-during-render` rule).

## 6. Rollback

- **Code:** the integration lands as one merge commit, so `git revert -m 1 <merge>` on the production branch restores the old homepage. Then restart Waitress through the established `site_health.sh` path (the cron respawner). Never by hand with Gunicorn.
- **Instant switch, proposed:** keep the current template as `templates/index_legacy.html`, and have `index()` choose by a config flag (`HOMEPAGE_VERSION=legacy|v2`), so rollback is a config change plus restart with no code revert.
- **Caches:**
  - `/` is cached in-process for 60 s (`@cache.cached`), so a stale copy can persist up to 60 s after a restart. A restart clears SimpleCache anyway.
  - Cloudflare does not cache the HTML (`cf-cache-status: DYNAMIC`, `cache-control: public, no-cache, must-revalidate`).
  - The service worker is pass-through and deletes its caches (`static/sw.js`), so there is no client-side HTML cache to purge.
- **This discovery branch:** nothing to roll back in production. Deleting the branch and worktree removes everything this workstream created, apart from the `homepage_preview` tmux session (to be killed by its creator on owner request).

## 7. Process ownership boundaries (Amendment 3; PROPOSAL ONLY: nothing here edits a watchdog, cron job or script)

**Principle.** Each workstream owns exactly the tmux sessions, ports and processes it creates, and only that workstream stops them. Ownership is declared at creation, never inferred from a name fragment, idleness or what a pane happens to show.

**Who owns what today.** These are the 23 sessions on the tmux server at 16:56 ET on 2026-11-24 (`evidence/incident_2026-11-24_1600/tmux_times.txt`).

| Owner | tmux sessions | Ports | Processes it may stop |
|---|---|---|---|
| **Homepage Reforge** | `homepage_reforge` (its Claude Code session; created by the operator), `homepage_preview` | **5078**, bound to 127.0.0.1 | the `python3 -m http.server 5078` it started; the Chromium runs of `tools/capture.py` and `tools/cls_probe.py`, which end with their command |
| Book Terminal | its own (today `book_terminal_r2`) | its own | its own |
| Pipelines | `pipeline_pp_*` (backtest, dod, ingest, ingest_watch, judge, lean, lockcheck, scorer, selectid, sessionwatch, tests, wordpass), `pipeline_heimdall_agent`, `pipeline_pi_receipts` | their own | their own |
| System / ops | `watchdog_llm` (cron `@reboot`), `yespbx_site` and `yespbx_tunnel` (cron-respawned every 5 min) | Waitress :5000 (respawned by `site_health.sh`) | the cron jobs, including `scripts/tmux_cleanup.sh` |
| Not recorded | `favicon`, `golds_research`, `golds_site_pipeline` | — | — |

**Rules (proposed)**
1. **No global tmux cleanup.**
   - No `tmux kill-server`.
   - No `tmux kill-session` on a session you did not create.
   - No cleanup decided by pane text or idleness on sessions you do not own.
2. **No broad process termination.**
   - No `pkill -f python`, `pkill -f claude`, `killall <name>`, or kill-by-port without an ownership check.
   - Stop a process by the PID recorded when you started it. `pkill -f` patterns also match other sessions' commands, and the shell running the pkill itself.
3. **No watchdog actions against other workstreams' sessions.** A watchdog acts only on sessions registered to it; anything else is reported, not touched.
4. **Ports are registered** in the table above. Previews bind 127.0.0.1. No process is stopped "because it holds a port" until its owner is checked.

**Naming convention (proposed)**
- New sessions are named `<owner>__<purpose>`, with a short owner registry: `hr` Homepage Reforge, `bt` Book Terminal, `pp` pipelines, `ops` system. Examples: `hr__cc`, `hr__preview`, `bt__cc`, `pp__selectid`, `ops__watchdog_llm`.
- Existing names keep working through a registry that maps them to owners (`homepage_* → hr`, `book_terminal* → bt`, `pipeline_* → pp`) until each owner renames its own sessions.
- Each session also carries a machine-readable tag set at creation:
  ```bash
  tmux new-session -d -s hr__preview '…' \; set-option -t hr__preview @owner hr
  ```

**The one-line check before any kill (proposed)**

```bash
# list every session that is NOT mine (owner prefix hr__ or @owner=hr); anything printed must not be killed
tmux ls -F '#{session_name} #{@owner}' | awk -v me=hr 'index($1, me"__")!=1 && $2!=me {print "NOT MINE, do not kill:", $1}'
# guarded kill of one named session (exact target with "="):
S=hr__preview; [ "$(tmux display-message -p -t "=$S" '#{@owner}')" = hr ] && tmux kill-session -t "=$S" || echo "refusing: $S is not owned by hr"
```

**Applied to the 16:00 incident** (facts in `LESSONS.md` L16; cause not established).

`scripts/tmux_cleanup.sh`, run by cron at minute 0 of every even hour:
- kills every session whose name misses its `KEEP_SESSIONS` pattern unless the last three pane lines contain one of six words;
- logged "removed 2 idle sessions" at 16:00 without naming them.

Its decisions do not follow ownership. **For the owner to decide; this branch does not edit the job or the crontab:**
- **(a)** Limit the job to sessions that carry its own tag, or an explicit `@cleanup on` opt-in.
- **(b)** As an interim measure, add every active workstream's prefix to `KEEP_SESSIONS`, starting with `homepage_` and `book_terminal`.
- **(c)** Make the job log the name of every session it kills.
- **(d)** Reconcile the header ("older than 2 hours") with the code, which has no age check.

Until one of these lands, the job's next runs (18:00 ET onwards) apply the same rules to `homepage_reforge` and `homepage_preview`.
