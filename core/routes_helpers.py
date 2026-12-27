"""
routes_helpers.py — Shared state, imports, decorators, and service instances
used across all route blueprints.
"""
from flask import render_template, request, jsonify, redirect, url_for, flash, make_response, session, Response, abort, send_file
from flask_login import login_required, login_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app import app, db, limiter, cache

import models

import hashlib
import json
import logging
import requests
import os
import re
import stripe
import uuid
from functools import wraps
from datetime import datetime, timedelta
import threading


# ── Cloudflare Turnstile CAPTCHA verification ────────────────────────────────

def _turnstile_mode():
    """Return 'enforce', 'disabled' (explicit operator opt-out) or 'misconfigured'."""
    if os.environ.get('TURNSTILE_DISABLED', '').strip().lower() in ('1', 'true', 'yes'):
        return 'disabled'
    secret = os.environ.get('TURNSTILE_SECRET_KEY', '').strip()
    site = os.environ.get('TURNSTILE_SITE_KEY', '').strip()
    if not secret or not site or secret == 'your_secret_key_here':
        return 'misconfigured'
    return 'enforce'


def _turnstile_allowed_hostnames():
    raw = os.environ.get('TURNSTILE_ALLOWED_HOSTNAMES', 'protocolpulse.io,www.protocolpulse.io')
    return {h.strip().lower() for h in raw.split(',') if h.strip()}


def verify_turnstile(token, allow_missing_token=False, action=None):
    """Verify a Cloudflare Turnstile token. Fails CLOSED (Phase 0).

    - Keys configured: the token must verify with Cloudflare. A missing token,
      a failed verification or an unreachable siteverify all return False.
    - TURNSTILE_DISABLED=1: explicit operator opt-out; returns True and logs an
      error on every call so it cannot go unnoticed.
    - Keys missing and not explicitly disabled: returns False (fail closed).
    - allow_missing_token=True: only for legacy forms that render no widget;
      a missing token is allowed but logged. A token that is present must
      still verify.
    - rc2: siteverify must report success, a hostname in
      TURNSTILE_ALLOWED_HOSTNAMES (default protocolpulse.io,www.protocolpulse.io)
      and, when `action` is given, the same widget action (data-action).
    """
    mode = _turnstile_mode()
    if mode == 'disabled':
        logging.error("Turnstile explicitly disabled by TURNSTILE_DISABLED — captcha NOT enforced")
        return True
    if mode == 'misconfigured':
        logging.error("Turnstile keys not configured — rejecting request (fail closed)")
        return False
    if not token:
        if allow_missing_token:
            logging.warning("Turnstile token missing on legacy form (%s) — allowed by caller", request.path)
            return True
        logging.warning("Turnstile token missing — rejected")
        return False
    try:
        from app import client_ip
        resp = requests.post(
            'https://challenges.cloudflare.com/turnstile/v0/siteverify',
            data={'secret': os.environ.get('TURNSTILE_SECRET_KEY', '').strip(),
                  'response': token, 'remoteip': client_ip()},
            timeout=5,
        )
        result = resp.json()
        if not isinstance(result, dict) or result.get('success') is not True:
            logging.warning("Turnstile verification failed: %s",
                            result.get('error-codes', []) if isinstance(result, dict) else 'bad response')
            return False
        # rc2: the token must have been issued for our site and for this form.
        hostname = str(result.get('hostname') or '').lower()
        if hostname not in _turnstile_allowed_hostnames():
            logging.warning("Turnstile hostname rejected: %r", hostname[:80])
            return False
        if action is not None and result.get('action') != action:
            logging.warning("Turnstile action mismatch: expected %s got %r", action, str(result.get('action'))[:40])
            return False
        return True
    except Exception as e:
        logging.error("Turnstile verification error (rejecting): %s", type(e).__name__)
        return False


# ── Phase 0: service-to-service authentication ───────────────────────────────
# Internal triggers (cron, workers) must present a shared secret. Loopback
# origin is NOT accepted as proof: the Cloudflare tunnel makes every external
# request arrive from 127.0.0.1.
import hmac as _hmac


def service_token_valid(env_name, header_name='X-PP-Service-Token'):
    """True only if env_name is set (>= 32 chars) and the request header matches."""
    expected = os.environ.get(env_name, '').strip()
    if len(expected) < 32:
        return False
    supplied = (request.headers.get(header_name) or '').strip()
    if not supplied:
        return False
    return _hmac.compare_digest(supplied.encode(), expected.encode())


