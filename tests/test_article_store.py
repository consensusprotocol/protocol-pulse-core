#!/usr/bin/env python3
"""Behavioural tests: services/article_store.py, and the daemon's article cycle
(services/article_automation.run_article_generation_cycle) that saves through it.

Each test runs on a temporary database made from the live articles schema. The live database is
opened once, read-only and immutable, for that schema and for its newest slugs; nothing is written
to it. The website's own Article model (core/models.py) reads and writes the temporary database
where a test compares with it.

Offline: every socket connect and name lookup raises NetBlocked, a BaseException, so no
`except Exception` in the code under test can hide a network call. The cycle tests also make the
website app unloadable (sys.modules 'app' and 'models' set to None).
Run: python3 -B -m pytest tests/test_article_store.py -q
"""
import importlib.util
import os
import re
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import types
import unittest
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlalchemy.engine import make_url  # noqa: E402

from services import article_store  # noqa: E402
import services.article_automation as aa  # noqa: E402
import services.story_dedup as sd  # noqa: E402

LIVE_DB = make_url(article_store.DEFAULT_DATABASE_URL).database
STORED_DATETIME = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d\.\d{6}")  # SQLAlchemy's SQLite DateTime text
IMG = "/static/images/headers/header_test.jpg"
PHASH = "c3c3c3c3c3c3c3c3"
EVENT_ID = "ab" * 32
PRIMAL_URL = f"https://primal.net/e/{EVENT_ID}"


# ── network guard ────────────────────────────────────────────────────
class NetBlocked(BaseException):
    pass


_saved_socket = {}


def setUpModule():
    def refuse(name):
        def _f(*a, **k):
            raise NetBlocked(f"network blocked in tests: {name}")
        return _f
    for owner, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"), (socket, "getaddrinfo")):
        _saved_socket[(owner, name)] = getattr(owner, name)
        setattr(owner, name, refuse(name))


def tearDownModule():
    for (owner, name), real in _saved_socket.items():
        setattr(owner, name, real)


# ── the live schema, a temporary database, the website's model ──────
def _live_articles_schema():
    if not os.path.exists(LIVE_DB):
        raise unittest.SkipTest(f"no live database at {LIVE_DB} for the articles schema")
    with closing(sqlite3.connect(f"file:{LIVE_DB}?mode=ro&immutable=1", uri=True)) as conn:
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE tbl_name = 'articles' AND sql IS NOT NULL"
                            " ORDER BY type DESC").fetchall()  # the table before its indexes
    return [sql for (sql,) in rows]


class TempArticlesDB:
    """A database holding only the live articles table (with its indexes), in WAL mode like the live one."""

    def __init__(self):
        self._dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._dir.name, "protocol_pulse.db")
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            for sql in _live_articles_schema():
                conn.execute(sql)
            conn.commit()
        self.url = f"sqlite:///{self.path}"
        self._env = mock.patch.dict(os.environ, {"DATABASE_URL": self.url})
        self._env.start()

    def close(self):
        self._env.stop()
        self._dir.cleanup()

    def seed(self, title, hours_ago, source_url=None, slug=None):
        stamp = (datetime.utcnow() - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S.%f")
        with closing(sqlite3.connect(self.path)) as conn:
            cur = conn.execute("INSERT INTO articles (title, content, source_url, slug, created_at, updated_at)"
                               " VALUES (?, 'body', ?, ?, ?, ?)", (title, source_url, slug, stamp, stamp))
            conn.commit()
            return cur.lastrowid

    def row(self, article_id):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            found = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,)).fetchone()
            return dict(found) if found else None

    def storage_types(self, article_id, columns):
        with closing(sqlite3.connect(self.path)) as conn:
            sql = "SELECT " + ", ".join(f"typeof({c})" for c in columns) + " FROM articles WHERE id = ?"
            return dict(zip(columns, conn.execute(sql, (article_id,)).fetchone()))

    def count(self):
        with closing(sqlite3.connect(self.path)) as conn:
            return conn.execute("SELECT count(*) FROM articles").fetchone()[0]


