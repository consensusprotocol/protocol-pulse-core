# PROTOCOL PULSE — CODE AUDIT PACKAGE
# Feature: nostr-worker-commit
# Branch: combo-letterbox-quoteonly-v2
# Generated: 2026-12-14 11:10 UTC
# Purpose: Pre-merge quality gate. 3 independent AI models will review this.
# You are one of: Gemini 2.5 Pro / GPT-4o / Grok-3
# Other top AI models will also review this same code. Put your best work forward.

---

## WHAT THIS FEATURE DOES
Three small edits that other sessions made on Dec 8-10 2026 and never committed, plus the fixes from the first audit round on them. The three edits already run in production: the master automation daemon (master_automation.py, a long-lived process started by hand from the repo root) has run them since 10:00 ET on Dec 14. This audit is the gate before they are committed. The edits are: (1) master_automation.py loads .env at startup with python-dotenv, imports the Nostr feed worker, and starts it once in main() before the automation loop; (2) services/x_automation_service.py imports two Nostr bridge helpers for future original-tweet content behind a NOSTR_TWEETS_AVAILABLE flag; (3) core/services/xai_gateway.py makes the once-a-day xAI budget Telegram alert hold across processes with a marker file. The first round's fixes are: (4) the daemon's two X auto-posts now need the tweet kill switch ENABLE_TWEETS to be "true" as well as AUTOPOST_X (master_automation.py _x_autopost_allowed), and (5) the x_automation_service fallbacks take the real functions' arguments. The second round's fix is (6): load_dotenv() now runs just below the module docstring (line 23) instead of above it, so the docstring is the module's __doc__ again; it still runs before every other import. The exact change is CHANGE.diff (first file below). The full files follow it. The new tests come next, and the unchanged feed worker and bridge are included for reference. Review the CHANGED lines against the laws; the rest of each file is context, not under review, except where a law names it.

---

## GOVERNING LAWS (this code MUST comply with every law below — flag any violation)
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



---

## TECHNOLOGY STACK
- Python 3.12, Flask 3.x, SQLite via SQLAlchemy ORM
- Ubuntu 24.04 on Ultron server (2x RTX 4090, 93GB RAM)
- All UI animations: CSS/SVG only — NO Three.js, no WebGL, no Canvas
- External services: ElevenLabs TTS, HeyGen avatars, Wav2Lip GPU lip-sync
- ~1000 concurrent users at peak — every route must handle load
- Every DB query on a sort/filter column MUST have an index

---

## THE CODE (every new and modified file)

### File: docs/audits/nostr-worker-commit/CHANGE.diff (170 lines)
```
   1 | diff --git a/core/services/xai_gateway.py b/core/services/xai_gateway.py
   2 | index 1903bab73..04dc8488f 100644
   3 | --- a/core/services/xai_gateway.py
   4 | +++ b/core/services/xai_gateway.py
   5 | @@ -48,6 +48,7 @@ DATA_DIR = BASE_DIR / "data"
   6 |  BUDGET_PATH = DATA_DIR / "xai_budget.json"
   7 |  CONFIG_PATH = DATA_DIR / "xai_budget_config.json"
   8 |  ALERT_PATH = DATA_DIR / "xai_budget_alert.json"
   9 | +TG_SENT_PATH = DATA_DIR / "xai_budget_tg_sent.txt"
  10 |  ENV_PATH = BASE_DIR / ".env"
  11 |  
  12 |  XAI_CHAT_URL = "https://api.x.ai/v1/chat/completions"
  13 | @@ -161,6 +162,16 @@ def _send_telegram(message):
  14 |      if _tg_sent_today == today:
  15 |          log.info("Telegram alert already sent today; skipping")
  16 |          return
  17 | +    # 2026-12-10 (owner PBX: "patch the XAI alert"): the once-a-day rule must hold across
  18 | +    # processes too; each cron run is a new process, so the in-memory flag alone sent one
  19 | +    # alert per blocked call.
  20 | +    try:
  21 | +        if TG_SENT_PATH.exists() and TG_SENT_PATH.read_text().strip() == today:
  22 | +            _tg_sent_today = today
  23 | +            log.info("Telegram alert already sent today (marker file); skipping")
  24 | +            return
  25 | +    except Exception:
  26 | +        pass
  27 |      token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
  28 |      chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
  29 |      if not token or not chat_id:
  30 | @@ -173,6 +184,10 @@ def _send_telegram(message):
  31 |                                      headers={"Content-Type": "application/json"})
  32 |          urllib.request.urlopen(req, timeout=15)
  33 |          _tg_sent_today = today
  34 | +        try:
  35 | +            TG_SENT_PATH.write_text(today)
  36 | +        except Exception:
  37 | +            pass
  38 |          log.info("Telegram alert sent")
  39 |      except Exception as e:
  40 |          log.warning("Telegram send failed: %s", e)
  41 | diff --git a/master_automation.py b/master_automation.py
  42 | index 2dcc1db8d..6930ce815 100644
  43 | --- a/master_automation.py
  44 | +++ b/master_automation.py
  45 | @@ -1,4 +1,3 @@
  46 | -
  47 |  #!/usr/bin/env python3
  48 |  """
  49 |  PROTOCOL PULSE - MASTER AUTOMATION
  50 | @@ -18,8 +17,10 @@ Environment variables:
  51 |      ENABLE_ARTICLE_AUTOMATION_15M=true  (required)
  52 |      ENABLE_AUTO_PUBLISH=true            (required)
  53 |      AUTOPOST_X=true                     (optional)
  54 | +    ENABLE_TWEETS=true                  (tweet kill switch: no X auto-post unless it is "true" too)
  55 |      ENABLE_X_ENGAGE=true                (optional)
  56 |  """
  57 | +from dotenv import load_dotenv; load_dotenv()  # below the docstring: above it, __doc__ would be None
  58 |  
  59 |  import os
  60 |  import json
  61 | @@ -30,6 +31,8 @@ import traceback
  62 |  from datetime import datetime, timedelta
  63 |  from threading import Event
  64 |  from services.radar_automation import run_radar_cycle_safe
  65 | +from services.nostr_feed_worker import start_worker as start_nostr_worker
  66 | +from services.nostr_feed_worker import get_stats as get_nostr_feed_stats
  67 |  
  68 |  # Setup logging
  69 |  logging.basicConfig(
  70 | @@ -45,6 +48,20 @@ logger = logging.getLogger("MasterAutomation")
  71 |  # Ensure directories
  72 |  os.makedirs("logs", exist_ok=True)
  73 |  
  74 | +
  75 | +def _x_autopost_allowed() -> bool:
  76 | +    """True only when AUTOPOST_X and ENABLE_TWEETS are both "true".
  77 | +
  78 | +    AUTOPOST_X arms the daemon's two X posts: post_to_x after a published article, and the Pulse hook post.
  79 | +    ENABLE_TWEETS is the tweet kill switch (services/x_automation_service.py, _TWEETS_ENABLED, off unless "true"),
  80 | +    but x_automation_service.post_tweet and XService.post_tweet do not check it, so the daemon checks it here.
  81 | +    load_dotenv() above gives the daemon AUTOPOST_X=true from .env; the owner ordered no auto-posting to X on
  82 | +    2026-11-16, and ENABLE_TWEETS is how that order is lifted.
  83 | +    """
  84 | +    return (os.environ.get("AUTOPOST_X", "").lower() == "true"
  85 | +            and os.environ.get("ENABLE_TWEETS", "false").lower() == "true")
  86 | +
  87 | +
  88 |  class MasterAutomation:
  89 |      """
  90 |      Main automation orchestrator.
  91 | @@ -96,8 +113,8 @@ class MasterAutomation:
  92 |              if result.get("published"):
  93 |                  self.stats["articles_published"] += 1
  94 |                  
  95 | -                # Post to X if enabled
  96 | -                if os.environ.get("AUTOPOST_X", "").lower() == "true":
  97 | +                # Post to X if enabled (AUTOPOST_X and the ENABLE_TWEETS kill switch)
  98 | +                if _x_autopost_allowed():
  99 |                      self.post_to_x(result.get("article_id"))
 100 |              
 101 |              return result
 102 | @@ -158,7 +175,7 @@ class MasterAutomation:
 103 |                  
 104 |                  # Post top X hook if we have one
 105 |                  x_posts = result.get("x_posts", [])
 106 | -                if x_posts and os.environ.get("AUTOPOST_X", "").lower() == "true":
 107 | +                if x_posts and _x_autopost_allowed():
 108 |                      try:
 109 |                          from services.x_service import XService
 110 |                          
 111 | @@ -261,7 +278,7 @@ class MasterAutomation:
 112 |  
 113 |      def post_to_x(self, article_id: int = None):
 114 |          """Post article to X."""
 115 | -        if os.environ.get("AUTOPOST_X", "").lower() != "true":
 116 | +        if not _x_autopost_allowed():
 117 |              return None
 118 |          
 119 |          try:
 120 | @@ -338,7 +355,12 @@ class MasterAutomation:
 121 |          logger.info(f"Article interval: {self.article_interval // 60} min")
 122 |          logger.info(f"Sentiment interval: {self.sentiment_interval // 60} min")
 123 |          logger.info(f"X engage enabled: {os.environ.get('ENABLE_X_ENGAGE', 'false')}")
 124 | -        logger.info(f"X autopost enabled: {os.environ.get('AUTOPOST_X', 'false')}")
 125 | +        logger.info(
 126 | +            "X autopost enabled: %s (AUTOPOST_X is true: %s; ENABLE_TWEETS kill switch lifted: %s)",
 127 | +            _x_autopost_allowed(),
 128 | +            os.environ.get("AUTOPOST_X", "").lower() == "true",
 129 | +            os.environ.get("ENABLE_TWEETS", "false").lower() == "true",
 130 | +        )
 131 |          logger.info("=" * 60)
 132 |          
 133 |          cycle = 0
 134 | @@ -397,6 +419,9 @@ class MasterAutomation:
 135 |  
 136 |  
 137 |  def main():
 138 | +    # Start Nostr relay feed for free Bitcoin intelligence
 139 | +    start_nostr_worker()
 140 | +    
 141 |      automation = MasterAutomation()
 142 |      
 143 |      try:
 144 | diff --git a/services/x_automation_service.py b/services/x_automation_service.py
 145 | index 0c6976a77..465ca6fa5 100644
 146 | --- a/services/x_automation_service.py
 147 | +++ b/services/x_automation_service.py
 148 | @@ -19,6 +19,21 @@ logger = logging.getLogger(__name__)
 149 |  
 150 |  # TWEET KILL SWITCH - remove after deploy confirmed
 151 |  import os
 152 | +
 153 | +# Nostr OG signal for original tweet content
 154 | +try:
 155 | +    from services.nostr_radar_bridge import generate_original_tweet_content, get_daily_spotlight
 156 | +    NOSTR_TWEETS_AVAILABLE = True
 157 | +except ImportError:
 158 | +    NOSTR_TWEETS_AVAILABLE = False
 159 | +
 160 | +    # Same call shapes as services/nostr_radar_bridge.py: "nothing to offer", never a TypeError.
 161 | +    def generate_original_tweet_content():
 162 | +        return None
 163 | +
 164 | +    def get_daily_spotlight(hours: int = 24, min_score: float = 55.0, limit: int = 5):
 165 | +        return []
 166 | +
 167 |  _TWEETS_ENABLED = os.environ.get("ENABLE_TWEETS", "false").lower() == "true"
 168 |  
 169 |  class XAutomationService:
 170 | 
```

