"""Phase 0 regression tests — Protocol Pulse website security patch.

rc2 updates: login and every cookie-authenticated state change now need the
session CSRF token; Turnstile success must name an allowed hostname; API JWTs
carry iss/aud/ver and are checked against the live account.

Run ONLY inside the staging sandbox (no production .env, no API keys, dead
outbound proxy, throwaway SQLite DB, schedulers stubbed):

    ~/pp_phase0_20261217/stage/run.sh python3 -m pytest -q ../tests/test_phase0.py

No test performs a paid API call, a payment, a newsletter send, a tweet or a
publish. Every code path that could reach one is replaced by a stub or a
tripwire that fails the test if it is ever reached.
"""
import hashlib
import importlib
import json
import os
import sys
import types
import uuid

import pytest

sys.path.insert(0, os.path.dirname(__file__))
import pp_sandbox  # noqa: E402  (stubs schedulers before app import)

app_module = pp_sandbox.load_app()
app = app_module.app
db = app_module.db
import models  # noqa: E402
import routes_helpers  # noqa: E402

STAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
assert STAGE_ROOT.rstrip("/").split("/")[-2:] in (["pp_phase0_20261217", "stage"],
                                                  ["pp_phase0_20261217", "stage_before"]), STAGE_ROOT
assert "pp_phase0_20261217/stage" in app.config["SQLALCHEMY_DATABASE_URI"], "refusing to run against a non-staging DB"

GOOD_TOKEN = "t" * 48
HTTPS = "https://localhost"


# ── tripwires ────────────────────────────────────────────────────────────────
class Tripwire(Exception):
    pass


def _boom(*a, **k):
    raise Tripwire("a guarded side effect was reached")


