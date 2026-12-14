# CONSENSUS: Nostr OG lookback 72 h (one window for the worker REQ and the article source)

Change: services/nostr_feed_worker.py (NOSTR_OG_LOOKBACK_HOURS = 72; SINCE_S derived from it),
services/article_automation.py (imports the constant; _nostr_og_source passes it as hours), and
tests/test_nostr_og_feed.py (one new behavioural test). The files audited are hashed in SHA256_AS_AUDITED.txt.

Tool: heimdall-audit, effort medium, 32,768-token reply budget.
- Shown in full: the worker and the unchanged nostr_radar_bridge.py.
- Shown as a diff: all three changed files.
- QUESTION.txt cites the unchanged guards by file:line.

Panel and result (2026-12-14, 09:53-09:58 ET, $0.0065 vendor-reported):
- qwen27b (qwen/qwen3.8-27b): PASS, 0 findings, confidence 0.92. Its reasoning (24.6k chars) covers the import
  semantics of line 25 and the default and passed hours of get_article_priority_topic.
- gemma (google/gemma-4-31b-it): PASS, 0 findings. Its reasoning (9k chars) walks the five checks.
- gptoss (openai/gpt-oss-20b): PASS, 0 findings. Its reasoning (89.7k chars, repetitive) concludes on each check:
  - check 1: one constant for both windows;
  - check 2: line 25 imports an already-loaded module;
  - check 3: the cache of 50 and limit of 100 are well above the volume;
  - check 4: a 1 s difference at the edge does not matter;
  - check 5: the test fails when the two windows differ.

Cycle 2 did not run: heimdall-audit cross-examines only cycle-1 findings, and there were none.

Second pass (mine): what the reviewers did not settle, and the evidence for it.
- Age term in scoring (check 3): qwen touched on it only in passing, and gptoss not at all. The new test answers it:
  a signed tier-1 note 71 h old still becomes the article source (min_score 40). The dry run of 2026-12-14 picked
  Jeff Booth's 42.7 h old note with score 105.
- Both halves (check 5): two mutations in scratch copies each fail the new test, and only that test. One widened
  only the worker (article hours back to 24). The other widened only the article source (worker SINCE_S back to 24 h).

Verdict: MERGE. 0 findings at any severity.

Not judged here:
- the value 72, which the owner chose;
- the save error that stops every daemon article cycle, which predates the change;
- is_top_og, which predates the change.
