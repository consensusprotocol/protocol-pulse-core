# Heimdall audit

**Question:** CONTEXT. Protocol Pulse runs a long-lived "master automation" daemon (master_automation.py, started by hand from the repo root with `python3 master_automation.py`). Other sessions made three small edits on Dec 8-10 2026 and never committed them. They already run in production. A first audit round found that one of them armed an X auto-post against the owner's stop; a second round found no blocking issue and one small defect. This third round reviews the edits together with the fixes from both rounds. The diff (against the last commit) is shown. The two changed Python files and the gateway are shown in full, and so are the new test file and the unchanged services/nostr_feed_worker.py and services/nostr_radar_bridge.py.

THE CHANGE:
- master_automation.py:
  - Line 23: `from dotenv import load_dotenv; load_dotenv()`. NEW in this round: it runs just below the module docstring (lines 2-22) instead of above it, still before every import.
  - Lines 33-34: imports start_nostr_worker and get_nostr_feed_stats.
  - main() line 423: start_nostr_worker() before MasterAutomation().
  - Since round 2: _x_autopost_allowed() at line 52, true only when AUTOPOST_X and ENABLE_TWEETS are both "true". It is used at line 117 (the call into post_to_x after a published article), line 178 (the Pulse hook post) and line 281 (post_to_x itself). The startup log at lines 358-363 prints the three booleans. The module docstring lists ENABLE_TWEETS.
- services/x_automation_service.py (lines 23-35): try-imports generate_original_tweet_content and get_daily_spotlight from services.nostr_radar_bridge behind NOSTR_TWEETS_AVAILABLE. Since round 2: the fallbacks are functions with the real arguments, returning None and [].
- core/services/xai_gateway.py: TG_SENT_PATH (line 51). _send_telegram skips when the marker holds today's UTC date (lines 165-174), and writes the date after a successful send (lines 187-190).
- tests/test_master_autopost_gate.py (new): 10 behavioural tests. They drive run_article_generation, post_to_x and run_pulse_intelligence with every outside module stubbed, and also check the fallbacks.

FACTS (verified 2026-12-14):
- The owner ordered no auto-posting to X on 2026-11-16. ENABLE_TWEETS is the tweet kill switch (x_automation_service.py line 37, `_TWEETS_ENABLED`, default off). It is off in production.
- The project's .env sets AUTOPOST_X=true. The daemon's launch environment has neither AUTOPOST_X nor ENABLE_TWEETS.
- x_automation_service.post_tweet (line 230) and services.x_service.XService.post_tweet do not check the switch. Only post_article does (line 99). Both post_tweet functions are unchanged here, because they have other callers outside the daemon.
- start_worker (nostr_feed_worker.py line 311) is idempotent, returns with a logged reason when coincurve or the roster is missing, and starts daemon threads only.
- The bridge's import chain starts no thread and makes no network call.
- No article save has succeeded in the daemon since Dec 8 (a separate import failure), so no auto-post path has fired.

FIRST ROUND, AND WHAT WAS DONE:
- BLOCKING (agreed by the panel and by GPT-4o + Grok): load_dotenv() made AUTOPOST_X=true visible, and post_to_x then reached the unguarded x_automation_service.post_tweet. FIXED with _x_autopost_allowed().
- get_daily_spotlight fallback `lambda: None` had the wrong arguments and the wrong return value. FIXED.
- The marker can give a duplicate alert (two processes at once, a partly written file, a failed marker write after a send). NOT CHANGED: duplicates only, never a lost alert, and the rule accepts duplicates over losses.
- get_nostr_feed_stats is unused, and `import os` appears twice in x_automation_service.py (lines 12 and 21; the second predates this diff). NOT CHANGED, reported.

SECOND ROUND, AND WHAT WAS DONE:
- No blocking finding. The panel passed it, and GPT-4o rated every law COMPLIANT.
- load_dotenv() above the docstring left master_automation.__doc__ None (agreed 3 of 3, low). FIXED: it now runs at line 23, below the docstring.
- No test fails if the line-117 check alone is removed (agreed 2 of 3, low). NOT CHANGED. post_to_x checks again at line 281 before doing anything, so no behaviour differs. Both places already checked AUTOPOST_X before this diff.
- Two claims from one reviewer, checked against the code and wrong: "master_automation.py is not valid Python" (it compiles; the cited `def run_newsletter` is nested under `if __name__ == "__main__":`, which is dead code from before this diff), and "post_tweet is at module level" (it is a method of XAutomationService, line 230; the singleton is created at line 253).

QUESTIONS. Answer each with file:line. Report only what is wrong in the CHANGED lines, or what a changed line makes reachable. Say plainly when a check passes.
1. Once the daemon's article save works, can master_automation.py still reach an X post while ENABLE_TWEETS is not exactly "true" (any case)? Check run_article_generation, post_to_x and run_pulse_intelligence. Would the tests catch a regression on each path?
2. Does the new gate change anything else: other daemon behaviour, an exception that escapes, a startup log that prints a value instead of a boolean?
3. Do the new fallbacks match the real functions' arguments and "nothing" values? Is importing x_automation_service still inert?
4. Do the first-round findings marked FIXED hold? Is any first-round finding marked NOT CHANGED actually blocking?
5. Do the tests prove the gate, or could they pass with the gate broken? Do they touch the network, the database or a production file?
6. Does any changed line contain a key or token?
7. Moving load_dotenv() below the docstring: does it change when .env is loaded relative to any import or environment read?
Mark a finding BLOCKING only if it breaks production or breaks the owner's stop on posting.

**Panel:** qwen27b, gemma, gptoss  |  **Cost:** $0.0092
## Consensus findings (majority of panel agrees)
- none

## Raised but not agreed
- none

## Added in cross-examination (not voted on)
- none
