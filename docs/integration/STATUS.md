PHASE 0 | DONE (snapshot, guard, preflight) | 2026-12-27 12:38 ET

# Website integration status (F500, owner authorization 2026-12-27 12:30 ET)

Scope of this session: Phases 0-4. No cutover (Phase 5) and no close-out (Phase 6). Production is read-only.

## Facts that differ from the brief (verified 2026-12-27, read-only)

1. **How :5000 runs.** systemd user unit `ppweb26.service`: `waitress --host=127.0.0.1 --port=5000 --threads=4 --channel-timeout=300 --call pp_ingress:make_gateway`, cwd `~/protocol_pulse/core`, `PYTHONPATH=~/pp_infra_guard_20261217`. The guard (`*/5` cron) restarts it with `XDG_RUNTIME_DIR=/run/user/1000 systemctl --user restart ppweb26.service`. The `nohup python3 -m waitress ... app:app` launch in the brief would remove the gateway that blocks 21 exposed endpoints. The cutover must restart the unit.
2. **Live code that is in no commit is larger than the four files named.** Besides the diff there are 23 untracked live code files (`core/pp26_news.py`, `core/pp26_schema.json`, `core/pp26.enabled`, `core/routes_books.py`, `core/books_registry.py`, `templates/pp26.html`, `templates/news26.html`, `templates/books/library.html`, `templates/admin/editorial.html`, `static/pp26/**`). The diff does not work without them. Hashes: `live_untracked_20261227/SHA256SUMS`.
3. **Cutover collision.** Four of those untracked files are tracked on `book-terminal` (`core/books_registry.py` and `data/books/registry.json` identical; `core/routes_books.py` and `templates/books/library.html` differ), so a plain `git merge` in production will refuse until they are moved aside.
4. **Live homepage is `pp26` (`news26.html`), not `index.html`:** `index()` returns it whenever `core/pp26.enabled` exists.
5. **`import app` is not inert:** live DB by default with ALTER TABLE, billable Grok/Gemini probes, Sentinel (Telegram, TTS), schedulers that email real users. Every import and preview in this session goes through a wrapper that prevents all of it.
6. **A second release line exists:** `web-rc9` (`~/pp_phase0_20261217/web1`, HOLD, 65 target files, contains the Phase 0 security fixes). It overlaps this branch. Whichever ships second must be rebased.

## Phase log
- 2026-12-27 12:38 ET Phase 0 done. PROD_HEAD=087f0c5a6f7b924560e9fab3772d846875415bc0. Patch `live_tree_snapshot_20261227.patch` (5 files, sha256 3be05413f607e09f). Disk free 147G; Playwright 1.58.0 with Chromium 1208; brand fonts present; `git ls-remote origin HEAD` answers.

## Earlier session (kept)
IN PROGRESS: STEP 0 (merges) | RISK: tmux_cleanup.sh 22:00 ET will kill session website_integration (not in KEEP_SESSIONS; pane footer shows 'accept edits on', not 'bypass permissions') -- orchestrator action needed | 2026-11-25 20:44 EST

### Website integration status (Workstream A+B)

Writer: website-integration worktree, branch website-integration (cut from aff5e601b).

#### Log
- 2026-11-25 20:44 EST: session start; df -B1 / at start recorded in qa/disk.txt once QA begins.
