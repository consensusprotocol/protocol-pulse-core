"""web1 regression tests (staging box only; no network, no paid calls, no Amazon calls).

  H. Amazon Associates policy (mailbox 0022): one central tracking ID, validated product
     URLs, stale-tag replacement with query preservation, kill switch, disclosures, and no
     stale tag anywhere a public page renders Amazon links.
  I. Flags-off parity: without PP_READING_PREVIEW / PP_BRIEF_PREVIEW the private preview
     surfaces are not reachable and the default pages render.
"""
import os
import re
import socket

import pytest

assert sorted(n for _, n in socket.if_nameindex()) == ["lo"], "must run in the network-isolated box"

import test_phase0 as h  # noqa: E402,F401  (installs tripwires and stubs first)
from test_phase0 import app, client_as, HTTPS, _ip  # noqa: E402
import affiliate  # noqa: E402
import books_registry  # noqa: E402

TAG = "protocolpul02-20"
AMZ = re.compile(r'https://(?:www\.)?amazon\.com/[^"\'\s<>]+')


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("AMAZON_ASSOCIATE_TAG", raising=False)
    monkeypatch.setenv("PP_AFFILIATE_ENABLED", "1")   # policy tests run opted in; the default hold is tested below


def test_referral_hold_is_the_default(monkeypatch):
    monkeypatch.delenv("PP_AFFILIATE_ENABLED", raising=False)
    assert affiliate.associate_tag() == ""
    assert affiliate.product_url("1119473861") == "https://www.amazon.com/dp/1119473861"
    for v in ("", "0", "true", "yes", " 2"):
        monkeypatch.setenv("PP_AFFILIATE_ENABLED", v)
        assert affiliate.associate_tag() == "", v
    monkeypatch.delenv("PP_AFFILIATE_ENABLED", raising=False)
    html = client_as(cf_ip=_ip()).get("/books", base_url=HTTPS).get_data(as_text=True)
    assert "?tag=" not in html and "protocolpul02-20" not in html and affiliate.DISCLOSURE not in html


# ── H. affiliate policy ─────────────────────────────────────────────────────
def test_central_tag_is_founder_id():
    assert affiliate.FOUNDER_TAG == TAG and affiliate.associate_tag() == TAG


def test_only_registry_editions_are_tagged():
    elig = affiliate.eligible_asins()
    assert elig == {b["amazon_id"] for b in books_registry.load_registry()}
    assert "B004ZUOFIG" not in elig
    assert affiliate.product_url("B004ZUOFIG") == "https://www.amazon.com/dp/B004ZUOFIG"


@pytest.mark.parametrize("asin,ok", [("1119473861", True), ("006236250X", True), ("B0DVTCVX8J", True),
                                     ("9781119473862", False), ("b0dvtcvx8j", False), ("../x", False),
                                     ("B0DVTCVX8J?tag=x", False), ("", False), (None, False)])
def test_product_url_validates_identifier(asin, ok):
    if ok:
        assert affiliate.product_url(asin) == f"https://www.amazon.com/dp/{asin}?tag={TAG}"
    else:
        with pytest.raises(ValueError):
            affiliate.product_url(asin)


def test_retag_replaces_stale_and_preserves_query():
    u = "https://www.amazon.com/dp/1119473861?tag=protocolpulse-20&ref=nb_sb#frag"
    assert affiliate.retag(u) == f"https://www.amazon.com/dp/1119473861?ref=nb_sb&tag={TAG}#frag"
    assert affiliate.untag(u) == "https://www.amazon.com/dp/1119473861?ref=nb_sb#frag"
    # not an eligible edition: search page, unknown ASIN -> plain link, other params kept
    s = "https://www.amazon.com/s?k=Trezor+Safe+3&tag=protocolpulse-20&ref=nb_sb"
    assert affiliate.retag(s) == "https://www.amazon.com/s?k=Trezor+Safe+3&ref=nb_sb"
    assert affiliate.retag("https://www.amazon.com/dp/B004ZUOFIG?tag=protocolpulse-20") == "https://www.amazon.com/dp/B004ZUOFIG"
    for other in ("https://bookshop.org/a?tag=protocolpulse-20", "https://amazon.com.evil.example/dp/1119473861?tag=x",
                  "https://www.amazon.co.uk/dp/1119473861"):
        assert affiliate.retag(other) == other