def api_admin_required(f):
    """JSON-API variant of admin_required: 401/403 JSON instead of a redirect."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return jsonify({'error': 'authentication required'}), 401
        if not getattr(current_user, 'is_admin', False):
            return jsonify({'error': 'admin required'}), 403
        return f(*args, **kwargs)
    return decorated_function


# ── Service imports ──────────────────────────────────────────────────────────
from services.ai_service import AIService
from services.reddit_service import RedditService
from services.content_generator import ContentGenerator
from services.content_engine import ContentEngine
try:
    from services.substack_service import SubstackService
except ModuleNotFoundError:
    SubstackService = None
from services.newsletter import newsletter_service
try:
    from services.rss_service import RSSService
except ModuleNotFoundError:
    RSSService = None
try:
    from services.media_feed_service import MediaFeedService as _MFS
    media_feed_service = _MFS()
except Exception as _e:
    logging.warning('media_feed_service: %s', _e)
    media_feed_service = None
from services.printful_service import PrintfulService
from services.price_service import price_service
from services.youtube_service import YouTubeService
from services.node_service import NodeService
from services.ghl_service import ghl_service
from services.transcript_service import get_space_transcript, summarize_for_tweet

ADMIN_SECRET = os.environ.get('ADMIN_SECRET', '')


# ── Sentiment classification trigger ────────────────────────────────────────

def _trigger_sentiment_classification(article_id: int):
    """Spin up a background thread to classify the article."""
    def _classify_worker(aid):
        import time as _time
        _time.sleep(2)
        try:
            from services.sentiment_analyzer import classify_article
            result = classify_article(aid)
            if result:
                logging.info("Sentiment classification complete: article %s → %s", aid, result.get("sentiment"))
        except Exception as e:
            logging.error("Background sentiment classification failed for article %s: %s", aid, e)
    t = threading.Thread(target=_classify_worker, args=(article_id,), daemon=True)
    t.start()


def _startup_batch_classify():
    """Run on app startup: classify any unclassified articles from last 24h."""
    def _batch_worker():
        import time as _time
        _time.sleep(10)
        try:
            from services.sentiment_analyzer import batch_classify
            result = batch_classify(hours=24)
            logging.info("Startup batch classify: %s", result)
        except Exception as e:
            logging.error("Startup batch classify failed: %s", e)
    t = threading.Thread(target=_batch_worker, daemon=True)
    t.start()

# rc2: the startup batch classification makes paid LLM calls, so it no longer
# runs on every cold start. Opt in explicitly with PP_STARTUP_BATCH_CLASSIFY=1.
if os.environ.get('PP_STARTUP_BATCH_CLASSIFY', '').strip() == '1':
    _startup_batch_classify()
else:
    logging.info("Startup batch classify disabled (set PP_STARTUP_BATCH_CLASSIFY=1 to enable)")


# ── Service instances ────────────────────────────────────────────────────────
ai_service = AIService()
reddit_service = RedditService()
content_generator = ContentGenerator()
content_engine = ContentEngine()
if SubstackService is not None:
    try:
        substack_service = SubstackService()
    except Exception as e:
        logging.warning("Substack service initialization failed: %s", e)
        substack_service = None
else:
    substack_service = None
    logging.warning("Substack service not available (module not found)")

rss_service = RSSService() if RSSService is not None else None
printful_service = PrintfulService()


# ── Decorators ───────────────────────────────────────────────────────────────

def admin_required(f):
    """Decorator to enforce admin role-based access control"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash('Admin access required.')
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated_function


def premium_required(f):
    """Require Commander ($29/mo) or higher for premium hub access."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Sign in to access the Premium Hub.')
            return redirect(url_for('auth.login') + '?next=' + request.path)
        if not getattr(current_user, 'has_commander_tier', lambda: False)():
            flash('Premium Hub requires a Commander ($29/mo) subscription.')
            return redirect(url_for('pages.premium_page'))
        return f(*args, **kwargs)
    return decorated_function


def premium_hub_required(f):
    """Require any paid tier (Operator / Commander / Sovereign) for hub access."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Sign in to access the Premium Hub.')
            return redirect(url_for('auth.login') + '?next=' + request.path)
        if not getattr(current_user, 'has_premium', lambda: False)():
            flash('Premium Hub requires a paid subscription (Operator $21/mo or higher).')
            return redirect(url_for('pages.premium_page'))
        return f(*args, **kwargs)
    return decorated_function


