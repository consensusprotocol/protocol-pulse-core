"""Book Terminal: the registry's curated fields, /books and the Media page's feed thumbnails.

What web-rc9 ships: links are plain Amazon links unless PP_AFFILIATE_ENABLED=1, sales ranks are
withheld until data rights are settled, and /books/market answers 404 outside private staging.
The sample market page, its rules and the collector rewrite are held on branch book-terminal
(0704f9fe5) with their own tests.

No network: sockets are refused. Pages render through the real blueprint and templates with a
stub base (the site's base needs the whole app).

Run: python3 -m pytest -q tests/books/ -p no:cacheprovider
"""
import copy
import html
import json
import re
import socket
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / 'core'))

import affiliate  # noqa: E402
import books_registry  # noqa: E402

STUB_BASE = ('<!doctype html><html><head><title>{% block title %}{% endblock %}</title>{% block head %}{% endblock %}'
             '</head><body><main>{% block content %}{% endblock %}</main>{% block scripts %}{% endblock %}</body></html>')
SITE_ICON = 'https://bitcoinmagazine.com/wp-content/uploads/2024/09/cropped-Bitcoin-Magazine-glyph-black-01-32x32.png'
PLAIN_NOTE = 'Book links open Amazon in a new tab.'


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError('network access attempted in a book terminal test')
    monkeypatch.setattr(socket.socket, 'connect', refuse)
    monkeypatch.setattr(socket.socket, 'connect_ex', refuse)
    monkeypatch.setattr(socket, 'getaddrinfo', refuse)


@pytest.fixture(autouse=True)
def release_defaults(monkeypatch):
    """The production defaults: no referral tag, no private staging pages."""
    for name in ('PP_AFFILIATE_ENABLED', 'AMAZON_ASSOCIATE_TAG', 'PP_STAGING', 'PP_READING_PREVIEW'):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture(scope='module')
def client():
    from flask import Flask
    from jinja2 import ChoiceLoader, DictLoader, FileSystemLoader
    import routes_books
    app = Flask('book_terminal_test', template_folder=str(ROOT / 'templates'), static_folder=str(ROOT / 'static'))
    app.jinja_loader = ChoiceLoader([DictLoader({'base.html': STUB_BASE, 'pp26.html': STUB_BASE}),
                                     FileSystemLoader(str(ROOT / 'templates'))])
    app.register_blueprint(routes_books.books_bp)
    return app.test_client()


def visible_text(page):
    page = re.sub(r'<(script|style)\b.*?</\1>', ' ', page, flags=re.S | re.I)
    return html.unescape(re.sub(r'<[^>]+>', ' ', page))


def shown_books(page):
    """Slugs of the /books cards rendered without the hidden attribute."""
    return re.findall(r'<li class="bt-book" id="book-([a-z0-9-]+)"[^>]*?(?<!hidden)>', page)


# ── Registry ─────────────────────────────────────────────────────────────────

def test_registry_curated_fields():
    doc = json.loads((ROOT / 'data' / 'books' / 'registry.json').read_text(encoding='utf-8'))
    categories = set(doc['categories'])
    assert categories == {'Bitcoin', 'Money & Macro', 'Technology', 'History', 'Strategy', 'Economics'}
    pathway_ids = [p['id'] for p in doc['pathways']]
    steps = {pid: [] for pid in pathway_ids}
    for book in doc['books']:
        assert book['categories'] and set(book['categories']) <= categories, book['slug']
        d = book['description']
        assert '\n' not in d and 20 < len(d) <= 180 and d.endswith('.'), book['slug']
        assert not re.search('["“”]', d), f'{book["slug"]}: a description quotes no one'
        assert isinstance(book['pub_year'], int) and 1990 <= book['pub_year'] <= 2026, book['slug']
        assert re.match(r'(Open Library edition record|Amazon US product page) \(.+\), checked 2026-11-24$', book['pub_year_source'])
        for member in book.get('pathways', []):
            steps[member['id']].append(member['step'])
            assert member['note'].strip()
        for link in book.get('free_resources', []) + book.get('related_media', []):
            assert link['url'].startswith('https://') and link['label'].strip()
        assert 'publisher_link' not in book  # none verified (The Fiat Standard's store page answered 429)
    for pid, numbers in steps.items():
        assert sorted(numbers) == list(range(1, len(numbers) + 1)) and len(numbers) >= 2, pid
    featured = next(b for b in doc['books'] if b['slug'] == doc['featured'])
    assert featured['pp_series']


