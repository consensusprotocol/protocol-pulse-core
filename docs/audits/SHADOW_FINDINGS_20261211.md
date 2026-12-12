# Shadow Build Findings — 11 Dec 2026

Defects observed outside shadow scope during the read-first audit.
These files are NOT modified by this build; findings are for the main chat.

## Finding 1: Module-level SHADOW_OUT constant

**File:** m1/shadow/provider.py (new, shadow scope)
**What:** The `SHADOW_OUT` constant reads `PP_SHADOW_OUT` at import time. For test isolation, the 401 handler now reads the env var dynamically. All other shadow modules should follow the same pattern for testability.

## Finding 2: checks.csv lacks heard_words and predecessor_text

**File:** record/checks.csv (read-only, record scope)
**What:** GAPS.md documents that step A, the second listen, and the line checks do not keep heard_words or predecessor_text. The shadow replay marks these rows as `reconstructed=true` and excludes them from the parity tally, as spec requires. No change needed; the count is reported.

## Finding 3: record.sqlite schema

**File:** /home/ultron/pp_record/record.sqlite (read-only)
**What:** The `checks` table does not join to cuts by heard_words. The shadow replay must reconstruct inputs from the cut's canonical text, which may differ from what the model saw. This is a known gap per GAPS.md.
