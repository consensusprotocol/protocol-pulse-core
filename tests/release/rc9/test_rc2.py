"""Phase 0 rc2 regression tests (staging box only; no network, no paid calls).

Covers the GPT 2 rejection items that are application-owned:
  1. CSRF on login and on every cookie-authenticated unsafe request; no
     browser-driven automatic posting to X.
  2. JWT: weak keys rejected; iss/aud/ver/iat bound; live account checked;
     LSAT accepts exactly what the API accepts.
  3. No billable startup probes.
  4. Turnstile hostname/action binding; administrator recovery tool.
  7. Release identity (/health) for mixed-version detection.
"""
import gzip
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import types
import uuid

import pytest

assert sorted(n for _, n in socket.if_nameindex()) == ["lo"], "must run in the network-isolated box"
assert os.environ["PP_STAGING"] == "1" and "/pp_phase0_20261217/stage/instance/stage.db" in os.environ["DATABASE_URL"]

import test_phase0 as h  # noqa: E402  (installs tripwires and stubs first)
from test_phase0 import (app, db, models, users, gen_stub, client_as, HTTPS, _ip,  # noqa: E402,F401
                         login_csrf, _jwt, commander_id, Tripwire, STAGE_ROOT)
import routes_helpers as rh  # noqa: E402
from services import lsat_service as lsat  # noqa: E402

UNSAFE = ("POST", "PUT", "PATCH", "DELETE")


def _concrete(rule):
    return re.sub(r"<(?:[^:<>]+:)?[^<>]+>", "1", rule.rule)


# ── 1. CSRF ──────────────────────────────────────────────────────────────────
def _unsafe_routes():
    out = []
    for r in app.url_map.iter_rules():
        if r.endpoint == "static":
            continue
        for m in sorted(set(r.methods or ()) & set(UNSAFE)):
            out.append((m, _concrete(r), r.endpoint))
    return sorted(set(out))


@pytest.mark.parametrize("role", ["member", "admin"])
@pytest.mark.parametrize("token", ["", "mismatch"], ids=["missing", "mismatched"])
def test_every_unsafe_route_rejects_cookie_session_without_csrf(users, role, token):
    """Exhaustive: every registered unsafe route, for a logged-in member and admin."""
    routes = _unsafe_routes()
    assert len(routes) > 100, len(routes)
    bad = []
    for method, path, ep in routes:
        c = client_as(role, users, cf_ip=_ip())
        r = c.open(path, method=method, base_url=HTTPS, json={},
                   headers={"X-CSRF-Token": token} if token else {})
        if r.status_code != 400:
            bad.append((method, path, ep, r.status_code))
    assert bad == [], bad


@pytest.mark.parametrize("how", ["X-CSRF-Token", "X-CSRFToken", "form", "json"])
def test_valid_csrf_is_accepted_in_every_supported_place(users, gen_stub, how):
    c = client_as("admin", users, cf_ip=_ip())
    kw = {"base_url": HTTPS}
    if how.startswith("X-"):
        kw["headers"] = {how: "csrf-admin"}
    elif how == "form":
        kw["data"] = {"csrf_token": "csrf-admin"}
    else:
        kw["json"] = {"csrf_token": "csrf-admin"}
    r = c.post("/api/trigger-automation", **kw)
    assert r.status_code == 200 and gen_stub == [False], (how, r.status_code)


def test_anonymous_and_service_callers_are_not_csrf_gated(monkeypatch, gen_stub):
    monkeypatch.setenv("PP_AUTOMATION_TOKEN", h.GOOD_TOKEN)
    r = client_as().post("/api/trigger-automation", base_url=HTTPS,
                         headers={"X-PP-Service-Token": h.GOOD_TOKEN})
    assert r.status_code == 200
    r = client_as(cf_ip=_ip()).post("/v1/auth/token", base_url=HTTPS,
                                    json={"email": "nobody@example.test", "password": "x"})
    assert r.status_code == 401          # reaches auth, not a CSRF 400


def test_unknown_route_and_method_keep_404_405(users):
    c = client_as("admin", users, cf_ip=_ip())
    assert c.post("/no-such-route-rc2", base_url=HTTPS).status_code == 404
    assert c.post("/health", base_url=HTTPS).status_code == 405


