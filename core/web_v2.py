"""web1 view helpers for the redesigned media, Commander and homepage-library surfaces.

Read-only: published articles from the app database, the verified books registry, and the
hash-pinned verified media record. No network, no provider calls, no writes.
"""
import hashlib
import json
import logging
import re
from pathlib import Path

import books_registry

ROOT = Path(__file__).resolve().parents[1]
# Same pin trial5 used: data/media_preview.json is the receipt-checked Trio 4 Short record.
MEDIA_PIN = 'fc1b1d52bfd13747a4898e4bec016361887f3f48630c154b2bb4785ae673a6e4'
_STOP = frozenset('the a an and or of to for in on at by with from their they who what your you our is are was '
                  'were be been this that these those it its as into over under than then really days money '
                  'lost access controls control'.split())


def verified_media():
    """The pinned verified media record, or None (page shows its empty state)."""
    try:
        raw = (ROOT / 'data/media_preview.json').read_bytes()
        if hashlib.sha256(raw).hexdigest() == MEDIA_PIN:
            item = json.loads(raw)
            if re.fullmatch(r'[A-Za-z0-9_-]{6,20}', item.get('video_id', '')):
                return item
    except (OSError, ValueError):
        pass
    return None


def _topics(item):
    try:
        topics = json.loads((ROOT / 'data/media_topics.json').read_text()).get(item.get('video_id'), [])
    except (OSError, ValueError):
        topics = []
    words = [w for w in re.findall(r"[a-z0-9()]+", item.get('title', '').lower()) if w not in _STOP and len(w) > 2]
    return [t.lower() for t in topics] + words


def related_reporting(item, limit=4):
    """(label, entries): published articles that mention the video's topics, else the latest ones."""
    try:
        import models
        import pp26_news
        rows = (models.Article.query.filter_by(published=True)
                .order_by(models.Article.created_at.desc()).limit(120).all())
    except Exception:
        logging.exception('media v2: articles unavailable')
        return 'Latest reporting', []
    scored = []
    if item:
        terms = _topics(item)
        for a in rows:
            text = f"{a.title or ''} {a.summary or ''}".lower()
            s = sum(1 for t in terms if t in text)
            if s:
                scored.append((s, a))
        scored.sort(key=lambda p: -p[0])
    picked = [a for _, a in scored[:limit]]
    label = 'Related reporting' if picked else 'Latest reporting'
    if not picked:
        picked = rows[:limit]
    return label, [pp26_news.entry(a) for a in picked]


def library_block(n_books=8, n_paths=3):
    """Pathways (title, summary, first titles) and a cover shelf, from the registry only."""
    try:
        lib = books_registry.library('')
        books = books_registry.load_registry()
    except Exception:
        logging.exception('library block: registry unavailable')
        return {'paths': [], 'books': []}
    paths = []
    for p in lib.get('pathways', [])[:n_paths]:
        members = p.get('books') or []
        paths.append({'id': p.get('id'), 'title': p.get('title'), 'summary': p.get('summary'),
                      'count': len(members), 'first': [b.get('title') for b in members[:3]]})
    shelf = [{'slug': b['slug'], 'title': b['title'], 'author': b['author'],
              'cover_url': books_registry.cover_url(b)} for b in books[:n_books]]
    return {'paths': paths, 'books': shelf}
