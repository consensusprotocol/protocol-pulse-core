# REPORT — Homepage Reforge v2 (discovery + three concepts)

**Branch** `homepage-reforge` (worktree `/home/ultron/worktrees/homepage-reforge`), forked from production `aff5e601b`. **Local commits only, nothing pushed.** Report written 2026-11-24 17:07 EST.

**Session interruption.** The first session in this worktree was terminated at about 16:00 ET, while its capture batch was writing contact sheets. The operator preserved its work in local WIP commit `46c0efbaa` (16:22 ET). A resumed session completed the rest:
- restarted the preview;
- re-verified A/B/C;
- finished the contact sheets and verify;
- filled the empty sections of `04`–`07`;
- wrote this report, `08` and `SECURITY_FLAG_TURNSTILE.md`.

The termination is recorded as facts and timing only, with no attribution: `LESSONS.md` L16, evidence in `evidence/incident_2026-11-24_1600/`.

## Update 3: canonical brand kit and prototype F (2026-11-25)

**Authority and scope.**
- **Authorised by** the owner at 16:10 ET: the discovery and brand-selection phase is closed, and the consolidation and a bounded implementation are approved.
- **Same rules:** nothing pushed or deployed; no production, Book Terminal, Pulse Check, security, cron or tmux change.
- **Generated** 2026-11-25 18:08 EST from the recorded files.

| Step | Result | Commit |
|---|---|---|
| **Rulings recorded first** | Ivory-banner tint removed. Lower-third provenance: GPT creative session (owner), 12:58 ET, verified by hash. Outro provenance: Hailuo/MiniMax animation from the owner's GPT creative reference. Rulings 4–9 are in `brand/FINAL_ASSET_MANIFEST.md` §0. | `ca96eca21` |
| **Canonical kit** | `brand/canonical/` (115 files in its own manifest) from GPT V2's geometry and locked lockup, with this kit's templates and tooling (`brand/tools/consolidate.py`). Determinism checked twice: 115 files rendered, 115 in the manifest, 0 differ / 115 files rendered, 115 in the manifest, 0 differ. The v1 and GPT V2 files are unchanged. `#C17003` on the tint-free ivory banners measures 3.14, 3.14, 3.17:1. Report: `brand/CONSOLIDATION_REPORT.md`. | `dc673efdc` |
| **Prototype F** | `prototypes/F/`, derived from E (E untouched). Canonical heartbeat, lockup and favicon set; Space Grotesk 600 (ss02 + ss03, approved tracking, self-hosted); Signal Marker; Evidence Strip; Network Instrument; motion slot reserved. | `b85806fa0` |
| **F QA** | `13_F_QA.md`: **44 of 44 checks pass**. That is E's 36 checks re-run on F, plus F's own 8. | `719400179` |
| **Prerequisites and notes** | `14_INTEGRATION_PREREQUISITES.md` (every shared file, Book Terminal points, the Pulse Check contract, zero-inference verification, a dedicated serving tree, rollback); `brand/motion/lower_thirds/IMPLEMENTATION_NOTES.md` (documentation only); this update. | the commit that adds this section |

**F at a glance.**
- **Mobile transfer:** dark 311.5 KB in 24 requests, light 311.6 KB in 24. That includes the self-hosted Space Grotesk (12.9 KB transferred), against the 400 KB budget; E was 291.0 KB.
- **Verification badges** appear only with a record of checked claims and link to it. Here they exist only as labelled fixtures (`?verify=fixture`, `?verify=updated`). `?verify=url-only` shows that a source URL alone gives none.
- **Network Instrument:** minutes between the last 12 blocks against the 10-minute target, from live mempool.space. Block time and polling time are shown apart, with LIVE, STALE and UNAVAILABLE.
- **Preview:** `http://127.0.0.1:5078/F/` (forced states as in `13_F_QA.md` §7).
- **Contact sheets** (compact JPEG, committed): `screenshots/contact_jpg/D_E_F__desktop_full.jpg`, `screenshots/contact_jpg/D_E_F__desktop_viewport.jpg`, `screenshots/contact_jpg/D_E_F__mobile_full.jpg`, `screenshots/contact_jpg/D_E_F__mobile_viewport.jpg`, `screenshots/contact_jpg/F_states__desktop_dark.jpg`, `screenshots/contact_jpg/F_states__desktop_light.jpg`, `screenshots/contact_jpg/F_states__mobile_dark.jpg`, `screenshots/contact_jpg/F_states__mobile_light.jpg`, `screenshots/contact_jpg/F_viewports__dark.jpg`, `screenshots/contact_jpg/F_viewports__light.jpg`. Full-resolution captures stay local; `evidence/F/MANIFEST.json` lists 128 PNGs with SHA-256.

