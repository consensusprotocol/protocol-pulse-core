#!/usr/bin/env python3
"""
eligibility_screen.py — record the minimum editorial eligibility checks (08 §6.5, owner amendment A2) for the
articles in the prototype snapshot, so prototype D shows only items with a stored passing result.

  E1 working link    GET the article URL the homepage links to (read-only, redirects followed): HTTP 200.
                     The cited source link needs `source_url` in the feed: checked at integration, not here.
  E2 relevance       headline + excerpt match the Bitcoin relevance terms below.
  E3 not unsafe      no disputed/withdrawn verification record (none exist) and not on the editorial block-list
                     (prototypes/_data/editorial_blocklist.json; empty unless editorial adds ids).
  E4 claim screen    headline + excerpt contain no extraordinary-claim term unless the excerpt names its source.

No paid inference: keyword screens only. GET only, no POST. Writes prototypes/_data/eligibility.json.
Usage:  python3 eligibility_screen.py
"""
import datetime as dt
import json
import re
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent / "prototypes" / "_data"
ET = ZoneInfo("America/New_York")
UA = "Mozilla/5.0 (homepage-reforge eligibility screen; read-only)"
RELEVANT = re.compile(r"\b(bitcoin|btc|satoshi|sats?|lightning network|miners?|mining|hashrate|halving|mempool|taproot|ordinals|"
                      r"saylor|microstrategy|self-custody|cold storage|on-chain|block reward)\b", re.I)
EXTRAORDINARY = re.compile(r"\b(hack(ed)?|exploit(ed)?|stolen|theft\w*|scam\w*|insolven\w*|bankrupt\w*|arrest\w*|indict\w*|fraud\w*|ponzi|manipulat\w*|seiz\w*|collaps\w*|banned?)\b", re.I)
ATTRIBUTION = re.compile(r"\b(according to|said|says|reported|reports|announced|released|disclosed|postmortem|filed|filing|statement|confirmed|per|court|regulator|police|sec|doj)\b", re.I)


def status(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:  # network error: no pass
        return f"error: {str(e)[:60]}"


def main():
    snap = json.loads((ROOT / "snapshot.json").read_text())
    blp = ROOT / "editorial_blocklist.json"
    block = set(str(x) for x in json.loads(blp.read_text()).get("ids", [])) if blp.exists() else set()
    items = {}
    for a in snap["site"]["articles"]:
        text = f"{a.get('title') or ''} {a.get('excerpt') or ''}"
        st = status(a["url"])
        rel = RELEVANT.findall(text)
        ext = sorted({m[0] if isinstance(m, tuple) else m for m in EXTRAORDINARY.findall(text)})
        attributed = bool(ATTRIBUTION.search(a.get("excerpt") or ""))
        r = {
            "e1": {"ok": st == 200, "why": f"HTTP {st}"},
            "e2": {"ok": bool(rel), "why": ("matched: " + ", ".join(sorted({x if isinstance(x, str) else x[0] for x in rel})[:4])) if rel else "no Bitcoin term in headline or excerpt"},
            "e3": {"ok": str(a["id"]) not in block, "why": "on block-list" if str(a["id"]) in block else "no dispute record; not blocked"},
            "e4": {"ok": (not ext) or attributed, "why": ("terms: " + ", ".join(ext) + ("; attributed in excerpt" if attributed else "; NOT attributed")) if ext else "no extraordinary-claim term"},
        }
        r["eligible"] = all(r[k]["ok"] for k in ("e1", "e2", "e3", "e4"))
        items[str(a["id"])] = r
    out = {"schema": "pp-homepage-eligibility/1", "generated_at_et": dt.datetime.now(ET).strftime("%Y-%m-%d %H:%M:%S %Z"),
           "snapshot_captured_at_et": snap["captured_at_et"], "rules": __doc__.split("Usage:")[0].strip(), "items": items}
    (ROOT / "eligibility.json").write_text(json.dumps(out, indent=1))
    ok = sum(1 for v in items.values() if v["eligible"])
    print(f"eligibility: {ok} of {len(items)} snapshot articles eligible -> {ROOT / 'eligibility.json'}")
    for k, v in items.items():
        if not v["eligible"]:
            print("  excluded", k, {c: v[c]["why"] for c in ("e1", "e2", "e3", "e4") if not v[c]["ok"]})


if __name__ == "__main__":
    main()
