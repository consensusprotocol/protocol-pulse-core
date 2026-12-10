#!/usr/bin/env python3
"""m1/lineups.py: STEP 6, the software half of choosing (free: no model, no paid call). For each story of a stories file:
its moments in today's pool at the one window (PP_WINDOW_H), each through the driver's own FREE rules (the pool's rules:
never reused, exclusions, 20 s, the window, stale time-sensitive words; the ad-read screen; the render's stand-alone
opener and topic rules; for the opener its hook eligibility), then every line-up of the opener + 2 or 3 clips, one clip a
channel and a video, whose clip seconds can land the release's 60-70 s estimate with ONE closing line of 8-20 words
(package.runtime: words / 2.5 + 1 s a line + 14.3 s). Ranked: the most channels, the freshest oldest clip, then those
that also land 60-70 s with no closing line (the omitted-line fallback), then the miner's rank. The editor chooses.
  python3 -B m1/lineups.py [--stories FILE] [--top 12] [--json OUT]"""
import argparse
import glob
import itertools
import json
import os
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
for _p in ("pipeline", os.path.join("tests", "select_by_id"), os.path.join("tests", "moments"),
           os.path.join("tests", "package"), os.path.join("tests", "package", "lean"), ""):
    if os.path.join(REPO, _p) not in sys.path:
        sys.path.insert(0, os.path.join(REPO, _p))
import eligibility as E  # noqa: E402
import package as PK  # noqa: E402
import package_pin as PPN  # noqa: E402

STORIES = "/home/ultron/pulse_intel/stories"
TAIL = PK.FINAL_TAIL_S
LINE = lambda w: w / PK.R4_WPS + PK.R4_PREROLL_S          # noqa: E731  one VO line of w words, R4's estimate
LINE_60_S = PK.RUNTIME_S[0] - TAIL - LINE(PK.LY_TAKEAWAY_MAX_WORDS)   # clips that a 20-word line lands at 60 s (36.7 s:
#   the floor until 9 Dec 2026; under it the video runs under 60 s even with the longest host line: flagged)
from m1.episode import RUNTIME_FLOOR_S  # noqa: E402  the owner, 2 Dec 2026 (ruling 148 (1)): 44.3-60 s ships with the
#   runtime flag (one definition: the fillers and the screen's selector use it too)
LO_S = RUNTIME_FLOOR_S - TAIL      # THE EXECUTION OWNER, 9 Dec 2026 23:30 ET: the enumerator's floor at the owner's length
#   rule: clips at or above the floor less the tail (30.0 s; a host line only lengthens it), under 60 s flagged. Build
#   186's delivered line-up D (35.28 s of clips) was never enumerated under the 36.7 s floor (the fair replay, 9 Dec)
HI_S = PK.RUNTIME_S[1] - TAIL - LINE(PK.LY_TAKEAWAY_MIN_WORDS)    # clips that an 8-word line keeps under 70 s
NO_LINE_S = PK.RUNTIME_S[0] - TAIL                                 # clips alone at 60 s


def cut_of(m, spec, now):
    """One cut as the episode's editor reads it: its source moment (a sentence part's own moment), its span, its age
    (the execution owner, 3 Dec: overlapping spans of one moment count as the same thing)."""
    return {"id": m["moment_id"], "source": (spec or {}).get("moment_id") or m["moment_id"],
            "channel": m["channel_name"], "video": m["video_id"], "start": m.get("start"), "end": m.get("end"),
            "age_h": None if E.age_hours(m["published_at"], now) is None else
            round(E.age_hours(m["published_at"], now), 1), "s": m["duration_s"], "text": m["text"]}


def story_lineups(st, hooks, clips, ks, now, specs):
    """One story's line-ups: each opener (hooks) with every k-set of supporting clips (clips) in every order, every
    channel and every video distinct (L-y 4), the clips' seconds inside [LO_S, HI_S] (the owner's floor, 9 Dec 2026
    23:30 ET); a line-up under LINE_60_S carries short_flag (it runs under 60 s even with the longest host line: the
    render's runtime flag, ruling 148 (1)) -> [line-up]."""
    out = []
    for h in hooks:
        for k in ks:
            for cs in itertools.combinations([c for c in clips if c["channel_id"] != h["channel_id"]], k):
                segs = [h, *cs]
                if len({m["channel_id"] for m in segs}) != len(segs) or len({m["video_id"] for m in segs}) != \
                        len(segs):
                    continue                           # (one cut a video: two parts of one moment never play together)
                secs = sum(m["duration_s"] for m in segs)
                if not LO_S <= secs <= HI_S:
                    continue
                for order in itertools.permutations(cs):
                    lu = [h, *order]
                    ages = [E.age_hours(m["published_at"], now) for m in lu]
                    out.append({"story": st.get("story_id"), "headline": st.get("headline"),
                                "ids": [m["moment_id"] for m in lu], "channels": len(lu), "seconds": round(secs, 2),
                                "no_line_ok": secs >= NO_LINE_S, "short_flag": secs < LINE_60_S,
                                "oldest_h": round(max(ages), 1), "rank": sum(m.get("rank_score") or 0 for m in lu),
                                "clips": [dict(cut_of(m, specs.get(m["moment_id"]), now), spec=specs.get(m["moment_id"]))
                                          for m in lu]})
    return out


