# PROTOCOL PULSE — CYCLE 2 CODE AUDIT
# Feature: nostr-worker-commit
# You are performing your SECOND review of this code.
# You now have access to what the other AI models said in Cycle 1.

---

## YOUR CYCLE 1 OUTPUT (what you said before)
[See below — you wrote this]

## WHAT THE OTHER MODELS SAID (Cycle 1)
## GPT4O — CYCLE 1 OUTPUT
### SECTION 1: CORRECTNESS

The code changes appear to align with the intended functionality described in the feature summary. The main user flow involves starting a Nostr feed worker, importing Nostr bridge helpers, and ensuring a Telegram alert system adheres to a once-per-day rule across processes. 

- **Logic Errors**: No logic errors were found in the changed lines.
- **Race Conditions**: The use of a marker file for Telegram alerts could potentially lead to race conditions if two processes attempt to write to the file simultaneously. However, the code appears to handle this by catching exceptions.
- **Edge Cases**: If the marker file is corrupted or partially written, it could lead to duplicate alerts. The code handles exceptions, but this could still result in unexpected behavior.

### SECTION 2: LAW COMPLIANCE

- **LAW 1**: COMPLIANT
  - `master_automation.py:48-67`: The Nostr feed worker is started once and is non-blocking. No imports or operations before the loop can raise exceptions that would crash the daemon.

- **LAW 2**: COMPLIANT
  - `master_automation.py:48`: `load_dotenv()` is used correctly and does not override existing environment variables. No environment values are logged.

- **LAW 3**: COMPLIANT
  - `services/x_automation_service.py:80-87`: The imports are inert, and the service continues to work with `NOSTR_TWEETS_AVAILABLE` set to False if the bridge cannot be imported. The fallback functions have the same call shape as the real ones.

- **LAW 4**: PARTIAL
  - `core/services/xai_gateway.py:21-37`: The marker file system could lead to duplicate alerts if two processes read and write simultaneously. The global variable `_tg_sent_today` is updated correctly, but the file-based system is not foolproof against race conditions.

- **LAW 5**: VIOLATION
  - `master_automation.py:48`: The introduction of `load_dotenv()` allows the `.env` file to set `AUTOPOST_X=true`, which could enable posting to X without checking `_TWEETS_ENABLED`. This violates the owner's stop order.

- **LAW 6**: COMPLIANT
  - No secrets are present in the changed lines.

### SECTION 3: SECURITY

- **SQL Injection**: No SQL operations are directly affected by the changes.
- **Authentication Bypasses**: Not applicable to the changed lines.
- **Rate Limiting Gaps**: The Telegram alert system could potentially be abused if the marker file system fails.
- **Secrets in Code**: No secrets are hardcoded in the changed lines.
- **Unvalidated Input**: No unvalidated input issues in the changed lines.

### SECTION 4: FRONTEND QUALITY

N/A — No frontend/UI changes.

### SECTION 5: BACKEND QUALITY

- **DB Operations**: Not directly affected by the changes.
- **External API Calls**: Telegram API calls have exception handling, but no retries.
- **Cron Job**: The Telegram alert system handles failures without crashing, but race conditions could lead to duplicate alerts.
- **Memory Leaks**: No memory leaks identified in the changes.
- **Logging**: Errors and important actions are logged appropriately.

### SECTION 6: WORLD-CLASS GAP ANALYSIS

The backend logic is robust, but the Telegram alert system could benefit from a more reliable mechanism to handle cross-process communication, such as using a database or a distributed lock system. This would prevent potential race conditions and ensure alerts are sent exactly once per day.

### SECTION 7: SCORES (0-100 each)

- Backend logic:    85/100
- Frontend/UI:      N/A
- Error handling:   80/100
- Security:         75/100
- Performance:      80/100
- Law compliance:   70/100
- World-class gap:  75/100
- OVERALL:          77/100

### SECTION 8: PRIORITY ACTION PLAN

P0 CRITICAL | Remove or modify `load_dotenv()` usage | `master_automation.py:48` | Violates owner's stop order by potentially enabling X posting.
P1 HIGH     | Improve Telegram alert system | `core/services/xai_gateway.py:21-37` | Prevent race conditions with a more reliable cross-process communication method.
P2 MEDIUM   | Add retry logic for Telegram API calls | `core/services/xai_gateway.py:182-185` | Enhance reliability of alert delivery.
P3 LOW      | Enhance logging for marker file operations | `core/services/xai_gateway.py:21-37` | Provide more context for debugging potential race condition issues.

### SECTION 9: THE ONE THING

Ensure that the introduction of `load_dotenv()` does not inadvertently enable features that violate existing operational constraints, such as the owner's stop order on X posting.

### SECTION 10: FINAL VERDICT

The code is not ready for production due to the critical issue of potentially enabling X posting against the owner's directive. Addressing this issue and improving the reliability of the Telegram alert system are necessary steps before deployment.

## GROK — CYCLE 1 OUTPUT
**SECTION 2: LAW COMPLIANCE**

