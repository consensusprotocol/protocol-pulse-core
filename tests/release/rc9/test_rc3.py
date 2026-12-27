"""Phase 0 rc3 regression tests (staging box only; no network, no paid calls).

One test group per GPT 2 rc2-rejection item that is application-owned:
  A. Token issuance == verification; JWT_MIN_IAT cutoff; future iat; key policy
  B. Customer API gate on /v1/signals/live (pp_live_ key, LSAT, JWT)
  C. Newsletter subscribe parity (JSON + form, all paths need a Turnstile
     token bound to the "newsletter" action)
  D. Newsletter send/dispatch authorization (no loopback / ADMIN_SECRET trust)
  E. Callback sender validation (Twilio signatures, CRM secret, Stripe secret)
  F. Anonymous paid-endpoint cost guard and SMS premium entitlement
  G. Administrator recovery: one-time code, forced password change, atomic
     audit, truncation/deletion detection, crash closure, concurrency

Run inside box.sh against stage (expect green) and stage_rc2 (expect red).
"""
import hashlib
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import time
import types
import uuid
from datetime import datetime, timezone

import pytest

assert sorted(n for _, n in socket.if_nameindex()) == ["lo"], "must run in the network-isolated box"
assert os.environ["PP_STAGING"] == "1" and "/pp_phase0_20261217/stage/instance/stage.db" in os.environ["DATABASE_URL"]

import test_phase0 as h  # noqa: E402,F401  (installs tripwires and stubs first)
from test_phase0 import (app, db, models, users, client_as, HTTPS, _ip,  # noqa: E402,F401
                         login_csrf, _jwt, Tripwire, STAGE_ROOT)
import routes_helpers as rh  # noqa: E402
import routes_api  # noqa: E402
from services import lsat_service as lsat  # noqa: E402

PW = "correct horse battery staple"


def _user(tier="free", admin=False):
    with app.app_context():
        uname = f"p3_{tier}_{uuid.uuid4().hex[:8]}"
        u = models.User(username=uname, email=f"{uname}@example.test", is_admin=admin)
        u.set_password(PW)
        u.subscription_tier = tier
        db.session.add(u)
        db.session.commit()
        return u.id, uname, u.email


def _tier(uid):
    with app.app_context():
        u = db.session.get(models.User, uid)
        return u.subscription_tier if u else None


def _status(tok):
    with app.app_context():
        return rh.verify_api_jwt(tok)[0]


@pytest.fixture(autouse=True)
def _isolated_cost_guard(tmp_path, monkeypatch):
    monkeypatch.setenv("PP_COST_GUARD_DB", str(tmp_path / "cost.db"))


# ── A. Tokens ────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("tier,usable", [("free", False), ("operator", False),
                                         ("commander", True), ("sovereign", True)])
def test_token_issuance_matches_verification(tier, usable):
    uid, _, email = _user(tier)
    r = client_as(cf_ip=_ip()).post("/v1/auth/token", base_url=HTTPS, json={"email": email, "password": PW})
    if usable:
        assert r.status_code == 200, r.get_json()
        assert _status(r.get_json()["token"]) == 200
    else:
        assert r.status_code == 403, (tier, r.status_code)   # never issued-then-rejected
    assert (_status(_jwt(rh._JWT_SECRET, tier=tier, user_id=uid)) == 200) is usable


@pytest.mark.parametrize("raw,accepts", [("", True), ("   ", True), ("0", True), ("garbage", False),
                                         ("-5", False), ("12.5", False), ("1e9", False)])
def test_min_iat_malformed_rejects_everything(monkeypatch, raw, accepts):
    uid = _user("commander")[0]
    tok = _jwt(rh._JWT_SECRET, user_id=uid)
    monkeypatch.setenv("JWT_MIN_IAT", raw)
    assert (_status(tok) == 200) is accepts, raw


def test_future_iat_rejected():
    uid = _user("commander")[0]
    assert _status(_jwt(rh._JWT_SECRET, user_id=uid, iat=int(time.time()) + 3600)) == 401


