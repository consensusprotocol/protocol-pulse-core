"""The Bitcoin Boomers, short clips, events, the shop, Nostr and Faye.

No page waits for another site: the show's feed and the shop's products are read by a background thread (net.cached).
What is typed in here was read at the address beside it on 27 Dec 2026; docs/integration/pages/culture.md has the list.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timezone

from flask import abort, redirect, render_template, request

from . import ROOT, net, shows
from .filters import ET, stamp, utc
from .home import _part

# ---- The Bitcoin Boomers -------------------------------------------------------------------------------------------
# https://thebitcoinboomers.com ("The Regulars") and the notes under every video of the channel.
_PANEL = (
    ('Gary Leland', 'Hall of Fame podcaster. Founder of the BitBlockBoom conference.', 'https://x.com/GaryLeland'),
    ('Lawrence Lepard', 'Sound money fund manager. Author of The Big Print.', 'https://x.com/LawrenceLepard'),
    ('Bob Burnett', 'Mining entrepreneur, founder of Barefoot Mining and once CTO of Gateway Computers.', 'https://x.com/boomer_btc'),
    ('George Bodine', 'Artist. Flew fighter jets, then airliners for Delta.', 'https://x.com/Jethroe111'))
# Questions the show's own site answers, with the episode and the minute where the panel talks about it.
_ANSWERS = tuple((q, 'https://fountain.fm/episode/' + e, at) for q, e, at in (
    ('Am I too late?', 'VV6yczWORQmGJ1IoYy4j', '13:36'),
    ('My financial advisor told me not to buy Bitcoin. Should I listen?', 'VV6yczWORQmGJ1IoYy4j', '0:38'),
    ('How can I invest in something I don’t understand?', 'VV6yczWORQmGJ1IoYy4j', '4:33'),
    ('What if the government bans Bitcoin?', 'VV6yczWORQmGJ1IoYy4j', '8:04'),
    ('Can the government take or freeze my Bitcoin?', 'Qi2tyHMtbytqHA95kpxX', '7:28'),
    ('What happens to my Bitcoin when I die?', 'Qi2tyHMtbytqHA95kpxX', '0:44'),
    ('Do I pay taxes on Bitcoin if I don’t sell?', 'gJxz8x8z0JadY1mSLvZI', '0:50'),
    ('What actually backs Bitcoin?', 'gJxz8x8z0JadY1mSLvZI', '4:28')))


def boomers():
    items = shows.boomers()
    return render_template('boomers/index.html', latest=items[0], more=items[1:9], panel=_PANEL, answers=_ANSWERS, places=shows.BOOMERS_LINKS)


def boomers_episode(slug):
    """/bitcoin-boomers/episode/<YouTube id>. The old page's three episodes were invented: their addresses lead to the show."""
    import routes_pages
    if any(slug == e['slug'] for e in routes_pages._BOOMERS_EPISODES):
        return redirect('/bitcoin-boomers', code=301)
    items = shows.boomers()
    found = next((e for e in items if e['id'] == slug), None)
    return render_template('boomers/episode.html', episode=found, more=[e for e in items if e is not found][:4], places=shows.BOOMERS_LINKS), 200 if found else 404


def boomers_card(slug):
    """A 1200 x 630 picture of an episode, to be photographed for social media."""
    found = next((e for e in shows.boomers() if e['id'] == slug), None)
    return render_template('boomers/social_card.html', episode=found) if found else abort(404)


# ---- Short clips ---------------------------------------------------------------------------------------------------
def _shorts():
    """The Shorts of the shows we follow. /media lists their full episodes and leaves these out."""
    import models
    from . import media
    E, F = models.MediaEpisode, models.MediaFeed
    rows = (models.db.session.query(E.title, E.source_url, E.published_at, F.name).join(F, E.feed_id == F.id)
            .filter(F.active.is_(True), E.published_at.isnot(None), E.source_url.like('%/shorts/%'))
            .order_by(E.published_at.desc()).limit(400).all())
    out = []
    for r in rows:
        video, title, show = r.source_url.rsplit('/', 1)[-1], media.title(r.title), media._NAMES.get(r.name, r.name)
        if not re.fullmatch(r'[\w-]{11}', video) or not title:
            continue
        if r.name in media._BROAD and (not media._ABOUT.search(title) or media._OTHER.search(title)):
            continue
        out.append({'video': video, 'title': title, 'show': show, 'slug': media.slug(show), 'iso': utc(r.published_at).isoformat(), 'stamp': stamp(r.published_at, time=False)})
    return out


def _stills(videos):
    """{video: still}. Some Shorts have an upright still, all have the wide one whose middle is the same picture, and either
    can be the lighter one, by up to 230 KB. '' means that neither exists: the video was taken down."""
    entry, out = net.cached('clip-stills', None, 10 ** 9, 10 ** 9), {}
    for v in videos:
        out[v], sizes = (entry['value'] if entry else {}).get(v, ''), {}
        for name in () if out[v] else ('oardefault', 'hq720'):
            req = urllib.request.Request(f'https://i.ytimg.com/vi_webp/{v}/{name}.webp', headers={'User-Agent': 'website/1.0'}, method='HEAD')
            try:
                with urllib.request.urlopen(req, timeout=8) as r:
                    sizes[name] = int(r.headers.get('Content-Length') or 10 ** 6)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
        out[v] = out[v] or min(sizes, key=sizes.get, default='')
    return out