def _require_csrf():
    """Abort 400 if POST CSRF token is missing or does not match session."""
    if request.method != "POST":
        return
    if not csrf_token_valid():
        abort(400, "Invalid or missing CSRF token")


def csrf_token_valid():
    """rc2: constant-time match of the request's CSRF token against the session."""
    expected = session.get("csrf_token") or ""
    supplied = (request.headers.get("X-CSRF-Token") or request.headers.get("X-CSRFToken")
                or request.form.get("csrf_token") or "")
    if not supplied and request.is_json:
        body = request.get_json(silent=True)
        if isinstance(body, dict):
            supplied = str(body.get("csrf_token") or "")
    if not expected or not supplied:
        return False
    return _hmac.compare_digest(str(supplied).encode(), str(expected).encode())


def _index_cache_key():
    """Cache key for homepage — separate for authenticated vs anonymous."""
    from flask_login import current_user
    return "index_" + (str(current_user.id) if current_user.is_authenticated else "anon")


# ── JWT auth for /v1/* API endpoints ─────────────────────────────────────────
import jwt as _jwt
import time as _time

_JWT_PUBLIC_DEFAULT = "pulse-terminal-dev-secret-change-in-prod"
_JWT_MIN_SECRET_LEN = 32
JWT_ISSUER = "protocolpulse.io"
JWT_AUDIENCE = "pp-api"
JWT_TOKEN_VERSION = 2   # rc2: tokens without ver=2 (all pre-rc2 tokens) are rejected


API_JWT_TIERS = ("commander", "sovereign")   # rc3: one tier set for issuance AND verification
_JWT_IAT_SKEW_SECONDS = 120


def _jwt_key_policy():
    """rc3 key policy. Returns (key, status); deterministic across processes.
    - JWT_SECRET_KEY strong (>= 32 chars, not the public default): ("explicit").
    - JWT_SECRET_KEY set but weak: REJECTED -> (None, "rejected"). API tokens are
      disabled in every process (issuance 503, verification 401) until fixed.
    - JWT_SECRET_KEY unset, strong SESSION_SECRET: separate derived key ("derived").
    - Nothing usable: (None, "unconfigured") -> API tokens disabled."""
    explicit = os.environ.get("JWT_SECRET_KEY", "").strip()
    if explicit:
        if len(explicit) >= _JWT_MIN_SECRET_LEN and explicit != _JWT_PUBLIC_DEFAULT:
            return explicit, "explicit"
        return None, "rejected"
    session_secret = os.environ.get("SESSION_SECRET", "").strip()
    if len(session_secret) >= _JWT_MIN_SECRET_LEN and session_secret != "dev_secret_key_protocol_pulse_2026":
        return _hmac.new(session_secret.encode(), b"pp-jwt-v1", hashlib.sha256).hexdigest(), "derived"
    return None, "unconfigured"


def _derive_jwt_secret():
    """Signing key for this process. When the policy yields no usable key, a
    random throwaway key is returned AND JWT_KEY_STATUS disables the token API,
    so no token is ever issued or accepted with it (rc3: stable fail-closed)."""
    key, status = _jwt_key_policy()
    if key:
        return key
    if status == "rejected":
        logging.error("JWT_SECRET_KEY rejected (shorter than %d chars or public default); "
                      "API tokens disabled until fixed", _JWT_MIN_SECRET_LEN)
    else:
        logging.error("No usable JWT_SECRET_KEY or SESSION_SECRET; API tokens disabled")
    return os.urandom(32).hex()


_JWT_SECRET = _derive_jwt_secret()
JWT_KEY_STATUS = _jwt_key_policy()[1]
_JWT_ALGORITHM = "HS256"
_JWT_EXPIRY_HOURS = 24


def jwt_api_enabled():
    return JWT_KEY_STATUS in ("explicit", "derived")


_REJECT_ALL_IAT = 2 ** 62


