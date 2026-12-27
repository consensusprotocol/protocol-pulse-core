"""Which articles may be shown where, and what may be said about their checking. No AI: fixed word lists.

Eligible (docs/homepage_reforge 08 section 6.5): E1 the article is public and cites a working https source, E2 it is
about Bitcoin, E3 it is not on the editorial block-list, E4 an extraordinary claim names its source in the summary.
Prominent (lead, latest band): verified, or no consequential claim in the headline or summary.
Verified: a record whose every claim has the claim, the source, who checked it, when, and the result. A source URL alone
is attribution, not verification, so without such a record the page says "Not yet source-checked".

Both files are optional and editorial, never written by the site:
  data/editorial/blocklist.json       {"ids": [123, ...]}
  data/editorial/verification.json    {"123": {"claims": [{claim, source, checked_by, checked_at, result}, ...], "updated": {at, note}}}
"""
import json
import re
from functools import lru_cache

from . import ROOT

RELEVANT = re.compile(r"\b(bitcoin|btc|satoshi|sats?|lightning network|miners?|mining|hashrate|halving|mempool|taproot|ordinals|"
                      r"saylor|microstrategy|self-custody|cold storage|on-chain|block reward)\b", re.I)
EXTRAORDINARY = re.compile(r"\b(hack(ed)?|exploit(ed)?|stolen|theft\w*|scam\w*|insolven\w*|bankrupt\w*|arrest\w*|indict\w*|fraud\w*|ponzi|"
                           r"manipulat\w*|seiz\w*|collaps\w*|banned?)\b", re.I)
ATTRIBUTION = re.compile(r"\b(according to|said|says|reported|reports|announced|released|disclosed|postmortem|filed|filing|statement|"
                         r"confirmed|per|court|regulator|police|sec|doj)\b", re.I)
CONSEQUENTIAL = re.compile(r"\b(theft|thefts|thieves|stolen|steal|steals|stealing|hack|hacks|hacked|hacker|hackers|heist|heists|exploit|"
                           r"exploits|exploited|breach|breaches|breached|drain|drained|fraud\w*|scam|scams|scammed|launder\w*|seiz\w*|"
                           r"arrest\w*|charged|indict\w*|lawsuit\w*|sue|sues|sued|bankrupt\w*|insolven\w*|collaps\w*|vulnerab\w*|"
                           r"backdoor\w*|ransom\w*|sanction\w*|crackdown\w*|weak seeds?)\b", re.I)
_CLAIM = ('claim', 'source', 'checked_by', 'checked_at', 'result')


@lru_cache(maxsize=8)
def _read(path, mtime):
    try:
        d = json.loads(path.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _file(name):
    p = ROOT / 'data' / 'editorial' / name
    try:
        return _read(p, p.stat().st_mtime_ns)
    except OSError:
        return {}


def record(article_id):
    """The article's verification record when it is complete, else None (which must read as unverified)."""
    r = _file('verification.json').get(str(article_id))
    claims = r.get('claims') if isinstance(r, dict) else None
    if not isinstance(claims, list) or not claims:
        return None
    if not all(isinstance(c, dict) and all(isinstance(c.get(k), str) and c[k].strip() for k in _CLAIM) for c in claims):
        return None
    return r


def screen(a):
    """{'e1'..'e4', 'eligible', 'prominent'} for an article shown as {title, excerpt, source_url, id}."""
    text = f"{a['title']} {a['excerpt']}"
    r = {'e1': (a.get('source_url') or '').startswith('https://'),
         'e2': bool(RELEVANT.search(text)),
         'e3': str(a['id']) not in {str(x) for x in _file('blocklist.json').get('ids', [])},
         'e4': not EXTRAORDINARY.search(text) or bool(ATTRIBUTION.search(a['excerpt']))}
    r['eligible'] = all(r.values())
    r['prominent'] = r['eligible'] and (a.get('record') is not None or not CONSEQUENTIAL.search(text))
    return r
