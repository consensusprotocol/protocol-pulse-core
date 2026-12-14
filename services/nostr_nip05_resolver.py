"""
NIP-05 resolver: "name@domain" -> 64-character hex pubkey.

NIP-05 (final): a client GETs https://<domain>/.well-known/nostr.json?name=<local-part>
and reads {"names": {"<local-part>": "<pubkey, hex, lowercase>"}}. The endpoint MUST NOT
redirect, and fetchers MUST ignore redirects, so a 3xx answer is a failed lookup here.

What an answer means: the DOMAIN lists that pubkey under that name. NIP-05 identifies, it
does not verify a person. A name on a shared provider (primal.net, nostr.com, ...) can be
anyone's. So a resolved key is not by itself proof of who holds it: check the key's own
kind-0 profile and its standing (who follows it) before attributing notes to a person.

Every lookup outcome is recorded in data/nostr_nip05_cache.json, keyed by the lowercased
identifier. Only definitive answers ("ok": listed, "absent": the domain does not list the
name) are reused, for CACHE_TTL_S; failed lookups (timeouts, 5xx, redirects) are retried.
"""
from __future__ import annotations

import json
import logging
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "nostr_nip05_cache.json"
CACHE_TTL_S = 7 * 24 * 3600
TIMEOUT_S = 10
MAX_BYTES = 1_000_000  # a nostr.json larger than this is refused, never parsed

_LOCAL_PART = re.compile(r"[a-z0-9._-]+")  # NIP-05: local-part characters a-z0-9-_.
_DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}")
_HEX_PUBKEY = re.compile(r"[0-9a-f]{64}")

DEFINITIVE = ("ok", "absent")


class _RefuseRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: returning None makes urllib raise the 3xx as an HTTPError."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None


_OPENER = urllib.request.build_opener(_RefuseRedirect)


def parse_nip05(nip05: str) -> Optional[Tuple[str, str]]:
    """Split "name@domain" into (local_part, domain), both lowercased; None if malformed."""
    if not isinstance(nip05, str) or nip05.count("@") != 1:
        return None
    local, domain = nip05.strip().lower().split("@")
    if not _LOCAL_PART.fullmatch(local) or not _DOMAIN.fullmatch(domain):
        return None
    return local, domain


def _fetch(local: str, domain: str) -> Tuple[str, Optional[str]]:
    """One lookup: ("ok", hex) | ("absent", None) | ("error:<why>", None)."""
    url = f"https://{domain}/.well-known/nostr.json?" + urllib.parse.urlencode({"name": local})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    try:
        with _OPENER.open(req, timeout=TIMEOUT_S) as resp:
            body = resp.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400:
            return f"error:redirect_{e.code}", None
        if e.code == 404:
            return "absent", None
        return f"error:http_{e.code}", None
    except Exception as e:  # DNS, TLS, timeout, connection reset
        return f"error:{type(e).__name__}", None
    if len(body) > MAX_BYTES:
        return "error:too_large", None
    try:
        doc = json.loads(body)
    except ValueError:
        return "error:not_json", None
    names = doc.get("names") if isinstance(doc, dict) else None
    if not isinstance(names, dict):
        return "error:no_names", None
    value = names.get(local)
    if value is None:
        return "absent", None
    if not isinstance(value, str) or not _HEX_PUBKEY.fullmatch(value):
        return "error:not_hex", None
    return "ok", value


def _load_cache() -> Dict[str, dict]:
    try:
        with open(CACHE_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_cache(cache: Dict[str, dict]) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=CACHE_PATH.parent, prefix=".nostr_nip05_cache.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, sort_keys=True)
            f.write("\n")
        os.replace(tmp, CACHE_PATH)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _fresh(entry: object, now: datetime) -> bool:
    if not isinstance(entry, dict) or entry.get("status") not in DEFINITIVE:
        return False
    try:
        checked = datetime.fromisoformat(str(entry.get("checked_at")))
    except ValueError:
        return False
    if checked.tzinfo is None:
        return False
    return 0 <= (now - checked).total_seconds() < CACHE_TTL_S


def resolve_nip05(nip05: str, use_cache: bool = True) -> Optional[str]:
    """Hex pubkey that the identifier's domain lists for it, or None.

    None means malformed, not listed, or the lookup failed (the reason is in the cache file).
    """
    parsed = parse_nip05(nip05)
    if parsed is None:
        logger.warning("NIP-05 identifier %r is malformed", nip05)
        return None
    local, domain = parsed
    key = f"{local}@{domain}"
    now = datetime.now(timezone.utc)
    if use_cache:
        entry = _load_cache().get(key)
        if _fresh(entry, now):
            return entry.get("pubkey")
    status, pubkey = _fetch(local, domain)
    stamp = now.isoformat(timespec="seconds")
    cache = _load_cache()
    entry = {"status": status, "pubkey": pubkey, "checked_at": stamp}
    if status not in DEFINITIVE:
        logger.warning("NIP-05 lookup of %s failed: %s", key, status)
        prev = cache.get(key)
        if isinstance(prev, dict) and prev.get("status") in DEFINITIVE:
            # keep the last definitive answer on record; it is not reused once stale
            entry = {**prev, "last_error": status, "last_error_at": stamp}
    cache[key] = entry
    try:
        _save_cache(cache)
    except OSError as e:  # the lookup's answer stands; only its record is lost
        logger.warning("NIP-05 cache not written (%s): %s", CACHE_PATH, e)
    return pubkey
