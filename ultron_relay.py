#!/usr/bin/env python3
"""Ultron Relay Server — Full autopilot endpoint for remote command execution.
Runs on port 8201, exposed via Cloudflare tunnel at relay.protocolpulse.io
"""

import os
import sys
import json
import base64
import subprocess
import time
import hashlib
import hmac
import ipaddress
import logging
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from flask import Flask, request, jsonify, send_file, g

app = Flask(__name__)

BASE_DIR = "/home/ultron/protocol_pulse"
ENV_FILE = os.path.join(BASE_DIR, ".env")
ACCESS_LOG = os.path.join(BASE_DIR, "logs", "relay_access.log")
RATE_DB = os.path.join(BASE_DIR, "logs", "relay_ratelimit.sqlite3")
FAIL_LIMIT = 10        # failed auths from one client IP ...
FAIL_WINDOW = 60       # ... within this many seconds ...
BLOCK_SECONDS = 600    # ... get that IP a 429 on every authed route for this long
AUTH_ENDPOINTS = {"exec_cmd", "push_file", "pull_file"}

# Nothing at import time may raise: gunicorn halts the master when a worker fails to boot, and systemd
# (KillMode=control-group) then also kills every process that was started through /exec.
try:
    from dotenv import dotenv_values
except ImportError:
    dotenv_values = None

try:
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
except Exception:
    ET = timezone.utc


# ─── Tokens ─────────────────────────────────────────────────────────────────
# RELAY_TOKEN, and RELAY_TOKEN_OLD while time.time() < RELAY_TOKEN_OLD_EXPIRES (unix epoch). Read from the .env
# FILE when a worker boots, so a gunicorn HUP picks up a rotation (the master's systemd environment dates from
# its start); the process environment is the fallback. Never log or print a token.
def _load_tokens():
    values = {}
    if dotenv_values is not None:
        try:
            values = dotenv_values(ENV_FILE)
        except Exception as e:
            print(f"[RELAY] cannot read {ENV_FILE}: {type(e).__name__}", file=sys.stderr)

    def get(name):
        return (values.get(name) or os.environ.get(name) or "").strip()

    try:
        old_expires = float(get("RELAY_TOKEN_OLD_EXPIRES") or 0)
    except ValueError:
        old_expires = 0.0
    return get("RELAY_TOKEN"), get("RELAY_TOKEN_OLD"), old_expires


RELAY_TOKEN, RELAY_TOKEN_OLD, RELAY_TOKEN_OLD_EXPIRES = _load_tokens()


def _b(text):
    # surrogatepass: JSON may carry a lone surrogate ("\ud800"); plain utf-8 encoding would raise -> HTTP 500,
    # and the failure would never be counted by the rate limit.
    return text.encode("utf-8", "surrogatepass")


def _token_match(given):
    """'new' or 'old' when `given` equals a live token (constant-time compare), else None."""
    if not isinstance(given, str) or not given:
        return None
    if RELAY_TOKEN and hmac.compare_digest(_b(given), _b(RELAY_TOKEN)):
        return "new"
    if (RELAY_TOKEN_OLD and time.time() < RELAY_TOKEN_OLD_EXPIRES
            and hmac.compare_digest(_b(given), _b(RELAY_TOKEN_OLD))):
        return "old"
    return None


def check_auth():
    """Validate token from JSON body. Notes the result for the access log; a failure counts toward the rate limit."""
    data = request.get_json(silent=True)
    match = _token_match(data.get("token") if isinstance(data, dict) else None)
    g.auth = {"new": "OK", "old": "OK_OLD"}.get(match, "FAIL")
    if match is None:
        _record_failure(client_ip())
    return match is not None


# ─── Client IP ──────────────────────────────────────────────────────────────
def _clean(text, limit):
    """Printable ASCII only (no spaces, so it stays one log field), at most `limit` characters."""
    return re.sub(r"[^\x21-\x7e]", "?", str(text))[:limit]


def client_ip():
    """The client address used for the rate limit and the access log.

    cloudflared (relay.protocolpulse.io -> http://localhost:8201) runs on this host, so proxy headers are trusted
    only on loopback connections: CF-Connecting-IP (set by Cloudflare's edge), else the LAST X-Forwarded-For hop.
    The first X-Forwarded-For hop is whatever the client sent, so trusting it would let a caller pick its own
    rate-limit key. Any other connection is keyed by its socket address."""
    remote = request.remote_addr or ""
    try:
        from_proxy = ipaddress.ip_address(remote).is_loopback
    except ValueError:
        from_proxy = False
    if from_proxy:
        forwarded = request.headers.get("CF-Connecting-IP", "").strip()
        if not forwarded:
            forwarded = request.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
        if forwarded:
            return _clean(forwarded, 64)
    return _clean(remote, 64) or "-"


# ─── Rate limit (shared by all gunicorn workers) ────────────────────────────
def _rate_db():
    db = sqlite3.connect(RATE_DB, timeout=5, isolation_level=None)
    db.execute("CREATE TABLE IF NOT EXISTS fails (ip TEXT NOT NULL, ts REAL NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS blocks (ip TEXT PRIMARY KEY, until REAL NOT NULL)")
    return db


def _blocked_for(ip):
    """Seconds left on ip's block, 0 if none. On a store error this fails open (the token check still applies)."""
    try:
        with closing(_rate_db()) as db:
            row = db.execute("SELECT until FROM blocks WHERE ip = ?", (ip,)).fetchone()
    except sqlite3.Error as e:
        print(f"[RELAY] rate-limit store error: {e}", file=sys.stderr)
        return 0
    left = row[0] - time.time() if row else 0
    return int(left) + 1 if left > 0 else 0


