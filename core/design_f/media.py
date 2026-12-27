"""The Media Hub (/media) and our own shows (/podcasts), from the episodes the feed service has already stored.

No request waits for another site and nothing is written. Listed are episodes a visitor can play: audio, or a full
YouTube video (no Shorts). Two of the feeds cover more than Bitcoin (_BROAD): from those, only episodes about Bitcoin.
The stored "signal score" is a count of keywords in the title, so it is not shown.
"""
import re
from datetime import datetime, timedelta, timezone

from flask import abort, redirect, render_template, request

from . import shows
from .filters import stamp, utc

PER_PAGE = 24
_BROAD = {'Coin Bureau', 'Preston Pysh / TIP'}
_ABOUT = re.compile(r'\b(bitcoin\w*|btc|satoshi\w*|sats|halving|hash ?rate|saylor)\b', re.I)
_OTHER = re.compile(r'\b(eth|ethereum|solana|xrp|cardano|altcoins?|memecoins?|nfts?)\b', re.I)
# The same show under two feed names.
_NAMES = {'Natalie Brunell': 'Coin Stories'}
_HOSTS = {'Coin Stories': 'Natalie Brunell', 'Rabbit Hole Recap': 'Marty Bent and Matt Odell', 'Simply Bitcoin': 'Nico Moran', 'Stephan Livera': 'Stephan Livera',
          'TFTC': 'Marty Bent', 'Bitcoin Audible': 'Guy Swann', 'Preston Pysh / TIP': 'The Investor’s Podcast'}
# UTF-8 text that a feed's software read as Windows-1252 ("Bitcoinâ€™s").
_BROKEN = re.compile('[\u00c2-\u00f4][\u0080-\u00bf\u0152\u0153\u0160\u0161\u0178\u017d\u017e\u0192\u02c6\u02dc\u2013\u2014\u2018-\u201e\u2020-\u2022\u2026\u2030\u2039\u203a\u20ac\u2122]{1,3}')


def _mend(m):
    try:
        return m[0].encode('cp1252').decode('utf-8')
    except UnicodeError:
        return m[0]


def title(text):
    text = _BROKEN.sub(_mend, text or '')
    text = re.sub('[\u00c2-\u00f4]?[\u0080-\u009f\ufffd]+', '', text)  # what is left of an emoji whose bytes were lost
    return re.sub(r'\s+', ' ', text).strip()


def slug(name):
    return re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')


def length(value):
    """'1 h 19 min' from '4748' or '01:19:08'; '' when unknown."""
    parts = (value or '').strip().split(':')
    if not all(p.isdigit() for p in parts) or len(parts) > 3:
        return ''
    seconds = sum(int(p) * 60 ** i for i, p in enumerate(reversed(parts)))
    minutes = round(seconds / 60)
    if not 1 <= minutes < 1000:
        return ''
    return f'{minutes // 60} h {minutes % 60} min' if minutes >= 60 else f'{minutes} min'


def _key(text):
    return re.sub(r'[^a-z0-9]+', '', re.split(r'\s\|\s', text)[0].lower())[:44]


def episodes(now=None):
    """Every playable episode, newest first. One that a show published as audio and as video is one entry with both."""
    import models
    E, F = models.MediaEpisode, models.MediaFeed
    now = now or datetime.now(timezone.utc)
    rows = (models.db.session.query(E.id, E.guid, E.title, E.audio_url, E.source_url, E.duration, E.published_at, F.name, F.feed_type)
            .join(F, E.feed_id == F.id).filter(F.active.is_(True), E.published_at.isnot(None), E.title.isnot(None))
            .order_by(E.published_at.desc()).limit(2000).all())
    out, by = [], {}
    for r in rows:
        name, at, source, text = _NAMES.get(r.name, r.name), utc(r.published_at), r.source_url or '', title(r.title)
        if not text or at > now + timedelta(hours=1):
            continue
        video = (r.guid or '').rsplit(':', 1)[-1] if r.feed_type == 'youtube' else ''
        if video and (not re.fullmatch(r'[\w-]{11}', video) or '/shorts/' in source):
            continue
        audio = r.audio_url if not video and (r.audio_url or '').startswith('https://') else ''
        if not video and not audio:
            continue
        if r.name in _BROAD and (not _ABOUT.search(text) or _OTHER.search(text)):
            continue
        same = by.get((name, _key(text)))
        if same and abs((same['at'] - at).days) <= 4:
            same['video'], same['audio'] = same['video'] or video, same['audio'] or audio
            same['poster'] = shows.poster(same['video']) if same['video'] else ''
            same['length'] = same['length'] or length(r.duration)
            continue
        e = {'id': r.id, 'title': text, 'show': name, 'slug': slug(name), 'video': video, 'audio': audio, 'length': length(r.duration), 'at': at,
             'stamp': stamp(at, time=False), 'iso': at.isoformat(), 'poster': shows.poster(video) if video else '',
             'source': source if source.startswith('https://') and source.count('/') > 3 else ''}
        by[(name, _key(text))] = e
        out.append(e)
    return out


