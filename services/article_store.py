"""Read and write the website's articles table with sqlite3, never through the website app.

master_automation.py runs from the repo root, where `services` is the repo-root package. There,
`from app import app, db` loads the website (core/app.py), whose route import fails at core/routes.py:29
("View function mapping is overwriting an existing endpoint function: api.decorator"). If that import ever
passed, the daemon would also start the website's Sentinel and a second APScheduler, which sends the
newsletter and the onboarding emails. So the article path reads and writes the table through this module.

The database is the website's: DATABASE_URL, else the default in core/app.py (line 54). Values are written
the way SQLAlchemy 2.0 writes them to SQLite (DateTime as 'YYYY-MM-DD HH:MM:SS.ffffff' text, Boolean as
1/0), so the website's Article model reads these rows like its own.

Every function raises on error. The callers decide whether a failed read fails open or closed.
"""
from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from typing import List, Optional, Set
from urllib.parse import quote

# core/app.py line 54: DATABASE_URL, else this.
DEFAULT_DATABASE_URL = "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S.%f"  # how SQLAlchemy 2.0 stores a DateTime in SQLite
BUSY_TIMEOUT_S = 30


def db_path() -> str:
    """The SQLite file the website uses. Raises if the website's database is not SQLite."""
    from sqlalchemy.engine import make_url

    url = make_url(os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL))
    if url.get_backend_name() != "sqlite" or not url.database:
        # The URL stays out of the message: a server URL can carry a password.
        raise RuntimeError("article_store works only with the website's SQLite database")
    return url.database


def _connect() -> sqlite3.Connection:
    # mode=rw: a wrong path raises instead of creating an empty database file.
    # isolation_level=None: no implicit transactions; save_article opens its own.
    uri = "file:" + quote(os.path.abspath(db_path())) + "?mode=rw"
    return sqlite3.connect(uri, uri=True, timeout=BUSY_TIMEOUT_S, isolation_level=None)


def _stored(dt: datetime) -> str:
    return dt.strftime(DATETIME_FORMAT)


def titles_since(hours: float, limit: Optional[int] = None) -> List[str]:
    """Titles of the articles created in the last `hours` (published or not), newest first."""
    sql = "SELECT title FROM articles WHERE created_at >= ? ORDER BY created_at DESC"
    params: list = [_stored(datetime.utcnow() - timedelta(hours=hours))]
    if limit is not None:
        sql += " LIMIT ?"
        params.append(int(limit))
    with closing(_connect()) as conn:
        return [row[0] for row in conn.execute(sql, params)]


def latest_titles(count: int) -> List[str]:
    """Titles of the newest `count` articles by created_at (published or not)."""
    with closing(_connect()) as conn:
        rows = conn.execute("SELECT title FROM articles ORDER BY created_at DESC LIMIT ?", (int(count),))
        return [row[0] for row in rows]


def used_source_urls(days: int = 7) -> Set[str]:
    """The source URLs of the articles created in the last `days`."""
    cutoff = _stored(datetime.utcnow() - timedelta(days=days))
    with closing(_connect()) as conn:
        rows = conn.execute(
            "SELECT source_url FROM articles WHERE created_at >= ? AND source_url IS NOT NULL", (cutoff,))
        return {row[0] for row in rows if row[0]}


def slug_base(title: str, article_id: int) -> str:
    """The slug the website's _ensure_slug derives from a title (core/services/content_engine.py lines 16-20)."""
    s = re.sub(r'[^\w\s-]', '', (title or '').lower())
    s = re.sub(r'[-\s]+', '-', s).strip('-')[:80]
    if not s or s.isdigit():
        s = f"article-{article_id or 0}"
    return s


def _unique_slug(conn: sqlite3.Connection, base: str, article_id: int) -> str:
    """base, else base-2, base-3, ...: the first one no other article holds (_ensure_slug, lines 21-32)."""
    slug, counter = base, 2
    while conn.execute("SELECT 1 FROM articles WHERE slug = ? AND id != ? LIMIT 1", (slug, article_id)).fetchone():
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def save_article(*, title: str, content: str, summary: Optional[str], source_url: Optional[str],
                 source_type: Optional[str], published: bool, image_url: Optional[str],
                 image_phash: Optional[str], author: str = "Protocol Pulse",
                 category: str = "Bitcoin") -> Optional[int]:
    """Insert one article. Return its id, or None if an article with this source_url already exists.

    The row is the one run_article_generation_cycle's ORM save stored: the given fields, and the Article
    model's Python-side defaults for the rest (core/models.py lines 107-148: featured False, premium_tier
    None, created_at and updated_at now, image_status "ok", read_count 0, importance_score 50). published_at
    is now when published, else NULL. image_url fills both header_image_url and cover_image_url. The slug is
    the website's, unique among all articles.

    The duplicate check, the insert and the slug run in one BEGIN IMMEDIATE transaction: no other writer
    can slip in between them, and a failure leaves nothing written.
    """
    now = _stored(datetime.utcnow())
    conn = _connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        if source_url and conn.execute(
                "SELECT 1 FROM articles WHERE source_url = ? LIMIT 1", (source_url,)).fetchone():
            conn.execute("ROLLBACK")
            return None
        cur = conn.execute(
            "INSERT INTO articles (title, content, summary, author, category, source_url, source_type,"
            " featured, published, premium_tier, created_at, updated_at, published_at, header_image_url,"
            " cover_image_url, image_status, image_phash, read_count, importance_score)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, NULL, ?, ?, ?, ?, ?, 'ok', ?, 0, 50)",
            (title, content, summary, author, category, source_url, source_type, 1 if published else 0,
             now, now, now if published else None, image_url, image_url, image_phash))
        article_id = cur.lastrowid
        conn.execute("UPDATE articles SET slug = ? WHERE id = ?",
                     (_unique_slug(conn, slug_base(title, article_id), article_id), article_id))
        conn.execute("COMMIT")
        return article_id
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()