def _record_failure(ip):
    """Count one failed auth; the FAIL_LIMIT-th within FAIL_WINDOW seconds blocks ip for BLOCK_SECONDS."""
    now = time.time()
    try:
        with closing(_rate_db()) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM fails WHERE ts < ?", (now - FAIL_WINDOW,))
            db.execute("DELETE FROM blocks WHERE until < ?", (now,))
            db.execute("INSERT INTO fails (ip, ts) VALUES (?, ?)", (ip, now))
            (n,) = db.execute("SELECT COUNT(*) FROM fails WHERE ip = ?", (ip,)).fetchone()
            if n >= FAIL_LIMIT:
                db.execute("INSERT OR REPLACE INTO blocks (ip, until) VALUES (?, ?)", (ip, now + BLOCK_SECONDS))
                db.execute("DELETE FROM fails WHERE ip = ?", (ip,))
            db.execute("COMMIT")
    except sqlite3.Error as e:
        print(f"[RELAY] rate-limit store error: {e}", file=sys.stderr)


@app.before_request
def _rate_limit_gate():
    g.auth = "-"
    if request.endpoint in AUTH_ENDPOINTS:
        left = _blocked_for(client_ip())
        if left:
            g.auth = "BLOCKED"
            resp = jsonify({"error": "too many failed auth attempts, retry later"})
            resp.status_code = 429
            resp.headers["Retry-After"] = str(left)
            return resp
    return None


# ─── Access log: one line per request, never a token ───────────────────────
ACCESS = logging.getLogger("ultron_relay.access")
ACCESS.setLevel(logging.INFO)
ACCESS.propagate = False
if not ACCESS.handlers:
    try:
        os.makedirs(os.path.dirname(ACCESS_LOG), exist_ok=True)
        _handler = RotatingFileHandler(ACCESS_LOG, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8")
        _handler.setFormatter(logging.Formatter("%(message)s"))
        ACCESS.addHandler(_handler)
    except OSError as e:
        print(f"[RELAY] access log unavailable: {e}", file=sys.stderr)


def _cmd_for_log(cmd):
    """The first 120 characters of cmd, newlines collapsed, any relay token masked first."""
    text = re.sub(r"\s*[\r\n]+\s*", " ", str(cmd))
    for tok in (RELAY_TOKEN, RELAY_TOKEN_OLD):
        if tok:
            text = text.replace(tok, "<token>")
    return text[:120]


@app.after_request
def _access_log(resp):
    try:
        line = (f"{datetime.now(ET).isoformat(timespec='seconds')} ip={client_ip()} "
                f"route={_clean(request.path, 80)} auth={getattr(g, 'auth', '-')} status={resp.status_code}")
        if request.endpoint == "exec_cmd":
            data = request.get_json(silent=True)
            line += " cmd=" + json.dumps(_cmd_for_log(data.get("cmd", "") if isinstance(data, dict) else ""))
        ACCESS.info(line)
    except Exception as e:  # logging must never change a response
        print(f"[RELAY] access log error: {type(e).__name__}", file=sys.stderr)
    return resp

# ─── /health ────────────────────────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "service": "ultron-relay",
        "host": "ultron",
        "port": 8201,
        "token_set": bool(RELAY_TOKEN),
        "endpoints": ["/health", "/exec", "/push", "/pull"]
    })

# ─── /exec — Run shell commands ─────────────────────────────────────────────
@app.route("/exec", methods=["POST"])
def exec_cmd():
    if not check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    cmd = data.get("cmd", "")
    timeout = min(data.get("timeout", 120), 600)  # Max 10 min
    cwd = data.get("cwd", "/home/ultron/protocol_pulse")

    if not cmd:
        return jsonify({"error": "no cmd provided"}), 400

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=cwd
        )
        return jsonify({
            "returncode": result.returncode,
            "stdout": result.stdout[-50000:],  # Cap output at 50KB
            "stderr": result.stderr[-10000:]
        })
    except subprocess.TimeoutExpired:
        return jsonify({"error": f"timeout after {timeout}s"}), 504
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─── /push — Write files to Ultron ──────────────────────────────────────────
@app.route("/push", methods=["POST"])
def push_file():
    if not check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    path = data.get("path", "")
    content_b64 = data.get("content_b64", "")

    if not path or not content_b64:
        return jsonify({"error": "path and content_b64 required"}), 400

    # Security: only allow writes under /home/ultron
    if not os.path.abspath(path).startswith("/home/ultron"):
        return jsonify({"error": "path must be under /home/ultron"}), 403

    try:
        content = base64.b64decode(content_b64)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)
        return jsonify({
            "ok": True,
            "path": path,
            "bytes": len(content)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─── /pull — Read files from Ultron ─────────────────────────────────────────
@app.route("/pull", methods=["POST"])
def pull_file():
    if not check_auth():
        return jsonify({"error": "unauthorized"}), 401

    data = request.get_json(silent=True) or {}
    path = data.get("path", "")

    if not path:
        return jsonify({"error": "path required"}), 400

    if not os.path.abspath(path).startswith("/home/ultron"):
        return jsonify({"error": "path must be under /home/ultron"}), 403

    if not os.path.exists(path):
        return jsonify({"error": f"not found: {path}"}), 404

    try:
        with open(path, "rb") as f:
            content = f.read()
        return jsonify({
            "ok": True,
            "path": path,
            "bytes": len(content),
            "content_b64": base64.b64encode(content).decode()
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ─── Main ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"[RELAY] Starting Ultron relay on port 8201...")
    print(f"[RELAY] Token set: {bool(RELAY_TOKEN)}")
    print(f"[RELAY] Endpoints: /health, /exec, /push, /pull")
    app.run(host="0.0.0.0", port=8201, debug=False)
