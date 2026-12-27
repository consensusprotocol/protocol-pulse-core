"""Set-up shared by the design tests: the app as production runs it with PP_FEATURE_DESIGN_F on or off, sample rows, and a
record of every outbound connection a page tries to open. Runs only in the network-isolated sandbox (run_isolated.sh)."""
import os
import re
import socket
import sys
import threading
import uuid
from datetime import datetime, timedelta
from pathlib import Path

assert sorted(n for _, n in socket.if_nameindex()) == ['lo'], 'must run in the network-isolated sandbox'

ROOT = Path(__file__).resolve().parents[1]
HTTPS = 'https://localhost'
tries = []        # (page, host, True when the page itself was waiting)
_page = [None]
_main = threading.get_ident()


def _getaddrinfo(host, port, *a, **k):
    name = host.decode() if isinstance(host, bytes) else str(host)
    tries.append((_page[0], name, threading.get_ident() == _main))
    raise socket.gaierror(socket.EAI_NONAME, 'sandbox: no network')


def _connect(self, addr):
    if self.family != socket.AF_UNIX:
        tries.append((_page[0], f'{addr[0]}:{addr[1]}', threading.get_ident() == _main))
    raise ConnectionRefusedError(111, 'sandbox: no network')


def load(design):
    """The app module. No staging or preview flag, no proxy setting: what the production process has."""
    for k in list(os.environ):
        if k.lower() in ('http_proxy', 'https_proxy', 'no_proxy') or k in ('PP_STAGING', 'PP_READING_PREVIEW', 'PP_BRIEF_PREVIEW'):
            del os.environ[k]
    os.environ['PP_FEATURE_DESIGN_F'] = '1' if design else '0'
    socket.getaddrinfo, socket.socket.connect = _getaddrinfo, _connect
    sys.path.insert(0, str(ROOT / 'tests'))
    import pp_sandbox
    m = pp_sandbox.load_app()
    m.app.config['TESTING'] = False
    m.app.config['PROPAGATE_EXCEPTIONS'] = False
    return m


_n = [0]


def client(m, user=None):
    """A visitor with an address of their own, so that the rate limits never meet between tests."""
    _n[0] += 1
    c = m.app.test_client()
    c.environ_base['REMOTE_ADDR'] = '127.0.0.1'
    c.environ_base['HTTP_CF_CONNECTING_IP'] = f'203.0.113.{_n[0] % 250 + 1}' if _n[0] < 250 else f'198.51.100.{_n[0] % 250 + 1}'
    if user:
        with c.session_transaction(base_url=HTTPS) as s:
            s['_user_id'], s['_fresh'], s['csrf_token'] = str(user), True, 'csrf-test'
    return c


def get(m, path, user=None, **headers):
    _page[0] = path
    try:
        return client(m, user).get(path, base_url=HTTPS, headers={'Accept': 'text/html', **headers})
    finally:
        _page[0] = None


def user(m, tier, admin=False):
    import models
    with m.app.app_context():
        name = f'design_{tier}_{uuid.uuid4().hex[:6]}'
        u = models.User(username=name, email=f'{name}@example.test', subscription_tier=tier, is_admin=admin)
        u.set_password('correct horse battery staple')
        m.db.session.add(u)
        m.db.session.commit()
        return u.id


