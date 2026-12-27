import os
from blueprints.curated_mining import curated_mining_bp
from pathlib import Path
from dotenv import load_dotenv
# Load .env from the same directory as this file (core/) so it works from any cwd
load_dotenv(Path(__file__).resolve().parent / ".env")
# Also load parent ~/protocol_pulse/.env (override=False keeps core/.env values)
load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)

import logging
import json
import random
from flask import Flask, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from sqlalchemy.orm import DeclarativeBase
from flask_login import LoginManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
try:
    from flask_compress import Compress as _FlaskCompress
except ImportError:
    _FlaskCompress = None
    logging.warning("flask-compress not available — responses will not be gzipped.")
try:
    from flask_caching import Cache
    _cache = Cache(config={"CACHE_TYPE": "SimpleCache", "CACHE_DEFAULT_TIMEOUT": 60})
except ImportError:
    _cache = None

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

# 1. Initialize DB WITHOUT app first to prevent circular loops
db = SQLAlchemy(model_class=Base)

# 2. Create the app instance — use absolute paths so templates/static are always found
#    whether run as "app:app" from core/ or "core.app:app" from project root
_core_dir = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(_core_dir.parent / "templates"), static_folder=str(_core_dir.parent / "static"))

# Security: Uses .env secret, but provides a fallback for local dev
app.secret_key = os.environ.get("SESSION_SECRET", "dev_secret_key_protocol_pulse_2026")
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_NAME"] = "pp_session"


# Configure the database
database_url = os.environ.get("DATABASE_URL", "sqlite:////home/ultron/protocol_pulse/instance/protocol_pulse.db")
if database_url.startswith("sqlite:"):
    # SQLite doesn't support charset param — strip it if present (breaks file path)
    if "charset=utf8mb4" in database_url:
        database_url = database_url.replace("?charset=utf8mb4", "").replace("&charset=utf8mb4", "")

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# 3. Initialize extensions
db.init_app(app)
migrate = Migrate(app, db)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "auth.login"

# ── Phase 0: trusted client IP ──────────────────────────────────────────
# Production traffic arrives through the Cloudflare tunnel (cloudflared on this
# host -> localhost:5000), so request.remote_addr is always loopback. Only when
# the immediate peer is a trusted proxy do we accept Cloudflare's
# CF-Connecting-IP header. X-Forwarded-For and X-Real-IP are never trusted, and
# any other peer (LAN, direct) is keyed on its own socket address.
import ipaddress as _ipaddress

_TRUSTED_PROXY_PEERS = frozenset(
    p.strip() for p in os.environ.get("PP_TRUSTED_PROXY_PEERS", "127.0.0.1,::1").split(",") if p.strip()
)


def client_ip():
    """Best-effort real client IP for rate limiting and Turnstile."""
    from flask import request as _rq
    peer = _rq.remote_addr or ""
    if peer in _TRUSTED_PROXY_PEERS:
        cf_ip = (_rq.headers.get("CF-Connecting-IP") or "").strip()
        if cf_ip:
            try:
                return str(_ipaddress.ip_address(cf_ip))
            except ValueError:
                pass
    return peer or "unknown"


limiter = Limiter(key_func=client_ip, default_limits=[])
limiter.init_app(app)

# Turnstile site key must reach templates (login.html reads config).
app.config["TURNSTILE_SITE_KEY"] = os.environ.get("TURNSTILE_SITE_KEY", "")

app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 31536000  # 1 year for versioned static assets

if _FlaskCompress is not None:
    app.config['COMPRESS_REGISTER'] = True
    app.config['COMPRESS_MIN_SIZE'] = 500
    _FlaskCompress(app)

if _cache is not None:
    _cache.init_app(app)
    cache = _cache
else:
    class _NullCache:
        def init_app(self, app): pass
        def cached(self, timeout=None, key_prefix=None):
            def decorator(f): return f
            return decorator
    cache = _NullCache()

# ── Phase 0: deterministic asset versioning ───────────────────────────────
# asset_url('pp26/site.css') -> /static/pp26/site.css?v=<sha256[:12] of file>.
# Same bytes => same URL on every process and every deploy; any byte change
# produces a new URL, so long browser caching is safe.
import hashlib as _hashlib
_ASSET_HASH_CACHE = {}


