"""Design on: numbers, times and claims. What is missing or old is said to be missing or old, never filled in."""
import hashlib
import io
import json
import re
import subprocess
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

import design_box as box

m = box.load(True)
box.seed(m)
from design_f import covers, editorial, filters, home, intel, markets, media, net, readings, shows, tools  # noqa: E402

NOW = datetime(2026, 12, 27, 19, 0, tzinfo=timezone.utc)


# ---- network readings and slow data: never wait, keep the last good value, drop it when it is too old ----
@pytest.fixture
def clean_net(monkeypatch, tmp_path):
    monkeypatch.setattr(net, '_data', {})
    monkeypatch.setattr(net, '_next', {})
    monkeypatch.setattr(net, '_slow', {})
    monkeypatch.setattr(net, '_retry', {})
    monkeypatch.setattr(net, '_reading', set())
    monkeypatch.setattr(net, '_busy', False)
    monkeypatch.setattr(net, '_CACHE', tmp_path / 'cache')


def _until(check, seconds=5):
    end = time.time() + seconds
    while time.time() < end:
        if check():
            return True
        time.sleep(.02)
    return False


def test_seed_never_waits(clean_net, monkeypatch):
    monkeypatch.setattr(net, '_get', lambda key: time.sleep(.3) or {'k': key})
    t = time.time()
    assert net.seed() == {}
    assert time.time() - t < .2
    assert _until(lambda: len(net._data) == len(net._EVERY), 8)
    d = net.seed()
    assert set(d) == set(net._EVERY) and all(v['polled_at'] > (t - 1) * 1000 for v in d.values())


def test_seed_keeps_the_last_value_when_the_source_fails_and_drops_an_old_one(clean_net, monkeypatch):
    now = int(time.time() * 1000)
    net._data.update(fees={'data': {'fastestFee': 3}, 'polled_at': now - 3600_000}, price={'data': {'USD': 1}, 'polled_at': now - 7 * 3600_000})

    def fail(key):
        raise OSError('down')
    monkeypatch.setattr(net, '_get', fail)
    d = net.seed()
    assert d['fees']['polled_at'] == now - 3600_000 and 'price' not in d


def test_cached_reads_in_the_background_and_survives_a_restart(clean_net, monkeypatch):
    calls = []
    t = time.time()
    assert net.cached('k', lambda: time.sleep(.2) or calls.append(1) or [1, 2], 60, 600) is None
    assert time.time() - t < .15
    assert _until(lambda: net._slow.get('k'))
    assert net.cached('k', lambda: calls.append(1), 60, 600)['value'] == [1, 2] and len(calls) == 1
    assert _until((net._CACHE / 'k.json').is_file)  # it is written just after the value is ready
    net._slow.clear()  # a restart: the copy on disk is used at once
    assert net.cached('k', lambda: calls.append(1), 60, 600)['value'] == [1, 2] and len(calls) == 1


def test_cached_gives_nothing_when_the_last_value_is_too_old(clean_net):
    net._slow['k'] = {'at': time.time() - 700, 'value': 5}

    def fail():
        raise OSError('down')
    assert net.cached('k', fail, 60, 600) is None
    assert _until(lambda: 'k' in net._retry)
    assert net._slow['k']['value'] == 5
    seen = []
    net.cached('k', lambda: seen.append(1), 60, 600)  # a failed source is left alone for five minutes
    time.sleep(.1)
    assert not seen


# an answer that says 200 and holds nothing: each reader refuses it, so the last good reading stays and no page has to show an empty one
_EMPTY = {'prices': [], 'data': [], 'hashrates': [], 'difficulty': [], 'pools': [], 'results': [], 'nodes': {}, 'blockCount': 0, 'totalReward': '0', 'totalFee': '0', 'endBlock': 0,
          'timestamp': 0, 'total_nodes': 0, 'metadata': {'networks': {}, 'node_modes': {'full': 0, 'pruned': 0}}, 'chart': {'result': []}}