def test_issued_iat_is_integer_and_verifies():
    uid, _, email = _user("commander")
    r = client_as(cf_ip=_ip()).post("/v1/auth/token", base_url=HTTPS, json={"email": email, "password": PW})
    import jwt
    claims = jwt.decode(r.get_json()["token"], options={"verify_signature": False})
    assert isinstance(claims["iat"], int) and abs(claims["iat"] - time.time()) < 60


@pytest.mark.parametrize("env,status,usable", [
    ({"JWT_SECRET_KEY": "short"}, "rejected", False),
    ({"JWT_SECRET_KEY": "short", "SESSION_SECRET": "s" * 48}, "rejected", False),
    ({"JWT_SECRET_KEY": "pulse-terminal-dev-secret-change-in-prod"}, "rejected", False),
    ({"JWT_SECRET_KEY": "k" * 40}, "explicit", True),
    ({"SESSION_SECRET": "s" * 48}, "derived", True),
    ({}, "unconfigured", False)])
def test_key_policy_is_deterministic(monkeypatch, env, status, usable):
    """No randomness in the policy: the key is a pure function of the environment,
    so every worker process derives the same key (or the API is off everywhere)."""
    import hmac
    for k in ("JWT_SECRET_KEY", "SESSION_SECRET"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    first, second = rh._jwt_key_policy(), rh._jwt_key_policy()
    assert first == second and first[1] == status and (first[0] is not None) is usable
    if status == "derived":
        assert first[0] == hmac.new(env["SESSION_SECRET"].encode(), b"pp-jwt-v1", hashlib.sha256).hexdigest()
        assert env["SESSION_SECRET"] not in first[0]
    if status == "explicit":
        assert first[0] == env["JWT_SECRET_KEY"]


def test_rejected_key_disables_issuance_and_verification(monkeypatch):
    uid, _, email = _user("commander")
    tok = _jwt(rh._JWT_SECRET, user_id=uid)
    assert _status(tok) == 200
    monkeypatch.setattr(rh, "JWT_KEY_STATUS", "rejected", raising=False)
    assert _status(tok) == 401
    r = client_as(cf_ip=_ip()).post("/v1/auth/token", base_url=HTTPS, json={"email": email, "password": PW})
    assert r.status_code == 503


# ── B. Customer API gate (/v1/signals/live) ──────────────────────────────────
@pytest.fixture
def signals_stub(monkeypatch):
    import services.pulse_terminal_service as pts
    monkeypatch.setattr(pts, "get_live_signals", lambda limit=10: {"data": [{"stub": 1}], "stale": False})


def _api_key(tier="demo", active=True, status="active"):
    key = "pp_live_" + uuid.uuid4().hex
    with app.app_context():
        s = models.ApiSubscriber(email=f"api_{uuid.uuid4().hex[:8]}@example.test", api_key=key, tier=tier,
                                 is_active=active, subscription_status=status)
        db.session.add(s)
        db.session.commit()
    return key


def _live(auth=None):
    hdr = {"Authorization": auth} if auth else {}
    return client_as(cf_ip=_ip()).get("/v1/signals/live", base_url=HTTPS, headers=hdr)


def test_signals_accepts_active_api_key(signals_stub):
    r = _live("Bearer " + _api_key())
    assert r.status_code == 200 and r.get_json()["meta"]["source"] == "api_key", r.get_json()


@pytest.mark.parametrize("kw", [{"active": False}, {"status": "canceled"}])
def test_signals_rejects_inactive_api_key(signals_stub, kw):
    assert _live("Bearer " + _api_key(**kw)).status_code == 402


def test_signals_unknown_api_key_gets_payment_challenge(signals_stub):
    assert _live("Bearer pp_live_" + "0" * 32).status_code == 402


def test_signals_api_key_rate_limited_with_retry_after(signals_stub):
    key = _api_key("demo")                       # demo burst = 5 per minute
    codes = [_live("Bearer " + key) for _ in range(6)]
    assert [c.status_code for c in codes[:5]] == [200] * 5
    assert codes[5].status_code == 429 and codes[5].headers.get("Retry-After")


def test_signals_accepts_paid_lsat_only(signals_stub, monkeypatch):
    monkeypatch.setattr(lsat, "validate_token", lambda t, p: (t, p) == ("tok1", "ab" * 32))
    assert _live("LSAT tok1:" + "ab" * 32).status_code == 200
    assert _live("LSAT tok1:" + "cd" * 32).status_code == 401
    assert _live("LSAT tok1").status_code == 401


def test_signals_accepts_jwt_and_challenges_anonymous(signals_stub):
    uid = _user("commander")[0]
    assert _live("Bearer " + _jwt(rh._JWT_SECRET, user_id=uid)).status_code == 200
    r = _live()
    assert r.status_code == 402


# ── C. Newsletter subscribe parity ───────────────────────────────────────────
@pytest.fixture
def turnstile(monkeypatch):
    monkeypatch.setenv("TURNSTILE_SECRET_KEY", "0xsecret")
    monkeypatch.setenv("TURNSTILE_SITE_KEY", "0xsite")
    monkeypatch.delenv("TURNSTILE_DISABLED", raising=False)
    seen = []

    class R:
        def __init__(self, d): self.d = d
        def json(self): return self.d

    def fake_post(url, data=None, timeout=None, **k):
        seen.append(data.get("response"))
        tok = data.get("response")
        return R({"success": tok in ("good", "wrongaction"), "hostname": "protocolpulse.io",
                  "action": "newsletter" if tok == "good" else "login"})
    monkeypatch.setattr(rh.requests, "post", fake_post)

    # Welcome mail: the background thread imports services.newsletter_service, which is
    # absent in this build, so it only leaves a queue file (and the box has no network).
    monkeypatch.setattr(routes_api.ghl_service, "push_to_ghl", lambda *a, **k: {"success": False}, raising=False)
    return seen


PATHS = [("/api/newsletter/subscribe", "json"), ("/newsletter/subscribe", "json"),
         ("/newsletter/subscribe", "form"), ("/api/subscribe", "json")]


def _subscribe(path, kind, token):
    email = f"nl_{uuid.uuid4().hex[:10]}@example.test"
    body = {"email": email}
    if token is not None:
        body["cf-turnstile-response"] = token
    c = client_as(cf_ip=_ip())
    r = c.post(path, base_url=HTTPS, **({"json": body} if kind == "json" else {"data": body}))
    with app.app_context():
        row = models.NewsletterSubscriber.query.filter_by(email=email).first()
    return r, row


@pytest.mark.parametrize("path,kind", PATHS)
@pytest.mark.parametrize("token", [None, "", "bad", "wrongaction"])
def test_newsletter_rejects_without_valid_newsletter_token(turnstile, path, kind, token):
    r, row = _subscribe(path, kind, token)
    assert row is None, (path, kind, token)
    if kind == "json":
        assert r.status_code == 403, (path, token, r.status_code)


@pytest.mark.parametrize("path,kind", PATHS)
def test_newsletter_accepts_valid_token_everywhere(turnstile, path, kind):
    r, row = _subscribe(path, kind, "good")
    assert "good" in turnstile
    assert r.status_code in ((302,) if kind == "form" else (200,)), (path, r.status_code)
    if path != "/api/subscribe":                 # /api/subscribe stores via newsletter_service
        assert row is not None and row.subscribed


# ── D. Newsletter send / dispatch authorization ──────────────────────────────
@pytest.fixture
def engines(monkeypatch):
    sent = []

    class Engine:
        def send(self):
            sent.append(1)
            return {"stub": True}
    monkeypatch.setitem(sys.modules, "services.newsletter", types.SimpleNamespace(NewsletterEngine=Engine))
    import glob
    monkeypatch.setattr(glob, "glob", h._boom)          # dispatch must never reach the queue
    monkeypatch.setattr(routes_api, "ADMIN_SECRET", "a" * 40, raising=False)
    return sent


def _op(path, role=None, users=None, headers=None):
    c = client_as(role, users, cf_ip=_ip())
    hdr = dict(headers or {})
    if role:
        hdr["X-CSRF-Token"] = "csrf-" + role
    return c.post(path, base_url=HTTPS, headers=hdr)


@pytest.mark.parametrize("path", ["/api/newsletter/send", "/api/newsletter/dispatch"])
@pytest.mark.parametrize("who", ["anonymous", "member", "admin_secret_only", "short_service_token"])
def test_newsletter_operations_refuse_untrusted(engines, users, monkeypatch, path, who):
    monkeypatch.setenv("PP_NEWSLETTER_TOKEN", "short")
    if who == "anonymous":
        r = _op(path)
    elif who == "member":
        r = _op(path, "member", users)
    elif who == "admin_secret_only":
        r = _op(path, headers={"X-Admin-Secret": "a" * 40})
    else:
        r = _op(path, headers={"X-PP-Service-Token": "short"})
    assert r.status_code == 403 and not engines, (path, who, r.status_code)


@pytest.mark.parametrize("who", ["admin", "service_token"])
def test_newsletter_send_allows_admin_and_service_token(engines, users, monkeypatch, who):
    monkeypatch.setenv("PP_NEWSLETTER_TOKEN", "n" * 40)
    r = _op("/api/newsletter/send", "admin", users) if who == "admin" else \
        _op("/api/newsletter/send", headers={"X-PP-Service-Token": "n" * 40})
    assert r.status_code == 200 and engines == [1]


def test_admin_newsletter_send_still_needs_csrf(engines, users):
    c = client_as("admin", users, cf_ip=_ip())
    assert c.post("/api/newsletter/send", base_url=HTTPS).status_code in (400, 403) and not engines


# ── E. Callback sender validation ────────────────────────────────────────────
TWILIO_ROUTES = ["/api/satomi/voice", "/api/satomi/voice/choice", "/api/satomi/voice/outbound-twiml",
                 "/api/satomi/sms", "/api/oracle/voice-gather"]


@pytest.mark.parametrize("path", TWILIO_ROUTES)
@pytest.mark.parametrize("sig", [None, "bm90LWEtc2lnbmF0dXJl"])
def test_twilio_callbacks_require_signature(monkeypatch, path, sig):
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "t" * 32)
    hdr = {"X-Twilio-Signature": sig} if sig else {}
    r = client_as(cf_ip=_ip()).post(path, base_url=HTTPS, headers=hdr,
                                    data={"From": "+12025550123", "Body": "hi", "Digits": "1", "CallSid": "CA1"})
    assert r.status_code == 403, (path, r.status_code)