**Open items for the owner:**
- the 4:3 Nostr banner (no GPT V2 layout exists);
- the mobile Commander banner against the tab bar;
- verified 9:16 video safe areas, before any lower-third production;
- self-hosting Inter, Fraunces and JetBrains Mono at integration.

**Production state at this update** (`python3 tools/prod_state_diff.py --out evidence/F/prod_diff_20261125_1808`, read-only):

```
# Production state diff (read-only proof)

Baseline: 2026-11-24 15:03:29 EST · Final: 2026-11-25 18:08:19 EST

- Branch: baseline `combo-letterbox-quoteonly-v2` → final `combo-letterbox-quoteonly-v2`
- HEAD: baseline `aff5e601b8a2` → final `aff5e601b8a2`
- `git status --short` lines: baseline 3756 → final 3768 (+13 / −1)
- `git stash list`: unchanged
- `git worktree list`: changed (see below)
- tmux sessions added: ['homepage_preview'] · removed: ['book_terminal']
- pip packages: baseline 554 → final 554; added none; removed none
- https://protocolpulse.io/ → HTTP 200
- New paths created after the baseline capture: 12 (each needs a named writer before claiming production untouched; a path prefix alone does not attribute it)
(a) runtime=11  (b) other=2  removed=1  -> /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/evidence/F/prod_diff_20261125_1808/PROD_STATE_DIFF.md
```

**Attribution.**
- **Nothing written to the live tree.** This session wrote nothing under `/home/ultron/protocol_pulse`; it only read files there for the proof above.
- **No new paths since Update 2.** The 12 new paths are the same ones recorded and attributed in Update 2, all created before 09:00 ET on 2026-11-25. None has appeared since.
- **tmux.** The `book_terminal` tmux session ended outside this session, which did not touch tmux.
- **Worktrees.** The worktree list changed only by `book-terminal`'s own HEAD and this branch's commits.

## Update 2: brand evolution and prototype E (2026-11-25)

Owner-approved directive relayed 2026-11-25 (brand evolution, Protocol Pulse beyond Bitcoin-only; prototype E). Same worktree and rules; nothing pushed, nothing deployed, no production, Book Terminal, Pulse Check, security, cron or tmux change. This section was generated 2026-11-25 11:54 EST from the recorded files.