_READERS = (readings._prices, readings._fng, readings._lightning, markets._hours, markets._hashrate, markets._pools, markets._mood, markets._rewards, markets._nodes, markets._large,
            markets._solo, intel._fec, intel._shares, tools._read_places, tools._read_communities, tools._read_events)


@pytest.mark.parametrize('answer', [_EMPTY, {}, []], ids=['empty', 'object', 'list'])
@pytest.mark.parametrize('read', _READERS, ids=lambda f: f.__name__)
def test_a_reader_refuses_an_answer_without_content(monkeypatch, read, answer):
    monkeypatch.setattr(net, 'fetch', lambda *a, **k: answer)
    monkeypatch.setattr(markets, '_asked', [])
    with pytest.raises((ValueError, KeyError, IndexError, TypeError, AttributeError)):
        read()


@pytest.mark.parametrize('key,answer', [('price', {'time': 1, 'USD': 0}), ('price', {'time': 1}), ('price24', {'prices': []}), ('blocks', []), ('fees', {'fastestFee': 0}), ('diff', {'error': 'busy'}),
                                        ('hash', {'currentHashrate': 0, 'hashrates': []}), ('mempool', {})])
def test_the_first_paint_never_carries_an_unusable_reading(monkeypatch, key, answer):
    monkeypatch.setattr(urllib.request, 'urlopen', lambda *a, **k: io.BytesIO(json.dumps(answer).encode()))
    with pytest.raises((ValueError, KeyError, IndexError, TypeError, AttributeError)):
        net._get(key)


def test_a_cache_key_has_one_reader():
    """Two pages that store different things under one key would show each other's."""
    readers = {}
    for p in sorted((box.ROOT / 'core' / 'design_f').glob('*.py')):
        for key, read in re.findall(r"net\.cached\('([\w-]+)',\s*(lambda: \w+|[\w.]+)", p.read_text()):
            if read != 'None':
                readers.setdefault(key, set()).add(read.replace('lambda: ', '').split('.')[-1] + (' in ' + p.stem if '.' not in read else ' in ' + read.split('.')[0]))
    table = re.findall(r"'(\w+)': \((_\w+),", (box.ROOT / 'core' / 'design_f' / 'markets.py').read_text())
    for key, read in table:
        readers.setdefault(key, set()).add(f'{read} in markets')
    assert len(readers) > 12 and not {k: v for k, v in readers.items() if len(v) > 1}


# ---- editorial screen ----
def _a(**k):
    return {'id': 1, 'title': 'Bitcoin miners report output', 'excerpt': 'Two miners said output rose.', 'source_url': 'https://example.com/a', 'record': None, **k}


@pytest.mark.parametrize('change,rule', [({'source_url': ''}, 'e1'), ({'source_url': 'http://example.com'}, 'e1'), ({'title': 'Ethereum gas falls', 'excerpt': 'Fees fell.'}, 'e2'),
                                         ({'title': 'Bitcoin exchange hacked', 'excerpt': 'Everything is gone.'}, 'e4')])
def test_not_eligible(change, rule):
    r = editorial.screen(_a(**change))
    assert not r[rule] and not r['eligible'] and not r['prominent']


def test_consequential_claims_need_a_record_for_a_prominent_place():
    a = _a(title='Bitcoin exchange hacked', excerpt='Police said coins were stolen.')
    assert editorial.screen(a)['eligible'] and not editorial.screen(a)['prominent']
    assert editorial.screen({**a, 'record': {'claims': [1]}})['prominent']


def test_blocked_article(monkeypatch):
    monkeypatch.setattr(editorial, '_file', lambda name: {'ids': [1]} if name == 'blocklist.json' else {})
    assert not editorial.screen(_a())['eligible']


CLAIM = {'claim': 'x', 'source': 'https://example.com', 'checked_by': 'A. Person', 'checked_at': '2026-12-27', 'result': 'confirmed'}


