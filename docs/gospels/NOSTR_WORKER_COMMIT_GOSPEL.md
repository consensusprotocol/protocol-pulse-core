# NOSTR WORKER COMMIT — GOSPEL (audit gate, 2026-12-14)

## WHAT THIS FEATURE IS
Three small edits that other sessions made on Dec 8-10 2026 and never committed, plus the fixes from the first audit round on them. The three edits already run in production: the master automation daemon (master_automation.py, a long-lived process started by hand from the repo root) has run them since 10:00 ET on Dec 14. This audit is the gate before they are committed. The edits are: (1) master_automation.py loads .env at startup with python-dotenv, imports the Nostr feed worker, and starts it once in main() before the automation loop; (2) services/x_automation_service.py imports two Nostr bridge helpers for future original-tweet content behind a NOSTR_TWEETS_AVAILABLE flag; (3) core/services/xai_gateway.py makes the once-a-day xAI budget Telegram alert hold across processes with a marker file. The first round's fixes are: (4) the daemon's two X auto-posts now need the tweet kill switch ENABLE_TWEETS to be "true" as well as AUTOPOST_X (master_automation.py _x_autopost_allowed), and (5) the x_automation_service fallbacks take the real functions' arguments. The second round's fix is (6): load_dotenv() now runs just below the module docstring (line 23) instead of above it, so the docstring is the module's __doc__ again; it still runs before every other import. The exact change is CHANGE.diff (first file below). The full files follow it. The new tests come next, and the unchanged feed worker and bridge are included for reference. Review the CHANGED lines against the laws; the rest of each file is context, not under review, except where a law names it.

## THE LAWS

### LAW 1 — The daemon starts the Nostr feed worker exactly once, and starting it can neither block nor crash the daemon
- start_nostr_worker() is services/nostr_feed_worker.py start_worker (shown below, line 311). It is unchanged by this diff. It returns at once when `_worker_started` is set, returns with a logged reason when coincurve is missing or no roster entry has a pubkey, and starts one daemon thread per relay.
- The daemon must keep running if no relay answers. Relay work happens in those threads (_connect_relay), never on the main thread.
- Say whether anything in the CHANGED lines can raise at import or in main() before the loop, and what happens if it does.

### LAW 2 — Loading .env must not override the process environment, and nothing may print or log a value
- `load_dotenv()` with no arguments must not replace a name that is already set in the process environment: the launch environment wins.
- No changed line may print, log or write any environment value. Logging a flag's name or a boolean is allowed. A key, token or chat id never is.

### LAW 3 — The new imports are inert, and their fallbacks behave like the real functions
- Importing services/x_automation_service.py must not start a thread, open a socket or call a network API. The bridge's import chain is services/nostr_radar_bridge.py (below), then services/nostr_signal_service.py (not shown; at import it only defines constants and runs `DB_PATH.parent.mkdir(parents=True, exist_ok=True)` on the existing data/ folder), then services/nostr_feed_worker.py (below).
- If the bridge cannot be imported, the service must keep working, with NOSTR_TWEETS_AVAILABLE False.
- Each fallback must take the real function's arguments and return the real function's "nothing" value. The real get_daily_spotlight is (hours=24, min_score=55.0, limit=5) and returns a list. The real generate_original_tweet_content takes no arguments and returns a dict or None.
- An unused imported name must be reported (P2 or P3), not silently accepted.