### File: master_automation.py (459 lines)
```
   1 | #!/usr/bin/env python3
   2 | """
   3 | PROTOCOL PULSE - MASTER AUTOMATION
   4 | ===================================
   5 | The "leave it running overnight" script.
   6 | 
   7 | Runs continuously:
   8 | - Article generation every 15 minutes (Claude + Grok review)
   9 | - Sentiment monitoring every 5 minutes
  10 | - X engagement every 30 minutes (if enabled)
  11 | - Article posting to X every hour (if enabled)
  12 | 
  13 | Usage:
  14 |     python3 master_automation.py
  15 | 
  16 | Environment variables:
  17 |     ENABLE_ARTICLE_AUTOMATION_15M=true  (required)
  18 |     ENABLE_AUTO_PUBLISH=true            (required)
  19 |     AUTOPOST_X=true                     (optional)
  20 |     ENABLE_TWEETS=true                  (tweet kill switch: no X auto-post unless it is "true" too)
  21 |     ENABLE_X_ENGAGE=true                (optional)
  22 | """
  23 | from dotenv import load_dotenv; load_dotenv()  # below the docstring: above it, __doc__ would be None
  24 | 
  25 | import os
  26 | import json
  27 | import sys
  28 | import time
  29 | import logging
  30 | import traceback
  31 | from datetime import datetime, timedelta
  32 | from threading import Event
  33 | from services.radar_automation import run_radar_cycle_safe
  34 | from services.nostr_feed_worker import start_worker as start_nostr_worker
  35 | from services.nostr_feed_worker import get_stats as get_nostr_feed_stats
  36 | 
  37 | # Setup logging
  38 | logging.basicConfig(
  39 |     level=logging.INFO,
  40 |     format="%(asctime)s [%(levelname)s] %(message)s",
  41 |     handlers=[
  42 |         logging.StreamHandler(sys.stdout),
  43 |         logging.FileHandler("logs/master_automation.log")
  44 |     ]
  45 | )
  46 | logger = logging.getLogger("MasterAutomation")
  47 | 
  48 | # Ensure directories
  49 | os.makedirs("logs", exist_ok=True)
  50 | 
  51 | 
  52 | def _x_autopost_allowed() -> bool:
  53 |     """True only when AUTOPOST_X and ENABLE_TWEETS are both "true".
  54 | 
  55 |     AUTOPOST_X arms the daemon's two X posts: post_to_x after a published article, and the Pulse hook post.
  56 |     ENABLE_TWEETS is the tweet kill switch (services/x_automation_service.py, _TWEETS_ENABLED, off unless "true"),
  57 |     but x_automation_service.post_tweet and XService.post_tweet do not check it, so the daemon checks it here.
  58 |     load_dotenv() above gives the daemon AUTOPOST_X=true from .env; the owner ordered no auto-posting to X on
  59 |     2026-11-16, and ENABLE_TWEETS is how that order is lifted.
  60 |     """
  61 |     return (os.environ.get("AUTOPOST_X", "").lower() == "true"
  62 |             and os.environ.get("ENABLE_TWEETS", "false").lower() == "true")
  63 | 
  64 | 
  65 | class MasterAutomation:
  66 |     """
  67 |     Main automation orchestrator.
  68 |     """
  69 |     
  70 |     def __init__(self):
  71 |         self.stop_event = Event()
  72 |         
  73 |         # Intervals (seconds)
  74 |         self.article_interval = 15 * 60  # 15 min
  75 |         self.sentiment_interval = 5 * 60  # 5 min
  76 |         self.engage_interval = 30 * 60   # 30 min
  77 |         self.post_interval = 6 * 60 * 60  # 6 hours
  78 |         self.pulse_interval = 6 * 60 * 60  # 6 hours - Partner channel intelligence
  79 |         
  80 |         # Last run times
  81 |         self.last_article = None
  82 |         self.last_sentiment = None
  83 |         self.last_engage = None
  84 |         self.last_post = None
  85 |         self.last_pulse = None
  86 |         
  87 |         # Stats
  88 |         self.stats = {
  89 |             "articles_generated": 0,
  90 |             "articles_published": 0,
  91 |             "sentiment_checks": 0,
  92 |             "x_posts": 0,
  93 |             "x_engagements": 0,
  94 |             "pulse_runs": 0,
  95 |             "errors": 0,
  96 |             "started_at": datetime.utcnow().isoformat()
  97 |         }
  98 |     
  99 |     def should_run(self, last_time: datetime, interval: int) -> bool:
 100 |         """Check if task should run."""
 101 |         if last_time is None:
 102 |             return True
 103 |         return (datetime.utcnow() - last_time).total_seconds() >= interval
 104 |     
 105 |     def run_article_generation(self):
 106 |         """Generate a new article."""
 107 |         try:
 108 |             from services.article_automation import run_article_generation_cycle
 109 |             
 110 |             result = run_article_generation_cycle()
 111 |             
 112 |             self.stats["articles_generated"] += 1
 113 |             if result.get("published"):
 114 |                 self.stats["articles_published"] += 1
 115 |                 
 116 |                 # Post to X if enabled (AUTOPOST_X and the ENABLE_TWEETS kill switch)
 117 |                 if _x_autopost_allowed():
 118 |                     self.post_to_x(result.get("article_id"))
 119 |             
 120 |             return result
 121 |             
 122 |         except Exception as e:
 123 |             logger.error(f"Article generation error: {e}")
 124 |             self.stats["errors"] += 1
 125 |             return {"success": False, "error": str(e)}
 126 |     
 127 |     def run_sentiment_check(self):
 128 |         """Check multi-platform sentiment."""
 129 |         try:
 130 |             from services.sentiment_aggregator import sentiment_aggregator
 131 |             
 132 |             sentiment = sentiment_aggregator.get_aggregated_sentiment()
 133 |             self.stats["sentiment_checks"] += 1
 134 |             
 135 |             logger.info(f"Sentiment: {sentiment['sentiment']} (score: {sentiment['score']})")
 136 |             return sentiment
 137 |             
 138 |         except Exception as e:
 139 |             logger.warning(f"Sentiment check error: {e}")
 140 |             self.stats["errors"] += 1
 141 |             return None
 142 |     
 143 |     def run_x_engagement(self):
 144 |         """Auto-engage on X."""
 145 |         if os.environ.get("ENABLE_X_ENGAGE", "").lower() != "true":
 146 |             return None
 147 |         
 148 |         try:
 149 |             from services.x_automation_service import x_automation_service
 150 |             
 151 |             result = x_automation_service.auto_engage(max_actions=5)
 152 |             self.stats["x_engagements"] += result.get("actions", 0)
 153 |             
 154 |             logger.info(f"X engagement: {result.get('actions', 0)} actions")
 155 |             return result
 156 |             
 157 |         except Exception as e:
 158 |             logger.warning(f"X engagement error: {e}")
 159 |             self.stats["errors"] += 1
 160 |             return None
 161 |     
 162 | 
 163 |     def run_pulse_intelligence(self):
 164 |         """Run partner channel intelligence pulse"""
 165 |         try:
 166 |             from services.pulse_intelligence import pulse_intelligence
 167 |             
 168 |             logger.info("Running Pulse Intelligence...")
 169 |             result = pulse_intelligence.run_daily_pulse()
 170 |             
 171 |             self.stats["pulse_runs"] += 1
 172 |             
 173 |             if result.get("status") == "success":
 174 |                 logger.info(f"Pulse complete: {result.get('videos_processed', 0)} videos processed")
 175 |                 
 176 |                 # Post top X hook if we have one
 177 |                 x_posts = result.get("x_posts", [])
 178 |                 if x_posts and _x_autopost_allowed():
 179 |                     try:
 180 |                         from services.x_service import XService
 181 |                         
 182 |                         from datetime import datetime
 183 |                         
 184 |                         POSTED_FILE = "data/posted_urls.json"
 185 |                         DAILY_LIMIT = 2  # Max pulse posts per day
 186 |                         
 187 |                         # Load posted data
 188 |                         os.makedirs("data", exist_ok=True)
 189 |                         if os.path.exists(POSTED_FILE):
 190 |                             with open(POSTED_FILE, 'r') as f:
 191 |                                 posted_data = json.load(f)
 192 |                         else:
 193 |                             posted_data = {"urls": [], "daily_posts": {}, "last_cleanup": None}
 194 |                         
 195 |                         # Ensure daily_posts exists
 196 |                         if "daily_posts" not in posted_data:
 197 |                             posted_data["daily_posts"] = {}
 198 |                         
 199 |                         today = datetime.utcnow().strftime("%Y-%m-%d")
 200 |                         today_count = posted_data["daily_posts"].get(today, 0)
 201 |                         
 202 |                         # Check daily limit
 203 |                         if today_count >= DAILY_LIMIT:
 204 |                             logger.info(f"Daily X post limit reached ({today_count}/{DAILY_LIMIT}). Skipping.")
 205 |                         else:
 206 |                             x_service = XService()
 207 |                             posted = False
 208 |                             
 209 |                             for post in x_posts:
 210 |                                 video = post.get("video", {})
 211 |                                 video_url = video.get("url", "")
 212 |                                 video_id = video_url.split("v=")[-1].split("&")[0] if "v=" in video_url else video_url
 213 |                                 
 214 |                                 # Check ALL variations of the URL
 215 |                                 url_variants = [
 216 |                                     video_url,
 217 |                                     video_url.replace("https://www.", "https://"),
 218 |                                     video_url.replace("https://", "https://www."),
 219 |                                     f"https://www.youtube.com/watch?v={video_id}",
 220 |                                     f"https://youtube.com/watch?v={video_id}",
 221 |                                     video_id
 222 |                                 ]
 223 |                                 
 224 |                                 is_duplicate = any(u in posted_data["urls"] for u in url_variants if u)
 225 |                                 
 226 |                                 if is_duplicate:
 227 |                                     logger.info(f"DUPLICATE BLOCKED: {video_id}")
 228 |                                     continue
 229 |                                 
 230 |                                 # Post it
 231 |                                 hook = post["hook"].replace("[LINK]", video_url)
 232 |                                 # Use quality gate for pulse posts
 233 |                                 from services.human_voice_filter import humanize
 234 |                                 from services.post_quality_gate import post_quality_gate
 235 |                                 
 236 |                                 clean_hook = humanize(hook)
 237 |                                 
 238 |                                 # Verify link
 239 |                                 link_check = post_quality_gate.verify_link(video_url)
 240 |                                 if not link_check["valid"]:
 241 |                                     logger.warning(f"Skipping post - link invalid: {video_url}")
 242 |                                     continue
 243 |                                 
 244 |                                 x_service.post_tweet(clean_hook)
 245 |                                 
 246 |                                 # Save ALL variants to prevent future duplicates
 247 |                                 for u in url_variants:
 248 |                                     if u and u not in posted_data["urls"]:
 249 |                                         posted_data["urls"].append(u)
 250 |                                 
 251 |                                 # Update daily count
 252 |                                 posted_data["daily_posts"][today] = today_count + 1
 253 |                                 
 254 |                                 # Keep only last 1000 URLs
 255 |                                 if len(posted_data["urls"]) > 1000:
 256 |                                     posted_data["urls"] = posted_data["urls"][-1000:]
 257 |                                 
 258 |                                 with open(POSTED_FILE, 'w') as f:
 259 |                                     json.dump(posted_data, f, indent=2)
 260 |                                 
 261 |                                 logger.info(f"Posted pulse hook to X: {hook[:50]}...")
 262 |                                 posted = True
 263 |                                 break
 264 |                             
 265 |                             if not posted:
 266 |                                 logger.info("No new unique content to post")
 267 |                     except Exception as e:
 268 |                         logger.error(f"Failed to post pulse to X: {e}")
 269 |             
 270 |             return result
 271 |             
 272 |         except Exception as e:
 273 |             logger.error(f"Pulse intelligence error: {e}")
 274 |             self.stats["errors"] += 1
 275 |             return None
 276 | 
 277 | 
 278 | 
 279 |     def post_to_x(self, article_id: int = None):
 280 |         """Post article to X."""
 281 |         if not _x_autopost_allowed():
 282 |             return None
 283 |         
 284 |         try:
 285 |             from app import app
 286 |             from models import Article
 287 |             from services.x_automation_service import x_automation_service
 288 |             
 289 |             with app.app_context():
 290 |                 if article_id:
 291 |                     article = Article.query.get(article_id)
 292 |                 else:
 293 |                     article = Article.query.filter_by(published=True).order_by(
 294 |                         Article.created_at.desc()
 295 |                     ).first()
 296 |                 
 297 |                 if not article:
 298 |                     return None
 299 |                 
 300 |                 base_url = os.environ.get("SITE_URL", "https://protocolpulse.io")
 301 |                 url = f"{base_url}/articles/{article.id}"  # Note: /articles/ not /article/
 302 |                 
 303 |                 # Use quality gate for all posts
 304 |                 from services.post_quality_gate import post_quality_gate
 305 |                 
 306 |                 gate_result = post_quality_gate.process_article_post(
 307 |                     article_id=article.id,
 308 |                     article_title=article.title,
 309 |                     article_summary=article.summary or ""
 310 |                 )
 311 |                 
 312 |                 if not gate_result["approved"]:
 313 |                     logger.warning(f"Post rejected by quality gate: {gate_result.get('rejection_reason')}")
 314 |                     return {"rejected": True, "reason": gate_result.get("rejection_reason")}
 315 |                 
 316 |                 # Post the quality-approved tweet
 317 |                 result = x_automation_service.post_tweet(gate_result["tweet_text"])
 318 |                 
 319 |                 if result.get("success"):
 320 |                     self.stats["x_posts"] += 1
 321 |                     logger.info(f"Posted to X: {article.title[:40]}...")
 322 |                 
 323 |                 return result
 324 |                 
 325 |         except Exception as e:
 326 |             logger.warning(f"X post error: {e}")
 327 |             self.stats["errors"] += 1
 328 |             return None
 329 |     
 330 |     def log_stats(self):
 331 |         """Log current statistics."""
 332 |         logger.info(
 333 |             f"STATS | Articles: {self.stats['articles_generated']} "
 334 |             f"(published: {self.stats['articles_published']}) | "
 335 |             f"Sentiment: {self.stats['sentiment_checks']} | "
 336 |             f"X: {self.stats['x_posts']} posts, {self.stats['x_engagements']} engagements | "
 337 |             f"Errors: {self.stats['errors']}"
 338 |         )
 339 |     
 340 |     def run(self):
 341 |         """
 342 |         Main loop.
 343 |         """
 344 |         logger.info("=" * 60)
 345 |         logger.info("PROTOCOL PULSE - MASTER AUTOMATION STARTED")
 346 |         logger.info("=" * 60)
 347 |         
 348 |         # Check required env vars
 349 |         if os.environ.get("ENABLE_ARTICLE_AUTOMATION_15M", "").lower() != "true":
 350 |             logger.warning("ENABLE_ARTICLE_AUTOMATION_15M not set - articles won't generate")
 351 |         
 352 |         if os.environ.get("ENABLE_AUTO_PUBLISH", "").lower() != "true":
 353 |             logger.warning("ENABLE_AUTO_PUBLISH not set - articles will be drafts only")
 354 |         
 355 |         logger.info(f"Article interval: {self.article_interval // 60} min")
 356 |         logger.info(f"Sentiment interval: {self.sentiment_interval // 60} min")
 357 |         logger.info(f"X engage enabled: {os.environ.get('ENABLE_X_ENGAGE', 'false')}")
 358 |         logger.info(
 359 |             "X autopost enabled: %s (AUTOPOST_X is true: %s; ENABLE_TWEETS kill switch lifted: %s)",
 360 |             _x_autopost_allowed(),
 361 |             os.environ.get("AUTOPOST_X", "").lower() == "true",
 362 |             os.environ.get("ENABLE_TWEETS", "false").lower() == "true",
 363 |         )
 364 |         logger.info("=" * 60)
 365 |         
 366 |         cycle = 0
 367 |         while not self.stop_event.is_set():
 368 |             cycle += 1
 369 |             now = datetime.utcnow()
 370 |             
 371 |             try:
 372 |                 # Article generation
 373 |                 if self.should_run(self.last_article, self.article_interval):
 374 |                     if os.environ.get("ENABLE_ARTICLE_AUTOMATION_15M", "").lower() == "true":
 375 |                         logger.info(f"[Cycle {cycle}] Running article generation...")
 376 |                         self.run_article_generation()
 377 |                         self.last_article = now
 378 |                 
 379 |                 # Sentiment check
 380 |                 if self.should_run(self.last_sentiment, self.sentiment_interval):
 381 |                     self.run_sentiment_check()
 382 |                     self.last_sentiment = now
 383 |                 
 384 |                 # X engagement
 385 |                 if self.should_run(self.last_engage, self.engage_interval):
 386 |                     self.run_x_engagement()
 387 |                     self.last_engage = now
 388 |                 
 389 |                 # Pulse Intelligence (every 6 hours)
 390 |                 if self.should_run(self.last_pulse, self.pulse_interval):
 391 |                     logger.info(f"[Cycle {cycle}] Running Pulse Intelligence...")
 392 |                     self.run_pulse_intelligence()
 393 |                     self.last_pulse = now
 394 |                 
 395 |                 # Log stats every 10 cycles
 396 |                 if cycle % 10 == 0:
 397 |                     self.log_stats()
 398 |                     
 399 |             except Exception as e:
 400 |                 logger.error(f"Cycle error: {e}")
 401 |                 traceback.print_exc()
 402 |                 self.stats["errors"] += 1
 403 |             
 404 |             # Sleep 1 minute between checks
 405 |             # --- Comment Radar (every 3 hours, self-timed) ---
 406 |             try:
 407 |                 run_radar_cycle_safe()
 408 |             except Exception as e:
 409 |                 logger.error(f'Radar cycle error: {e}')
 410 | 
 411 |             time.sleep(60)
 412 |         
 413 |         logger.info("Master automation stopped")
 414 |         self.log_stats()
 415 |     
 416 |     def stop(self):
 417 |         """Stop the automation."""
 418 |         self.stop_event.set()
 419 | 
 420 | 
 421 | def main():
 422 |     # Start Nostr relay feed for free Bitcoin intelligence
 423 |     start_nostr_worker()
 424 |     
 425 |     automation = MasterAutomation()
 426 |     
 427 |     try:
 428 |         automation.run()
 429 |     except KeyboardInterrupt:
 430 |         logger.info("Interrupted by user")
 431 |         automation.stop()
 432 | 
 433 | 
 434 | if __name__ == "__main__":
 435 |     main()
 436 | 
 437 |     def run_newsletter(self):
 438 |         """Send daily newsletter at 9am ET (14:00 UTC)"""
 439 |         current_hour = datetime.utcnow().hour
 440 |         
 441 |         # Only run at 14:00 UTC (9am ET)
 442 |         if current_hour != 14:
 443 |             return None
 444 |         
 445 |         try:
 446 |             from services.newsletter_engine import newsletter_engine
 447 |             
 448 |             result = newsletter_engine.run_daily_newsletter()
 449 |             
 450 |             if result.get("success"):
 451 |                 logger.info(f"Newsletter sent to {result.get('sent', 0)} subscribers")
 452 |                 self.stats["newsletters_sent"] = self.stats.get("newsletters_sent", 0) + 1
 453 |             
 454 |             return result
 455 |             
 456 |         except Exception as e:
 457 |             logger.error(f"Newsletter error: {e}")
 458 |             return None
 459 | 
```

