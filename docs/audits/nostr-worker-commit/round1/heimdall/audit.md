# Heimdall audit

**Question:** CONTEXT. Protocol Pulse runs a long-lived "master automation" daemon (master_automation.py, started by hand from the repo root with `python3 master_automation.py`). Other sessions made three small edits on Dec 8-10 2026 and never committed them. They already run in production: the daemon has run them since 10:00 ET on Dec 14. This review is the gate before they are committed. The diff is shown. The three changed files are shown in full, and so are the unchanged services/nostr_feed_worker.py and services/nostr_radar_bridge.py, for reference.

THIS CHANGE:
- master_automation.py:
  - Removes a blank first line, so the shebang becomes line 1.
  - Line 2: `from dotenv import load_dotenv; load_dotenv()`, before the module docstring.
  - Lines 33-34: imports start_worker as start_nostr_worker and get_stats as get_nostr_feed_stats from services.nostr_feed_worker.
  - main() (line 401): calls start_nostr_worker() before MasterAutomation().
- services/x_automation_service.py (lines 23-30): try-imports generate_original_tweet_content and get_daily_spotlight from services.nostr_radar_bridge, and sets NOSTR_TWEETS_AVAILABLE. On ImportError it sets fallback lambdas.
- core/services/xai_gateway.py:
  - TG_SENT_PATH = data/xai_budget_tg_sent.txt (line 51).
  - _send_telegram skips the send when the marker holds today's UTC date (lines 165-174), and writes the date after a successful send (lines 187-190).

FACTS THE REVIEW NEEDS (verified 2026-12-14; cited so you need not guess):
- start_worker (nostr_feed_worker.py line 311, unchanged) returns at once when `_worker_started` is set. It returns with a logged reason when coincurve is missing or no roster entry has a pubkey, and it starts one daemon thread per relay.
- nostr_radar_bridge imports services.nostr_signal_service, which is not shown. At import, that module defines constants and runs `DB_PATH.parent.mkdir(parents=True, exist_ok=True)` on the existing data/ folder, and imports nostr_feed_worker. No thread is started and no network call is made.
- The real get_daily_spotlight is (hours=24, min_score=55.0, limit=5) and returns a list. The real generate_original_tweet_content takes no arguments and returns a dict or None.
- None of NOSTR_TWEETS_AVAILABLE, generate_original_tweet_content, get_daily_spotlight (x_automation_service.py) or get_nostr_feed_stats (master_automation.py) is used anywhere else in its file.
- The tweet kill switch is _TWEETS_ENABLED (x_automation_service.py line 32, from ENABLE_TWEETS, default false). It is false in production. The owner ordered no auto-posting to X on 2026-11-16.
- master_automation.py run_article_generation (line 90) calls self.post_to_x(article_id) after an article is saved as published, when AUTOPOST_X == "true" (lines 102-103). post_to_x (line 264) sends the text through post_quality_gate and then x_automation_service.post_tweet (line 302). post_tweet (x_automation_service.py line 225) calls the X API with no _TWEETS_ENABLED check; only post_article checks it (line 94).
- The project's .env sets AUTOPOST_X=true. The daemon's launch environment (34 names) has neither AUTOPOST_X nor ENABLE_TWEETS. So before this diff the daemon saw AUTOPOST_X unset, and now it sees "true".
- No article save has succeeded in the daemon since Dec 8. A separate import failure, not part of this diff, causes that. So the post_to_x path has not fired.

QUESTIONS. Answer each with file:line. Report only what is wrong in the CHANGED lines, or what a changed line makes reachable. Say plainly when a check passes.
1. Starting the worker: can any changed line raise at import or in main() before the loop, block the main thread, or start the worker twice? What happens if it raises?
2. Environment: does load_dotenv() as called override a name already set in the process environment? Does any changed line print, log or write an environment value?
3. Imports: is importing x_automation_service still free of threads, sockets and network calls? Does it keep working when the bridge cannot be imported? Is each imported name used, and does each fallback have the real function's call shape?
4. The Telegram marker: does it hold "at most one alert per UTC day across processes"? Is the marker written only after a successful send? Can a marker error block a send or raise to chat()/responses()? Does the changed block set the module global and not a local? Name every remaining way to get a duplicate alert or a lost one. A lost alert is worse than a duplicate.
5. X posting: does any changed line arm a path that would post to X while ENABLE_TWEETS is false, once the daemon's article save works? If yes, cite the line and name the smallest change that keeps the owner's stop in force.
6. Secrets: does any changed line contain a key or token?
Mark a finding BLOCKING only if it breaks production or breaks the owner's stop on posting.