def test_related_media_only_for_series_books_and_only_urls_already_in_the_repo():
    routes_pages = (ROOT / 'core' / 'routes_pages.py').read_text(encoding='utf-8')
    with_media = [b for b in books_registry.load_registry() if b.get('related_media')]
    assert {b['slug'] for b in with_media} == {b['slug'] for b in books_registry.load_registry() if b.get('pp_series')}
    for book in with_media:
        for media in book['related_media']:
            key = re.search(r'(?:v=|list=)([A-Za-z0-9_-]+)', media['url']).group(1)
            assert key in routes_pages, f'{book["slug"]}: {media["url"]} is not a link the site already uses'


def test_free_editions_and_formats():
    by_slug = {b['slug']: b for b in books_registry.load_registry()}
    assert books_registry.free_alt(by_slug['softwar']) == 'https://hdl.handle.net/1721.1/153030'
    assert books_registry.purchase_label(by_slug['the-fiat-standard']) == 'Kindle on Amazon'
    assert [s for s, b in by_slug.items() if books_registry.purchase_label(b) != 'Buy on Amazon'] == ['the-fiat-standard']


@pytest.mark.parametrize('breakage, message', [
    (lambda d: d['books'][0]['categories'].append('Crypto'), 'categories'),
    (lambda d: d['books'][0].update(description=''), 'lacks'),
    (lambda d: next(b for b in d['books'] if b['slug'] == 'mastering-bitcoin')['pathways'][0].update(step=7), 'steps'),
    (lambda d: next(b for b in d['books'] if b['slug'] == 'softwar')['free_resources'][0].update(url='http://hdl.handle.net/1721.1/153030'), 'https'),
    (lambda d: d.update(featured='softwar'), 'featured'),
    (lambda d: d['books'][0].pop('pub_year_source'), 'pub_year'),
])
def test_registry_loader_refuses_a_broken_registry(tmp_path, breakage, message):
    doc = json.loads((ROOT / 'data' / 'books' / 'registry.json').read_text(encoding='utf-8'))
    broken = copy.deepcopy(doc)
    breakage(broken)
    path = tmp_path / 'registry.json'
    path.write_text(json.dumps(broken), encoding='utf-8')
    with pytest.raises(ValueError, match=message):
        books_registry.load_registry(path)


def test_library_view_comes_from_the_registry():
    lib = books_registry.library('protocolpulse-20')
    registry = books_registry.load_registry()
    assert [e['slug'] for e in lib['series']] == [b['slug'] for b in registry if b.get('pp_series')]
    assert len(lib['series']) + len(lib['essential']) == lib['count'] == len(registry) == 18
    assert lib['featured']['slug'] == 'the-big-print' and lib['featured']['series_url'].startswith('https://www.youtube.com/')
    for p in lib['pathways']:
        assert [s['step'] for s in p['steps']] == list(range(1, len(p['steps']) + 1))
    entry = json.dumps(lib)
    assert 'rank' not in entry.lower().replace('rank_nov24', '') and 'bestseller' not in entry.lower()


def test_registry_refuses_an_exact_date_outside_pub_year(tmp_path):
    doc = json.loads((ROOT / 'data' / 'books' / 'registry.json').read_text(encoding='utf-8'))
    book = next(b for b in doc['books'] if b['slug'] == 'the-big-print')
    book['pub_year'] = 2024     # its source says February 3, 2025
    path = tmp_path / 'registry.json'
    path.write_text(json.dumps(doc), encoding='utf-8')
    with pytest.raises(ValueError, match='2025-02-03'):
        books_registry.load_registry(path)


# ── /books ───────────────────────────────────────────────────────────────────

def test_books_page_renders_every_title_without_rank_numbers(client):
    resp = client.get('/books')
    assert resp.status_code == 200
    page = resp.get_data(as_text=True)
    for book in books_registry.load_registry():
        assert html.escape(book['title'], quote=False) in page, book['title']
    text = visible_text(page)
    assert not re.search(r'#\s?\d', text), 'a rank number on /books'
    for word in ('bestseller', 'best seller', 'rank', 'bsr'):
        assert word not in text.lower(), word
    assert len(shown_books(page)) == 18
    # Series books (4 cards + the featured card): "Watch the series", then "Find a copy". Others: the Amazon button.
    assert text.count('Watch the series') == 5 and text.count('Find a copy') == 5
    assert text.count('Kindle on Amazon') == 1 and text.count('Buy on Amazon') == 13
    assert 'Kindle edition' in text
    for url in ('https://hdl.handle.net/1721.1/153030', 'https://21lessons.com/', 'https://github.com/bitcoinbook/bitcoinbook'):
        assert url in page
    assert len(re.findall(r'<article class="bt-path"', page)) == 5