@pytest.mark.parametrize("env,expected", [({"PP_AFFILIATE_ENABLED": "0"}, ""),
                                          ({"AMAZON_ASSOCIATE_TAG": "protocolpulse-20"}, ""),   # stale old account
                                          ({"AMAZON_ASSOCIATE_TAG": "bad tag"}, ""),
                                          ({"AMAZON_ASSOCIATE_TAG": "other-21"}, "other-21")])
def test_kill_switch_and_validation(monkeypatch, env, expected):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    assert affiliate.associate_tag() == expected
    url = affiliate.product_url("1119473861")
    assert url == "https://www.amazon.com/dp/1119473861" + (f"?tag={expected}" if expected else "")


def test_every_registry_edition_links_its_own_asin():
    books = books_registry.load_registry()
    assert books
    for b in books:
        assert affiliate.valid_asin(b["amazon_id"]), b["slug"]
        assert books_registry.amazon_url(b) == f"https://www.amazon.com/dp/{b['amazon_id']}?tag={TAG}"
        assert books_registry.amazon_url(b, "") == f"https://www.amazon.com/dp/{b['amazon_id']}"


def _amazon_links(html):
    return [u.replace("&amp;", "&") for u in AMZ.findall(html)]


def test_books_page_links_tagged_and_disclosed():
    r = client_as(cf_ip=_ip()).get("/books", base_url=HTTPS)
    html = r.get_data(as_text=True)
    assert r.status_code == 200
    links = [u for u in _amazon_links(html) if "/dp/" in u]
    asins = {b["amazon_id"] for b in books_registry.load_registry()}
    assert links and all(u.endswith(f"?tag={TAG}") for u in links)
    assert {re.search(r"/dp/([0-9A-Z]{10})", u).group(1) for u in links} <= asins
    assert affiliate.DISCLOSURE in html and "protocolpulse-20" not in html


def test_books_page_plain_links_when_disabled(monkeypatch):
    monkeypatch.setenv("PP_AFFILIATE_ENABLED", "0")
    html = client_as(cf_ip=_ip()).get("/books", base_url=HTTPS).get_data(as_text=True)
    assert "?tag=" not in html and affiliate.DISCLOSURE not in html


@pytest.mark.parametrize("path", ["/books", "/media", "/guides/cold-storage", "/api/books/metrics", "/"])
def test_no_stale_tag_on_public_pages(path):
    r = client_as(cf_ip=_ip()).get(path, base_url=HTTPS)
    if r.status_code == 404:
        pytest.skip(f"{path} not routed in this build")
    body = r.get_data(as_text=True)
    assert "protocolpulse-20" not in body
    for u in _amazon_links(body):
        q = u.split("?", 1)[1] if "?" in u else ""
        tags = re.findall(r"(?:^|&)tag=([^&#]+)", q)
        assert tags in ([], [TAG]), u


def test_api_metrics_uses_central_tag():
    j = client_as(cf_ip=_ip()).get("/api/books/metrics", base_url=HTTPS).get_json()
    assert j["books"] and all(b["amazon_url"].endswith(f"?tag={TAG}") for b in j["books"])
    assert all(b["bsr"] is None and b["data_status"] == "no_data" for b in j["books"])  # no rank/sales claims


def test_monetization_link_goes_through_policy():
    from services.monetization_service import MonetizationService
    m = MonetizationService.__new__(MonetizationService)
    assert m.generate_affiliate_link("amazon_book", "1119473861") == f"https://www.amazon.com/dp/1119473861?tag={TAG}"
    assert m.generate_affiliate_link("amazon_book", "not-an-asin") == ""


# ── I. flags-off parity ─────────────────────────────────────────────────────
PREVIEW = ("PP_READING_PREVIEW", "PP_BRIEF_PREVIEW")


@pytest.mark.parametrize("staging,flags", [("1", False), ("0", True), ("0", False)])
def test_preview_surfaces_closed_unless_staging_and_flag(monkeypatch, staging, flags):
    monkeypatch.setenv("PP_STAGING", staging)
    for f in PREVIEW:
        (monkeypatch.setenv(f, "1") if flags else monkeypatch.delenv(f, raising=False))
    c = client_as(cf_ip=_ip())
    assert c.get("/books/market", base_url=HTTPS).status_code == 404
    media = c.get("/media", base_url=HTTPS)
    assert media.status_code == 200 and "mp-empty" not in media.get_data(as_text=True)
    assert "private, no-store" not in media.headers.get("Cache-Control", "")
    books = c.get("/books", base_url=HTTPS).get_data(as_text=True)
    assert "/books/market" not in books
    for path in ("/", "/briefing"):
        r = c.get(path, base_url=HTTPS)
        assert r.status_code in (200, 302), (path, r.status_code)
        assert "PP_BRIEF_PREVIEW" not in r.get_data(as_text=True)