_ASSET_MAX_BYTES = 5 * 1024 * 1024


def asset_version(filename):
    from werkzeug.security import safe_join as _safe_join
    path = _safe_join(app.static_folder, filename)
    if path is None:
        return "missing"
    try:
        st = os.stat(path)
    except OSError:
        return "missing"
    if st.st_size > _ASSET_MAX_BYTES:
        return "toolarge"
    key = (path, st.st_mtime_ns, st.st_size)
    v = _ASSET_HASH_CACHE.get(key)
    if v is None:
        h = _hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        v = h.hexdigest()[:12]
        _ASSET_HASH_CACHE[key] = v
    return v


def asset_url(filename):
    return url_for("static", filename=filename, v=asset_version(filename))


app.jinja_env.globals["asset_url"] = asset_url
app.jinja_env.globals["asset_version_of"] = asset_version

# ── web-rc10: Prototype F on the public pages (PP_FEATURE_DESIGN_F=1; off = the pages as they were) ──
import features as _features
if _features.on("design_f"):
    import design_f
    design_f.install(app)


# ── rc3: release identity + integrity (detects mixed-version processes) ────
# core/RELEASE.json lists the release and the sha256 of every release file.
# At start the process hashes those files as they are on disk: /health then
# reports the release, a digest of what this process started from, and
# whether every file matched (a partial or mixed swap shows "mismatch").
def _release_identity():
    import hashlib as _hl
    import json as _js
    root = Path(__file__).resolve().parent.parent
    try:
        meta = _js.loads((root / "core" / "RELEASE.json").read_text())
        files = meta["files"]
    except (OSError, ValueError, KeyError, TypeError):
        return "unversioned", None, "unknown"
    digest, ok = _hl.sha256(), True
    for rel in sorted(files):
        try:
            cur = _hl.sha256((root / rel).read_bytes()).hexdigest()
        except OSError:
            cur = None
        ok = ok and cur == files[rel]
        digest.update(f"{rel}\0{cur}\n".encode())
    return str(meta.get("release", "unknown"))[:64], digest.hexdigest()[:16], "ok" if ok else "mismatch"


PP_RELEASE, PP_RELEASE_DIGEST, PP_RELEASE_INTEGRITY = _release_identity()
app.config["PP_RELEASE"] = PP_RELEASE
app.config["PP_RELEASE_DIGEST"] = PP_RELEASE_DIGEST
app.config["PP_RELEASE_INTEGRITY"] = PP_RELEASE_INTEGRITY
if PP_RELEASE_INTEGRITY == "mismatch":
    logging.critical("Release files do not match core/RELEASE.json (mixed or partial release)")


# ── rc2: CSRF for every cookie-authenticated state change ──────────────────
# Unsafe methods from a logged-in session must carry the session CSRF token
# (form field csrf_token, header X-CSRF-Token, or JSON csrf_token). The login
# form is covered too (login CSRF). Requests without a logged-in session
# (webhooks, service-token and API-key callers) are not cookie-authenticated
# and are unaffected.
_CSRF_SAFE_METHODS = frozenset(("GET", "HEAD", "OPTIONS", "TRACE"))


@app.before_request
def _phase0_csrf_guard():
    from flask import request as _rq, abort as _abort
    if _rq.method in _CSRF_SAFE_METHODS or _rq.routing_exception is not None:
        return None  # unknown routes / methods fall through to their 404 / 405
    from flask_login import current_user as _cu
    if _rq.endpoint == "auth.login" or _cu.is_authenticated:
        from routes_helpers import csrf_token_valid
        if not csrf_token_valid():
            logging.warning("CSRF rejected: %s %s", _rq.method, _rq.path)
            _abort(400, "Invalid or missing CSRF token")
    return None


# rc3: after a one-time recovery login, nothing but setting a new password
# (or logging out) is allowed for that session.
_PW_CHANGE_ALLOWED = frozenset(("auth.set_password", "logout", "force_logout", "static"))


@app.before_request
def _rc3_force_password_change():
    from flask import request as _rq
    if not session.get("pp_must_set_password"):
        return None
    if _rq.endpoint in _PW_CHANGE_ALLOWED:
        return None
    if _rq.method in _CSRF_SAFE_METHODS:
        return redirect(url_for("auth.set_password"))
    from flask import abort as _abort
    _abort(403, "Set a new password first")