_WEBSITE = {}


def website_models():
    """core/models.py as the website loads it, with a stand-in for the website's `app` module:
    models.py takes only `db` from it (core/app.py lines 34-38 make that db)."""
    if not _WEBSITE:
        from flask_sqlalchemy import SQLAlchemy
        from sqlalchemy.orm import DeclarativeBase

        class Base(DeclarativeBase):
            pass

        db = SQLAlchemy(model_class=Base)
        stand_in = types.ModuleType("app")
        stand_in.db = db
        spec = importlib.util.spec_from_file_location("pp_website_models", ROOT / "core" / "models.py")
        module = importlib.util.module_from_spec(spec)
        with mock.patch.dict(sys.modules, {"app": stand_in}):
            spec.loader.exec_module(module)
        _WEBSITE.update(db=db, models=module)
    return _WEBSITE["db"], _WEBSITE["models"]


def website_app(db, url):
    from flask import Flask
    app = Flask(f"pp_test_{id(url)}")
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    db.init_app(app)
    return app


def save(**over):
    fields = dict(title="Deflation Is the Quiet Default", content="<p>body</p>", summary="A summary.",
                  source_url=PRIMAL_URL, source_type="nostr_og_signal", published=True,
                  image_url=IMG, image_phash=PHASH)
    fields.update(over)
    return article_store.save_article(**fields)


