"""PP-WEB-ELIGIBILITY-20261218 (web-rc7): published-only article eligibility.

Real HTTP requests through the Flask test client against the throwaway staging SQLite DB inside the
network-isolated box, with Articles v2 BOTH ON and OFF. Scenarios: empty, draft-only, withdrawn
(published once, then unpublished), unknown (published IS NULL), mixed and published-only.

For every public article surface (list, "published stories" count, ticker, category list and counts,
detail by slug and by id, id->slug redirect, category page, site search, JSON search, the v2 JSON
API list and detail, latest-articles API, sitemap, homepage, article share image) the tests assert:
  * nonpublic content never appears in counts, bodies, links, metadata, headers or redirects;
  * eligible (published) articles remain available;
  * no external action happens: no socket connection, no Pexels image lookup, no AI call, and the
    articles table is byte-for-byte unchanged by read-only requests (no image persisted).

The articles table is snapshotted before the module and restored after it.
"""
import re
import socket
import threading
import uuid
from datetime import datetime, timedelta

import pytest
from sqlalchemy import text

assert sorted(n for _, n in socket.if_nameindex()) == ["lo"], "must run in the network-isolated box"

import test_phase0 as h  # noqa: E402  (installs tripwires and stubs first)
from test_phase0 import app, db, models, HTTPS, _ip, Tripwire  # noqa: E402,F401
from test_phase0 import _tripwire_generation_and_ai, _restore_process_state  # noqa: E402,F401  (autouse here too)

BASE_ID = 910000
HEX = uuid.uuid4().hex[:8]
NONPUBLIC = ("draft", "withdrawn", "unknown")
SCENARIOS = {
    "empty": [],
    "draft_only": ["draft"],
    "withdrawn": ["withdrawn"],
    "unknown": ["unknown"],
    "mixed": ["pub1", "draft", "withdrawn", "unknown"],
    "published_only": ["pub1", "pub2"],
}
IDX = {"pub1": 1, "pub2": 2, "draft": 3, "withdrawn": 4, "unknown": 5}


def tok(kind):
    """Public identifier marker: in slug, category and tags (what a URL or a search query names)."""
    return f"zq{kind}{HEX}"


def secret(kind):
    """Content marker: only in title, summary and body (never in anything a request names)."""
    return f"zs{kind}{HEX}"


def _rec(kind):
    t, now = tok(kind), datetime(2026, 12, 18, 12, 0, 0)
    c = secret(kind)
    return dict(id=BASE_ID + IDX[kind], title=f"Eligibility {c} headline", slug=f"{t}-story",
                summary=f"{c} summary text for the card", content=f"<p>{c} body paragraph.</p>",
                category=f"Cat{t}", tags=t, author="Elig Test", source_url="https://example.org/" + t,
                created_at=now - timedelta(minutes=IDX[kind]),
                published_at=None if kind == "draft" else now - timedelta(hours=1),
                published={"draft": False, "withdrawn": False, "unknown": None}.get(kind, True))


# ── table snapshot / restore ─────────────────────────────────────────────────
@pytest.fixture(scope="module", autouse=True)
def _articles_snapshot():
    with app.app_context():
        db.session.execute(text("DROP TABLE IF EXISTS _elig_backup"))
        db.session.execute(text("CREATE TABLE _elig_backup AS SELECT * FROM articles"))
        db.session.execute(text("CREATE VIRTUAL TABLE IF NOT EXISTS articles_fts USING fts5("
                                "title, summary, category, tags, tokenize='porter unicode61')"))
        db.session.commit()
    yield
    with app.app_context():
        db.session.execute(text("DELETE FROM articles"))
        db.session.execute(text("INSERT INTO articles SELECT * FROM _elig_backup"))
        db.session.execute(text("DROP TABLE _elig_backup"))
        db.session.execute(text("DELETE FROM articles_fts WHERE rowid >= :a AND rowid < :b"),
                           {"a": BASE_ID, "b": BASE_ID + 100})
        db.session.commit()


def _load(kinds):
    with app.app_context():
        db.session.execute(text("DELETE FROM articles"))
        db.session.execute(text("DELETE FROM articles_fts WHERE rowid >= :a AND rowid < :b"),
                           {"a": BASE_ID, "b": BASE_ID + 100})
        for k in kinds:
            r = _rec(k)
            a = models.Article(**{x: v for x, v in r.items() if x != "published"}, published=bool(r["published"]))
            db.session.add(a)
            db.session.flush()
            if r["published"] is None:
                db.session.execute(text("UPDATE articles SET published = NULL WHERE id = :i"), {"i": r["id"]})
            # the search index may hold stale rows (e.g. withdrawn after indexing): index everything
            db.session.execute(text("INSERT INTO articles_fts(rowid, title, summary, category, tags) "
                                    "VALUES (:i, :t, :s, :c, :g)"),
                               {"i": r["id"], "t": r["title"], "s": r["summary"], "c": r["category"], "g": r["tags"]})
        db.session.commit()
        got = {row[0]: row[1] for row in db.session.execute(text(
            "SELECT id, published FROM articles WHERE id >= :a"), {"a": BASE_ID})}
        assert got == {_rec(k)["id"]: (None if _rec(k)["published"] is None else int(_rec(k)["published"]))
                       for k in kinds}
    h.app_module.cache.clear()