def seed(m, now=None):
    """Twelve public articles, two that must never be public, two feeds with episodes. Returns {name: slug}."""
    import models
    now = now or datetime.utcnow()
    covers = ('/static/images/headers/none.jpg', 'https://images.pexels.com/photos/12345/pexels-photo-12345.jpeg', '')
    kinds = ('Bitcoin', 'Mining Intel', 'Markets', 'Regulation', 'Lightning', 'Freedom Tech')
    out = {}
    with m.app.app_context():
        if models.Article.query.filter_by(slug='design-0').first():
            return {k: k for k in ('design-0', 'design-gated', 'design-hidden')}
        for i in range(12):
            a = models.Article(title=f'Bitcoin miners report quarter {i}', slug=f'design-{i}', summary=f'Two bitcoin miners said on Monday that output rose in quarter {i}.',
                               content='<h2>What happened</h2><p>Two miners published figures.</p><p>' + 'Block rewards are fixed. ' * 30 + '</p>', category=kinds[i % 6],
                               source_url='https://example.com/report', cover_image_url=covers[i % 3], published=True, created_at=now - timedelta(hours=i + 1))
            m.db.session.add(a)
            out[a.slug] = a.slug
        m.db.session.add(models.Article(title='Members report on bitcoin', slug='design-gated', summary='For members.', content='<p>SECRET-GATED-TEXT</p>' * 40, category='Bitcoin',
                                        source_url='https://example.com/g', published=True, premium_tier='commander', created_at=now - timedelta(hours=2)))
        m.db.session.add(models.Article(title='Withdrawn bitcoin report', slug='design-hidden', summary='SECRET-HIDDEN-TEXT', content='<p>SECRET-HIDDEN-TEXT</p>', category='Bitcoin',
                                        source_url='https://example.com/h', published=False, created_at=now - timedelta(hours=2)))
        for name, kind in (('Test Show', 'rss'), ('Test Channel', 'youtube')):
            f = models.MediaFeed(name=name, url=f'https://example.com/{kind}', feed_type=kind, active=True, last_synced=now)
            m.db.session.add(f)
            m.db.session.flush()
            for i in range(3):
                m.db.session.add(models.MediaEpisode(
                    feed_id=f.id, guid=f'yt:abcdefghij{i}' if kind == 'youtube' else f'g{i}', title=f'Episode {i} about bitcoin', published_at=now - timedelta(days=i),
                    audio_url='' if kind == 'youtube' else 'https://example.com/a.mp3', duration='3600',
                    source_url=f'https://www.youtube.com/watch?v=abcdefghij{i}' if kind == 'youtube' else f'https://example.com/show/ep{i}'))
        m.db.session.commit()
    out.update({'design-gated': 'design-gated', 'design-hidden': 'design-hidden'})
    return out


# Addresses that production answered with 404: where each must lead, with the design off and on.
MOVED = {
    '/news': '/articles', '/feed': '/articles', '/feed/rss': '/articles', '/feed/atom': '/articles', '/feed/json': '/articles', '/feed/opml': '/articles',
    '/rss': '/articles', '/feed/podcast': '/rss/podcasts.xml', '/feed/itunes': '/rss/podcasts.xml', '/market': '/charts', '/pulse-forecast': '/hud',
    '/signal': '/panopticon', '/alerts': '/intelligence/alerts', '/mining-intel': '/mining', '/node-watch': '/nodes', '/developers': '/intelligence/api',
    '/media-unified': '/media', '/pulse-check': '/podcasts', '/library': '/books', '/bitcoin-insurance': '/bitcoin-life-insurance',
    '/nostr-signal/roster': '/nostr', '/onboarding/': '/onboarding/commander', '/onboarding-legacy': '/onboarding/commander',
    '/intel/design-0': '/articles/design-0', '/newsletter/unsubscribe?token=t%2Bk': '/unsubscribe?token=t%2Bk',
}


def moved(m):
    """What is wrong with the old addresses: a permanent redirect, in one step, to a page that answers, and no page of ours hidden by it."""
    rules = [r.rule for r in m.app.url_map.iter_rules() if 'GET' in r.methods]
    bad = []
    for old, new in MOVED.items():
        r = get(m, old)
        end = 404 if 'token=' in new else 200  # the sample token belongs to nobody
        if (r.status_code, r.headers.get('Location')) != (301, new) or get(m, new).status_code != end or rules.count(old) > 1:
            bad.append((old, r.status_code, r.headers.get('Location'), get(m, new).status_code, rules.count(old)))
    return bad


# Addresses that are not public pages: programs, forms, sign-in steps.
NOT_PAGES = re.compile(r'^/(api/(?!playground$|dashboard$)|admin|static|logout|force-logout|oauth|auth/|login/|webhook|v1/|health|ready|video/|\.well-known|rss|robots|sitemap|go/)|'
                       r'/logout|refresh|trigger|/cron|/run-|/generate|/sync|/publish|/send|/post-|/test|\.(ico|webmanifest|xml|txt)$')


def pages(m):
    """Every argument-free address a visitor can open, from the app's own routes."""
    return sorted({r.rule for r in m.app.url_map.iter_rules() if 'GET' in r.methods and not r.arguments and not NOT_PAGES.search(r.rule)})