def newest_stories(now):
    best = None
    for f in glob.glob(os.path.join(STORIES, "*", "stories_*.json")):
        try:
            with open(f) as fh:
                g = datetime.fromisoformat(json.load(fh)["generated_at"].replace("Z", "+00:00"))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if g <= now and (best is None or g > best[0]):
            best = (g, f)
    return best[1] if best else None


def stories_in_window(now, hours):
    """Every story of every stories file generated in the last `hours` (newest first); a story id keeps its newest
    version. -> [(story, file)]."""
    files = []
    for f in glob.glob(os.path.join(STORIES, "*", "stories_*.json")):
        try:
            with open(f) as fh:
                g = datetime.fromisoformat(json.load(fh)["generated_at"].replace("Z", "+00:00"))
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if g <= now and (now - g).total_seconds() <= hours * 3600:
            files.append((g, f))
    seen, out = set(), []
    for _, f in sorted(files, reverse=True):
        st, _ = PK.read_stories(f)
        for x in st:
            if x.get("story_id") not in seen:
                seen.add(x.get("story_id"))
                out.append((x, f))
    return out


def parts(m, by_id, sources, ctx):
    """The moment itself and every whole-sentence part of it of at most package.SEG_MAX_S seconds (the driver's own
    resolve(), judged by the miner's own eligibility) -> [(spec, moment)]."""
    from m1 import seal_manifest as SM
    out = [({"moment_id": m["moment_id"], "text": m["text"]}, m)]
    src = sources.get(m.get("source_key") or m["video_id"])
    if src is None:
        return out
    k0, k1 = m["sentences"]
    for a in range(k0, k1 + 1):
        for b in range(a, k1 + 1):
            if (a, b) == (k0, k1):
                continue
            sp = E.Span(src, a, b)
            if sp.end - sp.start > PK.SEG_MAX_S or sp.end - sp.start < 4.0:
                continue
            spec = {"moment_id": m["moment_id"], "k": [a, b], "text": sp.text}
            got = SM.resolve(spec, by_id, sources, ctx)
            if isinstance(got, dict):
                out.append((spec, got))
    return out


MARGIN_H = 2.0          # the render's clock runs after the build: every age is checked again then (check_pin_only's
#   window, pinned.py's 24 h for a time-sensitive clip), so a clip must still pass at launch + this margin