# Logged-in pages get the token as a <meta> tag plus a tiny same-origin shim
# that adds it to fetch/XHR and POST forms, so existing admin and member
# pages keep working without editing every template. Anonymous pages are not
# touched (no session token is written into them).
_CSRF_SHIM_JS = (
    "(function(){var m=document.querySelector('meta[name=\"csrf-token\"]');if(!m)return;"
    "var t=m.getAttribute('content'),S=/^(GET|HEAD|OPTIONS|TRACE)$/;"
    "function same(u){try{return new URL(u||location.href,location.href).origin===location.origin}catch(e){return false}}"
    "var F=window.fetch;if(F){window.fetch=function(i,o){o=o||{};var r=(typeof Request!=='undefined'&&i instanceof Request)?i:null;"
    "var meth=String(o.method||(r&&r.method)||'GET').toUpperCase(),url=r?r.url:String(i);"
    "if(!S.test(meth)&&same(url)){var h=new Headers(o.headers||(r&&r.headers)||{});if(!h.has('X-CSRF-Token'))h.set('X-CSRF-Token',t);o.headers=h;}"
    "return F.call(this,i,o);};}"
    "var XO=XMLHttpRequest.prototype.open,XS=XMLHttpRequest.prototype.send;"
    "XMLHttpRequest.prototype.open=function(m,u){this._ppm=String(m||'GET').toUpperCase();this._ppu=u;return XO.apply(this,arguments);};"
    "XMLHttpRequest.prototype.send=function(){try{if(!S.test(this._ppm)&&same(this._ppu))this.setRequestHeader('X-CSRF-Token',t);}catch(e){}return XS.apply(this,arguments);};"
    "function arm(f){if(!f||String(f.method).toLowerCase()!=='post'||!same(f.action))return;"
    "if(!f.querySelector('input[name=\"csrf_token\"]')){var x=document.createElement('input');x.type='hidden';x.name='csrf_token';x.value=t;f.appendChild(x);}}"
    "document.addEventListener('submit',function(e){arm(e.target);},true);"
    "document.addEventListener('DOMContentLoaded',function(){Array.prototype.forEach.call(document.forms,arm);});})();"
)


@app.after_request
def _phase0_csrf_shim(response):
    from flask import request as _rq
    try:
        from flask_login import current_user as _cu
        if (response.status_code != 200 or response.direct_passthrough
                or not (response.mimetype or "").startswith("text/html")
                or not _cu.is_authenticated):
            return response
        token = session.get("csrf_token")
        if not token:
            return response
        body = response.get_data(as_text=True)
        idx = body.lower().find("</head>")
        if idx < 0 or 'name="csrf-token"' in body:
            return response
        from markupsafe import escape as _esc
        tag = f'<meta name="csrf-token" content="{_esc(token)}"><script>{_CSRF_SHIM_JS}</script>'
        response.set_data(body[:idx] + tag + body[idx:])
    except Exception as _shim_err:  # never break a page over the shim
        logging.warning("CSRF shim skipped: %s", _shim_err)
    return response


@app.context_processor
def inject_csrf():
    """Inject CSRF token for forms. Generate once per session."""
    if "csrf_token" not in session:
        session["csrf_token"] = os.urandom(32).hex()
    return {"csrf_token": session.get("csrf_token")}