def test_preview_surfaces_open_only_with_both(monkeypatch):
    monkeypatch.setenv("PP_STAGING", "1")
    for f in PREVIEW:
        monkeypatch.setenv(f, "1")
    c = client_as(cf_ip=_ip())
    r = c.get("/books/market", base_url=HTTPS)
    assert r.status_code in (200, 503) and r.headers["Cache-Control"] == "private, no-store"


# ── J. release flags: production enable path, parity of Commander, click-to-load video ──
FLAGS = ("PP_FEATURE_MEDIA_V2", "PP_FEATURE_COMMANDER_V2", "PP_FEATURE_HOME_LIBRARY", "PP_FEATURE_ARTICLES_V2")


@pytest.fixture
def prod_flags(monkeypatch):
    monkeypatch.setenv("PP_STAGING", "0")
    for f in PREVIEW + FLAGS:
        monkeypatch.delenv(f, raising=False)
    import app as app_module  # homepage is cached 60 s; production flags change only with a restart
    app_module.cache.clear()
    return monkeypatch


def test_all_flags_off_render_legacy(prod_flags):
    c = client_as(cf_ip=_ip())
    for path in ("/media", "/premium", "/articles", "/"):
        body = c.get(path, base_url=HTTPS).get_data(as_text=True)
        assert "pp26/v2.css" not in body, path


def test_media_v2_production_flag(prod_flags):
    prod_flags.setenv("PP_FEATURE_MEDIA_V2", "1")
    r = client_as(cf_ip=_ip()).get("/media", base_url=HTTPS)
    body = r.get_data(as_text=True)
    assert r.status_code == 200 and "pp26/v2.css" in body and "Watch and read" in body
    assert "<iframe" not in body and "youtube-nocookie.com" not in body   # nothing loads before the press
    assert 'data-video="7_HCGU6NM7Y"' in body
    assert "private, no-store" not in r.headers.get("Cache-Control", "")


def test_library_pulse_has_no_production_flag(prod_flags):
    prod_flags.setenv("PP_FEATURE_LIBRARY_PULSE", "1")
    prod_flags.setenv("PP_READING_PREVIEW", "1")
    assert client_as(cf_ip=_ip()).get("/books/market", base_url=HTTPS).status_code == 404


def _offer(body):
    return (sorted(re.findall(r"\$(\d+)", body)), sorted(set(re.findall(r'href="(/subscribe/[^"]+|/register)"', body))))


def test_commander_v2_same_prices_and_checkout_links(prod_flags):
    c = client_as(cf_ip=_ip())
    legacy = _offer(c.get("/premium", base_url=HTTPS).get_data(as_text=True))
    prod_flags.setenv("PP_FEATURE_COMMANDER_V2", "1")
    body = c.get("/premium", base_url=HTTPS).get_data(as_text=True)
    assert "pp26/v2.css" in body
    v2 = _offer(body)
    assert v2[1] == legacy[1] and set(v2[0]) <= set(legacy[0]) and v2[0]


def test_articles_v2_production_flag(prod_flags):
    prod_flags.setenv("PP_FEATURE_ARTICLES_V2", "1")
    r = client_as(cf_ip=_ip()).get("/articles", base_url=HTTPS)
    assert r.status_code == 200 and "Latest reporting" in r.get_data(as_text=True)


def test_home_library_flag(prod_flags):
    c = client_as(cf_ip=_ip())
    prod_flags.setenv("PP_FEATURE_HOME_LIBRARY", "1")
    import app as app_module
    app_module.cache.clear()
    body = c.get("/", base_url=HTTPS).get_data(as_text=True)
    assert 'class="v2-paths"' in body and "/books#path-start-here" in body


# ── K. Commander terminal (GPT 2 PP-NIGHT-20261218-03): shared refresh budget, payload adapters ──
import json as _json  # noqa: E402
import shutil as _shutil  # noqa: E402
import subprocess as _sp  # noqa: E402