# ── article_store ───────────────────────────────────────────────────
class ArticleStoreTest(unittest.TestCase):
    def setUp(self):
        self.db = TempArticlesDB()

    def tearDown(self):
        self.db.close()

    def test_row_is_the_one_the_cycles_orm_save_wrote(self):
        # The cycle's save before this change, through the website's model; then the same article
        # through the store. Every column holds the same value, except the id, the clock columns
        # (same storage format) and the slug.
        db, models = website_models()
        app = website_app(db, self.db.url)
        for published in (True, False):
            with self.subTest(published=published):
                with app.app_context():
                    orm_article = models.Article(
                        title="Deflation Is the Quiet Default", content="<p>body</p>", summary="A summary.",
                        author="Protocol Pulse", category="Bitcoin", source_url=f"{PRIMAL_URL}?orm={published}",
                        source_type="nostr_og_signal", published=published,
                        published_at=datetime.utcnow() if published else None,
                        cover_image_url=IMG, header_image_url=IMG, image_phash=PHASH)
                    db.session.add(orm_article)
                    db.session.commit()
                    orm_id = orm_article.id
                store_id = save(published=published, source_url=f"{PRIMAL_URL}?store={published}")

                orm_row, store_row = self.db.row(orm_id), self.db.row(store_id)
                clock = ("created_at", "updated_at") + (("published_at",) if published else ())
                for column, value in orm_row.items():
                    if column in ("id", "slug", "source_url") + clock:
                        continue
                    self.assertEqual(store_row[column], value, column)
                self.assertEqual(self.db.storage_types(store_id, clock), self.db.storage_types(orm_id, clock))
                for column in clock:
                    self.assertRegex(store_row[column], STORED_DATETIME)
                    self.assertRegex(orm_row[column], STORED_DATETIME)
                self.assertIsNone(orm_row["slug"])  # core/models.py sets none; the website's cycle calls _ensure_slug
                self.assertEqual(store_row["slug"], "deflation-is-the-quiet-default" + ("" if published else "-2"))
        with app.app_context():
            db.session.remove()
            db.engine.dispose()

    def test_website_model_reads_the_row_like_its_own(self):
        db, models = website_models()
        app = website_app(db, self.db.url)
        older = self.db.seed("An older article", hours_ago=1)
        with app.app_context():
            db.session.get(models.Article, older).published = True
            db.session.commit()
        store_id = save()
        with app.app_context():
            art = db.session.get(models.Article, store_id)
            self.assertIsInstance(art.created_at, datetime)
            self.assertLess(abs(datetime.utcnow() - art.created_at), timedelta(minutes=1))
            self.assertEqual(art.published_at, art.created_at)
            self.assertIs(art.published, True)
            self.assertIs(art.featured, False)
            self.assertEqual((art.author, art.category, art.image_status), ("Protocol Pulse", "Bitcoin", "ok"))
            self.assertEqual((art.read_count, art.importance_score), (0, 50))
            self.assertEqual(art.resolve_cover_image(), IMG)
            # The website's newest-first listing and its created_at windows place the row by its time.
            newest = models.Article.query.filter_by(published=True).order_by(models.Article.created_at.desc()).first()
            self.assertEqual(newest.id, store_id)
            cutoff = datetime.utcnow() - timedelta(minutes=30)
            recent = models.Article.query.filter(models.Article.created_at >= cutoff).all()
            self.assertEqual([a.id for a in recent], [store_id])
            db.session.remove()
            db.engine.dispose()

    def test_slug_rule_gives_the_newest_live_rows_their_slugs(self):
        with closing(sqlite3.connect(f"file:{LIVE_DB}?mode=ro&immutable=1", uri=True)) as conn:
            rows = conn.execute("SELECT id, title, slug FROM articles WHERE slug IS NOT NULL"
                                " ORDER BY id DESC LIMIT 200").fetchall()
        self.assertGreater(len(rows), 0)
        for article_id, title, slug in rows:
            base = article_store.slug_base(title, article_id)
            self.assertTrue(slug == base or re.fullmatch(re.escape(base) + r"-\d+", slug), (article_id, slug, base))

    def test_slug_is_unique_and_falls_back_to_the_id(self):
        ids = [save(title="Jeff Booth: Bitcoin Fixes This!", source_url=f"u{n}") for n in range(3)]
        self.assertEqual([self.db.row(i)["slug"] for i in ids],
                         ["jeff-booth-bitcoin-fixes-this", "jeff-booth-bitcoin-fixes-this-2",
                          "jeff-booth-bitcoin-fixes-this-3"])
        for title in ("!!!", "2026"):
            article_id = save(title=title, source_url=title)
            self.assertEqual(self.db.row(article_id)["slug"], f"article-{article_id}")

    def test_reads_cover_their_window_newest_first(self):
        self.db.seed("Newest", hours_ago=1, source_url="https://a")
        self.db.seed("No URL", hours_ago=2)
        self.db.seed("Middle", hours_ago=30, source_url="https://b")
        self.db.seed("Old", hours_ago=24 * 8, source_url="https://c")
        self.assertEqual(article_store.titles_since(48), ["Newest", "No URL", "Middle"])
        self.assertEqual(article_store.titles_since(48, limit=1), ["Newest"])
        self.assertEqual(article_store.latest_titles(4), ["Newest", "No URL", "Middle", "Old"])
        self.assertEqual(article_store.used_source_urls(days=7), {"https://a", "https://b"})

    def test_an_existing_source_url_is_not_saved_again(self):
        first = save()
        self.assertIsNotNone(first)
        self.assertIsNone(save(title="Another title"))
        self.assertEqual(self.db.count(), 1)

    def test_a_failed_save_writes_nothing_and_leaves_no_lock(self):
        with self.assertRaises(sqlite3.IntegrityError):
            save(title=None)  # title is NOT NULL
        self.assertEqual(self.db.count(), 0)
        with closing(sqlite3.connect(self.db.path, timeout=0)) as other:  # no wait: a held lock fails at once
            other.execute("BEGIN IMMEDIATE")
            other.execute("ROLLBACK")
        self.assertIsNotNone(save())

    def test_a_save_waits_for_a_write_in_progress_then_goes_through(self):
        other = sqlite3.connect(self.db.path, isolation_level=None, check_same_thread=False)
        other.execute("BEGIN IMMEDIATE")  # another writer, the website, mid-write
        other.execute("INSERT INTO articles (title, content, slug) VALUES ('The website wrote this', 'body',"
                      " 'the-website-wrote-this')")
        release = threading.Timer(0.5, lambda: other.execute("COMMIT"))
        release.start()
        started = time.monotonic()
        article_id = save(title="The Website Wrote This")
        waited = time.monotonic() - started
        release.join()
        other.close()
        self.assertGreaterEqual(waited, 0.4)
        self.assertEqual(self.db.count(), 2)
        self.assertEqual(self.db.row(article_id)["slug"], "the-website-wrote-this-2")  # it saw the other write

    def test_a_missing_database_raises_and_is_not_created(self):
        missing = os.path.join(os.path.dirname(self.db.path), "missing.db")
        with mock.patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{missing}"}):
            with self.assertRaises(sqlite3.OperationalError):
                article_store.used_source_urls()
        self.assertFalse(os.path.exists(missing))

    def test_a_server_database_is_refused_without_echoing_its_url(self):
        with mock.patch.dict(os.environ, {"DATABASE_URL": "postgresql://pp:pw-not-for-logs@db.internal/pp"}):
            with self.assertRaises(RuntimeError) as caught:
                article_store.titles_since(24)
        self.assertNotIn("pw-not-for-logs", str(caught.exception))


