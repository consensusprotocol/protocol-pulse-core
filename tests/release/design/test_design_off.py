"""Design off (the default): nothing of it is loaded and the site answers as web-rc9 does."""
import sys

import pytest

import design_box as box

m = box.load(False)
box.seed(m)


def test_nothing_is_loaded():
    import features
    assert not features.on('design_f')
    assert not [k for k in sys.modules if k == 'design_f' or k.startswith('design_f.')]
    assert 'design_f' not in m.app.extensions


@pytest.mark.parametrize('path', ['/', '/articles', '/media', '/podcasts', '/terminal', '/books', '/join', '/about', '/login', '/live', '/panopticon', '/commander', '/sponsors',
                                  '/merch', '/events', '/faye', '/nostr', '/bitcoin-boomers', '/yield'])
def test_old_pages_answer(path):
    r = box.get(m, path)
    assert r.status_code == 200, r.status_code
    assert b'pp-system.css' not in r.data and b'/templates/f/' not in r.data
    assert not [k for k in sys.modules if k == 'design_f' or k.startswith('design_f.')], 'a page loaded the design'


def test_old_addresses_lead_on():
    assert box.moved(m) == []
    r = box.get(m, '/newsletter')  # in web-rc9's sitemap, and 404 there
    assert (r.status_code, r.headers['Location']) == (301, '/subscribe/ghl') and box.get(m, '/subscribe/ghl').status_code == 200


@pytest.mark.parametrize('path', ['/media/cover/books/400/big_print.jpg', '/site.webmanifest'])
def test_new_addresses_do_not_exist(path):
    assert box.get(m, path).status_code == 404


@pytest.mark.parametrize('value', ['', '0', 'true', 'yes', ' 1'])
def test_only_1_turns_it_on(monkeypatch, value):
    import features
    monkeypatch.setenv('PP_FEATURE_DESIGN_F', value)
    assert not features.on('design_f')


def test_staging_flags_do_not_turn_it_on(monkeypatch):
    import features
    for k in ('PP_STAGING', 'PP_READING_PREVIEW', 'PP_BRIEF_PREVIEW'):
        monkeypatch.setenv(k, '1')
    assert not features.on('design_f')