| Step | Result | Commit |
|---|---|---|
| **Brand kit** | `brand/`: heartbeat master copied verbatim from the prototypes' `#i-logo` (drawn by eye 2026-11-24, not traced; aligned overlap with the production ribbon 0.391); Fraunces lockups (outlined, OFL); tokens with derived accessible variants; 62 of 62 platform exports pass their checks; 79 of 79 colour pairings pass; deterministic (determinism check: 90 files rendered, 90 in the manifest, 0 differ). Full-resolution exports local only (`brand/export/`, archive `protocol-pulse-brand-kit.zip`). | `1d5639b77` |
| **Prototype E build** | `prototypes/E/index.html` from `_src/E.html` with `core_e.*`, `icons_e.svg`, `chrome_*_e.html`; A–D rebuild byte-identical; dark and light themes; P1 prominence screen; lead slot never manufactured. | `6cf53c739` |
| **E QA** | `10_E_QA.md`: **36 of 36 checks pass** (8/8 acceptance criteria, 13/13 of D's checks re-run on E, 7/7 E checks, 8/8 brand-kit checks). | `8fcfa057c` |
| **Docs** | `11_E_CONCEPT.md`, `12_INTEGRATION_PROPOSAL.md`, `brand/BRAND_GUIDELINES.md`, `brand/PLATFORM_SPECS.md` (official pages fetched 2026-11-25: 9 verified, 4 partial, 5 unverified: X, Instagram and TikTok refused or rendered no text), this update. | the commit that adds this section |

**E at a glance.**
- **Mobile transfer:** dark 291.0 KB in 23 requests, light 291.1 KB in 23 (budget < 400 KB; D was 314.3 KB); counted through the full-page scroll.
- **Lead:** the newest eligible item passing P1 ("UniCredit's Bitcoin Bond …", labelled "Not yet source-checked"). The Coldcard theft and Binance heist items are eligible under D's unchanged E1–E4 but appear only in the lower "More reporting" list.
- **Pulse Check:** no authorised episode exists, so it is one compact card ("Our next Pulse Check is not yet available.") under "Original & amplified"; `?pulse=approved` puts the fixture episode in the hero with LATEST.
- **Preview:** `http://127.0.0.1:5078/E/` (theme follows the OS; `?theme=light|dark`; forced states as in `10_E_QA.md` §6).
- **Contact sheets** (compact JPEG, committed): `screenshots/contact_jpg/D_vs_E__desktop_full.jpg`, `screenshots/contact_jpg/D_vs_E__desktop_viewport.jpg`, `screenshots/contact_jpg/D_vs_E__mobile_full.jpg`, `screenshots/contact_jpg/D_vs_E__mobile_viewport.jpg`, `screenshots/contact_jpg/E_states__desktop_dark.jpg`, `screenshots/contact_jpg/E_states__desktop_light.jpg`, `screenshots/contact_jpg/E_states__mobile_dark.jpg`, `screenshots/contact_jpg/E_states__mobile_light.jpg`, `screenshots/contact_jpg/E_viewports__dark.jpg`, `screenshots/contact_jpg/E_viewports__light.jpg`. Full-resolution captures stay local; `evidence/E/MANIFEST.json` lists 112 PNGs with SHA-256.

**Three-way heartbeat comparison** (owner decision, after the E commits): `brand/COMPARISON_RECOMMENDATION.md`, sheets `brand/previews/COMPARE_01_heartbeat_3way.jpg`, `COMPARE_02_wordmarks.jpg` and `COMPARE_03_banners.jpg`.
- **Candidates:** the production ribbon, this kit's v1 path, and GPT's V2 kit (copied byte-identical to `brand/candidates/gpt_v2/`; its manifest verifies 102 of 102).
- **Scores:** original 25, this kit 24, GPT V2 34 (of 40).
- **Recommendation:** adopt GPT V2's waveform as the canonical flat mark, with this kit's deterministic pipeline, functional colour pair and platform specs. The asset pick-list is in the recommendation.
- **Nothing was regenerated.**

**Owner decisions and open items:**
1. **Heartbeat geometry.**
   - **What this kit uses.** The prototypes' path, drawn by eye, as instructed. It differs measurably from the production ribbon (`BRAND_GUIDELINES.md` §1, `brand/previews/00_provenance_ribbon.jpg`).
   - **Owner decision, 2026-11-25:** hold all regeneration and do not trace a new master. Compare the original, this kit and GPT's independent V2 kit instead. The comparison follows this commit: `brand/COMPARISON_RECOMMENDATION.md` and `brand/previews/COMPARE_0*.jpg`.
2. **Wordmark typeface.** The owner prefers a sans corporate wordmark. Fraunces stays the editorial display face and JetBrains Mono the data face. v1 here is Fraunces; GPT's V2 is Inter Display. Both appear in the comparison.
3. **Brand hierarchy (owner).** The flat mark is the canonical identity; the dimensional mark is a secondary expression. The refinement brief that would have generated v2 assets is on hold, so nothing was regenerated.
4. **Social uploads.** Avatars, banners and the favicon are staged only. This session could not verify the X, Instagram and TikTok sizes.
5. **Integration** of the kit and E. Every shared file is in `12_INTEGRATION_PROPOSAL.md`, including the mobile Commander banner that would cover E's tab bar.

**Production state at this update** (`python3 tools/prod_state_diff.py --out evidence/E/prod_diff_20261125_1154`, read-only; yesterday's committed proof files are unchanged):

```
# Production state diff (read-only proof)

Baseline: 2026-11-24 15:03:29 EST · Final: 2026-11-25 11:54:06 EST

- Branch: baseline `combo-letterbox-quoteonly-v2` → final `combo-letterbox-quoteonly-v2`
- HEAD: baseline `aff5e601b8a2` → final `aff5e601b8a2`
- `git status --short` lines: baseline 3756 → final 3768 (+13 / −1)
- `git stash list`: unchanged
- `git worktree list`: changed (see below)
- tmux sessions added: ['homepage_preview'] · removed: ['book_terminal']
- pip packages: baseline 554 → final 554; added none; removed none
- https://protocolpulse.io/ → HTTP 200
- New paths created after the baseline capture: 12 (each needs a named writer before claiming production untouched; a path prefix alone does not attribute it)
(a) runtime=11  (b) other=2  removed=1  -> /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/evidence/E/prod_diff_20261125_1154/PROD_STATE_DIFF.md
```

**Attribution.** None of the new production paths was written by this session. Every one was created before it started at 08:48 ET, and the session only read `static/favicon.ico`, `static/img/brand/*`, `static/images/*`, `templates/base.html`, `static/css/*` and `static/manifest.json`):
- `data/intelligence_screenshots/cryptoquant_exchange_reserve_20261125_040113.png` created 2026-11-25 04:01:14 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/cryptoquant_hashrate_20261125_040135.png` created 2026-11-25 04:01:35 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/cryptoquant_mempool_size_20261125_040123.png` created 2026-11-25 04:01:23 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/glassnode_hodl_waves_20261125_090054.png` created 2026-11-25 04:00:55 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/glassnode_mvrv_zscore_20261125_090042.png` created 2026-11-25 04:00:43 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/glassnode_puell_multiple_20261125_090027.png` created 2026-11-25 04:00:27 EST: before this session started (08:48 ET); writer not identified by path search
- `data/intelligence_screenshots/glassnode_sopr_20261125_090013.png` created 2026-11-25 04:00:14 EST: before this session started (08:48 ET); writer not identified by path search
- `data/newsletter_queue/sent/20261105_0300_hook.json` created 2026-11-04 22:00:18 EST: birth time predates this session; the same name left `data/newsletter_queue/` (the diff's removed line), so it was moved, by a writer not identified by path search
- `data/sovereign_context/daily_snapshots/2026-11-25.json` created 2026-11-24 19:00:19 EST: before this session started; writer not identified by path search
- `data/video_engine/pipeline_state.db-shm` created 2026-11-24 15:52:37 EST: the SQLite sidecars attributed in the Proof section below (unchanged)
- `data/video_engine/pipeline_state.db-wal` created 2026-11-24 15:52:37 EST: the SQLite sidecars attributed in the Proof section below (unchanged)
- `scripts/tmux_cleanup.sh` created 2026-11-24 17:38:08 EST: the operator's tmux-cleanup patch and backup (attributed 2026-11-24)
- `scripts/tmux_cleanup.sh.bak.20261124` created 2026-11-24 17:38:08 EST: the operator's tmux-cleanup patch and backup (attributed 2026-11-24)
- Worktree HEADs that moved belong to other sessions (book-terminal, pp-lean, lean-release) or to this branch's own commits.

## Update: owner authorisation following GPT review (2026-11-24)

| Step | Result | Commit |
|---|---|---|
| **0. tmux cleanup diff** (time-critical) | `OPS_TMUX_CLEANUP_DIFF.md` and `ops/tmux_cleanup_keep_authorized.patch`: a one-line `KEEP_SESSIONS` addition (`^homepage_reforge$`, `^homepage_preview$`, `^book_terminal`).<br>Dry run at 17:25 ET: unpatched, `homepage_reforge` and `homepage_preview` WOULD_KILL; patched, both kept, and no other decision changes.<br>`bash -n` and `git apply --check` OK. **Not applied to production**: the operator applies it after owner sign-off. | `18d3ce1c1` |
| **Brief amendments** | `08` changelog: A1–A6 applied (no public gate chips; Latest Reporting eligibility; complete claim inventory and a hash over all displayed text; LATEST only ≤ 36 h; composition, budget and zero inference kept); B1–B6 accepted.<br>`SECURITY_FLAG_TURNSTILE.md` remediation amended (double opt-in withholds enrolment and marketing; separate confirmation rate limits; a coordinated fail-closed rollout with rollback).<br>`EVIDENCE_RETENTION.md` proposal written. | `043450001` |
| **Prototype D build** | `prototypes/D/index.html`, built from `_src/D.html` with forked `core_d.*` and `icons_d.svg`; A/B/C byte-identical. Eligibility screen in `prototypes/_data/eligibility.json`. | `a6edaca3d` (WIP before QA) and the QA commit |

**D QA** (`09_D_QA.md`, generated 2026-11-24 18:10 EST): **21 of 21** acceptance criteria and D-checks pass.
- **Mobile initial load:** 314.3 KB in 25 requests, cold (budget < 400 KB; production at 16:58 ET: 3,507 KB in 62 requests). Page HTML 79,988 bytes.
- **Errors:** 0 console, page and HTTP errors in total across the 6 viewport runs.
- **CLS, worst of 3 loads:** mobile 0.0, se 0.0, ipad 0.0, desktop 0.0039, desktop_xl 0.0047.
- **Contrast** (rendered pixels behind glyphs, 5th percentile): mobile 0 below AA, se 0 below AA, ipad 0 below AA, desktop 0 below AA, desktop_xl 0 below AA.
- **Keyboard focus:** mobile 48/48, se 48/48, ipad 48/48, desktop 51/51, desktop_xl 51/51 stops visibly focused.
- **Links:** 46 unique, 0 failing.
- **Forced states:** 10 captured at mobile and desktop (D_all_unavailable, D_authorized_fresh, D_eligibility, D_gates_diagnostics, D_mixed_data, D_no_episode, D_old_episode, D_stale_episode, D_sywh_populated, D_verified_fixture).
- **Contact sheets:** `current | B | D` and `A | B | C | D`, mobile and desktop.
- **Manifest:** 52 files with SHA-256.

**Production state at the time of this update** (`python3 tools/prod_state_diff.py`, read-only, against the 15:03 ET baseline):

```
# Production state diff (read-only proof)

Baseline: 2026-11-24 15:03:29 EST · Final: 2026-11-24 18:10:13 EST

- Branch: baseline `combo-letterbox-quoteonly-v2` → final `combo-letterbox-quoteonly-v2`
- HEAD: baseline `aff5e601b8a2` → final `aff5e601b8a2`
- `git status --short` lines: baseline 3756 → final 3760 (+4 / −0)
- `git stash list`: unchanged
- `git worktree list`: changed (see below)
- tmux sessions added: ['book_terminal_r2', 'homepage_preview'] · removed: ['book_terminal']
- pip packages: baseline 554 → final 554; added none; removed none
- https://protocolpulse.io/ → HTTP 200
- New paths created after the baseline capture: 4 (each needs a named writer before claiming production untouched; a path prefix alone does not attribute it)
(a) runtime=2  (b) other=2  removed=0  -> /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/evidence/PROD_STATE_DIFF.md
```

**Attribution of the new lines:**
- **The two (b) lines** were both created at 17:38:08 ET: the operator's application of the proposed patch, plus its backup. This branch wrote neither.
  - ` M scripts/tmux_cleanup.sh`: sha256 equals the patched version in `OPS_TMUX_CLEANUP_DIFF.md`.
  - `?? scripts/tmux_cleanup.sh.bak.20261124`: byte-identical to the original script (sha256 `4af3989f…`).
- **The (a) lines** are the two SQLite sidecars attributed in the Proof section below, and are unchanged.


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
| Concepts (fair, no recommendation) and GPT's recorded verdicts | `04_CONCEPTS.md` (performance table filled from the records) |
| Components and contract | `05_REUSABLE_COMPONENTS.md` (§2, the site-wide inventory, is **not completed**: the session was killed before its research task reported); `07_PULSE_CHECK_CONTRACT.md` (three gates; §2 "where approvals live today", §3 gate mapping and §7 open questions now filled, with re-verified rows marked) |
| **D · The Living Newsroom: build specification (NOT BUILT)** | `08_D_LIVING_NEWSROOM_BRIEF.md` (Amendments 2 and 3). It goes to GPT for independent review before any build. |
| **Security flag (separate from the redesign)** | `SECURITY_FLAG_TURNSTILE.md`: P0 pending independent verification (see "Security items" below) |
| Visual QA | `06_VISUAL_QA.md`<br>Tools: `capture.py` (now also records every request), `cls_probe.py` (new), `qa_tables.py`, `run_captures.sh` (recovered from the interrupted session), `check_brand.py`, `snapshot_feeds.py`, `build_prototypes.py`<br>Logs: `screenshots/run_captures_log.txt`, `screenshots/run_captures_resume_log.txt` |
| Production proof | `tools/prod_state_diff.py` (now prints when each new path was created); `evidence/PROD_STATE_DIFF.md`; `evidence/prod_git_{baseline,final}/` |
| Ownership boundaries | `02_ISOLATION.md` §7 (proposal: sessions, ports, processes, naming, a check before any kill) |
| Lessons and incident record | `LESSONS.md` (L1–L16; L16 is the 16:00 incident) |
| **Prototype D and its QA** (owner build authorisation) | `prototypes/D/index.html`; `09_D_QA.md` (every `08` §10 criterion with PASS/FAIL and evidence); `screenshots/D/`, `screenshots/states/D_*/`; `evidence/D/` (metrics, a11y, links, state checks, CLS, `MANIFEST.json`)<br>New tools: `a11y_check.py`, `link_check.py`, `state_checks.py`, `cls_probe.py`, `eligibility_screen.py`, `evidence_manifest.py`, `qa_d_report.py`, `run_captures_d.sh` |
| Ops and repository proposals | `OPS_TMUX_CLEANUP_DIFF.md` (since applied by the operator; see Proof); `EVIDENCE_RETENTION.md` |

## Results (every number below is read from a recorded file)

**Visual QA batch, 15:48–15:57 ET** (`06_VISUAL_QA.md` §6; criteria Q1–Q8 applied by `qa_tables.py`):
- Production passes 0 of 6 runs.
- A, B and C pass 18 of 18 runs.

| Mobile 390 × 844 | Requests | Transferred | FCP | LCP proxy | CLS proxy | Console errors | Page errors | HTTP ≥ 400 | Taps < 44 |
|---|---|---|---|---|---|---|---|---|---|
| Production (current) | 62 | 3,507 KB | 3172 ms | 3748 ms | 0.0008 | 3 | 1 | 3 | 29 |
| A · Terminal | 21 | 336 KB | 532 ms | 532 ms | 0.0592 | 0 | 0 | 0 | 0 |
| B · Newsroom | 23 | 360 KB | 728 ms | 900 ms | 0 | 0 | 0 | 0 | 0 |
| C · Superapp | 21 | 422 KB | 616 ms | 1088 ms | 0.0005 | 0 | 0 | 0 | 0 |

**Resumed session, 16:29–16:32 ET** (A, B, C at all 5 viewports; `06` §6, `evidence/resume_render_check/`):
- 15 runs in total.
- Errors: 0 console, 0 page, 0 HTTP ≥ 400.
- Layout: 0 px of horizontal overflow, 0 touch targets under 44 px.
- CLS of 0.10 or more: A ipad 0.2838. `cls_probe.py` then loaded A at iPad size 15 more times: worst CLS 0.0489.
- Contact sheets: 20 built. `verify`: PASS (70 screenshot checks). Brand check: PASS.

**Measured findings added by the resumed session:**
- the Pulse Check approval landscape (`07` §2–3);
- the article verification fields (`08` §6.1);
- production's dependency bytes (`08` §8);
- the Turnstile fail-open (`SECURITY_FLAG_TURNSTILE.md`).

## Preview

Server: tmux `homepage_preview`, `python3 -m http.server 5078 --bind 127.0.0.1` (Amendment 1). **Localhost only:**
- `http://127.0.0.1:5078/` (index with QA links) · `http://127.0.0.1:5078/A/` · `http://127.0.0.1:5078/B/` · `http://127.0.0.1:5078/C/` · **`http://127.0.0.1:5078/D/`**
- QA states: `?demo=mixed`, `?demo=stale`, `?demo=unavailable`, `?pulse=absent`, `?demo=returning` (C and D)
- D only:
  - `?pulse=approved|stale|old|pending|rejected|withdrawn|invalid`
  - `?verify=fixture`
  - `?qa=gates`, `?qa=eligibility` (internal diagnostics)
  - all documented in `09_D_QA.md` §4

`hostname -I` → `192.168.1.152 192.168.1.175 169.254.3.1 172.17.0.1`. These addresses do **not** serve the preview, because the server is bound to 127.0.0.1. External viewing needs an owner-authorised secure mechanism (e.g. an SSH tunnel the owner opens: `ssh -L 5078:127.0.0.1:5078 <host>`). None was set up.

**Preview restarted 16:28 ET.** The resumed session started it in tmux `homepage_preview` with the exact command from the resume instructions. Checks:
- it listens on `127.0.0.1:5078` only;
- the index, A, B and C pages answer HTTP 200;
- the four LAN addresses above refuse connections.

**Risk.** The cron job `scripts/tmux_cleanup.sh` (every even hour; next run 18:00 ET) kills any session whose name is not on its keep-list, unless the pane's last three lines contain one of six words (`LESSONS.md` L16). The preview pane shows only request logs, so the 18:00 run is likely to remove it. This branch does not edit the job; owner options are in `02_ISOLATION.md` §7.

## Screenshots and contact sheets

- Production baseline: `screenshots/current/` (5 viewports + throttled mobile, `metrics.json`, `evidence/`)
- Prototypes: `screenshots/A/`, `screenshots/B/`, `screenshots/C/` (same set)
- Forced states: `screenshots/states/{A_mixed,A_stale,A_unavailable,B_mixed,B_pulse_absent,C_returning,C_unavailable_absent}/`
- Contact sheets: `screenshots/contact/<viewport>_<viewport|full>__A_B_C.png` and `…__current_A_B_C.png` (viewports: mobile, se, ipad, desktop, desktop_xl). All 20 now exist; the 3 the interruption cut off were built by the resumed session.
- Resumed render check (metrics only, PNGs not committed): `evidence/resume_render_check/`. Production request list, every request: `evidence/prod_requests_mobile.json`.

## Local commits (unpushed)

```
46c0efbaa homepage-reforge steps 4-7 (WIP, session ended before final commit): prototypes A/B/C, concepts, components, visual QA, Pulse Check contract, report, screenshots
eafe5c033 homepage-reforge step 3: product-audit review packet for chat-based GPT/Grok/Gemini review
f6ea42149 homepage-reforge step 2: isolation, ownership boundary, shared-file list (served tree), landing and rollback plan
4dba4283f homepage-reforge step 1: read-only audit of the served homepage, capture tool, production baseline
```

The commit that adds this report, `08`, `SECURITY_FLAG_TURNSTILE.md` and the resumed-session evidence comes next. Its hash is quoted from git's own output in the session's final status.

## Open questions (owner / GPT)

1. **Direction:** answered by GPT's review (Amendment 2, recorded in `04_CONCEPTS.md`): B's editorial identity, A's compact instruments, C's retention features, combined as D. **Open:** GPT's independent review of `08_D_LIVING_NEWSROOM_BRIEF.md`, then the owner's approval to build. Its build questions B1–B6 have defaults; I1–I8 can wait for integration.
2. **Pulse Check producer:** will the pipeline team own `data/publications/pulse_check/latest.json`, and who records each gate (`07` §3, §7)?
3. **Taxonomy and ranking:** who defines MARKETS / NETWORK / POLICY categories and the editorial rank behind the Intelligence Brief? Neither exists in the data today.
4. **Lightning capacity:** drop it from the rail, or fund a fresher source? (mempool.space stats are stale and inconsistent, `LESSONS.md` L9.)
5. **Content relevance:** general AI/tech stories are published under "Bitcoin" (5 of the 12 newest). Is that an editorial or a pipeline decision?
6. **Book shelf feed:** can Book Terminal expose `{title, author, cover_url, href}` (their registry v2 lacks `cover_url`/`href`)?
7. **Article verification:** today no article carries any verification signal (`evidence/editorial_fields.txt`: 0 of the last 200). D features verified articles only (`08` §6), so its featured band starts as "Latest reporting" until editorial verification exists.
8. **Site-wide component inventory** (`05` §2): not completed; needed before integration, not to build D.

## Security items (separate from the redesign)

| Item | Severity | Where | Status |
|---|---|---|---|
| **Turnstile CAPTCHA fails open.** The shared check passes an empty token, a missing secret or any exception. It guards `POST /login` and `POST /api/newsletter/subscribe`, which sends a welcome email to any address it is given. | **P0, pending independent verification** | `SECURITY_FLAG_TURNSTILE.md` (evidence by file:line, attack surface, a verification procedure that never touches production, fix direction) | flagged; no security code changed; no production submissions |
| pp_publisher's Telegram approval gate accepts any member of the chat when `TELEGRAM_OWNER_ID` is unset, and never checks the nonce in the reply | to be rated by the owner | `07_PULSE_CHECK_CONTRACT.md` §2, row 9 | flagged; whether the owner id is configured is unverified (the env file was not opened) |
| A relay token in plaintext in `CONSTITUTION.md:71` (rotate?), and JWT/SESSION fallback secrets | to be rated by the owner | `01_AUDIT.md` §10 | flagged in the first session; not copied anywhere |

## Approvals awaited

| Approval | Why |
|---|---|
| **Push** of `homepage-reforge` (incl. ~111.3 MB of PNG screenshots) | experimental commits stay local until approved |
| ~~GPT review of the D specification~~ | done: owner authorisation following GPT review, 2026-11-24 |
| ~~Prototype D build~~ | done: built and QA'd (`09_D_QA.md`). **Integration of D needs separate authorisation.** |
| **Commit the tmux cleanup patch in production** | Applied by the operator before 18:00 ET: the production script's sha256 equals the patched version in `OPS_TMUX_CLEANUP_DIFF.md`, and the 18:00 run logged "removed 0 idle sessions". It is not yet committed in the production tree (`git status`: ` M scripts/tmux_cleanup.sh`), so the commit is the operator's or owner's. |
| **Evidence retention** | `EVIDENCE_RETENTION.md`: a proposal; nothing deleted, no history rewritten |
| **Shared-file changes** | `templates/base.html`, `static/css/pp-*.css`, `static/js/main.js`, `core/routes_pages.py` (conflicts with Book Terminal), `core/routes_helpers.py`: written proposals in `02` §3, `05`, `08` §8 (Bootstrap, the duplicate `pp-main.css`) |
| **Cross-LLM spend** | `03_PRODUCT_AUDIT.md`: the automated run was NOT RUN; the chat-based packet is ready. Also required before any merge (`CROSS_LLM_AUDIT_LAW.md`). |
| **Security fix and verification** | `SECURITY_FLAG_TURNSTILE.md` §3–4: an independent verification, then a fix by the owner or a security reviewer |
| **Cleanup-job and ownership decisions** | `02_ISOLATION.md` §7 (a)–(d); the 18:00 ET run applies the same rules to this workstream's sessions |
| **The two SQLite sidecar files in production** | see Proof below: remove, or leave for the database's next writer. This is the owner's decision. |
| **External preview access** | an SSH tunnel or other secure mechanism, opened by the owner |

## Proof: production state, nothing installed, production up

Output of `python3 tools/prod_state_diff.py`, run as this report was written. It compares production unfiltered against the 15:03 ET baseline, read-only:

```
# Production state diff (read-only proof)

Baseline: 2026-11-24 15:03:29 EST · Final: 2026-11-24 17:07:46 EST

- Branch: baseline `combo-letterbox-quoteonly-v2` → final `combo-letterbox-quoteonly-v2`
- HEAD: baseline `aff5e601b8a2` → final `aff5e601b8a2`
- `git status --short` lines: baseline 3756 → final 3758 (+2 / −0)
- `git stash list`: unchanged
- `git worktree list`: changed (see below)
- tmux sessions added: ['book_terminal_r2', 'homepage_preview'] · removed: ['book_terminal']
- pip packages: baseline 554 → final 554; added none; removed none
- https://protocolpulse.io/ → HTTP 200
- New paths created after the baseline capture: 2 (each needs a named writer before claiming production untouched; a path prefix alone does not attribute it)
(a) runtime=2  (b) other=0  removed=0  -> /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/evidence/PROD_STATE_DIFF.md
```

- Full classified diff: `evidence/PROD_STATE_DIFF.md`.
- Raw unfiltered status, before and after: `evidence/prod_git_baseline/status_short.txt`, `evidence/prod_git_final/status_short.txt`.
- The tmux sessions added are `book_terminal_r2`, made by another workstream, and `homepage_preview`, restarted here per instructions. The `book_terminal` session listed at the 14:41 ET baseline no longer exists. tmux records no end time for it; `LESSONS.md` L16 lists a pane that ended at 15:54 ET but does not map it to any session.

**One production side effect of this workstream, attributed:**
- **What:** `data/video_engine/pipeline_state.db-wal` (0 bytes) and `pipeline_state.db-shm` (32 KB).
- **When:** created at 15:52:37 ET.
- **How:** 1.2 s after the interrupted session's read-only research task opened that WAL-mode database with `?mode=ro`. SQLite creates both sidecars when they are missing (`LESSONS.md` L13).
- **Unchanged:** the database file itself (mtime 2026-03-01).
- **Not removed:** deleting the files would be another write to production, so the decision is the owner's.
- **If removing them:** first confirm that no process holds the database open (e.g. `fuser data/video_engine/pipeline_state.db`). The `-wal` is empty, so no data is lost.

Any other new path in production appears in the diff above with its creation time. The resumed session read SQLite only with `immutable=1`, which creates no files, and compared the folder listing before and after.
