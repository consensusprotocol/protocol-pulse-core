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

## (a) Expected runtime data writes by live pipelines: 11

| status | path | created (ET) | likely writer (code that references the path) |
|---|---|---|---|
| `??` | `data/intelligence_screenshots/cryptoquant_exchange_reserve_20261125_040113.png` | 2026-11-25 04:01:14 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/cryptoquant_hashrate_20261125_040135.png` | 2026-11-25 04:01:35 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/cryptoquant_mempool_size_20261125_040123.png` | 2026-11-25 04:01:23 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/glassnode_hodl_waves_20261125_090054.png` | 2026-11-25 04:00:55 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/glassnode_mvrv_zscore_20261125_090042.png` | 2026-11-25 04:00:43 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/glassnode_puell_multiple_20261125_090027.png` | 2026-11-25 04:00:27 EST | writer not found by path search |
| `??` | `data/intelligence_screenshots/glassnode_sopr_20261125_090013.png` | 2026-11-25 04:00:14 EST | writer not found by path search |
| `??` | `data/newsletter_queue/sent/20261105_0300_hook.json` | 2026-11-04 22:00:18 EST | writer not found by path search |
| `??` | `data/sovereign_context/daily_snapshots/2026-11-25.json` | 2026-11-24 19:00:19 EST | writer not found by path search |
| `??` | `data/video_engine/pipeline_state.db-shm` | 2026-11-24 15:52:37 EST | writer not found by path search |
| `??` | `data/video_engine/pipeline_state.db-wal` | 2026-11-24 15:52:37 EST | writer not found by path search |

## (b) Anything else: 2 (must be 0)

- ` M scripts/tmux_cleanup.sh` (created 2026-11-24 17:38:08 EST)
- `?? scripts/tmux_cleanup.sh.bak.20261124` (created 2026-11-24 17:38:08 EST)

## Lines present at baseline and gone at the end: 1

- `?? data/newsletter_queue/20261105_0300_hook.json`

## Worktree list changes (other sessions)

- added: `/home/ultron/worktrees/book-terminal                                                                                           0704f9fe5 [book-terminal]`
- added: `/home/ultron/worktrees/homepage-reforge                                                                                        719400179 [homepage-reforge]`
- added: `/home/ultron/worktrees/pp-lean                                                                                                 f6bb036c0 [pp-lean]`
- added: `/home/ultron/worktrees/pp-lean-release                                                                                         0ab66236c [lean-release]`
- removed: `/home/ultron/worktrees/book-terminal                                                                                           94c3f5fa8 [book-terminal]`
- removed: `/home/ultron/worktrees/homepage-reforge                                                                                        aff5e601b [homepage-reforge]`
- removed: `/home/ultron/worktrees/pp-lean                                                                                                 344f19c65 [pp-lean]`
