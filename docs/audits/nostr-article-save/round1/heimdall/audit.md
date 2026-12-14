# Heimdall audit

**Question:** CONTEXT. Protocol Pulse's daemon (master_automation.py, run from the repo root) calls services/article_automation.run_article_generation_cycle() every ~15 minutes. Its save did `from app import app, db`, which loads the website app; that import fails in the daemon ("api.decorator" endpoint clash), and if it ever passed it would start a second scheduler that emails subscribers twice. So the cycle now reads and writes the SQLite `articles` table through a new module, services/article_store.py (sqlite3 only), and drafts only Nostr OG sources. The website (a separate process, cwd core/, where `services` = core/services and services.article_store does NOT resolve) uses the same article_automation.py file through a symlink and must behave exactly as before.

THE CHANGE (line numbers are the full files'):
- services/article_store.py (new): db_path (31), _connect with mode=rw and a 30 s busy timeout (42), titles_since (53), latest_titles (64), used_source_urls (71), slug_base (80) and _unique_slug (89) copying the website's _ensure_slug rule, save_article (98): one BEGIN IMMEDIATE transaction for the duplicate source_url check, the INSERT and the slug UPDATE; DateTime stored as 'YYYY-MM-DD HH:MM:SS.ffffff', booleans 1/0, Article-model defaults (featured 0, image_status 'ok', read_count 0, importance_score 50).
- services/article_automation.py: _is_topic_oversaturated(..., store=None) (165) and _check_headline_diversity(..., store=None) (211) read titles through the store when given, else the unchanged ORM query. RealNewsArticleGenerator(store=None) (274): with a store, used URLs come from store.used_source_urls(days=7) with no except (285). select_best_source(nostr_only=False) (451) returns None at 467 when nostr_only and no Nostr source. generate_article_from_source passes store=self.store (526). run_article_generation_cycle (783): imports article_store inside the function (805), selects with nostr_only=True (809), diversity with the store (880), the 48h topic cooldown with the store BEFORE the paid image (898, image at 903), saves with article_store.save_article (923), and returns skipped 'source_url_already_saved' when the save refuses a duplicate (933).
- services/story_dedup.py: _get_recent_headlines (39) and enforce_category_rotation (122) read through services.article_store, imported inside the functions (47, 128); their except blocks (log and let the article through) are unchanged. Only run_article_generation_cycle calls this module's functions.

CHECKS. Answer each with file:line. Report only what is wrong in the CHANGED lines, or what a changed line makes reachable. Say plainly when a check passes.
1. Trace run_article_generation_cycle (783-953) in the daemon: can any line it runs, including in RealNewsArticleGenerator(store=...), select_best_source, generate_article_from_source, the two helpers with a store, and story_dedup, import `app` or `models`?
2. When the website calls RealNewsArticleGenerator(), select_best_source() and generate_article_from_source(source) with no store, is every executed line the same as before the change (same ORM queries, same RSS/Reddit fallback)? Does importing article_automation or story_dedup in the website now import anything new?
3. save_article (98-138): can a failure leave a row, an open transaction or a held lock? Can two concurrent writers both insert the same source_url, or the same slug? Is any column given a value the ORM model would not have given (compare with the Article model defaults listed above)?
4. Can the daemon cycle reach any paid call (AIService draft, Grok review, GPT dedup, image) when there is no Nostr signal, when the top signal's URL was used in the last 7 days, or when the database cannot be opened?
5. Does slug_base/_unique_slug give exactly what this website function gives for the same title and id?
   def _ensure_slug(article):
       if article.slug and not article.slug.isdigit(): return
       title = article.title or ''
       s = re.sub(r'[^\w\s-]', '', title.lower())
       s = re.sub(r'[-\s]+', '-', s).strip('-')[:80]
       if not s or s.isdigit(): s = f"article-{article.id or 0}"
       base = s; counter = 2
       while True:
           existing = models.Article.query.filter(models.Article.slug == s, models.Article.id != article.id).first()
           if not existing: break
           s = f"{base}-{counter}"; counter += 1
       article.slug = s
6. Anything else in the changed lines that will misbehave in a case you can name.

**Panel:** qwen27b, gemma, gptoss  |  **Cost:** $0.0287
## Consensus findings (majority of panel agrees)
- none

## Raised but not agreed
- gemma:F1 [high] The website's story deduplication logic is broken. The code replaces ORM queries with a call to `services.article_store`, which does not resolve in the website's environment (cwd core/). Because the import is wrapped in a try-except block that returns an empty list, the website now effectively disables all semantic and keyword-based deduplication. (agree: 0)
- gemma:F2 [high] The website's category rotation logic is broken. Similar to the deduplication issue, it attempts to import `services.article_store` which fails in the website's environment, and the except block returns `False`, disabling category rotation. (agree: 0)

## Added in cross-examination (not voted on)
- none
