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
