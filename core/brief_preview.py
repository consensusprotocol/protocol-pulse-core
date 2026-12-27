"""Private, read-only Morning Brief rehearsal. No publisher or delivery adapter."""
from datetime import datetime, timezone
from hashlib import sha256
import json, os, re
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

def enabled():
    return os.getenv("PP_STAGING") == "1" and os.getenv("PP_BRIEF_PREVIEW") == "1"

def digest(doc):
    return sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()

def text(x, limit):
    if type(x) is not str or not x.strip() or len(x) > limit or any(ord(c)<32 for c in x):
        raise ValueError("invalid text")
    return x

def validitem(row, receipts, now):
    if type(row) is not dict or set(row) != {"kind","id","edition","published","headline","claims","risk","correction"}:
        raise ValueError("contract")
    key=text(row["id"],64)
    if not re.fullmatch(r"[a-z0-9-]+",key) or row["kind"]!="morning_brief" or row["risk"] not in ("routine","elevated"):
        raise ValueError("scope")
    h=digest(row)
    # Receipt map represents an external trust decision in TESTS only.
    # Nothing in the incoming artifact, including any author field, can supply it.
    if receipts.get(key) != {"decision":"verified-for-preview","sha256":h}:
        raise ValueError("not admitted")
    stamp=datetime.fromisoformat(text(row["published"],36).replace("Z","+00:00"))
    if stamp.tzinfo is None or stamp>now or stamp.astimezone(ET).date().isoformat()!=row["edition"]:
        raise ValueError("edition mismatch")
    if type(row["claims"]) is not list or not 1<=len(row["claims"])<=8:
        raise ValueError("missing claims")
    claims=[]
    for c in row["claims"]:
        if type(c) is not dict or set(c)!={"text","source"}:raise ValueError("citation")
        claims.append((text(c["text"],750),text(c["source"],250)))
    note=row["correction"]
    if note is not None:text(note,300)
    return dict(key=key,edition=row["edition"],label=stamp.astimezone(ET).strftime("%b %d, %Y · %I:%M %p ET"),
                sha=h,headline=text(row["headline"],165),claims=tuple(claims),correction=note)

def collect(rows=(), receipts=None, now=None):
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:raise ValueError("clock requires zone")
    try:
        if type(rows) not in (list,tuple) or len(rows)>500: raise ValueError("size")
        if receipts is None:receipts={}
        if type(receipts) is not dict:raise ValueError("receipt map")
        docs=[validitem(x,receipts,now) for x in rows]
        for field in ("edition","key"):
            if len({x[field] for x in docs})!=len(docs):raise ValueError("ambiguous editions")
        docs.sort(key=lambda x:x["edition"],reverse=True)
    except (TypeError,ValueError,KeyError,OverflowError,RecursionError):
        return dict(state="unavailable",current=None,previous=[],editions=[])
    current=docs[0] if docs and docs[0]["edition"]==now.astimezone(ET).date().isoformat() else None
    return dict(state="current" if current else ("stale" if docs else "empty"),
                current=current,previous=docs[1:4] if current else docs[:3],editions=docs)

def snapshot():
    # GPT 1's approved artifact adapter is still pending. Deliberately no fallback
    # to draft files, local model output, database-generated leads or sample claims.
    return collect()

def view(models, archive=False):
    from flask import render_template, request, make_response
    if not enabled():raise RuntimeError("staging only")
    brief=snapshot()
    page=max(1,min(request.args.get("page",1,type=int),10000)) if archive else 1
    first=(page-1)*12
    history=brief["editions"]
    items=history[first:first+12] if archive else brief["previous"]
    more=len(history)>first+12
    legacy=[]
    failed=False
    if archive and len(items)<12:
        try:
            M=models.MarketBriefing
            limit=12-len(items)
            rows=(M.query.filter_by(published=True).order_by(M.generated_at.desc(),M.id.desc())
                .offset(max(0,first-len(history))).limit(limit+1).all())
            more=len(rows)>limit
            legacy=[(str(r.title or "Untitled briefing")[:256],
                     r.generated_at.strftime("%b %d, %Y") if r.generated_at else "Date unavailable",
                     str(r.summary or "")[:750]) for r in rows[:limit]]
        except Exception:
            failed=True
    elif archive and not more:
        try:more=models.MarketBriefing.query.filter_by(published=True).first() is not None
        except Exception:failed=True
    response=make_response(render_template("brief_preview.html",brief=brief,archive=archive,
        items=items,legacy=legacy,failed=failed,more=more,page=page))
    response.headers["Cache-Control"]="private, no-store"
    response.headers["X-Robots-Tag"]="noindex"
    return response