def _fingerprint():
    with app.app_context():
        return [tuple(r) for r in db.session.execute(text("SELECT * FROM articles ORDER BY id"))]


# ── external-action guards ───────────────────────────────────────────────────
@pytest.fixture
def guards(monkeypatch):
    log = {"connect": [], "pexels": [], "ai": []}

    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex

    def _mine():  # request handling runs on the test thread; background daemons are not request side effects
        return threading.current_thread() is threading.main_thread()

    def _connect(self, addr, *a, **k):
        if not _mine():
            return real_connect(self, addr, *a, **k)
        log["connect"].append(addr)
        raise OSError("network disabled by eligibility test")

    def _connect_ex(self, addr):
        if not _mine():
            return real_connect_ex(self, addr)
        log["connect"].append(addr)
        return 111

    monkeypatch.setattr(socket.socket, "connect", _connect)
    monkeypatch.setattr(socket.socket, "connect_ex", _connect_ex)
    import services.pexels_image as px
    monkeypatch.setenv("PEXELS_API_KEY", "dummy-not-a-key")
    monkeypatch.setattr(px, "get_pexels_image",
                        lambda *a, **k: log["pexels"].append(a) or ("https://images.pexels.com/photos/1/x.jpg", None))
    import services.sentiment_analyzer as sa
    monkeypatch.setattr(sa, "classify_article", lambda *a, **k: log["ai"].append(a))
    # market widgets on the legacy list page are not article data; keep them offline and deterministic
    import routes_pages as rp
    monkeypatch.setattr(rp.price_service, "get_prices", lambda *a, **k: {}, raising=False)
    monkeypatch.setattr(rp, "fetch_mempool_data", lambda *a, **k: {}, raising=False)
    monkeypatch.setattr(rp.NodeService, "get_network_stats", staticmethod(lambda *a, **k: None), raising=False)
    return log


def _flag(monkeypatch, on):
    monkeypatch.delenv("PP_READING_PREVIEW", raising=False)
    if on:
        monkeypatch.setenv("PP_FEATURE_ARTICLES_V2", "1")
    else:
        monkeypatch.delenv("PP_FEATURE_ARTICLES_V2", raising=False)
    import features
    assert features.on("articles_v2") is on


def _get(path):
    c = app.test_client()
    c.environ_base["REMOTE_ADDR"] = "127.0.0.1"
    c.environ_base["HTTP_CF_CONNECTING_IP"] = _ip()
    return c.get(path, base_url=HTTPS)


def _scan(path, resp, hidden):
    # a page may echo what the request itself named (404 path, search box, category heading);
    # every other appearance of a nonpublic marker is a leak
    leaks = [m for k in hidden for m in (secret(k), tok(k)) if m not in path.lower()]
    blob = (resp.get_data(as_text=True) if not resp.mimetype.startswith("image/") else "") + "\n" + \
           "\n".join(f"{k}: {v}" for k, v in resp.headers.items())
    low = blob.lower()
    found = [t for t in leaks if t in low]
    return [f"{path} [{resp.status_code}] leaks nonpublic {found}"] if found else []