@app.after_request
def add_static_cache_headers(response):
    """Cache static assets aggressively: 1 year for images, 1 week for CSS/JS."""
    from flask import request

    # MICROPHONE: Permissions-Policy header required for getUserMedia in Chrome
    mic_routes = ('/oracle', '/stage', '/avatar', '/live')
    if any(request.path.startswith(p) for p in mic_routes) or request.path == '/':
        response.headers['Permissions-Policy'] = 'microphone=*, camera=*'
        response.headers['Feature-Policy'] = 'microphone *; camera *'
    else:
        response.headers['Permissions-Policy'] = 'microphone=(self), camera=(self)'

    if request.path.startswith("/static/"):
        _v = request.args.get("v", "")
        if (_v and len(_v) == 12 and request.path.startswith("/static/pp26/")
                and _v == asset_version(request.path[len("/static/"):])):
            # Content-addressed URL from asset_url(): safe to cache for a year.
            response.cache_control.max_age = 31536000
            response.cache_control.public = True
            response.cache_control.immutable = True
            return response
        if any(request.path.endswith(ext) for ext in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.ico')):
            response.cache_control.max_age = 31536000  # 1 year
        elif any(request.path.endswith(ext) for ext in ('.css', '.js')):
            response.cache_control.max_age = 604800  # 1 week
        else:
            response.cache_control.max_age = 86400  # 1 day
        response.cache_control.public = True
    elif request.path.startswith("/api/"):
        if "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "private, no-store"
    else:
        if "Cache-Control" not in response.headers:
            response.headers["Cache-Control"] = "public, no-cache, must-revalidate"
    return response


# 4. Define Template Filters
@app.template_filter('inject_ads')
def inject_ads(content):
    import models
    try:
        active_ads = models.Advertisement.query.filter_by(is_active=True).all()
        if not active_ads:
            return content
        ad = random.choice(active_ads)
        ad_html = f'''
        <div class="native-ad-unit my-4 p-3 border-start border-danger bg-dark rounded">
            <small class="text-muted d-block mb-2 text-uppercase" style="letter-spacing: 1px; font-size: 0.7rem;">Protocol Partner</small>
            <a href="{ad.target_url}" target="_blank" rel="noopener" class="text-decoration-none">
                <img src="{ad.image_url}" class="img-fluid mb-2 rounded" style="max-height: 150px;" alt="{ad.name}">
                <p class="mb-0 text-white fw-bold">{ad.name}</p>
            </a>
        </div>
        '''
        parts = content.split('</p>', 2)
        if len(parts) > 2:
            return parts[0] + '</p>' + parts[1] + '</p>' + ad_html + parts[2]
        return content + ad_html
    except Exception as e:
        logging.warning(f"Ad injection failed: {e}")
        return content

@app.template_filter('from_json')
def from_json_filter(value):
    if not value:
        return []
    try:
        return json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return []

@app.template_filter('to_est')
def to_est_filter(dt):
    """Convert a naive UTC datetime to Eastern Time for display."""
    if dt is None:
        return ""
    import pytz
    eastern = pytz.timezone("America/New_York")
    if dt.tzinfo is None:
        utc_dt = pytz.utc.localize(dt)
    else:
        utc_dt = dt
    return utc_dt.astimezone(eastern)

@app.template_filter('basename')
def basename_filter(path):
    """Return the basename of a path for use in templates."""
    if not path:
        return ""
    return os.path.basename(str(path).strip())

@app.template_filter('regex_search')
def regex_search_filter(value, pattern):
    """Search for a regex pattern in value. Returns first group or empty string."""
    if not value or not pattern:
        return ""
    import re
    m = re.search(pattern, str(value))
    return m.group(1) if m and m.lastindex else (m.group(0) if m else "")

@app.template_filter('article_header_display')
def article_header_display_filter(article):
    """Return a distinct header image URL for this article."""
    _OLD_DEFAULT = "https://images.unsplash.com/photo-1639762681485-074b7f938ba0?w=1200"
    if article is None:
        return _OLD_DEFAULT
    stored = (getattr(article, "header_image_url", None) or "").strip()
    if stored and stored != _OLD_DEFAULT:
        return stored
    return "/static/images/default-header.png"

# 5. User loader for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    import models
    return models.User.query.get(int(user_id))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


@app.route('/force-logout')
def force_logout():
    session.clear()
    return redirect(url_for('login'))


# =====================================
# THE IGNITION ZONE (CRITICAL ORDER)
# =====================================
# When we run as python app.py, __name__ is "__main__". Later, "import routes" does
# "from app import app", which loads this file again as module "app" (a second Flask
# app). Routes then register on that second app, but we call app.run() on this one → 404.
# So make "app" resolve to this same module when we are the main script.
if __name__ == "__main__":
    import sys
    sys.modules["app"] = sys.modules["__main__"]

with app.app_context():
    # 1. Load the models into memory first
    import models
    # 2. Create the tables (migration-safe: adds new columns/tables without dropping existing)
    db.create_all()
    # 2a. Commander onboarding columns (safe ALTER TABLE — ignores if already exist)
    try:
        from sqlalchemy import text as _sa_text
        _onb_migrations = [
            'ALTER TABLE user ADD COLUMN briefing_preference VARCHAR(30)',
            'ALTER TABLE user ADD COLUMN onboarding_completed BOOLEAN DEFAULT 0',
            'ALTER TABLE user ADD COLUMN onboarding_completed_at DATETIME',
        ]
        _conn = db.engine.connect()
        for _sql in _onb_migrations:
            try:
                _conn.execute(_sa_text(_sql))
                _conn.commit()
            except Exception:
                pass  # Column already exists
        _conn.close()
    except Exception as _onb_err:
        logging.warning("Onboarding migration failed (non-fatal): %s", _onb_err)
    # 2a-2. Sponsor-deck token columns (safe ALTER TABLE — ignores if already exist)
    try:
        from sqlalchemy import text as _sa_text
        _deck_migrations = [
            'ALTER TABLE sponsor_outreach ADD COLUMN deck_token VARCHAR(64)',
            'ALTER TABLE sponsor_outreach ADD COLUMN deck_sent_at DATETIME',
            'CREATE UNIQUE INDEX IF NOT EXISTS idx_sponsor_outreach_deck_token ON sponsor_outreach(deck_token)',
        ]
        _conn = db.engine.connect()
        for _sql in _deck_migrations:
            try:
                _conn.execute(_sa_text(_sql))
                _conn.commit()
            except Exception:
                pass  # Already exists
        _conn.close()
    except Exception as _deck_err:
        logging.warning("Sponsor-deck migration failed (non-fatal): %s", _deck_err)
    # 2b. SESSION 12 — Run sentiment intelligence migrations (adds article sentiment columns + tables)
    try:
        from utils.db_migrate_sentiment import run_migrations
        run_migrations(db)
        logging.info("SESSION 12: sentiment-intel migrations applied")
    except Exception as _e:
        logging.warning("SESSION 12: db_migrate_sentiment failed: %s", _e)
    # 3. ONLY NOW load the routes
    # 4. Register Terminal API blueprint BEFORE import routes (avoids circular import)
    try:
        from routes_premium_api import premium_api
        app.register_blueprint(premium_api)
        logging.info("Terminal API blueprint registered")
        # 5. Provision demo API key for playground
        from services.api_key_service import provision_demo_key
        provision_demo_key(db, models)
    except Exception as e:
        logging.warning("Terminal API blueprint not loaded: %s", e)
    import routes
    # 6. Initialize FTS5 search index (SESSION 17 — GLOBAL SEARCH)
    try:
        import importlib.util as _ilu
        import os as _os
        _svc_path = _os.path.join(_os.path.dirname(__file__), 'services', 'search_service.py')
        _spec = _ilu.spec_from_file_location('search_service', _svc_path)
        _search_svc = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_search_svc)
        _search_svc.init_fts_index(db)
        _search_svc.populate_fts_index(db)
        logging.info("FTS5 search index initialized")
    except Exception as _fts_init_err:
        logging.warning("FTS5 search index init failed (non-fatal): %s", _fts_init_err)

