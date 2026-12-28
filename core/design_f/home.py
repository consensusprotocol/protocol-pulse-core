"""The homepage's data: real rows only, screened by editorial.py. Nothing here waits for a network call."""
import json
import logging
import os
from datetime import datetime, timedelta, timezone

from flask import render_template

from . import ROOT, covers, net
from .filters import ET, card, stamp, utc

LEAD_MAX_AGE = timedelta(hours=36)
PULSE_HERO = timedelta(days=7)
PULSE_LATEST = timedelta(hours=36)
RIVER = 15  # reports in the list; about as tall as the column of numbers beside it (a phone shows eight)


def pulse_check(now):
    """The current Pulse Check, only when its publication record passes rc9's validation (schema, checksum, approval and
    all three gates: pp26_news.publication). Anything else is None and the page shows its fallback, never an episode."""
    import pp26_news
    p = ROOT / 'data' / 'publications' / 'pulse_check' / 'latest.json'
    try:
        if not pp26_news.publication(p, p.stat().st_mtime_ns):
            return None
        d = json.loads(p.read_text())
        t = utc(d['published_at'])
        sec = int(d.get('duration_seconds') or 0)
        age = now - t
        return {'title': d['title'], 'video_id': d['youtube_video_id'], 'stamp': stamp(t, now), 'iso': t.isoformat(),
                'length': f'{sec // 60}:{sec % 60:02d}' if sec else '', 'hero': age <= PULSE_HERO, 'latest': age <= PULSE_LATEST}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def clips(limit=4):
    """The newest video from each of the channels the Media page follows, one per channel."""
    import models
    out, seen = [], set()
    rows = (models.MediaEpisode.query.join(models.MediaFeed, models.MediaEpisode.feed_id == models.MediaFeed.id)
            .filter(models.MediaFeed.feed_type == 'youtube', models.MediaFeed.active.is_(True), models.MediaEpisode.published_at.isnot(None))
            .order_by(models.MediaEpisode.published_at.desc()).limit(60).all())
    synced = None
    for e in rows:
        vid = (e.guid or '').rsplit(':', 1)[-1]
        if e.feed_id in seen or len(vid) != 11 or not (e.source_url or '').startswith('https://www.youtube.com/'):
            continue
        seen.add(e.feed_id)
        synced = max(filter(None, (synced, e.feed.last_synced)), default=None)
        out.append({'title': e.title, 'channel': e.feed.name, 'url': e.source_url, 'image': f'https://i.ytimg.com/vi/{vid}/mqdefault.jpg',
                    'kind': 'Short' if '/shorts/' in e.source_url else 'Video', 'stamp': stamp(e.published_at, time=False)})
        if len(out) == limit:
            break
    return out, stamp(synced)


def shelf(limit=6):
    import books_registry
    out = []
    for b in books_registry.load_registry():
        url = books_registry.cover_url(b)
        if url:
            out.append({'slug': b['slug'], 'title': b['title'], 'author': b['author'], 'cover': covers.book(b['slug'], url)})
        if len(out) == limit:
            break
    return out


def _part(name, fn, empty):
    """One section's data. A failing section shows its own empty state; it never takes the page down."""
    try:
        return fn()
    except Exception:
        logging.exception('homepage: %s unavailable', name)
        return empty


def context(now=None):
    import routes_helpers
    import models
    now = now or datetime.now(timezone.utc)
    rows = (routes_helpers.public_articles().filter(models.Article.premium_tier.is_(None))
            .order_by(models.Article.created_at.desc()).limit(80).all())  # about half pass the screens
    items = [c for c in map(card, rows) if c['eligible']]
    prominent = [c for c in items if c['prominent']]
    pulse = _part('pulse check', lambda: pulse_check(now), None)
    used = set()

    lead = None
    if not (pulse and pulse['hero']):
        lead = next((c for c in prominent if c['filed'] and timedelta(minutes=-5) <= now - c['filed'] <= LEAD_MAX_AGE), None)
        if lead:
            used.add(lead['id'])
    band = [c for c in prominent if c['id'] not in used and c['record']][:3]
    briefed = len(band) == 3  # "The Intelligence Brief" only when all three are source-checked
    if not briefed:
        band = [c for c in prominent if c['id'] not in used][:3]
    used.update(c['id'] for c in band)
    river, held = [], []
    for c in items:
        if c['id'] not in used and len(river) < RIVER:
            (river if c['prominent'] else held).append(c)
    clip_rows, clips_checked = _part('clips', clips, ([], ''))
    return {
        'edition': f'{now.astimezone(ET):%A, %B} {now.astimezone(ET).day}',
        'lead': lead, 'band': band, 'briefed': briefed,
        'river': river, 'held': held,
        'records': [c for c in ([lead] if lead else []) + band + river + held if c['record']],
        'pulse': pulse, 'clips': clip_rows, 'clips_checked': clips_checked, 'books': _part('books', shelf, []),
        'net_seed': net.seed(), 'fresh_ms': [c['ms'] for c in items],
    }


def render():
    return render_template('index.html', **context())
