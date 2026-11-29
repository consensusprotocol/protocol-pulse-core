"""pathc/pool.py: path C's inputs. A recorded pool (a builder's inputs.json), each moment's word-timed window record
(ledger_build.window_source: sha-checked, read only), and the existing story grouping (the receipts session's
stories file: package.read_stories / in_pool_ids). Then (a): ONE story, or NO_ELIGIBLE_STORY with every story's
reason.

A story is eligible when its in-pool moments that are fresh at the build (<= package_pin.WINDOW_H old) and never
delivered span at least MIN_CHANNELS channels and MIN_CLIP_S seconds. The first such story in the file's order wins
(the file ranks its stories); no model is asked."""
import json
import os
import re
import sys
from datetime import datetime, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("pipeline", os.path.join("tests", "select_by_id")):
    if os.path.join(REPO, _p) not in sys.path:
        sys.path.insert(0, os.path.join(REPO, _p))
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402

MIN_CHANNELS = 3
MIN_CLIP_S = 30.0
WINDOW_H = 12.0                    # package_pin.WINDOW_H (ruling 76): checked equal in tests/pathc/test_pathc.py
RUN_STAMP = re.compile(r"ledger_(\d{8})_(\d{6})")


class PoolError(Exception):
    pass


def build_clock(inputs_path, record=None):
    """The build's own clock: the ledger folder's UTC stamp (proof_ledger names it by the build's start)."""
    m = RUN_STAMP.search(os.path.abspath(inputs_path))
    if not m:
        raise PoolError(f"no build clock in {inputs_path} (a ledger_YYYYMMDD_HHMMSS folder)")
    return datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)


def load_pool(inputs_path):
    with open(inputs_path, encoding="utf-8") as f:
        d = json.load(f)
    if not isinstance(d.get("moments"), list):
        raise PoolError(f"{inputs_path}: no moments list")
    return {"moments": d["moments"], "delivered": d.get("delivered") or [], "build_no": d.get("build_no"),
            "build_id": d.get("build_id"), "now": build_clock(inputs_path), "path": inputs_path}


def registry():
    with open(os.path.join(REPO, "pipeline", "channels.json"), encoding="utf-8") as f:
        return json.load(f)


def _bounds(source_key):
    vid, _, rng = str(source_key).partition("@")
    a, _, b = rng.partition("-")
    return vid, round(float(a), 3), round(float(b), 3)


def window_sources(moments, ctx, word_pass=None, store=None):
    """{source_key: E.Source} for every moment's window, each found by video and window bounds (a moment's own id
    misses: the build re-keys ids) and loaded by ledger_build.window_source (every sha checked). -> (sources, why)."""
    wp_rows = {}
    path = word_pass or LB.WORD_PASS
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            w = r.get("window") if isinstance(r, dict) else None
            if isinstance(w, dict):
                w = [w.get("start_s"), w.get("end_s")]
            if not (isinstance(w, list) and len(w) == 2 and r.get("sentence_ready") is True and r.get("window_record")):
                continue
            try:
                wp_rows[(r["video_id"], round(float(w[0]), 3), round(float(w[1]), 3))] = r
            except (KeyError, TypeError, ValueError):
                continue
    sources, why = {}, {}
    for m in moments:
        sk = m.get("source_key")
        if not sk or sk in sources or sk in why:
            continue
        try:
            key = _bounds(sk)
        except ValueError:
            why[sk] = "source_key unreadable"
            continue
        wp = wp_rows.get(key)
        if wp is None:
            why[sk] = "no sentence-ready word-pass row for this window"
            continue
        src, _, err = LB.window_source(m, wp, ctx, store=store or LB.STORE)
        if src is None:
            why[sk] = err
            continue
        sources[sk] = src
    return sources, why


def read_stories(path, moments):
    """The stories file, its moments mapped to this pool's ids (package.read_stories + in_pool_ids)."""
    import package as PK
    stories, rec = PK.read_stories(path)
    pool = {m["moment_id"]: m for m in moments}
    return PK.in_pool_ids(stories, pool), rec


def fresh(m, now, window_h=None):
    age = E.age_hours(m.get("published_at"), now)
    return age is not None and 0 <= age <= (WINDOW_H if window_h is None else window_h)


def delivered_overlap(m, delivered):
    for d in delivered or ():
        try:
            if d.get("video_id") == m.get("video_id") and float(d["start"]) < float(m["end"]) and \
                    float(m["start"]) < float(d["end"]):
                return True
        except (KeyError, TypeError, ValueError):
            return True                                   # an unreadable delivered span blocks (fail closed)
    return False


def pick_story(stories, moments, sources, now, delivered=(), min_channels=None, window_h=None):
    """(a): the first story whose usable moments (fresh, never delivered, on a loaded window) span >= MIN_CHANNELS
    channels and >= MIN_CLIP_S s -> (story or None, rows). Each row says why a story was or was not taken.
    min_channels / window_h: STEP 8's owner revisions (pathc/live.py asks 3, then 2, then 1 channel(s), and each window
    of OWNER_WINDOWS_H); the defaults are the old rules."""
    MIN_CHANNELS = globals()["MIN_CHANNELS"] if min_channels is None else min_channels    # noqa: N806
    by_id = {m["moment_id"]: m for m in moments}
    rows, chosen = [], None
    for s in stories:
        ms = [by_id[x] for x in s.get("moment_ids") or [] if x in by_id]
        ok = [m for m in ms if m.get("source_key") in sources and fresh(m, now, window_h) and
              not delivered_overlap(m, delivered)]
        chans = {m.get("channel_id") for m in ok}
        secs = round(sum(float(m.get("duration_s") or (m["end"] - m["start"])) for m in ok), 2)
        row = {"story_id": s["story_id"], "headline": s.get("headline"), "in_pool": len(ms), "usable": len(ok),
               "channels": len(chans), "seconds": secs}
        if chosen is None and len(chans) >= MIN_CHANNELS and secs >= MIN_CLIP_S:
            chosen = dict(s, moments=ok)
            row["chosen"] = True
        elif chosen is None:
            row["why"] = (f"{len(chans)} channel(s) < {MIN_CHANNELS}" if len(chans) < MIN_CHANNELS else
                          f"{secs} s of usable moments < {MIN_CLIP_S}")
        rows.append(row)
    return chosen, rows