def followed(items, now=None):
    """The shows with an episode in the last 60 days, the newest first."""
    now = now or datetime.now(timezone.utc)
    out = {}
    for e in items:
        s = out.setdefault(e['slug'], {'slug': e['slug'], 'name': e['show'], 'host': _HOSTS.get(e['show'], ''), 'last': e, 'month': 0, 'audio': False, 'video': False})
        s['month'] += e['at'] > now - timedelta(days=30)
        s['audio'], s['video'] = s['audio'] or bool(e['audio']), s['video'] or bool(e['video'])
    return [s for s in out.values() if s['last']['at'] > now - timedelta(days=60)]


def _mixed(items, kind, limit, each=2):
    """The newest ones, at most `each` from one show, so that a daily show does not fill the page."""
    seen, out = {}, []
    for e in items:
        if e[kind] and seen.get(e['slug'], 0) < each:
            seen[e['slug']] = seen.get(e['slug'], 0) + 1
            out.append(e)
        if len(out) == limit:
            break
    return out


def hub():
    import models
    from .home import _part, shelf
    from .reading import _pager
    items = _part('episodes', episodes, [])
    show, kind = request.args.get('show', ''), request.args.get('kind', '')
    kind = kind if kind in ('watch', 'listen') else ''
    follow = followed(items)
    chosen = next((s for s in follow if s['slug'] == show), None)
    if show and not chosen:
        abort(404)
    checked = models.db.session.query(models.db.func.max(models.MediaFeed.last_synced)).filter(models.MediaFeed.active.is_(True)).scalar()
    common = {'follow': follow, 'checked': stamp(checked) if checked else '', 'kind': kind, 'show': chosen}
    if chosen or kind:
        found = [e for e in items if (not chosen or e['slug'] == show) and (not kind or e['video' if kind == 'watch' else 'audio'])]
        page = max(1, min(request.args.get('page', 1, type=int) or 1, 1000))
        pager = _pager(page, len(found), per=PER_PAGE, show=show or None, kind=kind or None)
        return render_template('media_hub.html', items=found[pager['offset']:pager['offset'] + PER_PAGE], pager=pager, **common)
    return render_template('media_hub.html', watch=_mixed(items, 'video', 8), listen_to=_mixed(items, 'audio', 8), series=shows.SERIES,
                           boomers=shows.boomers(1), shelf=_part('shelf', shelf, []), **common)


def ours():
    import books_registry
    from .home import _part
    books = {b['slug']: b for b in _part('books', books_registry.load_registry, [])}
    return render_template('podcasts.html', series=[{**s, 'book_title': (books.get(s['book']) or {}).get('title')} for s in shows.SERIES], boomers=shows.boomers(6),
                           hosts=shows.BOOMERS_HOSTS, links_cypherpunkd=shows.CYPHERPUNKD_LINKS, links_boomers=shows.BOOMERS_LINKS)


def series(series_slug):
    """The old series pages have placeholder videos and invented episodes, and answer 500. The real series are on /podcasts."""
    found = next((s for s in shows.SERIES if s['book'] == series_slug or s['key'] == series_slug), None)
    return redirect('/podcasts' + ('#' + found['key'] if found else ''), code=302)