@pytest.mark.parametrize("case", ["missing", "mismatched", "valid"])
def test_login_csrf(users, monkeypatch, case):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")       # isolate CSRF from captcha
    c = client_as(cf_ip=_ip())
    t = login_csrf(c)
    data = {"username": users["member"][1], "password": "correct horse battery staple"}
    if case != "missing":
        data["csrf_token"] = t if case == "valid" else "mismatch"
    r = c.post("/login", base_url=HTTPS, data=data)
    with c.session_transaction(base_url=HTTPS) as s:
        logged_in = s.get("_user_id") == str(users["member"][0])
    assert logged_in == (case == "valid") and r.status_code == (302 if case == "valid" else 400)


def test_login_csrf_without_any_session_token(users, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    c = client_as(cf_ip=_ip())        # no GET /login first: no session token at all
    r = c.post("/login", base_url=HTTPS, data={"username": users["member"][1], "csrf_token": "",
                                               "password": "correct horse battery staple"})
    assert r.status_code == 400


def test_login_rotates_csrf_token(users, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    c = client_as(cf_ip=_ip())
    t = login_csrf(c)
    c.post("/login", base_url=HTTPS, data={"username": users["member"][1], "csrf_token": t,
                                          "password": "correct horse battery staple"})
    with c.session_transaction(base_url=HTTPS) as s:
        assert s.get("csrf_token") != t


def _page(c, path="/premium", **kw):
    r = c.get(path, base_url=HTTPS, **kw)
    assert r.status_code == 200, r.status_code
    return r


def test_csrf_shim_injected_for_logged_in_html(users):
    r = _page(client_as("member", users, cf_ip=_ip()))
    html = r.data.decode()
    assert '<meta name="csrf-token" content="csrf-member">' in html
    assert html.index('name="csrf-token"') < html.lower().index("</head>")
    assert "X-CSRF-Token" in html and int(r.headers["Content-Length"]) == len(r.data)


def test_csrf_shim_not_on_anonymous_pages_or_json(users):
    assert b'name="csrf-token"' not in _page(client_as(cf_ip=_ip())).data
    r = client_as("admin", users, cf_ip=_ip()).get("/health", base_url=HTTPS)
    assert r.is_json and b"csrf" not in r.data


def test_csrf_shim_survives_gzip(users):
    r = _page(client_as("member", users, cf_ip=_ip()), headers={"Accept-Encoding": "gzip"})
    body = gzip.decompress(r.data) if r.headers.get("Content-Encoding") == "gzip" else r.data
    assert b'<meta name="csrf-token" content="csrf-member">' in body


def test_no_browser_driven_auto_post_to_x():
    pat = re.compile(r"""(fetch|\.open|axios\.post|\$\.post)\(\s*['"][^'"]*tweet-new-node""")
    hits = []
    for base in (app.template_folder, app.static_folder):
        for root, _, files in os.walk(base):
            for f in files:
                if f.endswith((".html", ".js")):
                    p = os.path.join(root, f)
                    if pat.search(open(p, errors="ignore").read()):
                        hits.append(os.path.relpath(p, STAGE_ROOT))
    assert hits == [], hits


def test_live_terminal_renders_without_auto_tweet(users):
    r = client_as(cf_ip=_ip()).get("/live", base_url=HTTPS)
    if r.status_code == 200:
        assert b"tweet-new-node" not in r.data


# ── 2. JWT / LSAT ────────────────────────────────────────────────────────────
@pytest.mark.parametrize("key,accepted", [
    ("short", False), ("x" * 31, False), ("pulse-terminal-dev-secret-change-in-prod", False),
    ("k" * 32, True), ("K" * 64, True)])
def test_jwt_key_strength(monkeypatch, key, accepted):
    monkeypatch.setenv("JWT_SECRET_KEY", key)
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    derived = rh._derive_jwt_secret()
    assert (derived == key) is accepted and len(derived) >= 32


def test_derived_key_used_when_jwt_key_unset(monkeypatch):
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.setenv("SESSION_SECRET", "s" * 48)
    k = rh._derive_jwt_secret()
    assert k == rh._derive_jwt_secret() and "s" * 48 not in k


def _status(tok):
    with app.app_context():
        return rh.verify_api_jwt(tok)[0]


def _cases():
    S = lambda: rh._JWT_SECRET  # noqa: E731
    return {
        "valid": (lambda uid: _jwt(S(), user_id=uid), 200),
        "pre_rc2_format": (lambda uid: _jwt(S(), user_id=uid, iss=None, aud=None, ver=None, iat=None), 401),
        "old_version": (lambda uid: _jwt(S(), user_id=uid, ver=1), 401),
        "wrong_audience": (lambda uid: _jwt(S(), user_id=uid, aud="other"), 401),
        "wrong_issuer": (lambda uid: _jwt(S(), user_id=uid, iss="evil.example"), 401),
        "missing_iat": (lambda uid: _jwt(S(), user_id=uid, iat=None), 401),
        "public_default_key": (lambda uid: _jwt("pulse-terminal-dev-secret-change-in-prod", user_id=uid), 401),
        "free_tier_claim": (lambda uid: _jwt(S(), user_id=uid, tier="free"), 403),
        "unknown_user": (lambda uid: _jwt(S(), user_id=10 ** 9), 401),
        "alg_none": (lambda uid: __import__("jwt").encode(
            {"user_id": uid, "tier": "commander", "ver": 2}, None, algorithm="none"), 401),
    }


@pytest.mark.parametrize("case", list(_cases()))
def test_jwt_verification_and_lsat_agree(case):
    make, expected = _cases()[case]
    uid = commander_id()
    tok = make(uid)
    assert _status(tok) == expected, case
    with app.app_context():
        assert lsat._bearer_is_valid(tok) is (expected == 200), case
    r = client_as(cf_ip=_ip()).get("/v1/spaces/live", base_url=HTTPS, headers={"Authorization": "Bearer " + tok})
    if expected != 200:
        assert r.status_code == expected, (case, r.status_code)
    else:
        assert r.status_code not in (401, 403), r.status_code


def test_downgraded_and_deleted_accounts_lose_access_immediately():
    uid = commander_id()
    tok = _jwt(rh._JWT_SECRET, user_id=uid)
    assert _status(tok) == 200
    with app.app_context():
        u = db.session.get(models.User, uid)
        u.subscription_tier = "free"
        db.session.commit()
    assert _status(tok) == 403
    with app.app_context():
        db.session.delete(db.session.get(models.User, uid))
        db.session.commit()
    assert _status(tok) == 401


def test_min_iat_revokes_older_tokens(monkeypatch):
    uid = commander_id()
    tok = _jwt(rh._JWT_SECRET, user_id=uid)
    assert _status(tok) == 200
    import time
    monkeypatch.setenv("JWT_MIN_IAT", str(int(time.time()) + 60))
    assert _status(tok) == 401


def test_issued_token_is_accepted_everywhere(monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    uid = commander_id()
    with app.app_context():
        u = db.session.get(models.User, uid)
        u.set_password("correct horse battery staple")
        db.session.commit()
        email = u.email
    r = client_as(cf_ip=_ip()).post("/v1/auth/token", base_url=HTTPS,
                                    json={"email": email, "password": "correct horse battery staple"})
    assert r.status_code == 200, r.data[:200]
    tok = r.get_json()["token"]
    claims = __import__("jwt").decode(tok, options={"verify_signature": False})
    assert claims["iss"] == rh.JWT_ISSUER and claims["aud"] == rh.JWT_AUDIENCE and claims["ver"] == 2
    assert _status(tok) == 200
    with app.app_context():
        assert lsat._bearer_is_valid(tok) is True


# ── 3. No billable startup probes ────────────────────────────────────────────
class _NoCalls:
    """A provider client that fails the test if anything is called on it."""
    def __getattr__(self, name):
        raise Tripwire(f"provider client touched: {name}")


def test_ai_service_construction_makes_no_provider_call(monkeypatch):
    import services.ai_service as ais
    monkeypatch.setattr(ais.grok_service, "client", _NoCalls(), raising=False)
    monkeypatch.setattr(ais.gemini_service, "client", _NoCalls(), raising=False)
    monkeypatch.setattr(ais.grok_service, "test_connection", h._boom, raising=False)
    monkeypatch.setattr(ais.gemini_service, "test_connection", h._boom, raising=False)
    svc = ais.AIService()
    assert svc.grok_available is True and svc.gemini_available is True


def test_startup_batch_classify_is_opt_in():
    src = open(os.path.join(STAGE_ROOT, "core", "routes_helpers.py")).read()
    tail = src[src.index("def _startup_batch_classify"):]
    calls = [m.start() for m in re.finditer(r"^\s*_startup_batch_classify\(\)", tail, re.M)]
    assert calls, "call site missing"
    for pos in calls:
        guard = tail[max(0, pos - 200):pos]
        assert "PP_STARTUP_BATCH_CLASSIFY" in guard


# ── 4. Turnstile binding ─────────────────────────────────────────────────────
def _siteverify(monkeypatch, result):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "synthetic")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "synthetic")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    monkeypatch.setattr(rh.requests, "post", lambda *a, **k: types.SimpleNamespace(json=lambda: result))


@pytest.mark.parametrize("result,action,ok", [
    ({"success": True, "hostname": "protocolpulse.io", "action": "login"}, "login", True),
    ({"success": True, "hostname": "www.protocolpulse.io", "action": "login"}, "login", True),
    ({"success": True, "hostname": "protocolpulse.io"}, None, True),
    ({"success": True}, None, False),                                             # no hostname
    ({"success": True, "hostname": "attacker.example", "action": "login"}, "login", False),
    ({"success": True, "hostname": "protocolpulse.io.attacker.example"}, None, False),
    ({"success": True, "hostname": "protocolpulse.io", "action": "newsletter"}, "login", False),
    ({"success": True, "hostname": "protocolpulse.io"}, "login", False),          # action required
    ({"success": "true", "hostname": "protocolpulse.io"}, None, False),           # strict type
    ({"success": False, "hostname": "protocolpulse.io"}, None, False),
])
def test_turnstile_hostname_and_action(monkeypatch, result, action, ok):
    _siteverify(monkeypatch, result)
    assert h._verify("tok", action=action) is ok


def test_turnstile_allowed_hostnames_configurable(monkeypatch):
    _siteverify(monkeypatch, {"success": True, "hostname": "staging.protocolpulse.io"})
    assert h._verify("tok") is False
    monkeypatch.setenv("TURNSTILE_ALLOWED_HOSTNAMES", "staging.protocolpulse.io")
    assert h._verify("tok") is True


@pytest.mark.parametrize("action,ok", [("login", True), ("newsletter", False)])
def test_admin_login_gate_with_bound_token(users, monkeypatch, action, ok):
    """GPT 2's test_admin_login_gate[pass] with a realistic siteverify reply."""
    _siteverify(monkeypatch, {"success": True, "hostname": "protocolpulse.io", "action": action})
    c = client_as(cf_ip=_ip())
    assert c.get("/login", base_url=HTTPS).status_code == 200
    with c.session_transaction(base_url=HTTPS) as s:
        csrf = s["csrf_token"]
    r = c.post("/login", base_url=HTTPS, data={"username": users["admin"][1], "csrf_token": csrf,
                                              "password": "correct horse battery staple",
                                              "cf-turnstile-response": "stub"})
    with c.session_transaction(base_url=HTTPS) as s:
        logged_in = s.get("_user_id") == str(users["admin"][0])
    assert logged_in is ok
    if ok:
        assert r.status_code == 302 and r.location.endswith("/admin")


@pytest.mark.parametrize("tpl,action,count", [("login.html", "login", 1), ("index.html", "newsletter", 1),
                                              ("newsletter.html", "newsletter", 3)])
def test_widgets_declare_their_action(tpl, action, count):
    src = open(os.path.join(app.template_folder, tpl)).read()
    widgets = re.findall(r'<div[^>]*class="[^"]*cf-turnstile[^"]*"[^>]*>', src)
    assert len(widgets) == count and all(f'data-action="{action}"' in w for w in widgets), widgets


# ── 4b. Administrator recovery ───────────────────────────────────────────────
TOOL = os.path.join(STAGE_ROOT, "core", "scripts", "admin_recovery.py")


@pytest.fixture
def recovery_env(tmp_path, users):
    dbfile = tmp_path / "copy.db"
    shutil.copy(os.environ["DATABASE_URL"][len("sqlite:///"):], dbfile)
    con = sqlite3.connect(dbfile)            # rc3 anchor tables: start each copy clean
    for t in ("pp_admin_recovery_anchor", "pp_admin_recovery"):
        try:
            con.execute(f"DELETE FROM {t}")
        except sqlite3.OperationalError:
            pass
    con.commit()
    con.close()
    env = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PYTHONUSERBASE": os.environ.get("PYTHONUSERBASE", ""),
           "DATABASE_URL": f"sqlite:///{dbfile}", "PP_AUDIT_LOG": str(tmp_path / "audit.jsonl")}
    return env, dbfile