- **LAW 1**: COMPLIANT (master_automation.py:403, 66-67). `start_nostr_worker()` returns immediately on `_worker_started`, missing coincurve, or empty authors. No blocking/crash risk on main thread.
- **LAW 2**: COMPLIANT (master_automation.py:2). `load_dotenv()` (no args) respects existing env; no values logged or printed.
- **LAW 3**: PARTIAL (services/x_automation_service.py:81-87). Imports are inert and fallback-protected. However, `get_daily_spotlight = lambda: None` has wrong call shape vs real `(hours=24, min_score=55.0, limit=5)`.
- **LAW 4**: COMPLIANT (core/services/xai_gateway.py:9, 20-26, 34-37). Marker read before send, written only on success, errors swallowed, `global _tg_sent_today` updated correctly.
- **LAW 5**: COMPLIANT. No changed lines touch `post_tweet`, `_TWEETS_ENABLED`, or AUTOPOST_X paths.
- **LAW 6**: COMPLIANT. No secrets or literals in any diff lines.

**SECTION 1: CORRECTNESS**  
N/A — only 3 small edits under review; no new user flows.

**SECTION 3: SECURITY**  
N/A — no new DB queries, auth, or input paths in changed lines.

**SECTION 4: FRONTEND QUALITY**  
N/A

**SECTION 5: BACKEND QUALITY**  
N/A — changes are minimal and defensive.

**SECTION 6: WORLD-CLASS GAP ANALYSIS**  
N/A — no material new surface.

**SECTION 7: SCORES**  
Backend logic: 95/100  
Frontend/UI: N/A  
Error handling: 90/100  
Security: N/A  
Performance: 95/100  
Law compliance: 92/100  
World-class gap: N/A  
OVERALL: 93/100

**SECTION 8: PRIORITY ACTION PLAN**  
P2 MEDIUM | Fix fallback signature for `get_daily_spotlight` to accept same kwargs as real function | services/x_automation_service.py:87 | Prevents TypeError on future calls  
P3 LOW | Remove duplicate `import os` | services/x_automation_service.py:21

**SECTION 9: THE ONE THING**  
Fix the lambda signature mismatch on `get_daily_spotlight` so the inert import path cannot explode when the feature is later wired in.

**SECTION 10: FINAL VERDICT**  
Ready for merge. All laws are satisfied except one minor signature mismatch in an inert fallback that will only matter on future use. No production risk.

## CLAUDE'S CYCLE 1 CONSENSUS
# CYCLE 1 CONSENSUS: MECHANICAL EXTRACT, NOT A CLAUDE SYNTHESIS

The tool's Claude synthesis (claude-sonnet-4-6) cannot run: the Anthropic account's credit balance is too
low. Below are each model's verdict-bearing lines (law compliance, P0/P1 items, scores, final verdict).
The integrator's consensus, written from the full outputs, is CONSENSUS.md in this folder.

## GEMINI: NO OUTPUT. NOT RUN: no GEMINI_API_KEY in the process environment, ~/protocol_pulse/.env or video_pipeline_v3/.env (looked up by name through relay.get_key on 2026-12-14).

## GPT4O (4754 chars; 12 verdict lines)
- **Edge Cases**: If the marker file is corrupted or partially written, it could lead to duplicate alerts. The code handles exceptions, but this could still result in unexpected behavior.
- **LAW 1**: COMPLIANT
- **LAW 2**: COMPLIANT
- **LAW 3**: COMPLIANT
- **LAW 4**: PARTIAL
- **LAW 5**: VIOLATION
- **LAW 6**: COMPLIANT
- OVERALL:          77/100
P0 CRITICAL | Remove or modify `load_dotenv()` usage | `master_automation.py:48` | Violates owner's stop order by potentially enabling X posting.
P1 HIGH     | Improve Telegram alert system | `core/services/xai_gateway.py:21-37` | Prevent race conditions with a more reliable cross-process communication method.
### SECTION 10: FINAL VERDICT
The code is not ready for production due to the critical issue of potentially enabling X posting against the owner's directive. Addressing this issue and improving the reliability of the Telegram alert system are necessary steps before deployment.

## GROK (2132 chars; 9 verdict lines)
- **LAW 1**: COMPLIANT (master_automation.py:403, 66-67). `start_nostr_worker()` returns immediately on `_worker_started`, missing coincurve, or empty authors. No blocking/crash risk on main thread.
- **LAW 2**: COMPLIANT (master_automation.py:2). `load_dotenv()` (no args) respects existing env; no values logged or printed.
- **LAW 3**: PARTIAL (services/x_automation_service.py:81-87). Imports are inert and fallback-protected. However, `get_daily_spotlight = lambda: None` has wrong call shape vs real `(hours=24, min_score=55.0, limit=5)`.
- **LAW 4**: COMPLIANT (core/services/xai_gateway.py:9, 20-26, 34-37). Marker read before send, written only on success, errors swallowed, `global _tg_sent_today` updated correctly.
- **LAW 5**: COMPLIANT. No changed lines touch `post_tweet`, `_TWEETS_ENABLED`, or AUTOPOST_X paths.
- **LAW 6**: COMPLIANT. No secrets or literals in any diff lines.
OVERALL: 93/100
**SECTION 10: FINAL VERDICT**  
Ready for merge. All laws are satisfied except one minor signature mismatch in an inert fallback that will only matter on future use. No production risk.


---

## ORIGINAL CODE (same code as Cycle 1)
## THE CODE (every new and modified file)