# ── the daemon's article cycle ──────────────────────────────────────
def never(name):
    def _f(*a, **k):
        raise AssertionError(f"the daemon's cycle called {name}")
    return _f


ARTICLE_HTML = ("<h1>{title}</h1><p>TL;DR: Deflation is the default state of a free market.</p>"
                "<p>Jeff Booth wrote on Nostr that technology keeps pushing costs down.</p>")


class FakeAI:
    """services.ai_service.AIService: drafts and headline rewrites, recorded."""
    calls = []
    draft_title = "Deflation Is the Quiet Default"
    rewrite = "Holders Brace for a Long Winter"

    def generate_content_heimdall(self, prompt):
        FakeAI.calls.append(prompt)
        if prompt.startswith("Rewrite this headline"):
            return FakeAI.rewrite
        return ARTICLE_HTML.format(title=FakeAI.draft_title)

    # The provider chains name these too; HeimdaLLM answers first, so none is called.
    generate_content_ollama = generate_content_gemini_prompt = never("a second provider")
    generate_content_anthropic = generate_content_openai = never("a second provider")


class FakeReview:
    calls = []
    answer = {"score": 85, "decision": "APPROVE", "critical_errors": []}

    def review_article(self, title, content, topic=None):
        FakeReview.calls.append(title)
        return dict(FakeReview.answer)


class FakeImages:
    calls = []

    def generate_article_header_image_with_phash(self, title, category=None):
        FakeImages.calls.append(title)
        return IMG, PHASH


class FakeOpenAI:
    """openai.OpenAI as story_dedup's GPT same-story check uses it."""
    prompts = []
    answer = "DIFFERENT"

    def __init__(self, *a, **k):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        FakeOpenAI.prompts.append(kwargs["messages"][0]["content"])
        message = types.SimpleNamespace(content=FakeOpenAI.answer)
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=message)])


def nostr_topic(**_):
    return {"topic": "Jeff Booth on deflation", "priority": 1, "reasoning": "test",
            "source_signal": {"id": EVENT_ID, "content": "Deflation is the default state of a free market.",
                              "author_id": "11" * 32, "author_name": "Jeff Booth", "author_tier": 1, "score": 88}}