@pytest.mark.parametrize("flag", ["on", "off"])
@pytest.mark.parametrize("scenario", list(SCENARIOS))
def test_published_only_eligibility(scenario, flag, monkeypatch, guards):
    _flag(monkeypatch, flag == "on")
    kinds = SCENARIOS[scenario]
    _load(kinds)
    pubs = [k for k in kinds if k not in NONPUBLIC]
    hidden = [k for k in kinds if k in NONPUBLIC]
    before = _fingerprint()
    problems = []  # every violation is collected, so one run lists all leak sites

    def check(cond, msg):
        if not cond:
            problems.append(msg)

    def get(path, expect=None, market_data=False):
        n0 = len(guards["connect"])
        r = _get(path)
        problems.extend(_scan(path, r, hidden))
        if expect is not None:
            check(r.status_code == expect, f"{path}: status {r.status_code} != {expect}"
                  + (f" Location={r.headers.get('Location')}" if r.status_code in (301, 302) else ""))
        # market_data: the share image reads the public BTC price and fee (pre-existing, unchanged, sends no article data)
        check(market_data or len(guards["connect"]) == n0, f"{path} attempted a network connection {guards['connect'][n0:]}")
        return r

    def js(r):
        return r.get_json(silent=True) if r.status_code == 200 else None

    # list + "published stories" count + ticker + category list/counts
    body = get("/articles", 200).get_data(as_text=True)
    if flag == "on":
        m = re.search(r"(\d+) published stories", body)
        check(m and int(m.group(1)) == len(pubs), f"/articles count {m and m.group(0)!r} != {len(pubs)} published")
        if not pubs:
            check("No published stories yet." in body, "/articles empty state missing")
    for k in pubs:
        check(secret(k) in body.lower(), f"published {k} missing from /articles")
    get("/articles?page=2", 200)

    # v2 JSON API: list total and items
    j = js(get("/api/v2/articles", 200)) or {}
    check(j.get("total") == len(pubs), f"/api/v2/articles total {j.get('total')} != {len(pubs)}")
    check(sorted(a["id"] for a in j.get("articles", [])) == sorted(_rec(k)["id"] for k in pubs),
          "/api/v2/articles items are not exactly the published records")
    for ck in kinds:
        j = js(get(f"/api/v2/articles?category=Cat{tok(ck)}", 200)) or {}
        check(j.get("total") == (0 if ck in NONPUBLIC else 1), f"/api/v2/articles?category={ck}: total {j.get('total')}")
    get("/api/latest-articles", 200)

    for k in kinds:
        rec = _rec(k)
        if k in NONPUBLIC:
            # every public detail lookup, redirect and metadata path answers as if the record did not exist
            get(f"/articles/{rec['slug']}", 404)
            get(f"/articles/{rec['id']}", 404)
            get(f"/api/v2/articles/{rec['slug']}", 404)
            get(f"/api/v2/articles/{rec['id']}", 404)
            get(f"/category/{rec['category']}", 200)
            for q in (tok(k), secret(k), rec["category"]):
                get(f"/search?q={q}", 200)
                j = js(get(f"/api/search?q={q}", 200))
                check(j == [], f"/api/search?q={k} returned {j}")
            img = get(f"/og/article.png?id={rec['id']}", 200, market_data=True).get_data()
            check(img == get(f"/og/article.png?id={BASE_ID + 99}", 200, market_data=True).get_data(),
                  f"/og/article.png?id=<{k}> differs from a missing id (reveals the nonpublic title)")
        else:
            r = get(f"/articles/{rec['slug']}", 200)
            check(rec["title"] in r.get_data(as_text=True), f"published {k} detail lacks its title")
            r = get(f"/articles/{rec['id']}", 301)
            check(r.headers.get("Location", "").endswith(f"/articles/{rec['slug']}"), f"published {k} id redirect wrong")
            check((js(get(f"/api/v2/articles/{rec['slug']}", 200)) or {}).get("article", {}).get("id") == rec["id"],
                  f"published {k} API detail by slug")
            check((js(get(f"/api/v2/articles/{rec['id']}", 200)) or {}).get("article", {}).get("id") == rec["id"],
                  f"published {k} API detail by id")
            check(rec["title"] in get(f"/category/{rec['category']}", 200).get_data(as_text=True),
                  f"published {k} missing from its category page")
            check(rec["title"] in get(f"/search?q={tok(k)}", 200).get_data(as_text=True), f"published {k} not found by /search")
            check([x["id"] for x in (js(get(f"/api/search?q={tok(k)}", 200)) or [])] == [rec["id"]],
                  f"published {k} not found by /api/search")
    get("/sitemap.xml", 200)
    get("/", None)

    check(not guards["pexels"], f"read-only requests looked up images: {[a[0] for a in guards['pexels']]}")
    check(not guards["ai"], "read-only requests reached AI classification")
    check(_fingerprint() == before, "read-only requests changed the articles table")
    print(f"\nELIG {scenario}-{flag}: {len(problems)} problem(s)")
    for p in problems:
        print("  -", p)
    assert not problems, f"{len(problems)} eligibility problem(s):\n" + "\n".join(problems)


def test_eligibility_rule_is_published_is_true_only():
    """The single rule: published IS TRUE. NULL (unknown) and FALSE (draft/withdrawn) are ineligible."""
    import routes_helpers as rh
    _load(["pub1", "draft", "withdrawn", "unknown"])
    with app.app_context():
        ids = sorted(a.id for a in rh.public_articles().all())
        assert ids == [_rec("pub1")["id"]]
        assert rh.public_article_by_id(_rec("pub1")["id"]) is not None
        for k in NONPUBLIC:
            assert rh.public_article_by_id(_rec(k)["id"]) is None
            assert rh.public_article_by_slug(_rec(k)["slug"]) is None
        assert rh.public_article_by_slug(_rec("pub1")["slug"]).id == _rec("pub1")["id"]