### File: services/x_automation_service.py (301 lines)
```
   1 | 
   2 | """
   3 | X (Twitter) Automation Service
   4 | ==============================
   5 | Handles:
   6 | - Auto-engagement with Bitcoin content
   7 | - Article posting to X
   8 | - Sentiment monitoring
   9 | - Follower growth tactics
  10 | """
  11 | 
  12 | import os
  13 | import logging
  14 | import random
  15 | from datetime import datetime
  16 | from typing import Dict, List, Optional
  17 | 
  18 | logger = logging.getLogger(__name__)
  19 | 
  20 | # TWEET KILL SWITCH - remove after deploy confirmed
  21 | import os
  22 | 
  23 | # Nostr OG signal for original tweet content
  24 | try:
  25 |     from services.nostr_radar_bridge import generate_original_tweet_content, get_daily_spotlight
  26 |     NOSTR_TWEETS_AVAILABLE = True
  27 | except ImportError:
  28 |     NOSTR_TWEETS_AVAILABLE = False
  29 | 
  30 |     # Same call shapes as services/nostr_radar_bridge.py: "nothing to offer", never a TypeError.
  31 |     def generate_original_tweet_content():
  32 |         return None
  33 | 
  34 |     def get_daily_spotlight(hours: int = 24, min_score: float = 55.0, limit: int = 5):
  35 |         return []
  36 | 
  37 | _TWEETS_ENABLED = os.environ.get("ENABLE_TWEETS", "false").lower() == "true"
  38 | 
  39 | class XAutomationService:
  40 |     """
  41 |     Full X/Twitter automation for Protocol Pulse.
  42 |     """
  43 |     
  44 |     def __init__(self):
  45 |         self.api_key = os.environ.get("TWITTER_API_KEY", "")
  46 |         self.api_secret = os.environ.get("TWITTER_API_SECRET", "")
  47 |         self.access_token = os.environ.get("TWITTER_ACCESS_TOKEN", "")
  48 |         self.access_secret = os.environ.get("TWITTER_ACCESS_TOKEN_SECRET", "")
  49 |         self.bearer_token = os.environ.get("TWITTER_BEARER_TOKEN", "")
  50 |         self.client = None
  51 |         self.client_v2 = None
  52 |         self.configured = False
  53 |         self._init_clients()
  54 |     
  55 |     def _init_clients(self):
  56 |         """Initialize Twitter API clients - DISABLED."""
  57 |         try:
  58 |             if self.api_key and self.api_secret and self.access_token and self.access_secret:
  59 |                 import tweepy
  60 |                 auth = tweepy.OAuth1UserHandler(self.api_key, self.api_secret, self.access_token, self.access_secret)
  61 |                 self.client = tweepy.API(auth)
  62 |                 self.client_v2 = tweepy.Client(
  63 |                     bearer_token=self.bearer_token,
  64 |                     consumer_key=self.api_key,
  65 |                     consumer_secret=self.api_secret,
  66 |                     access_token=self.access_token,
  67 |                     access_token_secret=self.access_secret,
  68 |                     wait_on_rate_limit=False
  69 |                 )
  70 |                 self.configured = True
  71 |                 logger.info("XAutomationService clients initialized")
  72 |             else:
  73 |                 logger.warning("X API keys not fully configured")
  74 |         except Exception as e:
  75 |             logger.error(f"X API init failed: {e}")
  76 | 
  77 |     def post_article(self, title: str, url: str, hashtags: List[str] = None) -> Dict:
  78 |         """
  79 |         Post an article to X with optimized formatting.
  80 |         """
  81 |         if not self.client_v2:
  82 |             return {"success": False, "error": "X API not configured"}
  83 |         
  84 |         # Generate engaging hook
  85 |         # No hooks - the tweet itself should be the hook
  86 |         hook = ""
  87 |         
  88 |         # Build tweet (280 char limit, URL = ~23 chars)
  89 |         available = 280 - len(hook) - 25 - 2  # hook + URL + spaces
  90 |         
  91 |         tags = ""  # NO HASHTAGS — X algorithms penalize them
  92 |         
  93 |         if len(title) > available:
  94 |             title = title[:available-3] + "..."
  95 |         
  96 |         tweet = f"{hook} {title}\n\n{tags}\n{url}"
  97 |         
  98 |         try:
  99 |             if not _TWEETS_ENABLED:
 100 |                 logger.info(f'[TWEETS DISABLED] Would have posted: {tweet[:80]}')
 101 |                 return {'success': False, 'reason': 'tweets disabled'}
 102 |             response = self.client_v2.create_tweet(text=tweet)
 103 |             tweet_id = response.data["id"]
 104 |             
 105 |             logger.info(f"Posted to X: {tweet_id}")
 106 |             return {
 107 |                 "success": True,
 108 |                 "tweet_id": str(tweet_id),
 109 |                 "text": tweet
 110 |             }
 111 |             
 112 |         except Exception as e:
 113 |             logger.error(f"X post failed: {e}")
 114 |             return {"success": False, "error": str(e)}
 115 |     
 116 |     def auto_engage(self, max_actions: int = 5) -> Dict:
 117 |         """
 118 |         Automatically engage with relevant Bitcoin content.
 119 |         Likes high-quality posts from Bitcoin educators.
 120 |         """
 121 |         if not self.client_v2:
 122 |             return {"success": False, "error": "X API not configured", "actions": 0}
 123 |         
 124 |         actions = []
 125 |         
 126 |         # Target queries for quality Bitcoin content
 127 |         queries = [
 128 |             "Bitcoin analysis -is:retweet min_faves:100 lang:en",
 129 |             "BTC alpha -is:retweet min_faves:50 lang:en",
 130 |             "#Bitcoin education -is:retweet min_faves:20 lang:en",
 131 |         ]
 132 |         
 133 |         try:
 134 |             for query in queries:
 135 |                 if len(actions) >= max_actions:
 136 |                     break
 137 |                 
 138 |                 try:
 139 |                     tweets = self.client_v2.search_recent_tweets(
 140 |                         query=query,
 141 |                         max_results=10,
 142 |                         tweet_fields=["public_metrics", "author_id"]
 143 |                     )
 144 |                     
 145 |                     if not tweets.data:
 146 |                         continue
 147 |                     
 148 |                     for tweet in tweets.data[:2]:
 149 |                         if len(actions) >= max_actions:
 150 |                             break
 151 |                         
 152 |                         try:
 153 |                             self.client_v2.like(tweet.id)
 154 |                             actions.append({
 155 |                                 "type": "like",
 156 |                                 "tweet_id": str(tweet.id),
 157 |                                 "preview": tweet.text[:50]
 158 |                             })
 159 |                             logger.debug(f"Liked tweet {tweet.id}")
 160 |                         except Exception as e:
 161 |                             logger.debug(f"Like failed: {e}")
 162 |                             
 163 |                 except Exception as e:
 164 |                     logger.debug(f"Query failed: {e}")
 165 |             
 166 |             return {
 167 |                 "success": True,
 168 |                 "actions": len(actions),
 169 |                 "details": actions
 170 |             }
 171 |             
 172 |         except Exception as e:
 173 |             logger.error(f"Auto-engage error: {e}")
 174 |             return {"success": False, "error": str(e), "actions": 0}
 175 |     
 176 |     def get_bitcoin_mentions(self, count: int = 20) -> List[Dict]:
 177 |         """Get recent Bitcoin mentions for sentiment analysis."""
 178 |         if not self.client_v2:
 179 |             return []
 180 |         
 181 |         try:
 182 |             tweets = self.client_v2.search_recent_tweets(
 183 |                 query="Bitcoin -is:retweet lang:en",
 184 |                 max_results=count,
 185 |                 tweet_fields=["public_metrics", "created_at"]
 186 |             )
 187 |             
 188 |             if not tweets.data:
 189 |                 return []
 190 |             
 191 |             return [
 192 |                 {
 193 |                     "id": str(t.id),
 194 |                     "text": t.text,
 195 |                     "likes": t.public_metrics.get("like_count", 0),
 196 |                     "retweets": t.public_metrics.get("retweet_count", 0),
 197 |                     "created_at": t.created_at.isoformat() if t.created_at else None
 198 |                 }
 199 |                 for t in tweets.data
 200 |             ]
 201 |             
 202 |         except Exception as e:
 203 |             logger.error(f"Get mentions error: {e}")
 204 |             return []
 205 |     
 206 |     def get_account_metrics(self) -> Dict:
 207 |         """Get our account's performance metrics."""
 208 |         if not self.client_v2:
 209 |             return {}
 210 |         
 211 |         try:
 212 |             me = self.client_v2.get_me(user_fields=["public_metrics"])
 213 |             if not me.data:
 214 |                 return {}
 215 |             
 216 |             metrics = me.data.public_metrics or {}
 217 |             return {
 218 |                 "followers": metrics.get("followers_count", 0),
 219 |                 "following": metrics.get("following_count", 0),
 220 |                 "tweets": metrics.get("tweet_count", 0),
 221 |                 "listed": metrics.get("listed_count", 0)
 222 |             }
 223 |             
 224 |         except Exception as e:
 225 |             logger.error(f"Get metrics error: {e}")
 226 |             return {}
 227 | 
 228 | 
 229 | # Singleton
 230 |     def post_tweet(self, text: str, image_path: str = None) -> dict:
 231 |         """Post a tweet. Wrapper for compatibility."""
 232 |         try:
 233 |             if not self.client:
 234 |                 return {"success": False, "error": "X client not initialized"}
 235 |             
 236 |             if image_path and self.api:
 237 |                 media = self.api.media_upload(image_path)
 238 |                 response = self.client.create_tweet(text=text, media_ids=[media.media_id])
 239 |             else:
 240 |                 response = self.client.create_tweet(text=text)
 241 |             
 242 |             if response and response.data:
 243 |                 return {
 244 |                     "success": True,
 245 |                     "tweet_id": response.data.get("id"),
 246 |                     "text": text
 247 |                 }
 248 |             return {"success": False, "error": "No response from X API"}
 249 |         except Exception as e:
 250 |             return {"success": False, "error": str(e)}
 251 | 
 252 | 
 253 | x_automation_service = XAutomationService()
 254 | 
 255 | 
 256 | # ============================================
 257 | # UNIFIED POSTING WITH QUALITY GATE
 258 | # ============================================
 259 | 
 260 | 
 261 | def post_with_quality_gate(text: str, url: str = None) -> dict:
 262 |     """
 263 |     Universal posting function with full quality pipeline.
 264 |     Use this for ALL automated posts.
 265 |     """
 266 |     from services.human_voice_filter import humanize
 267 |     from services.post_quality_gate import post_quality_gate
 268 |     
 269 |     # 1. Apply human voice filter
 270 |     clean_text = humanize(text)
 271 |     
 272 |     # 2. If URL provided, verify it works
 273 |     if url:
 274 |         link_check = post_quality_gate.verify_link(url)
 275 |         if not link_check["valid"]:
 276 |             return {"error": f"Link failed: {link_check.get('error')}", "posted": False}
 277 |         
 278 |         # Add URL to text if not already there
 279 |         if url not in clean_text:
 280 |             clean_text = f"{clean_text}\n\n{url}"
 281 |     
 282 |     # 3. Verify quality
 283 |     quality = post_quality_gate.verify_tweet_quality(clean_text.replace(url, '').strip() if url else clean_text)
 284 |     
 285 |     if not quality.get("approved", True):
 286 |         return {"error": f"Quality rejected: {quality.get('reason')}", "posted": False}
 287 |     
 288 |     # 4. Post it
 289 |     try:
 290 |         response = x_automation_service.client_v2.create_tweet(text=clean_text[:280])
 291 |         tweet_id = response.data["id"]
 292 |         
 293 |         logging.info(f"Posted with quality gate: {tweet_id}")
 294 |         return {"success": True, "tweet_id": tweet_id, "text": clean_text, "posted": True}
 295 |         
 296 |     except Exception as e:
 297 |         logging.error(f"Post failed: {e}")
 298 |         return {"error": str(e), "posted": False}
 299 | 
 300 | 
 301 | 
```