def anchors(page):
    """Every <a> on the page: (attributes dict, inner HTML)."""
    out = []
    for attrs, inner in re.findall(r'<a ([^>]*)>(.*?)</a>', page, re.S):
        out.append((dict(re.findall(r'([a-z-]+)="([^"]*)"', attrs)), inner))
    return out


def test_books_links_are_plain_named_and_open_a_new_tab_by_default(client):
    page = client.get('/books').get_data(as_text=True)
    amazon = [(a, inner) for a, inner in anchors(page) if 'amazon.' in a.get('href', '')]
    assert len(amazon) == 19
    for a, inner in amazon:
        assert re.fullmatch(r'https://www\.amazon\.com/dp/[0-9A-Z]{10}', a['href']), a['href']
        assert a['target'] == '_blank' and 'noopener' in a['rel']
        assert re.search(r'<span class="bt-sr">[^<]*\S[^<]* \(opens in a new tab\)</span>', inner), inner
    assert 'tag=' not in page and affiliate.DISCLOSURE not in page
    assert page.count(PLAIN_NOTE) == 1


def test_books_links_carry_the_founder_tag_and_the_disclosure_only_when_enabled(client, monkeypatch):
    monkeypatch.setenv('PP_AFFILIATE_ENABLED', '1')
    page = client.get('/books').get_data(as_text=True)
    assert page.count('?tag=' + affiliate.FOUNDER_TAG) == 19 and 'protocolpulse-20' not in page
    assert page.count(affiliate.DISCLOSURE) == 1
    assert page.index('</form>') < page.index(affiliate.DISCLOSURE) < page.index('id="series"')


def test_books_purchase_hierarchy(client):
    page = client.get('/books').get_data(as_text=True)
    lib = books_registry.library('')
    for b in lib['series'] + lib['essential']:
        card = re.search(r'<li class="bt-book" id="book-%s".*?</li>' % b['slug'], page, re.S).group(0)
        main = [(a, i) for a, i in anchors(card) if 'bt-btn-main' in a['class']]
        assert len(main) == 1, b['slug']                       # one main action per card
        if b['series_url']:
            assert main[0][0]['href'] == b['series_url'] and main[0][1].startswith('<svg')
            assert 'Watch the series' in main[0][1]
            [buy] = [a for a, i in anchors(card) if 'amazon.' in a['href']]
            assert 'bt-link-buy' in buy['class']               # Amazon is the secondary text link
        else:
            assert main[0][0]['href'] == b['amazon_url'] and b['purchase_label'] in main[0][1]
    feature = page[page.index('<section class="bt-feature"'):page.index('</section>', page.index('<section class="bt-feature"'))]
    buttons = [a for a, _ in anchors(feature) if 'bt-btn' in a['class']]
    assert len(buttons) == 1 and 'bt-btn-primary' in buttons[0]['class'] and buttons[0]['href'] == lib['featured']['series_url']
    assert re.search(r'class="bt-link bt-link-buy"[^>]*><span class="bt-u">Find a copy</span><span class="bt-sr"> of The Big Print on Amazon', feature)
    assert '>Featured series<' in feature


@pytest.mark.parametrize('path', ['/books', '/books?q=bitcoin&cat=History&view=list'])
def test_one_noindex_mechanism_the_header(client, path):
    resp = client.get(path)
    assert resp.status_code == 200 and resp.headers['X-Robots-Tag'] == 'noindex'


def test_library_pulse_stays_private(client, monkeypatch):
    """Founder decision: /books/market is 404 and unlinked unless both private staging flags are set."""
    for staging, preview in ((None, None), ('1', None), (None, '1'), ('0', '1')):
        for name, value in (('PP_STAGING', staging), ('PP_READING_PREVIEW', preview)):
            monkeypatch.setenv(name, value) if value else monkeypatch.delenv(name, raising=False)
        assert client.get('/books/market').status_code == 404
        library = client.get('/books')
        assert library.status_code == 200 and '/books/market' not in library.get_data(as_text=True)


