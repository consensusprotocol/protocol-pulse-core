# OPS — `scripts/tmux_cleanup.sh`: protect the authorised sessions (PROPOSED DIFF, NOT APPLIED)

**Status: proposal, not applied.** The owner approved it in principle (owner authorisation following GPT review, Step 0). The operator applies it separately, after the owner signs off. This branch did **not** touch the production tree: no file edited, no session renamed, no cron change. Prepared 2026-11-24 17:25 EST.

**Why.**
- `LESSONS.md` L16: at 16:00 ET this job logged "removed 2 idle sessions", the same minute `homepage_reforge` and `homepage_preview` ended.
- The dry run below shows the unpatched job **would kill both of them now**: they are not in `KEEP_SESSIONS`, and their pane text does not match its keep words.
- Next run: **18:00 ET** (crontab `0 */2 * * *`), then every even hour.

## (a) The exact unified diff

Target: `/home/ultron/protocol_pulse/scripts/tmux_cleanup.sh`.
- sha256 before: `4af3989fe7bdaafe771a59afe35e99862a954ab84eac654888df0ed68a54d9c8`.
- The production copy is identical to its last commit, `d77380df9` (`git status --short` is empty for this path).
- The patch file is `ops/tmux_cleanup_keep_authorized.patch` (sha256 `825f7d3f1d74c8467e1cd6ba90113d89c1647d93bfd2293086b98edc7c0f4a04`).
- sha256 after applying it: `35525c7890c5f859218e1a8c8dac0267b89ff94f2606d9f6b62d49807c8fc8ed`.

```diff
--- a/scripts/tmux_cleanup.sh
+++ b/scripts/tmux_cleanup.sh
@@ -2,7 +2,7 @@
 # Auto-cleanup dead/idle tmux sessions older than 2 hours
 # Preserves: watchdog_llm, yespbx_* (yespbx.com site + tunnel, see ~/yespbx/GUIDE.md), pipeline, render_forensic, media_audit, intel_audit, oracle_forensic, sovereign_context, panopticon
 
-KEEP_SESSIONS="watchdog_llm|yespbx_|hanson|hh_|ep18_|boomers_|codex|pipeline|render_forensic|media_audit|intel_audit|oracle_forensic|sovereign_context|panopticon|zombie_fix|join_redesign"
+KEEP_SESSIONS="watchdog_llm|yespbx_|hanson|hh_|ep18_|boomers_|codex|pipeline|render_forensic|media_audit|intel_audit|oracle_forensic|sovereign_context|panopticon|zombie_fix|join_redesign|^homepage_reforge$|^homepage_preview$|^book_terminal"
 
 CLEANED=0
 while IFS= read -r line; do
```

**What changes:** only the value of `KEEP_SESSIONS`. Three anchored alternatives are appended to the existing `grep -E` alternation:

| Pattern | Matches |
|---|---|
| `^homepage_reforge$` | that exact name |
| `^homepage_preview$` | that exact name |
| `^book_terminal` | the prefix: `book_terminal`, `book_terminal_r2`, … |

**What does not change:**
- every existing `KEEP_SESSIONS` entry;
- the pane-text rule (`Running|running|bypass permissions|Rendering|Encoding|Auditing`);
- the kill and log logic;
- the cron cadence (crontab line 21);
- the header comments, left as they are although both are already out of date ("older than 2 hours" has no code behind it; the "Preserves:" list is shorter than `KEEP_SESSIONS`). They are flagged in `02_ISOLATION.md` §7 (d), not edited.

## (b) Dry-run test (scratchpad copies only)

**Method.**
1. Copy the live script to the scratchpad and patch the copy.
2. Turn both copies (before, after) into a test harness. The changes below exist only in the harness:
   - the `tmux kill-session` line is replaced by `echo WOULD_KILL`;
   - the two `continue` branches also print why a session is kept;
   - the final log line prints to stdout instead of appending to the production log.
3. Run each against the live `tmux ls`.

The harness reads pane text with `tmux capture-pane`, exactly as the cron job does, and prints only decisions, never pane contents. Harness versus original:

```diff
--- original
+++ dry-run-harness
@@ -9,16 +9,16 @@
     SESSION=$(echo "$line" | cut -d: -f1)
     # Skip sessions we want to keep
     if echo "$SESSION" | grep -qE "$KEEP_SESSIONS"; then
-        continue
+        echo "KEEP (name pattern)  $SESSION"; continue
     fi
     # Check if session has any running processes (not just idle shell)
     PANE_OUTPUT=$(tmux capture-pane -t "$SESSION" -p 2>/dev/null | tail -3)
     # If session shows "running" or recent CC activity, keep it
     if echo "$PANE_OUTPUT" | grep -qE "Running|running|bypass permissions|Rendering|Encoding|Auditing"; then
-        continue
+        echo "KEEP (pane text)     $SESSION"; continue
     fi
     # Kill idle sessions
-    tmux kill-session -t "$SESSION" 2>/dev/null && CLEANED=$((CLEANED+1))
+    echo "WOULD_KILL           $SESSION" && CLEANED=$((CLEANED+1))
 done < <(tmux ls 2>/dev/null)
 
-echo "[$(date '+%Y-%m-%d %H:%M')] Tmux cleanup: removed $CLEANED idle sessions. Active: $(tmux ls 2>/dev/null | wc -l)" >> ~/protocol_pulse/logs/tmux_cleanup.log
+echo "[$(date '+%Y-%m-%d %H:%M')] Tmux cleanup: removed $CLEANED idle sessions. Active: $(tmux ls 2>/dev/null | wc -l)"   # dry run: printed, not appended to the production log
```