### File: core/services/xai_gateway.py (534 lines)
```
   1 | """
   2 | xai_gateway.py — Single gateway for ALL Grok/xAI API calls.
   3 | =============================================================
   4 | Every Grok call in Protocol Pulse MUST go through this gateway.
   5 | It enforces daily budget limits, gates search tool usage, provides
   6 | graceful degradation, and alerts on budget/error events.
   7 | 
   8 | Budget defaults (overridable via data/xai_budget_config.json):
   9 |   max_requests_per_day:     400
  10 |   max_search_calls_per_day: 40
  11 |   max_usd_per_day:          1.00
  12 | 
  13 | Two API keys supported:
  14 |   XAI_API_KEY        — intel pipeline (story_engine, x_reader, etc.)
  15 |   XAI_AUDIT_API_KEY  — trifecta audits (cross_llm_audit.py); falls
  16 |                        back to XAI_API_KEY if unset and logs a warning.
  17 | 
  18 | Search tools (web_search, x_search) are OFF by default. Only callers
  19 | that pass allow_search=True get them attached. Only article generators
  20 | for named-person/brand pieces should pass allow_search=True.
  21 | 
  22 | When any budget limit is hit, returns a BudgetExceeded result instead
  23 | of calling the API. Callers degrade gracefully.
  24 | 
  25 | On HTTP 402/429 or budget stop, writes an alert file and sends ONE
  26 | Telegram message per day.
  27 | 
  28 | Counters persist in data/xai_budget.json with daily auto-reset.
  29 | """
  30 | 
  31 | import json
  32 | import logging
  33 | import os
  34 | import time
  35 | import urllib.error
  36 | import urllib.request
  37 | from datetime import datetime, timezone
  38 | from pathlib import Path
  39 | from threading import Lock
  40 | 
  41 | log = logging.getLogger("xai_gateway")
  42 | if not log.handlers:
  43 |     logging.basicConfig(level=logging.INFO,
  44 |                         format="%(asctime)s %(name)s %(levelname)s %(message)s")
  45 | 
  46 | BASE_DIR = Path(__file__).resolve().parent.parent.parent  # protocol_pulse/
  47 | DATA_DIR = BASE_DIR / "data"
  48 | BUDGET_PATH = DATA_DIR / "xai_budget.json"
  49 | CONFIG_PATH = DATA_DIR / "xai_budget_config.json"
  50 | ALERT_PATH = DATA_DIR / "xai_budget_alert.json"
  51 | TG_SENT_PATH = DATA_DIR / "xai_budget_tg_sent.txt"
  52 | ENV_PATH = BASE_DIR / ".env"
  53 | 
  54 | XAI_CHAT_URL = "https://api.x.ai/v1/chat/completions"
  55 | XAI_RESPONSES_URL = "https://api.x.ai/v1/responses"
  56 | 
  57 | # xAI list prices (USD per 1M tokens) as of Sept 2026
  58 | TOKEN_PRICES = {
  59 |     "grok-3":           {"input": 3.00,  "output": 15.00},
  60 |     "grok-3-latest":    {"input": 3.00,  "output": 15.00},
  61 |     "grok-3-mini":      {"input": 0.30,  "output": 1.50},
  62 |     "grok-3-mini-fast": {"input": 0.30,  "output": 1.50},
  63 |     "grok-3-fast":      {"input": 3.00,  "output": 15.00},
  64 |     "grok-4":           {"input": 3.00,  "output": 15.00},
  65 |     "grok-4-latest":    {"input": 3.00,  "output": 15.00},
  66 |     "grok-4-0709":      {"input": 3.00,  "output": 15.00},
  67 |     "grok-4.3":         {"input": 3.00,  "output": 15.00},
  68 |     "grok-2-latest":    {"input": 2.00,  "output": 10.00},
  69 | }
  70 | SEARCH_COST_PER_CALL = 0.005  # $5.09/1K ≈ $0.005/call
  71 | 
  72 | DEFAULT_CONFIG = {
  73 |     "max_requests_per_day": 400,
  74 |     "max_search_calls_per_day": 40,
  75 |     "max_usd_per_day": 1.00,
  76 |     "enabled": True,
  77 | }
  78 | 
  79 | _lock = Lock()
  80 | _tg_sent_today = None  # date string of last Telegram alert
  81 | 
  82 | 
  83 | # ─── Config ──────────────────────────────────────────────────────────────────
  84 | 
  85 | def _load_config():
  86 |     cfg = dict(DEFAULT_CONFIG)
  87 |     try:
  88 |         if CONFIG_PATH.exists():
  89 |             cfg.update(json.loads(CONFIG_PATH.read_text()))
  90 |     except Exception as e:
  91 |         log.warning("bad xai_budget_config.json: %s; using defaults", e)
  92 |     return cfg
  93 | 
  94 | 
  95 | def _get_key(for_audit=False):
  96 |     """Get the appropriate API key. Audit callers get XAI_AUDIT_API_KEY if set."""
  97 |     if for_audit:
  98 |         audit_key = os.environ.get("XAI_AUDIT_API_KEY", "").strip()
  99 |         if audit_key:
 100 |             return audit_key
 101 |         log.warning("XAI_AUDIT_API_KEY not set; falling back to XAI_API_KEY for audit")
 102 |     key = os.environ.get("XAI_API_KEY", "").strip()
 103 |     if key:
 104 |         return key
 105 |     # Try .env file
 106 |     try:
 107 |         for line in ENV_PATH.read_text().splitlines():
 108 |             line = line.strip()
 109 |             if line.startswith("XAI_API_KEY=") and not line.startswith("#"):
 110 |                 return line.split("=", 1)[1].strip().strip('"').strip("'")
 111 |     except Exception:
 112 |         pass
 113 |     return ""
 114 | 
 115 | 
 116 | # ─── Budget counters ─────────────────────────────────────────────────────────
 117 | 
 118 | def _today_str():
 119 |     return datetime.now(timezone.utc).strftime("%Y-%m-%d")
 120 | 
 121 | 
 122 | def _load_budget():
 123 |     try:
 124 |         if BUDGET_PATH.exists():
 125 |             data = json.loads(BUDGET_PATH.read_text())
 126 |             if data.get("date") == _today_str():
 127 |                 return data
 128 |     except Exception:
 129 |         pass
 130 |     # Reset for new day
 131 |     return {
 132 |         "date": _today_str(),
 133 |         "requests": 0,
 134 |         "search_calls": 0,
 135 |         "est_usd": 0.0,
 136 |         "blocked_requests": 0,
 137 |         "errors_402": 0,
 138 |         "errors_429": 0,
 139 |     }
 140 | 
 141 | 
 142 | def _save_budget(data):
 143 |     try:
 144 |         DATA_DIR.mkdir(parents=True, exist_ok=True)
 145 |         BUDGET_PATH.write_text(json.dumps(data, indent=2))
 146 |     except Exception as e:
 147 |         log.warning("failed to save budget: %s", e)
 148 | 
 149 | 
 150 | def _estimate_cost(model, input_tokens, output_tokens, search_calls):
 151 |     prices = TOKEN_PRICES.get(model, TOKEN_PRICES.get("grok-3"))
 152 |     cost = (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000
 153 |     cost += search_calls * SEARCH_COST_PER_CALL
 154 |     return round(cost, 6)
 155 | 
 156 | 
 157 | # ─── Telegram alert ──────────────────────────────────────────────────────────
 158 | 
 159 | def _send_telegram(message):
 160 |     global _tg_sent_today
 161 |     today = _today_str()
 162 |     if _tg_sent_today == today:
 163 |         log.info("Telegram alert already sent today; skipping")
 164 |         return
 165 |     # 2026-12-10 (owner PBX: "patch the XAI alert"): the once-a-day rule must hold across
 166 |     # processes too; each cron run is a new process, so the in-memory flag alone sent one
 167 |     # alert per blocked call.
 168 |     try:
 169 |         if TG_SENT_PATH.exists() and TG_SENT_PATH.read_text().strip() == today:
 170 |             _tg_sent_today = today
 171 |             log.info("Telegram alert already sent today (marker file); skipping")
 172 |             return
 173 |     except Exception:
 174 |         pass
 175 |     token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
 176 |     chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
 177 |     if not token or not chat_id:
 178 |         log.warning("Telegram creds missing; alert not sent: %s", message[:80])
 179 |         return
 180 |     try:
 181 |         url = f"https://api.telegram.org/bot{token}/sendMessage"
 182 |         payload = json.dumps({"chat_id": chat_id, "text": message}).encode()
 183 |         req = urllib.request.Request(url, data=payload,
 184 |                                     headers={"Content-Type": "application/json"})
 185 |         urllib.request.urlopen(req, timeout=15)
 186 |         _tg_sent_today = today
 187 |         try:
 188 |             TG_SENT_PATH.write_text(today)
 189 |         except Exception:
 190 |             pass
 191 |         log.info("Telegram alert sent")
 192 |     except Exception as e:
 193 |         log.warning("Telegram send failed: %s", e)
 194 | 
 195 | 
 196 | def _write_alert(reason, budget_data):
 197 |     try:
 198 |         alert = {
 199 |             "ts": datetime.now(timezone.utc).isoformat(),
 200 |             "reason": reason,
 201 |             "budget": budget_data,
 202 |         }
 203 |         ALERT_PATH.write_text(json.dumps(alert, indent=2))
 204 |     except Exception as e:
 205 |         log.warning("failed to write alert file: %s", e)
 206 | 
 207 | 
 208 | # ─── BudgetExceeded result ───────────────────────────────────────────────────
 209 | 
 210 | class BudgetExceeded:
 211 |     """Returned instead of API response when budget is hit.
 212 |     Callers check: if isinstance(result, BudgetExceeded): degrade gracefully.
 213 |     """
 214 |     def __init__(self, reason, budget_data):
 215 |         self.reason = reason
 216 |         self.budget = budget_data
 217 |         self.text = ""
 218 |         self.usage = {}
 219 | 
 220 |     def __repr__(self):
 221 |         return f"BudgetExceeded({self.reason})"
 222 | 
 223 |     def __bool__(self):
 224 |         return False
 225 | 
 226 | 
 227 | # ─── Main API ────────────────────────────────────────────────────────────────
 228 | 
 229 | def chat(messages, model="grok-3-mini-fast", max_tokens=2000, temperature=0.3,
 230 |          allow_search=False, search_tools=None, for_audit=False,
 231 |          timeout=60, dry_run=False):
 232 |     """Send a chat completion request through the gateway.
 233 | 
 234 |     Args:
 235 |         messages: list of {role, content} dicts
 236 |         model: Grok model name
 237 |         max_tokens: max completion tokens
 238 |         temperature: sampling temperature
 239 |         allow_search: if True, attach search_tools (web_search/x_search)
 240 |         search_tools: list of tool dicts, e.g. [{"type": "web_search"}]
 241 |                       Only used when allow_search=True
 242 |         for_audit: if True, use XAI_AUDIT_API_KEY
 243 |         timeout: request timeout in seconds
 244 |         dry_run: if True, count against budget but don't call API
 245 | 
 246 |     Returns:
 247 |         str (response text) on success
 248 |         BudgetExceeded on budget hit
 249 |         None on API error
 250 |     """
 251 |     cfg = _load_config()
 252 |     if not cfg.get("enabled"):
 253 |         log.warning("xAI gateway disabled via config")
 254 |         return BudgetExceeded("gateway_disabled", {})
 255 | 
 256 |     with _lock:
 257 |         budget = _load_budget()
 258 | 
 259 |         # Count search calls
 260 |         n_search = 0
 261 |         actual_tools = None
 262 |         if allow_search and search_tools:
 263 |             actual_tools = search_tools
 264 |             n_search = len(search_tools)
 265 | 
 266 |         # Budget checks
 267 |         if budget["requests"] >= cfg["max_requests_per_day"]:
 268 |             budget["blocked_requests"] += 1
 269 |             _save_budget(budget)
 270 |             reason = f"max_requests_per_day ({cfg['max_requests_per_day']}) exceeded"
 271 |             _write_alert(reason, budget)
 272 |             _send_telegram(f"[xAI BUDGET] {reason}. Day total: {budget['requests']} req, ${budget['est_usd']:.2f}")
 273 |             return BudgetExceeded(reason, budget)
 274 | 
 275 |         if n_search > 0 and budget["search_calls"] + n_search > cfg["max_search_calls_per_day"]:
 276 |             budget["blocked_requests"] += 1
 277 |             _save_budget(budget)
 278 |             reason = f"max_search_calls_per_day ({cfg['max_search_calls_per_day']}) exceeded"
 279 |             _write_alert(reason, budget)
 280 |             _send_telegram(f"[xAI BUDGET] {reason}. Day total: {budget['search_calls']} searches, ${budget['est_usd']:.2f}")
 281 |             return BudgetExceeded(reason, budget)
 282 | 
 283 |         if budget["est_usd"] >= cfg["max_usd_per_day"]:
 284 |             budget["blocked_requests"] += 1
 285 |             _save_budget(budget)
 286 |             reason = f"max_usd_per_day (${cfg['max_usd_per_day']:.2f}) exceeded"
 287 |             _write_alert(reason, budget)
 288 |             _send_telegram(f"[xAI BUDGET] {reason}. Day total: ${budget['est_usd']:.2f}")
 289 |             return BudgetExceeded(reason, budget)
 290 | 
 291 |         # Pre-increment counters
 292 |         budget["requests"] += 1
 293 |         budget["search_calls"] += n_search
 294 |         _save_budget(budget)
 295 | 
 296 |     if dry_run:
 297 |         est = _estimate_cost(model, 1000, 500, n_search)
 298 |         with _lock:
 299 |             budget = _load_budget()
 300 |             budget["est_usd"] += est
 301 |             _save_budget(budget)
 302 |         return f"[DRY_RUN] model={model} search={n_search} est_cost=${est:.4f}"
 303 | 
 304 |     key = _get_key(for_audit=for_audit)
 305 |     if not key:
 306 |         log.error("No XAI API key available")
 307 |         return None
 308 | 
 309 |     body = {
 310 |         "model": model,
 311 |         "messages": messages,
 312 |         "max_tokens": max_tokens,
 313 |         "temperature": temperature,
 314 |     }
 315 |     if actual_tools:
 316 |         body["tools"] = actual_tools
 317 | 
 318 |     try:
 319 |         req = urllib.request.Request(
 320 |             XAI_CHAT_URL,
 321 |             data=json.dumps(body).encode(),
 322 |             headers={
 323 |                 "Authorization": f"Bearer {key}",
 324 |                 "Content-Type": "application/json",
 325 |             },
 326 |         )
 327 |         resp = urllib.request.urlopen(req, timeout=timeout)
 328 |         data = json.loads(resp.read().decode())
 329 |     except urllib.error.HTTPError as e:
 330 |         code = e.code
 331 |         detail = ""
 332 |         try:
 333 |             detail = e.read().decode()[:300]
 334 |         except Exception:
 335 |             pass
 336 |         log.error("xAI HTTP %s: %s", code, detail)
 337 |         with _lock:
 338 |             budget = _load_budget()
 339 |             if code == 402:
 340 |                 budget["errors_402"] += 1
 341 |             elif code == 429:
 342 |                 budget["errors_429"] += 1
 343 |             _save_budget(budget)
 344 |             _write_alert(f"HTTP {code}", budget)
 345 |             _send_telegram(f"[xAI ERROR] HTTP {code} on {model}. Budget: ${budget['est_usd']:.2f}/{cfg['max_usd_per_day']:.2f}")
 346 |         return None
 347 |     except Exception as e:
 348 |         log.error("xAI request failed: %s", e)
 349 |         return None
 350 | 
 351 |     # Extract response text
 352 |     text = ""
 353 |     usage = data.get("usage", {}) or {}
 354 |     for choice in data.get("choices", []):
 355 |         msg = choice.get("message", {})
 356 |         text += msg.get("content", "") or ""
 357 | 
 358 |     # Update cost estimate
 359 |     input_tokens = usage.get("prompt_tokens", 0) or usage.get("input_tokens", 0)
 360 |     output_tokens = usage.get("completion_tokens", 0) or usage.get("output_tokens", 0)
 361 |     est = _estimate_cost(model, input_tokens, output_tokens, n_search)
 362 |     with _lock:
 363 |         budget = _load_budget()
 364 |         budget["est_usd"] += est
 365 |         _save_budget(budget)
 366 |         if budget["est_usd"] >= cfg["max_usd_per_day"]:
 367 |             _write_alert(f"USD ceiling hit after request", budget)
 368 |             _send_telegram(f"[xAI BUDGET] Daily USD ceiling hit: ${budget['est_usd']:.2f}/{cfg['max_usd_per_day']:.2f}")
 369 | 
 370 |     return text
 371 | 
 372 | 
 373 | def responses(input_content, model="grok-4.3", allow_search=False,
 374 |               search_tools=None, for_audit=False, timeout=80, dry_run=False):
 375 |     """Send a request to the /v1/responses endpoint (Agent Tools API).
 376 | 
 377 |     Args:
 378 |         input_content: string or list of message dicts
 379 |         model: Grok model name
 380 |         allow_search: if True, attach search_tools
 381 |         search_tools: list of tool dicts, e.g. [{"type": "x_search"}]
 382 |         for_audit: if True, use XAI_AUDIT_API_KEY
 383 |         timeout: request timeout in seconds
 384 |         dry_run: if True, count against budget but don't call API
 385 | 
 386 |     Returns:
 387 |         tuple (text, raw_data) on success
 388 |         BudgetExceeded on budget hit
 389 |         (None, {}) on API error
 390 |     """
 391 |     cfg = _load_config()
 392 |     if not cfg.get("enabled"):
 393 |         return BudgetExceeded("gateway_disabled", {})
 394 | 
 395 |     with _lock:
 396 |         budget = _load_budget()
 397 |         n_search = 0
 398 |         actual_tools = None
 399 |         if allow_search and search_tools:
 400 |             actual_tools = search_tools
 401 |             n_search = len(search_tools)
 402 | 
 403 |         if budget["requests"] >= cfg["max_requests_per_day"]:
 404 |             budget["blocked_requests"] += 1
 405 |             _save_budget(budget)
 406 |             reason = f"max_requests_per_day ({cfg['max_requests_per_day']}) exceeded"
 407 |             _write_alert(reason, budget)
 408 |             _send_telegram(f"[xAI BUDGET] {reason}")
 409 |             return BudgetExceeded(reason, budget)
 410 | 
 411 |         if n_search > 0 and budget["search_calls"] + n_search > cfg["max_search_calls_per_day"]:
 412 |             budget["blocked_requests"] += 1
 413 |             _save_budget(budget)
 414 |             reason = f"max_search_calls_per_day ({cfg['max_search_calls_per_day']}) exceeded"
 415 |             _write_alert(reason, budget)
 416 |             _send_telegram(f"[xAI BUDGET] {reason}")
 417 |             return BudgetExceeded(reason, budget)
 418 | 
 419 |         if budget["est_usd"] >= cfg["max_usd_per_day"]:
 420 |             budget["blocked_requests"] += 1
 421 |             _save_budget(budget)
 422 |             reason = f"max_usd_per_day (${cfg['max_usd_per_day']:.2f}) exceeded"
 423 |             _write_alert(reason, budget)
 424 |             _send_telegram(f"[xAI BUDGET] {reason}")
 425 |             return BudgetExceeded(reason, budget)
 426 | 
 427 |         budget["requests"] += 1
 428 |         budget["search_calls"] += n_search
 429 |         _save_budget(budget)
 430 | 
 431 |     if dry_run:
 432 |         est = _estimate_cost(model, 1000, 500, n_search)
 433 |         with _lock:
 434 |             budget = _load_budget()
 435 |             budget["est_usd"] += est
 436 |             _save_budget(budget)
 437 |         return f"[DRY_RUN] model={model} search={n_search}", {}
 438 | 
 439 |     key = _get_key(for_audit=for_audit)
 440 |     if not key:
 441 |         log.error("No XAI API key available")
 442 |         return None, {}
 443 | 
 444 |     body = {"model": model, "input": input_content}
 445 |     if actual_tools:
 446 |         body["tools"] = actual_tools
 447 | 
 448 |     try:
 449 |         req = urllib.request.Request(
 450 |             XAI_RESPONSES_URL,
 451 |             data=json.dumps(body).encode(),
 452 |             headers={
 453 |                 "Authorization": f"Bearer {key}",
 454 |                 "Content-Type": "application/json",
 455 |             },
 456 |         )
 457 |         resp = urllib.request.urlopen(req, timeout=timeout)
 458 |         data = json.loads(resp.read().decode())
 459 |     except urllib.error.HTTPError as e:
 460 |         code = e.code
 461 |         log.error("xAI HTTP %s on /responses", code)
 462 |         with _lock:
 463 |             budget = _load_budget()
 464 |             if code == 402:
 465 |                 budget["errors_402"] += 1
 466 |             elif code == 429:
 467 |                 budget["errors_429"] += 1
 468 |             _save_budget(budget)
 469 |             _write_alert(f"HTTP {code} on /responses", budget)
 470 |             _send_telegram(f"[xAI ERROR] HTTP {code} on {model} (/responses)")
 471 |         return None, {}
 472 |     except Exception as e:
 473 |         log.error("xAI /responses failed: %s", e)
 474 |         return None, {}
 475 | 
 476 |     usage = data.get("usage", {}) or {}
 477 |     input_tokens = usage.get("input_tokens", 0)
 478 |     output_tokens = usage.get("output_tokens", 0)
 479 |     est = _estimate_cost(model, input_tokens, output_tokens, n_search)
 480 | 
 481 |     with _lock:
 482 |         budget = _load_budget()
 483 |         budget["est_usd"] += est
 484 |         _save_budget(budget)
 485 | 
 486 |     # Extract text from Agent Tools response
 487 |     text = ""
 488 |     for item in data.get("output", []):
 489 |         if item.get("type") == "message":
 490 |             for c in item.get("content", []):
 491 |                 if c.get("type") in ("output_text", "text"):
 492 |                     text += c.get("text", "")
 493 | 
 494 |     return text, data
 495 | 
 496 | 
 497 | def status():
 498 |     """Return current budget status for watchdog/dashboard consumption."""
 499 |     cfg = _load_config()
 500 |     with _lock:
 501 |         budget = _load_budget()
 502 |     return {
 503 |         "date": budget.get("date"),
 504 |         "requests": budget.get("requests", 0),
 505 |         "max_requests": cfg["max_requests_per_day"],
 506 |         "search_calls": budget.get("search_calls", 0),
 507 |         "max_search_calls": cfg["max_search_calls_per_day"],
 508 |         "est_usd": budget.get("est_usd", 0),
 509 |         "max_usd": cfg["max_usd_per_day"],
 510 |         "blocked": budget.get("blocked_requests", 0),
 511 |         "errors_402": budget.get("errors_402", 0),
 512 |         "errors_429": budget.get("errors_429", 0),
 513 |         "enabled": cfg.get("enabled", True),
 514 |         "pct_requests": round(budget.get("requests", 0) / max(cfg["max_requests_per_day"], 1) * 100, 1),
 515 |         "pct_usd": round(budget.get("est_usd", 0) / max(cfg["max_usd_per_day"], 0.01) * 100, 1),
 516 |     }
 517 | 
 518 | 
 519 | # ─── CLI smoke test ──────────────────────────────────────────────────────────
 520 | 
 521 | if __name__ == "__main__":
 522 |     import sys
 523 |     if "--status" in sys.argv:
 524 |         print(json.dumps(status(), indent=2))
 525 |     elif "--dry-run" in sys.argv:
 526 |         r = chat([{"role": "user", "content": "test"}], dry_run=True)
 527 |         print(r)
 528 |         print(json.dumps(status(), indent=2))
 529 |     else:
 530 |         r = chat([{"role": "user", "content": "Reply with ALIVE"}],
 531 |                  model="grok-3-mini-fast", max_tokens=10)
 532 |         print(f"Response: {r}")
 533 |         print(json.dumps(status(), indent=2))
 534 | 
```

