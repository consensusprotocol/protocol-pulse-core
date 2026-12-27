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

## (a) Expected runtime data writes by live pipelines: 2

| status | path | created (ET) | likely writer (code that references the path) |
|---|---|---|---|
| `??` | `data/video_engine/pipeline_state.db-shm` | 2026-11-24 15:52:37 EST | writer not found by path search |
| `??` | `data/video_engine/pipeline_state.db-wal` | 2026-11-24 15:52:37 EST | writer not found by path search |

## (b) Anything else: 2 (must be 0)

- ` M scripts/tmux_cleanup.sh` (created 2026-11-24 17:38:08 EST)
- `?? scripts/tmux_cleanup.sh.bak.20261124` (created 2026-11-24 17:38:08 EST)

## Lines present at baseline and gone at the end: 0

(none)

## Worktree list changes (other sessions)

- added: `/home/ultron/worktrees/book-terminal                                                                                           daf7b5a10 [book-terminal]`
- added: `/home/ultron/worktrees/homepage-reforge                                                                                        770a90329 [homepage-reforge]`
- added: `/home/ultron/worktrees/pp-lean                                                                                                 64d678199 [pp-lean]`
- added: `/home/ultron/worktrees/pp-lean-release                                                                                         cf2035dad [lean-release]`
- removed: `/home/ultron/worktrees/book-terminal                                                                                           94c3f5fa8 [book-terminal]`
- removed: `/home/ultron/worktrees/homepage-reforge                                                                                        aff5e601b [homepage-reforge]`
- removed: `/home/ultron/worktrees/pp-lean                                                                                                 344f19c65 [pp-lean]`