def _jwt_min_iat():
    """Revocation floor. Unset/empty -> 0. Malformed -> reject every token
    (rc3: a typo must never silently disable revocation)."""
    raw = os.environ.get("JWT_MIN_IAT", "").strip()
    if not raw:
        return 0
    try:
        v = int(raw)
    except ValueError:
        logging.error("JWT_MIN_IAT is malformed; rejecting all API tokens until fixed")
        return _REJECT_ALL_IAT
    if v < 0:
        logging.error("JWT_MIN_IAT is negative; rejecting all API tokens until fixed")
        return _REJECT_ALL_IAT
    return v


def verify_api_jwt(token):
    """Single verifier for API JWTs (used by _jwt_required and LSAT).
    Returns (http_status, payload_or_message). 200 means valid."""
    if not token:
        return 401, "Missing token"
    try:
        payload = _jwt.decode(token, _JWT_SECRET, algorithms=[_JWT_ALGORITHM],
                              audience=JWT_AUDIENCE, issuer=JWT_ISSUER,
                              options={"require": ["exp", "iat"]})
    except _jwt.ExpiredSignatureError:
        return 401, "Token expired"
    except _jwt.InvalidTokenError:
        return 401, "Invalid token"
    except Exception:
        return 401, "Invalid token"
    if not isinstance(payload, dict):
        return 401, "Invalid token"
    tier = payload.get("tier", "free")
    if tier not in API_JWT_TIERS:
        return 403, "Commander tier required"
    if payload.get("ver") != JWT_TOKEN_VERSION:
        return 401, "Token version revoked; request a new token"
    try:
        iat = int(payload.get("iat"))
    except (TypeError, ValueError):
        return 401, "Invalid token"
    if iat < _jwt_min_iat():
        return 401, "Token revoked; request a new token"
    if iat > int(_time.time()) + _JWT_IAT_SKEW_SECONDS:
        return 401, "Invalid token"
    if not jwt_api_enabled():   # rc3: deterministic fail-closed key policy
        return 401, "API tokens unavailable"
    # The account must still exist and still hold the tier (downgrades and
    # deletions take effect immediately, not at token expiry).
    try:
        uid = int(payload.get("user_id"))
        user = db.session.get(models.User, uid)
    except Exception:
        return 401, "Invalid token"
    if user is None:
        return 401, "Invalid token"
    if getattr(user, "subscription_tier", "free") not in API_JWT_TIERS:
        return 403, "Commander tier required"
    return 200, payload