### File: tests/test_master_autopost_gate.py (156 lines)
```
   1 | """The daemon's X auto-posts honour the tweet kill switch (ENABLE_TWEETS).
   2 | 
   3 | master_automation.py loads .env at start, which in production sets AUTOPOST_X=true. The owner ordered no auto-posting
   4 | to X on 2026-11-16; ENABLE_TWEETS (off unless "true") is the switch that lifts it. Neither x_automation_service.post_tweet
   5 | nor XService.post_tweet checks that switch, so the daemon must: after a published article (post_to_x) and for the Pulse
   6 | hook post. Each test drives the daemon's own method and watches the poster; every outside module is a stub, nothing
   7 | touches the network, the database or a production file.
   8 | """
   9 | import importlib.util
  10 | import json
  11 | import sys
  12 | import types
  13 | from pathlib import Path
  14 | 
  15 | import pytest
  16 | 
  17 | ROOT = Path(__file__).resolve().parents[1]
  18 | ARTICLE_ID = 4242
  19 | VIDEO_URL = "https://www.youtube.com/watch?v=abc123"
  20 | 
  21 | 
  22 | @pytest.fixture
  23 | def daemon(tmp_path, monkeypatch):
  24 |     """master_automation loaded from this tree, inside a scratch cwd (it logs to logs/ and writes data/ there)."""
  25 |     (tmp_path / "logs").mkdir()
  26 |     monkeypatch.chdir(tmp_path)
  27 |     monkeypatch.syspath_prepend(str(ROOT))
  28 |     import dotenv
  29 |     monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)  # no key file reaches the test process
  30 |     spec = importlib.util.spec_from_file_location("master_automation_under_test", ROOT / "master_automation.py")
  31 |     module = importlib.util.module_from_spec(spec)
  32 |     spec.loader.exec_module(module)
  33 |     monkeypatch.setenv("AUTOPOST_X", "true")  # what .env gives the daemon in production
  34 |     monkeypatch.delenv("ENABLE_TWEETS", raising=False)
  35 |     return module
  36 | 
  37 | 
  38 | def _stub(monkeypatch, name, **attrs):
  39 |     module = types.ModuleType(name)
  40 |     for key, value in attrs.items():
  41 |         setattr(module, key, value)
  42 |     monkeypatch.setitem(sys.modules, name, module)
  43 |     return module
  44 | 
  45 | 
  46 | @pytest.fixture
  47 | def article_poster(monkeypatch):
  48 |     """A published article from the article cycle, and a spy on the X post it may lead to."""
  49 |     posted, contexts = [], []
  50 | 
  51 |     class _Context:
  52 |         def __enter__(self):
  53 |             contexts.append(1)
  54 |             return self
  55 | 
  56 |         def __exit__(self, *exc):
  57 |             return False
  58 | 
  59 |     article = types.SimpleNamespace(id=ARTICLE_ID, title="Open models against unlimited money", summary="A summary")
  60 |     _stub(monkeypatch, "services.article_automation",
  61 |           run_article_generation_cycle=lambda: {"success": True, "published": True, "article_id": ARTICLE_ID})
  62 |     _stub(monkeypatch, "app", app=types.SimpleNamespace(app_context=_Context))
  63 |     _stub(monkeypatch, "models",
  64 |           Article=types.SimpleNamespace(query=types.SimpleNamespace(get=lambda i: article if i == ARTICLE_ID else None)))
  65 |     _stub(monkeypatch, "services.post_quality_gate", post_quality_gate=types.SimpleNamespace(
  66 |         process_article_post=lambda **kw: {"approved": True, "tweet_text": f"tweet for article {kw['article_id']}"}))
  67 |     _stub(monkeypatch, "services.x_automation_service", x_automation_service=types.SimpleNamespace(
  68 |         post_tweet=lambda text, *a, **k: posted.append(text) or {"success": True}))
  69 |     return types.SimpleNamespace(posted=posted, contexts=contexts)
  70 | 
  71 | 
  72 | @pytest.fixture
  73 | def pulse_poster(monkeypatch):
  74 |     """A successful Pulse run with one hook to post, and a spy on XService."""
  75 |     posted = []
  76 | 
  77 |     class _XService:
  78 |         def post_tweet(self, text, *a, **k):
  79 |             posted.append(text)
  80 |             return {"success": True}
  81 | 
  82 |     _stub(monkeypatch, "services.pulse_intelligence", pulse_intelligence=types.SimpleNamespace(
  83 |         run_daily_pulse=lambda: {"status": "success", "videos_processed": 1,
  84 |                                  "x_posts": [{"hook": "worth a watch [LINK]", "video": {"url": VIDEO_URL}}]}))
  85 |     _stub(monkeypatch, "services.x_service", XService=_XService)
  86 |     _stub(monkeypatch, "services.human_voice_filter", humanize=lambda text: text)
  87 |     _stub(monkeypatch, "services.post_quality_gate",
  88 |           post_quality_gate=types.SimpleNamespace(verify_link=lambda url: {"valid": True}))
  89 |     return types.SimpleNamespace(posted=posted)
  90 | 
  91 | 
  92 | def test_published_article_is_not_posted_while_the_kill_switch_is_down(daemon, article_poster):
  93 |     daemon.MasterAutomation().run_article_generation()
  94 | 
  95 |     assert article_poster.posted == []
  96 |     assert article_poster.contexts == []  # it never even opened the website app to look the article up
  97 | 
  98 | 
  99 | def test_published_article_is_posted_once_the_kill_switch_is_lifted(daemon, article_poster, monkeypatch):
 100 |     monkeypatch.setenv("ENABLE_TWEETS", "true")
 101 | 
 102 |     daemon.MasterAutomation().run_article_generation()
 103 | 
 104 |     assert article_poster.posted == [f"tweet for article {ARTICLE_ID}"]
 105 | 
 106 | 
 107 | @pytest.mark.parametrize("switch", ["false", "", "yes", "1"])
 108 | def test_only_the_word_true_lifts_the_kill_switch(daemon, article_poster, monkeypatch, switch):
 109 |     monkeypatch.setenv("ENABLE_TWEETS", switch)
 110 | 
 111 |     daemon.MasterAutomation().post_to_x(ARTICLE_ID)
 112 | 
 113 |     assert article_poster.posted == []
 114 | 
 115 | 
 116 | def test_without_autopost_x_nothing_is_posted_even_with_the_switch_lifted(daemon, article_poster, monkeypatch):
 117 |     monkeypatch.delenv("AUTOPOST_X")
 118 |     monkeypatch.setenv("ENABLE_TWEETS", "true")
 119 | 
 120 |     daemon.MasterAutomation().run_article_generation()
 121 | 
 122 |     assert article_poster.posted == []
 123 | 
 124 | 
 125 | def test_pulse_hook_is_not_posted_while_the_kill_switch_is_down(daemon, pulse_poster, tmp_path):
 126 |     daemon.MasterAutomation().run_pulse_intelligence()
 127 | 
 128 |     assert pulse_poster.posted == []
 129 |     assert not (tmp_path / "data" / "posted_urls.json").exists()
 130 | 
 131 | 
 132 | def test_pulse_hook_is_posted_once_the_kill_switch_is_lifted(daemon, pulse_poster, monkeypatch, tmp_path):
 133 |     monkeypatch.setenv("ENABLE_TWEETS", "true")
 134 | 
 135 |     daemon.MasterAutomation().run_pulse_intelligence()
 136 | 
 137 |     assert pulse_poster.posted == [f"worth a watch {VIDEO_URL}"]
 138 |     assert VIDEO_URL in json.loads((tmp_path / "data" / "posted_urls.json").read_text())["urls"]
 139 | 
 140 | 
 141 | def test_x_service_fallbacks_take_the_real_arguments_when_the_bridge_is_missing(monkeypatch):
 142 |     monkeypatch.syspath_prepend(str(ROOT))
 143 |     monkeypatch.setitem(sys.modules, "services.nostr_radar_bridge", None)  # import now raises ImportError
 144 |     for name in ("TWITTER_API_KEY", "TWITTER_API_SECRET", "TWITTER_ACCESS_TOKEN",
 145 |                  "TWITTER_ACCESS_TOKEN_SECRET", "TWITTER_BEARER_TOKEN"):
 146 |         monkeypatch.delenv(name, raising=False)
 147 |     spec = importlib.util.spec_from_file_location("x_automation_service_under_test",
 148 |                                                   ROOT / "services" / "x_automation_service.py")
 149 |     service = importlib.util.module_from_spec(spec)
 150 |     spec.loader.exec_module(service)
 151 | 
 152 |     assert service.NOSTR_TWEETS_AVAILABLE is False
 153 |     assert service.get_daily_spotlight(hours=24, min_score=55.0, limit=5) == []
 154 |     assert service.get_daily_spotlight() == []
 155 |     assert service.generate_original_tweet_content() is None
 156 | 
```

