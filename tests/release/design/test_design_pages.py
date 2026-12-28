"""Design on: every public page has the new look, sound structure and working links, and hides what must stay hidden."""
import html
import json
import re
import time
import uuid
from datetime import datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path

import flask
import pytest

import design_box as box

m = box.load(True)
SLUGS = box.seed(m)
BARE = {'/offline'}             # must work without style sheets or a database
ANSWERS = {'/sentry': 404, '/yield': 404, '/books/market': 404, '/unsubscribe': 400}
PAGES = [p for p in box.pages(m)] + ['/articles/' + SLUGS['design-0'], '/category/regulation', '/search?q=bitcoin', '/articles?page=2', '/media?show=test-show',
                                     '/media?kind=listen', '/books?q=lepard&view=list', '/no-such-page']
TURNSTILE = 'https://challenges.cloudflare.com/turnstile/'
ODD = ['bitcoin%00x', '%00', '%22', 'a%22b', 'NEAR(', 'AND', '*', 'title:bitcoin', '%27%20OR%201=1', '%ED%A0%80', 'a+' * 900, 'x&page=99999999999999999999', 'x&page=-3', 'x&page=abc', 'x&category=%00']
IDENTITY = re.compile(r'#dc2626|#ef4444|#b91c1c|bootstrap(\.bundle)?(\.min)?\.(css|js)|font-?awesome|cdnjs\.cloudflare|cdn\.jsdelivr|unpkg\.com|fonts\.(googleapis|gstatic)|three(\.module)?(\.min)?\.js', re.I)


