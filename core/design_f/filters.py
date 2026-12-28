"""Small display helpers for the design's templates: times in ET, plain text, article cards."""
import re
from datetime import datetime, timezone
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

from markupsafe import Markup

from . import covers, editorial, net, shows

ET = ZoneInfo('America/New_York')


def utc(t):
    """The database stores naive UTC."""
    if isinstance(t, str):
        try:
            t = datetime.fromisoformat(t.replace('Z', '+00:00'))
        except ValueError:
            return None
    if t is None:
        return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t.astimezone(timezone.utc)


def stamp(t, now=None, time=True):
    """'14:05 ET' today, 'Dec 16, 23:06 ET' this year, 'Mar 4, 2025' earlier (the hour no longer matters)."""
    t = utc(t)
    if t is None:
        return ''
    t, now = t.astimezone(ET), (utc(now) or datetime.now(timezone.utc)).astimezone(ET)
    clock = f'{t:%H:%M} ET'
    if t.year != now.year:
        return f'{t:%b} {t.day}, {t.year}'
    if not time:
        return f'{t:%b} {t.day}'
    return clock if t.date() == now.date() else f'{t:%b} {t.day}, {clock}'


def read(at, longest):
    """The state and time of a reading in the words of drawPanel() in pp-system.js (at and longest in ms): the script finds what it would write, and nothing moves."""
    now = datetime.now(timezone.utc).timestamp() * 1000
    at = (at or 0) * (1000 if (at or 0) < 1e11 else 1)
    if not at or now - at > longest * 12:
        return 'unavailable', 'no reading'
    t, today = (datetime.fromtimestamp(ms / 1000, ET) for ms in (at, now))
    clock = ('' if (t.month, t.day) == (today.month, today.day) else f'{t:%b} {t.day}, ') + f'{t:%H:%M} ET'
    return ('stale', 'last read ' + clock) if now - at > longest else ('live', 'read ' + clock)


def plain(html, limit=0):
    """Text without markup or repeated space, cut at a word when limit is given."""
    s = ' '.join(Markup(str(html or '')).striptags().split())
    s = re.sub(r'(\*\*|__|^#+\s*)', '', s)
    if limit and len(s) > limit:
        s = s[:limit - 1].rsplit(' ', 1)[0].rstrip(' ,;:.\u2013\u2014-') + '\u2026'
    return s


def host(url):
    h = (urlsplit(url or '').hostname or '')
    return h[4:] if h.startswith('www.') else h


def article_path(a):
    return '/articles/' + (quote(a.slug) if re.fullmatch(r'[\w-]+', a.slug or '') else str(a.id))


def card(a, limit=220):
    """What a page shows of one Article row, with its editorial screen (editorial.screen)."""
    t = utc(a.published_at or a.created_at)
    src = (a.source_url or '').strip()
    c = {'id': a.id, 'path': article_path(a), 'title': plain(a.title), 'excerpt': plain(a.summary, limit), 'category': a.category or 'News',
         'source_url': src if src.startswith('https://') else '', 'source_host': host(src) if src.startswith('https://') else '',
         'filed': t, 'ms': int(t.timestamp() * 1000) if t else 0, 'iso': t.isoformat() if t else '', 'stamp': stamp(t),
         'cover': covers.cover(a), 'record': editorial.record(a.id)}
    c.update(editorial.screen(c))
    return c


def csrf():
    """The session's form token, created on first use, for forms whose handler checks it. A page that prints it is one visitor's own."""
    import secrets

    from flask import g, session
    g.pp_own_page = True
    if not session.get('csrf_token'):
        session['csrf_token'] = secrets.token_hex(32)
    return session['csrf_token']


def dayname(value):
    """'Oct 6, 2025'. Of a moment (seconds since 1970, or a date with a time in UTC) the day in New York; a plain day stays what it is."""
    s = str(datetime.fromtimestamp(value, timezone.utc) if isinstance(value, (int, float)) else value)
    d = utc(s).astimezone(ET) if len(s) > 10 else datetime.fromisoformat(s)
    return f'{d:%b} {d.day}, {d.year}'


# The access checks write these messages. Their code stays as it is; the pages of the design say what a plan really opens.
_SAY = {
    'Premium Hub requires a paid subscription (Operator $21/mo or higher).': 'The hub comes with Commander.',
    'Premium Hub requires a Commander ($29/mo) subscription.': 'The hub comes with Commander.',
    'Sign in to access the Premium Hub.': 'Please log in to open the hub.',
    'Commander tier required for dashboard access.': 'The member page comes with Commander.',
    'Commander tier required.': 'This page comes with Commander.',
    'Successfully subscribed! (CRM sync pending)': 'You are subscribed.',
}


def said(message):
    return _SAY.get(message, message)


def install(app):
    app.jinja_env.globals.update(pp_cover=covers.cover, pp_book=covers.book, pp_series=shows.of_book, pp_card=card, pp_article_path=article_path, pp_csrf=csrf, pp_seed=net.seed, pp_read=read,
                                 pp_today=lambda: datetime.now(ET).date())
    app.jinja_env.filters.update(stamp=stamp, plain=plain, host=host, dayname=dayname, said=said)