def test_books_mobile_copy_rules(client):
    """What the phone layout leaves out is marked .bt-wide-only; everything it keeps is in the markup in full."""
    page = client.get('/books').get_data(as_text=True)
    lib = books_registry.library()
    facts = re.sub(r'<[^>]+>', '', re.search(r'<ul class="bt-facts"[^>]*>(.*?)</ul>', page, re.S).group(1)).split()
    assert ' '.join(facts) == f"{lib['count']} books {len(lib['series'])} original series {len(lib['pathways'])} reading pathways"
    for cls in ('bt-kicker', 'bt-dek', 'bt-feature-desc', 'bt-section-dek'):
        first = re.search(r'<p class="%s( [^"]*)?"' % cls, page)
        assert first and 'bt-wide-only' in first.group(0), cls        # the intro and the featured description
    assert '<span class="bt-wide-only">Protocol Pulse </span>Original Series</h2>' in page
    # Descriptions are never cut: every one is in the page in full, with a More button that controls it.
    for b in lib['series'] + lib['essential']:
        desc = re.search(r'<p class="bt-desc" id="d-%s">(.*?)</p>' % b['slug'], page).group(1)
        assert html.unescape(desc) == b['description']
        assert f'aria-expanded="false" aria-controls="d-{b["slug"]}"' in page
    assert '…' not in visible_text(page) and '...' not in visible_text(page)
    view_all = re.search(r'<button type="button" class="bt-viewall"[^>]*>', page).group(0)
    assert 'aria-expanded="false"' in view_all and 'aria-controls="btSeriesShelf"' in view_all and ' hidden' in view_all
    assert 'id="btSeriesShelf"' in page


def test_books_sections_order_and_pathway_notes(client):
    page = client.get('/books').get_data(as_text=True)
    assert page.index('id="series"') < page.index('id="pathways"') < page.index('id="essential"')
    whys = re.findall(r'<button type="button" class="bt-path-why" aria-expanded="false" aria-controls="(steps-[a-z-]+)">', page)
    assert len(whys) == 5 and all(f'<ol class="bt-steps" id="{w}">' in page for w in whys)
    text = visible_text(page)
    for p in books_registry.library()['pathways']:
        for s in p['steps']:
            assert s['note'] in text   # the notes are in the page, behind the button


@pytest.mark.parametrize('query, expected', [
    ('q=lowery', ['softwar']),
    ('q=W%C3%8DRDUM', ['the-genesis-book']),                      # case and accents folded
    ('cat=History', ['daylight-robbery', 'the-genesis-book', 'digital-gold', 'the-blocksize-war']),
    ('cat=History&cat=Strategy', ['the-sovereign-individual', 'softwar']),  # last value wins
    ('cat=Crypto', None),                                          # unknown category: all books
    ('q=money&cat=Money+%26+Macro', ['the-big-print', 'broken-money', 'the-fiat-standard', 'layered-money', 'the-money-revolution']),
])
def test_books_search_and_category_work_without_javascript(client, query, expected):
    page = client.get('/books?' + query).get_data(as_text=True)
    shown = shown_books(page)
    if expected is None:
        assert len(shown) == 18
    else:
        assert sorted(shown) == sorted(expected)
    assert f'Showing {len(shown)} of 18 books' in page


# ── /media: feed thumbnails ──────────────────────────────────────────────────

def render_media(client, podcasts=()):
    from flask import render_template
    with client.application.test_request_context('/media'):
        return render_template('media_hub.html', feed_matrix={'podcasts': list(podcasts), 'videos': [], 'kol': []},
                               feed_stats={}, ticker_items=[])


@pytest.mark.parametrize('thumb, initials', [
    (SITE_ICON, 'BM'),
    ('https://example.org/favicon.ico?v=3', 'BM'),
    ('https://example.org/wp-content/uploads/cropped-site-icon-192x192.png', 'BM'),
    ('https://cdn.example.org/art/show-3000x3000.jpg', None),     # episode artwork: requested as before
    ('', None),
])
def test_media_never_requests_a_feed_site_icon(client, thumb, initials):
    ep = {'feed_name': 'Bitcoin Magazine Podcast', 'title': 'An episode', 'thumbnail_url': thumb,
          'source_url': 'https://example.org/ep', 'signal_score': 0}
    page = render_media(client, [ep])
    feed = page[page.index('id="podFeed"'):page.index('id="vidCol"')]
    shown = re.findall(r'<span class="fi-thumb fi-initials" aria-hidden="true">([^<]*)</span>', feed)
    imgs = re.findall(r'<img class="fi-thumb" src="([^"]*)"', feed)
    if initials:
        assert shown == [initials] and imgs == []
    else:
        assert shown == [] and imgs == ([thumb] if thumb else [])
    assert 'bitcoinmagazine.com' not in feed