def _signed_ctx(path, params, url, token="t" * 32, host="127.0.0.1:5000"):
    from twilio.request_validator import RequestValidator
    sig = RequestValidator(token).compute_signature(url, params)
    return app.test_request_context(path, method="POST", data=params, base_url=f"http://{host}",
                                    headers={"X-Twilio-Signature": sig})


def test_twilio_signature_validation_unit(monkeypatch):
    from services.twilio_auth import twilio_request_valid
    p = {"From": "+12025550123", "Body": "hi"}
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "t" * 32)
    with _signed_ctx("/api/satomi/sms", p, "https://protocolpulse.io/api/satomi/sms"):
        assert twilio_request_valid() is True                         # tunnel: public base URL
    with _signed_ctx("/api/satomi/sms", p, "https://www.protocolpulse.io/api/satomi/sms", host="www.protocolpulse.io"):
        assert twilio_request_valid() is True                         # allow-listed host header
    with _signed_ctx("/api/satomi/sms", p, "https://evil.example/api/satomi/sms", host="evil.example"):
        assert twilio_request_valid() is False                        # foreign host not trusted
    with _signed_ctx("/api/satomi/sms", p, "https://protocolpulse.io/api/satomi/sms", token="x" * 32):
        assert twilio_request_valid() is False                        # wrong account token
    monkeypatch.delenv("TWILIO_AUTH_TOKEN")
    with _signed_ctx("/api/satomi/sms", p, "https://protocolpulse.io/api/satomi/sms"):
        assert twilio_request_valid() is False                        # unconfigured: fail closed