class DaemonCycleTest(unittest.TestCase):
    def setUp(self):
        self.db = TempArticlesDB()
        FakeAI.calls, FakeReview.calls, FakeImages.calls, FakeOpenAI.prompts = [], [], [], []
        FakeAI.draft_title, FakeOpenAI.answer = "Deflation Is the Quiet Default", "DIFFERENT"
        FakeReview.answer = {"score": 85, "decision": "APPROVE", "critical_errors": []}
        modules = {
            "app": None, "models": None,  # the website app must not load
            "services.ai_service": types.SimpleNamespace(AIService=FakeAI),
            "services.grok_review_service": types.SimpleNamespace(grok_review_service=FakeReview()),
            "services.image_service": types.SimpleNamespace(ImageGenerationService=FakeImages),
        }
        self.patches = [
            mock.patch.dict(sys.modules, modules),
            mock.patch("openai.OpenAI", FakeOpenAI),
            mock.patch.object(aa, "OpenAI", FakeOpenAI),
            mock.patch.object(aa, "NOSTR_BRIDGE_AVAILABLE", True),
            mock.patch.object(aa, "NOSTR_OG_LOOKBACK_HOURS", 72, create=True),
            mock.patch.object(aa, "get_nostr_topic", nostr_topic),
            mock.patch.object(aa.RealNewsArticleGenerator, "fetch_rss_news", never("fetch_rss_news")),
            mock.patch.object(aa.RealNewsArticleGenerator, "fetch_reddit_posts", never("fetch_reddit_posts")),
        ]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.db.close()

    def paid_calls(self):
        return len(FakeAI.calls) + len(FakeReview.calls) + len(FakeImages.calls) + len(FakeOpenAI.prompts)

    def test_fresh_signal_is_saved_and_published_without_the_website_app(self):
        result = aa.run_article_generation_cycle()
        self.assertTrue(result["success"], result)
        row = self.db.row(result["article_id"])
        self.assertEqual((row["title"], row["source_url"], row["source_type"]),
                         ("Deflation Is the Quiet Default", PRIMAL_URL, "nostr_og_signal"))
        self.assertEqual((row["published"], row["slug"]), (1, "deflation-is-the-quiet-default"))
        self.assertEqual((row["cover_image_url"], row["header_image_url"], row["image_phash"]), (IMG, IMG, PHASH))
        self.assertEqual(row["published_at"], row["created_at"])
        self.assertEqual((len(FakeReview.calls), len(FakeImages.calls)), (1, 1))

    def test_a_rejected_draft_is_saved_unpublished(self):
        FakeReview.answer = {"score": 45, "decision": "REJECT", "critical_errors": []}
        result = aa.run_article_generation_cycle()
        self.assertTrue(result["success"], result)
        self.assertFalse(result["published"])
        row = self.db.row(result["article_id"])
        self.assertEqual((row["published"], row["published_at"]), (0, None))

    def test_a_used_signal_ends_the_cycle_before_any_paid_call(self):
        self.db.seed("Saved earlier", hours_ago=1, source_url=PRIMAL_URL)
        result = aa.run_article_generation_cycle()
        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "No unused Nostr OG signal")
        self.assertEqual(self.paid_calls(), 0)
        self.assertEqual(self.db.count(), 1)

    def test_no_signal_drafts_nothing_and_never_falls_back_to_rss(self):
        with mock.patch.object(aa, "get_nostr_topic", lambda **_: None):
            result = aa.run_article_generation_cycle()
        self.assertEqual(result["error"], "No unused Nostr OG signal")
        self.assertEqual(self.paid_calls(), 0)
        self.assertEqual(self.db.count(), 0)

    def test_an_unreadable_table_ends_the_cycle_before_any_paid_call(self):
        missing = os.path.join(os.path.dirname(self.db.path), "missing.db")
        with mock.patch.dict(os.environ, {"DATABASE_URL": f"sqlite:///{missing}"}):
            result = aa.run_article_generation_cycle()
        self.assertFalse(result["success"])
        self.assertIn("unable to open database file", result["error"])
        self.assertEqual(self.paid_calls(), 0)

    def test_the_same_story_check_sees_the_saved_titles(self):
        self.db.seed("Saylor Keeps Stacking Sats", hours_ago=3)
        result = aa.run_article_generation_cycle()
        self.assertTrue(result["success"], result)
        self.assertEqual(len(FakeOpenAI.prompts), 2)  # before the draft, then on the final title
        for prompt in FakeOpenAI.prompts:
            self.assertIn("Saylor Keeps Stacking Sats", prompt)

        FakeOpenAI.answer, FakeOpenAI.prompts, FakeAI.calls = "SAME", [], []
        with mock.patch.object(aa, "get_nostr_topic", lambda **_: dict(
                nostr_topic(), source_signal={**nostr_topic()["source_signal"], "id": "cd" * 32})):
            again = aa.run_article_generation_cycle()
        self.assertEqual(again.get("reason"), "topic_oversaturated_early")
        self.assertEqual(FakeAI.calls, [])  # nothing drafted

    def test_headline_diversity_sees_the_saved_titles(self):
        for n, title in enumerate(("Bitcoin Holders Stay Calm", "Bitcoin Users Keep Building",
                                   "Bitcoin Rises Over Breakfast")):
            self.db.seed(title, hours_ago=n + 1)
        FakeAI.draft_title = "Bitcoin Holders Brace for Winter"
        result = aa.run_article_generation_cycle()
        self.assertTrue(result["success"], result)
        self.assertIn("HEADLINE CONSTRAINT (MANDATORY): 3/3 recent headlines", FakeAI.calls[0])
        self.assertEqual(self.db.row(result["article_id"])["title"], FakeAI.rewrite)

    def test_keyword_count_sees_the_saved_titles(self):
        for n, title in enumerate(("Jeff Booth Explains Deflation", "Deflation Debate: Jeff Booth Responds",
                                   "Why Jeff Booth Bets on Deflation")):
            self.db.seed(title, hours_ago=n + 2)
        result = aa.run_article_generation_cycle()
        self.assertEqual(result.get("reason"), "topic_oversaturated_early")
        self.assertEqual(FakeOpenAI.prompts, [])  # blocked by the count, before the GPT check
        self.assertEqual(FakeAI.calls, [])

    def test_category_rotation_sees_the_saved_titles(self):
        self.db.seed("Hashrate Hits a New High", hours_ago=5)
        self.db.seed("Miner Margins Thin Out", hours_ago=20)
        with mock.patch.object(aa, "get_nostr_topic", lambda **_: dict(nostr_topic(), topic="Jeff Booth on mining")):
            result = aa.run_article_generation_cycle()
        self.assertEqual(result.get("reason"), "topic_oversaturated_early")
        self.assertEqual(FakeAI.calls, [])  # nothing drafted

    def test_a_source_saved_before_the_window_is_not_saved_twice(self):
        # Older than the 7 days of used URLs, so the source is picked; the save refuses the second row.
        self.db.seed("Saved long ago", hours_ago=24 * 8, source_url=PRIMAL_URL)
        result = aa.run_article_generation_cycle()
        self.assertEqual(result.get("reason"), "source_url_already_saved")
        self.assertEqual(self.db.count(), 1)

    def test_topic_cooldown_skips_before_the_paid_image(self):
        self.db.seed("Hashrate Hits a New High", hours_ago=5)
        self.db.seed("Miner Margins Thin Out", hours_ago=20)
        FakeAI.draft_title = "Miners Weigh the Next Difficulty Adjustment"
        result = aa.run_article_generation_cycle()
        self.assertEqual(result.get("reason"), "topic_oversaturated")
        self.assertEqual(FakeImages.calls, [])
        self.assertEqual(self.db.count(), 2)

    def test_the_websites_source_choice_still_falls_back_to_rss(self):
        rss_item = {"type": "rss", "title": "An RSS story", "url": "https://example.test/a", "source": "Feed",
                    "summary": "s"}
        gen = object.__new__(aa.RealNewsArticleGenerator)  # skip __init__: no OpenAI client, no DB
        gen.used_urls = {PRIMAL_URL}
        with mock.patch.object(aa.RealNewsArticleGenerator, "fetch_rss_news", lambda self, limit=20: [dict(rss_item)]), \
                mock.patch.object(aa.RealNewsArticleGenerator, "fetch_reddit_posts", lambda self, limit=10: []):
            self.assertEqual(gen.select_best_source()["url"], rss_item["url"])
            self.assertIsNone(gen.select_best_source(nostr_only=True))