class Doc(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags, self.title, self.inline, self._in, self._buf = [], '', [], None, ''
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if tag in ('title', 'script'):
            self._in, self._buf = (tag, a), ''

    def handle_data(self, data):
        if self._in:
            self._buf += data

    def handle_endtag(self, tag):
        if self._in and tag == self._in[0]:
            if tag == 'title' and not self.title:
                self.title = self._buf.strip()
            if tag == 'script' and not self._in[1].get('src'):
                self.inline.append((self._in[1].get('type', ''), self._buf))
            self._in = None

    def all(self, tag):
        return [a for t, a in self.tags if t == tag]


_seen = {}


LABELLED = re.compile(r'<(?:a|button|summary)\b[^>]*\saria-label="([^"]*)"[^>]*>(.*?)</(?:a|button|summary)>', re.S)
DRAWN = re.compile(r'<svg.*?</svg>|<(\w+)[^>]*aria-hidden="true".*?</\1>|<[^>]+>', re.S)


def _words(s):
    return re.sub(r'[\W_]+', ' ', html.unescape(s).lower()).strip()


def page(path):
    if path not in _seen:
        _seen[path] = box.get(m, path)
    return _seen[path]


def html_pages():
    return PAGES


@pytest.mark.parametrize('path', html_pages())
def test_page(path):
    r = page(path)
    want = ANSWERS.get(path, 404 if path == '/no-such-page' else 200)
    if 300 <= r.status_code < 400:
        assert r.headers['Location'].startswith(('/', 'https://')) and want == 200
        return
    assert r.status_code == want
    if r.mimetype != 'text/html':
        return
    text = r.get_data(as_text=True)
    d = Doc(text)
    assert not IDENTITY.search(text), IDENTITY.search(text)
    assert path in BARE or 'css/pp-system.css' in text
    assert len(d.all('h1')) == 1 and len(d.all('main')) == 1
    assert 5 <= len(d.title) <= 90, d.title
    assert d.all('html')[0].get('lang') == 'en'
    if path in BARE:
        return
    metas = {a.get('name') or a.get('property'): a.get('content') for a in d.all('meta')}
    assert metas.get('description') and metas.get('og:title') and metas.get('og:image', '').startswith('https://')
    canon = [a['href'] for a in d.all('link') if a.get('rel') == 'canonical']
    assert len(canon) == 1 and canon[0].startswith('https://protocolpulse.io/')
    for a in d.all('script'):
        src = a.get('src')
        assert not src or src.startswith('/static/') or src.startswith(TURNSTILE), src
        assert not src or 'defer' in a or 'async' in a, f'{src} blocks the first paint'
    for a in d.all('img'):
        assert 'alt' in a, a
    for name, words in LABELLED.findall(text):  # who speaks to the computer says the words they see: the name of a control must hold them
        assert _words(DRAWN.sub(' ', words)) in _words(name), (name, words[:120])
    form = {}
    for tag, a in d.tags:  # without its script a form must not put what was typed into the address, where logs keep it
        form = a if tag == 'form' else form
        if tag == 'input' and a.get('type') in ('email', 'password') and a.get('name'):
            assert form.get('method', '').lower() == 'post', a
    ids = [a['id'] for _, a in d.tags if a.get('id')]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    lost = {(k, x) for _, a in d.tags for k in ('aria-labelledby', 'aria-describedby', 'aria-controls', 'for') for x in (a.get(k) or '').split() if x not in ids}
    assert not lost, f'a label that points to nothing: {lost}'
    code = [body for kind, body in d.inline if kind not in ('application/json', 'application/ld+json')]
    assert len(code) == 1 and 'pp-theme' in code[0], f'{len(code)} inline scripts'
    for kind, body in d.inline:
        if kind.endswith('json'):
            json.loads(body)


def test_every_internal_link_answers():
    seen, bad = {}, []
    for path in html_pages():
        r = page(path)
        if r.status_code != 200 or r.mimetype != 'text/html':
            continue
        for a in Doc(r.get_data(as_text=True)).all('a'):
            href = (a.get('href') or '').split('#')[0]
            if href.startswith('https://protocolpulse.io/'):
                href = href[len('https://protocolpulse.io'):]
            if href.startswith('/') and not href.startswith('//'):
                seen.setdefault(href, path)
    assert len(seen) > 60
    for href, where in sorted(seen.items()):
        if href.startswith(('/static/', '/logout')):
            ok = href.startswith('/logout') or (box.ROOT / href.split('?')[0].lstrip('/')).is_file()
            if not ok:
                bad.append((href, where, 'missing file'))
            continue
        s = box.get(m, href).status_code
        if s >= 400 and s != 429:
            bad.append((href, where, s))
    assert not bad, bad


def test_admin_and_old_look_untouched():
    env = m.app.jinja_env
    assert not (box.ROOT / 'templates' / 'f' / 'admin').exists()
    for name in ('base.html', 'admin/base_admin.html', 'admin/dashboard.html'):
        if (box.ROOT / 'templates' / name).exists():
            assert Path(env.get_template(name).filename) == box.ROOT / 'templates' / name


def test_article_texts_as_they_are_stored():
    """Labels of the writing template stay off the page, a word in square brackets that belongs to the text stays; a description that only repeats the headline gives way."""
    from design_f import reading
    body = reading._body('<h1>Title</h1>\n<p class="x">[HOOK] Miners sold.</p><p>[BITCOIN LENS \u2014 only if natural, otherwise skip]</p><p><strong>[ANALYSIS \u2014 paragraph 2]</strong> Fees rose.</p>'
                         '<p>[CLOSE]So it goes.</p><p>"[Trump] won", the paper said, in a [close] race.</p>')
    assert body == '<h2>Title</h2>\n<p class="x">Miners sold.</p><p>Fees rose.</p><p>So it goes.</p><p>"[Trump] won", the paper said, in a [close] race.</p>', body
    a = type('A', (), {'title': 'State of the Network', 'summary': '', 'seo_description': '<h2>State of the Network</h2>'})()
    text = 'The hashrate rose for the third week in a row while fees stayed low, two pools said.'
    assert reading._description(a, f'<h2>State of the Network</h2><p>{text}</p>') == text
    assert reading._description(a, '') == a.title
    a.seo_description = 'Two miners published figures for the quarter, and both of them sold bitcoin.'
    assert reading._description(a, f'<p>{text}</p>') == a.seo_description


def test_withdrawn_articles_appear_nowhere():
    assert box.get(m, '/articles/design-hidden').status_code == 404
    for path in ('/', '/articles', '/search?q=withdrawn', '/category/Bitcoin', '/sitemap.xml', '/articles/design-0'):
        body = box.get(m, path).data
        assert b'SECRET-HIDDEN' not in body and b'design-hidden' not in body and b'Withdrawn bitcoin' not in body, path


def test_articles_marked_for_a_plan_stay_off_the_homepage():
    """Nothing on the site enforces articles.premium_tier (no article uses it); the homepage at least never leads with one."""
    assert b'design-gated' not in box.get(m, '/').data


def test_member_pages_need_a_member():
    free, com = box.user(m, 'free'), box.user(m, 'commander')
    for path in ('/dashboard', '/hub', '/commander/dashboard', '/terminal/account', '/subscription/success'):
        r = box.get(m, path)
        assert r.status_code == 302 and '/login' in r.headers['Location'], path
        assert box.get(m, path, user=com).status_code in (200, 302), path
    for path in ('/dashboard', '/hub', '/commander/dashboard', '/terminal/account'):
        assert box.get(m, path, user=com).status_code == 200, path
        assert box.get(m, path, user=free).status_code == 302, path


def test_old_addresses_lead_on():
    assert box.moved(m) == []
    assert box.get(m, '/newsletter').status_code == 200  # a page of its own now
    old = '/bitcoin-boomers/episode/'
    for slug in ('cpa-wrong-about-bitcoin', 'pension-crisis-nobody-talks-about', 'passing-sats-to-grandkids'):  # invented episodes, opened until December
        r = box.get(m, old + slug)
        assert (r.status_code, r.headers['Location']) == (301, '/bitcoin-boomers')
    assert box.get(m, old + 'nobody').status_code == 404


def test_the_unsubscribe_link_works():
    import models
    with m.app.app_context():
        m.db.session.add(models.NewsletterSubscriber(email='leaver@example.test', unsubscribe_token='leave-me', subscribed=True))
        m.db.session.commit()
    here = box.client(m).get('/newsletter/unsubscribe?token=leave-me', base_url=box.HTTPS)  # as in the emails of March
    r = box.get(m, here.headers['Location'])
    assert r.status_code == 200 and b'You are unsubscribed.' in r.data and b'pp-system.css' in r.data
    with m.app.app_context():
        assert not models.NewsletterSubscriber.query.filter_by(email='leaver@example.test').one().subscribed
    for path, status in (('/unsubscribe?token=nobody', 404), ('/unsubscribe', 400)):
        r = box.get(m, path)
        assert r.status_code == status and b'This link does not work.' in r.data and b'pp-system.css' in r.data
        assert b'<meta name="referrer" content="no-referrer">' in r.data  # the address holds the reader's token


def test_set_password_page_keeps_the_rules_of_its_handler():
    import models
    one = box.user(m, 'free')

    def send(token='csrf-test', **form):
        return box.client(m, one).post('/account/set-password', base_url=box.HTTPS, headers={'Accept': 'text/html'}, data={'csrf_token': token, **form})

    def holds(word):
        with m.app.app_context():
            return m.db.session.get(models.User, one).check_password(word)
    r = box.get(m, '/account/set-password', user=one)
    assert r.status_code == 200 and b'pp-system.css' in r.data and b'value="csrf-test"' in r.data and r.headers['Cache-Control'].startswith('private')
    assert '/login' in box.get(m, '/account/set-password').headers['Location']
    for form, says in (({'password': 'short', 'confirm': 'short'}, b'Use at least 12 characters.'), ({'password': 'a long enough one', 'confirm': 'another long one'}, b'The two passwords do not match.')):
        r = send(**form)
        assert r.status_code == 200 and says in r.data and b'pp-system.css' in r.data and holds('correct horse battery staple')
    assert send('wrong', password='a long enough one', confirm='a long enough one').status_code in (400, 403) and holds('correct horse battery staple')
    r = send(password='a long enough one', confirm='a long enough one')
    assert (r.status_code, r.headers['Location']) == (302, '/') and holds('a long enough one')


def test_a_member_also_sees_our_error_pages_while_the_database_is_down(monkeypatch):
    from sqlalchemy.exc import OperationalError

    def gone(user_id):
        raise OperationalError('SELECT', {}, OSError(5, 'disk I/O error'))
    monkeypatch.setattr(m.login_manager, '_user_callback', gone)
    r = box.get(m, '/no-such-page', user=1)
    assert r.status_code == 404 and b'pp-system.css' in r.data and b'href="/login"' in r.data
    r = box.get(m, '/dashboard', user=1)  # a member's own page is not shown to a visitor, nor sent to the login
    assert r.status_code == 500 and b'Something went wrong on our side' in r.data


def test_a_payment_reaches_the_account(monkeypatch):
    """Of the three Commander checkouts of web-rc9 only /terminal/checkout tells Stripe the plan and the account. The site's signed
    webhook does nothing for a payment that names no plan, so every button leads to that one."""
    import models
    import stripe
    from services.monetization_service import monetization_service
    sent = []
    monkeypatch.setenv('STRIPE_SECRET_KEY', 'none')
    monkeypatch.setenv('STRIPE_WEBHOOK_SECRET', 'none')
    monkeypatch.setattr(monetization_service, 'initialized', True)
    monkeypatch.setattr(stripe.checkout.Session, 'create', lambda **k: sent.append(k) or type('Session', (), {'url': 'https://stripe.test/pay', 'id': 'cs_1'}))
    monkeypatch.setattr(stripe.Webhook, 'construct_event', lambda *a: {'type': 'checkout.session.completed', 'data': {'object': {
        'metadata': sent[-1].get('metadata', {}), 'customer_email': sent[-1].get('customer_email'), 'customer_details': {'email': mail}}}})

    def plan_after(path):
        assert box.get(m, path, user=one).headers['Location'] == 'https://stripe.test/pay'
        assert box.client(m).post('/webhook/stripe', base_url=box.HTTPS, data=b'{}').status_code in (200, 400)
        with m.app.app_context():
            return m.db.session.get(models.User, one).subscription_tier
    one = box.user(m, 'free')
    with m.app.app_context():
        mail = m.db.session.get(models.User, one).email
    assert (plan_after('/checkout/commander'), plan_after('/terminal/checkout')) == ('free', 'commander')

    free, member = box.user(m, 'free'), box.user(m, 'commander')
    for path in ('/join', '/commander', '/value-stream'):
        for who, says in ((None, 'Log in and activate'), (free, 'Activate Commander'), (member, None)):
            t = box.get(m, path, user=who).get_data(as_text=True)
            assert '/checkout/commander' not in t and ('href="/terminal/checkout"' in t) == bool(says) and (says or '') in t, (path, says)
    here = box.get(m, '/terminal/checkout').headers['Location']
    assert here.startswith('/login?next=') and b'choose Commander again to pay' in box.get(m, here).data and b'to pay' not in box.get(m, '/login').data
    assert box.get(m, '/intelligence?activated=1?session_id=cs_1').headers['Location'] == '/commander/welcome'  # Stripe's way back
    assert box.get(m, '/intelligence').headers['Location'] == '/terminal'


def test_the_drafts_tool_is_for_administrators():
    assert [box.get(m, '/sentry', user=u).status_code for u in (None, box.user(m, 'commander'), box.user(m, 'free', admin=True))] == [404, 404, 200]


def test_the_sponsors_private_page():
    """One campaign that was seen and clicked, one that never was. Its address is the only key to it, so no other site may learn it."""
    import models
    now = datetime.utcnow()
    with m.app.app_context():
        s = models.Sponsor(name='Test sponsor')
        m.db.session.add(s)
        m.db.session.flush()
        seen, quiet = (models.SponsorCampaign(sponsor_id=s.id, name=f'Campaign {k}', dashboard_token=uuid.uuid4().hex, start_date=now - timedelta(days=9), end_date=now + timedelta(days=n))
                       for k, n in (('seen', 9), ('quiet', -2)))
        m.db.session.add_all([seen, quiet])
        m.db.session.flush()
        m.db.session.add_all([models.AdImpression(campaign_id=seen.id, page_path=p) for p in ('/', '/', '/articles', 'javascript:alert(1)')] + [models.AdClick(campaign_id=seen.id)])
        m.db.session.commit()
        keys = seen.dashboard_token, quiet.dashboard_token
    pages = [box.get(m, '/sponsor/dashboard/' + k) for k in keys]
    one, two = (r.get_data(as_text=True) for r in pages)
    assert [r.status_code for r in pages] == [200, 200] and box.get(m, '/sponsor/dashboard/nobody').status_code == 404
    assert '25.0%' in one and 'Front page' in one and 'href="javascript' not in one and 'Ended' not in one
    assert 'none yet' in two and 'Nothing was counted' in two and 'Ended' in two
    assert all('<meta name="referrer" content="no-referrer">' in t and 'noindex' in t for t in (one, two))


def test_a_prepared_post_without_replies():
    import models
    with m.app.app_context():
        rows = [models.LaunchSequence(primary_post_copy='A post', thread_replies=r) for r in (None, 'not json', '["Part two"]')]
        m.db.session.add_all(rows)
        m.db.session.commit()
        ids = [r.id for r in rows]
    boss = box.user(m, 'free', admin=True)
    assert ['Part two' in box.get(m, f'/launch-console/{i}', boss).get_data(as_text=True) for i in ids] == [False, False, True]
    assert all(box.get(m, f'/launch-console/{i}', boss).status_code == 200 for i in ids) and box.get(m, f'/launch-console/{ids[0]}').status_code != 200


def test_a_mood_index_with_words_we_do_not_know(monkeypatch):
    from design_f import markets
    today = int(time.time() // 86400)
    rows = [(today - n, 40 + n % 9, 'Calm') for n in range(400, -1, -1)]
    monkeypatch.setattr(markets, 'reading', lambda key: {'at': time.time(), 'value': rows} if key == 'mood_year' else None)
    r = box.get(m, '/sentiment')
    assert r.status_code == 200 and b'Days in each mood' in r.data


def test_partner_links_work_without_their_file(monkeypatch, tmp_path):
    from design_f import tools
    assert box.get(m, '/go/meanwhile').headers['Location'].startswith('https://application.meanwhile.bm/')
    assert box.get(m, '/go/rns').headers['Location'].startswith('https://rns.id/')
    assert box.get(m, '/go/nobody').headers['Location'] == '/logistics'
    monkeypatch.setattr(tools, 'ROOT', tmp_path)
    assert box.get(m, '/go/meanwhile').headers['Location'] == '/logistics'


def test_contact_keeps_what_was_typed():
    c = box.client(m)
    with c.session_transaction(base_url=box.HTTPS) as s:
        s['csrf_token'] = 'csrf-test'
    r = c.post('/contact', base_url=box.HTTPS, headers={'Accept': 'text/html'}, data={'csrf_token': 'csrf-test', 'name': 'Ada "A"', 'email': '', 'subject': 'correction', 'message': '<b>The date is wrong.</b>'})
    t = r.get_data(as_text=True)
    assert r.status_code == 200 and 'Please fill in name, email, and message.' in t
    assert 'value="Ada &#34;A&#34;"' in t and '&lt;b&gt;The date is wrong.&lt;/b&gt;</textarea>' in t and '<option value="correction" selected>' in t


def test_a_page_with_a_key_is_not_kept_by_anyone():
    r = box.get(m, '/subscribe/terminal/success?session_id=none')
    assert r.status_code == 200 and r.headers['Cache-Control'] == 'private, no-store'
    for path in ('/donate', '/contact', '/login'):  # a form token is one visitor's own
        r = box.get(m, path)
        assert 'name="csrf_token" value="' in r.get_data(as_text=True) and r.headers['Cache-Control'].startswith('private'), path


def test_error_pages():
    r = box.get(m, '/no-such-page')
    assert r.status_code == 404 and b'<h1' in r.data and b'pp-system.css' in r.data
    c = box.client(m)
    codes = [c.get('/contact', base_url=box.HTTPS, headers={'Accept': 'text/html'}).status_code for _ in range(5)]
    assert 429 in codes, codes
    r = c.get('/contact', base_url=box.HTTPS, headers={'Accept': 'text/html'})
    assert r.status_code == 429 and b'<h1' in r.data
    for page in ('429.html', '500.html'):  # after a form was sent, "Try again" would ask for an address that only takes forms
        for method, again in (('GET', True), ('POST', False)):
            with m.app.test_request_context('/donate', method=method):
                assert ('Try again</a>' in flask.render_template(page)) == again


@pytest.mark.parametrize('q', ODD, ids=range(len(ODD)))
def test_odd_searches_are_answered(q):
    assert box.get(m, '/search?q=' + q).status_code == 200


def test_a_broken_search_does_not_say_nothing_matches(monkeypatch):
    import sqlalchemy
    from design_f import reading
    monkeypatch.setattr(reading, 'text', lambda s: sqlalchemy.text(s.replace('articles_fts', 'articles_gone')))
    r = box.get(m, '/search?q=bitcoin')
    assert r.status_code == 503 and b'The search does not answer right now' in r.data and b'Nothing matches' not in r.data


def test_a_figure_from_several_readings_names_them_all(monkeypatch):
    from design_f import markets
    assert 'Income per petahash</h2><div class="np__s">Not available right now.' in box.get(m, '/mining').get_data(as_text=True)
    monkeypatch.setattr(markets, 'reading', lambda key: {'at': time.time(), 'value': {'reward': 451.0, 'fees': 1.5, 'last': 930000}} if key == 'rewards_day' else None)
    assert '<div class="np" data-state="hash price"><h2 class="np__h">Income per petahash <i class="st-dot">' in box.get(m, '/mining').get_data(as_text=True)


def test_alert_statistics_keep_the_rule_of_their_handler():
    """Members get the figures, everybody else gets the page that /intelligence/demo shows."""
    def title(path, user=None):
        return re.search(r'<title>(.*?)</title>', box.get(m, path, user).get_data(as_text=True))[1]
    assert title('/intelligence/alerts/stats') == title('/intelligence/alerts/stats', box.user(m, 'free')) == title('/intelligence/demo')
    assert title('/intelligence/alerts/stats', box.user(m, 'commander')) == title('/intelligence/stats') != title('/intelligence/demo')
