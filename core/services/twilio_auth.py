"""rc3: Twilio webhook sender validation (fail closed).

Twilio signs each webhook with HMAC-SHA1 over the exact public URL it called
plus the POST parameters (X-Twilio-Signature). Behind the Cloudflare tunnel the
app sees http://127.0.0.1:5000/..., so the public URL is rebuilt from
PP_PUBLIC_BASE_URL (default https://protocolpulse.io) or from an allow-listed
Host header (PP_TWILIO_HOSTS). Missing TWILIO_AUTH_TOKEN rejects every callback.
"""
import logging
import os
from functools import wraps

from flask import Response, request

_DEFAULT_HOSTS = "protocolpulse.io,www.protocolpulse.io,api.protocolpulse.io"


def _candidate_urls(req):
    path = req.full_path[:-1] if req.full_path.endswith("?") else req.full_path
    base = os.environ.get("PP_PUBLIC_BASE_URL", "https://protocolpulse.io").strip().rstrip("/")
    urls = [base + path]
    hosts = {h.strip().lower() for h in os.environ.get("PP_TWILIO_HOSTS", _DEFAULT_HOSTS).split(",") if h.strip()}
    host = (req.host or "").split(":")[0].lower()
    if host in hosts:
        urls.append("https://" + host + path)
    return list(dict.fromkeys(urls))


def twilio_request_valid(req=None):
    req = req or request
    token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    if not token:
        logging.error("TWILIO_AUTH_TOKEN not configured; rejecting Twilio callback %s", req.path)
        return False
    signature = req.headers.get("X-Twilio-Signature", "")
    if not signature:
        return False
    try:
        from twilio.request_validator import RequestValidator
    except Exception:
        logging.error("twilio library unavailable; rejecting Twilio callback")
        return False
    validator = RequestValidator(token)
    params = req.form.to_dict() if req.method == "POST" else {}
    for url in _candidate_urls(req):
        try:
            if validator.validate(url, params, signature):
                return True
        except Exception:
            continue
    logging.warning("Rejected unsigned or mis-signed Twilio callback: %s", req.path)
    return False


def twilio_signed(f):
    """Decorator: 403 (empty TwiML) unless the request carries a valid Twilio signature."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not twilio_request_valid():
            return Response('<?xml version="1.0" encoding="UTF-8"?><Response/>', status=403,
                            mimetype="text/xml")
        return f(*args, **kwargs)
    return wrapper