app.register_blueprint(curated_mining_bp)

# ── Intelligence Terminal Blueprint ──────────────────────────────────────
try:
    from blueprints.intelligence import intelligence_bp
    app.register_blueprint(intelligence_bp)
    logging.info("Intelligence Terminal blueprint registered")
except Exception as _intel_err:
    logging.warning("Intelligence Terminal blueprint not loaded: %s", _intel_err)

# ── Panopticon Blueprint ────────────────────────────────────────────────
try:
    from blueprints.panopticon import panopticon_bp
    app.register_blueprint(panopticon_bp)

    # Convergence Engine V1 API
    from blueprints.intelligence_api_v1 import intel_api_v1
    app.register_blueprint(intel_api_v1)
    from blueprints.api_v1 import api_v1_bp
    app.register_blueprint(api_v1_bp)
    logging.info('API v1 registered')

    try:
        import sys as _ov_sys; _ov_sys.path.insert(0,"/home/ultron/protocol_pulse")
        from services.oracle_voice_service import oracle_voice_bp
        app.register_blueprint(oracle_voice_bp)
        logging.info("Oracle voice blueprint registered")
    except Exception as _ov_e:
        logging.warning("Oracle voice not loaded: %s", _ov_e)

    try:
        import sys as _vo_sys; _vo_sys.path.insert(0, "/home/ultron/protocol_pulse")
        from services.voice_ops_blueprint import voice_ops_bp
        app.register_blueprint(voice_ops_bp)
        logging.info("Voice ops blueprint registered")
    except Exception as _vo_e:
        logging.warning("Voice ops not loaded: %s", _vo_e)
    logging.info("Panopticon blueprint registered")