@pytest.mark.parametrize('claims,ok', [([CLAIM], True), ([], False), (None, False), ('yes', False), ([{**CLAIM, 'checked_by': ' '}], False), ([CLAIM, {'claim': 'y'}], False)])
def test_source_checked_needs_a_complete_record(monkeypatch, claims, ok):
    monkeypatch.setattr(editorial, '_file', lambda name: {'7': {'claims': claims}})
    assert bool(editorial.record(7)) is ok


def test_no_page_claims_a_check_without_a_record(monkeypatch):
    def badge(path):
        return 'ev__v--ok' in box.get(m, path).get_data(as_text=True)
    assert not any(map(badge, ('/', '/articles', '/articles/design-0')))
    monkeypatch.setattr(editorial, 'record', lambda article: {'claims': [CLAIM]})
    assert badge('/articles/design-0'), 'the test looks for the wrong thing'


def test_the_homepage_lists_enough_reports_for_a_wide_screen(monkeypatch):
    """Beside the tall column of numbers eight reports left 650 px empty. Reports folded away for a serious claim do not count, and none is lost."""
    import routes_helpers
    row = lambda n: SimpleNamespace(id=n, slug=f's-{n}', title=f'Bitcoin report {n}', summary='Coins were stolen, police said.' if n in (7, 9, 30) else 'Two miners said output rose.', category='Bitcoin', source_url='https://example.com/a',  # noqa: E731
                                    cover_image_url='', header_image_url='', published_at=None, created_at=NOW - timedelta(hours=n))

    class Many:
        filter = order_by = limit = lambda self, *a: self

        def all(self):
            return [row(n) for n in range(1, 41)]
    monkeypatch.setattr(routes_helpers, 'public_articles', Many)
    with m.app.test_request_context('/'):
        c = home.context(NOW)
    ids = lambda cards: [x['id'] for x in cards]  # noqa: E731
    assert (ids([c['lead'], *c['band']]), ids(c['held'])) == ([1, 2, 3, 4], [7, 9])
    assert ids(c['river']) == [n for n in range(5, 22) if n not in (7, 9)] and len(c['river']) == home.RIVER


def test_one_bad_filing_does_not_hide_the_others(monkeypatch):
    good = {'entity': 'Example Capital LLC', 'accession': '1', 'period': '2026-09-30', 'filing_date': '2026-11-14'}
    bad = [{'entity': None, 'accession': '2'}, {**good, 'filing_date': None}, {'accession': '3'}, 'text', None]
    monkeypatch.setattr(intel, '_file', lambda name: ([*bad, good], 5))
    out = intel._filings()
    assert [r['name'] for r in out['held']] == [r['name'] for r in out['funds']] == ['Example Capital LLC'] and out['at'] == 5


def test_election_money_with_a_gap_is_no_reading(monkeypatch):
    """A total the commission has not filled in must not become "$0.0 million", nor break the page."""
    total = {'committee_name': 'A', 'receipts': 9e6, 'disbursements': 8e6, 'transfers_to_affiliated_committee': 5e6, 'last_cash_on_hand_end_period': 4e6, 'independent_expenditures': 1e6,
             'coverage_start_date': '2025-01-01T00:00:00', 'coverage_end_date': '2026-09-30T00:00:00'}
    race = {'candidate_name': 'DOE, ANN', 'candidate_id': 'H6TX01234', 'support_oppose_indicator': 'S', 'committee_id': 'C00835959', 'total': 2e6}

    def answers(url, **k):
        return {'results': [{**total, **gap, 'committee_id': i} for i in intel._PACS] if '/totals/' in url else [race, {**race, 'candidate_id': None}] if '/by_candidate/' in url else []}
    monkeypatch.setattr(net, 'fetch', answers)
    gap = {}
    out = intel._fec()
    assert (out['sent'], out['cash'], [r['state'] for r in out['races']]) == (5e6, 4e6, ['TX'])
    for field in ('transfers_to_affiliated_committee', 'last_cash_on_hand_end_period', 'receipts'):
        gap = {field: None}
        with pytest.raises((ValueError, TypeError)):
            intel._fec()


