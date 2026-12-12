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