@pytest.mark.parametrize("secret,header,ok", [(None, None, False), ("c" * 40, None, False),
                                              ("c" * 40, "wrong" * 8, False), ("short", "short", False),
                                              ("c" * 40, "c" * 40, True)])
def test_crm_callback_requires_shared_secret(monkeypatch, secret, header, ok):
    if secret:
        monkeypatch.setenv("PP_CRM_WEBHOOK_SECRET", secret)
    else:
        monkeypatch.delenv("PP_CRM_WEBHOOK_SECRET", raising=False)
    hdr = {"X-PP-CRM-Secret": header} if header else {}
    r = client_as(cf_ip=_ip()).post("/api/crm/callback", base_url=HTTPS, headers=hdr, json={"type": "noop"})
    assert (r.status_code != 403) is ok, r.status_code


@pytest.mark.parametrize("kind", ["upgrade", "downgrade"])
def test_unsigned_stripe_events_cannot_change_tiers(monkeypatch, kind):
    monkeypatch.delenv("STRIPE_TERMINAL_WEBHOOK_SECRET", raising=False)
    tier = "free" if kind == "upgrade" else "commander"
    uid, _, email = _user(tier)
    sub_id, cus_id = "sub_" + uuid.uuid4().hex[:12], "cus_" + uuid.uuid4().hex[:12]
    with app.app_context():
        u = db.session.get(models.User, uid)
        u.stripe_subscription_id, u.stripe_customer_id = sub_id, cus_id
        db.session.commit()
    if kind == "upgrade":
        ev = {"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_forged", "customer": cus_id, "subscription": "sub_forged",
            "customer_details": {"email": email}, "metadata": {"tier": "sovereign"}}}}
    else:
        ev = {"type": "customer.subscription.deleted", "data": {"object": {"id": sub_id, "customer": cus_id}}}
    r = client_as(cf_ip=_ip()).post("/v1/stripe/webhook", base_url=HTTPS, data=json.dumps(ev),
                                    content_type="application/json")
    assert r.status_code == 503 and _tier(uid) == tier, (r.status_code, _tier(uid))