def test_a_block_of_an_unknown_pool(monkeypatch):
    blocks = [{'height': 930000 - i, 'timestamp': time.time() - 600 * i, 'tx_count': 1, 'extras': {'medianFee': 1, 'pool': {'name': None}}} for i in range(3)]
    monkeypatch.setattr(net, 'seed', lambda: {'blocks': {'data': blocks, 'polled_at': 1}})
    with m.app.app_context():
        said = ' '.join(s for _, lines in intel._today([])[0] for s in lines)
    assert re.search(r'The newest block is 930,000, found at \d\d:\d\d ET\.', said), said


def test_partner_links_go_to_https_only(monkeypatch, tmp_path):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'data' / 'referrals.json').write_text(json.dumps({'g': {'good': {'url': 'https://example.com/x'}, 'bad': {'url': 'javascript:alert(1)'}, 'plain': {'url': 'http://example.com'}}}))
    monkeypatch.setattr(tools, 'ROOT', tmp_path)
    assert [box.get(m, '/go/' + k).headers['Location'] for k in ('good', 'bad', 'plain', 'nobody')] == ['https://example.com/x', '/logistics', '/logistics', '/logistics']


# ---- Pulse Check: three gates ----
def _publication(**change):
    gate = {'granted': True, 'actor': 'owner', 'at': '2026-12-27T10:00:00Z', 'ref': 'test'}
    d = {'schema_version': '1.0', 'episode_id': 'pc-2026-12-27', 'title': 'Pulse Check', 'summary': 'x', 'published_at': '2026-12-27T11:00:00Z', 'duration_seconds': 600,
         'youtube_video_id': 'abcdefghijk', 'youtube_url': 'https://www.youtube.com/watch?v=abcdefghijk', 'embed_url': 'https://www.youtube-nocookie.com/embed/abcdefghijk',
         'thumbnail': {'url': 'https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg', 'width': 480, 'height': 360}, 'approval_status': 'approved', 'approved_by': 'owner',
         'approved_at': '2026-12-27T10:00:00Z', 'written_at': '2026-12-27T10:00:00Z', 'producer': 'test', 'editorial_approval': gate, 'telegram_review_approval': gate,
         'public_publication_authorization': gate, **change}
    d['checksum'] = 'sha256:' + hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return d


def _with(monkeypatch, tmp_path, record):
    p = tmp_path / 'data' / 'publications' / 'pulse_check'
    p.mkdir(parents=True)
    if record is not None:
        (p / 'latest.json').write_text(json.dumps(record))
    monkeypatch.setattr(home, 'ROOT', tmp_path)
    return home.pulse_check(NOW)


def test_pulse_check_absent(monkeypatch, tmp_path):
    assert _with(monkeypatch, tmp_path, None) is None


def test_pulse_check_with_every_gate(monkeypatch, tmp_path):
    r = _with(monkeypatch, tmp_path, _publication())
    assert r and r['title'] == 'Pulse Check' and r['latest'] and r['hero']


def test_pulse_check_ages(monkeypatch, tmp_path):
    r = _with(monkeypatch, tmp_path, _publication(published_at='2026-12-24T11:00:00Z'))
    assert r['hero'] and not r['latest']


@pytest.mark.parametrize('gate', ['editorial_approval', 'telegram_review_approval', 'public_publication_authorization'])
def test_pulse_check_with_a_gate_closed(monkeypatch, tmp_path, gate):
    assert _with(monkeypatch, tmp_path, _publication(**{gate: {'granted': False, 'actor': 'owner', 'at': '2026-12-27T10:00:00Z', 'ref': 'test'}})) is None


def test_pulse_check_changed_after_approval(monkeypatch, tmp_path):
    d = _publication()
    d['title'] = 'Something else'
    assert _with(monkeypatch, tmp_path, d) is None


# ---- market readings ----
@pytest.mark.parametrize('value,want', [(5, 5.0), (0, None), (None, None), ('7', None), (float('nan'), None), (True, None), (float('inf'), None)])
def test_a_reading_is_a_real_number_or_missing(value, want):
    assert readings._num({'a': {'b': value}}, ('a', 'b')) == want