### File: docs/audits/nostr-worker-commit/CHANGE.diff (92 lines)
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
  42 | index 2dcc1db8d..b7fc86b1f 100644
  43 | --- a/master_automation.py
  44 | +++ b/master_automation.py
  45 | @@ -1,5 +1,5 @@
  46 | -
  47 |  #!/usr/bin/env python3
  48 | +from dotenv import load_dotenv; load_dotenv()
  49 |  """
  50 |  PROTOCOL PULSE - MASTER AUTOMATION
  51 |  ===================================
  52 | @@ -30,6 +30,8 @@ import traceback
  53 |  from datetime import datetime, timedelta
  54 |  from threading import Event
  55 |  from services.radar_automation import run_radar_cycle_safe
  56 | +from services.nostr_feed_worker import start_worker as start_nostr_worker
  57 | +from services.nostr_feed_worker import get_stats as get_nostr_feed_stats
  58 |  
  59 |  # Setup logging
  60 |  logging.basicConfig(
  61 | @@ -397,6 +399,9 @@ class MasterAutomation:
  62 |  
  63 |  
  64 |  def main():
  65 | +    # Start Nostr relay feed for free Bitcoin intelligence
  66 | +    start_nostr_worker()
  67 | +    
  68 |      automation = MasterAutomation()
  69 |      
  70 |      try:
  71 | diff --git a/services/x_automation_service.py b/services/x_automation_service.py
  72 | index 0c6976a77..7851d429c 100644
  73 | --- a/services/x_automation_service.py
  74 | +++ b/services/x_automation_service.py
  75 | @@ -19,6 +19,16 @@ logger = logging.getLogger(__name__)
  76 |  
  77 |  # TWEET KILL SWITCH - remove after deploy confirmed
  78 |  import os
  79 | +
  80 | +# Nostr OG signal for original tweet content
  81 | +try:
  82 | +    from services.nostr_radar_bridge import generate_original_tweet_content, get_daily_spotlight
  83 | +    NOSTR_TWEETS_AVAILABLE = True
  84 | +except ImportError:
  85 | +    NOSTR_TWEETS_AVAILABLE = False
  86 | +    generate_original_tweet_content = lambda: None
  87 | +    get_daily_spotlight = lambda: None
  88 | +
  89 |  _TWEETS_ENABLED = os.environ.get("ENABLE_TWEETS", "false").lower() == "true"
  90 |  
  91 |  class XAutomationService:
  92 | 
```

### File: master_automation.py (439 lines)
```
   1 | #!/usr/bin/env python3
   2 | from dotenv import load_dotenv; load_dotenv()
   3 | """
   4 | PROTOCOL PULSE - MASTER AUTOMATION
   5 | ===================================
   6 | The "leave it running overnight" script.
   7 | 
   8 | Runs continuously:
   9 | - Article generation every 15 minutes (Claude + Grok review)
  10 | - Sentiment monitoring every 5 minutes
  11 | - X engagement every 30 minutes (if enabled)
  12 | - Article posting to X every hour (if enabled)
  13 | 
  14 | Usage:
  15 |     python3 master_automation.py
  16 | 
  17 | Environment variables:
  18 |     ENABLE_ARTICLE_AUTOMATION_15M=true  (required)
  19 |     ENABLE_AUTO_PUBLISH=true            (required)
  20 |     AUTOPOST_X=true                     (optional)
  21 |     ENABLE_X_ENGAGE=true                (optional)
  22 | """
  23 | 
  24 | import os
  25 | import json
  26 | import sys
  27 | import time
  28 | import logging
  29 | import traceback
  30 | from datetime import datetime, timedelta
  31 | from threading import Event
  32 | from services.radar_automation import run_radar_cycle_safe
  33 | from services.nostr_feed_worker import start_worker as start_nostr_worker
  34 | from services.nostr_feed_worker import get_stats as get_nostr_feed_stats
  35 | 
  36 | # Setup logging
  37 | logging.basicConfig(
  38 |     level=logging.INFO,
  39 |     format="%(asctime)s [%(levelname)s] %(message)s",
  40 |     handlers=[
  41 |         logging.StreamHandler(sys.stdout),
  42 |         logging.FileHandler("logs/master_automation.log")
  43 |     ]
  44 | )
  45 | logger = logging.getLogger("MasterAutomation")
  46 | 
  47 | # Ensure directories
  48 | os.makedirs("logs", exist_ok=True)
  49 | 
  50 | class MasterAutomation:
  51 |     """
  52 |     Main automation orchestrator.
  53 |     """
  54 |     
  55 |     def __init__(self):
  56 |         self.stop_event = Event()
  57 |         
  58 |         # Intervals (seconds)
  59 |         self.article_interval = 15 * 60  # 15 min
  60 |         self.sentiment_interval = 5 * 60  # 5 min
  61 |         self.engage_interval = 30 * 60   # 30 min
  62 |         self.post_interval = 6 * 60 * 60  # 6 hours
  63 |         self.pulse_interval = 6 * 60 * 60  # 6 hours - Partner channel intelligence
  64 |         
  65 |         # Last run times
  66 |         self.last_article = None
  67 |         self.last_sentiment = None
  68 |         self.last_engage = None
  69 |         self.last_post = None
  70 |         self.last_pulse = None
  71 |         
  72 |         # Stats
  73 |         self.stats = {
  74 |             "articles_generated": 0,
  75 |             "articles_published": 0,
  76 |             "sentiment_checks": 0,
  77 |             "x_posts": 0,
  78 |             "x_engagements": 0,
  79 |             "pulse_runs": 0,
  80 |             "errors": 0,
  81 |             "started_at": datetime.utcnow().isoformat()
  82 |         }
  83 |     
  84 |     def should_run(self, last_time: datetime, interval: int) -> bool:
  85 |         """Check if task should run."""
  86 |         if last_time is None:
  87 |             return True
  88 |         return (datetime.utcnow() - last_time).total_seconds() >= interval
  89 |     
  90 |     def run_article_generation(self):
  91 |         """Generate a new article."""
  92 |         try:
  93 |             from services.article_automation import run_article_generation_cycle
  94 |             
  95 |             result = run_article_generation_cycle()
  96 |             
  97 |             self.stats["articles_generated"] += 1
  98 |             if result.get("published"):
  99 |                 self.stats["articles_published"] += 1
 100 |                 
 101 |                 # Post to X if enabled
 102 |                 if os.environ.get("AUTOPOST_X", "").lower() == "true":
 103 |                     self.post_to_x(result.get("article_id"))
 104 |             
 105 |             return result
 106 |             
 107 |         except Exception as e:
 108 |             logger.error(f"Article generation error: {e}")
 109 |             self.stats["errors"] += 1
 110 |             return {"success": False, "error": str(e)}
 111 |     
 112 |     def run_sentiment_check(self):
 113 |         """Check multi-platform sentiment."""
 114 |         try:
 115 |             from services.sentiment_aggregator import sentiment_aggregator
 116 |             
 117 |             sentiment = sentiment_aggregator.get_aggregated_sentiment()
 118 |             self.stats["sentiment_checks"] += 1
 119 |             
 120 |             logger.info(f"Sentiment: {sentiment['sentiment']} (score: {sentiment['score']})")
 121 |             return sentiment
 122 |             
 123 |         except Exception as e:
 124 |             logger.warning(f"Sentiment check error: {e}")
 125 |             self.stats["errors"] += 1
 126 |             return None
 127 |     
 128 |     def run_x_engagement(self):
 129 |         """Auto-engage on X."""
 130 |         if os.environ.get("ENABLE_X_ENGAGE", "").lower() != "true":
 131 |             return None
 132 |         
 133 |         try:
 134 |             from services.x_automation_service import x_automation_service
 135 |             
 136 |             result = x_automation_service.auto_engage(max_actions=5)
 137 |             self.stats["x_engagements"] += result.get("actions", 0)
 138 |             
 139 |             logger.info(f"X engagement: {result.get('actions', 0)} actions")
 140 |             return result
 141 |             
 142 |         except Exception as e:
 143 |             logger.warning(f"X engagement error: {e}")
 144 |             self.stats["errors"] += 1
 145 |             return None
 146 |     
 147 | 
 148 |     def run_pulse_intelligence(self):
 149 |         """Run partner channel intelligence pulse"""
 150 |         try:
 151 |             from services.pulse_intelligence import pulse_intelligence
 152 |             
 153 |             logger.info("Running Pulse Intelligence...")
 154 |             result = pulse_intelligence.run_daily_pulse()
 155 |             
 156 |             self.stats["pulse_runs"] += 1
 157 |             
 158 |             if result.get("status") == "success":
 159 |                 logger.info(f"Pulse complete: {result.get('videos_processed', 0)} videos processed")
 160 |                 
 161 |                 # Post top X hook if we have one
 162 |                 x_posts = result.get("x_posts", [])
 163 |                 if x_posts and os.environ.get("AUTOPOST_X", "").lower() == "true":
 164 |                     try:
 165 |                         from services.x_service import XService
 166 |                         
 167 |                         from datetime import datetime
 168 |                         
 169 |                         POSTED_FILE = "data/posted_urls.json"
 170 |                         DAILY_LIMIT = 2  # Max pulse posts per day
 171 |                         
 172 |                         # Load posted data
 173 |                         os.makedirs("data", exist_ok=True)
 174 |                         if os.path.exists(POSTED_FILE):
 175 |                             with open(POSTED_FILE, 'r') as f:
 176 |                                 posted_data = json.load(f)
 177 |                         else:
 178 |                             posted_data = {"urls": [], "daily_posts": {}, "last_cleanup": None}
 179 |                         
 180 |                         # Ensure daily_posts exists
 181 |                         if "daily_posts" not in posted_data:
 182 |                             posted_data["daily_posts"] = {}
 183 |                         
 184 |                         today = datetime.utcnow().strftime("%Y-%m-%d")
 185 |                         today_count = posted_data["daily_posts"].get(today, 0)
 186 |                         
 187 |                         # Check daily limit
 188 |                         if today_count >= DAILY_LIMIT:
 189 |                             logger.info(f"Daily X post limit reached ({today_count}/{DAILY_LIMIT}). Skipping.")
 190 |                         else:
 191 |                             x_service = XService()
 192 |                             posted = False
 193 |                             
 194 |                             for post in x_posts:
 195 |                                 video = post.get("video", {})
 196 |                                 video_url = video.get("url", "")
 197 |                                 video_id = video_url.split("v=")[-1].split("&")[0] if "v=" in video_url else video_url
 198 |                                 
 199 |                                 # Check ALL variations of the URL
 200 |                                 url_variants = [
 201 |                                     video_url,
 202 |                                     video_url.replace("https://www.", "https://"),
 203 |                                     video_url.replace("https://", "https://www."),
 204 |                                     f"https://www.youtube.com/watch?v={video_id}",
 205 |                                     f"https://youtube.com/watch?v={video_id}",
 206 |                                     video_id
 207 |                                 ]
 208 |                                 
 209 |                                 is_duplicate = any(u in posted_data["urls"] for u in url_variants if u)
 210 |                                 
 211 |                                 if is_duplicate:
 212 |                                     logger.info(f"DUPLICATE BLOCKED: {video_id}")
 213 |                                     continue
 214 |                                 
 215 |                                 # Post it
 216 |                                 hook = post["hook"].replace("[LINK]", video_url)
 217 |                                 # Use quality gate for pulse posts
 218 |                                 from services.human_voice_filter import humanize
 219 |                                 from services.post_quality_gate import post_quality_gate
 220 |                                 
 221 |                                 clean_hook = humanize(hook)
 222 |                                 
 223 |                                 # Verify link
 224 |                                 link_check = post_quality_gate.verify_link(video_url)
 225 |                                 if not link_check["valid"]:
 226 |                                     logger.warning(f"Skipping post - link invalid: {video_url}")
 227 |                                     continue
 228 |                                 
 229 |                                 x_service.post_tweet(clean_hook)
 230 |                                 
 231 |                                 # Save ALL variants to prevent future duplicates
 232 |                                 for u in url_variants:
 233 |                                     if u and u not in posted_data["urls"]:
 234 |                                         posted_data["urls"].append(u)
 235 |                                 
 236 |                                 # Update daily count
 237 |                                 posted_data["daily_posts"][today] = today_count + 1
 238 |                                 
 239 |                                 # Keep only last 1000 URLs
 240 |                                 if len(posted_data["urls"]) > 1000:
 241 |                                     posted_data["urls"] = posted_data["urls"][-1000:]
 242 |                                 
 243 |                                 with open(POSTED_FILE, 'w') as f:
 244 |                                     json.dump(posted_data, f, indent=2)
 245 |                                 
 246 |                                 logger.info(f"Posted pulse hook to X: {hook[:50]}...")
 247 |                                 posted = True
 248 |                                 break
 249 |                             
 250 |                             if not posted:
 251 |                                 logger.info("No new unique content to post")
 252 |                     except Exception as e:
 253 |                         logger.error(f"Failed to post pulse to X: {e}")
 254 |             
 255 |             return result
 256 |             
 257 |         except Exception as e:
 258 |             logger.error(f"Pulse intelligence error: {e}")
 259 |             self.stats["errors"] += 1
 260 |             return None
 261 | 
 262 | 
 263 | 
 264 |     def post_to_x(self, article_id: int = None):
 265 |         """Post article to X."""
 266 |         if os.environ.get("AUTOPOST_X", "").lower() != "true":
 267 |             return None
 268 |         
 269 |         try:
 270 |             from app import app
 271 |             from models import Article
 272 |             from services.x_automation_service import x_automation_service
 273 |             
 274 |             with app.app_context():
 275 |                 if article_id:
 276 |                     article = Article.query.get(article_id)
 277 |                 else:
 278 |                     article = Article.query.filter_by(published=True).order_by(
 279 |                         Article.created_at.desc()
 280 |                     ).first()
 281 |                 
 282 |                 if not article:
 283 |                     return None
 284 |                 
 285 |                 base_url = os.environ.get("SITE_URL", "https://protocolpulse.io")
 286 |                 url = f"{base_url}/articles/{article.id}"  # Note: /articles/ not /article/
 287 |                 
 288 |                 # Use quality gate for all posts
 289 |                 from services.post_quality_gate import post_quality_gate
 290 |                 
 291 |                 gate_result = post_quality_gate.process_article_post(
 292 |                     article_id=article.id,
 293 |                     article_title=article.title,
 294 |                     article_summary=article.summary or ""
 295 |                 )
 296 |                 
 297 |                 if not gate_result["approved"]:
 298 |                     logger.warning(f"Post rejected by quality gate: {gate_result.get('rejection_reason')}")
 299 |                     return {"rejected": True, "reason": gate_result.get("rejection_reason")}
 300 |                 
 301 |                 # Post the quality-approved tweet
 302 |                 result = x_automation_service.post_tweet(gate_result["tweet_text"])
 303 |                 
 304 |                 if result.get("success"):
 305 |                     self.stats["x_posts"] += 1
 306 |                     logger.info(f"Posted to X: {article.title[:40]}...")
 307 |                 
 308 |                 return result
 309 |                 
 310 |         except Exception as e:
 311 |             logger.warning(f"X post error: {e}")
 312 |             self.stats["errors"] += 1
 313 |             return None
 314 |     
 315 |     def log_stats(self):
 316 |         """Log current statistics."""
 317 |         logger.info(
 318 |             f"STATS | Articles: {self.stats['articles_generated']} "
 319 |             f"(published: {self.stats['articles_published']}) | "
 320 |             f"Sentiment: {self.stats['sentiment_checks']} | "
 321 |             f"X: {self.stats['x_posts']} posts, {self.stats['x_engagements']} engagements | "
 322 |             f"Errors: {self.stats['errors']}"
 323 |         )
 324 |     
 325 |     def run(self):
 326 |         """
 327 |         Main loop.
 328 |         """
 329 |         logger.info("=" * 60)
 330 |         logger.info("PROTOCOL PULSE - MASTER AUTOMATION STARTED")
 331 |         logger.info("=" * 60)
 332 |         
 333 |         # Check required env vars
 334 |         if os.environ.get("ENABLE_ARTICLE_AUTOMATION_15M", "").lower() != "true":
 335 |             logger.warning("ENABLE_ARTICLE_AUTOMATION_15M not set - articles won't generate")
 336 |         
 337 |         if os.environ.get("ENABLE_AUTO_PUBLISH", "").lower() != "true":
 338 |             logger.warning("ENABLE_AUTO_PUBLISH not set - articles will be drafts only")
 339 |         
 340 |         logger.info(f"Article interval: {self.article_interval // 60} min")
 341 |         logger.info(f"Sentiment interval: {self.sentiment_interval // 60} min")
 342 |         logger.info(f"X engage enabled: {os.environ.get('ENABLE_X_ENGAGE', 'false')}")
 343 |         logger.info(f"X autopost enabled: {os.environ.get('AUTOPOST_X', 'false')}")
 344 |         logger.info("=" * 60)
 345 |         
 346 |         cycle = 0
 347 |         while not self.stop_event.is_set():
 348 |             cycle += 1
 349 |             now = datetime.utcnow()
 350 |             
 351 |             try:
 352 |                 # Article generation
 353 |                 if self.should_run(self.last_article, self.article_interval):
 354 |                     if os.environ.get("ENABLE_ARTICLE_AUTOMATION_15M", "").lower() == "true":
 355 |                         logger.info(f"[Cycle {cycle}] Running article generation...")
 356 |                         self.run_article_generation()
 357 |                         self.last_article = now
 358 |                 
 359 |                 # Sentiment check
 360 |                 if self.should_run(self.last_sentiment, self.sentiment_interval):
 361 |                     self.run_sentiment_check()
 362 |                     self.last_sentiment = now
 363 |                 
 364 |                 # X engagement
 365 |                 if self.should_run(self.last_engage, self.engage_interval):
 366 |                     self.run_x_engagement()
 367 |                     self.last_engage = now
 368 |                 
 369 |                 # Pulse Intelligence (every 6 hours)
 370 |                 if self.should_run(self.last_pulse, self.pulse_interval):
 371 |                     logger.info(f"[Cycle {cycle}] Running Pulse Intelligence...")
 372 |                     self.run_pulse_intelligence()
 373 |                     self.last_pulse = now
 374 |                 
 375 |                 # Log stats every 10 cycles
 376 |                 if cycle % 10 == 0:
 377 |                     self.log_stats()
 378 |                     
 379 |             except Exception as e:
 380 |                 logger.error(f"Cycle error: {e}")
 381 |                 traceback.print_exc()
 382 |                 self.stats["errors"] += 1
 383 |             
 384 |             # Sleep 1 minute between checks
 385 |             # --- Comment Radar (every 3 hours, self-timed) ---
 386 |             try:
 387 |                 run_radar_cycle_safe()
 388 |             except Exception as e:
 389 |                 logger.error(f'Radar cycle error: {e}')
 390 | 
 391 |             time.sleep(60)
 392 |         
 393 |         logger.info("Master automation stopped")
 394 |         self.log_stats()
 395 |     
 396 |     def stop(self):
 397 |         """Stop the automation."""
 398 |         self.stop_event.set()
 399 | 
 400 | 
 401 | def main():
 402 |     # Start Nostr relay feed for free Bitcoin intelligence
 403 |     start_nostr_worker()
 404 |     
 405 |     automation = MasterAutomation()
 406 |     
 407 |     try:
 408 |         automation.run()
 409 |     except KeyboardInterrupt:
 410 |         logger.info("Interrupted by user")
 411 |         automation.stop()
 412 | 
 413 | 
 414 | if __name__ == "__main__":
 415 |     main()
 416 | 
 417 |     def run_newsletter(self):
 418 |         """Send daily newsletter at 9am ET (14:00 UTC)"""
 419 |         current_hour = datetime.utcnow().hour
 420 |         
 421 |         # Only run at 14:00 UTC (9am ET)
 422 |         if current_hour != 14:
 423 |             return None
 424 |         
 425 |         try:
 426 |             from services.newsletter_engine import newsletter_engine
 427 |             
 428 |             result = newsletter_engine.run_daily_newsletter()
 429 |             
 430 |             if result.get("success"):
 431 |                 logger.info(f"Newsletter sent to {result.get('sent', 0)} subscribers")
 432 |                 self.stats["newsletters_sent"] = self.stats.get("newsletters_sent", 0) + 1
 433 |             
 434 |             return result
 435 |             
 436 |         except Exception as e:
 437 |             logger.error(f"Newsletter error: {e}")
 438 |             return None
 439 | 
```

### File: services/x_automation_service.py (296 lines)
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
  29 |     generate_original_tweet_content = lambda: None
  30 |     get_daily_spotlight = lambda: None
  31 | 
  32 | _TWEETS_ENABLED = os.environ.get("ENABLE_TWEETS", "false").lower() == "true"
  33 | 
  34 | class XAutomationService:
  35 |     """
  36 |     Full X/Twitter automation for Protocol Pulse.
  37 |     """
  38 |     
  39 |     def __init__(self):
  40 |         self.api_key = os.environ.get("TWITTER_API_KEY", "")
  41 |         self.api_secret = os.environ.get("TWITTER_API_SECRET", "")
  42 |         self.access_token = os.environ.get("TWITTER_ACCESS_TOKEN", "")
  43 |         self.access_secret = os.environ.get("TWITTER_ACCESS_TOKEN_SECRET", "")
  44 |         self.bearer_token = os.environ.get("TWITTER_BEARER_TOKEN", "")
  45 |         self.client = None
  46 |         self.client_v2 = None
  47 |         self.configured = False
  48 |         self._init_clients()
  49 |     
  50 |     def _init_clients(self):
  51 |         """Initialize Twitter API clients - DISABLED."""
  52 |         try:
  53 |             if self.api_key and self.api_secret and self.access_token and self.access_secret:
  54 |                 import tweepy
  55 |                 auth = tweepy.OAuth1UserHandler(self.api_key, self.api_secret, self.access_token, self.access_secret)
  56 |                 self.client = tweepy.API(auth)
  57 |                 self.client_v2 = tweepy.Client(
  58 |                     bearer_token=self.bearer_token,
  59 |                     consumer_key=self.api_key,
  60 |                     consumer_secret=self.api_secret,
  61 |                     access_token=self.access_token,
  62 |                     access_token_secret=self.access_secret,
  63 |                     wait_on_rate_limit=False
  64 |                 )
  65 |                 self.configured = True
  66 |                 logger.info("XAutomationService clients initialized")
  67 |             else:
  68 |                 logger.warning("X API keys not fully configured")
  69 |         except Exception as e:
  70 |             logger.error(f"X API init failed: {e}")
  71 | 
  72 |     def post_article(self, title: str, url: str, hashtags: List[str] = None) -> Dict:
  73 |         """
  74 |         Post an article to X with optimized formatting.
  75 |         """
  76 |         if not self.client_v2:
  77 |             return {"success": False, "error": "X API not configured"}
  78 |         
  79 |         # Generate engaging hook
  80 |         # No hooks - the tweet itself should be the hook
  81 |         hook = ""
  82 |         
  83 |         # Build tweet (280 char limit, URL = ~23 chars)
  84 |         available = 280 - len(hook) - 25 - 2  # hook + URL + spaces
  85 |         
  86 |         tags = ""  # NO HASHTAGS — X algorithms penalize them
  87 |         
  88 |         if len(title) > available:
  89 |             title = title[:available-3] + "..."
  90 |         
  91 |         tweet = f"{hook} {title}\n\n{tags}\n{url}"
  92 |         
  93 |         try:
  94 |             if not _TWEETS_ENABLED:
  95 |                 logger.info(f'[TWEETS DISABLED] Would have posted: {tweet[:80]}')
  96 |                 return {'success': False, 'reason': 'tweets disabled'}
  97 |             response = self.client_v2.create_tweet(text=tweet)
  98 |             tweet_id = response.data["id"]
  99 |             
 100 |             logger.info(f"Posted to X: {tweet_id}")
 101 |             return {
 102 |                 "success": True,
 103 |                 "tweet_id": str(tweet_id),
 104 |                 "text": tweet
 105 |             }
 106 |             
 107 |         except Exception as e:
 108 |             logger.error(f"X post failed: {e}")
 109 |             return {"success": False, "error": str(e)}
 110 |     
 111 |     def auto_engage(self, max_actions: int = 5) -> Dict:
 112 |         """
 113 |         Automatically engage with relevant Bitcoin content.
 114 |         Likes high-quality posts from Bitcoin educators.
 115 |         """
 116 |         if not self.client_v2:
 117 |             return {"success": False, "error": "X API not configured", "actions": 0}
 118 |         
 119 |         actions = []
 120 |         
 121 |         # Target queries for quality Bitcoin content
 122 |         queries = [
 123 |             "Bitcoin analysis -is:retweet min_faves:100 lang:en",
 124 |             "BTC alpha -is:retweet min_faves:50 lang:en",
 125 |             "#Bitcoin education -is:retweet min_faves:20 lang:en",
 126 |         ]
 127 |         
 128 |         try:
 129 |             for query in queries:
 130 |                 if len(actions) >= max_actions:
 131 |                     break
 132 |                 
 133 |                 try:
 134 |                     tweets = self.client_v2.search_recent_tweets(
 135 |                         query=query,
 136 |                         max_results=10,
 137 |                         tweet_fields=["public_metrics", "author_id"]
 138 |                     )
 139 |                     
 140 |                     if not tweets.data:
 141 |                         continue
 142 |                     
 143 |                     for tweet in tweets.data[:2]:
 144 |                         if len(actions) >= max_actions:
 145 |                             break
 146 |                         
 147 |                         try:
 148 |                             self.client_v2.like(tweet.id)
 149 |                             actions.append({
 150 |                                 "type": "like",
 151 |                                 "tweet_id": str(tweet.id),
 152 |                                 "preview": tweet.text[:50]
 153 |                             })
 154 |                             logger.debug(f"Liked tweet {tweet.id}")
 155 |                         except Exception as e:
 156 |                             logger.debug(f"Like failed: {e}")
 157 |                             
 158 |                 except Exception as e:
 159 |                     logger.debug(f"Query failed: {e}")
 160 |             
 161 |             return {
 162 |                 "success": True,
 163 |                 "actions": len(actions),
 164 |                 "details": actions
 165 |             }
 166 |             
 167 |         except Exception as e:
 168 |             logger.error(f"Auto-engage error: {e}")
 169 |             return {"success": False, "error": str(e), "actions": 0}
 170 |     
 171 |     def get_bitcoin_mentions(self, count: int = 20) -> List[Dict]:
 172 |         """Get recent Bitcoin mentions for sentiment analysis."""
 173 |         if not self.client_v2:
 174 |             return []
 175 |         
 176 |         try:
 177 |             tweets = self.client_v2.search_recent_tweets(
 178 |                 query="Bitcoin -is:retweet lang:en",
 179 |                 max_results=count,
 180 |                 tweet_fields=["public_metrics", "created_at"]
 181 |             )
 182 |             
 183 |             if not tweets.data:
 184 |                 return []
 185 |             
 186 |             return [
 187 |                 {
 188 |                     "id": str(t.id),
 189 |                     "text": t.text,
 190 |                     "likes": t.public_metrics.get("like_count", 0),
 191 |                     "retweets": t.public_metrics.get("retweet_count", 0),
 192 |                     "created_at": t.created_at.isoformat() if t.created_at else None
 193 |                 }
 194 |                 for t in tweets.data
 195 |             ]
 196 |             
 197 |         except Exception as e:
 198 |             logger.error(f"Get mentions error: {e}")
 199 |             return []
 200 |     
 201 |     def get_account_metrics(self) -> Dict:
 202 |         """Get our account's performance metrics."""
 203 |         if not self.client_v2:
 204 |             return {}
 205 |         
 206 |         try:
 207 |             me = self.client_v2.get_me(user_fields=["public_metrics"])
 208 |             if not me.data:
 209 |                 return {}
 210 |             
 211 |             metrics = me.data.public_metrics or {}
 212 |             return {
 213 |                 "followers": metrics.get("followers_count", 0),
 214 |                 "following": metrics.get("following_count", 0),
 215 |                 "tweets": metrics.get("tweet_count", 0),
 216 |                 "listed": metrics.get("listed_count", 0)
 217 |             }
 218 |             
 219 |         except Exception as e:
 220 |             logger.error(f"Get metrics error: {e}")
 221 |             return {}
 222 | 
 223 | 
 224 | # Singleton
 225 |     def post_tweet(self, text: str, image_path: str = None) -> dict:
 226 |         """Post a tweet. Wrapper for compatibility."""
 227 |         try:
 228 |             if not self.client:
 229 |                 return {"success": False, "error": "X client not initialized"}
 230 |             
 231 |             if image_path and self.api:
 232 |                 media = self.api.media_upload(image_path)
 233 |                 response = self.client.create_tweet(text=text, media_ids=[media.media_id])
 234 |             else:
 235 |                 response = self.client.create_tweet(text=text)
 236 |             
 237 |             if response and response.data:
 238 |                 return {
 239 |                     "success": True,
 240 |                     "tweet_id": response.data.get("id"),
 241 |                     "text": text
 242 |                 }
 243 |             return {"success": False, "error": "No response from X API"}
 244 |         except Exception as e:
 245 |             return {"success": False, "error": str(e)}
 246 | 
 247 | 
 248 | x_automation_service = XAutomationService()
 249 | 
 250 | 
 251 | # ============================================
 252 | # UNIFIED POSTING WITH QUALITY GATE
 253 | # ============================================
 254 | 
 255 | 
 256 | def post_with_quality_gate(text: str, url: str = None) -> dict:
 257 |     """
 258 |     Universal posting function with full quality pipeline.
 259 |     Use this for ALL automated posts.
 260 |     """
 261 |     from services.human_voice_filter import humanize
 262 |     from services.post_quality_gate import post_quality_gate
 263 |     
 264 |     # 1. Apply human voice filter
 265 |     clean_text = humanize(text)
 266 |     
 267 |     # 2. If URL provided, verify it works
 268 |     if url:
 269 |         link_check = post_quality_gate.verify_link(url)
 270 |         if not link_check["valid"]:
 271 |             return {"error": f"Link failed: {link_check.get('error')}", "posted": False}
 272 |         
 273 |         # Add URL to text if not already there
 274 |         if url not in clean_text:
 275 |             clean_text = f"{clean_text}\n\n{url}"
 276 |     
 277 |     # 3. Verify quality
 278 |     quality = post_quality_gate.verify_tweet_quality(clean_text.replace(url, '').strip() if url else clean_text)
 279 |     
 280 |     if not quality.get("approved", True):
 281 |         return {"error": f"Quality rejected: {quality.get('reason')}", "posted": False}
 282 |     
 283 |     # 4. Post it
 284 |     try:
 285 |         response = x_automation_service.client_v2.create_tweet(text=clean_text[:280])
 286 |         tweet_id = response.data["id"]
 287 |         
 288 |         logging.info(f"Posted with quality gate: {tweet_id}")
 289 |         return {"success": True, "tweet_id": tweet_id, "text": clean_text, "posted": True}
 290 |         
 291 |     except Exception as e:
 292 |         logging.error(f"Post failed: {e}")
 293 |         return {"error": str(e), "posted": False}
 294 | 
 295 | 
 296 | 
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



---

## CYCLE 2 INSTRUCTIONS

You've now seen what the other models said. This is your final review.

1. WHAT DID THEY CATCH THAT YOU MISSED?
   Review their findings. Be honest about what you overlooked.

2. WHERE DO YOU AGREE OR DISAGREE?
   For each of their key findings: agree / disagree / partially agree + why.

3. NEW FINDINGS FROM THIS REVIEW
   Anything the combined analysis revealed that nobody caught in Cycle 1?

4. REVISED SCORES
   Update your scores from Cycle 1. Did anything change your assessment?
   | Subsystem | Cycle 1 | Cycle 2 | Why changed |

5. FINAL PRIORITY LIST
   Your definitive list of what must change before this ships.
   P0 CRITICAL | P1 HIGH | P2 MEDIUM — cite file and line numbers.

6. THE SINGLE HIGHEST-LEVERAGE CHANGE
   After seeing everything — one sentence. What matters most?

7. PRODUCTION READY?
   Yes / No / Yes with conditions. State your conditions precisely.