# ── F. Cost guard and SMS entitlement ────────────────────────────────────────
def _allowed(ip, kind="chat"):
    with app.test_request_context("/api/chat/ask", method="POST", environ_base={"REMOTE_ADDR": "127.0.0.1"},
                                  headers={"CF-Connecting-IP": ip}):
        return rh.paid_call_allowed(kind)


def test_cost_guard_per_client_cap(monkeypatch):
    monkeypatch.setenv("PP_PAID_PER_CLIENT_DAILY", "3")
    a, b = _ip(), _ip()
    assert [_allowed(a)[0] for _ in range(4)] == [True, True, True, False]
    assert _allowed(a, "oracle-query") == (False, "client-daily")     # cap spans all paid kinds
    assert _allowed(b)[0] is True


def test_cost_guard_global_cap(monkeypatch):
    monkeypatch.setenv("PP_PAID_GLOBAL_DAILY", "2")
    assert [_allowed(_ip())[0] for _ in range(3)] == [True, True, False]
    assert _allowed(_ip()) == (False, "global-daily")


def test_cost_guard_kill_switch_and_admin_exemption(monkeypatch, users):
    monkeypatch.setenv("PP_PAID_PUBLIC_ENABLED", "0")
    assert _allowed(_ip()) == (False, "disabled")
    from flask_login import login_user
    with app.test_request_context("/api/chat/ask", method="POST"):
        login_user(db.session.get(models.User, users["admin"][0]))
        assert rh.paid_call_allowed("chat") == (True, "admin")