def _tool(env, *args):
    return subprocess.run([sys.executable, TOOL, *args], env=env, capture_output=True, text=True, timeout=60)


def _hash(dbfile, username):
    return sqlite3.connect(dbfile).execute("SELECT password_hash FROM user WHERE username=?", (username,)).fetchone()[0]


def test_recovery_status_and_dry_run_change_nothing(recovery_env, users):
    env, dbfile = recovery_env
    before = _hash(dbfile, users["admin"][1])
    r = _tool(env, "status")
    assert r.returncode == 0 and "admin accounts:" in r.stdout
    r = _tool(env, "reset-password", "--username", users["admin"][1], "--dry-run")
    assert r.returncode == 0 and "dry-run" in r.stdout
    assert _hash(dbfile, users["admin"][1]) == before and not os.path.exists(env["PP_AUDIT_LOG"])


def test_recovery_reset_is_audited_and_verifiable(recovery_env, users):
    env, dbfile = recovery_env
    before = _hash(dbfile, users["admin"][1])
    for _ in range(2):
        r = _tool(env, "reset-password", "--username", users["admin"][1])
        assert r.returncode == 0, r.stderr
    pw = r.stdout.split("single use):", 1)[1].split()[0]
    from werkzeug.security import check_password_hash
    import hashlib as _hl, sqlite3 as _sq
    after = _hash(dbfile, users["admin"][1])
    # rc3: the stored password becomes unusable; the one-time code is only a recovery-table hash
    assert after != before and not check_password_hash(after, pw) and len(pw) >= 20
    con = _sq.connect(dbfile)
    rows = con.execute("SELECT used_at FROM pp_admin_recovery WHERE code_hash=?",
                       (_hl.sha256(pw.encode()).hexdigest(),)).fetchall()
    con.close()
    assert rows == [(None,)]
    log = open(env["PP_AUDIT_LOG"]).read()
    assert pw not in log and len(log.splitlines()) == 2
    assert oct(os.stat(env["PP_AUDIT_LOG"]).st_mode & 0o777) == "0o600"
    assert _tool(env, "verify-audit").returncode == 0
    lines = log.splitlines()
    e = json.loads(lines[0])
    e["username"] = "someone-else"
    open(env["PP_AUDIT_LOG"], "w").write(json.dumps(e, sort_keys=True) + "\n" + lines[1] + "\n")
    r = _tool(env, "verify-audit")
    assert r.returncode == 1 and "BROKEN" in r.stdout