def _jwt_required(f):
    """Decorator: validates Bearer JWT; injects _jwt_user_id, _jwt_tier into kwargs."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Missing or invalid Authorization header"}), 401
        status, result = verify_api_jwt(auth_header[7:].strip())
        if status != 200:
            return jsonify({"error": result}), status
        kwargs["_jwt_user_id"] = result.get("user_id")
        kwargs["_jwt_tier"] = result.get("tier")
        return f(*args, **kwargs)
    return decorated


def api_customer_required(f):
    """rc3: ONE gate for paid customer API routes. Accepts exactly one of:
      - Authorization: Bearer <API JWT>       (verify_api_jwt; per-user daily limit in the view)
      - Authorization: Bearer pp_live_<key>   (active ApiSubscriber; per-key hourly/burst limit)
      - Authorization: LSAT <token_id>:<preimage>  (paid Lightning token)
    Otherwise the LSAT 402 payment challenge is returned. Injects
    _jwt_user_id, _jwt_tier and _pp_access={"source": ...} into kwargs."""
    @wraps(f)
    def decorated(*args, **kwargs):
        from services import lsat_service
        auth = request.headers.get("Authorization", "") or ""
        if auth.startswith("Bearer "):
            bearer = auth[7:].strip()
            if bearer.startswith("pp_live_"):
                try:
                    sub = models.ApiSubscriber.query.filter_by(api_key=bearer).first()
                    ok = bool(sub is not None and sub.is_key_valid())
                except Exception:
                    ok = False
                if not ok:
                    return lsat_service.lsat_challenge()
                from services.api_key_service import check_rate_limit, log_request
                rl = check_rate_limit(sub, db, models)
                if not rl.get("allowed"):
                    resp = jsonify({"error": "Rate limit exceeded", "meta": rl})
                    resp.status_code = 429
                    if rl.get("retry_after"):
                        resp.headers["Retry-After"] = str(rl["retry_after"])
                    return resp
                log_request(sub, request.path, 200, 0, db, models)
                kwargs.update(_jwt_user_id=None, _jwt_tier=sub.tier,
                              _pp_access={"source": "api_key", "meta": rl})
                return f(*args, **kwargs)
            status, result = verify_api_jwt(bearer)
            if status != 200:
                return jsonify({"error": result}), status
            kwargs.update(_jwt_user_id=result.get("user_id"), _jwt_tier=result.get("tier"),
                          _pp_access={"source": "jwt"})
            return f(*args, **kwargs)
        if auth.startswith("LSAT "):
            token_id, sep, preimage = auth[5:].strip().partition(":")
            if not sep:
                return jsonify({"error": "Malformed LSAT header; expected LSAT <token_id>:<preimage>"}), 401
            if not lsat_service.validate_token(token_id, preimage):
                return jsonify({"error": "Invalid or expired LSAT token"}), 401
            kwargs.update(_jwt_user_id=None, _jwt_tier="lsat",
                          _pp_access={"source": "lsat", "meta": {"paid": True}})
            return f(*args, **kwargs)
        return lsat_service.lsat_challenge()
    return decorated


def _apply_rate_limit(user_id, tier):
    """Check rate limit; returns (allowed, meta_dict)."""
    from services.pulse_terminal_service import check_and_increment_rate_limit
    result = check_and_increment_rate_limit(user_id, tier)
    meta = {
        "tier": tier,
        "rate_limit_remaining": result["remaining"],
        "rate_limit_daily": result["limit"],
        "freshness": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return result["allowed"], meta


# ── rc3: one newsletter subscription path (JSON API and HTML form) ────────────
def newsletter_subscribe_request():
    """Shared by /api/newsletter/subscribe and /newsletter/subscribe.
    Accepts JSON or form bodies identically. A Turnstile token bound to this
    site and the "newsletter" action is REQUIRED (rc3: no missing-token
    exception). Returns (payload_dict, http_status)."""
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict):
        data = request.form.to_dict() if request.form else {}
    cf_token = str(data.get('cf-turnstile-response') or '')
    if not verify_turnstile(cf_token, action='newsletter'):
        return {'success': False, 'message': 'CAPTCHA verification failed'}, 403
    email = str(data.get('email') or '').strip().lower()
    if not email or '@' not in email:
        return {'success': False, 'message': 'Valid email required'}, 400
    source = request.referrer or 'api'
    # Check existing
    existing = models.NewsletterSubscriber.query.filter_by(email=email).first()
    if existing and existing.subscribed:
        return {'success': False, 'message': 'Already subscribed'}, 409
    if existing and not existing.subscribed:
        existing.subscribed = True
        existing.unsubscribed_at = None
        db.session.commit()
        return {'success': True, 'message': 'Re-subscribed successfully'}, 200
    unsub_token = str(uuid.uuid4())
    sub = models.NewsletterSubscriber(
        email=email,
        unsubscribe_token=unsub_token,
        subscribed=True,
        source=source[:50] if isinstance(source, str) else 'api',
    )
    db.session.add(sub)
    # Also set User flag
    user = models.User.query.filter_by(email=email).first()
    if user:
        user.newsletter_subscribed = True
    db.session.commit()

    # Send welcome email — write to retry queue first, then attempt immediately
    import threading, json as _json, pathlib as _pl
    _queue_dir = _pl.Path('/home/ultron/protocol_pulse/data/email_queue')
    _queue_dir.mkdir(parents=True, exist_ok=True)
    _queue_file = _queue_dir / f'welcome_{unsub_token[:8]}.json'
    _queue_file.write_text(_json.dumps({'email': email, 'token': unsub_token, 'type': 'welcome'}))
    def _send_welcome():
        try:
            from services.newsletter_service import _send_welcome_email
            ok = _send_welcome_email(email, unsub_token)
            if ok and _queue_file.exists():
                _queue_file.unlink()  # Remove from queue on success
                logging.info('Welcome email sent and dequeued for %s', email)
        except Exception as _e:
            logging.warning('Welcome email failed for %s (queued for retry): %s', email, _e)
    threading.Thread(target=_send_welcome, daemon=True).start()

    return {'success': True, 'message': 'Subscribed to Protocol Pulse'}, 200



# ── rc3: cost guard for public endpoints that spend money per call ───────────
# Paid AI (Anthropic/OpenAI/Gemini/Grok), TTS (ElevenLabs) and outbound SMS.
# Administrators are exempt. Everyone else (anonymous and members) shares:
#   PP_PAID_PUBLIC_ENABLED   "0" -> 503 for all non-admin callers (kill switch)
#   PP_PAID_PER_CLIENT_DAILY per client IP per UTC day, all guarded endpoints (default 20)
#   PP_PAID_GLOBAL_DAILY     all non-admin callers per UTC day (default 300)
# Counters persist in a small SQLite file so a restart does not reset them.
import sqlite3 as _sqlite3
_cost_lock = threading.Lock()


def _cost_db_path():
    default = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           'instance', 'pp_cost_guard.db')
    return os.environ.get('PP_COST_GUARD_DB', default)


def _int_env(name, default):
    try:
        v = int(os.environ.get(name, '').strip() or default)
        return v if v >= 0 else default
    except ValueError:
        return default


def paid_call_allowed(kind):
    """Returns (allowed, reason). Counts the call when allowed."""
    if current_user.is_authenticated and getattr(current_user, 'is_admin', False):
        return True, 'admin'
    if os.environ.get('PP_PAID_PUBLIC_ENABLED', '1').strip() == '0':
        return False, 'disabled'
    from app import client_ip
    day = datetime.utcnow().strftime('%Y-%m-%d')
    who = hashlib.sha256(('pp-cost:' + (client_ip() or '?')).encode()).hexdigest()[:24]
    per_client = _int_env('PP_PAID_PER_CLIENT_DAILY', 20)
    global_cap = _int_env('PP_PAID_GLOBAL_DAILY', 300)
    with _cost_lock:
        con = _sqlite3.connect(_cost_db_path(), timeout=5)
        try:
            con.execute('CREATE TABLE IF NOT EXISTS paid_calls (day TEXT, who TEXT, kind TEXT, n INTEGER, '
                        'PRIMARY KEY (day, who, kind))')
            mine = con.execute('SELECT COALESCE(SUM(n),0) FROM paid_calls WHERE day=? AND who=?',
                               (day, who)).fetchone()[0]
            total = con.execute('SELECT COALESCE(SUM(n),0) FROM paid_calls WHERE day=?', (day,)).fetchone()[0]
            if mine >= per_client:
                return False, 'client-daily'
            if total >= global_cap:
                logging.error("Paid public budget exhausted for %s (%d calls)", day, total)
                return False, 'global-daily'
            con.execute('INSERT INTO paid_calls (day, who, kind, n) VALUES (?,?,?,1) '
                        'ON CONFLICT(day, who, kind) DO UPDATE SET n = n + 1', (day, who, kind))
            con.commit()
        finally:
            con.close()
    return True, 'ok'


def paid_call_guard(kind):
    def deco(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            try:
                ok, reason = paid_call_allowed(kind)
            except Exception as e:  # fail closed if the budget cannot be checked
                logging.error("cost guard unavailable (%s): %s", kind, e)
                ok, reason = False, 'guard-error'
            if not ok:
                code = 503 if reason in ('disabled', 'guard-error') else 429
                return jsonify({'error': 'temporarily unavailable', 'reason': reason}), code
            return f(*args, **kwargs)
        return wrapper
    return deco


# ── PP-WEB-ELIGIBILITY-20261218: the one public article rule ─────────────────
# Every public read of articles (lists, counts, category and ticker results, metadata, redirects,
# detail lookups, search, JSON APIs) goes through these. Eligible means published IS TRUE.
# Drafts and withdrawn articles (published = FALSE) and unknown state (published IS NULL) are not
# public, and there is no fallback to them when nothing is published.
PUBLIC_ARTICLE_SQL = "articles.published = 1"


def public_article_filter():
    return models.Article.published.is_(True)


def public_articles():
    return models.Article.query.filter(public_article_filter())


def public_article_by_id(article_id):
    try:
        article_id = int(article_id)
    except (TypeError, ValueError):
        return None
    return public_articles().filter(models.Article.id == article_id).first()


def public_article_by_slug(slug):
    if not slug:
        return None
    return public_articles().filter(models.Article.slug == slug).first()