def test_cost_guard_counters_survive_restart(monkeypatch, tmp_path):
    monkeypatch.setenv("PP_PAID_PER_CLIENT_DAILY", "1")
    ip = _ip()
    assert _allowed(ip)[0] is True
    con = sqlite3.connect(os.environ["PP_COST_GUARD_DB"])        # persisted, not in process memory
    assert con.execute("SELECT SUM(n) FROM paid_calls").fetchone()[0] == 1
    con.close()
    assert _allowed(ip)[0] is False


PAID = [("/api/chat/ask", {"question": "hi"}), ("/api/charts/ai-explain", {"chart": "x"}),
        ("/api/oracle/chat", {"message": "hi"}), ("/api/oracle/speak", {"text": "hi"}),
        ("/api/oracle/query", {"query": "hi"}), ("/api/sms/subscribe", {"phone": "2025550123"}),
        ("/api/faye/analyze", {"text": "hi"})]


@pytest.mark.parametrize("path,body", PAID)
@pytest.mark.parametrize("mode,code", [("kill", 503), ("cap", 429), ("broken", 503)])
def test_paid_endpoints_are_guarded_for_anonymous(monkeypatch, tmp_path, path, body, mode, code):
    if mode == "kill":
        monkeypatch.setenv("PP_PAID_PUBLIC_ENABLED", "0")
    elif mode == "cap":
        monkeypatch.setenv("PP_PAID_PER_CLIENT_DAILY", "0")
    else:
        monkeypatch.setenv("PP_COST_GUARD_DB", str(tmp_path))       # a directory: guard cannot open it
    r = client_as(cf_ip=_ip()).post(path, base_url=HTTPS, json=body)
    assert r.status_code == code, (path, mode, r.status_code)


@pytest.mark.parametrize("role", [None, "member"])
def test_sms_premium_tier_needs_commander(users, role):
    phone = "202555" + str(uuid.uuid4().int)[:4]
    c = client_as(role, users, cf_ip=_ip())
    hdr = {"X-CSRF-Token": "csrf-" + role} if role else {}
    r = c.post("/api/sms/subscribe", base_url=HTTPS, headers=hdr, json={"phone": phone, "tier": "premium"})
    assert r.status_code == 403, r.status_code
    with app.app_context():
        assert models.SmsSubscriber.query.filter_by(phone="+1" + phone).first() is None


# ── G. Administrator recovery ────────────────────────────────────────────────
TOOL = os.path.join(STAGE_ROOT, "core", "scripts", "admin_recovery.py")
CODE_MARK = "single use):"


def _env(tmp_path, dbfile=None, **extra):
    url = f"sqlite:///{dbfile}" if dbfile else os.environ["DATABASE_URL"]
    return {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path), "PYTHONUSERBASE": os.environ.get("PYTHONUSERBASE", ""),
            "DATABASE_URL": url, "PP_AUDIT_LOG": str(tmp_path / "audit.jsonl"), **extra}


def _tool(env, *args):
    return subprocess.run([sys.executable, TOOL, *args], env=env, capture_output=True, text=True, timeout=120)


def _issue(env, uname):
    r = _tool(env, "reset-password", "--username", uname)
    assert r.returncode == 0 and CODE_MARK in r.stdout, r.stdout + r.stderr
    return r.stdout.split(CODE_MARK, 1)[1].split()[0]


def _clean_recovery(dbfile):
    """Throwaway staging DB only: start each recovery test from an empty anchor."""
    con = sqlite3.connect(dbfile)
    for t in ("pp_admin_recovery_anchor", "pp_admin_recovery"):
        try:
            con.execute(f"DELETE FROM {t}")
        except sqlite3.OperationalError:
            pass
    con.commit()
    con.close()


@pytest.fixture
def stage_recovery(tmp_path):
    dbfile = os.environ["DATABASE_URL"][len("sqlite:///"):]
    assert "/pp_phase0_20261217/stage/instance/" in dbfile
    _clean_recovery(dbfile)
    return _env(tmp_path)


def _login(c, uname, pw):
    t = login_csrf(c)
    return c.post("/login", base_url=HTTPS, data={"username": uname, "password": pw, "csrf_token": t})