### File: services/nostr_feed_worker.py (413 lines)
```
   1 | """
   2 | Nostr Feed Worker — OG roster notes
   3 | ===================================
   4 | Background threads (one per relay) that subscribe to the kind-1 notes of the OG roster's
   5 | pubkeys (services.nostr_signal_service.OG_ROSTER entries that carry a hex "pubkey") and keep
   6 | the newest top-level notes in memory. nostr_signal_service turns them into signals, and the
   7 | article automation uses the best one as an article source attributed to that OG.
   8 | 
   9 | What is cached, and why:
  10 | - Only roster authors. The REQ filter is {"kinds": [1], "authors": [...]}, and an event a relay
  11 |   sends from any other key is dropped.
  12 | - Only authentic events. The id must be the NIP-01 hash of the event and the sig a valid BIP-340
  13 |   signature of it by the event's pubkey, so no relay can put words in an OG's mouth. Without
  14 |   coincurve nothing can be checked, and the worker does not start.
  15 | - Only top-level notes. NIP-10 replies (an "e" tag marked "root" or "reply", or an unmarked
  16 |   positional one) are dropped: out of their thread a reply is a fragment.
  17 | - The newest CACHE_SIZE notes by created_at. An older note never evicts a newer one.
  18 | 
  19 | Architecture:
  20 | - One thread per relay using websocket-client (synchronous, thread-safe)
  21 | - In-memory buffer of the newest notes (thread-lock protected)
  22 | - Relay health tracking: connected, latency, events/min, last event time
  23 | """
  24 | 
  25 | from __future__ import annotations
  26 | 
  27 | import hashlib
  28 | import json
  29 | import logging
  30 | import re
  31 | import threading
  32 | import time
  33 | from collections import deque
  34 | from datetime import datetime
  35 | from typing import Any, Dict, FrozenSet, List, Optional
  36 | 
  37 | try:
  38 |     from coincurve import PublicKeyXOnly  # BIP-340 Schnorr verification
  39 | except ImportError:  # checked in start_worker
  40 |     PublicKeyXOnly = None
  41 | 
  42 | logger = logging.getLogger(__name__)
  43 | 
  44 | # How old a note may be, in hours, for both the REQ sent to relays (SINCE_S) and the article
  45 | # source (article_automation._nostr_og_source passes it to get_nostr_topic). One value for both:
  46 | # a note the article source accepts must also be asked for.
  47 | # 72 h, not 24 h: the keyed OGs post a few top-level notes a week (8 in the 7 days to 2026-12-14,
  48 | # all by Lopp and Jeff Booth). At 24 h the relays sent 0 events at 09:17 ET on 2026-12-14, and at
  49 | # 72 h they sent 10.
  50 | NOSTR_OG_LOOKBACK_HOURS = 72
  51 | 
  52 | # ── Default relay list ─────────────────────────────────────────────────────
  53 | DEFAULT_RELAYS: List[Dict[str, Any]] = [
  54 |     {
  55 |         "url": "wss://relay.damus.io",
  56 |         "name": "Damus",
  57 |         "description": "Largest public relay — most coverage",
  58 |         "nips": ["NIP-01", "NIP-02", "NIP-04", "NIP-09", "NIP-11"],
  59 |     },
  60 |     {
  61 |         "url": "wss://nos.lol",
  62 |         "name": "nos.lol",
  63 |         "description": "Fast, well-maintained public relay",
  64 |         "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11"],
  65 |     },
  66 |     {
  67 |         "url": "wss://relay.nostr.band",
  68 |         "name": "Nostr Band",
  69 |         "description": "Aggregation + search relay",
  70 |         "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11", "NIP-50"],
  71 |     },
  72 |     {
  73 |         "url": "wss://relay.primal.net",
  74 |         "name": "Primal",
  75 |         "description": "High-performance Nostr relay by Primal",
  76 |         "nips": ["NIP-01", "NIP-02", "NIP-09", "NIP-11"],
  77 |     },
  78 | ]
  79 | 
  80 | SUB_ID = "pp_og_feed"
  81 | SINCE_S = NOSTR_OG_LOOKBACK_HOURS * 3600
  82 | REQ_LIMIT = 100
  83 | CACHE_SIZE = 50
  84 | 
  85 | _HEX64 = re.compile(r"[0-9a-f]{64}")
  86 | _HEX128 = re.compile(r"[0-9a-f]{128}")
  87 | 
  88 | # ── In-memory state (thread-safe) ─────────────────────────────────────────
  89 | _lock = threading.Lock()
  90 | _events_cache: deque = deque(maxlen=CACHE_SIZE)  # newest notes; _record_event decides what leaves
  91 | _relay_status: Dict[str, Dict] = {}       # per-relay health
  92 | 
  93 | # Track events per minute per relay
  94 | _relay_event_times: Dict[str, deque] = {}  # relay_url → deque of timestamps
  95 | 
  96 | # Startup flag
  97 | _worker_started = False
  98 | 
  99 | 
 100 | def _now_ts() -> float:
 101 |     return time.time()
 102 | 
 103 | 
 104 | def _init_relay_status(url: str) -> None:
 105 |     with _lock:
 106 |         if url not in _relay_status:
 107 |             _relay_status[url] = {
 108 |                 "url": url,
 109 |                 "connected": False,
 110 |                 "events_session": 0,
 111 |                 "latency_ms": None,
 112 |                 "last_event_at": None,
 113 |                 "events_per_min": 0.0,
 114 |                 "error": None,
 115 |             }
 116 |         if url not in _relay_event_times:
 117 |             _relay_event_times[url] = deque(maxlen=120)  # 2-minute window
 118 | 
 119 | 
 120 | def _og_authors() -> List[str]:
 121 |     """Hex pubkeys of the OG_ROSTER entries that have one.
 122 | 
 123 |     Imported here, not at module top: nostr_signal_service imports this module.
 124 |     """
 125 |     from services.nostr_signal_service import OG_ROSTER
 126 | 
 127 |     return sorted({
 128 |         og["pubkey"] for og in OG_ROSTER
 129 |         if isinstance(og.get("pubkey"), str) and _HEX64.fullmatch(og["pubkey"])
 130 |     })
 131 | 
 132 | 
 133 | def _build_req(authors: List[str], now: Optional[float] = None) -> str:
 134 |     """The one subscription: kind-1 notes by these authors from the last SINCE_S seconds."""
 135 |     since_ts = int(_now_ts() if now is None else now) - SINCE_S
 136 |     return json.dumps(["REQ", SUB_ID, {
 137 |         "kinds": [1],
 138 |         "authors": list(authors),
 139 |         "since": since_ts,
 140 |         "limit": REQ_LIMIT,
 141 |     }])
 142 | 
 143 | 
 144 | def _event_is_authentic(event: Dict) -> bool:
 145 |     """NIP-01: id is the sha256 of [0, pubkey, created_at, kind, tags, content] serialised
 146 |     without whitespace (UTF-8), and sig is the BIP-340 signature of id by pubkey."""
 147 |     if PublicKeyXOnly is None:
 148 |         return False
 149 |     try:
 150 |         pubkey, event_id, sig = event["pubkey"], event["id"], event["sig"]
 151 |         created_at, kind, tags, content = event["created_at"], event["kind"], event["tags"], event["content"]
 152 |         if not (isinstance(pubkey, str) and _HEX64.fullmatch(pubkey)
 153 |                 and isinstance(event_id, str) and _HEX64.fullmatch(event_id)
 154 |                 and isinstance(sig, str) and _HEX128.fullmatch(sig)):
 155 |             return False
 156 |         if type(created_at) is not int or type(kind) is not int:
 157 |             return False
 158 |         if not isinstance(tags, list) or not isinstance(content, str):
 159 |             return False
 160 |         serial = json.dumps([0, pubkey, created_at, kind, tags, content],
 161 |                             separators=(",", ":"), ensure_ascii=False)
 162 |         if hashlib.sha256(serial.encode("utf-8")).hexdigest() != event_id:
 163 |             return False
 164 |         return PublicKeyXOnly(bytes.fromhex(pubkey)).verify(bytes.fromhex(sig), bytes.fromhex(event_id))
 165 |     except Exception:
 166 |         return False
 167 | 
 168 | 
 169 | def _is_reply(event: Dict) -> bool:
 170 |     """NIP-10: an "e" tag marked "root" or "reply", or an unmarked (positional) one, makes a reply.
 171 |     Quotes ("q" tags) and "e" tags with any other marker do not."""
 172 |     for tag in event.get("tags") or []:
 173 |         if isinstance(tag, list) and len(tag) >= 2 and tag[0] == "e":
 174 |             marker = tag[3] if len(tag) >= 4 else ""
 175 |             if marker in ("", "root", "reply"):
 176 |                 return True
 177 |     return False
 178 | 
 179 | 
 180 | def _record_event(relay_url: str, event: Dict) -> bool:
 181 |     """Add a checked note to the cache and update relay stats; True if it was added.
 182 | 
 183 |     When the cache is full the oldest note (by created_at) makes room, and a note no newer
 184 |     than every cached one is not added, so re-sent old notes never push out new ones.
 185 |     """
 186 |     now = _now_ts()
 187 |     with _lock:
 188 |         # Deduplicate by event id
 189 |         event_id = event.get("id", "")
 190 |         if any(e.get("id") == event_id for e in _events_cache):
 191 |             return False
 192 |         if len(_events_cache) >= CACHE_SIZE:
 193 |             oldest = min(_events_cache, key=lambda e: e.get("created_at", 0))
 194 |             if event.get("created_at", 0) <= oldest.get("created_at", 0):
 195 |                 return False
 196 |             _events_cache.remove(oldest)
 197 | 
 198 |         # Enrich event
 199 |         event["_relay"] = relay_url
 200 |         event["_cached_at"] = now
 201 |         _events_cache.appendleft(event)
 202 | 
 203 |         # Update relay stats
 204 |         if relay_url in _relay_status:
 205 |             _relay_status[relay_url]["events_session"] += 1
 206 |             _relay_status[relay_url]["last_event_at"] = datetime.utcnow().isoformat()
 207 | 
 208 |         # Track event timestamps for events/min calculation
 209 |         if relay_url in _relay_event_times:
 210 |             _relay_event_times[relay_url].append(now)
 211 |     return True
 212 | 
 213 | 
 214 | def _accept_event(relay_url: str, event: Any, authors: FrozenSet[str]) -> bool:
 215 |     """Cache one relay EVENT payload if it is an authentic top-level kind-1 note by a roster author."""
 216 |     if not isinstance(event, dict) or event.get("kind") != 1:
 217 |         return False
 218 |     if event.get("pubkey") not in authors or _is_reply(event):
 219 |         return False
 220 |     if not _event_is_authentic(event):
 221 |         logger.warning("Nostr relay %s sent an event that fails its id/signature check: dropped", relay_url)
 222 |         return False
 223 |     return _record_event(relay_url, event)
 224 | 
 225 | 
 226 | def _calc_events_per_min(relay_url: str) -> float:
 227 |     """Sliding window events/minute for a relay."""
 228 |     cutoff = _now_ts() - 60.0
 229 |     with _lock:
 230 |         times = _relay_event_times.get(relay_url, deque())
 231 |         recent = sum(1 for t in times if t >= cutoff)
 232 |     return float(recent)
 233 | 
 234 | 
 235 | def _connect_relay(relay_url: str, authors: List[str]) -> None:
 236 |     """Maintain a persistent WebSocket connection to a single relay."""
 237 |     try:
 238 |         import websocket  # websocket-client
 239 |     except ImportError:
 240 |         logger.warning("websocket-client not installed — relay worker disabled")
 241 |         return
 242 | 
 243 |     _init_relay_status(relay_url)
 244 |     author_set = frozenset(authors)
 245 | 
 246 |     while True:
 247 |         connect_start = _now_ts()
 248 |         ws: Optional[websocket.WebSocket] = None
 249 |         try:
 250 |             ws = websocket.create_connection(
 251 |                 relay_url,
 252 |                 timeout=15,
 253 |                 enable_multithread=True,
 254 |             )
 255 |             latency = round((_now_ts() - connect_start) * 1000, 1)
 256 | 
 257 |             with _lock:
 258 |                 _relay_status[relay_url]["connected"] = True
 259 |                 _relay_status[relay_url]["latency_ms"] = latency
 260 |                 _relay_status[relay_url]["error"] = None
 261 | 
 262 |             logger.info("Nostr relay connected: %s (%.0fms)", relay_url, latency)
 263 | 
 264 |             # Subscribe: kind-1 notes by the OG roster's pubkeys, last SINCE_S seconds
 265 |             ws.send(_build_req(authors))
 266 | 
 267 |             # Read loop
 268 |             ws.sock.settimeout(30)
 269 |             while True:
 270 |                 try:
 271 |                     raw = ws.recv()
 272 |                     if not raw:
 273 |                         break
 274 |                     msg = json.loads(raw)
 275 |                     if not isinstance(msg, list) or len(msg) < 2:
 276 |                         continue
 277 |                     msg_type = msg[0]
 278 |                     if msg_type == "EVENT" and len(msg) >= 3:
 279 |                         _accept_event(relay_url, msg[2], author_set)
 280 |                     elif msg_type == "EOSE":
 281 |                         logger.debug("Nostr EOSE from %s — caught up to now", relay_url)
 282 |                     elif msg_type == "NOTICE":
 283 |                         logger.debug("Nostr NOTICE from %s: %s", relay_url, msg[1])
 284 |                     elif msg_type == "CLOSED":
 285 |                         logger.warning("Nostr relay %s closed the subscription: %s",
 286 |                                        relay_url, msg[2] if len(msg) > 2 else "")
 287 | 
 288 |                 except Exception as recv_err:
 289 |                     logger.debug("Nostr recv error from %s: %s", relay_url, recv_err)
 290 |                     break
 291 | 
 292 |         except Exception as conn_err:
 293 |             logger.warning("Nostr relay %s connection failed: %s", relay_url, conn_err)
 294 |             with _lock:
 295 |                 _relay_status[relay_url]["connected"] = False
 296 |                 _relay_status[relay_url]["error"] = str(conn_err)[:120]
 297 |         finally:
 298 |             if ws:
 299 |                 try:
 300 |                     ws.close()
 301 |                 except Exception:
 302 |                     pass
 303 |             with _lock:
 304 |                 if relay_url in _relay_status:
 305 |                     _relay_status[relay_url]["connected"] = False
 306 | 
 307 |         # Reconnect backoff: 30s
 308 |         time.sleep(30)
 309 | 
 310 | 
 311 | def start_worker() -> None:
 312 |     """Launch one daemon thread per relay. Call once on startup.
 313 | 
 314 |     Starts nothing (and says why) when coincurve is missing or no roster entry has a pubkey.
 315 |     """
 316 |     global _worker_started
 317 |     if _worker_started:
 318 |         return
 319 |     if PublicKeyXOnly is None:
 320 |         logger.error("Nostr feed worker NOT started: coincurve is missing, so OG notes cannot be signature-checked")
 321 |         return
 322 |     try:
 323 |         authors = _og_authors()
 324 |     except Exception as e:
 325 |         logger.error("Nostr feed worker NOT started: OG roster unavailable: %s", e)
 326 |         return
 327 |     if not authors:
 328 |         logger.warning("Nostr feed worker NOT started: no OG_ROSTER entry has a hex pubkey")
 329 |         return
 330 |     _worker_started = True
 331 | 
 332 |     for relay in DEFAULT_RELAYS:
 333 |         url = relay["url"]
 334 |         t = threading.Thread(
 335 |             target=_connect_relay,
 336 |             args=(url, authors),
 337 |             daemon=True,
 338 |             name=f"nostr-relay-{url.split('//')[1].split('/')[0]}",
 339 |         )
 340 |         t.start()
 341 |         logger.info("Nostr relay worker started: %s (%d OG authors)", url, len(authors))
 342 | 
 343 | 
 344 | def get_cached_events(limit: int = 50) -> List[Dict]:
 345 |     """Return cached events sorted by created_at descending."""
 346 |     with _lock:
 347 |         events = list(_events_cache)
 348 | 
 349 |     # Sort by created_at desc (most recent first)
 350 |     events.sort(key=lambda e: e.get("created_at", 0), reverse=True)
 351 |     return events[:limit]
 352 | 
 353 | 
 354 | def get_relay_status() -> List[Dict]:
 355 |     """Return current relay health for all tracked relays."""
 356 |     result = []
 357 |     with _lock:
 358 |         statuses = dict(_relay_status)
 359 | 
 360 |     for relay in DEFAULT_RELAYS:
 361 |         url = relay["url"]
 362 |         status = statuses.get(url, {})
 363 |         epm = _calc_events_per_min(url)
 364 | 
 365 |         result.append({
 366 |             "url": url,
 367 |             "name": relay["name"],
 368 |             "description": relay["description"],
 369 |             "nips": relay["nips"],
 370 |             "connected": status.get("connected", False),
 371 |             "latency_ms": status.get("latency_ms"),
 372 |             "events_session": status.get("events_session", 0),
 373 |             "events_per_min": round(epm, 1),
 374 |             "last_event_at": status.get("last_event_at"),
 375 |             "error": status.get("error"),
 376 |         })
 377 | 
 378 |     return result
 379 | 
 380 | 
 381 | def get_stats() -> Dict:
 382 |     """Return aggregate stats across all relays."""
 383 |     with _lock:
 384 |         total_events = len(_events_cache)
 385 |         all_events = list(_events_cache)
 386 |         # under the lock: a relay thread starting up adds its key to _relay_status
 387 |         connected_count = sum(
 388 |             1 for s in _relay_status.values() if s.get("connected")
 389 |         )
 390 | 
 391 |     # Count unique pubkeys seen
 392 |     pubkeys = {e.get("pubkey", "") for e in all_events if e.get("pubkey")}
 393 | 
 394 |     # Count hashtags
 395 |     tag_counts: Dict[str, int] = {}
 396 |     for event in all_events:
 397 |         for tag in event.get("tags", []):
 398 |             if tag and tag[0] == "t" and len(tag) > 1:
 399 |                 t_val = tag[1].lower()
 400 |                 if t_val not in ("bitcoin", "btc"):  # the common tags say nothing
 401 |                     tag_counts[t_val] = tag_counts.get(t_val, 0) + 1
 402 | 
 403 |     top_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10]
 404 | 
 405 |     return {
 406 |         "events_cached": total_events,
 407 |         "relays_connected": connected_count,
 408 |         "relays_total": len(DEFAULT_RELAYS),
 409 |         "unique_pubkeys": len(pubkeys),
 410 |         "top_hashtags": [{"tag": t, "count": c} for t, c in top_tags],
 411 |         "worker_started": _worker_started,
 412 |     }
 413 | 
```

