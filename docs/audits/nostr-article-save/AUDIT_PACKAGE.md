# PROTOCOL PULSE — CODE AUDIT PACKAGE
# Feature: nostr-article-save
# Branch: combo-letterbox-quoteonly-v2
# Generated: 2026-12-14 12:27 UTC
# Purpose: Pre-merge quality gate. 3 independent AI models will review this.
# You are one of: Gemini 2.5 Pro / GPT-4o / Grok-3
# Other top AI models will also review this same code. Put your best work forward.

---

## WHAT THIS FEATURE DOES
The daemon's article cycle saves Nostr OG articles through sqlite3 instead of the website app, and drafts nothing else. Everything a reviewer needs is in the section below.

---

## GOVERNING LAWS (this code MUST comply with every law below — flag any violation)
## THE LAWS

### CONTEXT
Protocol Pulse runs a long-lived daemon, master_automation.py, started by hand from the repo root (cwd /home/ultron/protocol_pulse). About every 15 minutes it calls `run_article_generation_cycle()` (master_automation.py:110). Inside the daemon, `services` is the repo-root package. The website is a separate process: Waitress, cwd core/. It imports the same file through core/services/article_automation.py, a symlink to the repo-root file. In the website, `services` is core/services.

No article save has ever succeeded in the daemon: "Article saved: id=" appears 0 times in its log. The old save did `from app import app, db`, which loads the website app. That import fails at core/routes.py:29 with "View function mapping is overwriting an existing endpoint function: api.decorator". The cause: core/routes_api.py:32 imports `lsat_required` from `services.lsat_service`. In the daemon, that name resolves to an untracked repo-root stub, a decorator factory, which routes_api.py applies bare at lines 1811 and 4149.

Repairing the stub is not an option. If the website app finished loading in the daemon, it would start Sentinel (core/app.py:358) and a second APScheduler (core/app.py:445-497). That scheduler sends the newsletter daily at 12:00 UTC and onboarding emails at 14:00 UTC, so subscribers would get them twice.

The owner's decision (2026-12-14, "A"): the daemon writes Nostr OG articles straight to the articles table, without loading the website. RSS stays with the website's own cycle.

### THE CHANGE

**services/article_store.py (new, 138 lines)**
- sqlite3 reads and writes of the `articles` table. It never imports the website app.
- `db_path()` (line 31): DATABASE_URL, else core/app.py:54's default. It refuses a non-SQLite URL without echoing it.
- `_connect()` (line 42): `mode=rw`, so a missing file raises instead of being created. busy timeout 30 s, autocommit.
- `titles_since(hours, limit)` (53), `latest_titles(count)` (64) and `used_source_urls(days)` (71).
- `slug_base` (80) and `_unique_slug` (89) give the website's slug: core/services/content_engine.py:12-32 `_ensure_slug`. That is the same regex, the same cut at 80, `-2`, `-3`… for uniqueness, and `article-{id}` as the fallback.
- `save_article(...)` (98): one BEGIN IMMEDIATE transaction holding the duplicate source_url check, the INSERT and the slug UPDATE. It rolls back on any error.
- Values are written as SQLAlchemy 2.0 writes them to SQLite: DateTime as 'YYYY-MM-DD HH:MM:SS.ffffff' text, Boolean as 1/0.
- Defaults are those of the website's Article model (core/models.py:107-148): featured 0, premium_tier NULL, image_status 'ok', read_count 0, importance_score 50.

**services/article_automation.py**
- `_is_topic_oversaturated(..., store=None)` (165) and `_check_headline_diversity(..., store=None)` (211): with a store, they read the titles through it. With None, the old ORM query runs unchanged.
- `RealNewsArticleGenerator.__init__(store=None)` (274): with a store, the used URLs come from `store.used_source_urls(days=7)` (285). That line has no except, so a failed read stops the cycle before any paid call. With None, `_load_used_urls()` runs as before.
- `select_best_source(nostr_only=False)` (451): with nostr_only, it returns the top Nostr OG source or None (467), never an RSS or Reddit source.
- `generate_article_from_source` passes `store=self.store` to the diversity check (526).
- `run_article_generation_cycle()` (783):
  - imports `services.article_store` inside the function (805): the website never runs this cycle, and the module does not resolve from core/.
  - builds the generator with the store and selects with nostr_only=True (809).
  - passes the store to the diversity gate (880) and to the 48h topic cooldown.
  - The cooldown now runs BEFORE the paid header image (898, then 903). Before, the image was paid for first.
  - It saves through `article_store.save_article` (923). A refused duplicate returns `{'skipped': True, 'reason': 'source_url_already_saved'}` (933).
  - passes the store to the early V5 dedup (818) and to the post-gen dedup (888).
  - The Grok review (837), publish rule (857) and title gates are unchanged.

**services/story_dedup.py** (changed in the second pass; see FIRST ROUND)
- Every function that reads titles takes `store=None` and hands it down: `_get_recent_headlines` (40), `is_same_story_gpt` (80, alias `is_semantic_duplicate`), `enforce_category_rotation` (134), `count_similar_titles` (162), `is_topic_oversaturated_v2` (180).
- With a store, `_get_recent_headlines` returns `store.titles_since(hours, limit=limit)` (48-49) and `enforce_category_rotation` reads `store.latest_titles(lookback)` (137-138).
- With None, `_get_recent_headlines` runs its original lines unchanged (50-60). `enforce_category_rotation` runs its original query (141) and counts the same titles in the same order (142, 146); a NULL title raises in `_detect_category` and reaches the unchanged except, as before. The module imports nothing new.
- The except blocks are unchanged: a failed read is logged and the check passes, as before.
- This module's only users are in article_automation.py: the import at line 20, and run_article_generation_cycle's calls at 818 and 887-888, which now pass the store.

