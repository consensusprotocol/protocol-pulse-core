# Shadow Run Log — 11 Dec 2026

## C1: Regression Tests and Deferred Suites

**Run at:** 23:02 ET, 11 Dec 2026
**In-flight check:** CLEAR (attempt 14 ABSTAINED at 22:50 ET; no pipeline processes)

### regression_test.sh
- **Result:** 1 FAIL (pre-existing), all others PASS
- **The FAIL:** `outro_branded.mp4` missing — binary asset not present in any git worktree (also missing in pp-m1). Pre-existing; not caused by shadow build.
- **Exit code:** 2 (due to the pre-existing asset FAIL)

### tests/m1 (full suite)
- **Result:** 471 passed, 0 failed, 68 subtests passed in 33.28s

### tests/m1/test_m1_lockstep.py (lock suite)
- **Result:** 9 passed in 4.88s

### Shadow unit tests (tests/m1/shadow, tests/pipeline/test_prefilter.py, tests/pipeline/test_model_health.py)
- **Result:** 63 passed in 0.41s

**Total FAILs caused by shadow build: 0**

## C2: Real Heimdall Replay — out_edge (text role)

**Run at:** 23:41–23:45 ET, 11 Dec 2026
**In-flight check:** CLEAR (attempt 14 ABSTAINED at 22:50 ET)
**Backend:** heimdall:qwen/qwen3.8-27b@low (matches production out_edge role)
**Budget used:** 42 of 400 calls/day

### Results (42 out_edge checks from record DB)

| Metric | Value |
|---|---|
| Total decisions | 42 |
| Non-empty rate | 38/42 = 90.5% |
| Agreement (on passes) | 37/38 = 97.4% (lower 92.2%, upper 100.0%) |
| Agreement (on refusals) | 0/0 = n/a (only 1 FAIL in record; shadow called it COMPLETE) |
| Disagree | 1 |
| Unmeasured (empty) | 4 |
| Reconstructed | 42 (all — heard_words reconstructed from cut text per GAPS.md) |
| Median latency | 5639 ms |

### The 1 disagree

- **cut_id:** 167c47af5f663e3a41c2
- **Record verdict:** FAIL (not complete — `finishes_at: 0`, the "And so I do think..." sentence)
- **Shadow verdict:** COMPLETE ("The last sentence is a complete thought stating the quantum risk applies to all cryptography, not just crypto; the following sentence is a new conclusion drawn from it, not a continuation.")
- **Note:** This is the only recorded FAIL in the out_edge set. The shadow's reconstruction lacks the "before" context (unavailable in replay), which may affect the judgment. The original checker saw full context.

### The 4 empties

All from the same cut_id `842e687c887fa8bdcfb4` (4 duplicate check rows in the DB for this moment). The model returned empty content on each; latencies 6.0–7.4s suggest the model processed but produced no text. Classified UNMEASURED per spec.

### Ingest yield fix

The initial yield check triggered on historical "FAIL" text in the ingest state file. Fixed to check only the last 500 chars of the file for active Plan B indicators within the last 2 minutes.

## C3: cross_llm_audit.py

**Assessed at:** 23:50 ET, 11 Dec 2026
**Diff generated:** /home/ultron/pp_shadow_out/diff_cycle1.patch (2,959 lines, 2,852 additions across 19 files)

### Models it calls
- **Cycle 1:** Gemini (via GEMINI_API_KEY), GPT-4o (via OPENAI_API_KEY), Grok (via XAI_API_KEY through xai_gateway.py)
- **Cycle 2:** Same 3 models again (if score < 85 or feature is HIGH_STAKES)
- **Consensus synthesis:** One of the 3 models (varies)

### Estimated cost
- **Per cycle:** 3 LLM calls, each ~3,000-line prompt (~6,000 tokens input, ~2,000 tokens output)
  - Gemini: ~$0.00 (free tier)
  - GPT-4o: ~$0.03–0.05
  - Grok: Routes through xai_gateway.py with XAI_API_KEY (the production key with $1.00/day guard and Telegram alert)
- **Total (1 cycle):** ~$0.05–0.10
- **Total (2 cycles):** ~$0.10–0.20
- **Guard:** xai_gateway.py books against the production xAI daily guard ($1.00/day). After attempt 14 spent $0.76, room is ~$0.24.

### Why it cannot run

1. **GEMINI_API_KEY not set.** The .env has `GEMINI_API_KEY_MEDLEY` but not `GEMINI_API_KEY`. The script checks for the exact name and exits on missing keys.
2. **No `--diff` interface.** The script takes `--feature <name>` and looks it up in its FEATURE_MAP. It cannot audit an arbitrary diff file. Adding "pp-shadow" to FEATURE_MAP requires editing `/home/ultron/protocol_pulse/utils/cross_llm_audit.py`, which is outside the scope allowed by rule D (no edits outside pp-shadow).
3. **xAI guard room uncertain.** After attempt 14's $0.76, the xAI daily guard may have ~$0.24 left. The audit's Grok call could consume some of that; if the guard fires, it sends a Telegram alert.

### Decision

Deferred. The script's own guard (missing GEMINI_API_KEY) prevents it from running. The scope rule (D) prevents adding the feature entry. Record this for the main chat to address if desired.