### File: services/nostr_radar_bridge.py (214 lines)
```
   1 | """
   2 | Nostr Radar Bridge — Free Bitcoin Intelligence
   3 | ==============================================
   4 | Replaces X-based Comment Radar with Nostr OG signals.
   5 | """
   6 | import json
   7 | import logging
   8 | from datetime import datetime, timedelta
   9 | from pathlib import Path
  10 | from typing import Dict, List, Optional
  11 | 
  12 | logger = logging.getLogger(__name__)
  13 | 
  14 | try:
  15 |     from services.nostr_signal_service import get_feed, get_og_roster, OG_ROSTER
  16 |     SIGNAL_SERVICE_AVAILABLE = True
  17 | except ImportError:
  18 |     SIGNAL_SERVICE_AVAILABLE = False
  19 |     logger.warning("nostr_signal_service not available")
  20 | 
  21 | TOP_OGS = {"saylor", "lyalden", "jeffbooth", "adam3us", "lopp", "gladstein",
  22 |            "parkerl", "odell", "gigi", "saifedean", "lawrencele", "snowden"}
  23 | 
  24 | def get_hot_nostr_signals(hours: int = 6, min_score: float = 50.0, limit: int = 10, classification: Optional[str] = None) -> List[Dict]:
  25 |     if not SIGNAL_SERVICE_AVAILABLE:
  26 |         logger.warning("[NOSTR] Signal service not available")
  27 |         return []
  28 |     try:
  29 |         feed = get_feed(limit=100, classification=classification)
  30 |         signals = feed.get("signals", [])
  31 |         logger.info(f"[NOSTR] get_hot_nostr_signals: {len(signals)} signals from feed, filtering hours={hours} min_score={min_score}")
  32 |         cutoff = datetime.utcnow() - timedelta(hours=hours)
  33 |         results = []
  34 |         demo_skipped = 0
  35 |         for sig in signals:
  36 |             if sig.get("is_demo"):  # demo text is paired with real OG names: never use it as intelligence
  37 |                 demo_skipped += 1
  38 |                 continue
  39 |             ts_str = sig.get("created_at", "")
  40 |             try:
  41 |                 ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00").replace("+00:00", ""))
  42 |             except:
  43 |                 continue
  44 |             if ts < cutoff:
  45 |                 continue
  46 |             score = sig.get("score") or sig.get("confidence_score") or 0
  47 |             if score is None or score < min_score:
  48 |                 continue
  49 |             results.append({
  50 |                 "id": sig.get("id"), "content": sig.get("content", ""),
  51 |                 "author_id": sig.get("og_id", ""), "author_name": sig.get("og_name", ""),
  52 |                 "author_tier": sig.get("og_tier", 3), "score": score,
  53 |                 "classification": sig.get("classification", "NOISE"),
  54 |                 "sentiment": sig.get("sentiment", 0), "category": sig.get("category", "general"),
  55 |                 "created_at": ts_str, "is_top_og": sig.get("og_id", "") in TOP_OGS,
  56 |             })
  57 |         results.sort(key=lambda x: x["score"], reverse=True)
  58 |         logger.info(f"[NOSTR] get_hot_nostr_signals: {len(results)} passed filters ({demo_skipped} demo signals ignored)")
  59 |         return results[:limit]
  60 |     except Exception as e:
  61 |         logger.error(f"Error getting hot signals: {e}")
  62 |         return []
  63 | 
  64 | def get_article_priority_topic(min_score: float = 70.0, hours: int = 12) -> Optional[Dict]:
  65 |     signals = get_hot_nostr_signals(hours=hours, min_score=min_score, limit=20)
  66 |     if not signals:
  67 |         return None
  68 |     alphas = [s for s in signals if s["classification"] == "ALPHA"]
  69 |     if alphas:
  70 |         best = alphas[0]
  71 |         return {"topic": best["content"][:200], "source_signal": best,
  72 |                 "reasoning": f"ALPHA signal from {best['author_name']} (score {best['score']:.0f})", "priority": "high"}
  73 |     top_og_signals = [s for s in signals if s["is_top_og"]]
  74 |     if top_og_signals:
  75 |         best = top_og_signals[0]
  76 |         return {"topic": best["content"][:200], "source_signal": best,
  77 |                 "reasoning": f"Top OG signal from {best['author_name']} (score {best['score']:.0f})", "priority": "medium"}
  78 |     signal_class = [s for s in signals if s["classification"] == "SIGNAL"]
  79 |     if signal_class:
  80 |         best = signal_class[0]
  81 |         return {"topic": best["content"][:200], "source_signal": best,
  82 |                 "reasoning": f"SIGNAL from {best['author_name']} (score {best['score']:.0f})", "priority": "normal"}
  83 |     return None
  84 | 
  85 | 
  86 | 
  87 | def _generate_tweet_with_llm(signal: dict) -> str:
  88 |     """
  89 |     Generate original tweet content from Nostr OG signal using Claude.
  90 |     Voice: lowercase, no hashtags, no em-dashes, no emoji clutter.
  91 |     """
  92 |     import os
  93 |     import logging
  94 |     logger = logging.getLogger(__name__)
  95 |     
  96 |     try:
  97 |         import anthropic
  98 |         client = anthropic.Anthropic()
  99 |         
 100 |         og_name = signal.get("author_name", "bitcoin og")
 101 |         content = signal.get("content", "")[:500]
 102 |         tier = signal.get("author_tier", 3)
 103 |         
 104 |         tier_context = {
 105 |             1: "legendary bitcoin figure",
 106 |             2: "respected bitcoin voice", 
 107 |             3: "notable bitcoin commentator"
 108 |         }.get(tier, "bitcoin commentator")
 109 |         
 110 |         prompt = f"""Write a single tweet (under 280 chars) reacting to this signal from {og_name}, a {tier_context}.
 111 | 
 112 | Their take: {content}
 113 | 
 114 | Rules:
 115 | - lowercase only
 116 | - no hashtags
 117 | - no em-dashes
 118 | - no emoji
 119 | - no "🧵" or thread markers
 120 | - no hedging ("I think", "maybe", "perhaps")
 121 | - sound like a cypherpunk, not a marketer
 122 | - add insight or amplify the point, don't just summarize
 123 | 
 124 | Just the tweet text, nothing else."""
 125 | 
 126 |         response = client.messages.create(
 127 |             model="claude-sonnet-4-20250514",
 128 |             max_tokens=100,
 129 |             messages=[{"role": "user", "content": prompt}]
 130 |         )
 131 |         
 132 |         tweet = response.content[0].text.strip()
 133 |         # Clean any quotes that Claude might add
 134 |         tweet = tweet.strip('"').strip("'")
 135 |         
 136 |         logger.info(f"[NOSTR] Generated tweet from {og_name} signal: {tweet[:50]}...")
 137 |         return tweet
 138 |         
 139 |     except Exception as e:
 140 |         logger.error(f"[NOSTR] LLM tweet generation failed: {e}")
 141 |         return None
 142 | 
 143 | 
 144 | def generate_original_tweet_content() -> Optional[dict]:
 145 |     """
 146 |     Get a hot Nostr signal and generate original tweet content.
 147 |     Returns dict with signal info + generated tweet text.
 148 |     """
 149 |     import logging
 150 |     logger = logging.getLogger(__name__)
 151 |     
 152 |     try:
 153 |         signals = get_hot_nostr_signals(min_score=60, hours=6)
 154 |         if not signals:
 155 |             logger.debug("[NOSTR] No hot signals for tweet generation")
 156 |             return None
 157 |         
 158 |         # Pick the hottest one
 159 |         top_signal = signals[0]
 160 |         
 161 |         # Generate tweet with LLM
 162 |         tweet_text = _generate_tweet_with_llm(top_signal)
 163 |         if not tweet_text:
 164 |             return None
 165 |         
 166 |         return {
 167 |             "tweet_text": tweet_text,
 168 |             "source_signal": top_signal,
 169 |             "og_name": top_signal.get("author_name", "unknown"),
 170 |             "score": top_signal.get("score", 0),
 171 |         }
 172 |         
 173 |     except Exception as e:
 174 |         logger.error(f"[NOSTR] generate_original_tweet_content failed: {e}")
 175 |         return None
 176 | 
 177 | def get_daily_spotlight(hours: int = 24, min_score: float = 55.0, limit: int = 5) -> List[Dict]:
 178 |     signals = get_hot_nostr_signals(hours=hours, min_score=min_score, limit=50)
 179 |     if not signals:
 180 |         return []
 181 |     by_category: Dict[str, Dict] = {}
 182 |     for sig in signals:
 183 |         cat = sig.get("category", "general")
 184 |         if cat not in by_category or sig["score"] > by_category[cat]["score"]:
 185 |             by_category[cat] = sig
 186 |     spotlight = sorted(by_category.values(), key=lambda x: x["score"], reverse=True)
 187 |     return [{"category": s["category"], "content": s["content"][:200], "author": s["author_name"],
 188 |              "score": s["score"], "classification": s["classification"]} for s in spotlight[:limit]]
 189 | 
 190 | def get_feed_status() -> Dict:
 191 |     try:
 192 |         from services.nostr_feed_worker import get_stats, get_relay_status
 193 |         stats = get_stats()
 194 |         relays = get_relay_status()
 195 |         return {"active": stats.get("worker_started", False), "events_cached": stats.get("events_cached", 0),
 196 |                 "relays_connected": stats.get("relays_connected", 0), "relays_total": stats.get("relays_total", 0), "relays": relays}
 197 |     except Exception as e:
 198 |         return {"active": False, "error": str(e)}
 199 | 
 200 | if __name__ == "__main__":
 201 |     print("=== Nostr Radar Bridge Test ===")
 202 |     status = get_feed_status()
 203 |     print(f"Feed status: {status}")
 204 |     print("--- Hot Signals (last 24h, score >= 40) ---")
 205 |     signals = get_hot_nostr_signals(hours=24, min_score=40, limit=5)
 206 |     for s in signals:
 207 |         print(f"  [{s['score']:.0f}] {s['classification']} | {s['author_name']}: {s['content'][:80]}...")
 208 |     print("--- Article Priority Topic ---")
 209 |     topic = get_article_priority_topic()
 210 |     if topic:
 211 |         print(f"  {topic['reasoning']}")
 212 |     else:
 213 |         print("  No priority topic found")
 214 | 
```