def clips():
    from .reading import _pager
    items = _part('clips', _shorts, [])
    videos = [c['video'] for c in items]
    entry = net.cached('clip-stills', lambda: _stills(videos), 3600, 30 * 86400)
    stills = entry['value'] if entry else {}
    items = [{**c, 'still': stills.get(c['video'], 'hq720')} for c in items if stills.get(c['video'], 'hq720')]
    names = {c['slug']: c['show'] for c in items}
    show = request.args.get('show', '')
    if show and show not in names:
        abort(404)
    found = [c for c in items if not show or c['slug'] == show]
    pager = _pager(max(1, min(request.args.get('page', 1, type=int) or 1, 100)), len(found), per=8, show=show or None)
    return render_template('clips_gallery.html', clips=found[pager['offset']:pager['offset'] + 8], names=names, show=show, pager=pager)


# ---- Events --------------------------------------------------------------------------------------------------------
# Name, first day, last day, place, what it is, the organiser's own page. An event leaves the list the day after it ends.
_EVENTS = (
    ('BitcoinDay Naples', date(2027, 1, 16), date(2027, 1, 16), 'Naples, Florida', '', 'https://bitcoinday.io'),
    ('Plan ₿ Forum El Salvador', date(2027, 1, 29), date(2027, 1, 30), 'San Salvador, El Salvador', 'Two days on Bitcoin, economics and free speech.', 'https://planb.sv'),
    ('BitBlockBoom', date(2027, 4, 1), date(2027, 4, 4), 'Fort Worth, Texas', 'The tenth edition. Founded by Gary Leland of The Bitcoin Boomers.', 'https://www.bitblockboom.com'),
    ('BTC Prague', date(2027, 5, 6), date(2027, 5, 8), 'Prague, Czechia', 'Three days, Bitcoin only, with a cheaper expo ticket for newcomers.', 'https://btcprague.com'),
    ('Bitcoin 2027', date(2027, 7, 15), date(2027, 7, 17), 'Music City Center, Nashville', 'The flagship conference of BTC Inc, the publisher of Bitcoin Magazine.', 'https://conference.b.tc'),
    ('Bitcoin Hong Kong', date(2027, 8, 26), date(2027, 8, 27), 'Hong Kong Convention and Exhibition Centre', 'BTC Inc’s conference for Asia.', 'https://asia.b.tc/2027'))


def _days(a, b):
    """'Jan 16, 2027', 'Jan 29–30, 2027' or 'Apr 30 – May 2, 2027'."""
    if a == b:
        return f'{a:%b} {a.day}, {a.year}'
    return f'{a:%b} {a.day}–{b.day}, {b.year}' if a.month == b.month else f'{a:%b} {a.day} – {b:%b} {b.day}, {b.year}'


def upcoming(today=None):
    today = today or datetime.now(ET).date()
    return [{'name': n, 'iso': a.isoformat(), 'days': _days(a, b), 'place': p, 'about': t, 'url': u} for n, a, b, p, t, u in _EVENTS if b >= today]


def naples(items):
    return next((e for e in items if e['name'] == 'BitcoinDay Naples'), None)


def events(today=None):
    items = upcoming(today)
    first = naples(items)
    return render_template('events.html', naples=first, events=[e for e in items if e is not first])


# ---- The shop ------------------------------------------------------------------------------------------------------
def _read_products():
    from routes_helpers import printful_service as shop
    found = [shop.format_product_for_display(p) for p in shop.get_store_products()]
    found = [p for p in found if p.get('variants') and not p.get('is_ignored')]
    if not found:  # also what the service returns when Printful does not answer: then the last list stays for a day
        raise ValueError('no products')
    return found


def merch():
    """Printful needs one request per product. Until now every view of the page made them all; now one thread does, every 15 minutes."""
    from routes_helpers import printful_service as shop
    entry = net.cached('merch', _read_products, 900, 86400) if shop.api_key else None
    return render_template('merch.html', products=entry['value'] if entry else [], connected=bool(shop.api_key))


# ---- Nostr ---------------------------------------------------------------------------------------------------------
def nostr():
    """Posts and relay readings come from our own monitor. The service falls back to its oldest posts and to a file that may be
    months old, so only posts of the last two days and relays heard in the last day are shown."""
    from services.nostr_service import get_relay_status, get_top_content
    now = datetime.now(timezone.utc)
    posts = [{**p, 'stamp': stamp(datetime.fromtimestamp(p['created_at'], timezone.utc))}
             for p in _part('nostr posts', lambda: get_top_content(limit=20), []) if 0 <= time.time() - (p.get('created_at') or 0) < 2 * 86400]
    relays = []
    for r in _part('nostr relays', get_relay_status, []):
        at = utc(r.get('last_event_at'))
        if at and 0 <= (now - at).total_seconds() < 86400:
            relays.append({'name': r['relay'].replace('wss://', ''), 'stamp': stamp(at), 'fresh': (now - at).total_seconds() < 900})
    return render_template('nostr.html', posts=posts[:8], relays=relays, npub=os.environ.get('NOSTR_NPUB') or 'npub1a38uwcec9u4pqd4dutezcfg3ujfapfm90vzzjtkq9cs2u5tws50stujyhm')


# ---- Faye ----------------------------------------------------------------------------------------------------------
def faye():
    """Reading a photo or a message costs money, and that can be switched off (routes_helpers.paid_call_allowed). The page then
    says so and shows the rules, instead of three buttons that fail."""
    try:
        wallet = json.loads((ROOT / 'data' / 'donation_wallets.json').read_text())['karen_faye']['address']
    except (OSError, ValueError, KeyError):
        wallet = ''
    return render_template('faye.html', wallet=wallet if re.fullmatch(r'bc1[a-z0-9]{39,59}', wallet) else '',
                           check=os.environ.get('PP_PAID_PUBLIC_ENABLED', '1').strip() != '0')
