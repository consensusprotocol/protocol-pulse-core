# NOSTR ARTICLE SAVE — GOSPEL (audit gate, 2026-12-14)

## WHAT THIS FEATURE IS
The daemon's article cycle saves Nostr OG articles through sqlite3 instead of the website app, and drafts nothing else. Everything a reviewer needs is in the section below.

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
