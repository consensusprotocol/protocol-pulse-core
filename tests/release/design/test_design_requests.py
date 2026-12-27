"""Design on: opening a page never runs a model, never waits for another server, and answers with the right headers."""
import json
import re

import pytest

import design_box as box

m = box.load(True)
box.seed(m)
# Hosts of model providers, and the ports of the models on our own machines.
MODELS = re.compile(r'openai|anthropic|generativelanguage|googleapis|api\.x\.ai|deepseek|groq|mistral|cohere|elevenlabs|heygen|replicate|huggingface|openrouter|together|'
                    r'consensusprotocol|:(11434|8001|8002|8010|8080|18010)$|^192\.168\.', re.I)
# What a page may read, always in the background: free public data and the sources of its lists.
DATA = {'mempool.space', 'api.alternative.me', 'api.coingecko.com', 'api.blockchain.info', 'blockchain.info', 'blockstream.info', 'www.youtube.com', 'api.kraken.com',
        'api.coinbase.com', 'api.exchange.coinbase.com', 'api.open.fec.gov', 'api.printful.com', 'btcnodes.io', 'i.ytimg.com',
        'query1.finance.yahoo.com', 'api.btcmap.org'}


@pytest.fixture(scope='module')
def opened():
    """Every public page once as a visitor and the member pages once as a Commander, with everything they tried to reach."""
    import anthropic
    import openai
    made = []
    for mod, name in ((openai, 'OpenAI'), (anthropic, 'Anthropic')):
        old = getattr(mod, name)
        setattr(mod, name, lambda *a, _o=old, _n=name, **k: made.append((box._page[0], _n)) or _o(*a, **k))
    com = box.user(m, 'commander')
    box.tries.clear()
    codes = {}
    for path in box.pages(m) + ['/articles/design-0', '/search?q=bitcoin']:
        codes[path] = box.get(m, path).status_code
    for path in ('/dashboard', '/hub', '/commander/dashboard', '/terminal/account', '/panopticon', '/terminal', '/'):
        codes[path + ' (member)'] = box.get(m, path, user=com).status_code
    return codes, list(box.tries), made


def test_no_model_is_called(opened):
    codes, tries, made = opened
    assert len(codes) > 90
    assert not made, made
    assert not [t for t in tries if MODELS.search(t[1])], 'model provider contacted'


def test_only_known_data_hosts(opened):
    assert {h for _, h, _ in opened[1]} <= DATA


def test_no_page_waits_for_another_server(opened):
    waits = sorted({(p, h) for p, h, waiting in opened[1] if waiting})
    assert not waits, waits


def test_no_page_fails(opened):
    assert not {p: c for p, c in opened[0].items() if c >= 500}


def test_design_files_are_cached_for_a_year_only_under_their_own_version():
    page = box.get(m, '/').get_data(as_text=True)
    url = re.search(r'/static/css/pp-system\.css\?v=[\w.-]+', page)[0]
    assert box.get(m, url).headers['Cache-Control'] == 'public, max-age=31536000, immutable'
    assert 'immutable' not in box.get(m, '/static/css/pp-system.css?v=old').headers.get('Cache-Control', '')
    assert 'immutable' not in box.get(m, '/static/css/pp-system.css').headers.get('Cache-Control', '')
    assert 'immutable' in box.get(m, '/static/fonts/inter-latin-var.woff2').headers['Cache-Control']


def test_icons_and_manifest():
    d = json.loads(box.get(m, '/site.webmanifest').data)
    assert d['name'] == 'Protocol Pulse' and all(box.get(m, i['src']).status_code == 200 for i in d['icons'])
    assert box.get(m, '/favicon.ico').data[:4] == b'\x00\x00\x01\x00'


def test_limits_answer_programs_as_before():
    c = box.client(m)
    last = [c.get('/contact', base_url=box.HTTPS, headers={'Accept': 'application/json'}) for _ in range(6)][-1]
    assert last.status_code == 429


def test_release_is_complete():
    d = json.loads(box.get(m, '/health').data)
    assert d['release_integrity'] == 'ok', d


def test_newsletter_form_uses_the_existing_address(monkeypatch):
    monkeypatch.setitem(m.app.config, 'TURNSTILE_SITE_KEY', 'test-site-key')
    form = re.search(r'<form[^>]*data-newsletter.*?</form>', box.get(m, '/newsletter').get_data(as_text=True), re.S)[0]
    assert 'method="post" action="/newsletter/subscribe"' in form
    assert re.search(r'class="cf-turnstile"[^>]*data-sitekey="test-site-key"', form), 'the spam check is missing'