### LAW 4 — The xAI budget alert reaches Telegram at most once per UTC day across processes, and the marker never costs an alert or a crash
- The marker file is read before sending and written only after a send succeeds. A failed send must leave the next blocked call free to try again.
- Any error reading or writing the marker must neither block a send nor raise to the caller. `_send_telegram` is called from inside `chat()` and `responses()`.
- `_tg_sent_today` is module state. Check that the changed block updates the global and not a local (see the `global` statement at the top of `_send_telegram`).
- Name every way the rule can still break (two processes at once, a partly written file, the date's timezone) and say whether it produces a duplicate alert or a lost one. A lost alert is worse than a duplicate.

### LAW 5 — No X auto-post while the owner's stop is in force
- On 2026-11-16 the owner ordered no auto-posting to X. The tweet kill switch is ENABLE_TWEETS: x_automation_service.py line 37 reads it as `_TWEETS_ENABLED`, default off. It is off in production, and only "true" lifts it.
- Facts:
  - load_dotenv() (master_automation.py line 23) gives the daemon AUTOPOST_X=true from the project's .env. The daemon's launch environment has neither AUTOPOST_X nor ENABLE_TWEETS.
  - The daemon has two X posts. After a published article, run_article_generation (line 105) calls post_to_x (line 279), which posts through x_automation_service.post_tweet (line 317). The Pulse hook post in run_pulse_intelligence (line 163) posts through services.x_service.XService.post_tweet (line 244).
  - Neither post_tweet checks the kill switch. In x_automation_service only post_article does (line 99).
  - This change adds _x_autopost_allowed() (master_automation.py line 52). It is true only when AUTOPOST_X and ENABLE_TWEETS are both "true", and it gates line 117 (the call into post_to_x), line 178 (the Pulse post) and line 281 (post_to_x itself). The startup log (lines 358-363) prints the three booleans.
  - x_automation_service.post_tweet itself is unchanged. Making it check the switch would change every caller of it, and this commit does not review those callers.
- Question: once the daemon's article save works, does any path in master_automation.py still reach an X post while ENABLE_TWEETS is not "true"? Cite the line. Say whether the tests in tests/test_master_autopost_gate.py would catch such a path.

### LAW 6 — No secrets in code
- Keys and tokens come only from the environment. No changed line may contain one.

### FIRST ROUND (cross_llm_audit GPT-4o + Grok, two cycles; Heimdall panel qwen3.8-27b, gemma-4-31b, gpt-oss-20b) AND WHAT WAS DONE
- LAW 5 VIOLATION. Reported by GPT-4o (P0, both cycles), Grok (P0, cycle 2), qwen F1 and gemma F1 (critical). load_dotenv() made AUTOPOST_X=true visible, and post_to_x then reached an unguarded post_tweet. FIXED by _x_autopost_allowed(), as described under LAW 5. load_dotenv() stays: dropping it would also drop every other .env name the daemon now reads.
- LAW 3 PARTIAL. Reported by Grok (P1), qwen F2 (medium) and GPT-4o (cycle 2, P2): `get_daily_spotlight = lambda: None` takes no arguments and returns None. FIXED: both fallbacks are now functions with the real arguments, returning [] and None (x_automation_service.py lines 31-35).
- The marker can still send a duplicate alert: two processes sending at once, a partly written file read at that instant, or a marker write that fails after a send. Reported by GPT-4o (P1) and qwen F3/F4 (low). NOT CHANGED. Each case can only produce a duplicate alert, never a lost one, which LAW 4 accepts. Claiming the marker before sending would risk a lost alert.
- get_nostr_feed_stats is imported but unused (master_automation.py line 34, qwen F5). `import os` appears twice in x_automation_service.py (lines 12 and 21); the second predates this diff (Grok P2/P3). NOT CHANGED, reported here.
- Tests: tests/test_master_autopost_gate.py, 10 tests. They drive run_article_generation, post_to_x and run_pulse_intelligence with every outside module stubbed. Mutation check: 7 of 8 mutants killed. The survivor reverts line 117 to the old AUTOPOST_X-only check, and it is equivalent because post_to_x checks again at line 281.

### SECOND ROUND (same reviewers) AND WHAT WAS DONE
- No reviewer found a law VIOLATION. GPT-4o: LAW 1 to LAW 6 COMPLIANT in both cycles. Grok cycle 1: LAW 4 PARTIAL (the duplicate cases above), the rest COMPLIANT. Heimdall: gemma, gpt-oss and qwen PASS.
- qwen F1 (low, 3 of 3 agree): load_dotenv() above the docstring left master_automation.__doc__ None. FIXED (6): it is now line 23, below the docstring. Nothing between line 1 and line 24 runs, so the order of .env loading against the imports is unchanged.
- qwen F2 (low, 2 of 3 agree): no test fails if the line-117 check alone is removed. NOT CHANGED. Without it, post_to_x is still called and returns at its own check (line 281) before doing anything, so no behaviour differs. That double check predates this diff, since both places already checked AUTOPOST_X. A test could only catch it by asserting that post_to_x is not called, which tests structure, not behaviour.
- Grok cycle 2 P0 "master_automation.py is not valid Python": WRONG. The file compiles, and its tests import it. The `def run_newsletter` it cites (lines 437-458) is nested under `if __name__ == "__main__":`. That is dead code but valid Python, and it predates this diff (lines 409/412 of 410a268a3). NOT CHANGED, reported here.
- Grok cycle 2 P0 "post_tweet is at module level after the singleton": WRONG. `def post_tweet` (x_automation_service.py line 230) is a method inside class XAutomationService (line 39). The singleton is created at line 253, after the class ends.
- GPT-4o P1, a retry for the Telegram send: NOT CHANGED. It is outside these laws and outside this diff. A blocked call already tries again after a failed send, because the marker is written only after success.

### HOW TO ANSWER
- Section 2 (law compliance) is the gate: give COMPLIANT / VIOLATION / PARTIAL for LAW 1 to LAW 6, each with file:line, using the line numbers of the FULL files, not of CHANGE.diff.
- Mark P0 only for what breaks production or violates a law. Mark P1 for what will misbehave in a case you can name.
- Section 4 (frontend) does not apply: no UI changed. Write N/A.
- Do not report code outside the changed lines unless a law above names it.