**Panel:** qwen27b, gemma, gptoss  |  **Cost:** $0.0171
## Consensus findings (majority of panel agrees)
- **[critical] master_automation.py:2** load_dotenv() sets AUTOPOST_X=true from .env (the daemon's launch environment does not have it), arming the post_to_x path. post_to_x (line 302) calls x_automation_service.post_tweet(), which has NO _TWEETS_ENABLED guard. Once the separate article-save import failure is fixed, the daemon will auto-post to X, violating the owner's 2026-11-16 stop order.
  - evidence: `from dotenv import load_dotenv; load_dotenv()`
  - fix: Add the kill-switch check at the top of post_tweet() in services/x_automation_service.py (line 225), mirroring post_article's guard at line 94: `if not _TWEETS_ENABLED: return {"success": False, "error": "tweets disabled"}`. This keeps the owner's stop in force regardless of AUTOPOST_X.
  - raised by qwen27b:F1; agree: qwen27b, gemma, gptoss
- **[medium] services/x_automation_service.py:30** Fallback for get_daily_spotlight does not match the real signature. The real function is get_daily_spotlight(hours=24, min_score=55.0, limit=5) -> List[Dict], but the fallback is `lambda: None` which accepts no arguments and returns None instead of a list. If the bridge import fails and any caller passes keyword arguments, it raises TypeError; if a caller expects a list, it gets None.
  - evidence: `get_daily_spotlight = lambda: None`
  - fix: Change the fallback to `get_daily_spotlight = lambda **kw: []` to match the no-arg-callable shape and return an empty list consistent with the real return type.
  - raised by qwen27b:F2; agree: qwen27b, gemma
- **[low] core/services/xai_gateway.py:169** The marker-file check (read) and the marker write are not atomic. Two concurrent processes (e.g., two cron runs) can both read the file (or find it absent), both pass the guard, and both send a Telegram alert. The in-process _lock does not protect across processes.
  - evidence: `if TG_SENT_PATH.exists() and TG_SENT_PATH.read_text().strip() == today:`
  - fix: Use an atomic file-creation (os.open with O_CREAT|O_EXCL) or a lockfile (fcntl.flock) around the check-and-write to guarantee at-most-one send per UTC day across processes.
  - raised by qwen27b:F3; agree: qwen27b, gemma, gptoss
- **[low] core/services/xai_gateway.py:188** If TG_SENT_PATH.write_text(today) fails (disk full, read-only fs, permissions), the exception is silently swallowed. The alert was sent but the marker is not persisted, so every subsequent process that day will send a duplicate alert.
  - evidence: `try:
            TG_SENT_PATH.write_text(today)
        except Exception:
            pass`
  - fix: Log the write failure at WARNING level so the operator knows the marker was not persisted and duplicates are possible: `log.warning("failed to persist TG marker: %s", e)`.
  - raised by qwen27b:F4; agree: qwen27b, gemma, gptoss
- **[low] master_automation.py:34** get_nostr_feed_stats is imported but never called anywhere in master_automation.py. It is dead code that adds an import dependency with no functional effect.
  - evidence: `from services.nostr_feed_worker import get_stats as get_nostr_feed_stats`
  - fix: Remove the import unless a future change will use it. If it is intended for a stats endpoint, wire it in; otherwise delete the line.
  - raised by qwen27b:F5; agree: qwen27b, gemma
- **[critical] services/x_automation_service.py:225** The `post_tweet` method bypasses the `_TWEETS_ENABLED` kill switch, allowing automated posts to X even when the owner's stop order is in force.
  - evidence: `def post_tweet(self, text: str, image_path: str = None) -> dict:
            """Post a tweet. Wrapper for compatibility."""
            try:
                if not self.client:`
  - fix: Add `if not _TWEETS_ENABLED: return {'success': False, 'reason': 'tweets disabled'}` to the beginning of the `post_tweet` method, matching the logic in `post_article` (line 94).
  - raised by gemma:F1; agree: qwen27b, gemma, gptoss

## Raised but not agreed
- none

## Added in cross-examination (not voted on)
- qwen27b: [low] Placing load_dotenv() before the module docstring (line 3) means the triple-quoted string is no longer the module's __doc__—it becomes a discarded string expression. Any tooling or introspection that reads __doc__ will see None.
- gemma: [critical] post_tweet calls a non-existent method on the Tweepy API client.
- gemma: [medium] post_tweet references an undefined attribute 'self.api'.