def _install_fake(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


# Anything that could generate, publish, tweet, call or classify is a tripwire.
_install_fake("services.sentiment_tracker_service",
              sentiment_tracker=types.SimpleNamespace(run_daily_report=_boom))
_install_fake("services.briefing_engine",
              briefing_engine=types.SimpleNamespace(generate_daily_brief=_boom, check_emergency_flash=_boom))
_satomi_calls = []
_install_fake("services.satomi_voice",
              call_all_opted_in_subscribers=lambda text: _satomi_calls.append(text) or {"stub": True},
              handle_incoming_sms=_boom)
sys.modules["services.sentiment_analyzer"].classify_article = _boom
sys.modules["services.sentiment_analyzer"].batch_classify = _boom


@pytest.fixture(autouse=True)
def _restore_process_state():
    """trigger_automation chdirs and edits sys.path; undo after every test."""
    cwd, path = os.getcwd(), list(sys.path)
    env = dict(os.environ)
    yield
    os.chdir(cwd)
    sys.path[:] = path
    for k in set(os.environ) - set(env):
        del os.environ[k]
    os.environ.update(env)


@pytest.fixture(autouse=True)
def _no_spec_loading_of_production_x_service(monkeypatch):
    real = importlib.util.spec_from_file_location

    def guarded(name, location=None, *a, **k):
        if location and "x_service" in str(location):
            raise Tripwire("tweet path reached")
        return real(name, location, *a, **k)
    monkeypatch.setattr(importlib.util, "spec_from_file_location", guarded)


@pytest.fixture(autouse=True)
def _tripwire_generation_and_ai(monkeypatch):
    """Belt and braces: even if a guard were missing, nothing paid can run."""
    monkeypatch.setattr(routes_helpers.content_engine, "generate_and_publish_article", _boom, raising=False)
    import routes_api
    monkeypatch.setattr(routes_api, "_generate_episode_teaser", _boom, raising=False)
    try:
        import anthropic
        monkeypatch.setattr(anthropic, "Anthropic", _boom)
    except ImportError:
        pass


@pytest.fixture(scope="module")
def users():
    with app.app_context():
        out = {}
        for role, is_admin in (("member", False), ("admin", True)):
            uname = f"p0_{role}_{uuid.uuid4().hex[:6]}"
            u = models.User(username=uname, email=f"{uname}@example.test", is_admin=is_admin)
            u.set_password("correct horse battery staple")
            db.session.add(u)
            db.session.commit()
            out[role] = (u.id, uname)
        return out


def client_as(role=None, users=None, cf_ip=None):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "127.0.0.1"
    if cf_ip:
        c.environ_base["HTTP_CF_CONNECTING_IP"] = cf_ip
    if role:
        uid = users[role][0]
        with c.session_transaction(base_url=HTTPS) as s:
            s["_user_id"] = str(uid)
            s["_fresh"] = True
            s["csrf_token"] = "csrf-" + role
    return c


def _ip():
    """Unique documentation-range IP per call so rate-limit buckets don't collide."""
    n = uuid.uuid4().int
    return f"198.51.{n % 250}.{(n >> 8) % 250 + 1}"


def login_csrf(c, token="csrf-login"):
    """rc2: the login form needs the session CSRF token (login CSRF)."""
    with c.session_transaction(base_url=HTTPS) as s:
        s["csrf_token"] = token
    return token


# ── 1. Route table ───────────────────────────────────────────────────────────
REMOVED = ["/debug-routes", "/test/generate-article", "/api/debug/media",
           "/api/test-monitor-content", "/api/test-spaces-only"]


@pytest.mark.parametrize("rule", REMOVED)
def test_debug_and_test_routes_are_not_registered(rule):
    assert rule not in {r.rule for r in app.url_map.iter_rules()}


@pytest.mark.parametrize("path,method", [("/debug-routes", "get"), ("/api/debug/media", "get"),
                                         ("/test/generate-article", "post")])
def test_removed_routes_return_404_for_everyone(users, path, method):
    for role in (None, "member", "admin"):
        r = getattr(client_as(role, users, cf_ip=_ip()), method)(path, base_url=HTTPS, json={})
        assert r.status_code == 404, (role, path, r.status_code)


# ── 2. Article generation trigger ────────────────────────────────────────────
@pytest.fixture
def gen_stub(monkeypatch):
    import services.automation as automation
    calls = []

    def fake(force=False):
        calls.append(force)
        return {"success": True, "title": "stub", "article_id": None, "published": False}
    monkeypatch.setattr(automation, "generate_article_with_tracking", fake)
    # The real generator must never be constructed by these tests.
    import services.article_automation as aa
    monkeypatch.setattr(aa, "RealNewsArticleGenerator", _boom)
    return calls


def test_trigger_get_is_not_allowed(gen_stub):
    r = client_as(cf_ip=_ip()).get("/api/trigger-automation", base_url=HTTPS)
    assert r.status_code == 405 and gen_stub == []


@pytest.mark.parametrize("headers", [
    {},                                                        # plain loopback, like the old cron
    {"X-Forwarded-For": "127.0.0.1"},                          # spoofed forwarding
    {"X-Real-IP": "127.0.0.1"},
    {"X-PP-Service-Token": "wrong-token-" + "x" * 40},
    {"X-Internal-Token": "pp-internal-2026"},                  # old hard-coded default
])
def test_trigger_rejects_anonymous_and_loopback(gen_stub, monkeypatch, headers):
    monkeypatch.setenv("PP_AUTOMATION_TOKEN", GOOD_TOKEN)
    r = client_as().post("/api/trigger-automation", base_url=HTTPS, headers=headers)
    assert r.status_code == 401 and gen_stub == []


def test_trigger_fails_closed_when_token_unset_or_short(gen_stub, monkeypatch):
    monkeypatch.delenv("PP_AUTOMATION_TOKEN", raising=False)
    r = client_as(cf_ip=_ip()).post("/api/trigger-automation", base_url=HTTPS,
                                    headers={"X-PP-Service-Token": ""})
    assert r.status_code == 401
    monkeypatch.setenv("PP_AUTOMATION_TOKEN", "short")
    r = client_as(cf_ip=_ip()).post("/api/trigger-automation", base_url=HTTPS,
                                    headers={"X-PP-Service-Token": "short"})
    assert r.status_code == 401 and gen_stub == []


def test_trigger_rejects_member(gen_stub, users, monkeypatch):
    monkeypatch.setenv("PP_AUTOMATION_TOKEN", GOOD_TOKEN)
    c = client_as("member", users, cf_ip=_ip())
    r = c.post("/api/trigger-automation", base_url=HTTPS, headers={"X-CSRF-Token": "csrf-member"})
    assert r.status_code == 401 and gen_stub == []


def test_trigger_admin_requires_csrf_then_succeeds(gen_stub, users):
    c = client_as("admin", users, cf_ip=_ip())
    r = c.post("/api/trigger-automation", base_url=HTTPS)
    assert r.status_code == 400 and gen_stub == []
    r = c.post("/api/trigger-automation?force=1", base_url=HTTPS, headers={"X-CSRF-Token": "csrf-admin"})
    assert r.status_code == 200 and gen_stub == [True]
    assert r.get_json()["published"] is False


def test_trigger_service_token_succeeds_and_cannot_force(gen_stub, monkeypatch):
    monkeypatch.setenv("PP_AUTOMATION_TOKEN", GOOD_TOKEN)
    r = client_as().post("/api/trigger-automation?force=1", base_url=HTTPS,
                         headers={"X-PP-Service-Token": GOOD_TOKEN})
    assert r.status_code == 200 and gen_stub == [False]


# ── 3. Admin / internal endpoints ────────────────────────────────────────────
GATED = [
    ("post", "/api/tweet-new-node"), ("post", "/api/sentiment/generate"),
    ("post", "/api/sentiment/classify"), ("post", "/api/sentiment/batch"),
    ("post", "/api/sarah-briefing/generate"), ("post", "/api/sarah-briefing/check-flash"),
    ("post", "/api/series/teaser"), ("get", "/api/rss/refresh"), ("get", "/api/system-health"),
    ("post", "/api/panopticon/sovereign-analysis"), ("get", "/api/admin/data-health"),
    ("get", "/api/admin/gpu-status"),
]


@pytest.mark.parametrize("method,path", GATED)
def test_gated_endpoint_anonymous_401(method, path):
    r = getattr(client_as(cf_ip=_ip()), method)(path, base_url=HTTPS, json={"article_id": 1})
    assert r.status_code == 401, (path, r.status_code)


@pytest.mark.parametrize("method,path", GATED)
def test_gated_endpoint_member_403(users, method, path):
    # rc2: a valid CSRF token is sent so the request reaches the role check.
    r = getattr(client_as("member", users, cf_ip=_ip()), method)(
        path, base_url=HTTPS, json={"article_id": 1}, headers={"X-CSRF-Token": "csrf-member"})
    assert r.status_code == 403, (path, r.status_code)


@pytest.mark.parametrize("path", ["/api/admin/gpu-status", "/api/system-health", "/api/admin/data-health"])
def test_read_only_admin_endpoints_reachable_by_admin(users, path):
    r = client_as("admin", users, cf_ip=_ip()).get(path, base_url=HTTPS)
    assert r.status_code not in (401, 403), (path, r.status_code)


def test_call_subscribers_fails_closed_without_env(monkeypatch):
    monkeypatch.delenv("INTERNAL_API_TOKEN", raising=False)
    _satomi_calls.clear()
    for tok in ("", "pp-internal-2026"):
        r = client_as(cf_ip=_ip()).post("/api/satomi/call-subscribers", base_url=HTTPS,
                                        headers={"X-Internal-Token": tok}, json={})
        assert r.status_code == 403
    assert _satomi_calls == []


def test_call_subscribers_accepts_configured_service_token(monkeypatch):
    monkeypatch.setenv("INTERNAL_API_TOKEN", GOOD_TOKEN)
    _satomi_calls.clear()
    r = client_as().post("/api/satomi/call-subscribers", base_url=HTTPS,
                         headers={"X-Internal-Token": "pp-internal-2026"}, json={})
    assert r.status_code == 403 and _satomi_calls == []
    r = client_as().post("/api/satomi/call-subscribers", base_url=HTTPS,
                         headers={"X-Internal-Token": GOOD_TOKEN}, json={"brief_text": "x"})
    assert r.status_code == 200 and _satomi_calls == ["x"]   # stubbed: no call placed


def test_affiliates_admin_view_denies_member(users):
    from flask_login import login_user
    import blueprints.affiliates as aff
    with app.test_request_context("/admin/affiliates-s13", base_url=HTTPS):
        login_user(db.session.get(models.User, users["member"][0]))
        with pytest.raises(Exception) as ei:
            aff.admin_affiliates_s13()
        assert getattr(ei.value, "code", None) == 403


def test_social_monitor_has_admin_guard_in_source():
    src = open(os.path.join(STAGE_ROOT, "core", "routes_social.py")).read()
    for rule in ("/admin/social-monitor", "/api/monitor-content"):
        block = src[src.index(rule):src.index(rule) + 200]
        assert "@admin_required" in block, rule


# ── 4. Trusted client IP ─────────────────────────────────────────────────────
@pytest.mark.parametrize("peer,headers,expected", [
    ("127.0.0.1", {"CF-Connecting-IP": "203.0.113.5"}, "203.0.113.5"),
    ("::1", {"CF-Connecting-IP": "2001:db8::1"}, "2001:db8::1"),
    ("192.168.1.50", {"CF-Connecting-IP": "203.0.113.5"}, "192.168.1.50"),   # untrusted peer
    ("127.0.0.1", {"X-Forwarded-For": "203.0.113.9"}, "127.0.0.1"),          # XFF ignored
    ("127.0.0.1", {"CF-Connecting-IP": "not-an-ip"}, "127.0.0.1"),
])
def test_client_ip(peer, headers, expected):
    with app.test_request_context("/", environ_base={"REMOTE_ADDR": peer}, headers=headers):
        assert app_module.client_ip() == expected


# ── 5. Login rate limiting ───────────────────────────────────────────────────
def _bad_login(c):
    t = login_csrf(c)
    return c.post("/login", base_url=HTTPS, data={"username": "nobody", "password": "x", "csrf_token": t})


def test_login_limit_is_per_client_ip(users, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")       # isolate the limiter
    a = client_as(cf_ip=_ip())
    codes = [_bad_login(a).status_code for _ in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429, codes
    b = client_as(cf_ip=_ip())                            # a second visitor is unaffected
    t = login_csrf(b)
    r = b.post("/login", base_url=HTTPS, data={"username": users["member"][1], "csrf_token": t,
                                               "password": "correct horse battery staple"})
    assert r.status_code == 302


def test_login_limit_cannot_be_dodged_from_lan_with_forged_header(monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    codes = []
    for _ in range(11):
        c = app.test_client()
        c.environ_base["REMOTE_ADDR"] = "192.168.1.77"
        c.environ_base["HTTP_CF_CONNECTING_IP"] = _ip()   # different forged IP each time
        codes.append(_bad_login(c).status_code)
    assert codes[10] == 429, codes


def test_token_endpoint_shares_credential_budget(monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    c = client_as(cf_ip=_ip())
    for _ in range(10):
        _bad_login(c)
    r = c.post("/v1/auth/token", base_url=HTTPS, json={"email": "x@example.test", "password": "x"})
    assert r.status_code == 429


def test_login_get_is_not_rate_limited():
    c = client_as(cf_ip=_ip())
    assert all(c.get("/login", base_url=HTTPS).status_code == 200 for _ in range(12))


# ── 6. Turnstile fails closed ────────────────────────────────────────────────
def _verify(token, **kw):
    with app.test_request_context("/login", environ_base={"REMOTE_ADDR": "127.0.0.1"},
                                  headers={"CF-Connecting-IP": "203.0.113.7"}):
        return routes_helpers.verify_turnstile(token, **kw)


def test_turnstile_missing_keys_fails_closed(monkeypatch):
    for k in ("TURNSTILE_SECRET_KEY", "TURNSTILE_SITE_KEY", "TURNSTILE_DISABLED"):
        monkeypatch.delenv(k, raising=False)
    assert _verify("anything") is False
    assert _verify("", allow_missing_token=True) is False


def test_turnstile_missing_token_rejected_unless_caller_allows(monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "0xsecret")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "0xsite")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    assert _verify("") is False
    assert _verify("", allow_missing_token=True) is True


def test_turnstile_unreachable_siteverify_fails_closed(monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "0xsecret")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "0xsite")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    def down(*a, **k):
        raise ConnectionError("down")
    monkeypatch.setattr(routes_helpers.requests, "post", down)
    assert _verify("tok") is False


def test_turnstile_success_passes_real_client_ip(monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "0xsecret")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "0xsite")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    seen = {}

    class R:
        def __init__(self, ok): self.ok = ok
        def json(self): return {"success": self.ok, "hostname": "protocolpulse.io"}

    def fake_post(url, data=None, timeout=None):
        seen.update(data)
        return R(data["response"] == "good")
    monkeypatch.setattr(routes_helpers.requests, "post", fake_post)
    assert _verify("good") is True and seen["remoteip"] == "203.0.113.7"
    assert _verify("bad") is False


def test_turnstile_explicit_disable_is_the_only_bypass(monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    assert _verify("") is True


def test_login_rejected_when_turnstile_unverified(users, monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "0xsecret")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "0xsite")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    c = client_as(cf_ip=_ip())
    t = login_csrf(c)
    r = c.post("/login", base_url=HTTPS, data={
        "username": users["admin"][1], "password": "correct horse battery staple", "csrf_token": t})
    assert r.status_code == 200 and b"CAPTCHA" in r.data      # not logged in, no redirect


def test_login_page_renders_configured_sitekey(monkeypatch):
    monkeypatch.setitem(app.config, "TURNSTILE_SITE_KEY", "0xTESTSITEKEY")
    r = client_as(cf_ip=_ip()).get("/login", base_url=HTTPS)
    assert b'data-sitekey="0xTESTSITEKEY"' in r.data


# ── 7. JWT / LSAT bearer ─────────────────────────────────────────────────────
def commander_id():
    """A synthetic commander account (rc2 checks the live account behind a JWT)."""
    with app.app_context():
        uname = f"p0_cmd_{uuid.uuid4().hex[:6]}"
        u = models.User(username=uname, email=f"{uname}@example.test", is_admin=False)
        u.set_password(uuid.uuid4().hex)
        u.subscription_tier = "commander"
        db.session.add(u)
        db.session.commit()
        return u.id


def _jwt(secret, tier="commander", user_id=1, **claims):
    """rc2-format API token (iss/aud/ver/iat); pass claim=None to drop one."""
    import jwt, datetime as dt
    now = dt.datetime.utcnow()
    body = {"user_id": user_id, "tier": tier, "exp": now + dt.timedelta(hours=1), "iat": now,
            "iss": routes_helpers.JWT_ISSUER, "aud": routes_helpers.JWT_AUDIENCE,
            "ver": routes_helpers.JWT_TOKEN_VERSION}
    body.update(claims)
    body = {k: v for k, v in body.items() if v is not None}
    return jwt.encode(body, secret, algorithm="HS256")


def test_jwt_secret_is_not_public_default():
    assert routes_helpers._JWT_SECRET != "pulse-terminal-dev-secret-change-in-prod"
    assert len(routes_helpers._JWT_SECRET) >= 32


def test_lsat_bearer_rejects_forged_tokens():
    from services.lsat_service import _bearer_is_valid
    with app.app_context():
        assert _bearer_is_valid(_jwt("pulse-terminal-dev-secret-change-in-prod")) is False
        assert _bearer_is_valid("pp_live_" + "0" * 32) is False
        assert _bearer_is_valid(_jwt(routes_helpers._JWT_SECRET, user_id=commander_id())) is True
        key = "pp_live_" + uuid.uuid4().hex
        db.session.add(models.ApiSubscriber(email=f"{uuid.uuid4().hex[:8]}@example.test", api_key=key))
        db.session.commit()
        assert _bearer_is_valid(key) is True                     # real issued key keeps access
        sub = models.ApiSubscriber.query.filter_by(api_key=key).first()
        sub.is_active = False
        db.session.commit()
        assert _bearer_is_valid(key) is False                    # revoked key loses it


def test_jwt_required_endpoint_rejects_default_secret_token():
    c = client_as(cf_ip=_ip())
    forged = c.get("/v1/spaces/live", base_url=HTTPS,
                   headers={"Authorization": "Bearer " + _jwt("pulse-terminal-dev-secret-change-in-prod",
                                                              user_id=commander_id())})
    assert forged.status_code == 401, forged.status_code


# ── 8. Deterministic asset versioning ────────────────────────────────────────
def _sha12(rel):
    with open(os.path.join(app.static_folder, rel), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def test_asset_url_is_content_hash():
    with app.test_request_context("/"):
        for rel in ("pp26/site.css", "pp26/site.js", "pp26/books.css", "pp26/books.js"):
            assert app_module.asset_url(rel) == f"/static/{rel}?v={_sha12(rel)}"


def test_asset_version_changes_with_content_and_is_stable():
    rel = "pp26/_phase0_selftest.css"
    path = os.path.join(app.static_folder, rel)
    try:
        open(path, "w").write("a{color:red}")
        v1, v1b = app_module.asset_version(rel), app_module.asset_version(rel)
        open(path, "w").write("a{color:blue}")
        os.utime(path, ns=(os.stat(path).st_mtime_ns + 10**9,) * 2)
        v2 = app_module.asset_version(rel)
        assert v1 == v1b and v1 != v2 and len(v1) == 12
    finally:
        os.remove(path)


def test_asset_version_refuses_traversal():
    assert app_module.asset_version("../core/app.py") == "missing"


@pytest.mark.parametrize("path", ["/", "/books"])
def test_pp26_pages_reference_hashed_assets(path):
    r = client_as(cf_ip=_ip()).get(path, base_url=HTTPS)
    if r.status_code != 200:
        pytest.skip(f"{path} returned {r.status_code} in sandbox (no production data)")
    html = r.data.decode()
    assert f"/static/pp26/site.css?v={_sha12('pp26/site.css')}" in html
    assert "site.css?v=1217b" not in html
    if path == "/books":
        assert f"/static/pp26/books.css?v={_sha12('pp26/books.css')}" in html


def test_versioned_asset_is_immutable_and_unversioned_is_not():
    c = client_as(cf_ip=_ip())
    v = _sha12("pp26/site.css")
    r = c.get(f"/static/pp26/site.css?v={v}", base_url=HTTPS)
    assert r.status_code == 200 and "immutable" in r.headers["Cache-Control"] and "max-age=31536000" in r.headers["Cache-Control"]
    r = c.get("/static/pp26/site.css?v=000000000000", base_url=HTTPS)
    assert "immutable" not in r.headers.get("Cache-Control", "")


# ── 9. Commercial claims ─────────────────────────────────────────────────────
FORBIDDEN = ["early investment", "strategy call", "strategy session", "1-on-1", "discord",
             "telegram", "private signal group", "lifetime protocol access", "name in credits",
             "custom research requests", "on-chain bitcoin and lightning"]


def test_tier_features_have_no_unsupported_claims():
    from services.monetization_service import MonetizationService
    text = json.dumps(MonetizationService.SUBSCRIPTION_TIERS).lower()
    assert [w for w in FORBIDDEN if w in text] == []
    assert MonetizationService.SUBSCRIPTION_TIERS["commander"]["price_monthly"] == 29


@pytest.mark.parametrize("tpl", ["premium.html", "subscription_success.html", "value_stream.html"])
def test_templates_have_no_unsupported_claims(tpl):
    text = open(os.path.join(app.template_folder, tpl)).read().lower()
    assert [w for w in FORBIDDEN if w in text] == []


def test_premium_page_renders_without_claims():
    r = client_as(cf_ip=_ip()).get("/premium", base_url=HTTPS)
    assert r.status_code == 200
    text = r.data.decode().lower()
    assert [w for w in FORBIDDEN if w in text] == []


# ── 10. Unattended automation saves drafts ───────────────────────────────────
def test_automation_saves_unpublished(monkeypatch):
    import services.automation as automation
    import services.article_automation as aa

    class FakeGen:
        def __init__(self): pass
        def select_best_source(self):
            return {"title": "src", "url": f"https://example.test/{uuid.uuid4().hex}", "summary": "s"}
        def generate_article_from_source(self, source):
            return {"title": "Treasury Market Update Draws Bitcoin Analyst Attention",
                    "content": "<p>" + "Real content sentence. " * 60 + "</p>",
                    "summary": "summary", "category": "Bitcoin", "source_url": source["url"],
                    "source_type": "rss"}
    monkeypatch.setattr(aa, "RealNewsArticleGenerator", FakeGen)
    monkeypatch.setattr(aa, "_sanitize_title", lambda t: t)
    monkeypatch.setattr(aa, "_is_banned_template", lambda t: False)
    import services.articles.title_guard as tg
    monkeypatch.setattr(tg, "derive_title", lambda t, c: t)
    monkeypatch.setattr(tg, "validate_title", lambda t: True)
    _install_fake("services.pexels_image", get_pexels_image=lambda *a, **k: (None, None))
    monkeypatch.setenv("ENABLE_AUTO_PUBLISH", "true")             # must not matter
    with app.app_context():
        models.AutomationRun.query.filter_by(task_name="trigger_automation").delete()
        db.session.commit()
        res = automation.generate_article_with_tracking(force=True)
        assert res.get("success"), res
        art = db.session.get(models.Article, res["article_id"])
        assert art.published is False and res["published"] is False
