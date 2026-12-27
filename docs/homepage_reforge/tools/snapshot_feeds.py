#!/usr/bin/env python3
"""
snapshot_feeds.py — capture the read-only data the homepage prototypes display.

Why a snapshot: protocolpulse.io API responses carry no CORS headers, so a
prototype served from the localhost preview (127.0.0.1:5078) cannot read them
live. The prototypes render site content from this snapshot and label it
SNAPSHOT / STALE with its capture time. mempool.space allows CORS ("*"), so
the prototypes read network data live; this script also records one mempool
reading so the STALE demo state shows real values with their real time.

GET only. No POST, no DB, no credentials. Every image URL that the prototypes
will display is fetched once here; failures are dropped (the prototype then
shows its designed placeholder, never a broken image).

Usage:  python3 snapshot_feeds.py            # writes ../prototypes/_data/snapshot.json
"""
import datetime as dt
import json
import time
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "prototypes" / "_data" / "snapshot.json"
SITE = "https://protocolpulse.io"
MP = "https://mempool.space"
UA = "Mozilla/5.0 (homepage-reforge snapshot; read-only)"
ET = ZoneInfo("America/New_York")


def get(url, timeout=20, as_json=True):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, */*"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read()
        status = r.status
    ms = int((time.time() - t0) * 1000)
    return (json.loads(body) if as_json else body), status, ms


def probe_image(url):
    try:
        _, status, _ = get(url, timeout=20, as_json=False)
        return status == 200
    except Exception:
        return False


def pexels_small(url, w=640, h=400):
    """Pexels serves resized variants via query params; request card-sized images."""
    if "images.pexels.com" not in url:
        return url
    base = url.split("?")[0]
    return f"{base}?auto=compress&cs=tinysrgb&fit=crop&w={w}&h={h}&dpr=1"


def main():
    now = time.time()
    snap = {
        "schema": "pp-homepage-snapshot/1",
        "captured_at_unix": int(now),
        "captured_at_et": dt.datetime.fromtimestamp(now, ET).strftime("%Y-%m-%d %H:%M:%S %Z"),
        "note": ("Read-only GET snapshot for the localhost prototypes. Site content is SNAPSHOT data "
                 "(no CORS on protocolpulse.io); mempool values here feed only the STALE demo state."),
        "sources": {}, "site": {}, "mempool": {}, "dropped_images": [],
    }

    def site(path, key):
        try:
            d, st, ms = get(SITE + path)
            snap["sources"][key] = {"url": SITE + path, "status": st, "ms": ms}
            return d
        except Exception as e:
            snap["sources"][key] = {"url": SITE + path, "error": str(e)[:120]}
            return None

    arts = site("/api/articles?limit=15", "articles") or {"articles": []}
    hl = site("/api/media/highlights", "highlights") or []
    excerpt = {str(h.get("id")): h.get("excerpt", "") for h in (hl if isinstance(hl, list) else [])}
    category = {str(h.get("id")): h.get("category") for h in (hl if isinstance(hl, list) else [])}
    articles = []
    for a in arts.get("articles", []):
        cover = a.get("cover_image_url") or ""
        small = pexels_small(cover) if cover.startswith("http") else ""
        ok = bool(small) and probe_image(small)
        if cover and not ok:
            snap["dropped_images"].append(small or cover)
        articles.append({
            "id": a.get("id"), "title": a.get("title"), "slug": a.get("slug"),
            "published_at_utc": a.get("published_at") or a.get("created_at"),
            "url": f"{SITE}/articles/{a.get('slug') or a.get('id')}",
            "image": small if ok else None,
            "excerpt": excerpt.get(str(a.get("id")), ""),
            "category": category.get(str(a.get("id"))),
        })
    snap["site"]["articles"] = articles
    cnt = site("/api/articles/count", "article_count")
    snap["site"]["article_count"] = (cnt or {}).get("count")

    sig = site("/api/intelligence/signal/public", "signal")
    if sig:
        d = sig.get("data", sig)
        snap["site"]["signal"] = {
            "composite": d.get("composite"), "label": d.get("label"),
            "computed_at_utc": d.get("computed_at"),
            "components": {k: {"label": v.get("label"), "score": v.get("score"), "description": v.get("description")}
                           for k, v in (d.get("components") or {}).items()},
            "dominant_narrative": d.get("dominant_narrative"),
            "fear_greed": d.get("fear_greed"), "fear_greed_label": d.get("fear_greed_label"),
        }

    snap["site"]["pulse_check_json"] = site("/static/data/pulse_check.json", "pulse_check_json")

    vf = site("/api/media/video-feed", "video_feed") or {}
    clips = []
    for it in (vf.get("items") or [])[:8]:
        vid = it.get("video_id") or ""
        thumb = f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg" if vid else ""
        ok = bool(thumb) and probe_image(thumb)
        if thumb and not ok:
            snap["dropped_images"].append(thumb)
        clips.append({"channel": it.get("channel"), "title": it.get("title"), "url": it.get("url"),
                      "published_at_utc": it.get("published_at"), "image": thumb if ok else None,
                      "is_short": "/shorts/" in (it.get("url") or "")})
    snap["site"]["clips"] = clips
    snap["site"]["clips_updated_at_utc"] = vf.get("updated_at")

    eps = site("/api/latest-episodes", "podcast_episodes") or {}
    snap["site"]["podcast"] = [{"show": e.get("show_name"), "title": e.get("title"), "duration": e.get("duration"),
                                "published_at_utc": e.get("published_date")} for e in (eps.get("episodes") or [])[:3]]

    nodes = site("/api/proxy/bitnodes/snapshot", "bitnodes")
    if nodes:
        snap["site"]["nodes"] = {"count": nodes.get("node_count"), "timestamp_unix": nodes.get("timestamp")}

    def mp(path, key):
        try:
            d, st, ms = get(MP + path)
            snap["sources"]["mempool_" + key] = {"url": MP + path, "status": st, "ms": ms}
            return d
        except Exception as e:
            snap["sources"]["mempool_" + key] = {"url": MP + path, "error": str(e)[:120]}
            return None

    fetched = int(time.time() * 1000)
    snap["mempool"]["fetched_at_ms"] = fetched
    snap["mempool"]["prices"] = mp("/api/v1/prices", "prices")
    snap["mempool"]["price_24h"] = mp(f"/api/v1/historical-price?currency=USD&timestamp={int(now) - 86400}", "price_24h")
    blocks = mp("/api/v1/blocks", "blocks") or []
    snap["mempool"]["blocks"] = [{"height": b["height"], "timestamp": b["timestamp"], "tx_count": b["tx_count"],
                                  "size": b.get("size"),
                                  "medianFee": (b.get("extras") or {}).get("medianFee"),
                                  "pool": ((b.get("extras") or {}).get("pool") or {}).get("name")} for b in blocks[:10]]
    snap["mempool"]["fees"] = mp("/api/v1/fees/recommended", "fees")
    snap["mempool"]["difficulty"] = mp("/api/v1/difficulty-adjustment", "difficulty")
    mpool = mp("/api/mempool", "mempool") or {}
    snap["mempool"]["mempool"] = {"count": mpool.get("count"), "vsize": mpool.get("vsize")}
    snap["mempool"]["hashrate_1m"] = mp("/api/v1/mining/hashrate/1m", "hashrate_1m")
    snap["mempool"]["lightning"] = mp("/api/v1/lightning/statistics/latest", "lightning")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(snap, indent=1))
    errs = {k: v for k, v in snap["sources"].items() if "error" in v}
    print(f"snapshot -> {OUT} ({OUT.stat().st_size:,} B) at {snap['captured_at_et']}")
    print(f"articles={len(articles)} with_image={sum(1 for a in articles if a['image'])} clips={len(clips)} "
          f"dropped_images={len(snap['dropped_images'])} source_errors={len(errs)}")
    for k, v in errs.items():
        print("  ERROR", k, v)


if __name__ == "__main__":
    main()