# ── the website's path: no store ─────────────────────────────────────
class WebsitePathTest(unittest.TestCase):
    """With no store, the read helpers run the website's ORM code (core/models.py, in its app context).
    On the same rows they give the same answers as the store does."""

    SEEDS = [("Bitcoin Holders Stay Calm", 1, "https://a"), ("Hashrate Hits a New High", 5, "https://b"),
             ("Miner Margins Thin Out", 20, None), ("Bitcoin Users Keep Building", 30, "https://c"),
             ("Jeff Booth Explains Deflation", 50, "https://d"), ("SEC Delays Another Decision", 80, "https://e"),
             ("An Old Story", 24 * 9, "https://f")]

    def setUp(self):
        self.db = TempArticlesDB()
        self.sa_db, models = website_models()
        self.flask_app = website_app(self.sa_db, self.db.url)
        stand_in = types.ModuleType("app")  # the website's `app` module: its app and its db
        stand_in.app, stand_in.db = self.flask_app, self.sa_db
        self.patches = [mock.patch.dict(sys.modules, {"app": stand_in, "models": models}),
                        mock.patch.object(aa, "OpenAI", None)]
        for p in self.patches:
            p.start()
        for title, hours_ago, url in self.SEEDS:
            self.db.seed(title, hours_ago=hours_ago, source_url=url)

    def tearDown(self):
        with self.flask_app.app_context():
            self.sa_db.session.remove()
            self.sa_db.engine.dispose()
        for p in reversed(self.patches):
            p.stop()
        self.db.close()

    def both(self, read):
        with self.flask_app.app_context():
            through_the_website = read(None)
        return through_the_website, read(article_store)

    def test_each_read_gives_the_stores_answer(self):
        cases = {
            "recent headlines": (lambda s: sd._get_recent_headlines(hours=48, limit=50, store=s),
                                 ["Bitcoin Holders Stay Calm", "Hashrate Hits a New High", "Miner Margins Thin Out",
                                  "Bitcoin Users Keep Building"]),
            "recent headlines, limit": (lambda s: sd._get_recent_headlines(hours=48, limit=2, store=s),
                                        ["Bitcoin Holders Stay Calm", "Hashrate Hits a New High"]),
            "similar titles": (lambda s: sd.count_similar_titles("Why Jeff Booth Bets on Deflation", hours=72, store=s), 1),
            "category rotation": (lambda s: sd.enforce_category_rotation("Miners Weigh Difficulty", store=s), True),
            "topic cooldown": (lambda s: aa._is_topic_oversaturated(
                "Miners Weigh the Next Difficulty Adjustment", max_same=2, hours=48, store=s), True),
            "headline diversity": (lambda s: aa._check_headline_diversity(hours=72, store=s),
                                   {"allowed": False, "ratio": 0.4, "total": 5, "bitcoin_starts": 2}),
            "used source URLs": (lambda s: aa.RealNewsArticleGenerator(store=s).used_urls,
                                 {"https://a", "https://b", "https://c", "https://d", "https://e"}),
        }
        for name, (read, expected) in cases.items():
            with self.subTest(name):
                through_the_website, through_the_store = self.both(read)
                self.assertEqual(through_the_website, expected)
                self.assertEqual(through_the_store, expected)


if __name__ == "__main__":
    unittest.main()