**tests/test_article_store.py (new, 23 tests)**
- It uses a temporary database built from the live articles schema. The live file is opened immutable, read-only.
- Sockets are refused with a BaseException, and the cycle tests set sys.modules 'app' and 'models' to None.
- The tests show:
  - the store's row equals the row the old ORM save writes through the real core/models.py, except id, clock values and slug;
  - the website's model reads the row like its own;
  - the slug rule gives the newest 200 live rows their stored slugs;
  - unique slugs and the id fallback;
  - reading windows and order;
  - the duplicate refusal;
  - a failed save leaves nothing and no lock;
  - a save waits for a write in progress, then sees it;
  - a missing database is not created;
  - the cycle saves and publishes without the website app;
  - a rejected draft is saved unpublished;
  - a used signal, no signal, or an unreadable table costs no paid call;
  - the same-story check, the keyword count, category rotation, headline diversity and topic cooldown read the saved titles;
  - the cooldown comes before the image;
  - the website's select_best_source still falls back to RSS;
  - with no store, each read helper (story_dedup's headlines and category rotation, the keyword count, the topic cooldown, headline diversity, the used URLs) runs the website's ORM code through the real core/models.py in an app context, and gives the same answer as the store on the same rows.
- A mutation run killed 36 of 36 mutants. The control passed, and the files were restored byte-identical.

### FACTS (verified 2026-12-14)
- Other callers of run_article_generation_cycle:
  - `generate_article_with_review` (article_automation.py:964), a wrapper nothing calls.
  - COMPLETE_IMPLEMENTATION.py:1910, a February 2026 code dump (also in docs/archive). Nothing imports it and no process runs it.
- The other callers of the changed functions all pass no store, so they take the unchanged ORM path:
  - the website's RSS cycle, core/services/automation.py:110-128: RealNewsArticleGenerator(), select_best_source(), generate_article_from_source;
  - services/content_engine.py:395: _is_topic_oversaturated;
  - services/video_engine/intel_feed_consumer.py:141-162: both helpers.
- core/models.py has no slug hook; the website's own cycle calls `_ensure_slug`. So the old ORM save, had it run, would have stored slug NULL.
- The newest 400 live rows all have slug == slug_base(title, id).
- Measured with SQLAlchemy 2.0.47: DateTime is stored as '2026-12-14 01:02:03.456789' text, and Boolean as integer 1/0.
- The live database is in WAL mode. The website process holds it open, and the daemon runs as the same user.
- None of these imports app or models: services/ai_service.py, grok_review_service.py, image_service.py, nostr_radar_bridge.py, nostr_signal_service.py, article_store.py.
- story_dedup.py imports them only inside its store=None branches (lines 50-51 and 140), which the daemon's cycle never takes: it passes the store at 818 and 888.
- article_automation.py still imports app or models in only five places, none on the daemon path:
  - lines 174-175 and 220-221: the store=None branches;
  - line 293: `_load_used_urls`;
  - lines 974-975 and 1012-1013: is_duplicate_title (971) and generate_affiliate_article (999), which the cycle does not call.
- Header images: image_service.py:57 writes the cwd-relative static/images/headers and returns "/static/images/headers/<file>".
  - The daemon's cwd is the repo root.
  - The website serves the repo-root static/ (core/app.py:43). A GET of the newest header there returned 200 image/jpeg.
  - The order is Grok, then Pexels, then DALL-E, then a branded fallback (image_service.py:167). The guard is services/articles/image_guard.py, which is tracked.
- The publish rule is unchanged: Grok decision APPROVE, or score >= 70 (60 for five trusted RSS outlets).
- The site-wide switch ENABLE_AUTO_PUBLISH / DISABLE_AUTO_PUBLISH is on today. The daemon's save never consulted it, before or after this change.
- The owner ordered no auto-posting to X on 2026-11-16.
  - master_automation.py:117 posts only when `_x_autopost_allowed()` (line 52) is true. That needs AUTOPOST_X and ENABLE_TWEETS both "true", and ENABLE_TWEETS is not set.
  - post_to_x (line 279) checks the gate again at 281, then imports the website app at 285. It is unchanged.

### LAW 1 — The daemon's article path never loads the website app
Nothing that run_article_generation_cycle runs in the daemon may import `app` or `models`. That includes the generator, the gates, story_dedup, the image step and the save. Loading the website app there either fails (api.decorator) or starts a second scheduler that emails subscribers twice.

### LAW 2 — A saved row is the website's own row
The row must carry the same values the old ORM save would have stored, in the same storage formats, with the Article model's defaults. The slug must be the one `_ensure_slug` gives, unique across all articles. The website must list, filter by time and render the row exactly like rows it wrote itself.

### LAW 3 — The website's behaviour does not change
Every website caller of a changed function (listed under FACTS) must run exactly what it ran before:
- the ORM queries;
- `_load_used_urls`;
- the RSS and Reddit fallback;
- the same log lines.
Nothing new may be imported when the website loads article_automation or story_dedup.

### LAW 4 — The daemon drafts only a fresh Nostr OG source, and pays for nothing without one
- The cycle drafts only the top Nostr OG signal whose URL is not among the last 7 days' source URLs. It never drafts an RSS or Reddit source.
- No signal, a used signal or an unreadable table must end the cycle before the first paid call: draft, review, dedup GPT or image.
- A second row for the same source_url is never written.

### LAW 5 — The gates read the real table, in an order that does not waste money
- The early V5 dedup, headline diversity (prompt constraint and rewrite), post-gen same-story check, category rotation and 48h topic cooldown read the articles table through the store.
- A failed read still logs and lets the article through, as these gates always did. The used-URL read is the exception: it stops the cycle.
- The topic cooldown runs before the paid header image.

### LAW 6 — Writes are atomic and safe
- One BEGIN IMMEDIATE transaction covers the duplicate check, the insert and the slug. A failure leaves no row and no lock.
- A busy database is waited for: 30 s.
- A wrong path never creates an empty database.
- No error message echoes a database URL, and no code prints an environment value or a key.

### LAW 7 — The owner's standing orders hold
- No auto-posting to X: the change must not reach any X post.
- Publishing follows the unchanged Grok rule.
- No new paid call type is added. The dedup GPT calls existed before and only failed to run in the daemon.

### KNOWN AND NOT CHANGED (report only if a changed line makes it worse)
- The daemon's publish ignores ENABLE_AUTO_PUBLISH/DISABLE_AUTO_PUBLISH, as the old save did. The switch is on today, and services/content_generator.py (which holds it) imports the website app.
- post_to_x still imports the website app, so it would fail if X auto-posting were ever allowed. The owner's order keeps it off.
- Grok reviews (grok_review_service.py:38) and Grok images go straight to api.x.ai, outside the xai_gateway's daily cap. This predates the change and is reported to the owner separately.
- story_dedup now reads only through the store. A future caller in the website process would log "Failed to fetch recent headlines" and pass, as the daemon did before. Today there is no such caller.
- `_is_topic_oversaturated` logs to logger "article_automation"; the module logger is "services.article_automation". Both predate this change.

### FIRST ROUND (cross_llm_audit GPT-4o + Grok, two cycles; Heimdall panel qwen3.8-27b, gemma-4-31b, gpt-oss-20b)
- GPT-4o and Grok: LAW 1 to LAW 7 COMPLIANT in both cycles. No law finding.
  - Grok's P0 "hardcoded DEFAULT_DATABASE_URL" was refuted: the value is core/app.py:54's own default, and must match it.
  - The duplicate affiliate functions and the unreachable code after main() are older than this change (KNOWN AND NOT CHANGED).
- Heimdall panel, first cycle: gpt-oss PASS; qwen gave no verdict; gemma FAIL with two findings, rejected in the second cycle (qwen and gemma DISAGREE, gpt-oss no vote).
  - gemma F1/F2: story_dedup's `_get_recent_headlines` and `enforce_category_rotation` read ONLY through services.article_store. A website caller would get no headlines (the import fails from core/), so its dedup and category rotation would pass everything without a word.
  - No website code calls them today, so nothing broke. It was still a change of the module's behaviour for any caller without a store, which LAW 3 forbids.
- Second pass, made for F1/F2: story_dedup now takes `store` like the two article_automation helpers. With None it runs its original ORM code. The daemon's cycle passes the store at 818 and 888. See THE CHANGE.
- What to check in this round: the story_dedup diff against its original, and the two call sites.

### HOW TO ANSWER
- Section 2 (law compliance) is the gate. Give COMPLIANT / VIOLATION / PARTIAL for LAW 1 to LAW 7, each with file:line. Use the line numbers of the FULL files, not of CHANGE.diff.
- Mark P0 only for what breaks production or violates a law. Mark P1 for what will misbehave in a case you can name.
- Before calling anything "not valid Python", "undefined" or "never called", check the full file: every file compiles, and every name above was found with grep.
- Section 4 (frontend) does not apply, since no UI changed: write N/A.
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

### File: docs/audits/nostr-article-save/CHANGE.diff (1153 lines)
```
   1 | diff --git a/services/article_automation.py b/services/article_automation.py
   2 | index df1cd824f..1264a1fe1 100644
   3 | --- a/services/article_automation.py
   4 | +++ b/services/article_automation.py
   5 | @@ -162,27 +162,35 @@ def _detect_topic(title):
   6 |              scores[topic] = score
   7 |      return max(scores, key=scores.get) if scores else "general"
   8 |  
   9 | -def _is_topic_oversaturated(title, max_same=1, hours=24):
  10 | -    """Check if topic was covered in the last `hours`. Returns True to skip."""
  11 | +def _is_topic_oversaturated(title, max_same=1, hours=24, store=None):
  12 | +    """Check if topic was covered in the last `hours`. Returns True to skip.
  13 | +
  14 | +    store: services.article_store, to read the titles without the website app (the daemon); None reads
  15 | +    them through the website's models, which needs the website's app context.
  16 | +    """
  17 |      try:
  18 | -        import models
  19 | -        from app import db
  20 | -        from datetime import datetime, timedelta
  21 |          import logging
  22 | -
  23 | -        cutoff = datetime.utcnow() - timedelta(hours=hours)
  24 | -        recent = (
  25 | -            models.Article.query
  26 | -            .filter(models.Article.created_at >= cutoff)
  27 | -            .order_by(models.Article.created_at.desc())
  28 | -            .all()
  29 | -        )
  30 | +        if store is None:
  31 | +            import models
  32 | +            from app import db
  33 | +            from datetime import datetime, timedelta
  34 | +
  35 | +            cutoff = datetime.utcnow() - timedelta(hours=hours)
  36 | +            recent = (
  37 | +                models.Article.query
  38 | +                .filter(models.Article.created_at >= cutoff)
  39 | +                .order_by(models.Article.created_at.desc())
  40 | +                .all()
  41 | +            )
  42 | +            titles = [a.title for a in recent]
  43 | +        else:
  44 | +            titles = store.titles_since(hours)
  45 |  
  46 |          new_topic = _detect_topic(title)
  47 |          if new_topic == "general":
  48 |              return False
  49 |  
  50 | -        count = sum(1 for a in recent if _detect_topic(a.title) == new_topic)
  51 | +        count = sum(1 for t in titles if _detect_topic(t) == new_topic)
  52 |          if count >= max_same:
  53 |              logging.getLogger("article_automation").info(
  54 |                  f"TOPIC DIVERSITY: Skipping '{title[:80]}' -- topic '{new_topic}' "
  55 | @@ -200,32 +208,39 @@ def _is_topic_oversaturated(title, max_same=1, hours=24):
  56 |  # ============================================================
  57 |  # HEADLINE DIVERSITY — no more than 30% starting with "Bitcoin"
  58 |  # ============================================================
  59 | -def _check_headline_diversity(hours=72):
  60 | +def _check_headline_diversity(hours=72, store=None):
  61 |      """Check if recent headlines are too 'Bitcoin'-heavy.
  62 |      Returns dict with ratio info and whether a new 'Bitcoin'-starting headline is allowed.
  63 | +
  64 | +    store: services.article_store, to read the titles without the website app (the daemon); None reads
  65 | +    them through the website's models, which needs the website's app context.
  66 |      """
  67 |      try:
  68 | -        import models
  69 | -        from app import db
  70 | -        cutoff = datetime.utcnow() - timedelta(hours=hours)
  71 | -        recent = (
  72 | -            models.Article.query
  73 | -            .filter(models.Article.created_at >= cutoff)
  74 | -            .order_by(models.Article.created_at.desc())
  75 | -            .all()
  76 | -        )
  77 | -        if len(recent) < 3:
  78 | -            return {"allowed": True, "ratio": 0, "total": len(recent), "bitcoin_starts": 0}
  79 | +        if store is None:
  80 | +            import models
  81 | +            from app import db
  82 | +            cutoff = datetime.utcnow() - timedelta(hours=hours)
  83 | +            recent = (
  84 | +                models.Article.query
  85 | +                .filter(models.Article.created_at >= cutoff)
  86 | +                .order_by(models.Article.created_at.desc())
  87 | +                .all()
  88 | +            )
  89 | +            titles = [a.title for a in recent]
  90 | +        else:
  91 | +            titles = store.titles_since(hours)
  92 | +        if len(titles) < 3:
  93 | +            return {"allowed": True, "ratio": 0, "total": len(titles), "bitcoin_starts": 0}
  94 |  
  95 | -        bitcoin_starts = sum(1 for a in recent if a.title.strip().lower().startswith("bitcoin"))
  96 | -        ratio = bitcoin_starts / len(recent)
  97 | +        bitcoin_starts = sum(1 for t in titles if t.strip().lower().startswith("bitcoin"))
  98 | +        ratio = bitcoin_starts / len(titles)
  99 |          allowed = ratio < 0.30
 100 |          if not allowed:
 101 |              logger.info(
 102 | -                f"HEADLINE DIVERSITY: {bitcoin_starts}/{len(recent)} ({ratio:.0%}) start with 'Bitcoin' "
 103 | +                f"HEADLINE DIVERSITY: {bitcoin_starts}/{len(titles)} ({ratio:.0%}) start with 'Bitcoin' "
 104 |                  f"— blocking new 'Bitcoin'-starting headlines"
 105 |              )
 106 | -        return {"allowed": allowed, "ratio": ratio, "total": len(recent), "bitcoin_starts": bitcoin_starts}
 107 | +        return {"allowed": allowed, "ratio": ratio, "total": len(titles), "bitcoin_starts": bitcoin_starts}
 108 |      except Exception as e:
 109 |          logger.warning(f"Headline diversity check failed: {e}")
 110 |          return {"allowed": True, "ratio": 0, "total": 0, "bitcoin_starts": 0}
 111 | @@ -256,11 +271,19 @@ Original: {title}"""
 112 |  
 113 |  
 114 |  class RealNewsArticleGenerator:
 115 | -    def __init__(self):
 116 | +    def __init__(self, store=None):
 117 | +        """store: services.article_store, to read the articles table without the website app (the daemon);
 118 | +        None reads it through the website's models, which needs the website's app context."""
 119 |          _key = os.getenv("OPENAI_API_KEY")
 120 |          self.openai = OpenAI(api_key=_key) if _key and OpenAI else None
 121 | +        self.store = store
 122 |          self.used_urls = set()  # Track used sources to avoid duplicates
 123 | -        self._load_used_urls()
 124 | +        if store is None:
 125 | +            self._load_used_urls()
 126 | +        else:
 127 | +            # No except: without the used URLs, a used source would be drafted and reviewed again.
 128 | +            self.used_urls = store.used_source_urls(days=7)
 129 | +            logger.info(f"Loaded {len(self.used_urls)} used source URLs")
 130 |  
 131 |  
 132 |  
 133 | @@ -425,9 +448,12 @@ class RealNewsArticleGenerator:
 134 |              'priority': 0,
 135 |          }
 136 |  
 137 | -    def select_best_source(self) -> Optional[Dict]:
 138 | -        """Select the best source for the next article"""
 139 | -        
 140 | +    def select_best_source(self, nostr_only: bool = False) -> Optional[Dict]:
 141 | +        """Select the best source for the next article.
 142 | +
 143 | +        nostr_only: the top Nostr OG signal or None; never an RSS or Reddit source.
 144 | +        """
 145 | +
 146 |          # PRIORITY 0: Check Nostr OG signals first
 147 |          if NOSTR_BRIDGE_AVAILABLE:
 148 |              try:
 149 | @@ -438,6 +464,9 @@ class RealNewsArticleGenerator:
 150 |              except Exception as e:
 151 |                  logger.warning(f"[NOSTR] Bridge error: {e}")
 152 |  
 153 | +        if nostr_only:
 154 | +            return None
 155 | +
 156 |          # Gather all sources
 157 |          sources = []
 158 |  
 159 | @@ -494,7 +523,7 @@ class RealNewsArticleGenerator:
 160 |              return None
 161 |  
 162 |          # Check headline diversity and build constraint if needed
 163 | -        diversity = _check_headline_diversity(hours=72)
 164 | +        diversity = _check_headline_diversity(hours=72, store=self.store)
 165 |          headline_constraint = ""
 166 |          if not diversity["allowed"]:
 167 |              headline_constraint = f"""
 168 | @@ -753,8 +782,13 @@ Clean HTML only. No markdown. No backticks. No code fences.
 169 |  
 170 |  def run_article_generation_cycle() -> Dict:
 171 |      """
 172 | -    Main entry point for article generation.
 173 | -    Fetches real news, generates article, reviews with Grok.
 174 | +    The daemon's article cycle (master_automation.py): one article from the top Nostr OG signal not
 175 | +    used yet, or none. Generates it, reviews it with Grok, saves it.
 176 | +
 177 | +    The daemon runs from the repo root, where the website app does not load (services/article_store.py
 178 | +    says why), so this cycle reads and writes the articles table through services.article_store. RSS and
 179 | +    Reddit articles come from the website's own cycle (core/services/automation.py), which saves them
 180 | +    through the website's models; this cycle does not draft them.
 181 |      """
 182 |      result = {
 183 |          "success": False,
 184 | @@ -766,19 +800,22 @@ def run_article_generation_cycle() -> Dict:
 185 |      }
 186 |  
 187 |      try:
 188 | -        generator = RealNewsArticleGenerator()
 189 | +        # Imported here, not at the top: the website imports this module from core/, where
 190 | +        # services.article_store does not resolve, and never runs this cycle.
 191 | +        from services import article_store
 192 | +        generator = RealNewsArticleGenerator(store=article_store)
 193 |  
 194 | -        # 1. Select best source
 195 | -        source = generator.select_best_source()
 196 | +        # 1. Select the source: the top Nostr OG signal, no paid call before it
 197 | +        source = generator.select_best_source(nostr_only=True)
 198 |          if not source:
 199 | -            result["error"] = "No fresh sources available"
 200 | +            result["error"] = "No unused Nostr OG signal"
 201 |              return result
 202 |  
 203 |          # EARLY DEDUP: Check before wasting generation resources
 204 |          source_title = source.get('title', '')
 205 |          if source_title:
 206 |              # V5 dedup: GPT-4o-mini semantic + keyword count + category rotation
 207 | -            if is_topic_oversaturated_v2(source_title, max_same=1, hours=24):
 208 | +            if is_topic_oversaturated_v2(source_title, max_same=1, hours=24, store=article_store):
 209 |                  logger.info(f"EARLY SKIP: Dedup blocked: {source_title[:80]}")
 210 |                  return {
 211 |                      'success': False, 'skipped': True,
 212 | @@ -840,7 +877,7 @@ def run_article_generation_cycle() -> Dict:
 213 |              }
 214 |  
 215 |          # 4b. Headline diversity gate — rewrite if over 30% "Bitcoin" starts
 216 | -        diversity = _check_headline_diversity(hours=72)
 217 | +        diversity = _check_headline_diversity(hours=72, store=article_store)
 218 |          if not diversity["allowed"] and final_title.strip().lower().startswith("bitcoin"):
 219 |              final_title = _rewrite_headline_without_bitcoin(generator.openai, final_title)
 220 |              logger.info(f"  DIVERSITY REWRITE applied: '{article_data['title']}' -> '{final_title}'")
 221 | @@ -848,7 +885,7 @@ def run_article_generation_cycle() -> Dict:
 222 |          # 5. POST-GENERATION DEDUP: check the final title too
 223 |          try:
 224 |              from services.story_dedup import is_semantic_duplicate
 225 | -            if is_semantic_duplicate(final_title, hours=48):
 226 | +            if is_semantic_duplicate(final_title, hours=48, store=article_store):
 227 |                  logger.info(f"POST-GEN SKIP: final title is semantic duplicate: {final_title[:80]}")
 228 |                  return {
 229 |                      'success': False, 'skipped': True,
 230 | @@ -858,60 +895,53 @@ def run_article_generation_cycle() -> Dict:
 231 |          except Exception as e:
 232 |              logger.warning(f"Post-gen dedup check failed (proceeding): {e}")
 233 |  
 234 | -        # 6. Save to database
 235 | -        from app import app, db
 236 | -        from models import Article
 237 | -        from services.image_service import ImageGenerationService
 238 | -
 239 | -        with app.app_context():
 240 | -            # Generate header image — Pexels→Grok→OpenAI→branded-fallback chain (guarded)
 241 | -            header_image = None
 242 | -            file_phash = None
 243 | -            try:
 244 | -                img_service = ImageGenerationService()
 245 | -                header_image, file_phash = img_service.generate_article_header_image_with_phash(
 246 | -                    title=final_title,
 247 | -                    category=article_data.get('category', 'Bitcoin')
 248 | -                )
 249 | -                if header_image:
 250 | -                    logger.info(f"Header image generated: {header_image} phash={file_phash}")
 251 | -                else:
 252 | -                    logger.warning("Image service returned None — article will show branded fallback")
 253 | -            except Exception as e:
 254 | -                logger.error(f"Image generation failed entirely: {e}")
 255 | -                header_image = None
 256 | +        # 6. HARD GATE: 48h topic cooldown, before the paid header image
 257 | +        if final_title and _is_topic_oversaturated(final_title, max_same=2, hours=48, store=article_store):
 258 | +            logger.info('Skipping article due to 48h topic cooldown: ' + repr(final_title[:120]))
 259 | +            return {'success': False, 'skipped': True, 'reason': 'topic_oversaturated', 'title': final_title}
 260 |  
 261 | -            # HARD GATE: 24h topic cooldown
 262 | -            if final_title and _is_topic_oversaturated(final_title, max_same=2, hours=48):
 263 | -                logger.info('Skipping article due to 48h topic cooldown: ' + repr(final_title[:120]))
 264 | -                return {'success': False, 'skipped': True, 'reason': 'topic_oversaturated', 'title': final_title}
 265 | +        # 7. Header image — Grok→Pexels→DALL-E→branded-fallback chain (guarded; image_service.py)
 266 | +        from services.image_service import ImageGenerationService
 267 |  
 268 | -            article = Article(
 269 | +        header_image = None
 270 | +        file_phash = None
 271 | +        try:
 272 | +            img_service = ImageGenerationService()
 273 | +            header_image, file_phash = img_service.generate_article_header_image_with_phash(
 274 |                  title=final_title,
 275 | -                content=article_data['content'],
 276 | -                summary=article_data['summary'],
 277 | -                author="Protocol Pulse",
 278 | -                category="Bitcoin",
 279 | -                source_url=article_data['source_url'],
 280 | -                source_type=article_data['source_type'],
 281 | -                published=should_publish,
 282 | -                published_at=datetime.utcnow() if should_publish else None,
 283 | -                cover_image_url=header_image,
 284 | -                header_image_url=header_image,
 285 | -                image_phash=file_phash,
 286 | +                category=article_data.get('category', 'Bitcoin')
 287 |              )
 288 | +            if header_image:
 289 | +                logger.info(f"Header image generated: {header_image} phash={file_phash}")
 290 | +            else:
 291 | +                logger.warning("Image service returned None — article will show branded fallback")
 292 | +        except Exception as e:
 293 | +            logger.error(f"Image generation failed entirely: {e}")
 294 | +            header_image = None
 295 |  
 296 | -            db.session.add(article)
 297 | -            db.session.commit()
 298 | +        # 8. Save to database
 299 | +        article_id = article_store.save_article(
 300 | +            title=final_title,
 301 | +            content=article_data['content'],
 302 | +            summary=article_data['summary'],
 303 | +            source_url=article_data['source_url'],
 304 | +            source_type=article_data['source_type'],
 305 | +            published=should_publish,
 306 | +            image_url=header_image,
 307 | +            image_phash=file_phash,
 308 | +        )
 309 | +        if article_id is None:
 310 | +            logger.info(f"Not saved: an article with source_url {article_data['source_url']} already exists")
 311 | +            return {'success': False, 'skipped': True, 'reason': 'source_url_already_saved', 'title': final_title}
 312 |  
 313 | -            result["article_id"] = article.id
 314 | -            result["published"] = should_publish
 315 | -            result["success"] = True
 316 | +        result["article_id"] = article_id
 317 | +        result["published"] = should_publish
 318 | +        result["success"] = True
 319 |  
 320 | -            logger.info(f"Article saved: id={article.id}, published={should_publish}, grok_score={grok_score}")
 321 | +        logger.info(f"Article saved: id={article_id}, published={should_publish}, grok_score={grok_score}")
 322 |  
 323 | -            if review.get('revised_title'):
 324 | -                logger.info(f"  REVISED TITLE: {review['revised_title']}")
 325 | +        if review.get('revised_title'):
 326 | +            logger.info(f"  REVISED TITLE: {review['revised_title']}")
 327 |  
 328 |          return result
 329 |  
 330 | diff --git a/services/article_store.py b/services/article_store.py
 331 | new file mode 100644
 332 | index 000000000..49cd365c1
 333 | --- /dev/null
 334 | +++ b/services/article_store.py
 335 | @@ -0,0 +1,138 @@
 336 | +"""Read and write the website's articles table with sqlite3, never through the website app.
 337 | +
 338 | +master_automation.py runs from the repo root, where `services` is the repo-root package. There,
 339 | +`from app import app, db` loads the website (core/app.py), whose route import fails at core/routes.py:29
 340 | +("View function mapping is overwriting an existing endpoint function: api.decorator"). If that import ever
 341 | +passed, the daemon would also start the website's Sentinel and a second APScheduler, which sends the
 342 | +newsletter and the onboarding emails. So the article path reads and writes the table through this module.
 343 | +
 344 | +The database is the website's: DATABASE_URL, else the default in core/app.py (line 54). Values are written
 345 | +the way SQLAlchemy 2.0 writes them to SQLite (DateTime as 'YYYY-MM-DD HH:MM:SS.ffffff' text, Boolean as
 346 | +1/0), so the website's Article model reads these rows like its own.
 347 | +
 348 | +Every function raises on error. The callers decide whether a failed read fails open or closed.
 349 | +"""
 350 | +from __future__ import annotations
 351 | +
 352 | +import os
 353 | +import re
 354 | +import sqlite3
 355 | +from contextlib import closing
 356 | +from datetime import datetime, timedelta
 357 | +from typing import List, Optional, Set
 358 | +from urllib.parse import quote
 359 | +
 360 | +# core/app.py line 54: DATABASE_URL, else this.
 361 | +DEFAULT_DATABASE_URL = "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db"
 362 | +DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"  # how SQLAlchemy 2.0 stores a DateTime in SQLite
 363 | +BUSY_TIMEOUT_S = 30
 364 | +
 365 | +
 366 | +def db_path() -> str:
 367 | +    """The SQLite file the website uses. Raises if the website's database is not SQLite."""
 368 | +    from sqlalchemy.engine import make_url
 369 | +
 370 | +    url = make_url(os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))
 371 | +    if url.get_backend_name() != "sqlite" or not url.database:
 372 | +        # The URL stays out of the message: a server URL can carry a password.
 373 | +        raise RuntimeError("article_store works only with the website's SQLite database")
 374 | +    return url.database
 375 | +
 376 | +
 377 | +def _connect() -> sqlite3.Connection:
 378 | +    # mode=rw: a wrong path raises instead of creating an empty database file.
 379 | +    # isolation_level=None: no implicit transactions; save_article opens its own.
 380 | +    uri = "file:" + quote(os.path.abspath(db_path())) + "?mode=rw"
 381 | +    return sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_S, isolation_level=None)
 382 | +
 383 | +
 384 | +def _stored(dt: datetime) -> str:
 385 | +    return dt.strftime(DATETIME_FORMAT)
 386 | +
 387 | +
 388 | +def titles_since(hours: float, limit: Optional[int] = None) -> List[str]:
 389 | +    """Titles of the articles created in the last `hours` (published or not), newest first."""
 390 | +    sql = "SELECT title FROM articles WHERE created_at >= ? ORDER BY created_at DESC"
 391 | +    params: list = [_stored(datetime.utcnow() - timedelta(hours=hours))]
 392 | +    if limit is not None:
 393 | +        sql += " LIMIT ?"
 394 | +        params.append(int(limit))
 395 | +    with closing(_connect()) as conn:
 396 | +        return [row[0] for row in conn.execute(sql, params)]
 397 | +
 398 | +
 399 | +def latest_titles(count: int) -> List[str]:
 400 | +    """Titles of the newest `count` articles by created_at (published or not)."""
 401 | +    with closing(_connect()) as conn:
 402 | +        rows = conn.execute("SELECT title FROM articles ORDER BY created_at DESC LIMIT ?", (int(count),))
 403 | +        return [row[0] for row in rows]
 404 | +
 405 | +
 406 | +def used_source_urls(days: int = 7) -> Set[str]:
 407 | +    """The source URLs of the articles created in the last `days`."""
 408 | +    cutoff = _stored(datetime.utcnow() - timedelta(days=days))
 409 | +    with closing(_connect()) as conn:
 410 | +        rows = conn.execute(
 411 | +            "SELECT source_url FROM articles WHERE created_at >= ? AND source_url IS NOT NULL", (cutoff,))
 412 | +        return {row[0] for row in rows if row[0]}
 413 | +
 414 | +
 415 | +def slug_base(title: str, article_id: int) -> str:
 416 | +    """The slug the website's _ensure_slug derives from a title (core/services/content_engine.py lines 16-20)."""
 417 | +    s = re.sub(r'[^\w\s-]', '', (title or '').lower())
 418 | +    s = re.sub(r'[-\s]+', '-', s).strip('-')[:80]
 419 | +    if not s or s.isdigit():
 420 | +        s = f"article-{article_id or 0}"
 421 | +    return s
 422 | +
 423 | +
 424 | +def _unique_slug(conn: sqlite3.Connection, base: str, article_id: int) -> str:
 425 | +    """base, else base-2, base-3, ...: the first one no other article holds (_ensure_slug, lines 21-32)."""
 426 | +    slug, counter = base, 2
 427 | +    while conn.execute("SELECT 1 FROM articles WHERE slug = ? AND id != ? LIMIT 1", (slug, article_id)).fetchone():
 428 | +        slug = f"{base}-{counter}"
 429 | +        counter += 1
 430 | +    return slug
 431 | +
 432 | +
 433 | +def save_article(*, title: str, content: str, summary: Optional[str], source_url: Optional[str],
 434 | +                 source_type: Optional[str], published: bool, image_url: Optional[str],
 435 | +                 image_phash: Optional[str], author: str = "Protocol Pulse",
 436 | +                 category: str = "Bitcoin") -> Optional[int]:
 437 | +    """Insert one article. Return its id, or None if an article with this source_url already exists.
 438 | +
 439 | +    The row is the one run_article_generation_cycle's ORM save stored: the given fields, and the Article
 440 | +    model's Python-side defaults for the rest (core/models.py lines 107-148: featured False, premium_tier
 441 | +    None, created_at and updated_at now, image_status "ok", read_count 0, importance_score 50). published_at
 442 | +    is now when published, else NULL. image_url fills both header_image_url and cover_image_url. The slug is
 443 | +    the website's, unique among all articles.
 444 | +
 445 | +    The duplicate check, the insert and the slug run in one BEGIN IMMEDIATE transaction: no other writer
 446 | +    can slip in between them, and a failure leaves nothing written.
 447 | +    """
 448 | +    now = _stored(datetime.utcnow())
 449 | +    conn = _connect()
 450 | +    try:
 451 | +        conn.execute("BEGIN IMMEDIATE")
 452 | +        if source_url and conn.execute(
 453 | +                "SELECT 1 FROM articles WHERE source_url = ? LIMIT 1", (source_url,)).fetchone():
 454 | +            conn.execute("ROLLBACK")
 455 | +            return None
 456 | +        cur = conn.execute(
 457 | +            "INSERT INTO articles (title, content, summary, author, category, source_url, source_type,"
 458 | +            " featured, published, premium_tier, created_at, updated_at, published_at, header_image_url,"
 459 | +            " cover_image_url, image_status, image_phash, read_count, importance_score)"
 460 | +            " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, NULL, ?, ?, ?, ?, ?, 'ok', ?, 0, 50)",
 461 | +            (title, content, summary, author, category, source_url, source_type, 1 if published else 0,
 462 | +             now, now, now if published else None, image_url, image_url, image_phash))
 463 | +        article_id = cur.lastrowid
 464 | +        conn.execute("UPDATE articles SET slug = ? WHERE id = ?",
 465 | +                     (_unique_slug(conn, slug_base(title, article_id), article_id), article_id))
 466 | +        conn.execute("COMMIT")
 467 | +        return article_id
 468 | +    except BaseException:
 469 | +        if conn.in_transaction:
 470 | +            conn.execute("ROLLBACK")
 471 | +        raise
 472 | +    finally:
 473 | +        conn.close()
 474 | diff --git a/services/story_dedup.py b/services/story_dedup.py
 475 | index 9a53fdf73..fec0125b2 100644
 476 | --- a/services/story_dedup.py
 477 | +++ b/services/story_dedup.py
 478 | @@ -37,9 +37,16 @@ _STOPWORDS = frozenset({
 479 |  })
 480 |  
 481 |  
 482 | -def _get_recent_headlines(hours=48, limit=50):
 483 | -    """Fetch recent article titles from DB (48h window, 50 titles by default)."""
 484 | +def _get_recent_headlines(hours=48, limit=50, store=None):
 485 | +    """Fetch recent article titles from DB (48h window, 50 titles by default).
 486 | +
 487 | +    store: services.article_store, to read the titles without the website app (the daemon's article
 488 | +    cycle passes it); None reads them through the website's models, which needs the website's app context.
 489 | +    Every function below takes the same `store` and hands it down.
 490 | +    """
 491 |      try:
 492 | +        if store is not None:
 493 | +            return [t for t in store.titles_since(hours, limit=limit) if t]
 494 |          import models
 495 |          from app import db
 496 |          cutoff = datetime.utcnow() - timedelta(hours=hours)
 497 | @@ -70,10 +77,10 @@ def _detect_category(title):
 498 |  # ----------------------------------------------------------------
 499 |  # Layer 1: GPT-4o-mini semantic check
 500 |  # ----------------------------------------------------------------
 501 | -def is_same_story_gpt(candidate_title, recent_headlines=None, hours=48):
 502 | +def is_same_story_gpt(candidate_title, recent_headlines=None, hours=48, store=None):
 503 |      """Use GPT-4o-mini to check if candidate covers the same event as any recent headline."""
 504 |      if recent_headlines is None:
 505 | -        recent_headlines = _get_recent_headlines(hours=hours, limit=50)
 506 | +        recent_headlines = _get_recent_headlines(hours=hours, limit=50, store=store)
 507 |      if not recent_headlines:
 508 |          return False
 509 |      try:
 510 | @@ -124,15 +131,19 @@ is_semantic_duplicate = is_same_story_gpt
 511 |  # ----------------------------------------------------------------
 512 |  # Layer 2: Category rotation
 513 |  # ----------------------------------------------------------------
 514 | -def enforce_category_rotation(candidate_title, max_same=2, lookback=8):
 515 | +def enforce_category_rotation(candidate_title, max_same=2, lookback=8, store=None):
 516 |      """Block if the same category already has max_same articles in recent lookback."""
 517 |      try:
 518 | -        import models
 519 | -        recent = models.Article.query.order_by(models.Article.created_at.desc()).limit(lookback).all()
 520 | +        if store is not None:
 521 | +            recent_titles = store.latest_titles(lookback)
 522 | +        else:
 523 | +            import models
 524 | +            recent = models.Article.query.order_by(models.Article.created_at.desc()).limit(lookback).all()
 525 | +            recent_titles = [a.title for a in recent]
 526 |          candidate_cat = _detect_category(candidate_title)
 527 |          if candidate_cat == "general":
 528 |              return False
 529 | -        same_count = sum(1 for a in recent if _detect_category(a.title) == candidate_cat)
 530 | +        same_count = sum(1 for t in recent_titles if _detect_category(t) == candidate_cat)
 531 |          if same_count >= max_same:
 532 |              logger.info(
 533 |                  f"CATEGORY ROTATION: Skipping '{candidate_title[:60]}' — "
 534 | @@ -148,9 +159,9 @@ def enforce_category_rotation(candidate_title, max_same=2, lookback=8):
 535 |  # ----------------------------------------------------------------
 536 |  # Layer 3: Fast keyword overlap count
 537 |  # ----------------------------------------------------------------
 538 | -def count_similar_titles(proposed_title, hours=24):
 539 | +def count_similar_titles(proposed_title, hours=24, store=None):
 540 |      """Quick count of recent titles sharing 3+ content words with proposed title."""
 541 | -    recent = _get_recent_headlines(hours=hours, limit=100)
 542 | +    recent = _get_recent_headlines(hours=hours, limit=100, store=store)
 543 |      if not recent:
 544 |          return 0
 545 |  
 546 | @@ -166,19 +177,19 @@ def count_similar_titles(proposed_title, hours=24):
 547 |  # ----------------------------------------------------------------
 548 |  # Main entry point
 549 |  # ----------------------------------------------------------------
 550 | -def is_topic_oversaturated_v2(title, max_same=1, hours=24):
 551 | +def is_topic_oversaturated_v2(title, max_same=1, hours=24, store=None):
 552 |      """Combined dedup: keyword count + GPT semantic + category rotation."""
 553 |      # Fast pre-check: if 3+ similar titles already, very likely duplicate
 554 | -    similar = count_similar_titles(title, hours=hours)
 555 | +    similar = count_similar_titles(title, hours=hours, store=store)
 556 |      if similar >= 3:
 557 |          logger.info(
 558 |              f"KEYWORD DEDUP: Blocking '{title[:60]}' — {similar} similar titles in {hours}h"
 559 |          )
 560 |          return True
 561 |      # GPT semantic check (wider window)
 562 | -    if is_same_story_gpt(title, hours=48):
 563 | +    if is_same_story_gpt(title, hours=48, store=store):
 564 |          return True
 565 |      # Category rotation
 566 | -    if enforce_category_rotation(title, max_same=2, lookback=8):
 567 | +    if enforce_category_rotation(title, max_same=2, lookback=8, store=store):
 568 |          return True
 569 |      return False
 570 | diff --git a/tests/test_article_store.py b/tests/test_article_store.py
 571 | new file mode 100644
 572 | index 000000000..d15435634
 573 | --- /dev/null
 574 | +++ b/tests/test_article_store.py
 575 | @@ -0,0 +1,577 @@
 576 | +#!/usr/bin/env python3
 577 | +"""Behavioural tests: services/article_store.py, and the daemon's article cycle
 578 | +(services/article_automation.run_article_generation_cycle) that saves through it.
 579 | +
 580 | +Each test runs on a temporary database made from the live articles schema. The live database is
 581 | +opened once, read-only and immutable, for that schema and for its newest slugs; nothing is written
 582 | +to it. The website's own Article model (core/models.py) reads and writes the temporary database
 583 | +where a test compares with it.
 584 | +
 585 | +Offline: every socket connect and name lookup raises NetBlocked, a BaseException, so no
 586 | +`except Exception` in the code under test can hide a network call. The cycle tests also make the
 587 | +website app unloadable (sys.modules 'app' and 'models' set to None).
 588 | +Run: python3 -B -m pytest tests/test_article_store.py -q
 589 | +"""
 590 | +import importlib.util
 591 | +import os
 592 | +import re
 593 | +import socket
 594 | +import sqlite3
 595 | +import sys
 596 | +import tempfile
 597 | +import threading
 598 | +import time
 599 | +import types
 600 | +import unittest
 601 | +from contextlib import closing
 602 | +from datetime import datetime, timedelta
 603 | +from pathlib import Path
 604 | +from unittest import mock
 605 | +
 606 | +ROOT = Path(__file__).resolve().parent.parent
 607 | +sys.path.insert(0, str(ROOT))
 608 | +
 609 | +from sqlalchemy.engine import make_url  # noqa: E402
 610 | +
 611 | +from services import article_store  # noqa: E402
 612 | +import services.article_automation as aa  # noqa: E402
 613 | +import services.story_dedup as sd  # noqa: E402
 614 | +
 615 | +LIVE_DB = make_url(article_store.DEFAULT_DATABASE_URL).database
 616 | +STORED_DATETIME = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{6}")  # SQLAlchemy's SQLite DateTime text
 617 | +IMG = "/static/images/headers/header_test.jpg"
 618 | +PHASH = "c3c3c3c3c3c3c3c3"
 619 | +EVENT_ID = "ab" * 32
 620 | +PRIMAL_URL = f"https://primal.net/e/{EVENT_ID}"
 621 | +
 622 | +
 623 | +# ── network guard ────────────────────────────────────────────────────
 624 | +class NetBlocked(BaseException):
 625 | +    pass
 626 | +
 627 | +
 628 | +_saved_socket = {}
 629 | +
 630 | +
 631 | +def setUpModule():
 632 | +    def refuse(name):
 633 | +        def _f(*a, **k):
 634 | +            raise NetBlocked(f"network blocked in tests: {name}")
 635 | +        return _f
 636 | +    for owner, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket, "getaddrinfo")):
 637 | +        _saved_socket[(owner, name)] = getattr(owner, name)
 638 | +        setattr(owner, name, refuse(name))
 639 | +
 640 | +
 641 | +def tearDownModule():
 642 | +    for (owner, name), real in _saved_socket.items():
 643 | +        setattr(owner, name, real)
 644 | +
 645 | +
 646 | +# ── the live schema, a temporary database, the website's model ──────
 647 | +def _live_articles_schema():
 648 | +    if not os.path.exists(LIVE_DB):
 649 | +        raise unittest.SkipTest(f"no live database at {LIVE_DB} for the articles schema")
 650 | +    with closing(sqlite3.connect(f"file:{LIVE_DB}?mode=ro&immutable=1", uri=True)) as conn:
 651 | +        rows = conn.execute("SELECT sql FROM sqlite_master WHERE tbl_name = 'articles' AND sql IS NOT NULL"
 652 | +                            " ORDER BY type DESC").fetchall()  # the table before its indexes
 653 | +    return [sql for (sql,) in rows]
 654 | +
 655 | +
 656 | +class TempArticlesDB:
 657 | +    """A database holding only the live articles table (with its indexes), in WAL mode like the live one."""
 658 | +
 659 | +    def __init__(self):
 660 | +        self._dir = tempfile.TemporaryDirectory()
 661 | +        self.path = os.path.join(self._dir.name, "protocol_pulse.db")
 662 | +        with closing(sqlite3.connect(self.path)) as conn:
 663 | +            conn.execute("PRAGMA journal_mode=WAL")
 664 | +            for sql in _live_articles_schema():
 665 | +                conn.execute(sql)
 666 | +            conn.commit()
 667 | +        self.url = f"sqlite:///{self.path}"
 668 | +        self._env = mock.patch.dict(os.environ, {"DATABASE_URL": self.url})
 669 | +        self._env.start()
 670 | +
 671 | +    def close(self):
 672 | +        self._env.stop()
 673 | +        self._dir.cleanup()
 674 | +
 675 | +    def seed(self, title, hours_ago, source_url=None, slug=None):
 676 | +        stamp = (datetime.utcnow() - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S.%f")
 677 | +        with closing(sqlite3.connect(self.path)) as conn:
 678 | +            cur = conn.execute("INSERT INTO articles (title, content, source_url, slug, created_at, updated_at)"
 679 | +                               " VALUES (?, 'body', ?, ?, ?, ?)", (title, source_url, slug, stamp, stamp))
 680 | +            conn.commit()
 681 | +            return cur.lastrowid
 682 | +
 683 | +    def row(self, article_id):
 684 | +        with closing(sqlite3.connect(self.path)) as conn:
 685 | +            conn.row_factory = sqlite3.Row
 686 | +            found = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
 687 | +            return dict(found) if found else None
 688 | +
 689 | +    def storage_types(self, article_id, columns):
 690 | +        with closing(sqlite3.connect(self.path)) as conn:
 691 | +            sql = "SELECT " + ", ".join(f"typeof({c})" for c in columns) + " FROM articles WHERE id = ?"
 692 | +            return dict(zip(columns, conn.execute(sql, (article_id,)).fetchone()))
 693 | +
 694 | +    def count(self):
 695 | +        with closing(sqlite3.connect(self.path)) as conn:
 696 | +            return conn.execute("SELECT count(*) FROM articles").fetchone()[0]
 697 | +
 698 | +
 699 | +_WEBSITE = {}
 700 | +
 701 | +
 702 | +def website_models():
 703 | +    """core/models.py as the website loads it, with a stand-in for the website's `app` module:
 704 | +    models.py takes only `db` from it (core/app.py lines 34-38 make that db)."""
 705 | +    if not _WEBSITE:
 706 | +        from flask_sqlalchemy import SQLAlchemy
 707 | +        from sqlalchemy.orm import DeclarativeBase
 708 | +
 709 | +        class Base(DeclarativeBase):
 710 | +            pass
 711 | +
 712 | +        db = SQLAlchemy(model_class=Base)
 713 | +        stand_in = types.ModuleType("app")
 714 | +        stand_in.db = db
 715 | +        spec = importlib.util.spec_from_file_location("pp_website_models", ROOT / "core" / "models.py")
 716 | +        module = importlib.util.module_from_spec(spec)
 717 | +        with mock.patch.dict(sys.modules, {"app": stand_in}):
 718 | +            spec.loader.exec_module(module)
 719 | +        _WEBSITE.update(db=db, models=module)
 720 | +    return _WEBSITE["db"], _WEBSITE["models"]
 721 | +
 722 | +
 723 | +def website_app(db, url):
 724 | +    from flask import Flask
 725 | +    app = Flask(f"pp_test_{id(url)}")
 726 | +    app.config["SQLALCHEMY_DATABASE_URI"] = url
 727 | +    db.init_app(app)
 728 | +    return app
 729 | +
 730 | +
 731 | +def save(**over):
 732 | +    fields = dict(title="Deflation Is the Quiet Default", content="<p>body</p>", summary="A summary.",
 733 | +                  source_url=PRIMAL_URL, source_type="nostr_og_signal", published=True,
 734 | +                  image_url=IMG, image_phash=PHASH)
 735 | +    fields.update(over)
 736 | +    return article_store.save_article(**fields)
 737 | +
 738 | +
 739 | +# ── article_store ───────────────────────────────────────────────────
 740 | +class ArticleStoreTest(unittest.TestCase):
 741 | +    def setUp(self):
 742 | +        self.db = TempArticlesDB()
 743 | +
 744 | +    def tearDown(self):
 745 | +        self.db.close()
 746 | +
 747 | +    def test_row_is_the_one_the_cycles_orm_save_wrote(self):
 748 | +        # The cycle's save before this change, through the website's model; then the same article
 749 | +        # through the store. Every column holds the same value, except the id, the clock columns
 750 | +        # (same storage format) and the slug.
 751 | +        db, models = website_models()
 752 | +        app = website_app(db, self.db.url)
 753 | +        for published in (True, False):
 754 | +            with self.subTest(published=published):
 755 | +                with app.app_context():
 756 | +                    orm_article = models.Article(
 757 | +                        title="Deflation Is the Quiet Default", content="<p>body</p>", summary="A summary.",
 758 | +                        author="Protocol Pulse", category="Bitcoin", source_url=f"{PRIMAL_URL}?orm={published}",
 759 | +                        source_type="nostr_og_signal", published=published,
 760 | +                        published_at=datetime.utcnow() if published else None,
 761 | +                        cover_image_url=IMG, header_image_url=IMG, image_phash=PHASH)
 762 | +                    db.session.add(orm_article)
 763 | +                    db.session.commit()
 764 | +                    orm_id = orm_article.id
 765 | +                store_id = save(published=published, source_url=f"{PRIMAL_URL}?store={published}")
 766 | +
 767 | +                orm_row, store_row = self.db.row(orm_id), self.db.row(store_id)
 768 | +                clock = ("created_at", "updated_at") + (("published_at",) if published else ())
 769 | +                for column, value in orm_row.items():
 770 | +                    if column in ("id", "slug", "source_url") + clock:
 771 | +                        continue
 772 | +                    self.assertEqual(store_row[column], value, column)
 773 | +                self.assertEqual(self.db.storage_types(store_id, clock), self.db.storage_types(orm_id, clock))
 774 | +                for column in clock:
 775 | +                    self.assertRegex(store_row[column], STORED_DATETIME)
 776 | +                    self.assertRegex(orm_row[column], STORED_DATETIME)
 777 | +                self.assertIsNone(orm_row["slug"])  # core/models.py sets none; the website's cycle calls _ensure_slug
 778 | +                self.assertEqual(store_row["slug"], "deflation-is-the-quiet-default" + ("" if published else "-2"))
 779 | +        with app.app_context():
 780 | +            db.session.remove()
 781 | +            db.engine.dispose()
 782 | +
 783 | +    def test_website_model_reads_the_row_like_its_own(self):
 784 | +        db, models = website_models()
 785 | +        app = website_app(db, self.db.url)
 786 | +        older = self.db.seed("An older article", hours_ago=1)
 787 | +        with app.app_context():
 788 | +            db.session.get(models.Article, older).published = True
 789 | +            db.session.commit()
 790 | +        store_id = save()
 791 | +        with app.app_context():
 792 | +            art = db.session.get(models.Article, store_id)
 793 | +            self.assertIsInstance(art.created_at, datetime)
 794 | +            self.assertLess(abs(datetime.utcnow() - art.created_at), timedelta(minutes=1))
 795 | +            self.assertEqual(art.published_at, art.created_at)
 796 | +            self.assertIs(art.published, True)
 797 | +            self.assertIs(art.featured, False)
 798 | +            self.assertEqual((art.author, art.category, art.image_status), ("Protocol Pulse", "Bitcoin", "ok"))
 799 | +            self.assertEqual((art.read_count, art.importance_score), (0, 50))
 800 | +            self.assertEqual(art.resolve_cover_image(), IMG)
 801 | +            # The website's newest-first listing and its created_at windows place the row by its time.
 802 | +            newest = models.Article.query.filter_by(published=True).order_by(models.Article.created_at.desc()).first()
 803 | +            self.assertEqual(newest.id, store_id)
 804 | +            cutoff = datetime.utcnow() - timedelta(minutes=30)
 805 | +            recent = models.Article.query.filter(models.Article.created_at >= cutoff).all()
 806 | +            self.assertEqual([a.id for a in recent], [store_id])
 807 | +            db.session.remove()
 808 | +            db.engine.dispose()
 809 | +
 810 | +    def test_slug_rule_gives_the_newest_live_rows_their_slugs(self):
 811 | +        with closing(sqlite3.connect(f"file:{LIVE_DB}?mode=ro&immutable=1", uri=True)) as conn:
 812 | +            rows = conn.execute("SELECT id, title, slug FROM articles WHERE slug IS NOT NULL"
 813 | +                                " ORDER BY id DESC LIMIT 200").fetchall()
 814 | +        self.assertGreater(len(rows), 0)
 815 | +        for article_id, title, slug in rows:
 816 | +            base = article_store.slug_base(title, article_id)
 817 | +            self.assertTrue(slug == base or re.fullmatch(re.escape(base) + r"-\d+", slug), (article_id, slug, base))
 818 | +
 819 | +    def test_slug_is_unique_and_falls_back_to_the_id(self):
 820 | +        ids = [save(title="Jeff Booth: Bitcoin Fixes This!", source_url=f"u{n}") for n in range(3)]
 821 | +        self.assertEqual([self.db.row(i)["slug"] for i in ids],
 822 | +                         ["jeff-booth-bitcoin-fixes-this", "jeff-booth-bitcoin-fixes-this-2",
 823 | +                          "jeff-booth-bitcoin-fixes-this-3"])
 824 | +        for title in ("!!!", "2026"):
 825 | +            article_id = save(title=title, source_url=title)
 826 | +            self.assertEqual(self.db.row(article_id)["slug"], f"article-{article_id}")
 827 | +
 828 | +    def test_reads_cover_their_window_newest_first(self):
 829 | +        self.db.seed("Newest", hours_ago=1, source_url="https://a")
 830 | +        self.db.seed("No URL", hours_ago=2)
 831 | +        self.db.seed("Middle", hours_ago=30, source_url="https://b")
 832 | +        self.db.seed("Old", hours_ago=24 * 8, source_url="https://c")
 833 | +        self.assertEqual(article_store.titles_since(48), ["Newest", "No URL", "Middle"])
 834 | +        self.assertEqual(article_store.titles_since(48, limit=1), ["Newest"])
 835 | +        self.assertEqual(article_store.latest_titles(4), ["Newest", "No URL", "Middle", "Old"])
 836 | +        self.assertEqual(article_store.used_source_urls(days=7), {"https://a", "https://b"})
 837 | +
 838 | +    def test_an_existing_source_url_is_not_saved_again(self):
 839 | +        first = save()
 840 | +        self.assertIsNotNone(first)
 841 | +        self.assertIsNone(save(title="Another title"))
 842 | +        self.assertEqual(self.db.count(), 1)
 843 | +
 844 | +    def test_a_failed_save_writes_nothing_and_leaves_no_lock(self):
 845 | +        with self.assertRaises(sqlite3.IntegrityError):
 846 | +            save(title=None)  # title is NOT NULL
 847 | +        self.assertEqual(self.db.count(), 0)
 848 | +        with closing(sqlite3.connect(self.db.path, timeout=0)) as other:  # no wait: a held lock fails at once
 849 | +            other.execute("BEGIN IMMEDIATE")
 850 | +            other.execute("ROLLBACK")
 851 | +        self.assertIsNotNone(save())
 852 | +
 853 | +    def test_a_save_waits_for_a_write_in_progress_then_goes_through(self):
 854 | +        other = sqlite3.connect(self.db.path, isolation_level=None, check_same_thread=False)
 855 | +        other.execute("BEGIN IMMEDIATE")  # another writer, the website, mid-write
 856 | +        other.execute("INSERT INTO articles (title, content, slug) VALUES ('The website wrote this', 'body',"
 857 | +                      " 'the-website-wrote-this')")
 858 | +        release = threading.Timer(0.5, lambda: other.execute("COMMIT"))
 859 | +        release.start()
 860 | +        started = time.monotonic()
 861 | +        article_id = save(title="The Website Wrote This")
 862 | +        waited = time.monotonic() - started
 863 | +        release.join()
 864 | +        other.close()
 865 | +        self.assertGreaterEqual(waited, 0.4)
 866 | +        self.assertEqual(self.db.count(), 2)
 867 | +        self.assertEqual(self.db.row(article_id)["slug"], "the-website-wrote-this-2")  # it saw the other write
 868 | +
 869 | +    def test_a_missing_database_raises_and_is_not_created(self):
 870 | +        missing = os.path.join(os.path.dirname(self.db.path), "missing.db")
 871 | +        with mock.patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{missing}"}):
 872 | +            with self.assertRaises(sqlite3.OperationalError):
 873 | +                article_store.used_source_urls()
 874 | +        self.assertFalse(os.path.exists(missing))
 875 | +
 876 | +    def test_a_server_database_is_refused_without_echoing_its_url(self):
 877 | +        with mock.patch.dict(os.environ, {"DATABASE_URL": "postgresql://pp:pw-not-for-logs@db.internal/pp"}):
 878 | +            with self.assertRaises(RuntimeError) as caught:
 879 | +                article_store.titles_since(24)
 880 | +        self.assertNotIn("pw-not-for-logs", str(caught.exception))
 881 | +
 882 | +
 883 | +# ── the daemon's article cycle ──────────────────────────────────────
 884 | +def never(name):
 885 | +    def _f(*a, **k):
 886 | +        raise AssertionError(f"the daemon's cycle called {name}")
 887 | +    return _f
 888 | +
 889 | +
 890 | +ARTICLE_HTML = ("<h1>{title}</h1><p>TL;DR: Deflation is the default state of a free market.</p>"
 891 | +                "<p>Jeff Booth wrote on Nostr that technology keeps pushing costs down.</p>")
 892 | +
 893 | +
 894 | +class FakeAI:
 895 | +    """services.ai_service.AIService: drafts and headline rewrites, recorded."""
 896 | +    calls = []
 897 | +    draft_title = "Deflation Is the Quiet Default"
 898 | +    rewrite = "Holders Brace for a Long Winter"
 899 | +
 900 | +    def generate_content_heimdall(self, prompt):
 901 | +        FakeAI.calls.append(prompt)
 902 | +        if prompt.startswith("Rewrite this headline"):
 903 | +            return FakeAI.rewrite
 904 | +        return ARTICLE_HTML.format(title=FakeAI.draft_title)
 905 | +
 906 | +    # The provider chains name these too; HeimdaLLM answers first, so none is called.
 907 | +    generate_content_ollama = generate_content_gemini_prompt = never("a second provider")
 908 | +    generate_content_anthropic = generate_content_openai = never("a second provider")
 909 | +
 910 | +
 911 | +class FakeReview:
 912 | +    calls = []
 913 | +    answer = {"score": 85, "decision": "APPROVE", "critical_errors": []}
 914 | +
 915 | +    def review_article(self, title, content, topic=None):
 916 | +        FakeReview.calls.append(title)
 917 | +        return dict(FakeReview.answer)
 918 | +
 919 | +
 920 | +class FakeImages:
 921 | +    calls = []
 922 | +
 923 | +    def generate_article_header_image_with_phash(self, title, category=None):
 924 | +        FakeImages.calls.append(title)
 925 | +        return IMG, PHASH
 926 | +
 927 | +
 928 | +class FakeOpenAI:
 929 | +    """openai.OpenAI as story_dedup's GPT same-story check uses it."""
 930 | +    prompts = []
 931 | +    answer = "DIFFERENT"
 932 | +
 933 | +    def __init__(self, *a, **k):
 934 | +        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))
 935 | +
 936 | +    def _create(self, **kwargs):
 937 | +        FakeOpenAI.prompts.append(kwargs["messages"][0]["content"])
 938 | +        message = types.SimpleNamespace(content=FakeOpenAI.answer)
 939 | +        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])
 940 | +
 941 | +
 942 | +def nostr_topic(**_):
 943 | +    return {"topic": "Jeff Booth on deflation", "priority": 1, "reasoning": "test",
 944 | +            "source_signal": {"id": EVENT_ID, "content": "Deflation is the default state of a free market.",
 945 | +                              "author_id": "11" * 32, "author_name": "Jeff Booth", "author_tier": 1, "score": 88}}
 946 | +
 947 | +
 948 | +class DaemonCycleTest(unittest.TestCase):
 949 | +    def setUp(self):
 950 | +        self.db = TempArticlesDB()
 951 | +        FakeAI.calls, FakeReview.calls, FakeImages.calls, FakeOpenAI.prompts = [], [], [], []
 952 | +        FakeAI.draft_title, FakeOpenAI.answer = "Deflation Is the Quiet Default", "DIFFERENT"
 953 | +        FakeReview.answer = {"score": 85, "decision": "APPROVE", "critical_errors": []}
 954 | +        modules = {
 955 | +            "app": None, "models": None,  # the website app must not load
 956 | +            "services.ai_service": types.SimpleNamespace(AIService=FakeAI),
 957 | +            "services.grok_review_service": types.SimpleNamespace(grok_review_service=FakeReview()),
 958 | +            "services.image_service": types.SimpleNamespace(ImageGenerationService=FakeImages),
 959 | +        }
 960 | +        self.patches = [
 961 | +            mock.patch.dict(sys.modules, modules),
 962 | +            mock.patch("openai.OpenAI", FakeOpenAI),
 963 | +            mock.patch.object(aa, "OpenAI", FakeOpenAI),
 964 | +            mock.patch.object(aa, "NOSTR_BRIDGE_AVAILABLE", True),
 965 | +            mock.patch.object(aa, "NOSTR_OG_LOOKBACK_HOURS", 72, create=True),
 966 | +            mock.patch.object(aa, "get_nostr_topic", nostr_topic),
 967 | +            mock.patch.object(aa.RealNewsArticleGenerator, "fetch_rss_news", never("fetch_rss_news")),
 968 | +            mock.patch.object(aa.RealNewsArticleGenerator, "fetch_reddit_posts", never("fetch_reddit_posts")),
 969 | +        ]
 970 | +        for p in self.patches:
 971 | +            p.start()
 972 | +
 973 | +    def tearDown(self):
 974 | +        for p in reversed(self.patches):
 975 | +            p.stop()
 976 | +        self.db.close()
 977 | +
 978 | +    def paid_calls(self):
 979 | +        return len(FakeAI.calls) + len(FakeReview.calls) + len(FakeImages.calls) + len(FakeOpenAI.prompts)
 980 | +
 981 | +    def test_fresh_signal_is_saved_and_published_without_the_website_app(self):
 982 | +        result = aa.run_article_generation_cycle()
 983 | +        self.assertTrue(result["success"], result)
 984 | +        row = self.db.row(result["article_id"])
 985 | +        self.assertEqual((row["title"], row["source_url"], row["source_type"]),
 986 | +                         ("Deflation Is the Quiet Default", PRIMAL_URL, "nostr_og_signal"))
 987 | +        self.assertEqual((row["published"], row["slug"]), (1, "deflation-is-the-quiet-default"))
 988 | +        self.assertEqual((row["cover_image_url"], row["header_image_url"], row["image_phash"]), (IMG, IMG, PHASH))
 989 | +        self.assertEqual(row["published_at"], row["created_at"])
 990 | +        self.assertEqual((len(FakeReview.calls), len(FakeImages.calls)), (1, 1))
 991 | +
 992 | +    def test_a_rejected_draft_is_saved_unpublished(self):
 993 | +        FakeReview.answer = {"score": 45, "decision": "REJECT", "critical_errors": []}
 994 | +        result = aa.run_article_generation_cycle()
 995 | +        self.assertTrue(result["success"], result)
 996 | +        self.assertFalse(result["published"])
 997 | +        row = self.db.row(result["article_id"])
 998 | +        self.assertEqual((row["published"], row["published_at"]), (0, None))
 999 | +
1000 | +    def test_a_used_signal_ends_the_cycle_before_any_paid_call(self):
1001 | +        self.db.seed("Saved earlier", hours_ago=1, source_url=PRIMAL_URL)
1002 | +        result = aa.run_article_generation_cycle()
1003 | +        self.assertFalse(result["success"])
1004 | +        self.assertEqual(result["error"], "No unused Nostr OG signal")
1005 | +        self.assertEqual(self.paid_calls(), 0)
1006 | +        self.assertEqual(self.db.count(), 1)
1007 | +
1008 | +    def test_no_signal_drafts_nothing_and_never_falls_back_to_rss(self):
1009 | +        with mock.patch.object(aa, "get_nostr_topic", lambda **_: None):
1010 | +            result = aa.run_article_generation_cycle()
1011 | +        self.assertEqual(result["error"], "No unused Nostr OG signal")
1012 | +        self.assertEqual(self.paid_calls(), 0)
1013 | +        self.assertEqual(self.db.count(), 0)
1014 | +
1015 | +    def test_an_unreadable_table_ends_the_cycle_before_any_paid_call(self):
1016 | +        missing = os.path.join(os.path.dirname(self.db.path), "missing.db")
1017 | +        with mock.patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{missing}"}):
1018 | +            result = aa.run_article_generation_cycle()
1019 | +        self.assertFalse(result["success"])
1020 | +        self.assertIn("unable to open database file", result["error"])
1021 | +        self.assertEqual(self.paid_calls(), 0)
1022 | +
1023 | +    def test_the_same_story_check_sees_the_saved_titles(self):
1024 | +        self.db.seed("Saylor Keeps Stacking Sats", hours_ago=3)
1025 | +        result = aa.run_article_generation_cycle()
1026 | +        self.assertTrue(result["success"], result)
1027 | +        self.assertEqual(len(FakeOpenAI.prompts), 2)  # before the draft, then on the final title
1028 | +        for prompt in FakeOpenAI.prompts:
1029 | +            self.assertIn("Saylor Keeps Stacking Sats", prompt)
1030 | +
1031 | +        FakeOpenAI.answer, FakeOpenAI.prompts, FakeAI.calls = "SAME", [], []
1032 | +        with mock.patch.object(aa, "get_nostr_topic", lambda **_: dict(
1033 | +                nostr_topic(), source_signal={**nostr_topic()["source_signal"], "id": "cd" * 32})):
1034 | +            again = aa.run_article_generation_cycle()
1035 | +        self.assertEqual(again.get("reason"), "topic_oversaturated_early")
1036 | +        self.assertEqual(FakeAI.calls, [])  # nothing drafted
1037 | +
1038 | +    def test_headline_diversity_sees_the_saved_titles(self):
1039 | +        for n, title in enumerate(("Bitcoin Holders Stay Calm", "Bitcoin Users Keep Building",
1040 | +                                   "Bitcoin Rises Over Breakfast")):
1041 | +            self.db.seed(title, hours_ago=n + 1)
1042 | +        FakeAI.draft_title = "Bitcoin Holders Brace for Winter"
1043 | +        result = aa.run_article_generation_cycle()
1044 | +        self.assertTrue(result["success"], result)
1045 | +        self.assertIn("HEADLINE CONSTRAINT (MANDATORY): 3/3 recent headlines", FakeAI.calls[0])
1046 | +        self.assertEqual(self.db.row(result["article_id"])["title"], FakeAI.rewrite)
1047 | +
1048 | +    def test_keyword_count_sees_the_saved_titles(self):
1049 | +        for n, title in enumerate(("Jeff Booth Explains Deflation", "Deflation Debate: Jeff Booth Responds",
1050 | +                                   "Why Jeff Booth Bets on Deflation")):
1051 | +            self.db.seed(title, hours_ago=n + 2)
1052 | +        result = aa.run_article_generation_cycle()
1053 | +        self.assertEqual(result.get("reason"), "topic_oversaturated_early")
1054 | +        self.assertEqual(FakeOpenAI.prompts, [])  # blocked by the count, before the GPT check
1055 | +        self.assertEqual(FakeAI.calls, [])
1056 | +
1057 | +    def test_category_rotation_sees_the_saved_titles(self):
1058 | +        self.db.seed("Hashrate Hits a New High", hours_ago=5)
1059 | +        self.db.seed("Miner Margins Thin Out", hours_ago=20)
1060 | +        with mock.patch.object(aa, "get_nostr_topic", lambda **_: dict(nostr_topic(), topic="Jeff Booth on mining")):
1061 | +            result = aa.run_article_generation_cycle()
1062 | +        self.assertEqual(result.get("reason"), "topic_oversaturated_early")
1063 | +        self.assertEqual(FakeAI.calls, [])  # nothing drafted
1064 | +
1065 | +    def test_a_source_saved_before_the_window_is_not_saved_twice(self):
1066 | +        # Older than the 7 days of used URLs, so the source is picked; the save refuses the second row.
1067 | +        self.db.seed("Saved long ago", hours_ago=24 * 8, source_url=PRIMAL_URL)
1068 | +        result = aa.run_article_generation_cycle()
1069 | +        self.assertEqual(result.get("reason"), "source_url_already_saved")
1070 | +        self.assertEqual(self.db.count(), 1)
1071 | +
1072 | +    def test_topic_cooldown_skips_before_the_paid_image(self):
1073 | +        self.db.seed("Hashrate Hits a New High", hours_ago=5)
1074 | +        self.db.seed("Miner Margins Thin Out", hours_ago=20)
1075 | +        FakeAI.draft_title = "Miners Weigh the Next Difficulty Adjustment"
1076 | +        result = aa.run_article_generation_cycle()
1077 | +        self.assertEqual(result.get("reason"), "topic_oversaturated")
1078 | +        self.assertEqual(FakeImages.calls, [])
1079 | +        self.assertEqual(self.db.count(), 2)
1080 | +
1081 | +    def test_the_websites_source_choice_still_falls_back_to_rss(self):
1082 | +        rss_item = {"type": "rss", "title": "An RSS story", "url": "https://example.test/a", "source": "Feed",
1083 | +                    "summary": "s"}
1084 | +        gen = object.__new__(aa.RealNewsArticleGenerator)  # skip __init__: no OpenAI client, no DB
1085 | +        gen.used_urls = {PRIMAL_URL}
1086 | +        with mock.patch.object(aa.RealNewsArticleGenerator, "fetch_rss_news", lambda self, limit=20: [dict(rss_item)]), \
1087 | +                mock.patch.object(aa.RealNewsArticleGenerator, "fetch_reddit_posts", lambda self, limit=10: []):
1088 | +            self.assertEqual(gen.select_best_source()["url"], rss_item["url"])
1089 | +            self.assertIsNone(gen.select_best_source(nostr_only=True))
1090 | +
1091 | +
1092 | +# ── the website's path: no store ─────────────────────────────────────
1093 | +class WebsitePathTest(unittest.TestCase):
1094 | +    """With no store, the read helpers run the website's ORM code (core/models.py, in its app context).
1095 | +    On the same rows they give the same answers as the store does."""
1096 | +
1097 | +    SEEDS = [("Bitcoin Holders Stay Calm", 1, "https://a"), ("Hashrate Hits a New High", 5, "https://b"),
1098 | +             ("Miner Margins Thin Out", 20, None), ("Bitcoin Users Keep Building", 30, "https://c"),
1099 | +             ("Jeff Booth Explains Deflation", 50, "https://d"), ("SEC Delays Another Decision", 80, "https://e"),
1100 | +             ("An Old Story", 24 * 9, "https://f")]
1101 | +
1102 | +    def setUp(self):
1103 | +        self.db = TempArticlesDB()
1104 | +        self.sa_db, models = website_models()
1105 | +        self.flask_app = website_app(self.sa_db, self.db.url)
1106 | +        stand_in = types.ModuleType("app")  # the website's `app` module: its app and its db
1107 | +        stand_in.app, stand_in.db = self.flask_app, self.sa_db
1108 | +        self.patches = [mock.patch.dict(sys.modules, {"app": stand_in, "models": models}),
1109 | +                        mock.patch.object(aa, "OpenAI", None)]
1110 | +        for p in self.patches:
1111 | +            p.start()
1112 | +        for title, hours_ago, url in self.SEEDS:
1113 | +            self.db.seed(title, hours_ago=hours_ago, source_url=url)
1114 | +
1115 | +    def tearDown(self):
1116 | +        with self.flask_app.app_context():
1117 | +            self.sa_db.session.remove()
1118 | +            self.sa_db.engine.dispose()
1119 | +        for p in reversed(self.patches):
1120 | +            p.stop()
1121 | +        self.db.close()
1122 | +
1123 | +    def both(self, read):
1124 | +        with self.flask_app.app_context():
1125 | +            through_the_website = read(None)
1126 | +        return through_the_website, read(article_store)
1127 | +
1128 | +    def test_each_read_gives_the_stores_answer(self):
1129 | +        cases = {
1130 | +            "recent headlines": (lambda s: sd._get_recent_headlines(hours=48, limit=50, store=s),
1131 | +                                 ["Bitcoin Holders Stay Calm", "Hashrate Hits a New High", "Miner Margins Thin Out",
1132 | +                                  "Bitcoin Users Keep Building"]),
1133 | +            "recent headlines, limit": (lambda s: sd._get_recent_headlines(hours=48, limit=2, store=s),
1134 | +                                        ["Bitcoin Holders Stay Calm", "Hashrate Hits a New High"]),
1135 | +            "similar titles": (lambda s: sd.count_similar_titles("Why Jeff Booth Bets on Deflation", hours=72, store=s), 1),
1136 | +            "category rotation": (lambda s: sd.enforce_category_rotation("Miners Weigh Difficulty", store=s), True),
1137 | +            "topic cooldown": (lambda s: aa._is_topic_oversaturated(
1138 | +                "Miners Weigh the Next Difficulty Adjustment", max_same=2, hours=48, store=s), True),
1139 | +            "headline diversity": (lambda s: aa._check_headline_diversity(hours=72, store=s),
1140 | +                                   {"allowed": False, "ratio": 0.4, "total": 5, "bitcoin_starts": 2}),
1141 | +            "used source URLs": (lambda s: aa.RealNewsArticleGenerator(store=s).used_urls,
1142 | +                                 {"https://a", "https://b", "https://c", "https://d", "https://e"}),
1143 | +        }
1144 | +        for name, (read, expected) in cases.items():
1145 | +            with self.subTest(name):
1146 | +                through_the_website, through_the_store = self.both(read)
1147 | +                self.assertEqual(through_the_website, expected)
1148 | +                self.assertEqual(through_the_store, expected)
1149 | +
1150 | +
1151 | +if __name__ == "__main__":
1152 | +    unittest.main()
1153 | 
```

### File: services/article_store.py (139 lines)
```
   1 | """Read and write the website's articles table with sqlite3, never through the website app.
   2 | 
   3 | master_automation.py runs from the repo root, where `services` is the repo-root package. There,
   4 | `from app import app, db` loads the website (core/app.py), whose route import fails at core/routes.py:29
   5 | ("View function mapping is overwriting an existing endpoint function: api.decorator"). If that import ever
   6 | passed, the daemon would also start the website's Sentinel and a second APScheduler, which sends the
   7 | newsletter and the onboarding emails. So the article path reads and writes the table through this module.
   8 | 
   9 | The database is the website's: DATABASE_URL, else the default in core/app.py (line 54). Values are written
  10 | the way SQLAlchemy 2.0 writes them to SQLite (DateTime as 'YYYY-MM-DD HH:MM:SS.ffffff' text, Boolean as
  11 | 1/0), so the website's Article model reads these rows like its own.
  12 | 
  13 | Every function raises on error. The callers decide whether a failed read fails open or closed.
  14 | """
  15 | from __future__ import annotations
  16 | 
  17 | import os
  18 | import re
  19 | import sqlite3
  20 | from contextlib import closing
  21 | from datetime import datetime, timedelta
  22 | from typing import List, Optional, Set
  23 | from urllib.parse import quote
  24 | 
  25 | # core/app.py line 54: DATABASE_URL, else this.
  26 | DEFAULT_DATABASE_URL = "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db"
  27 | DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"  # how SQLAlchemy 2.0 stores a DateTime in SQLite
  28 | BUSY_TIMEOUT_S = 30
  29 | 
  30 | 
  31 | def db_path() -> str:
  32 |     """The SQLite file the website uses. Raises if the website's database is not SQLite."""
  33 |     from sqlalchemy.engine import make_url
  34 | 
  35 |     url = make_url(os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))
  36 |     if url.get_backend_name() != "sqlite" or not url.database:
  37 |         # The URL stays out of the message: a server URL can carry a password.
  38 |         raise RuntimeError("article_store works only with the website's SQLite database")
  39 |     return url.database
  40 | 
  41 | 
  42 | def _connect() -> sqlite3.Connection:
  43 |     # mode=rw: a wrong path raises instead of creating an empty database file.
  44 |     # isolation_level=None: no implicit transactions; save_article opens its own.
  45 |     uri = "file:" + quote(os.path.abspath(db_path())) + "?mode=rw"
  46 |     return sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_S, isolation_level=None)
  47 | 
  48 | 
  49 | def _stored(dt: datetime) -> str:
  50 |     return dt.strftime(DATETIME_FORMAT)
  51 | 
  52 | 
  53 | def titles_since(hours: float, limit: Optional[int] = None) -> List[str]:
  54 |     """Titles of the articles created in the last `hours` (published or not), newest first."""
  55 |     sql = "SELECT title FROM articles WHERE created_at >= ? ORDER BY created_at DESC"
  56 |     params: list = [_stored(datetime.utcnow() - timedelta(hours=hours))]
  57 |     if limit is not None:
  58 |         sql += " LIMIT ?"
  59 |         params.append(int(limit))
  60 |     with closing(_connect()) as conn:
  61 |         return [row[0] for row in conn.execute(sql, params)]
  62 | 
  63 | 
  64 | def latest_titles(count: int) -> List[str]:
  65 |     """Titles of the newest `count` articles by created_at (published or not)."""
  66 |     with closing(_connect()) as conn:
  67 |         rows = conn.execute("SELECT title FROM articles ORDER BY created_at DESC LIMIT ?", (int(count),))
  68 |         return [row[0] for row in rows]
  69 | 
  70 | 
  71 | def used_source_urls(days: int = 7) -> Set[str]:
  72 |     """The source URLs of the articles created in the last `days`."""
  73 |     cutoff = _stored(datetime.utcnow() - timedelta(days=days))
  74 |     with closing(_connect()) as conn:
  75 |         rows = conn.execute(
  76 |             "SELECT source_url FROM articles WHERE created_at >= ? AND source_url IS NOT NULL", (cutoff,))
  77 |         return {row[0] for row in rows if row[0]}
  78 | 
  79 | 
  80 | def slug_base(title: str, article_id: int) -> str:
  81 |     """The slug the website's _ensure_slug derives from a title (core/services/content_engine.py lines 16-20)."""
  82 |     s = re.sub(r'[^\w\s-]', '', (title or '').lower())
  83 |     s = re.sub(r'[-\s]+', '-', s).strip('-')[:80]
  84 |     if not s or s.isdigit():
  85 |         s = f"article-{article_id or 0}"
  86 |     return s
  87 | 
  88 | 
  89 | def _unique_slug(conn: sqlite3.Connection, base: str, article_id: int) -> str:
  90 |     """base, else base-2, base-3, ...: the first one no other article holds (_ensure_slug, lines 21-32)."""
  91 |     slug, counter = base, 2
  92 |     while conn.execute("SELECT 1 FROM articles WHERE slug = ? AND id != ? LIMIT 1", (slug, article_id)).fetchone():
  93 |         slug = f"{base}-{counter}"
  94 |         counter += 1
  95 |     return slug
  96 | 
  97 | 
  98 | def save_article(*, title: str, content: str, summary: Optional[str], source_url: Optional[str],
  99 |                  source_type: Optional[str], published: bool, image_url: Optional[str],
 100 |                  image_phash: Optional[str], author: str = "Protocol Pulse",
 101 |                  category: str = "Bitcoin") -> Optional[int]:
 102 |     """Insert one article. Return its id, or None if an article with this source_url already exists.
 103 | 
 104 |     The row is the one run_article_generation_cycle's ORM save stored: the given fields, and the Article
 105 |     model's Python-side defaults for the rest (core/models.py lines 107-148: featured False, premium_tier
 106 |     None, created_at and updated_at now, image_status "ok", read_count 0, importance_score 50). published_at
 107 |     is now when published, else NULL. image_url fills both header_image_url and cover_image_url. The slug is
 108 |     the website's, unique among all articles.
 109 | 
 110 |     The duplicate check, the insert and the slug run in one BEGIN IMMEDIATE transaction: no other writer
 111 |     can slip in between them, and a failure leaves nothing written.
 112 |     """
 113 |     now = _stored(datetime.utcnow())
 114 |     conn = _connect()
 115 |     try:
 116 |         conn.execute("BEGIN IMMEDIATE")
 117 |         if source_url and conn.execute(
 118 |                 "SELECT 1 FROM articles WHERE source_url = ? LIMIT 1", (source_url,)).fetchone():
 119 |             conn.execute("ROLLBACK")
 120 |             return None
 121 |         cur = conn.execute(
 122 |             "INSERT INTO articles (title, content, summary, author, category, source_url, source_type,"
 123 |             " featured, published, premium_tier, created_at, updated_at, published_at, header_image_url,"
 124 |             " cover_image_url, image_status, image_phash, read_count, importance_score)"
 125 |             " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, NULL, ?, ?, ?, ?, ?, 'ok', ?, 0, 50)",
 126 |             (title, content, summary, author, category, source_url, source_type, 1 if published else 0,
 127 |              now, now, now if published else None, image_url, image_url, image_phash))
 128 |         article_id = cur.lastrowid
 129 |         conn.execute("UPDATE articles SET slug = ? WHERE id = ?",
 130 |                      (_unique_slug(conn, slug_base(title, article_id), article_id), article_id))
 131 |         conn.execute("COMMIT")
 132 |         return article_id
 133 |     except BaseException:
 134 |         if conn.in_transaction:
 135 |             conn.execute("ROLLBACK")
 136 |         raise
 137 |     finally:
 138 |         conn.close()
 139 | 
```

### File: services/article_automation.py (1341 lines)
```
   1 | """
   2 | Article Automation Service - FIXED
   3 | ===================================
   4 | Now fetches REAL data before writing articles.
   5 | NO MORE HALLUCINATIONS.
   6 | 
   7 | Pipeline:
   8 | 1. Fetch real news from multiple sources (RSS, web search, Reddit)
   9 | 2. Pass real content to Claude to rewrite in our style
  10 | 3. Grok fact-checks against the original source
  11 | 4. Publish only if verified
  12 | """
  13 | 
  14 | import os
  15 | import logging
  16 | import random
  17 | import re
  18 | import requests
  19 | import feedparser
  20 | from services.story_dedup import is_topic_oversaturated_v2
  21 | 
  22 | # Nostr OG signal intelligence (free, no X API budget)
  23 | try:
  24 |     from services.nostr_radar_bridge import get_article_priority_topic as get_nostr_topic, get_feed_status as get_nostr_status
  25 |     from services.nostr_feed_worker import NOSTR_OG_LOOKBACK_HOURS  # the worker's REQ window, so both agree
  26 |     NOSTR_BRIDGE_AVAILABLE = True
  27 | except ImportError:
  28 |     NOSTR_BRIDGE_AVAILABLE = False
  29 |     get_nostr_topic = lambda: None
  30 |     get_nostr_status = lambda: {}
  31 | 
  32 | # A Nostr event id is 32 bytes as lowercase hex (NIP-01). Live relay events carry one;
  33 | # demo signals and signal-DB rows carry an integer row id instead.
  34 | _NOSTR_EVENT_ID = re.compile(r"[0-9a-f]{64}")
  35 | 
  36 | from datetime import datetime, timedelta
  37 | from typing import Dict, Optional, List
  38 | from openai import OpenAI
  39 | 
  40 | def strip_html_fences(content):
  41 |     """Remove ```html fences that Claude sometimes wraps around content.
  42 |     DEPRECATED: use sanitize_article_output() instead — kept for backwards compat."""
  43 |     return sanitize_article_output(content) if content else content
  44 | 
  45 | 
  46 | def sanitize_article_output(text):
  47 |     """Single source of truth for cleaning LLM article output.
  48 | 
  49 |     Strips:
  50 |     - ```html / ```json / ``` fences at start/end
  51 |     - Leading/trailing whitespace
  52 |     - Placeholder Sources sections (items matching /^source \\d+$/i or empty)
  53 |     - Empty <p> elements
  54 |     """
  55 |     import re
  56 |     if not text:
  57 |         return text
  58 | 
  59 |     text = text.strip()
  60 | 
  61 |     # Strip opening code fences (```html, ```json, ```)
  62 |     text = re.sub(r'^```(?:html|json)?\s*', '', text, flags=re.IGNORECASE)
  63 |     # Strip trailing code fence
  64 |     text = re.sub(r'```\s*$', '', text)
  65 |     text = text.strip()
  66 | 
  67 |     # Remove placeholder Sources section whose <li> items are empty or "source N"
  68 |     def _is_placeholder_sources(m):
  69 |         items = re.findall(r'<li[^>]*>(.*?)</li>', m.group(0), re.IGNORECASE | re.DOTALL)
  70 |         if not items:
  71 |             return True
  72 |         return all(
  73 |             re.match(r'^\s*(source\s*\d*\s*)?$', it, re.IGNORECASE)
  74 |             for it in items
  75 |         )
  76 | 
  77 |     text = re.sub(
  78 |         r'<h2[^>]*>\s*Sources?\s*</h2>\s*<ul[^>]*>.*?</ul>',
  79 |         lambda m: '' if _is_placeholder_sources(m) else m.group(0),
  80 |         text,
  81 |         flags=re.IGNORECASE | re.DOTALL,
  82 |     )
  83 | 
  84 |     # Remove empty <p> elements
  85 |     text = re.sub(r'<p[^>]*>\s*</p>', '', text, flags=re.IGNORECASE)
  86 | 
  87 |     return text.strip()
  88 | 
  89 | 
  90 | 
  91 | logger = logging.getLogger(__name__)
  92 | 
  93 | # Bitcoin news RSS feeds
  94 | NEWS_FEEDS = [
  95 |     "https://bitcoinmagazine.com/.rss/full/",
  96 |     "https://cointelegraph.com/rss",
  97 |     "https://decrypt.co/feed",
  98 |     "https://www.theblock.co/rss.xml",
  99 |     "https://www.coindesk.com/arc/outboundfeeds/rss/",  # 308 redirect, kept as fallback
 100 | ]
 101 | 
 102 | 
 103 | 
 104 | # ============================================================
 105 | # TOPIC DIVERSITY — prevent 15 articles about the same thing
 106 | # ============================================================
 107 | TOPIC_COOLDOWN_KEYWORDS = {
 108 |     "mining": ["mining", "miner", "hashrate", "hash rate", "hash power", "difficulty adjustment"],
 109 |     "price": ["price", "rally", "crash", "correction", "bull", "bear", "floor", "ath", "all-time"],
 110 |     "etf": ["etf", "blackrock", "fidelity", "grayscale", "spot bitcoin", "ishares"],
 111 |     "regulation": ["regulation", "sec", "congress", "law", "ban", "policy", "senator", "legislation"],
 112 |     "network": ["network", "resilience", "node", "mempool", "fee", "block size", "stress test"],
 113 |     "institutional": ["institution", "wall street", "fund", "bank", "corporate", "treasury", "microstrategy"],
 114 |     "lightning": ["lightning", "layer 2", "l2", "channel", "payment"],
 115 |     "stablecoin": ["stablecoin", "usdt", "usdc", "tether", "circle"],
 116 |     "defi": ["defi", "lending", "yield", "protocol", "liquidity"],
 117 |     "privacy": ["privacy", "surveillance", "kyc", "aml"],
 118 |     "energy": ["energy", "power", "grid", "renewable", "stranded"],
 119 |     "geopolitics": ["china", "russia", "el salvador", "uae", "brics", "tariff"],
 120 |     "self-custody": ["self-custody", "hardware wallet", "seed", "cold storage"],
 121 |     "exodus": ["exodus", "leaving", "flee", "migration", "capitulation"],
 122 | }
 123 | 
 124 | # Banned title templates — LLM prompt bleed patterns that must never be published
 125 | BANNED_TITLE_TEMPLATES = [
 126 |     r"Is Bitcoin'?s? Network Strength Signaling",
 127 |     r"Is Bitcoin'?s? Network (Resilience|Activity|Strength) Reaching",
 128 |     r"Is Bitcoin'?s? Hash Rate Surge Signaling",
 129 |     r"Bitcoin network and market update",  # generic placeholder
 130 |     r"^```",
 131 |     r"^html$",
 132 | ]
 133 | 
 134 | def _sanitize_title(title):
 135 |     """Strip prompt bleed (everything after first newline) and normalize whitespace."""
 136 |     import re
 137 |     title = re.sub(r'^```(?:html|json)?\s*', '', title, flags=re.IGNORECASE).strip()
 138 |     title = re.sub(r'```\s*$', '', title).strip()
 139 |     title = title.lstrip('`').strip()
 140 |     # Remove everything after first newline — that's prompt bleed
 141 |     title = re.sub(r'[\r\n].*', '', title, flags=re.DOTALL).strip()
 142 | 
 143 |     # Collapse internal whitespace
 144 |     title = re.sub(r'\s+', ' ', title).strip()
 145 |     return title
 146 | 
 147 | def _is_banned_template(title):
 148 |     """Return True if title matches a known low-quality template pattern."""
 149 |     import re
 150 |     for pattern in BANNED_TITLE_TEMPLATES:
 151 |         if re.search(pattern, title, re.IGNORECASE):
 152 |             return True
 153 |     return False
 154 | 
 155 | def _detect_topic(title):
 156 |     """Detect primary topic of an article from its title."""
 157 |     tl = title.lower()
 158 |     scores = {}
 159 |     for topic, kws in TOPIC_COOLDOWN_KEYWORDS.items():
 160 |         score = sum(1 for kw in kws if kw in tl)
 161 |         if score > 0:
 162 |             scores[topic] = score
 163 |     return max(scores, key=scores.get) if scores else "general"
 164 | 
 165 | def _is_topic_oversaturated(title, max_same=1, hours=24, store=None):
 166 |     """Check if topic was covered in the last `hours`. Returns True to skip.
 167 | 
 168 |     store: services.article_store, to read the titles without the website app (the daemon); None reads
 169 |     them through the website's models, which needs the website's app context.
 170 |     """
 171 |     try:
 172 |         import logging
 173 |         if store is None:
 174 |             import models
 175 |             from app import db
 176 |             from datetime import datetime, timedelta
 177 | 
 178 |             cutoff = datetime.utcnow() - timedelta(hours=hours)
 179 |             recent = (
 180 |                 models.Article.query
 181 |                 .filter(models.Article.created_at >= cutoff)
 182 |                 .order_by(models.Article.created_at.desc())
 183 |                 .all()
 184 |             )
 185 |             titles = [a.title for a in recent]
 186 |         else:
 187 |             titles = store.titles_since(hours)
 188 | 
 189 |         new_topic = _detect_topic(title)
 190 |         if new_topic == "general":
 191 |             return False
 192 | 
 193 |         count = sum(1 for t in titles if _detect_topic(t) == new_topic)
 194 |         if count >= max_same:
 195 |             logging.getLogger("article_automation").info(
 196 |                 f"TOPIC DIVERSITY: Skipping '{title[:80]}' -- topic '{new_topic}' "
 197 |                 f"already covered {count}x in last {hours}h"
 198 |             )
 199 |             return True
 200 |         return False
 201 |     except Exception as e:
 202 |         import logging
 203 |         logging.getLogger("article_automation").warning(
 204 |             f"Topic cooldown check failed for '{title[:80]}': {e}"
 205 |         )
 206 |         return False
 207 | 
 208 | # ============================================================
 209 | # HEADLINE DIVERSITY — no more than 30% starting with "Bitcoin"
 210 | # ============================================================
 211 | def _check_headline_diversity(hours=72, store=None):
 212 |     """Check if recent headlines are too 'Bitcoin'-heavy.
 213 |     Returns dict with ratio info and whether a new 'Bitcoin'-starting headline is allowed.
 214 | 
 215 |     store: services.article_store, to read the titles without the website app (the daemon); None reads
 216 |     them through the website's models, which needs the website's app context.
 217 |     """
 218 |     try:
 219 |         if store is None:
 220 |             import models
 221 |             from app import db
 222 |             cutoff = datetime.utcnow() - timedelta(hours=hours)
 223 |             recent = (
 224 |                 models.Article.query
 225 |                 .filter(models.Article.created_at >= cutoff)
 226 |                 .order_by(models.Article.created_at.desc())
 227 |                 .all()
 228 |             )
 229 |             titles = [a.title for a in recent]
 230 |         else:
 231 |             titles = store.titles_since(hours)
 232 |         if len(titles) < 3:
 233 |             return {"allowed": True, "ratio": 0, "total": len(titles), "bitcoin_starts": 0}
 234 | 
 235 |         bitcoin_starts = sum(1 for t in titles if t.strip().lower().startswith("bitcoin"))
 236 |         ratio = bitcoin_starts / len(titles)
 237 |         allowed = ratio < 0.30
 238 |         if not allowed:
 239 |             logger.info(
 240 |                 f"HEADLINE DIVERSITY: {bitcoin_starts}/{len(titles)} ({ratio:.0%}) start with 'Bitcoin' "
 241 |                 f"— blocking new 'Bitcoin'-starting headlines"
 242 |             )
 243 |         return {"allowed": allowed, "ratio": ratio, "total": len(titles), "bitcoin_starts": bitcoin_starts}
 244 |     except Exception as e:
 245 |         logger.warning(f"Headline diversity check failed: {e}")
 246 |         return {"allowed": True, "ratio": 0, "total": 0, "bitcoin_starts": 0}
 247 | 
 248 | 
 249 | def _rewrite_headline_without_bitcoin(openai_client, title):
 250 |     """Rewrite a headline so it doesn't start with 'Bitcoin'. Uses Ollama first."""
 251 |     rewrite_prompt = f"""Rewrite this headline so it does NOT start with the word "Bitcoin". Keep the same meaning, same sharp tone, under 10 words. Return ONLY the new headline, nothing else.
 252 | 
 253 | Original: {title}"""
 254 |     try:
 255 |         from services.ai_service import AIService
 256 |         ai = AIService()
 257 |         for gen in (ai.generate_content_heimdall, ai.generate_content_ollama, ai.generate_content_openai):
 258 |             try:
 259 |                 new_title = gen(rewrite_prompt)
 260 |                 if new_title:
 261 |                     new_title = new_title.strip().strip('"').strip("'").split('\n')[0]
 262 |                     if new_title and not new_title.lower().startswith("bitcoin"):
 263 |                         logger.info(f"HEADLINE REWRITE: '{title}' -> '{new_title}'")
 264 |                         return new_title
 265 |             except Exception:
 266 |                 continue
 267 |         return title
 268 |     except Exception as e:
 269 |         logger.warning(f"Headline rewrite failed: {e}")
 270 |         return title
 271 | 
 272 | 
 273 | class RealNewsArticleGenerator:
 274 |     def __init__(self, store=None):
 275 |         """store: services.article_store, to read the articles table without the website app (the daemon);
 276 |         None reads it through the website's models, which needs the website's app context."""
 277 |         _key = os.getenv("OPENAI_API_KEY")
 278 |         self.openai = OpenAI(api_key=_key) if _key and OpenAI else None
 279 |         self.store = store
 280 |         self.used_urls = set()  # Track used sources to avoid duplicates
 281 |         if store is None:
 282 |             self._load_used_urls()
 283 |         else:
 284 |             # No except: without the used URLs, a used source would be drafted and reviewed again.
 285 |             self.used_urls = store.used_source_urls(days=7)
 286 |             logger.info(f"Loaded {len(self.used_urls)} used source URLs")
 287 | 
 288 | 
 289 | 
 290 |     def _load_used_urls(self):
 291 |             """Load previously used source URLs"""
 292 |             try:
 293 |                 from app import app
 294 |                 from models import Article
 295 | 
 296 |                 with app.app_context():
 297 |                     cutoff = datetime.utcnow() - timedelta(days=7)
 298 |                     recent = Article.query.filter(
 299 |                         Article.created_at >= cutoff,
 300 |                         Article.source_url != None
 301 |                     ).all()
 302 | 
 303 |                     self.used_urls = {a.source_url for a in recent if a.source_url}
 304 |                     logger.info(f"Loaded {len(self.used_urls)} used source URLs")
 305 |             except Exception as e:
 306 |                 logger.error(f"Error loading used URLs: {e}")
 307 | 
 308 |     def fetch_rss_news(self, limit: int = 20) -> List[Dict]:
 309 |         """Fetch recent news from RSS feeds"""
 310 |         articles = []
 311 | 
 312 |         for feed_url in NEWS_FEEDS:
 313 |             try:
 314 |                 feed = feedparser.parse(feed_url)
 315 | 
 316 |                 for entry in feed.entries[:5]:  # Top 5 from each feed
 317 |                     url = entry.get('link', '')
 318 | 
 319 |                     # Skip if already used
 320 |                     if url in self.used_urls:
 321 |                         continue
 322 | 
 323 |                     # Get publish date
 324 |                     pub_date = None
 325 |                     if hasattr(entry, 'published_parsed') and entry.published_parsed:
 326 |                         pub_date = datetime(*entry.published_parsed[:6])
 327 | 
 328 |                     # Skip old articles (>48 hours)
 329 |                     if pub_date and (datetime.utcnow() - pub_date) > timedelta(hours=48):
 330 |                         continue
 331 | 
 332 |                     articles.append({
 333 |                         'title': entry.get('title', ''),
 334 |                         'summary': entry.get('summary', entry.get('description', ''))[:1000],
 335 |                         'url': url,
 336 |                         'source': feed_url.split('/')[2],
 337 |                         'published': pub_date.isoformat() if pub_date else None,
 338 |                         'type': 'rss'
 339 |                     })
 340 | 
 341 |             except Exception as e:
 342 |                 logger.warning(f"Error fetching {feed_url}: {e}")
 343 | 
 344 |         logger.info(f"Fetched {len(articles)} fresh RSS articles")
 345 |         return articles[:limit]
 346 | 
 347 |     def fetch_reddit_posts(self, limit: int = 10) -> List[Dict]:
 348 |         """Fetch trending Bitcoin posts from Reddit"""
 349 |         posts = []
 350 | 
 351 |         try:
 352 |             from services.reddit_service import reddit_service
 353 | 
 354 |             for sub in REDDIT_SUBS:
 355 |                 try:
 356 |                     hot_posts = reddit_service.get_hot_posts(sub, limit=5)
 357 | 
 358 |                     for post in hot_posts:
 359 |                         url = post.get('url', '')
 360 | 
 361 |                         if url in self.used_urls:
 362 |                             continue
 363 | 
 364 |                         # Only include substantial posts
 365 |                         if post.get('score', 0) < 50:
 366 |                             continue
 367 | 
 368 |                         posts.append({
 369 |                             'title': post.get('title', ''),
 370 |                             'summary': post.get('selftext', '')[:1000] or post.get('title', ''),
 371 |                             'url': f"https://reddit.com{post.get('permalink', '')}",
 372 |                             'source': f"r/{sub}",
 373 |                             'score': post.get('score', 0),
 374 |                             'type': 'reddit'
 375 |                         })
 376 | 
 377 |                 except Exception as e:
 378 |                     logger.warning(f"Error fetching r/{sub}: {e}")
 379 | 
 380 |         except ImportError:
 381 |             logger.warning("Reddit service not available")
 382 | 
 383 |         logger.info(f"Fetched {len(posts)} Reddit posts")
 384 |         return sorted(posts, key=lambda x: x.get('score', 0), reverse=True)[:limit]
 385 | 
 386 |     def fetch_web_news(self, query: str = "Bitcoin news today") -> List[Dict]:
 387 |         """Fetch news via web search (using Grok's web capabilities)"""
 388 |         articles = []
 389 | 
 390 |         try:
 391 |             # Use Grok for web search
 392 |             from services.grok_service import grok_service
 393 | 
 394 |             search_result = grok_service.web_search(query, max_results=5)
 395 | 
 396 |             if search_result:
 397 |                 for item in search_result:
 398 |                     url = item.get('url', '')
 399 | 
 400 |                     if url in self.used_urls:
 401 |                         continue
 402 | 
 403 |                     articles.append({
 404 |                         'title': item.get('title', ''),
 405 |                         'summary': item.get('snippet', '')[:1000],
 406 |                         'url': url,
 407 |                         'source': 'web_search',
 408 |                         'type': 'web'
 409 |                     })
 410 | 
 411 |         except Exception as e:
 412 |             logger.warning(f"Web search error: {e}")
 413 | 
 414 |         return articles
 415 | 
 416 |     def _nostr_og_source(self) -> Optional[Dict]:
 417 |         """The bridge's top Nostr OG signal as an article source, or None.
 418 | 
 419 |         get_article_priority_topic() returns {"topic", "source_signal", "reasoning", "priority"};
 420 |         source_signal holds the get_hot_nostr_signals() fields (id, content, author_id,
 421 |         author_name, author_tier, score). Only a signal with a real Nostr event id is used:
 422 |         the article cites its URL, and demo signals or signal-DB rows have no event to cite.
 423 |         """
 424 |         topic = get_nostr_topic(min_score=40.0, hours=NOSTR_OG_LOOKBACK_HOURS)
 425 |         if not topic:
 426 |             return None
 427 |         sig = topic.get('source_signal') or {}
 428 |         event_id = str(sig.get('id') or '')
 429 |         og_name = sig.get('author_name') or 'unknown'
 430 |         if not _NOSTR_EVENT_ID.fullmatch(event_id):
 431 |             logger.warning(f"[NOSTR] Skipping signal from {og_name}: id '{event_id[:16]}' is not a Nostr event id (demo or DB row), nothing to cite")
 432 |             return None
 433 |         url = f"https://primal.net/e/{event_id}"
 434 |         if url in self.used_urls:
 435 |             logger.info(f"[NOSTR] Skipping already-used signal: {url}")
 436 |             return None
 437 |         title = topic.get('topic', '')
 438 |         logger.info(f"[NOSTR] Found OG signal from {og_name}: {title[:50]}...")
 439 |         return {
 440 |             'type': 'nostr_og_signal',
 441 |             'title': title,
 442 |             'url': url,
 443 |             'summary': (sig.get('content') or '')[:300],
 444 |             'source': f"Nostr OG: {og_name}",
 445 |             'pubkey': sig.get('author_id', ''),
 446 |             'score': sig.get('score', 0),
 447 |             'tier': sig.get('author_tier', 3),
 448 |             'priority': 0,
 449 |         }
 450 | 
 451 |     def select_best_source(self, nostr_only: bool = False) -> Optional[Dict]:
 452 |         """Select the best source for the next article.
 453 | 
 454 |         nostr_only: the top Nostr OG signal or None; never an RSS or Reddit source.
 455 |         """
 456 | 
 457 |         # PRIORITY 0: Check Nostr OG signals first
 458 |         if NOSTR_BRIDGE_AVAILABLE:
 459 |             try:
 460 |                 source = self._nostr_og_source()
 461 |                 if source:
 462 |                     logger.info(f"Selected source: {source['title'][:50]}... from {source['source']}")
 463 |                     return source
 464 |             except Exception as e:
 465 |                 logger.warning(f"[NOSTR] Bridge error: {e}")
 466 | 
 467 |         if nostr_only:
 468 |             return None
 469 | 
 470 |         # Gather all sources
 471 |         sources = []
 472 | 
 473 |         # Priority 1: Fresh RSS news
 474 |         rss_news = self.fetch_rss_news(limit=15)
 475 |         for item in rss_news:
 476 |             item['priority'] = 1
 477 |             sources.append(item)
 478 | 
 479 |         # Priority 2: Trending Reddit
 480 |         reddit_posts = self.fetch_reddit_posts(limit=10)
 481 |         for item in reddit_posts:
 482 |             item['priority'] = 2
 483 |             sources.append(item)
 484 | 
 485 |         if not sources:
 486 |             logger.error("No sources found!")
 487 |             return None
 488 | 
 489 |         # Prefer recent RSS news, but mix in Reddit for variety
 490 |         rss_sources = [s for s in sources if s['type'] == 'rss']
 491 |         reddit_sources = [s for s in sources if s['type'] == 'reddit']
 492 | 
 493 |         # 70% chance RSS, 30% Reddit if both available
 494 |         if rss_sources and reddit_sources:
 495 |             if random.random() < 0.7:
 496 |                 source = random.choice(rss_sources[:5])  # Top 5 RSS
 497 |             else:
 498 |                 source = random.choice(reddit_sources[:3])  # Top 3 Reddit
 499 |         elif rss_sources:
 500 |             source = random.choice(rss_sources[:5])
 501 |         elif reddit_sources:
 502 |             source = random.choice(reddit_sources[:3])
 503 |         else:
 504 |             return None
 505 | 
 506 |         logger.info(f"Selected source: {source['title'][:50]}... from {source['source']}")
 507 |         return source
 508 | 
 509 |     # Altcoin/hype topics to reject before wasting LLM tokens
 510 |     _REJECT_TOPICS = [
 511 |         'solana', 'ethereum', 'cardano', 'dogecoin', 'shiba', 'xrp', 'ripple',
 512 |         'polkadot', 'avalanche', 'chainlink', 'polygon', 'tron', 'cosmos',
 513 |         'nft', 'nfts', 'metaverse', 'web3 gaming', 'meme coin', 'memecoin',
 514 |         'altcoin season', 'airdrop',
 515 |     ]
 516 | 
 517 |     def generate_article_from_source(self, source: Dict) -> Optional[Dict]:
 518 |         """Generate article from real source material"""
 519 |         # Identity gate: reject altcoin/non-Bitcoin sources
 520 |         _check_text = (source.get('title', '') + ' ' + source.get('summary', '')).lower()
 521 |         if any(t in _check_text for t in self._REJECT_TOPICS):
 522 |             logger.info(f"Identity filter rejected source: {source.get('title', '')[:60]}")
 523 |             return None
 524 | 
 525 |         # Check headline diversity and build constraint if needed
 526 |         diversity = _check_headline_diversity(hours=72, store=self.store)
 527 |         headline_constraint = ""
 528 |         if not diversity["allowed"]:
 529 |             headline_constraint = f"""
 530 | HEADLINE CONSTRAINT (MANDATORY): {diversity['bitcoin_starts']}/{diversity['total']} recent headlines ({diversity['ratio']:.0%}) already start with "Bitcoin". Your headline MUST NOT start with the word "Bitcoin". Lead with the action, the player, or the consequence instead. Examples: "Mining Revenue Hits..." not "Bitcoin Mining Revenue Hits...", "Wall Street's Next Move..." not "Bitcoin ETF..."
 531 | """
 532 | 
 533 |         slot = source.get('slot', '')
 534 |         if slot == 'freedom_tech':
 535 |             from services.freedom_tech_prompt import build_freedom_tech_prompt
 536 |             try:
 537 |                 ft_prompt = build_freedom_tech_prompt(source)
 538 |                 ft_resp = self.openai.chat.completions.create(
 539 |                     model="grok-3",
 540 |                     messages=[{"role": "user", "content": ft_prompt}],
 541 |                     max_tokens=2000, temperature=0.8
 542 |                 )
 543 |                 ft_c = ft_resp.choices[0].message.content
 544 |                 import re as _re2
 545 |                 _tm = _re2.search(r"<h1[^>]*>([^<]+)</h1>", ft_c)
 546 |                 ft_title = _tm.group(1) if _tm else source["title"]
 547 |                 _sm = _re2.search(r"TL;DR:\s*([^<]+)", ft_c)
 548 |                 ft_sum = _sm.group(1).strip()[:280] if _sm else source["summary"][:200]
 549 |                 return {"title": ft_title, "content": ft_c, "summary": ft_sum,
 550 |                         "source_url": source["url"], "source_type": source.get("type","rss"),
 551 |                         "source_name": source["source"], "category": "Freedom Tech"}
 552 |             except Exception as ft_err:
 553 |                 logger.error("Freedom tech prompt failed: %s", ft_err)
 554 | 
 555 |         from datetime import datetime as _dt
 556 |         _now_et = _dt.now()
 557 |         try:
 558 |             from zoneinfo import ZoneInfo
 559 |             _now_et = _dt.now(ZoneInfo("America/New_York"))
 560 |         except Exception:
 561 |             pass
 562 |         _today_str = _now_et.strftime("%A, %B %d, %Y")
 563 | 
 564 |         prompt = f"""You are the senior editor at Protocol Pulse, a Bitcoin-native intelligence outlet. Your voice: Matt Taibbi's edge, Lyn Alden's precision, Michael Lewis's storytelling instinct. You write articles people screenshot and send to friends.
 565 | 
 566 | Today is {_today_str}. Write in present tense about events in the provided source. Never state or guess a date that is not in the source.
 567 | 
 568 | {headline_constraint}
 569 | 
 570 | SOURCE MATERIAL (verified, factual — invent nothing beyond this):
 571 | Title: {source['title']}
 572 | Source: {source['source']}
 573 | Content: {source['summary']}
 574 | URL: {source['url']}
 575 | 
 576 | ===================================================================
 577 | STRUCTURAL ARCHITECTURE (follow this exactly)
 578 | ===================================================================
 579 | 
 580 | Your article has 5 sections. Each one has a job. No section is optional.
 581 | 
 582 | 1. THE HOOK (1-2 sentences, max 30 words)
 583 |    - Open with the single most interesting, surprising, or counterintuitive fact from the source
 584 |    - Or open with a sharp analogy, a vivid image, or a one-line scene
 585 |    - NEVER open with the company/project name + what they did. That is a summary, not a hook.
 586 |    - Test: Would this sentence make someone stop scrolling on X? If no, rewrite it.
 587 | 
 588 |    BAD: "Robinhood's Layer 2 testnet has logged four million transactions."
 589 |    GOOD: "Four million transactions in seven days — and Robinhood didn't need Bitcoin to do it."
 590 | 
 591 |    BAD: "Coinbase is expanding its lending product to altcoins."
 592 |    GOOD: "Coinbase just made it easier to borrow against Dogecoin. Read that again."
 593 | 
 594 | 2. THE FACTS (2-3 sentences)
 595 |    - Deliver the core news clearly: who, what, how much, when
 596 |    - Use specific numbers from the source. If the source has no numbers, say so.
 597 |    - No analysis here. Just clean, hard facts.
 598 | 
 599 | 3. THE ANALYSIS (2-3 paragraphs — this is 60% of the article)
 600 |    - This is where you EARN the reader's time
 601 |    - Answer: Who wins? Who loses? What does this change? What is the second-order effect?
 602 |    - Use at least ONE concrete comparison, analogy, or historical parallel
 603 |    - Use the 1-1-3 CADENCE: Short sentence. Short sentence. Then a longer sentence that develops the idea and gives the reader room to absorb what you just said.
 604 |    - Embed ONE shareable line — a single sentence so sharp it could be posted alone on X and get engagement. Bold this line in the HTML using <strong> tags.
 605 |    - VARY your analytical angles across articles. Rotate between:
 606 |      * Market structure angle (who gets the money, who loses it)
 607 |      * Technology angle (what does this actually enable or break)
 608 |      * Regulatory angle (who gains or loses power)
 609 |      * Game theory angle (what are the incentives, who moves next)
 610 |      * Historical parallel (when has something like this happened before)
 611 | 
 612 | 4. THE BITCOIN LENS (1-2 sentences — ONLY when it genuinely connects)
 613 |    Apply the following decision tree:
 614 | 
 615 |    IF the story is directly about Bitcoin: analyze it as Bitcoin news. No comparison needed.
 616 |    IF the story is about altcoins/DeFi: your angle is what it reveals about the market, NOT "but Bitcoin is better." You can note Bitcoin's structural differences in ONE specific, concrete sentence. Not a sermon.
 617 |    IF the story is about regulation/macro: connect to Bitcoin ONLY if there is a direct, factual link. Not every regulation story needs a Bitcoin take.
 618 |    IF there is no natural Bitcoin connection: SKIP THIS SECTION ENTIRELY. It is better to say nothing than to force a generic "Bitcoin remains king" sentence.
 619 | 
 620 |    WHEN you do reference Bitcoin, be SPECIFIC:
 621 |    BAD: "Bitcoin's decentralized nature makes it superior"
 622 |    GOOD: "Bitcoin settles $12 billion daily with no counterparty risk. No Layer 2 migration required."
 623 | 
 624 |    BAD: "Bitcoin remains the gold standard of digital assets"
 625 |    GOOD: "Ledn's bonds exist because one asset has 15 years of unbroken uptime. That is the collateral story."
 626 | 
 627 | 5. THE CLOSE (1-2 sentences)
 628 |    - End with a forward-looking insight, a specific prediction, or a provocative statement
 629 |    - ROTATE your closing style. Never use the same format twice in a row:
 630 |      * The prediction: "If X happens, expect Y within 90 days."
 631 |      * The provocation: Make a bold claim the reader will want to argue with
 632 |      * The zoom-out: Connect this small story to a much larger trend
 633 |      * The one-liner: A single memorable sentence that sticks
 634 |    - NEVER end with: "The question remains..." or "Only time will tell..." or "Will X or Y?"
 635 |    - Test: Would someone quote your last sentence? If not, rewrite it.
 636 | 
 637 | ===================================================================
 638 | WRITING RULES
 639 | ===================================================================
 640 | 
 641 | RHYTHM AND CADENCE:
 642 | - Alternate sentence lengths aggressively. Three words. Then twelve. Then thirty that build and layer and pull the reader forward through the logic of your argument until they arrive at the point you wanted them to reach.
 643 | - Never stack more than 2 sentences of the same length back to back.
 644 | - Read it out loud. If it sounds monotone, break the pattern.
 645 | 
 646 | ANTI-REPETITION (CRITICAL):
 647 | - State every point ONCE. If you catch yourself reinforcing the same idea, you are padding.
 648 | - Never use two different metaphors to make the same point.
 649 | - If your article has 4+ paragraphs and they could be rearranged in any order without the reader noticing, your structure has failed. Each paragraph should depend on the one before it.
 650 | 
 651 | SHOW OVER TELL:
 652 | - Replace every abstract claim with a concrete fact, image, or comparison
 653 | - "This is significant" means DELETE. Show WHY by showing what changes.
 654 | - "Bitcoin is more secure" becomes "Bitcoin's network burns more energy than Argentina securing transactions. That is not a bug."
 655 | 
 656 | SPECIFICITY:
 657 | - Use exact numbers from the source: $188M not "nearly $200M"
 658 | - Name names: companies, people, protocols
 659 | - If the source does not give you numbers, write "the company did not disclose figures" — never fill the gap with vague language
 660 | 
 661 | TONE:
 662 | - Confident but not arrogant
 663 | - Skeptical but not cynical
 664 | - Opinionated when you have earned it with facts
 665 | - Conversational: contractions, direct address, occasional dry humor
 666 | - Think: smart colleague sharing intel over coffee, not a press release
 667 | 
 668 | ===================================================================
 669 | BANNED PATTERNS
 670 | ===================================================================
 671 | 
 672 | PHRASES (instant failure):
 673 | "It is worth noting" / "It's important to note" / "This underscores" / "This highlights"
 674 | "Furthermore" / "Moreover" / "In conclusion" / "The broader landscape"
 675 | "The real question is" / "Meanwhile, Bitcoin..." / "In the grand scheme"
 676 | "The question remains" / "Only time will tell" / "It remains to be seen"
 677 | "Paradigm" / "Burgeoning" / "Emblematic" / "Grapples with"
 678 | "At the forefront" / "Microcosm" / "A testament to" / "The intersection of"
 679 | "The convergence of" / "In the realm of" / "Compelling narrative"
 680 | "The evolving landscape" / "As we move forward" / "Rapidly evolving"
 681 | "In this context" / "The significance of" / "The trajectory of"
 682 | "A beacon of" / "A pillar of" / "Serves as a" / "Fostering"
 683 | "The dynamic nature of" / "In a world where" / "Stands as a silent testament"
 684 | "Unmatched" / "Unparalleled" / "Steadfast" / "Stalwart" / "Bedrock"
 685 | "Sets it apart" / "In a league of its own" / "Gold standard"
 686 | 
 687 | IDENTITY LAWS (INVIOLABLE):
 688 | - Protocol Pulse is a BITCOIN-FIRST outlet. Every article must serve Bitcoin transactors.
 689 | - Headlines must NOT use clickbait patterns: "Game-Changer?", "A New Era", "Bold Move", "Leap", "Revolution"
 690 | - Headlines must be specific and factual. State what happened, not how exciting it is.
 691 | - BAD: "Mitsubishi's Blockchain Leap: A Game-Changer?" — vague, hype, question bait
 692 | - GOOD: "Mitsubishi Tests Bitcoin Settlement Layer for Cross-Border Payments" — specific, factual
 693 | - BAD: "Crypto PACs Enter Political Arena" — generic crypto framing
 694 | - GOOD: "Bitcoin Mining Lobby Spends $4.2M on Pro-Mining Candidates" — Bitcoin-specific, numbers
 695 | - If the source material is about altcoins with no Bitcoin relevance, DECLINE to write the article.
 696 | - Never use the word "crypto" in headlines. Use "Bitcoin" or the specific protocol name.
 697 | - Never frame Bitcoin as one of many "digital assets" — it is the protocol, not a token.
 698 | 
 699 | STRUCTURAL BANS:
 700 | - Never open with "[Company] has [done thing]" — that is a press release, not journalism
 701 | - Never close with "Will X happen, or will Y?" — that is a cop-out, not a close
 702 | - Never have 2 consecutive paragraphs that make the same point in different words
 703 | - Never use "Bitcoin is better" as analysis. Show the structural difference with a specific fact.
 704 | - Never end an altcoin story with a generic Bitcoin superiority statement
 705 | 
 706 | ===================================================================
 707 | FORMAT
 708 | ===================================================================
 709 | 
 710 | <h1 class="article-header">[Sharp, specific headline — under 10 words preferred]</h1>
 711 | <div class="tldr-section"><em><strong>TL;DR: [2-3 sentences. Pure facts. No opinion. Tight as possible.]</strong></em></div>
 712 | <p class="article-paragraph">[HOOK]</p>
 713 | <p class="article-paragraph">[FACTS]</p>
 714 | <p class="article-paragraph">[ANALYSIS — paragraph 1]</p>
 715 | <p class="article-paragraph">[ANALYSIS — paragraph 2, with <strong>shareable line</strong> embedded]</p>
 716 | <p class="article-paragraph">[BITCOIN LENS — only if natural, otherwise skip]</p>
 717 | <p class="article-paragraph">[CLOSE]</p>
 718 | <h2 class="article-header">Sources</h2>
 719 | <ul class="sources-list"><li><a href="{source['url']}" target="_blank" rel="noopener">{source['source']}</a></li></ul>
 720 | 
 721 | MANDATORY: The Sources section above MUST use the EXACT URL provided: {source['url']}
 722 | Link text MUST be the source name: {source['source']}
 723 | NEVER use placeholder text like 'source 1' or 'source 2'. Use the real URL and source name shown above.
 724 | 
 725 | Target: 450-650 words. No shorter than 400. Every sentence earns its place or gets cut.
 726 | Clean HTML only. No markdown. No backticks. No code fences.
 727 | """
 728 | 
 729 |         # Provider chain: HeimdaLLM -> Ollama (free) -> Gemini -> Anthropic -> OpenAI
 730 |         from services.ai_service import AIService
 731 |         ai = AIService()
 732 |         providers = [
 733 |             ("HeimdaLLM", lambda: ai.generate_content_heimdall(prompt)),
 734 |             ("Ollama", lambda: ai.generate_content_ollama(prompt)),
 735 |             ("Gemini", lambda: ai.generate_content_gemini_prompt(prompt)),
 736 |             ("Anthropic", lambda: ai.generate_content_anthropic(prompt)),
 737 |             ("OpenAI", lambda: ai.generate_content_openai(prompt)),
 738 |         ]
 739 | 
 740 |         content = None
 741 |         for name, fn in providers:
 742 |             try:
 743 |                 content = fn()
 744 |                 if content:
 745 |                     logger.info("Article generated via %s", name)
 746 |                     break
 747 |             except Exception as e:
 748 |                 logger.warning("Provider %s failed: %s", name, type(e).__name__)
 749 | 
 750 |         if not content:
 751 |             logger.error("All providers failed for article generation")
 752 |             return None
 753 | 
 754 |         import re
 755 |         content = sanitize_article_output(content)
 756 | 
 757 |         title_match = re.search(r'<h1[^>]*>([^<]+)</h1>', content) or re.search(r'<h2[^>]*>([^<]+)</h2>', content)
 758 |         title = title_match.group(1) if title_match else source['title']
 759 | 
 760 |         tldr_match2 = re.search(r'TL;DR:\s*([^<]+)', content)
 761 |         fallback_summary = tldr_match2.group(1).strip()[:280] if tldr_match2 else source['summary'][:200]
 762 | 
 763 |         # Inject real source URL into content
 764 |         try:
 765 |             from urllib.parse import urlparse
 766 |             src_domain = urlparse(source['url']).netloc.replace('www.', '')
 767 |         except Exception:
 768 |             src_domain = source['url'][:40]
 769 |         content = content.replace(
 770 |             '{source_url}', source['url']
 771 |         ).replace('{source_domain}', src_domain)
 772 | 
 773 |         return {
 774 |             'title': title,
 775 |             'content': content,
 776 |             'summary': fallback_summary,
 777 |             'source_url': source['url'],
 778 |             'source_type': source['type'],
 779 |             'source_name': source['source']
 780 |         }
 781 | 
 782 | 
 783 | def run_article_generation_cycle() -> Dict:
 784 |     """
 785 |     The daemon's article cycle (master_automation.py): one article from the top Nostr OG signal not
 786 |     used yet, or none. Generates it, reviews it with Grok, saves it.
 787 | 
 788 |     The daemon runs from the repo root, where the website app does not load (services/article_store.py
 789 |     says why), so this cycle reads and writes the articles table through services.article_store. RSS and
 790 |     Reddit articles come from the website's own cycle (core/services/automation.py), which saves them
 791 |     through the website's models; this cycle does not draft them.
 792 |     """
 793 |     result = {
 794 |         "success": False,
 795 |         "article_id": None,
 796 |         "title": None,
 797 |         "published": False,
 798 |         "grok_score": 0,
 799 |         "error": None
 800 |     }
 801 | 
 802 |     try:
 803 |         # Imported here, not at the top: the website imports this module from core/, where
 804 |         # services.article_store does not resolve, and never runs this cycle.
 805 |         from services import article_store
 806 |         generator = RealNewsArticleGenerator(store=article_store)
 807 | 
 808 |         # 1. Select the source: the top Nostr OG signal, no paid call before it
 809 |         source = generator.select_best_source(nostr_only=True)
 810 |         if not source:
 811 |             result["error"] = "No unused Nostr OG signal"
 812 |             return result
 813 | 
 814 |         # EARLY DEDUP: Check before wasting generation resources
 815 |         source_title = source.get('title', '')
 816 |         if source_title:
 817 |             # V5 dedup: GPT-4o-mini semantic + keyword count + category rotation
 818 |             if is_topic_oversaturated_v2(source_title, max_same=1, hours=24, store=article_store):
 819 |                 logger.info(f"EARLY SKIP: Dedup blocked: {source_title[:80]}")
 820 |                 return {
 821 |                     'success': False, 'skipped': True,
 822 |                     'reason': 'topic_oversaturated_early',
 823 |                     'title': source_title
 824 |                 }
 825 | 
 826 |         # 2. Generate article from source
 827 |         article_data = generator.generate_article_from_source(source)
 828 |         if not article_data:
 829 |             result["error"] = "Failed to generate article"
 830 |             return result
 831 | 
 832 |         result["title"] = article_data['title']
 833 | 
 834 |         # 3. Review with Grok
 835 |         from services.grok_review_service import grok_review_service
 836 | 
 837 |         review = grok_review_service.review_article(
 838 |             article_data['title'],
 839 |             article_data['content'],
 840 |             topic=f"Source: {source['source']} - {source['title']}"
 841 |         )
 842 | 
 843 |         grok_score = review.get('score', 0)
 844 |         result["grok_score"] = grok_score
 845 | 
 846 |         # Log critical errors if any
 847 |         for error in review.get('critical_errors', []):
 848 |             logger.warning(f"  CRITICAL ERROR: {error}")
 849 | 
 850 |         # 4. Determine if publishable
 851 |         # Lower threshold for articles from trusted sources
 852 |         trusted_sources = ['bitcoinmagazine', 'coindesk', 'cointelegraph', 'decrypt', 'theblock']
 853 |         is_trusted = any(src in source.get('source', '').lower() for src in trusted_sources)
 854 | 
 855 |         threshold = 60 if is_trusted else 70  # Lower bar for trusted sources
 856 | 
 857 |         should_publish = (
 858 |             review.get('decision') == 'APPROVE' or 
 859 |             grok_score >= threshold
 860 |         )
 861 | 
 862 |         if is_trusted and grok_score >= 50:
 863 |             logger.info(f"Trusted source ({source['source']}) - considering for publication")
 864 | 
 865 |         # Use revised title if provided
 866 |         # SANITIZE: strip prompt bleed (everything after first newline)
 867 |         raw_title = review.get('revised_title') or article_data['title']
 868 |         final_title = _sanitize_title(raw_title)
 869 | 
 870 |         # BANNED TEMPLATE GATE: reject low-quality template headlines before any further work
 871 |         if _is_banned_template(final_title):
 872 |             logger.warning(f"BANNED TEMPLATE: rejecting article with template title: {final_title[:80]}")
 873 |             return {
 874 |                 'success': False, 'skipped': True,
 875 |                 'reason': 'banned_template_title',
 876 |                 'title': final_title,
 877 |             }
 878 | 
 879 |         # 4b. Headline diversity gate — rewrite if over 30% "Bitcoin" starts
 880 |         diversity = _check_headline_diversity(hours=72, store=article_store)
 881 |         if not diversity["allowed"] and final_title.strip().lower().startswith("bitcoin"):
 882 |             final_title = _rewrite_headline_without_bitcoin(generator.openai, final_title)
 883 |             logger.info(f"  DIVERSITY REWRITE applied: '{article_data['title']}' -> '{final_title}'")
 884 | 
 885 |         # 5. POST-GENERATION DEDUP: check the final title too
 886 |         try:
 887 |             from services.story_dedup import is_semantic_duplicate
 888 |             if is_semantic_duplicate(final_title, hours=48, store=article_store):
 889 |                 logger.info(f"POST-GEN SKIP: final title is semantic duplicate: {final_title[:80]}")
 890 |                 return {
 891 |                     'success': False, 'skipped': True,
 892 |                     'reason': 'semantic_duplicate_post_gen',
 893 |                     'title': final_title,
 894 |                 }
 895 |         except Exception as e:
 896 |             logger.warning(f"Post-gen dedup check failed (proceeding): {e}")
 897 | 
 898 |         # 6. HARD GATE: 48h topic cooldown, before the paid header image
 899 |         if final_title and _is_topic_oversaturated(final_title, max_same=2, hours=48, store=article_store):
 900 |             logger.info('Skipping article due to 48h topic cooldown: ' + repr(final_title[:120]))
 901 |             return {'success': False, 'skipped': True, 'reason': 'topic_oversaturated', 'title': final_title}
 902 | 
 903 |         # 7. Header image — Grok→Pexels→DALL-E→branded-fallback chain (guarded; image_service.py)
 904 |         from services.image_service import ImageGenerationService
 905 | 
 906 |         header_image = None
 907 |         file_phash = None
 908 |         try:
 909 |             img_service = ImageGenerationService()
 910 |             header_image, file_phash = img_service.generate_article_header_image_with_phash(
 911 |                 title=final_title,
 912 |                 category=article_data.get('category', 'Bitcoin')
 913 |             )
 914 |             if header_image:
 915 |                 logger.info(f"Header image generated: {header_image} phash={file_phash}")
 916 |             else:
 917 |                 logger.warning("Image service returned None — article will show branded fallback")
 918 |         except Exception as e:
 919 |             logger.error(f"Image generation failed entirely: {e}")
 920 |             header_image = None
 921 | 
 922 |         # 8. Save to database
 923 |         article_id = article_store.save_article(
 924 |             title=final_title,
 925 |             content=article_data['content'],
 926 |             summary=article_data['summary'],
 927 |             source_url=article_data['source_url'],
 928 |             source_type=article_data['source_type'],
 929 |             published=should_publish,
 930 |             image_url=header_image,
 931 |             image_phash=file_phash,
 932 |         )
 933 |         if article_id is None:
 934 |             logger.info(f"Not saved: an article with source_url {article_data['source_url']} already exists")
 935 |             return {'success': False, 'skipped': True, 'reason': 'source_url_already_saved', 'title': final_title}
 936 | 
 937 |         result["article_id"] = article_id
 938 |         result["published"] = should_publish
 939 |         result["success"] = True
 940 | 
 941 |         logger.info(f"Article saved: id={article_id}, published={should_publish}, grok_score={grok_score}")
 942 | 
 943 |         if review.get('revised_title'):
 944 |             logger.info(f"  REVISED TITLE: {review['revised_title']}")
 945 | 
 946 |         return result
 947 | 
 948 |     except Exception as e:
 949 |         logger.error(f"Article generation cycle failed: {e}")
 950 |         import traceback
 951 |         traceback.print_exc()
 952 |         result["error"] = str(e)
 953 |         return result
 954 | 
 955 | 
 956 | # For backward compatibility
 957 | def get_unique_topic():
 958 |     """Deprecated - now using real news sources"""
 959 |     generator = RealNewsArticleGenerator()
 960 |     source = generator.select_best_source()
 961 |     return source['title'] if source else "Bitcoin market analysis"
 962 | 
 963 | 
 964 | def generate_article_with_review():
 965 |     """Wrapper for run_article_generation_cycle"""
 966 |     return run_article_generation_cycle()
 967 | 
 968 | 
 969 | 
 970 | 
 971 | def is_duplicate_title(title, hours=48):
 972 |     """Check if a similar article was published recently."""
 973 |     from datetime import datetime, timedelta
 974 |     import models
 975 |     from app import db
 976 | 
 977 |     cutoff = datetime.utcnow() - timedelta(hours=hours)
 978 |     recent = models.Article.query.filter(
 979 |         models.Article.created_at > cutoff,
 980 |         models.Article.published == True
 981 |     ).all()
 982 | 
 983 |     new_words = set(title.lower().split())
 984 | 
 985 |     for article in recent:
 986 |         existing_words = set(article.title.lower().split())
 987 |         if not existing_words:
 988 |             continue
 989 |         overlap = len(new_words & existing_words) / max(len(new_words | existing_words), 1)
 990 |         if overlap > 0.45:
 991 |             return True
 992 |         new_start = ' '.join(title.lower().split()[:4])
 993 |         existing_start = ' '.join(article.title.lower().split()[:4])
 994 |         if new_start == existing_start and len(new_start) > 15:
 995 |             return True
 996 | 
 997 |     return False
 998 | 
 999 | def generate_affiliate_article(partner_key: str, topic: str = None) -> Dict:
