"""Book Terminal: registry identity and the /api/books/metrics payload web-rc9 ships.

Sales ranks are withheld until data rights are settled, so every book answers no_data.
No network: an autouse fixture refuses sockets.

Run: python3 -m pytest -q tests/books/ -p no:cacheprovider
"""
import json
import socket
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / 'core'))

import affiliate  # noqa: E402
import books_registry  # noqa: E402
import book_metrics  # noqa: E402

# IDs the site used before the registry: 404 on Amazon or the wrong book.
DEAD_IDS = ['B07FCGQ672', 'B09WFDTX49', '1097476922', '1642790622', '1916294216',
            '1416532194', '0470181552', '1544542895', 'B0BW3MTQG6', '1544526474']
CRYPTOASSETS_ID = '1260026671'


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError('network access attempted in a book terminal test')
    monkeypatch.setattr(socket.socket, 'connect', refuse)
    monkeypatch.setattr(socket.socket, 'connect_ex', refuse)
    monkeypatch.setattr(socket, 'getaddrinfo', refuse)


def isbn13_ok(isbn):
    if len(isbn) != 13 or not isbn.isdigit():
        return False
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(isbn[:12]))
    return (10 - total % 10) % 10 == int(isbn[12])


def test_registry_loads_18_titles_with_unique_ids_and_valid_isbn13():
    books = books_registry.load_registry()
    assert len(books) == 18
    for key in ('slug', 'title', 'amazon_id', 'isbn13'):
        assert len({b[key] for b in books}) == 18, key
    assert [b['isbn13'] for b in books if not isbn13_ok(b['isbn13'])] == []
    assert not isbn13_ok('9781097476922')  # the old Inventing Bitcoin cover number is no ISBN-13


def test_no_cryptoassets_and_no_dead_ids():
    books = books_registry.load_registry()
    assert not any('cryptoassets' in b['title'].lower() for b in books)
    assert {b['amazon_id'] for b in books}.isdisjoint(DEAD_IDS + [CRYPTOASSETS_ID])


def test_softwar_is_lowerys_book_with_the_verified_id():
    book = books_registry.by_id('B0BW358F37')
    assert (book['title'], book['author']) == ('Softwar', 'Jason P. Lowery')
    our, recommended = books_registry.media_hub_lists()
    [softwar] = [b for b in our + recommended if b['title'] == 'Softwar']
    assert softwar['author'] == 'Jason P. Lowery'
    assert softwar['amazon_url'] == 'https://www.amazon.com/dp/B0BW358F37'
    assert softwar['free_alt'] == 'https://hdl.handle.net/1721.1/153030'
    assert 'Ellison' not in json.dumps(our + recommended)


def test_media_hub_lists_come_from_the_registry():
    registry = books_registry.load_registry()
    our, recommended = books_registry.media_hub_lists('protocolpulse-20')
    assert [b['title'] for b in our] == [b['title'] for b in registry if b.get('pp_series')]
    assert [b['title'] for b in recommended] == [b['title'] for b in registry if not b.get('pp_series')]
    assert (len(our), len(recommended)) == (4, 14)
    for entry in our + recommended:
        assert entry['title'] and entry['author'] and entry['description'] and entry['cover_url']
        assert entry['amazon_url'].endswith('?tag=protocolpulse-20')
    assert all(isinstance(b['essential'], bool) for b in recommended)
    assert not any('bestseller' in b for b in our + recommended)  # an editorial pick, not a sales claim
    blob = json.dumps(our + recommended)
    assert [d for d in DEAD_IDS + [CRYPTOASSETS_ID] if d in blob] == []
    assert 'The Money Revolution' in blob and 'The Truth About Money' not in blob


def test_media_hub_lists_are_fresh_dicts():
    our, _ = books_registry.media_hub_lists()
    our[0]['title'] = 'changed by a caller'  # the /media route adds keys to these dicts
    assert books_registry.media_hub_lists()[0][0]['title'] != 'changed by a caller'


def test_local_cover_files_exist():
    for book in books_registry.load_registry():
        url = books_registry.cover_url(book)
        if url.startswith('/static/'):
            assert (ROOT / url.lstrip('/')).is_file(), url


def test_media_hub_title_block_is_plain_text():
    from jinja2 import Environment, FileSystemLoader
    template = Environment(loader=FileSystemLoader(str(ROOT / 'templates'))).get_template('media_hub.html')
    title = ''.join(template.blocks['title'](template.new_context({})))
    assert title == 'Bitcoin Media Command Center — Protocol Pulse'


def test_vendored_chartjs_is_4_4_7():
    js = (ROOT / 'static' / 'vendor' / 'chart.umd.min.js').read_bytes()
    assert len(js) > 150_000
    assert b'Chart.js v4.4.7' in js[:1000] and b'MIT License' in js[:1000]


# ── /api/books/metrics payload ───────────────────────────────────────────────

def test_metrics_payload_is_registry_only_with_no_rank(monkeypatch):
    monkeypatch.delenv('PP_AFFILIATE_ENABLED', raising=False)
    payload, status = book_metrics.metrics_response()
    assert status == 200 and len(payload['books']) == 18
    for row in payload['books']:
        assert row['data_status'] == 'no_data'
        assert all(row[k] is None for k in ('bsr', 'bsr_previous', 'bsr_change', 'rank_category', 'rank_score', 'velocity'))
        assert row['is_breakout'] is False and 'tag=' not in row['amazon_url']
    assert [r['asin'] for r in payload['books']] == [b['amazon_id'] for b in books_registry.load_registry()]


def test_metrics_links_follow_the_affiliate_switch(monkeypatch):
    monkeypatch.setenv('PP_AFFILIATE_ENABLED', '1')
    payload, _ = book_metrics.metrics_response()
    assert all(r['amazon_url'].endswith('?tag=' + affiliate.FOUNDER_TAG) for r in payload['books'])