except Exception as _pano_err:
    logging.warning("Panopticon blueprint not loaded: %s", _pano_err)

# ── Start Sentinel Daemon ────────────────────────────────────────────────
# rc2: the Sentinel daemon opens outbound websockets at startup. It stays on
# by default (unchanged behaviour); PP_SENTINEL_ENABLED=0 starts the web
# process with no outbound connections at all (used for cold-start proof).
try:
    if os.environ.get("PP_SENTINEL_ENABLED", "1").strip() == "0":
        raise RuntimeError("disabled by PP_SENTINEL_ENABLED=0")
    import importlib.util as _ilu_sentinel
    _sentinel_path = str(Path(__file__).resolve().parent.parent / "services" / "sentinel.py")
    _sentinel_spec = _ilu_sentinel.spec_from_file_location("_sentinel_daemon_boot", _sentinel_path)
    _sentinel_boot = _ilu_sentinel.module_from_spec(_sentinel_spec)
    _sentinel_spec.loader.exec_module(_sentinel_boot)
    _sentinel_boot.start_sentinel()
    logging.info("Sentinel daemon started")
except Exception as _sentinel_err:
    logging.warning("Sentinel daemon failed to start: %s", _sentinel_err)

# Diagnose: confirm / and /debug-routes are registered (debug 404)
try:
    rules = [r.rule for r in app.url_map.iter_rules()]
    has_root = "/" in rules
    logging.info("Routes registered: %s ... (/) present: %s", len(rules), has_root)
    if not has_root:
        logging.warning("Missing '/' route! Sample rules: %s", rules[:20])
except Exception as e:
    logging.warning("Could not list routes: %s", e)



