# nostr-worker-commit: audit consensus (integrator, 2026-12-14)

Written by hand from every raw output in this folder. The tool's own Claude synthesis and winner steps could not run,
because the Anthropic account's credit is too low, so each round's C1_CONSENSUS.md and FINAL_CONSENSUS.md are
mechanical extracts. Round 3 (the committed bytes) is at the top level; rounds 1 and 2 are in round1/ and round2/.

## Result: 0 FAILs in round 3, on the committed bytes (SHA256_AS_AUDITED.txt)
- A FAIL is a P0 or a law VIOLATION that holds against the code.
- Round 3: no reviewer reports a law VIOLATION. The only P0 is one Grok cycle-2 claim, which the code disproves (below).

## What was audited
- Three edits other sessions made on Dec 8-10 and left uncommitted. They have run in production since 10:00 ET on Dec 14.
  - master_automation.py: load_dotenv(), start_nostr_worker() in main(), and an unused get_nostr_feed_stats import.
  - services/x_automation_service.py: Nostr bridge tweet helpers behind NOSTR_TWEETS_AVAILABLE.
  - core/services/xai_gateway.py: a cross-process once-a-day Telegram marker.
- The fixes from rounds 1 and 2, and tests/test_master_autopost_gate.py.

## Reviewers (every round)
- utils/cross_llm_audit.py, run through a driver (audit_driver.py, scratchpad).
  - Gemini was NOT RUN in any round: there is no GEMINI_API_KEY in the process environment, ~/protocol_pulse/.env or video_pipeline_v3/.env (looked up by name through relay.get_key).
  - GPT-4o (gpt-4o-2024-08-06) and Grok (grok-3-latest, through the live xai_gateway) ran both cycles.
- The Heimdall panel (heimdall-audit; qwen3.8-27b, gemma-4-31b, gpt-oss-20b) is the third, independent voice in place of Gemini.

## Round 1: FAIL (round1/)
- LAW 5 VIOLATION, which is the FAIL. Reported by GPT-4o (P0 in both cycles), Grok (P0 in cycle 2), and the panel (qwen F1 and gemma F1, critical, 3/3 agree).
  - What breaks: load_dotenv() gives the daemon AUTOPOST_X=true from .env (the launch environment has no AUTOPOST_X). That arms post_to_x, which reaches x_automation_service.post_tweet.
  - post_tweet does not check the ENABLE_TWEETS kill switch.
  - The owner ordered no auto-posting to X on 2026-11-16.
  - On Dec 14 Grok approved the Booth Nostr article at 82 in the 10:32 and 10:47 cycles, and at 85 at 11:03. Only the daemon's failing save (api.decorator) kept it from reaching post_to_x.
  - Checked, from gemma's unvoted note: post_tweet calls self.client.create_tweet, and self.client is tweepy.API, which has no create_tweet in tweepy 4.16.0. So today the call raises AttributeError, which post_tweet catches and returns as an error. The armed path would have failed rather than posted, but only until that bug is fixed.
- LAW 3 PARTIAL. Grok P1, qwen F2 (medium, 3/3 agree), GPT-4o cycle 2 P2. `get_daily_spotlight = lambda: None` took no arguments and returned None, where the real one returns a list.
- Not FAILs, reported and left unchanged:
  - The marker race, a partly written marker, and a failed marker write after a send (qwen F3/F4, 3/3 agree; GPT-4o P1). Each can only send a duplicate alert, never lose one, and LAW 4 prefers a duplicate to a loss.
  - The unused get_nostr_feed_stats import (qwen F5).
  - The duplicate `import os` in x_automation_service.py, lines 12 and 21. The second one predates this diff.
- Checked and wrong: GPT-4o said the fallbacks matched the real shapes; they did not. Its line numbers pointed into CHANGE.diff, not into the files.

## Fixes after round 1
- master_automation.py _x_autopost_allowed() (line 52) is true only when AUTOPOST_X and ENABLE_TWEETS are both "true".
  - It gates line 117 (the call into post_to_x), line 178 (the Pulse hook post, through XService) and line 281 (post_to_x itself).
  - The startup log (lines 358-363) prints the three booleans.
  - load_dotenv() stays, because dropping it would drop every other .env name the daemon now reads.
  - The guard is not inside x_automation_service.post_tweet. It has other importers (core/social_publisher.py, services/video_engine/intel_feed_consumer.py, services/comment_radar.py, services/sentiment_monitor.py), and a guard there would miss the Pulse path, which uses XService.
