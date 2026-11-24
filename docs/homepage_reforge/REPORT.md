# REPORT — Homepage Reforge v2 (discovery + three concepts)

**Branch** `homepage-reforge` (worktree `/home/ultron/worktrees/homepage-reforge`), forked from production `aff5e601b`. **Local commits only, nothing pushed.** Report written {{REPORT_TIME}}.

## P0 / P1 findings (full evidence in `01_AUDIT.md`)

**First, a correction to the brief.** Production serves the **repo-root** `templates/` and `static/` (`core/app.py:43`, since `59be4cf44`, 2026-03-24). `core/templates` and `core/static` are retired copies. The homepage is `templates/index.html` (1,355 lines).

- **P0-1** Hardcoded network stats shown as live: 977 EH/s and 146 T counters (`templates/index.html:379,383`) and Today's Signal (`core/routes_pages.py:229-241`). Live at audit time: 1,039 EH/s and 134.82 T.
- **P0-2** Pulse Check shows **"This video is unavailable"**:
  - `static/data/pulse_check.json` has had `video_id: null` since 2026-11-04 and nothing writes it;
  - the fallback playlist no longer exists;
  - `data/intelligence/latest_pulse_check.json` is absent and is read by dead code.
- **P0-3** Fabricated labels:
  - "Dominant Narrative: Bitcoin fundamentals strong" is a fallback string;
  - "Signal Score" is really Fear & Greed (11) while the panel shows 59;
  - "◆ Neutral" on every card comes from a NULL column;
  - "Highest-signal" stories are simply the newest three.
- **P0-4** Every page view logs 3 console errors (two 404s, one 402) and 1 page error (empty Turnstile sitekey). A `ReferenceError` at `index.html:223` kills the signal breakdown. The two 404 endpoints exist only in the root `routes.py` monolith, which the app does not import.
- **P1:**
  - the cached homepage broadcasts or swallows flash messages;
  - 3.65 MB and 62 requests on mobile;
  - small red text fails AA (3.57:1);
  - 19/30 tab stops have no visible focus;
  - dead links (`/newsletter`, `/feed*`, `/developers`);
  - category filters always empty;
  - the nav logo PNG is untracked in git;
  - `verify_turnstile` passes on an empty token.

## What was built

| Deliverable | Path |
|---|---|
| Audit, isolation, product-audit packet | `01_AUDIT.md`, `02_ISOLATION.md`, `03_PRODUCT_AUDIT.md` (cross-LLM run **NOT RUN**: spend needs approval) |
| Three prototypes (self-contained, no dependencies) | `prototypes/A/index.html` (Intelligence Terminal), `prototypes/B/index.html` (Cinematic Newsroom), `prototypes/C/index.html` (Sovereign Superapp); sources in `prototypes/_src/` |
| Concepts (fair, no recommendation) | `04_CONCEPTS.md` |
| Components and contract | `05_REUSABLE_COMPONENTS.md`, `07_PULSE_CHECK_CONTRACT.md` (three gates, Amendment 1) |
| Visual QA | `06_VISUAL_QA.md`, `tools/capture.py`, `tools/check_brand.py`, `tools/snapshot_feeds.py`, `tools/build_prototypes.py`, `tools/prod_state_diff.py` |
| Lessons | `LESSONS.md` (L1–L12) |

{{RESULTS}}

## Preview

Server: tmux `homepage_preview`, `python3 -m http.server 5078 --bind 127.0.0.1` (Amendment 1). **Localhost only:**
- `http://127.0.0.1:5078/` (index with QA links) · `http://127.0.0.1:5078/A/` · `http://127.0.0.1:5078/B/` · `http://127.0.0.1:5078/C/`
- QA states: `?demo=mixed`, `?demo=stale`, `?demo=unavailable`, `?pulse=absent`, `?demo=returning` (C)

`hostname -I` → `{{HOSTNAME_I}}`. These addresses do **not** serve the preview, because the server is bound to 127.0.0.1. External viewing needs an owner-authorised secure mechanism (e.g. an SSH tunnel the owner opens: `ssh -L 5078:127.0.0.1:5078 <host>`). None was set up.

## Screenshots and contact sheets

- Production baseline: `screenshots/current/` (5 viewports + throttled mobile, `metrics.json`, `evidence/`)
- Prototypes: `screenshots/A/`, `screenshots/B/`, `screenshots/C/` (same set)
- Forced states: `screenshots/states/{A_mixed,A_stale,A_unavailable,B_mixed,B_pulse_absent,C_returning,C_unavailable_absent}/`
- Contact sheets: `screenshots/contact/<viewport>_<viewport|full>__A_B_C.png` and `…__current_A_B_C.png` (viewports: mobile, se, ipad, desktop, desktop_xl)

## Local commits (unpushed)

{{COMMITS}}

## Open questions (owner / GPT)

1. **Direction:** A, B or C, or a named hybrid? (`04_CONCEPTS.md` neutral comparison; review checklist in `06_VISUAL_QA.md` §8.)
2. **Pulse Check producer:** will the pipeline team own `data/publications/pulse_check/latest.json`, and who records each gate (`07` §3, §7)?
3. **Taxonomy and ranking:** who defines MARKETS / NETWORK / POLICY categories and the editorial rank behind the Intelligence Brief? Neither exists in the data today.
4. **Lightning capacity:** drop it from the rail, or fund a fresher source? (mempool.space stats are stale and inconsistent, `LESSONS.md` L9.)
5. **Content relevance:** general AI/tech stories are published under "Bitcoin" (5 of the 12 newest). Is that an editorial or a pipeline decision?
6. **Book shelf feed:** can Book Terminal expose `{title, author, cover_url, href}` (their registry v2 lacks `cover_url`/`href`)?
7. **Security items noticed in passing** (`01` §10):
   - a relay token in plaintext in `CONSTITUTION.md:71` (rotate?);
   - the Turnstile fail-open;
   - JWT/SESSION fallback secrets.

## Approvals awaited

| Approval | Why |
|---|---|
| **Push** of `homepage-reforge` (incl. ~{{SHOT_MB}} MB of PNG screenshots) | experimental commits stay local until approved |
| **Design selection** | GPT review + owner choice among A/B/C |
| **Shared-file changes** | `templates/base.html`, `static/css/pp-*.css`, `static/js/main.js`, `core/routes_pages.py` (conflicts with Book Terminal), `core/routes_helpers.py`: written proposals in `02` §3, `05` |
| **Cross-LLM spend** | `03_PRODUCT_AUDIT.md`: automated run NOT RUN; chat-based packet ready |
| **External preview access** | an SSH tunnel or other secure mechanism, opened by the owner |

## Proof: production untouched, nothing installed, production up

{{PROOF}}