# ── APScheduler — Newsletter Daily Dispatch ────────────────────────────
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    def _newsletter_daily_dispatch():
        """Read latest newsletter_queue item, send via NewsletterEngine, log result."""
        import glob, shutil, json as _json
        _project = str(Path(__file__).resolve().parent.parent)
        _queue_dir = os.path.join(_project, "data", "newsletter_queue")
        _sent_dir = os.path.join(_queue_dir, "sent")
        _log_file = os.path.join(_project, "logs", "newsletter_dispatch.log")

        os.makedirs(_sent_dir, exist_ok=True)
        os.makedirs(os.path.dirname(_log_file), exist_ok=True)

        files = sorted(glob.glob(os.path.join(_queue_dir, "*_hook.json")))
        if not files:
            _msg = f"[{datetime.now().isoformat()}] No items in newsletter queue\n"
            with open(_log_file, "a") as _lf:
                _lf.write(_msg)
            logging.info("Newsletter dispatch: no queue items")
            return

        latest = files[-1]
        try:
            with open(latest) as _f:
                hook_data = _json.load(_f)
        except Exception as _e:
            logging.error("Newsletter dispatch: failed to read %s: %s", latest, _e)
            return

        try:
            import importlib.util as _ilu_ne
            _ne_path = os.path.join(_project, 'services', 'newsletter_engine.py')
            _ne_spec = _ilu_ne.spec_from_file_location('_newsletter_engine_sched', _ne_path)
            _ne_mod = _ilu_ne.module_from_spec(_ne_spec)
            _ne_spec.loader.exec_module(_ne_mod)
            engine = _ne_mod.NewsletterEngine()
            with app.app_context():
                subscribers = engine.get_subscribers()
                if not subscribers:
                    _msg = f"[{datetime.now().isoformat()}] 0 subscribers — skipped\n"
                    with open(_log_file, "a") as _lf:
                        _lf.write(_msg)
                    return

                articles = engine.get_todays_articles(5)
                summary = hook_data.get("hook", "") or engine.generate_ai_summary(articles)
                btc_data = engine.get_btc_price()
                html = engine.generate_html(articles, summary, btc_data)
                result = engine.send_newsletter(subscribers, html=html)

                # Move to sent/
                shutil.move(latest, os.path.join(_sent_dir, os.path.basename(latest)))

                _msg = f"[{datetime.now().isoformat()}] Sent to {result.get('sent', 0)}/{len(subscribers)} — {result}\n"
                with open(_log_file, "a") as _lf:
                    _lf.write(_msg)
                logging.info("Newsletter dispatch complete: %s", result)
        except Exception as _e:
            _msg = f"[{datetime.now().isoformat()}] ERROR: {_e}\n"
            with open(_log_file, "a") as _lf:
                _lf.write(_msg)
            logging.error("Newsletter dispatch failed: %s", _e)

    from datetime import datetime as _dt_import
    # Alias so the closure can use it
    datetime = _dt_import

    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        _newsletter_daily_dispatch,
        CronTrigger(hour=12, minute=0, timezone="UTC"),  # 8:00 AM ET = 12:00 UTC
        id="newsletter_daily",
        replace_existing=True,
    )
    # Onboarding milestone emails — check daily at 14:00 UTC (10 AM ET)
    def _onboarding_milestone_check():
        try:
            import importlib.util as _ilu_ob
            _ob_path = os.path.join(str(Path(__file__).resolve().parent.parent), 'services', 'onboarding_email_sequence.py')
            _ob_spec = _ilu_ob.spec_from_file_location('_onboarding_email_seq', _ob_path)
            _ob_mod = _ilu_ob.module_from_spec(_ob_spec)
            _ob_spec.loader.exec_module(_ob_mod)
            result = _ob_mod.check_and_send_milestones()
            logging.info("Onboarding milestone check: %s", result)
        except Exception as _e:
            logging.error("Onboarding milestone check failed: %s", _e)

    _scheduler.add_job(
        _onboarding_milestone_check,
        CronTrigger(hour=14, minute=0, timezone="UTC"),  # 10:00 AM ET
        id="onboarding_milestones",
        replace_existing=True,
    )


    # ── Media Feed Sync — every 30 minutes ──────────────────────────────────
    def _media_feed_sync_job():
        """APScheduler: sync RSS + YouTube feeds every 30 min inside Flask context."""
        try:
            import importlib.util as _ilu
            _mfs_path = os.path.join(str(Path(__file__).resolve().parent), 'services', 'media_feed_service.py')
            _spec = _ilu.spec_from_file_location('_mfs_sched', _mfs_path)
            _mod = _ilu.module_from_spec(_spec)
            _spec.loader.exec_module(_mod)
            with app.app_context():
                total = _mod.sync_all_feeds(app)
                logging.info(f'[APScheduler/FeedSync] Complete — {total} new items')
        except Exception as _fe:
            logging.error(f'[APScheduler/FeedSync] Failed: {_fe}')

    _scheduler.add_job(
        _media_feed_sync_job,
        'interval',
        minutes=30,
        id='media_feed_sync',
        replace_existing=True,
    )
    logging.info('APScheduler: media_feed_sync added (every 30 min)')

    _scheduler.start()
    logging.info("APScheduler started — newsletter_daily 12:00 UTC, onboarding_milestones 14:00 UTC")
except Exception as _sched_err:
    logging.warning("APScheduler setup failed (non-fatal): %s", _sched_err)


@app.route('/video/<filename>')
def serve_video(filename):
    import os, glob
    from flask import send_from_directory, abort
    pattern = '/home/ultron/protocol_pulse/video_pipeline_v3/output/**/' + filename
    matches = glob.glob(pattern, recursive=True)
    if matches:
        d = os.path.dirname(matches[0])
        return send_from_directory(d, filename, mimetype='video/mp4', as_attachment=False)
    abort(404)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"Starting Protocol Pulse → http://127.0.0.1:{port}/ (debug routes: http://127.0.0.1:{port}/debug-routes)")
    # Disable reloader so the process that binds the port is the same one that loaded routes (avoids 404 from reloader child)
    app.run(host="0.0.0.0", port=port, debug=True, use_reloader=False)