_V2_START = "// ── API Polling (commander_v2"
TERMINAL_TRIAL5_SHA = "69d1892a03d5a60953d6d458971524234da984860f2eb9230ea232a62f7c9da7"
_LEGACY_POLL = "setTimeout(tick, interval); // first tick after interval (SSR already loaded)"


def _terminal(c):
    r = c.get("/terminal", base_url=HTTPS)
    return r.status_code, r.get_data(as_text=True)


def test_terminal_flags_off_keeps_legacy_poller(prod_flags):
    st, body = _terminal(client_as(cf_ip=_ip()))
    assert st == 200 and _LEGACY_POLL in body and "pp_term_v2" not in body
    assert body.count("async function poll(") == 1


def test_terminal_flags_off_is_byte_identical_to_trial5_template():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = open(os.path.join(here, "templates", "signal_terminal.html"), encoding="utf-8").read()
    a, b = src.index("{% if term_v2 %}"), src.index("{% else %}", src.index("{% if term_v2 %}"))
    e = src.index("{% endif %}", b)
    legacy = src[:a] + src[b + len("{% else %}"):e] + src[e + len("{% endif %}"):]
    import hashlib
    assert hashlib.sha256(legacy.encode()).hexdigest() == TERMINAL_TRIAL5_SHA


def test_terminal_commander_v2_shared_budget(prod_flags):
    prod_flags.setenv("PP_FEATURE_COMMANDER_V2", "1")
    st, body = _terminal(client_as(cf_ip=_ip()))
    assert st == 200 and "pp_term_v2:" in body and _LEGACY_POLL not in body
    assert body.count("async function poll(") == 1
    i = body.index("const PP_TERM_PERIOD")
    per = body[i:body.index("};", i)]
    # five free endpoints share one 60/h per-client budget: at most 12+12+4+10+1 = 39 requests/h per browser
    want = {"price": 300000, "mempool": 300000, "'fear-greed'": 900000, "latest": 360000, "macro": 3600000}
    for k, v in want.items():
        assert f"{k}: {v}" in per, k
    assert sum(3600000 // v for v in want.values()) <= 60
    assert "document.hidden" in body and "localStorage" in body


def test_terminal_route_winners_are_recorded():
    rules = {}
    for r in app.url_map.iter_rules():
        if "GET" in r.methods:
            rules.setdefault(r.rule, []).append(r.endpoint)
    assert rules["/terminal"][0] == "pages.signal_terminal"
    for p in ("/api/v2/terminal/signal", "/api/v2/terminal/topics"):
        assert len(rules[p]) == 2, (p, rules[p])  # duplicate handlers documented, not changed (auth semantics)
        assert app.url_map.bind("x").match(p)[0] in rules[p]


_NODE = _shutil.which("node")


@pytest.mark.skipif(_NODE is None, reason="node not available in box")
def test_terminal_adapters_against_server_payloads(prod_flags):
    import routes_api
    prod_flags.setenv("PP_FEATURE_COMMANDER_V2", "1")
    _, body = _terminal(client_as(cf_ip=_ip()))
    i = body.index("const ppObs")
    js = body[i:body.index("const PP_TERM_NS", i)]
    # server fallback payloads (network is blocked in the box, so these are the error shapes)
    vectors = {
        "fear-greed": [{"today": 0, "today_class": "Extreme Fear", "yesterday": 3, "observed_at": "2026-12-18T00:00:00Z"},
                       routes_api._fetch_fear_greed()],
        "macro": [{"DXY": {"price": 104.2, "observed_at": "x"}, "GOLD": {"price": 2650.5, "observed_at": "x"},
                   "SP500": {"price": 6100, "observed_at": "x"},
                   "BTC_GOLD_RATIO": 38.1}, routes_api._fetch_macro()],
        "lightning": [{"node_count": 12000, "channel_count": 50000, "total_capacity": 500000000000,
                       "avg_capacity": 10000000}, routes_api._fetch_lightning()],
        "topics": [{"topics": [{"term": "ETF", "count": 4}]}],
        "mempool": [routes_api._fetch_mempool()],
    }
    prog = js + "\nconst V=" + _json.dumps(vectors) + ";const out={};for(const k in V){out[k]=V[k].map(v=>PP_TERM_ADAPT[k](v));}" \
        "process.stdout.write(JSON.stringify(out));"
    out = _json.loads(_sp.run([_NODE, "-e", prog], capture_output=True, text=True, timeout=20, check=True).stdout)
    fg_ok, fg_err = out["fear-greed"]
    assert fg_ok["value"] == 0 and fg_ok["classification"] == "Extreme Fear"   # genuine zero kept
    assert fg_err is None                                                        # fallback 50 never shown as live
    m_ok, m_err = out["macro"]
    assert (m_ok["dxy"], m_ok["gold"], m_ok["sp500"], m_ok["btc_gold_ratio"]) == (104.2, 2650.5, 6100, 38.1)
    assert m_err is None or all(m_err[k] is None for k in ("dxy", "gold", "sp500", "btc_gold_ratio"))
    ln_ok, ln_err = out["lightning"]
    assert ln_ok["capacity"].endswith(" BTC") and ln_ok["nodes"] and ln_ok["channels"] and ln_err is None
    assert out["topics"][0] == [{"name": "ETF", "velocity": 4}]
    assert out["mempool"][0] is None


# ── K2. web-rc4: provider observation timestamps on the five free terminal endpoints ──
class _Resp:
    def __init__(self, payload):
        self._p = payload
        self.text = str(payload)

    def json(self):
        return self._p


def _fake_get(table):
    def get(url, *a, **k):
        for key, payload in table.items():
            if key in url:
                return _Resp(payload)
        raise RuntimeError("unexpected url " + url)
    return get


def test_terminal_observed_at_from_providers(monkeypatch):
    import routes_api
    monkeypatch.setattr(routes_api.requests, "get", _fake_get({
        "alternative.me": {"data": [{"value": "0", "value_classification": "Extreme Fear", "timestamp": "1797552000"}]},
        "coins/bitcoin": {"last_updated": "2026-12-18T07:59:41.123Z",
                          "market_data": {"current_price": {"usd": 100000}, "last_updated": "2026-12-18T07:59:41.123Z"}},
        "finance.yahoo.com": {"chart": {"result": [{"meta": {"regularMarketPrice": 104.5, "previousClose": 104.0,
                                                               "regularMarketTime": 1797552000}}]}},
        "/api/mempool": {"count": 1234, "vsize": 1, "total_fee": 1},
        "fees/recommended": {"minimumFee": 1, "economyFee": 2, "hourFee": 3, "fastestFee": 4},
    }))
    fg = routes_api._fetch_fear_greed()
    assert fg["today"] == 0 and fg["observed_at"] == "2026-12-18T00:00:00Z" and fg["time_basis"] == "provider"
    pr = routes_api._fetch_btc_price_detail()
    assert pr["price"] == 100000 and pr["observed_at"] == "2026-12-18T07:59:41Z"
    mc = routes_api._fetch_macro()
    assert mc["DXY"]["observed_at"] == "2026-12-18T00:00:00Z"
    mp = routes_api._fetch_mempool()
    assert mp["count"] == 1234 and mp["observed_at"] and mp["time_basis"] == "fetch"


def test_terminal_failures_carry_no_observation(monkeypatch):
    import routes_api

    def boom(*a, **k):
        raise RuntimeError("offline")
    monkeypatch.setattr(routes_api.requests, "get", boom)
    fg = routes_api._fetch_fear_greed()
    assert fg.get("error") and fg.get("observed_at") is None
    mp = routes_api._fetch_mempool()
    assert mp.get("error") and mp.get("observed_at") is None
    mc = routes_api._fetch_macro()
    assert all(mc[k]["observed_at"] is None for k in ("DXY", "GOLD", "SP500"))


# ── K3. web-rc6: commander_v2 terminal contrast (GPT 1 0034 / QA): text only, flags off untouched ──
_DIM = re.compile(r'(?<![-\w])color:\s*rgba\(255,\s*255,\s*255,\s*0?\.(?:2|25|3|35|4)\)')


def test_terminal_contrast_only_with_commander_v2(prod_flags):
    c = client_as(cf_ip=_ip())
    _, off = _terminal(c)
    assert _DIM.search(off) and "color:#dc2626" in off and 'name="color-scheme"' not in off   # legacy parity
    prod_flags.setenv("PP_FEATURE_COMMANDER_V2", "1")
    _, on = _terminal(c)
    assert not _DIM.search(on) and "color:#dc2626" not in on.lower()
    assert '<meta name="color-scheme" content="dark">' in on and ".gold-bar{background-color:#f9cb6a}" in on
    # borders/backgrounds keep their legacy values
    assert on.count("rgba(220,38,38,0.2)") == off.count("rgba(220,38,38,0.2)")