---

## YOUR REVIEW TASK

Perform a forensic code review. Be brutally honest. Cite line numbers.
There is no developer present. No ego to protect. Only quality matters.

### SECTION 1: CORRECTNESS
Walk through the main user flow step by step. Does the code do what it claims?
- Logic errors, wrong variable names, silent failures
- Race conditions (concurrent requests hitting same state)
- N+1 query problems (DB queries inside loops)
- Edge cases that will break in production (empty DB, API timeout, bad input)

### SECTION 2: LAW COMPLIANCE
For each LAW in the governing spec above, state: COMPLIANT / VIOLATION / PARTIAL
Cite specific line numbers for any violation or partial compliance.

### SECTION 3: SECURITY
- SQL injection (check raw queries and ORM filter() with user input)
- Authentication bypasses (routes that should require login but don't)
- Rate limiting gaps (can one user exhaust paid API limits?)
- Secrets in code (API keys, tokens, passwords hardcoded anywhere?)
- Unvalidated user input reaching DB, filesystem, or shell

### SECTION 4: FRONTEND QUALITY
- Does the UI match the spec layout exactly?
- Hardcoded values that should be dynamic (prices, counts, dates)
- Mobile viewport breakage
- JS errors that prevent page functioning
- Loading / error / empty state for every async operation — are all 3 handled?
- Does it look world-class? Or does it look like a rushed prototype?

### SECTION 5: BACKEND QUALITY
- DB operations: try/except with rollback on every write?
- External API calls: timeout + retry + graceful degradation on every call?
- Cron job: does it handle failure without crashing the service?
- Memory leaks: large objects created per-request without cleanup?
- Logging: are errors logged with enough context to debug production issues?

### SECTION 6: WORLD-CLASS GAP ANALYSIS
This is Protocol Pulse — a premium Bitcoin intelligence product.
What would Bloomberg Terminal, Coinbase Advanced, or Blockworks do differently?
What is genuinely missing that would make this impressive to a professional?
DO NOT pad this section. Only include changes with material impact.
If an area is already excellent, explicitly say so — that's equally important.

### SECTION 7: SCORES (0-100 each)
- Backend logic:    X/100
- Frontend/UI:      X/100
- Error handling:   X/100
- Security:         X/100
- Performance:      X/100
- Law compliance:   X/100
- World-class gap:  X/100 (100 = nothing missing, 0 = prototype quality)
- OVERALL:          X/100

### SECTION 8: PRIORITY ACTION PLAN
Every fix and improvement, sorted by impact. Be specific — cite file and line.
Format exactly as:
P0 CRITICAL | [what] | [file:line] | [why it will break production]
P1 HIGH     | [what] | [file:line] | [why it degrades quality]
P2 MEDIUM   | [what] | [file:line] | [enhancement that matters]
P3 LOW      | [what] | [file:line] | [polish]

### SECTION 9: THE ONE THING
If you could only tell the developer one thing to make this dramatically better,
what would it be? One sentence. Make it count.

### SECTION 10: FINAL VERDICT
In 2-3 sentences: is this code ready for production? What must change first?