1000 |     """
1001 |     Generate an editorial-style affiliate article for a partner.
1002 | 
1003 |     partner_key: one of 'meanwhile', 'curated_mining', 'trezor', 'river', 
1004 |                  'swan', 'fold', 'casa', 'unchained', 'strike', 'amazon'
1005 |     topic: optional specific angle. If None, uses default angle for partner.
1006 |     """
1007 |     import openai
1008 |     import os
1009 |     import re
1010 |     import logging
1011 |     from services.image_service import generate_article_header_image
1012 |     from app import db
1013 |     import models
1014 | 
1015 |     logger = logging.getLogger(__name__)
1016 | 
1017 |     PARTNERS = {
1018 |         "meanwhile": {
1019 |             "name": "Meanwhile",
1020 |             "url": "https://application.meanwhile.bm/start?referralCode=KKM73K",
1021 |             "description": "Bitcoin-denominated whole life insurance. Death benefit paid in Bitcoin, no fiat conversion.",
1022 |             "default_topic": "What happens to your Bitcoin when you die? Most Bitcoiners have no plan."
1023 |         },
1024 |         "curated_mining": {
1025 |             "name": "Curated Mining",
1026 |             "url": "https://curatedmining.com",
1027 |             "description": "White-glove Bitcoin mining partnership. Form your own LLC, 100% tax deductible, decade of deployment experience.",
1028 |             "default_topic": "The hidden tax advantage most high-earning Bitcoiners are missing: accelerated depreciation through mining."
1029 |         },
1030 |         "trezor": {
1031 |             "name": "Trezor",
1032 |             "url": "https://trezor.io/?ref=protocolpulse",
1033 |             "description": "Open-source hardware wallet for Bitcoin self-custody. Air-gapped signing, shamir backup.",
1034 |             "default_topic": "A self-custody security audit: the 5 weakest links in most Bitcoiners' setups."
1035 |         },
1036 |         "river": {
1037 |             "name": "River",
1038 |             "url": "https://river.com/?ref=protocolpulse",
1039 |             "description": "Bitcoin-only exchange with automatic DCA, Lightning withdrawals, and zero trading fees on recurring buys.",
1040 |             "default_topic": "Dollar-cost averaging into Bitcoin: the math behind why timing the market loses to time in the market."
1041 |         },
1042 |         "swan": {
1043 |             "name": "Swan Bitcoin",
1044 |             "url": "https://swanbitcoin.com/?ref=protocolpulse",
1045 |             "description": "Automatic Bitcoin DCA plans, IRA options, and advisor network for long-term stackers.",
1046 |             "default_topic": "Bitcoin in your retirement account: what most financial advisors won't tell you about self-directed IRAs."
1047 |         },
1048 |         "fold": {
1049 |             "name": "Fold",
1050 |             "url": "https://foldapp.com/?ref=protocolpulse",
1051 |             "description": "Bitcoin rewards debit card. Earn sats on every purchase without spending crypto.",
1052 |             "default_topic": "The quiet way Bitcoiners are stacking sats on groceries, gas, and coffee without changing their spending habits."
1053 |         },
1054 |         "casa": {
1055 |             "name": "Casa",
1056 |             "url": "https://keys.casa/?ref=protocolpulse",
1057 |             "description": "Multi-signature Bitcoin self-custody with guided setup, inheritance planning, and key recovery.",
1058 |             "default_topic": "The single point of failure problem: why your Bitcoin security model probably has a fatal flaw."
1059 |         },
1060 |         "unchained": {
1061 |             "name": "Unchained",
1062 |             "url": "https://unchained.com/?ref=protocolpulse",
1063 |             "description": "Bitcoin-backed loans and collaborative custody. Access liquidity without selling your stack.",
1064 |             "default_topic": "Need cash but refuse to sell your Bitcoin? The tax math behind borrowing against your stack instead."
1065 |         },
1066 |         "strike": {
1067 |             "name": "Strike",
1068 |             "url": "https://strike.me/?ref=protocolpulse",
1069 |             "description": "Instant Bitcoin purchases, Lightning-native payments, and get-paid-in-Bitcoin features.",
1070 |             "default_topic": "Getting paid in Bitcoin in 2026: how to set it up and why the Lightning Network makes it practical."
1071 |         },
1072 |         "amazon": {
1073 |             "name": "Amazon",
1074 |             "url": "https://www.amazon.com/?tag=protocolpulse-20",
1075 |             "description": "Bitcoin books, seed storage, Faraday bags, hardware accessories, and sovereignty tools on Amazon. IMPORTANT: You MUST name 3-5 SPECIFIC real products with approximate prices. Example: Billfodl steel seed backup (~$55), Coldcard Mk4 (~$150), The Bitcoin Standard by Saifedean Ammous (~$15), Mission Darkness Faraday Bag (~$30), Blockstream Jade hardware wallet (~$65). Use the affiliate tag protocolpulse-20 in any Amazon links. NEVER link to generic amazon.com — always link to specific product search URLs like https://www.amazon.com/s?k=billfodl+seed+storage&tag=protocolpulse-20",
1076 |             "default_topic": "The Bitcoiner's essential gear list: 5 physical products under $200 that every serious holder should own, with specific names and prices."
1077 |         }
1078 |     }
1079 | 
1080 |     partner = PARTNERS.get(partner_key)
1081 |     if not partner:
1082 |         return {"success": False, "error": f"Unknown partner: {partner_key}. Options: {list(PARTNERS.keys())}"}
1083 | 
1084 |     article_topic = topic or partner["default_topic"]
1085 | 
1086 |     prompt = f"""You are the senior editor at Protocol Pulse, a Bitcoin-native intelligence outlet. Your voice: Matt Taibbi's edge, Lyn Alden's precision, Michael Lewis's storytelling instinct. You write articles people screenshot and send to friends.
1087 | 
1088 | You are writing an EDITORIAL GUIDE — a genuinely useful article that helps Bitcoiners solve a real problem or level up their strategy. A product or service appears naturally as the best solution. The reader should feel like they learned something valuable, NOT like they read an ad.
1089 | 
1090 | PARTNER CONTEXT:
1091 | Partner: {partner["name"]}
1092 | Partner URL: {partner["url"]}
1093 | Partner Description: {partner["description"]}
1094 | Topic/Angle: {article_topic}
1095 | 
1096 | THE GOLDEN RULE: 80% EDUCATION, 20% PRODUCT. The article must be valuable even if the reader never clicks the link. If it reads like a sponsored post, you have failed.
1097 | 
1098 | STRUCTURAL ARCHITECTURE:
1099 | 1. THE HOOK (1-2 sentences, max 30 words) - Open with a problem the reader recognizes. Product does NOT appear until section 4. NEVER open with the product name.
1100 | 2. THE PROBLEM (2-3 paragraphs) - Deep dive into the actual problem. Teach something. Use specific scenarios, numbers, real examples. This section should be useful on its own.
1101 | 3. THE LANDSCAPE (1-2 paragraphs) - Survey the options honestly. Mention alternatives including DIY. Build credibility by showing you know the space.
1102 | 4. THE SOLUTION (2-3 paragraphs) - Introduce the partner product as the natural answer. Be SPECIFIC about what it does. Include ONE concrete detail only someone who researched the product would know. Embed ONE shareable line in <strong> tags about the broader principle. Include the affiliate link naturally.
1103 | 5. THE CLOSE (1-2 sentences) - End with a principle, not a pitch. Zoom out to sovereignty, security, or freedom. Product-agnostic final sentence.
1104 | 
1105 | WRITING RULES:
1106 | - Write like a trusted expert friend, not a salesperson
1107 | - Skeptical by default. Earned praise means more.
1108 | - Use 1-1-3 cadence. Alternate sentence lengths aggressively.
1109 | - If the product has limitations, mention them briefly. It builds trust.
1110 | - Use exact numbers, real scenarios, named alternatives.
1111 | 
1112 | BANNED PATTERNS (instant failure):
1113 | "Game-changer" / "Must-have" / "Best in class" / "Industry-leading"
1114 | "We partnered with" / "Our friends at" / "Proud to announce"
1115 | "Use code" / "Limited time" / "Act now" / "Don't miss out"
1116 | "It is worth noting" / "This underscores" / "This highlights"
1117 | "Furthermore" / "Moreover" / "In conclusion" / "The broader landscape"
1118 | "Paradigm" / "Burgeoning" / "Emblematic" / "A testament to"
1119 | "Unmatched" / "Unparalleled" / "Stalwart" / "Bedrock" / "Gold standard"
1120 | Product NEVER appears in headline or TL;DR.
1121 | Product NEVER appears in first 2 paragraphs.
1122 | Article NEVER ends with a direct product CTA.
1123 | 
1124 | FORMAT:
1125 | <h1 class="article-header">[Problem-focused headline — product NOT mentioned]</h1>
1126 | <div class="tldr-section"><em><strong>TL;DR: [2-3 sentences about the PROBLEM and INSIGHT, not the product]</strong></em></div>
1127 | <p class="article-paragraph">[HOOK]</p>
1128 | <p class="article-paragraph">[PROBLEM paragraph 1]</p>
1129 | <p class="article-paragraph">[PROBLEM paragraph 2]</p>
1130 | <p class="article-paragraph">[LANDSCAPE]</p>
1131 | <p class="article-paragraph">[SOLUTION with <strong>shareable line</strong> and natural affiliate link]</p>
1132 | <p class="article-paragraph">[SOLUTION details]</p>
1133 | <p class="article-paragraph">[CLOSE — principle, not pitch]</p>
1134 | <h2 class="article-header">Sources</h2>
1135 | <ul class="sources-list"><li><a href="{partner["url"]}">{partner["name"]}</a></li></ul>
1136 | 
1137 | Target: 500-750 words. 80% education, 20% product. Clean HTML only. No markdown. No backticks.
1138 | """
1139 | 
1140 |     try:
1141 |         client = openai.OpenAI(api_key=os.environ.get("XAI_API_KEY",""), base_url="https://api.x.ai/v1")
1142 |         response = client.chat.completions.create(
1143 |             model="grok-3",
1144 |             messages=[{"role": "user", "content": prompt}],
1145 |             max_tokens=2500,
1146 |             temperature=0.7
1147 |         )
1148 | 
1149 |         content = response.choices[0].message.content
1150 | 
1151 |         # Strip code fences if present
1152 |         if content.startswith("```"):
1153 |             content = content.split("```")[1]
1154 |             if content.startswith("html"):
1155 |                 content = content[4:]
1156 |             if content.endswith("```"):
1157 |                 content = content[:-3]
1158 |             content = content.strip()
1159 | 
1160 |         # Extract title
1161 |         title_match = re.search(r'<h1[^>]*>([^<]+)</h1>', content)
1162 |         title = title_match.group(1) if title_match else article_topic
1163 | 
1164 |         # Extract summary
1165 |         tldr_match = re.search(r'TL;DR:\s*([^<]+)', content)
1166 |         summary = tldr_match.group(1).strip() if tldr_match else article_topic[:200]
1167 | 
1168 |         # Generate editorial image (guarded)
1169 |         header_image = None
1170 |         file_phash = None
1171 |         try:
1172 |             img_service = __import__("services.image_service", fromlist=["generate_article_header_image_with_phash"])
1173 |             header_image, file_phash = img_service.generate_article_header_image_with_phash(title)
1174 |         except Exception as e:
1175 |             logger.warning(f"Image generation failed: {e}")
1176 | 
1177 |         # Save to DB
1178 |         article = models.Article(
1179 |             title=title,
1180 |             content=content,
1181 |             summary=summary,
1182 |             category="guides",
1183 |             tags=f"affiliate,{partner_key},{partner['name'].lower()}",
1184 |             source_url=partner["url"],
1185 |             source_type="affiliate",
1186 |             published=True,
1187 |             cover_image_url=header_image,
1188 |             header_image_url=header_image,
1189 |             image_phash=file_phash,
1190 |         )
1191 |         db.session.add(article)
1192 |         db.session.commit()
1193 | 
1194 |         logger.info(f"Affiliate article saved: id={article.id}, partner={partner_key}")
1195 | 
1196 |         return {
1197 |             "success": True,
1198 |             "article_id": article.id,
1199 |             "title": title,
1200 |             "partner": partner_key,
1201 |             "word_count": len(content.split())
1202 |         }
1203 | 
1204 |     except Exception as e:
1205 |         logger.error(f"Affiliate article generation failed: {e}")
1206 |         return {"success": False, "error": str(e)}
1207 | 
1208 | 
1209 | def get_next_affiliate_partner() -> str:
1210 |     """
1211 |     Rotate through affiliate partners so content stays varied.
1212 |     Uses day-of-year + slot number to deterministically pick a partner.
1213 |     """
1214 |     from datetime import datetime
1215 |     import json
1216 |     from pathlib import Path
1217 | 
1218 |     partners = ["meanwhile", "curated_mining", "trezor", "river", "swan",
1219 |                 "fold", "casa", "unchained", "strike", "amazon"]
1220 | 
1221 |     # Track what we've published today
1222 |     tracker_file = Path("config/affiliate_tracker.json")
1223 |     today = datetime.utcnow().strftime("%Y-%m-%d")
1224 | 
1225 |     tracker = {}
1226 |     if tracker_file.exists():
1227 |         try:
1228 |             tracker = json.loads(tracker_file.read_text())
1229 |         except:
1230 |             tracker = {}
1231 | 
1232 |     # Reset if new day
1233 |     if tracker.get("date") != today:
1234 |         tracker = {"date": today, "published": []}
1235 | 
1236 |     published_today = tracker.get("published", [])
1237 | 
1238 |     # Pick next partner not yet published today
1239 |     day_offset = datetime.utcnow().timetuple().tm_yday
1240 |     for i in range(len(partners)):
1241 |         idx = (day_offset + len(published_today) + i) % len(partners)
1242 |         candidate = partners[idx]
1243 |         if candidate not in published_today:
1244 |             # Record it
1245 |             published_today.append(candidate)
1246 |             tracker["published"] = published_today
1247 |             tracker_file.parent.mkdir(parents=True, exist_ok=True)
1248 |             tracker_file.write_text(json.dumps(tracker))
1249 |             return candidate
1250 | 
1251 |     # All published today (shouldn't happen with 10 partners and 3 slots)
1252 |     return partners[day_offset % len(partners)]
1253 | 
1254 | 
1255 | def run_scheduled_affiliate_article() -> Dict:
1256 |     """
1257 |     Called by scheduler 3x/day. Picks next partner in rotation,
1258 |     generates editorial article, returns result.
1259 |     """
1260 |     import logging
1261 |     logger = logging.getLogger(__name__)
1262 | 
1263 |     partner = get_next_affiliate_partner()
1264 |     logger.info(f"[AFFILIATE] Generating editorial article for: {partner}")
1265 | 
1266 |     result = generate_affiliate_article(partner)
1267 | 
1268 |     if result.get("success"):
1269 |         logger.info(f"[AFFILIATE] Published: {result.get('title', '')[:50]} (partner={partner})")
1270 |     else:
1271 |         logger.error(f"[AFFILIATE] Failed for {partner}: {result.get('error', 'unknown')}")
1272 | 
1273 |     return result
1274 | 
1275 | 
1276 | def get_next_affiliate_partner() -> str:
1277 |     """
1278 |     Rotate through affiliate partners so content stays varied.
1279 |     Uses day-of-year + slot number to deterministically pick a partner.
1280 |     """
1281 |     from datetime import datetime
1282 |     import json
1283 |     from pathlib import Path
1284 | 
1285 |     partners = ["meanwhile", "curated_mining", "trezor", "river", "swan",
1286 |                 "fold", "casa", "unchained", "strike", "amazon"]
1287 | 
1288 |     # Track what we've published today
1289 |     tracker_file = Path("config/affiliate_tracker.json")
1290 |     today = datetime.utcnow().strftime("%Y-%m-%d")
1291 | 
1292 |     tracker = {}
1293 |     if tracker_file.exists():
1294 |         try:
1295 |             tracker = json.loads(tracker_file.read_text())
1296 |         except:
1297 |             tracker = {}
1298 | 
1299 |     # Reset if new day
1300 |     if tracker.get("date") != today:
1301 |         tracker = {"date": today, "published": []}
1302 | 
1303 |     published_today = tracker.get("published", [])
1304 | 
1305 |     # Pick next partner not yet published today
1306 |     day_offset = datetime.utcnow().timetuple().tm_yday
1307 |     for i in range(len(partners)):
1308 |         idx = (day_offset + len(published_today) + i) % len(partners)
1309 |         candidate = partners[idx]
1310 |         if candidate not in published_today:
1311 |             # Record it
1312 |             published_today.append(candidate)
1313 |             tracker["published"] = published_today
1314 |             tracker_file.parent.mkdir(parents=True, exist_ok=True)
1315 |             tracker_file.write_text(json.dumps(tracker))
1316 |             return candidate
1317 | 
1318 |     # All published today (shouldn't happen with 10 partners and 3 slots)
1319 |     return partners[day_offset % len(partners)]
1320 | 
1321 | 
1322 | def run_scheduled_affiliate_article() -> Dict:
1323 |     """
1324 |     Called by scheduler 3x/day. Picks next partner in rotation,
1325 |     generates editorial article, returns result.
1326 |     """
1327 |     import logging
1328 |     logger = logging.getLogger(__name__)
1329 | 
1330 |     partner = get_next_affiliate_partner()
1331 |     logger.info(f"[AFFILIATE] Generating editorial article for: {partner}")
1332 | 
1333 |     result = generate_affiliate_article(partner)
1334 | 
1335 |     if result.get("success"):
1336 |         logger.info(f"[AFFILIATE] Published: {result.get('title', '')[:50]} (partner={partner})")
1337 |     else:
1338 |         logger.error(f"[AFFILIATE] Failed for {partner}: {result.get('error', 'unknown')}")
1339 | 
1340 |     return result
1341 | 
```

### File: services/story_dedup.py (196 lines)
```
   1 | """
   2 | Story-Level Dedup — catches same story told with different headlines.
   3 | Uses GPT-4o-mini (~$0.0004/check) + category rotation + keyword count.
   4 | 
   5 | Three layers:
   6 | 1. is_same_story_gpt() — LLM semantic check (48h window, 50 titles)
   7 | 2. enforce_category_rotation() — keyword category cap (last 8 articles)
   8 | 3. count_similar_titles() — fast 3+ shared-word count (pre-check)
   9 | 
  10 | Main entry point: is_topic_oversaturated_v2(title)
  11 | """
  12 | import os
  13 | import logging
  14 | from datetime import datetime, timedelta
  15 | from typing import List, Optional
  16 | 
  17 | logger = logging.getLogger("article_automation")
  18 | 
  19 | CATEGORIES = {
  20 |     "mining": ["mining", "miner", "hashrate", "hash rate", "difficulty", "asic"],
  21 |     "price": ["price", "rally", "crash", "correction", "bull", "bear", "ath"],
  22 |     "etf": ["etf", "blackrock", "fidelity", "grayscale", "ishares"],
  23 |     "regulation": ["regulation", "sec", "congress", "law", "ban", "mica", "policy"],
  24 |     "network": ["network", "node", "mempool", "fee", "resilience"],
  25 |     "institutional": ["institution", "wall street", "fund", "bank", "treasury",
  26 |                       "microstrategy", "saylor", "corporate"],
  27 |     "lightning": ["lightning", "layer 2", "l2"],
  28 |     "privacy": ["privacy", "surveillance", "kyc", "aml", "wasabi"],
  29 |     "energy": ["energy", "power", "grid", "renewable"],
  30 |     "geopolitics": ["china", "russia", "el salvador", "brics", "tariff", "reserve"],
  31 |     "gold_macro": ["gold", "fed", "interest rate", "inflation", "macro", "dollar"],
  32 | }
  33 | 
  34 | _STOPWORDS = frozenset({
  35 |     "the", "a", "an", "is", "are", "was", "were", "in", "on", "at",
  36 |     "to", "for", "of", "and", "or", "but", "as", "by", "with", "its",
  37 | })
  38 | 
  39 | 
  40 | def _get_recent_headlines(hours=48, limit=50, store=None):
  41 |     """Fetch recent article titles from DB (48h window, 50 titles by default).
  42 | 
  43 |     store: services.article_store, to read the titles without the website app (the daemon's article
  44 |     cycle passes it); None reads them through the website's models, which needs the website's app context.
  45 |     Every function below takes the same `store` and hands it down.
  46 |     """
  47 |     try:
  48 |         if store is not None:
  49 |             return [t for t in store.titles_since(hours, limit=limit) if t]
  50 |         import models
  51 |         from app import db
  52 |         cutoff = datetime.utcnow() - timedelta(hours=hours)
  53 |         recent = (
  54 |             models.Article.query
  55 |             .filter(models.Article.created_at >= cutoff)
  56 |             .order_by(models.Article.created_at.desc())
  57 |             .limit(limit)
  58 |             .all()
  59 |         )
  60 |         return [a.title for a in recent if a.title]
  61 |     except Exception as e:
  62 |         logger.warning(f"Failed to fetch recent headlines: {e}")
  63 |         return []
  64 | 
  65 | 
  66 | def _detect_category(title):
  67 |     """Detect primary category of an article from its title."""
  68 |     tl = title.lower()
  69 |     scores = {}
  70 |     for cat, kws in CATEGORIES.items():
  71 |         s = sum(1 for kw in kws if kw in tl)
  72 |         if s > 0:
  73 |             scores[cat] = s
  74 |     return max(scores, key=scores.get) if scores else "general"
  75 | 
  76 | 
  77 | # ----------------------------------------------------------------
  78 | # Layer 1: GPT-4o-mini semantic check
  79 | # ----------------------------------------------------------------
  80 | def is_same_story_gpt(candidate_title, recent_headlines=None, hours=48, store=None):
  81 |     """Use GPT-4o-mini to check if candidate covers the same event as any recent headline."""
  82 |     if recent_headlines is None:
  83 |         recent_headlines = _get_recent_headlines(hours=hours, limit=50, store=store)
  84 |     if not recent_headlines:
  85 |         return False
  86 |     try:
  87 |         from openai import OpenAI
  88 |         client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
  89 |         headlines_text = "\n".join(f"  {i+1}. {h}" for i, h in enumerate(recent_headlines))
  90 |         resp = client.chat.completions.create(
  91 |             model="gpt-4o-mini",
  92 |             messages=[{
  93 |                 "role": "user",
  94 |                 "content": f"""News editor duplicate check.
  95 | 
  96 | CANDIDATE:
  97 |   "{candidate_title}"
  98 | 
  99 | ALREADY PUBLISHED (last {hours}h):
 100 | {headlines_text}
 101 | 
 102 | Does CANDIDATE cover the SAME underlying news event/story as ANY published headline?
 103 | "Same story" = same event, data point, or development, even if phrased differently.
 104 | 
 105 | SAME examples:
 106 | - "Hashrate Drops 15%" and "Mining Exodus as Network Sheds Hashrate" = SAME
 107 | - "Saylor Buys Bitcoin" and "MicroStrategy's Bold Buying Spree" = SAME
 108 | 
 109 | DIFFERENT examples:
 110 | - "Hashrate Drops 15%" and "Lightning Hits New Milestone" = DIFFERENT
 111 | 
 112 | Reply ONLY: SAME or DIFFERENT"""
 113 |             }],
 114 |             max_tokens=5,
 115 |             temperature=0
 116 |         )
 117 |         answer = resp.choices[0].message.content.strip().upper()
 118 |         is_same = "SAME" in answer
 119 |         if is_same:
 120 |             logger.info(f"STORY DEDUP: Blocking '{candidate_title[:70]}' — same story already covered")
 121 |         return is_same
 122 |     except Exception as e:
 123 |         logger.warning(f"GPT story dedup failed (allowing): {e}")
 124 |         return False
 125 | 
 126 | 
 127 | # Alias used by article_automation imports
 128 | is_semantic_duplicate = is_same_story_gpt
 129 | 
 130 | 
 131 | # ----------------------------------------------------------------
 132 | # Layer 2: Category rotation
 133 | # ----------------------------------------------------------------
 134 | def enforce_category_rotation(candidate_title, max_same=2, lookback=8, store=None):
 135 |     """Block if the same category already has max_same articles in recent lookback."""
 136 |     try:
 137 |         if store is not None:
 138 |             recent_titles = store.latest_titles(lookback)
 139 |         else:
 140 |             import models
 141 |             recent = models.Article.query.order_by(models.Article.created_at.desc()).limit(lookback).all()
 142 |             recent_titles = [a.title for a in recent]
 143 |         candidate_cat = _detect_category(candidate_title)
 144 |         if candidate_cat == "general":
 145 |             return False
 146 |         same_count = sum(1 for t in recent_titles if _detect_category(t) == candidate_cat)
 147 |         if same_count >= max_same:
 148 |             logger.info(
 149 |                 f"CATEGORY ROTATION: Skipping '{candidate_title[:60]}' — "
 150 |                 f"'{candidate_cat}' has {same_count}/{lookback} recent"
 151 |             )
 152 |             return True
 153 |         return False
 154 |     except Exception as e:
 155 |         logger.warning(f"Category rotation check failed: {e}")
 156 |         return False
 157 | 
 158 | 
 159 | # ----------------------------------------------------------------
 160 | # Layer 3: Fast keyword overlap count
 161 | # ----------------------------------------------------------------
 162 | def count_similar_titles(proposed_title, hours=24, store=None):
 163 |     """Quick count of recent titles sharing 3+ content words with proposed title."""
 164 |     recent = _get_recent_headlines(hours=hours, limit=100, store=store)
 165 |     if not recent:
 166 |         return 0
 167 | 
 168 |     proposed_words = set(proposed_title.lower().split()) - _STOPWORDS
 169 |     count = 0
 170 |     for title in recent:
 171 |         title_words = set(title.lower().split()) - _STOPWORDS
 172 |         if len(proposed_words & title_words) >= 3:
 173 |             count += 1
 174 |     return count
 175 | 
 176 | 
 177 | # ----------------------------------------------------------------
 178 | # Main entry point
 179 | # ----------------------------------------------------------------
 180 | def is_topic_oversaturated_v2(title, max_same=1, hours=24, store=None):
 181 |     """Combined dedup: keyword count + GPT semantic + category rotation."""
 182 |     # Fast pre-check: if 3+ similar titles already, very likely duplicate
 183 |     similar = count_similar_titles(title, hours=hours, store=store)
 184 |     if similar >= 3:
 185 |         logger.info(
 186 |             f"KEYWORD DEDUP: Blocking '{title[:60]}' — {similar} similar titles in {hours}h"
 187 |         )
 188 |         return True
 189 |     # GPT semantic check (wider window)
 190 |     if is_same_story_gpt(title, hours=48, store=store):
 191 |         return True
 192 |     # Category rotation
 193 |     if enforce_category_rotation(title, max_same=2, lookback=8, store=store):
 194 |         return True
 195 |     return False
 196 | 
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