- x_automation_service.py fallbacks are now functions with the real arguments, returning None and [] (lines 31-35).
- tests/test_master_autopost_gate.py: 10 behavioural tests through run_article_generation, post_to_x and run_pulse_intelligence, every outside module stubbed, no network.
- Mutation check, each mutant run under `unshare -rn`, files restored byte-identical: the control passes, and 7 of 8 mutants are killed. The survivor (M4) reverts line 117 alone. It is equivalent, because post_to_x checks again at line 281.

## Round 2: 0 FAILs (round2/)
- GPT-4o: LAW 1 to LAW 6 COMPLIANT in both cycles, OVERALL 89. Its P1 is a Telegram retry: outside the laws and the diff. A blocked call already retries after a failed send, because the marker is written only after success.
- Grok cycle 1: LAW 4 PARTIAL (the duplicate cases), the rest COMPLIANT, OVERALL 93, "Ready for merge".
- Grok cycle 2: two P0s, both checked against the code and both wrong:
  - "master_automation.py is not valid Python": it compiles, its tests import it, and production runs it. The `def run_newsletter` it cites is nested under `if __name__ == "__main__":` (lines 437-458 then). That is dead code but valid, and it predates this diff (lines 409/412 in 410a268a3).
  - "post_tweet is at module level after the singleton": `def post_tweet` (line 230) is a method of class XAutomationService (line 39), and the singleton is created at line 253.
- Heimdall: gemma, gpt-oss and qwen PASS, with two low findings:
  - qwen F1 (3/3 agree): load_dotenv() above the docstring left master_automation.__doc__ None. FIXED for round 3: load_dotenv() is now line 23, just below the docstring. Nothing between lines 1 and 24 runs, so .env still loads before every import.
  - qwen F2 (2/3 agree): no test fails if the line-117 check alone is removed. NOT CHANGED: that is the equivalent mutant M4 above. A test could only catch it by asserting that post_to_x is not called, which tests structure, not behaviour.

## Round 3: 0 FAILs (this folder)
- GPT-4o cycle 1: LAW 1, 2, 3, 5 and 6 COMPLIANT; LAW 4 PARTIAL ("could lead to duplicate alerts ... but no alerts will be lost"), OVERALL 82. Cycle 2: "Yes, with conditions", the condition being that duplicate case, which LAW 4 accepts.
- Grok cycle 1: LAW 1 to LAW 6 COMPLIANT, OVERALL 97, "Ready for production".
- Grok cycle 2: repeats the `run_newsletter` P0 ("The file is currently broken"), which was disproved above. It also raises a P1 for the unused get_nostr_feed_stats import, already reported. "Yes with conditions."
- Heimdall: qwen, gemma and gpt-oss PASS with no findings, so there was no cross-examination cycle.
- Checks on the committed bytes:
  - py_compile is OK.
  - 46 tests pass with no outside network: test_xai_gateway, test_master_autopost_gate and test_nostr_og_feed, under `unshare -rn` with loopback up. One of the Nostr tests uses a loopback server.
  - `ast.get_docstring(master_automation)` is the module docstring again.

## Still open, reported and not changed by this commit
- The daemon's article save has failed on every cycle since at least Dec 8 (api.decorator). This commit does not change that. See OVERNIGHT.md.
- Whether ENABLE_TWEETS should also guard x_automation_service.post_tweet for its other callers.
- The dead `run_newsletter` def under `if __name__` in master_automation.py (lines 437-458), which predates this diff. Nothing calls it. The website's scheduler already sends the newsletter (core/app.py lines 447-448, 12:00 UTC), so moving this method into the class and calling it would make a second sender.
- The unused get_nostr_feed_stats import, and the duplicate `import os`.

## Cost (from the records in each round's USAGE.json and heimdall/raw_*.json)
- GPT-4o: 6 calls, 176,314 input and 5,394 output tokens.
- Grok: 6 calls, $0.596 by the gateway's own estimate. This is the change in the shared budget file around each call, so it is an upper bound: another process's call in the same seconds would be counted too.
- Heimdall: 15 calls, $0.0433.