def test_recovery_refuses_non_admin_and_unknown(recovery_env, users):
    env, dbfile = recovery_env
    before = _hash(dbfile, users["member"][1])
    assert _tool(env, "reset-password", "--username", users["member"][1]).returncode != 0
    assert _tool(env, "reset-password", "--username", "no-such-user-rc2").returncode != 0
    assert _hash(dbfile, users["member"][1]) == before


def test_old_reset_admin_script_is_retired(recovery_env, users):
    env, dbfile = recovery_env
    before = _hash(dbfile, users["admin"][1])
    r = subprocess.run([sys.executable, os.path.join(STAGE_ROOT, "core", "reset_admin.py")],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode != 0 and "admin_recovery.py" in (r.stdout + r.stderr)
    assert _hash(dbfile, users["admin"][1]) == before
    assert "admin" not in re.findall(r"set_password\(['\"]([^'\"]+)", open(
        os.path.join(STAGE_ROOT, "core", "reset_admin.py")).read())


# ── 7. Release identity / mixed-version safety ───────────────────────────────
def test_health_reports_release():
    r = client_as(cf_ip=_ip()).get("/health", base_url=HTTPS)
    rel = json.load(open(os.path.join(STAGE_ROOT, "core", "RELEASE.json")))
    j = r.get_json()
    # web1: the release id comes from the candidate's own RELEASE.json (no hard-coded candidate name);
    # it must be a non-empty identifier and the running app must report exactly it.
    assert isinstance(rel["release"], str) and rel["release"].strip() and j.get("release") == rel["release"]
    assert j.get("release_integrity") == "ok" and len(j.get("release_digest") or "") == 16


@pytest.mark.parametrize("tpl", ["pp26.html", "books/library.html"])
def test_templates_tolerate_old_code_without_asset_url(tpl):
    """Templates are read at render time; if new templates land before the
    process restarts, old code (no asset_url global) must still render them."""
    src = open(os.path.join(app.template_folder, tpl)).read()
    exprs = [e for e in re.findall(r"\{\{[^}]*\}\}", src) if "asset_url(" in e]
    assert exprs
    for e in exprs:
        assert "asset_url is defined" in e, e
    import jinja2
    env = jinja2.Environment(loader=jinja2.DictLoader({"t": "".join(re.findall(r"\{\{[^}]*asset_url[^}]*\}\}", src))}))
    env.globals["url_for"] = lambda *a, **k: "/static/" + k.get("filename", "")
    out = env.get_template("t").render()
    assert "/static/" in out