**Before the patch** (unmodified rules):

```
# dry run (before patch) at 2026-11-24 17:25:17 EST against live tmux ls (23 sessions)
KEEP (pane text)     book_terminal_r2
KEEP (pane text)     favicon
KEEP (pane text)     golds_research
KEEP (name pattern)  golds_site_pipeline
WOULD_KILL           homepage_preview
WOULD_KILL           homepage_reforge
KEEP (name pattern)  pipeline_heimdall_agent
KEEP (name pattern)  pipeline_pi_receipts
KEEP (name pattern)  pipeline_pp_backtest
KEEP (name pattern)  pipeline_pp_dod
KEEP (name pattern)  pipeline_pp_ingest
KEEP (name pattern)  pipeline_pp_ingest_watch
KEEP (name pattern)  pipeline_pp_judge
KEEP (name pattern)  pipeline_pp_lean
KEEP (name pattern)  pipeline_pp_lockcheck
KEEP (name pattern)  pipeline_pp_scorer
KEEP (name pattern)  pipeline_pp_selectid
KEEP (name pattern)  pipeline_pp_sessionwatch
KEEP (name pattern)  pipeline_pp_tests
KEEP (name pattern)  pipeline_pp_wordpass
KEEP (name pattern)  watchdog_llm
KEEP (name pattern)  yespbx_site
KEEP (name pattern)  yespbx_tunnel
[2026-11-24 17:25] Tmux cleanup: removed 2 idle sessions. Active: 23
```

**After the patch:**

```
# dry run (after patch) at 2026-11-24 17:25:17 EST against live tmux ls (23 sessions)
KEEP (name pattern)  book_terminal_r2
KEEP (pane text)     favicon
KEEP (pane text)     golds_research
KEEP (name pattern)  golds_site_pipeline
KEEP (name pattern)  homepage_preview
KEEP (name pattern)  homepage_reforge
KEEP (name pattern)  pipeline_heimdall_agent
KEEP (name pattern)  pipeline_pi_receipts
KEEP (name pattern)  pipeline_pp_backtest
KEEP (name pattern)  pipeline_pp_dod
KEEP (name pattern)  pipeline_pp_ingest
KEEP (name pattern)  pipeline_pp_ingest_watch
KEEP (name pattern)  pipeline_pp_judge
KEEP (name pattern)  pipeline_pp_lean
KEEP (name pattern)  pipeline_pp_lockcheck
KEEP (name pattern)  pipeline_pp_scorer
KEEP (name pattern)  pipeline_pp_selectid
KEEP (name pattern)  pipeline_pp_sessionwatch
KEEP (name pattern)  pipeline_pp_tests
KEEP (name pattern)  pipeline_pp_wordpass
KEEP (name pattern)  watchdog_llm
KEEP (name pattern)  yespbx_site
KEEP (name pattern)  yespbx_tunnel
[2026-11-24 17:25] Tmux cleanup: removed 0 idle sessions. Active: 23
```

**Decisions that changed** (`diff` of the sorted decision lists, before → after):

```
1c1
< book_terminal_r2 : KEEP (pane text)
---
> book_terminal_r2 : KEEP (name pattern)
5,6c5,6
< homepage_preview : WOULD_KILL homepage_preview 
< homepage_reforge : WOULD_KILL homepage_reforge 
---
> homepage_preview : KEEP (name pattern)
> homepage_reforge : KEEP (name pattern)
```

**Result:**
- `homepage_reforge` and `homepage_preview` move from WOULD_KILL to KEEP (name pattern).
- `book_terminal_r2` moves from KEEP (pane text) to KEEP (name pattern).
- No other session's decision changes.

## (c) Syntax and apply checks

```
bash -n tmux_cleanup.orig.sh: OK (exit 0)
bash -n tmux_cleanup.patched.sh: OK (exit 0)
bash -n dryrun_before.sh: OK (exit 0)
bash -n dryrun_after.sh: OK (exit 0)
```

`git apply --check` against a scratch copy of the original file, at the same path:

```
Checking patch scripts/tmux_cleanup.sh...
```

## Applying it (operator, after the owner signs off; not done by this branch)

```bash
cd /home/ultron/protocol_pulse
sha256sum scripts/tmux_cleanup.sh            # expect 4af3989fe7bdaafe771a59afe35e99862a954ab84eac654888df0ed68a54d9c8
git apply --check /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/ops/tmux_cleanup_keep_authorized.patch
git apply /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/ops/tmux_cleanup_keep_authorized.patch
bash -n scripts/tmux_cleanup.sh && sha256sum scripts/tmux_cleanup.sh   # expect 35525c7890c5f859218e1a8c8dac0267b89ff94f2606d9f6b62d49807c8fc8ed
```

**Commit it** under the production tree's own rules, outside any render-lock window.

**Rollback:**

```bash
git -C /home/ultron/protocol_pulse apply -R <the patch>
# or
git -C /home/ultron/protocol_pulse checkout -- scripts/tmux_cleanup.sh   # before the commit
```

The next scheduled run picks the change up automatically; cron needs no change.