def _record(tmp_path, monkeypatch, age):
    d = tmp_path / 'sc'
    d.mkdir()
    (d / 'latest.json').write_text(json.dumps({'timestamp': (NOW - age).isoformat(), 'options': {'dvol': 44.2}, 'macro': {'gold_price': 4000.0}, 'btc': {'price': 80000.0}}))
    (d / 'history.jsonl').write_text('')
    monkeypatch.setattr(readings, '_DIR', d)
    monkeypatch.setattr(readings, '_days', {'day': None, 'rows': {}})
    monkeypatch.setattr(net, 'cached', lambda *a, **k: None)
    return readings.desk(NOW)


def test_desk_shows_only_what_was_recorded(tmp_path, monkeypatch):
    d = _record(tmp_path, monkeypatch, timedelta(minutes=5))
    assert [r['label'] for r in d['items']] == ['Expected volatility', 'Gold'] and d['items'][0]['text'] == '44.2'
    assert '20.0 ounces' in d['items'][1]['note']


def test_desk_is_empty_when_the_record_is_old(tmp_path, monkeypatch):
    d = _record(tmp_path, monkeypatch, timedelta(hours=4))
    assert d['items'] == [] and d['at'] == 0


def test_terminal_draws_the_whole_price_history(monkeypatch):
    now, real = time.time(), net.cached
    rows = [[t, 5 + i / 10] for i, t in enumerate(range(1325376000, int(now), 86400))]
    monkeypatch.setattr(net, 'cached', lambda key, *a, **k: {'at': now, 'value': {'rows': rows, 'high': rows[-3]}} if key == 'price_history' else real(key, *a, **k))
    t = box.get(m, '/terminal').get_data(as_text=True)
    price, cycles = (json.loads(re.search(rf'<script type="application/json" id="{i}">(.*?)</script>', t, re.S)[1]) for i in ('c-price', 'c-cycles'))
    p = price['series'][0]['p']
    assert p[-1] == [rows[-1][0] // 86400, round(rows[-1][1])] and p == sorted(p) and 900 < len(p) < 1200  # a year of days, before that weeks
    assert [s['end'] for s in cycles['series']] == ['2012', '2016', '2020', '2024'] and all(s['p'][0] == [0, 1] for s in cycles['series'])
    assert re.findall(r'data-days="\d+"[^>]*>([^<]+)<', t.split('data-ranges="c-price"')[1].split('</div>')[0]) == ['3 months', '1 year', '4 years', 'All']


def test_terminal_without_any_data_still_answers():
    t = box.get(m, '/terminal').get_data(as_text=True)
    assert re.search(r'no reading|not available|unavailable|could not', t, re.I)


# ---- times, texts, addresses ----
def test_times_are_eastern():
    assert filters.stamp(datetime(2026, 12, 27, 18, 5), NOW) == '13:05 ET'
    assert filters.stamp(datetime(2026, 12, 17, 4, 6), NOW) == 'Dec 16, 23:06 ET'
    assert filters.stamp(datetime(2025, 3, 4, 12), NOW) == 'Mar 4, 2025'
    assert filters.stamp(datetime(2026, 7, 1, 16, 0), NOW) == 'Jul 1, 12:00 ET'  # daylight time
    assert filters.stamp(None) == ''


def test_plain_text_has_no_markup():
    assert filters.plain('<p>A <b>bold</b> &amp; plain</p><script>x</script>').startswith('A bold & plain')
    assert filters.plain('one two three four', 12) == 'one two\u2026'


@pytest.mark.parametrize('text,want', [('Bitcoin\u00e2\u20ac\u2122s rise', 'Bitcoin\u2019s rise'), ('Plain title', 'Plain title'), ('Caf\u00e9 bitcoin', 'Caf\u00e9 bitcoin'), (None, '')])
def test_broken_titles_are_repaired(text, want):
    assert media.title(text) == want


@pytest.mark.parametrize('value,want', [('4748', '1 h 19 min'), ('01:19:08', '1 h 19 min'), ('45:10', '45 min'), ('', ''), ('abc', ''), ('0', ''), ('9999999', '')])
def test_episode_length(value, want):
    assert media.length(value) == want


def test_one_episode_as_audio_and_video_is_listed_once():
    with m.app.app_context():
        items = media.episodes()
    assert items and len({(e['slug'], e['title']) for e in items}) == len(items)
    assert all(e['audio'] or e['video'] for e in items) and not any('/shorts/' in e['source'] for e in items)


def test_series():
    assert len(shows.SERIES) == 4 and all(len(s['episodes']) >= 5 for s in shows.SERIES if 'episodes' in s)
    assert shows.of_book('the-genesis-book') == '/podcasts#genesis_book' and shows.of_book('nothing') == ''
    assert box.get(m, '/series/the-genesis-book').headers['Location'].endswith('/podcasts#genesis_book')


# ---- days: New York's, not Greenwich's ----
@pytest.mark.parametrize('value, day', [
    (1798419600, 'Dec 27, 2026'),                                # 01:00 UTC on the 28th is 20:00 ET on the 27th
    (1782878399, 'Jun 30, 2026'), (1782878400, 'Jul 1, 2026'),   # in summer New York is four hours behind
    ('2026-12-28T00:00:00.000Z', 'Dec 27, 2026'), (datetime(2026, 12, 28, 1, 0), 'Dec 27, 2026'), ('2026-12-28T05:00:00+00:00', 'Dec 28, 2026'),
    ('2026-12-28', 'Dec 28, 2026'), (datetime(2026, 12, 28).date(), 'Dec 28, 2026')])  # a plain day stays
def test_the_day_of_a_moment_is_the_day_in_new_york(value, day):
    assert filters.dayname(value) == day


def test_the_time_beside_a_heading_reads_the_same_before_and_after_the_script():
    """The server writes it (filters.read), drawPanel() in pp-system.js writes it again: other words would move the heading. This runs the script's own lines."""
    js = (box.ROOT / 'static/js/pp-system.js').read_text()
    part = lambda first, last: js[js.index(first):js.index(last, js.index(first))]  # noqa: E731
    hour, now = 3_600_000, int(time.time() * 1000)
    asked = [[at, most] for most in (hour // 6, hour, 30 * hour) for at in [0] + [now - int(most * k) for k in (.01, .5, .9, 1.1, 5, 11.9, 12.1, 40)]] + [[now // 1000 - 60, hour]]
    code = 'var MIN = 60e3, TZ = "America/New_York";' + part('  function dtf(o)', '  function q(s, r)') + 'function now() { return ' + str(now) + '; }' + part('  function etTime(ms)', '  function ago(ms)') + "var got; function q(s) { return s === '[data-chip]' ? got.chip : got.read; }" + part('  var panels = [], panelClock;', '  function spark(') + r"""
        var setInterval = function () {};
        console.log(JSON.stringify(ASKED.map(function (a) { var marks = {'data-none': 1};
          got = {chip: {}, read: {}, isConnected: true, classList: {add: function () {}, remove: function () {}}, setAttribute: function () {}, removeAttribute: function (n) { delete marks[n]; }};
          panel(got, a[0], a[1]); return [got.chip.textContent, got.read.textContent, 'data-none' in marks]; })));""".replace('ASKED', json.dumps(asked))
    out = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-600:]
    script = json.loads(out.stdout)
    assert [s[:2] for s in script] == [list(filters.read(at, most)) for at, most in asked]
    assert not any(s[2] for s in script)  # the server's mark 'no reading' goes as soon as the script has judged the panel
    assert {s[0] for s in script} == {'live', 'stale', 'unavailable'} and any(', ' in s[1] for s in script)


def test_the_mood_index_names_the_hour_it_was_published(monkeypatch):
    """It appears at 00:00 UTC, in the evening here: 'published for Dec 28' on the 27th looked like a date in the future."""
    day = int(time.time() // 86400)
    rows = [[day - i, 40 + i % 9, 'Fear'] for i in range(400, -1, -1)]
    monkeypatch.setattr(markets, 'reading', lambda key: {'at': time.time(), 'value': rows} if key == 'mood_year' else None)
    at = filters.stamp(datetime.fromtimestamp(day * 86400, timezone.utc))
    assert re.fullmatch(r'(\w{3} \d+, )?(19|20):00 ET', at)
    for path in ('/sentiment', '/charts'):
        page = box.get(m, path).get_data(as_text=True)
        assert f'published {at}<' in page and 'published for' not in page, path


@pytest.mark.parametrize('long, hours, names, on', [
    (False, True, ['1 day', '1 week', '1 month', 'All'], '1 month'),
    (True, True, ['1 day', '1 week', '1 month', '3 months', '1 year', '4 years', 'All'], '1 year'),
    (True, False, ['1 day', '1 week', '1 month', '3 months', '1 year', '4 years', 'All'], '1 year')])
def test_no_range_is_longer_than_the_data(monkeypatch, long, hours, names, on):
    """Right after a start the hourly prices are there before the long history: a button '1 year' would show one month."""
    now = time.time()
    line = [[int(now // 86400) - i, 60000 + i] for i in range(4000, -1, -1)]
    monkeypatch.setattr(readings, 'prices', lambda: {'line': line, 'high': {'usd': 126073, 'at': 1759777200}} if long else None)
    monkeypatch.setattr(markets, 'reading', lambda key: {'at': now, 'value': [[now - i * 3600, 90000 + i] for i in range(800, -1, -1)]} if hours and key == 'price_hours' else None)
    c = markets._price_chart()
    assert [n for _, n in c['ranges']] == names and dict(c['ranges'])[c['on']] == on and c['part'] == (not (long and hours))
    page = box.get(m, '/charts').get_data(as_text=True)
    assert re.findall(r'data-days="\d+"[^>]*aria-pressed="true">([^<]+)<', page.split('data-ranges="c-price"')[1].split('</div>')[0]) == [on]
    assert ('id="c-price-s" data-fresh="3600" data-wait' in page) == c['part']


# ---- covers ----
@pytest.mark.parametrize('path', ['/media/cover/books/401/big_print.jpg', '/media/cover/books/400/nothing.jpg', '/media/cover/books/400/..%2f..%2fcore%2fapp.py',
                                  '/media/cover/core/400/app.py', '/media/cover/books/400/%2e%2e', '/media/cover/books/400/big_print.jpg.py'])
def test_covers_serve_only_covers(path):
    assert box.get(m, path).status_code == 404


def test_cover_is_small_and_cached():
    r = box.get(m, '/media/cover/books/400/big_print.jpg')
    assert r.status_code == 200 and r.mimetype == 'image/webp' and len(r.data) < 60_000 and 'max-age=31536000' in r.headers['Cache-Control']


def test_a_cover_that_cannot_be_saved(monkeypatch, tmp_path):
    """A full disk: the reader gets the original picture, and no half-written copy stays behind."""
    from PIL import Image

    def full(*a, **k):
        raise OSError(28, 'No space left on device')
    monkeypatch.setattr(covers, '_CACHE', tmp_path)
    monkeypatch.setattr(Image.Image, 'save', full)
    r = box.get(m, '/media/cover/books/400/big_print.jpg')
    assert (r.status_code, r.mimetype) == (200, 'image/jpeg') and not [p for p in tmp_path.rglob('*') if p.is_file()]


def test_cover_addresses():
    assert covers.local('/static/images/headers/a.jpg', 400) == '/media/cover/headers/400/a.jpg'
    assert covers.local('https://evil.example/static/images/../a.jpg', 400) is None
    assert covers.share('https://images.pexels.com/photos/1/a.jpg').endswith('w=1200&h=630') and covers.share('https://evil.example/a.jpg') is None