def test_recovery_code_login_is_one_time_and_forces_password_change(stage_recovery, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    _, uname, _ = _user("free", admin=True)
    code = _issue(stage_recovery, uname)
    assert b"Invalid" in _login(client_as(cf_ip=_ip()), uname, PW).data           # old password dead
    c = client_as(cf_ip=_ip())
    r = _login(c, uname, code)
    assert r.status_code == 302 and r.headers["Location"].endswith("/account/set-password")
    assert b"Invalid" in _login(client_as(cf_ip=_ip()), uname, code).data         # single use
    g = c.get("/admin", base_url=HTTPS)                                            # everything else blocked
    assert g.status_code == 302 and "/account/set-password" in g.headers["Location"]
    page = c.get("/account/set-password", base_url=HTTPS)
    assert page.status_code == 200
    tok = page.data.decode().split('name="csrf_token" value="', 1)[1].split('"', 1)[0]
    assert c.post("/api/newsletter/send", base_url=HTTPS, headers={"X-CSRF-Token": tok}).status_code == 403
    assert c.post("/account/set-password", base_url=HTTPS,
                  data={"password": "x" * 14, "confirm": "y" * 14, "csrf_token": tok}).status_code == 200
    assert c.post("/account/set-password", base_url=HTTPS,
                  data={"password": "new pass phrase 123", "confirm": "new pass phrase 123"}).status_code in (400, 403)
    r = c.post("/account/set-password", base_url=HTTPS,
               data={"password": "new pass phrase 123", "confirm": "new pass phrase 123", "csrf_token": tok})
    assert r.status_code == 302 and r.headers["Location"].endswith("/admin")
    assert "/account/set-password" not in c.get("/admin", base_url=HTTPS).headers.get("Location", "")
    assert _login(client_as(cf_ip=_ip()), uname, "new pass phrase 123").status_code == 302


def test_recovery_code_expires(stage_recovery, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    uid, uname, _ = _user("free", admin=True)
    code = _issue(stage_recovery, uname)
    con = sqlite3.connect(os.environ["DATABASE_URL"][len("sqlite:///"):])
    con.execute("UPDATE pp_admin_recovery SET expires_at = 1 WHERE user_id = ?", (uid,))
    con.commit()
    con.close()
    assert b"Invalid" in _login(client_as(cf_ip=_ip()), uname, code).data


def test_recovery_code_is_not_usable_for_other_admin(stage_recovery, monkeypatch):
    monkeypatch.setenv("TURNSTILE_DISABLED", "1")
    _, a, _ = _user("free", admin=True)
    _, b, _ = _user("free", admin=True)
    code = _issue(stage_recovery, a)
    assert b"Invalid" in _login(client_as(cf_ip=_ip()), b, code).data


@pytest.fixture
def copy_db(tmp_path, users):
    dbfile = tmp_path / "copy.db"
    shutil.copy(os.environ["DATABASE_URL"][len("sqlite:///"):], dbfile)
    _clean_recovery(dbfile)
    return dbfile


def _pw_hash(dbfile, uname):
    return sqlite3.connect(dbfile).execute("SELECT password_hash FROM user WHERE username=?", (uname,)).fetchone()[0]


def _recovery_rows(dbfile):
    try:
        return sqlite3.connect(dbfile).execute("SELECT COUNT(*) FROM pp_admin_recovery").fetchone()[0]
    except sqlite3.OperationalError:
        return 0


def test_audit_write_failure_changes_nothing(tmp_path, copy_db, users):
    uname = users["admin"][1]
    before = _pw_hash(copy_db, uname)
    r = _tool(_env(tmp_path, copy_db, PP_RECOVERY_FAIL="audit"), "reset-password", "--username", uname)
    assert r.returncode != 0 and CODE_MARK not in r.stdout
    assert _pw_hash(copy_db, uname) == before and _recovery_rows(copy_db) == 0
    assert _tool(_env(tmp_path, copy_db), "verify-audit").returncode == 0


def test_commit_failure_changes_nothing_and_closes_entry(tmp_path, copy_db, users):
    uname = users["admin"][1]
    before = _pw_hash(copy_db, uname)
    r = _tool(_env(tmp_path, copy_db, PP_RECOVERY_FAIL="commit"), "reset-password", "--username", uname)
    assert r.returncode != 0 and CODE_MARK not in r.stdout
    assert _pw_hash(copy_db, uname) == before and _recovery_rows(copy_db) == 0
    log = [json.loads(x) for x in open(tmp_path / "audit.jsonl")]
    assert [e["action"] for e in log] == ["reset-password", "aborted"] and log[1]["aborts"] == log[0]["hash"]
    assert _tool(_env(tmp_path, copy_db), "verify-audit").returncode == 0


@pytest.mark.parametrize("tamper", ["truncate", "delete", "edit", "empty"])
def test_tampered_or_missing_audit_log_fails_verification(tmp_path, copy_db, users, tamper):
    env = _env(tmp_path, copy_db)
    for _ in range(2):
        _issue(env, users["admin"][1])
    p = tmp_path / "audit.jsonl"
    lines = p.read_text().splitlines()
    if tamper == "truncate":
        p.write_text(lines[0] + "\n")
    elif tamper == "delete":
        p.unlink()
    elif tamper == "empty":
        p.write_text("")
    else:
        e = json.loads(lines[1])
        e["username"] = "someone-else"
        e["hash"] = hashlib.sha256(json.dumps({k: v for k, v in e.items() if k != "hash"},
                                              sort_keys=True).encode()).hexdigest()   # re-hashed forgery
        p.write_text(lines[0] + "\n" + json.dumps(e, sort_keys=True) + "\n")
    r = _tool(env, "verify-audit")
    assert r.returncode == 1 and "BROKEN" in r.stdout, (tamper, r.returncode, r.stdout)
    assert _tool(env, "reset-password", "--username", users["admin"][1]).returncode != 0   # refuses to proceed


def test_crash_between_audit_and_commit_is_reported_then_closed(tmp_path, copy_db, users):
    env = _env(tmp_path, copy_db)
    _issue(env, users["admin"][1])
    p = tmp_path / "audit.jsonl"
    prev = json.loads(p.read_text().splitlines()[-1])["hash"]
    ghost = {"ts": datetime.now(timezone.utc).isoformat(), "action": "reset-password", "user_id": users["admin"][0],
             "username": users["admin"][1], "prev": prev, "operator": "crash-sim", "operator_uid": 0, "host": "box"}
    ghost["hash"] = hashlib.sha256(json.dumps(ghost, sort_keys=True).encode()).hexdigest()
    with open(p, "a") as fh:
        fh.write(json.dumps(ghost, sort_keys=True) + "\n")
    r = _tool(env, "verify-audit")
    assert r.returncode == 2 and "INCOMPLETE" in r.stdout, r.stdout
    _issue(env, users["admin"][1])                                       # next reset closes it
    assert _tool(env, "verify-audit").returncode == 0
    acts = [json.loads(x)["action"] for x in p.read_text().splitlines()]
    assert acts == ["reset-password", "reset-password", "aborted", "reset-password"]


def test_concurrent_resets_keep_chain_and_single_live_code(tmp_path, copy_db, users):
    env = _env(tmp_path, copy_db)
    procs = [subprocess.Popen([sys.executable, TOOL, "reset-password", "--username", users["admin"][1]],
                              env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(4)]
    outs = [p.communicate(timeout=120) for p in procs]
    assert all(p.returncode == 0 for p in procs), outs
    assert _tool(env, "verify-audit").returncode == 0
    con = sqlite3.connect(copy_db)
    live = con.execute("SELECT COUNT(*) FROM pp_admin_recovery WHERE used_at IS NULL").fetchone()[0]
    anchor = con.execute("SELECT entries FROM pp_admin_recovery_anchor").fetchone()[0]
    assert live == 1 and anchor == 4
