"""Amazon Associates link policy: one place for the tracking ID and every Amazon URL we tag.

Founder-supplied tracking ID (mailbox 0022, 2026-12-17): protocolpul02-20. The Associates
application is pending qualified sales and final acceptance, so nothing here claims approval,
uses Creators/PA API, or reads any Amazon data. A tracking ID is a public link parameter, not
a credential.

Rules
  * Only intended, eligible links are tagged: Amazon.com product pages (/dp/<ASIN>) whose ASIN is a
    verified edition in data/books/registry.json (ASIN + ISBN-13 + format). Any other Amazon URL,
    including search pages and unknown editions, becomes a plain untagged link (web-rc2).
  * The ID is validated; an invalid or disabled configuration yields plain, untagged links
    (fail closed to an ordinary link, never to a guessed tag).
  * retag() replaces a stale tag on an Amazon.com URL and preserves every other query
    parameter and the path; non-Amazon URLs are returned unchanged.
  * PP_AFFILIATE_ENABLED=0 turns every tag off (kill switch, no code change needed).
Stdlib only.
"""
import json
import os
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FOUNDER_TAG = 'protocolpul02-20'
STALE_TAGS = frozenset({'protocolpulse-20'})  # old account, not recognised by Amazon (0004)
_TAG_RE = re.compile(r'^[a-z0-9][a-z0-9-]{1,62}-2[0-2]$')
_ASIN_RE = re.compile(r'^(?:[0-9]{9}[0-9X]|B0[0-9A-Z]{8})$')
_AMAZON_HOSTS = frozenset({'amazon.com', 'www.amazon.com', 'smile.amazon.com'})

REGISTRY_PATH = Path(__file__).resolve().parent.parent / 'data' / 'books' / 'registry.json'
_DP_RE = re.compile(r'^/(?:[^/]+/)?dp/([0-9A-Z]{10})/?$')

DISCLOSURE = 'As an Amazon Associate, Protocol Pulse earns from qualifying purchases.'


def enabled():
    # Referral hold (GPT 2 web review): plain links unless the founder opts in with PP_AFFILIATE_ENABLED=1.
    return os.environ.get('PP_AFFILIATE_ENABLED', '0').strip() == '1'


def associate_tag():
    """The active tracking ID, or '' (plain links) when disabled or misconfigured."""
    if not enabled():
        return ''
    tag = os.environ.get('AMAZON_ASSOCIATE_TAG', FOUNDER_TAG).strip()
    return tag if _TAG_RE.match(tag) and tag not in STALE_TAGS else ''


def valid_asin(asin):
    return isinstance(asin, str) and bool(_ASIN_RE.match(asin))


@lru_cache(maxsize=4)
def _eligible(path, mtime):
    doc = json.loads(Path(path).read_text())
    books = doc['books'] if isinstance(doc, dict) else doc
    return frozenset(b['amazon_id'] for b in books if valid_asin(b.get('amazon_id')))


def eligible_asins():
    """Verified registry editions: the only ASINs that may carry the tracking ID."""
    try:
        return _eligible(str(REGISTRY_PATH), REGISTRY_PATH.stat().st_mtime_ns)
    except (OSError, ValueError, KeyError, TypeError):
        return frozenset()  # unreadable registry: nothing is tagged


def product_url(asin, tag=None):
    """https://www.amazon.com/dp/<ASIN>, tagged only for a verified registry edition.

    Refuses an identifier that is not an ASIN/ISBN-10. An explicit tag ('' = plain) is honoured only
    for eligible editions as well."""
    if not valid_asin(asin):
        raise ValueError(f'not an Amazon ASIN/ISBN-10: {asin!r}')
    tag = associate_tag() if tag is None else tag
    if asin not in eligible_asins():
        tag = ''
    url = f'https://www.amazon.com/dp/{asin}'
    return f'{url}?tag={tag}' if tag else url


def is_amazon_us(url):
    try:
        return urlsplit(url).hostname in _AMAZON_HOSTS
    except (TypeError, ValueError):
        return False


def retag(url, tag=None):
    """Amazon.com URL: eligible /dp/ edition -> current tag; any other Amazon URL -> no tag. Non-Amazon unchanged."""
    if not is_amazon_us(url):
        return url
    tag = associate_tag() if tag is None else tag
    parts = urlsplit(url)
    m = _DP_RE.match(parts.path or '')
    if not (m and m.group(1) in eligible_asins()):
        tag = ''  # search pages, unknown editions: plain link
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != 'tag']
    if tag:
        query.append(('tag', tag))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def untag(url):
    """Amazon.com URL with any tag removed (for links whose eligibility is unresolved)."""
    return retag(url, tag='')