def free_why(m, role, ctx, delivered, sources, optout, margin_h=MARGIN_H):
    """The driver's free rules (m1/seal_manifest.Run.free), on one moment in one role -> None or why; and the ages the
    render's clock will see (MARGIN_H later)."""
    import stand_alone as SA
    ok, why = PK.usable([m], ctx, delivered, optout)
    if not ok:
        return f"pool rules: {why.get(m['moment_id'])}"
    age = E.age_hours(m.get("published_at"), ctx.now)
    if age is None or age + margin_h > PPN.window_h():
        return f"{age} h old: over the window at the render's clock (+{margin_h:g} h)"
    if PK.time_sensitive(m) and age + margin_h > PK.TIME_SENSITIVE_H:
        return f"time-sensitive words, {age:.1f} h old: over {PK.TIME_SENSITIVE_H:g} h at the render's clock"
    ad = PK.ad_read_out([m], sources).get(m["moment_id"])
    if ad and not ad.endswith("in the sentence before it"):
        return f"ad-read screen: {ad}"
    if role == "hook":
        el = (m.get("eligibility") or {}).get("hook") or {}
        if not (el.get("ok") or set(el.get("reasons") or []) == {"opener"}):
            return f"hook eligibility: {el.get('reasons')}"
        ok_o, why_o = SA.opener("hook", m.get("text") or "")
        return None if ok_o else f"stand-alone hook rule: {why_o}"
    nr, nt = PK.no_role_on_screen(m), PK.no_topic(m)
    return "; ".join(x for x in (nr, nt) if x) or None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stories", default=None)
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--json", default=None)
    ap.add_argument("--since", default="2026-11-13T03:01:09Z")
    ap.add_argument("--story-hours", type=float, default=None, help="stories of every file in this many hours "
                    "(default: the newest file only)")
    ap.add_argument("--story-ids", default=None, help="only these story ids (comma-separated)")
    ap.add_argument("--clips", type=int, nargs="+", default=[2], help="supporting clips a line-up (default 2: three "
                    "channels, the owner's preference; 3 is slow on stories with many cuts)")
    ap.add_argument("--delivered", nargs="+", default=None, help="the delivered pins whose clips are never used again "
                    "(default: lean_ops.DELIVERED; the episode passes those and every m1 delivery: m1/episode.py)")
    a = ap.parse_args(argv)
    import ledger_build as LB
    import moments as M
    import proof_ledger as PLD
    import proof_saved_runs as PS
    import lean_ops as LO
    now = datetime.now(timezone.utc)
    w = PPN.window_h()
    ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
    rows, rep = LB.rows(datetime.fromisoformat(a.since.replace("Z", "+00:00")), now, horizon_h=w,
                        expiry_h=w if w != PPN.WINDOW_H else None)
    wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
    moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                          ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                          word_pass_refused=wp_rep.get("refused") or [])
    delivered, _, _ = PLD.delivered_pins([os.path.join(REPO, x) for x in (a.delivered or LO.DELIVERED)])
    optout = M.optout_ids()
    by = {m["moment_id"]: m for m in moments}
    if a.story_hours:
        pairs = stories_in_window(now, a.story_hours)
        stories = PK.in_pool_ids([x for x, _ in pairs], by)
        files = {x.get("story_id"): f for x, f in pairs}
        sf = f"{len({f for _, f in pairs})} files in {a.story_hours:g} h"
    else:
        sf = a.stories or newest_stories(now)
        stories, _ = PK.read_stories(sf)
        stories = PK.in_pool_ids(stories, by)
        files = {x.get("story_id"): sf for x in stories}
    print(f"clock {now.isoformat(timespec='seconds')}, window {w:g} h: {len(rows)} rows, {len(moments)} moments; "
          f"stories {sf} ({len(stories)}); clip seconds for one 8-20-word closing line: {LO_S:.1f}-{HI_S:.1f}; "
          f"with no line: >= {NO_LINE_S:.1f}")
    if a.story_ids:
        keep = set(a.story_ids.split(","))
        stories = [x for x in stories if x.get("story_id") in keep]
    out, story_rec, edge = [], {}, {}
    from m1 import seal_manifest as SM

    for st in stories:
        ids = [x for x in st.get("moment_ids") or [] if x in by]
        ms = [by[x] for x in ids]
        cand = [(spec, x) for m in ms for spec, x in parts(m, by, sources, ctx)]
        specs = {x["moment_id"]: spec for spec, x in cand}
        for _, x in cand:                           # ITEM 1 (a), 10 Dec 2026 03:30 ET: the out edge's free part, every
            edge.setdefault(x["moment_id"], SM.edge_free(x, sources))   # candidate (seal_manifest.edge_free)
        hooks = [x for _, x in cand if not free_why(x, "hook", ctx, delivered, sources, optout)]
        clips = [x for _, x in cand if not free_why(x, "clip", ctx, delivered, sources, optout)]
        f = files.get(st.get("story_id"))
        try:
            with open(f) as fh:
                gen = json.load(fh).get("generated_at")
        except (OSError, ValueError, TypeError):
            gen = None
        story_rec[st.get("story_id")] = {             # the execution owner, 3 Dec (D): size and recency, never a rule
            "headline": st.get("headline"), "file": f, "generated_at": gen,
            "moments_in_pool": len(ms), "channels_in_pool": len({m["channel_id"] for m in ms}),
            "cuts": len(cand), "can_open": len(hooks), "can_play": len(clips),
            "playable": [dict(cut_of(x, specs.get(x["moment_id"]), now), spec=specs.get(x["moment_id"])) for x in clips]}
        print(f"\nSTORY {st.get('story_id')} '{st.get('headline')}' ({files.get(st.get('story_id'))}): {len(ms)} in "
              f"the pool, {len({m['channel_id'] for m in ms})} channels; {len(cand)} cuts (whole moments and "
              f"sentence parts); {len(hooks)} can open, {len(clips)} can play, on "
              f"{len({m['channel_id'] for m in hooks + clips})} channels")
        got = story_lineups(st, hooks, clips, a.clips, now, specs)
        out += got
        n_lu = len(got)
        story_rec[st.get("story_id")]["lineups"] = n_lu
        print(f"   line-ups landing the runtime: {n_lu}")
    out.sort(key=lambda x: (-x["channels"] if x["channels"] == 3 else -2.5, x["oldest_h"], not x["no_line_ok"],
                            -x["rank"]))
    seen = set()
    shown = 0
    for lu in out:
        key = (lu["story"], frozenset(lu["ids"]))
        if key in seen:
            continue
        seen.add(key)
        shown += 1
        if shown > a.top:
            break
        print(f"\n#{shown} {lu['story']} ({lu['channels']} clips, {lu['seconds']} s, oldest {lu['oldest_h']} h, "
              f"no-line fallback {'yes' if lu['no_line_ok'] else 'no'}, rank {lu['rank']})")
        for c in lu["clips"]:
            sub = f" part k={c['spec']['k']} of {c['spec']['moment_id']}" if (c.get("spec") or {}).get("k") else ""
            print(f"   {c['id']}{sub} {c['channel']} ({c['video']}, {c['age_h']} h, {c['s']} s): {c['text']}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"clock": now.isoformat(), "window_h": w, "stories_file": sf, "tail_s": TAIL,
                       "no_line_s": NO_LINE_S, "band": [round(LO_S, 2), round(HI_S, 2)],
                       "line_60_s": round(LINE_60_S, 2), "stories": story_rec, "edge_free": edge,
                       "lineups": out}, f, indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
