#!/usr/bin/env python3
"""m1/lineups.py: STEP 6, the software half of choosing (free: no model, no paid call). For each story of a stories file:
its moments in today's pool at the one window (PP_WINDOW_H), each through the driver's own FREE rules (the pool's rules:
never reused, exclusions, 20 s, the window, stale time-sensitive words; the ad-read screen; the render's stand-alone
opener and topic rules; for the opener its hook eligibility), then every line-up of the opener + 2 or 3 clips, one clip a
channel and a video, whose clip seconds can land the release's 60-70 s estimate with ONE closing line of 8-20 words
(package.runtime: words / 2.5 + 1 s a line + 14.3 s). Ranked: the most channels, the freshest oldest clip, then those
that also land 60-70 s with no closing line (the omitted-line fallback), then the miner's rank. The editor chooses.
CROSS-STORY LINE-UPS (the execution owner, 10 Dec 2026 07:50 ET, Job 2; the owner, PBX 10 Dec 07:43 ET: "go ahead and
allow it, whatever discernment and your best judgment"): the one-story line-ups above are made exactly as before; then
the line-ups whose clips come from DIFFERENT stories of the window's pool and serve one point are added (cross_lineups:
THE RELATEDNESS CONDITION, ranked, at most CROSS_MAX a window), after every one-story line-up, under one story key of
their own, CROSS (a stories entry of its own: one "story" for the editor's caps). Their supporting clips are cuts of
moments some story of the window holds; their opener may be any pool moment, one that no story holds included (build
186's delivered line-up D opened on one). --no-cross: the one-story line-ups only.
  python3 -B m1/lineups.py [--stories FILE] [--top 12] [--json OUT] [--no-cross]"""
import argparse
import collections
import glob
import itertools
import json
import math
import os
import re
import sys
import time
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
from m1.episode import CLIPS_FLOOR_S  # noqa: E402  the same floor for the fillers and the screen's selector
LO_S = LINE_60_S   # THE OWNER (PBX, 11 Dec 2026 00:55 ET, ruling B: "If pulse check then that is too short"): a Pulse
#   Check line-up under 36.7 s of clips is too short, so the enumerator's floor is LINE_60_S again and every listed
#   line-up can carry its closing line. The 30 s floor of 9 Dec 23:30 ET (acfe08b38) is withdrawn; question (d) closes
#   so. episode.CLIPS_FLOOR_S is the same number (test_m1_lineups)
HI_S = PK.RUNTIME_S[1] - TAIL - LINE(PK.LY_TAKEAWAY_MIN_WORDS)    # clips that an 8-word line keeps under 70 s
NO_LINE_S = PK.RUNTIME_S[0] - TAIL                                 # clips alone at 60 s

CROSS = "CROSS"         # the story key of the window's cross-story line-ups (one group a window, a stories entry of its own)
CROSS_HEADLINE = ("Across stories: no one story of the pool holds all of a line-up's clips; each line-up names the "
                  "stories its clips come from and the words that tie each supporting clip to its opener")
NEWS_DAY_H = 24.0       # (b) the same news day: every supporting clip published within this many hours of the opener,
#   either side (measured first: build 186's D spans 7.19 h, its supports 5.15 h and 7.19 h before its opener)
PASSAGE_S = 30.0        # a moment no story holds: the story-held moments of its own video this close to it (D's opener:
#   13.0 s from 0933d9a4; at 60 s, 1c8e615f "AI is going to make everything more abundant" took a quantum story, 9 Dec data)
COMMON_FRAC = 0.25      # (a) a term in more than this share of the window's pool moments carries no topic ("bitcoin":
#   559 of 676 moments at build 186's clock)
RELATED_W = 12.0        # (a) the shared terms' weight an opener and a supporting clip need (sum of ln(N / df)); at build
#   186's clock this code relates 2,874 cut pairs (each opener's 60 strongest); sampled, those at 12-16 sit on one news
#   topic (quantum, the price slide), the prototype's unrelated pairs under it ("rule, change, company" 11.3, "institute,
#   global" 10.3); D's pairs 46.53 and 30.57, carried by its stories' headlines (its opener shares no word of its own
#   with either support but "bitcoin", which is pool-common)
RELATED_MAX = 60        # the supporting clips combined with one opener at most (its strongest): a bound on combinations
CROSS_MAX = 400         # cross-story line-up keys (an opener and a set of supporting clips) kept a window, ranked: 1,330
#   found at build 186's 48 h clock (56,921 at build 196's 48 h, 63,537 at its 72 h), against 23,788 one-story line-ups
#   at 186 (each key is kept in every play order)
CROSS_ON = True         # THE SWITCH (the execution owner, 10 Dec 2026 10:40 ET: the merge "kept behind a switch"): False,
#   and main() makes the one-story line-ups only, as --no-cross does, so the episode's editor, refills and manifest never
#   see a cross-story group
TOPIC_STOP = frozenset("""a about above across actually after again against ago all almost along already also although
always am among an and another any anybody anyone anything anyway anyways are aren around as at away back basically be
became because become becomes been before being below between both but by call called came can cannot cause certain
come comes coming could couldn did didn different do does doesn doing don done down during each either else enough even
ever every everybody everyone everything exactly far few first for from further get gets getting give given go goes
going gone gonna good got gotta great guy guys had hadn half happen happened has hasn have haven having he hear her here
hers herself hey him himself his how however i if in instead into is isn it its itself just keep kind knew know known
last later least less let like likely literally little look looking looks lot lots made make makes making many may
maybe me mean means might mine more most mostly much must my myself need needs never new next no nobody nor not nothing
now of off often oh ok okay on once one ones only onto or other others otherwise our ours ourselves out over own part
people per perhaps place point pretty probably put quite rather real really right said same saw say saying says see
seen seem seems she should shouldn show side simply since so some somebody someone something sometimes sort still stuff
such sure take taken takes taking talk talked talking tell telling than thank thanks that the their theirs them
themselves then there these they thing things think thinking third this those though thought through thus to today
together too took toward towards true try trying turn two uh um under unless until up upon us use used uses using very
via want wanted wants was wasn watch way ways we well went were weren what whatever when where whether which while who
whole whom whose why will with within without won word words work would wouldn yeah year years yes yet you your yours
yourself yourselves zero three four five six seven eight nine ten twenty hundred thousand million billion trillion
second seconds minute minutes hour hours day days week weeks month months time times today tomorrow yesterday
question answer number numbers""".split())
_TOKEN = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)?")


def cut_of(m, spec, now):
    """One cut as the episode's editor reads it: its source moment (a sentence part's own moment), its span, its age
    (the execution owner, 3 Dec: overlapping spans of one moment count as the same thing)."""
    return {"id": m["moment_id"], "source": (spec or {}).get("moment_id") or m["moment_id"],
            "channel": m["channel_name"], "video": m["video_id"], "start": m.get("start"), "end": m.get("end"),
            "age_h": None if E.age_hours(m["published_at"], now) is None else
            round(E.age_hours(m["published_at"], now), 1), "s": m["duration_s"], "text": m["text"]}


def story_lineups(st, hooks, clips, ks, now, specs):
    """One story's line-ups: each opener (hooks) with every k-set of supporting clips (clips) in every order, every
    channel and every video distinct (L-y 4), the clips' seconds inside [LO_S, HI_S] (LO_S = LINE_60_S: the owner's
    ruling B of 11 Dec 2026); short_flag (under LINE_60_S) is kept in the record and is never true now -> [line-up]."""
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


def _fold(t):
    """A plural folded to its singular, roughly (no dictionary): 'stories' -> 'story', 'losses' -> 'loss', 'keys' ->
    'key'; 'bitcoin', 'bus', 'analysis' unchanged."""
    if len(t) > 4 and t.endswith("ies"):
        return t[:-3] + "y"
    if len(t) > 4 and t.endswith("es") and t[:-2].endswith(("ss", "x", "ch", "sh")):
        return t[:-2]
    if len(t) > 3 and t.endswith("s") and not t.endswith(("ss", "us", "is")):
        return t[:-1]
    return t


def topic_words(text):
    """(a) The topic terms of some words: word tokens of three letters or more, lower-cased, a plural folded (_fold);
    a two-letter acronym in capitals kept ("AI"); a number kept only with three digits or more and not all zeros ("256",
    "2021"; never "60" or the "000" of "60,000"); never a TOPIC_STOP word (function words, spoken fillers, counting and
    calendar words) -> set."""
    out = set()
    for raw in _TOKEN.findall(str(text or "")):
        t = re.split(r"['’]", raw)[0]
        if len(t) == 2 and t.isalpha() and t.isupper():
            out.add(t.lower())
            continue
        if t.isdigit():
            if len(t) >= 3 and t.strip("0"):
                out.add(t)
            continue
        t = t.lower()
        if len(t) < 3 or t in TOPIC_STOP:
            continue
        t = _fold(t)
        if t not in TOPIC_STOP:
            out.add(t)
    return out


class Topics:
    """THE RELATEDNESS CONDITION's index of one window (cross_lineups): the window's stories holding each pool moment (in
    the order the stories are read), each story's headline terms and its size in the pool, every term's document
    frequency over the pool's moments (a moment's own words and its own stories' headlines), and the passage stories of a
    moment no story holds. Built once a window; nothing is asked."""

    def __init__(self, moments, stories):
        self.by = {m["moment_id"]: m for m in moments}
        self.holds, self.heads, self.headline, self.size, self.order = {}, {}, {}, {}, {}
        for i, st in enumerate(stories):
            sid = st.get("story_id")
            self.heads[sid] = topic_words(st.get("headline"))
            self.headline[sid] = st.get("headline")
            self.order.setdefault(sid, i)
            ids = [x for x in st.get("moment_ids") or [] if x in self.by]
            self.size[sid] = len(set(ids))
            for x in ids:
                have = self.holds.setdefault(x, [])
                if sid not in have:
                    have.append(sid)
        self.n = len(moments)
        self.df = collections.Counter()
        for m in moments:
            self.df.update(topic_words(m.get("text")) | self.head_terms(self.holds.get(m["moment_id"]) or []))
        self.common = frozenset(t for t, k in self.df.items() if k > COMMON_FRAC * self.n)
        self.videos = {}
        for m in moments:
            self.videos.setdefault(m["video_id"], []).append(m)
        self._passage = {}

    def head_terms(self, sids):
        out = set()
        for s in sids:
            out |= self.heads.get(s) or set()
        return out

    def own(self, mid):
        """The window's stories that hold this pool moment -> [story id] (none: [])."""
        return list(self.holds.get(mid) or [])

    def passage(self, mid):
        """A pool moment that no story holds -> the stories holding the moments of its own video within PASSAGE_S seconds
        of it (its passage), but only when its own words share a topic term that is not pool-common with those stories'
        headlines (the anchor: a moment is not given a neighbour's topic it does not speak to); else []. A moment some
        story holds: [] (its own stories are its topic)."""
        if mid in self._passage:
            return self._passage[mid]
        out, m = [], self.by.get(mid)
        if m is not None and not self.holds.get(mid):
            near = []
            for x in self.videos.get(m.get("video_id")) or []:
                if x["moment_id"] == mid or not self.holds.get(x["moment_id"]):
                    continue
                try:
                    gap = max(float(x["start"]) - float(m["end"]), float(m["start"]) - float(x["end"]), 0.0)
                except (TypeError, ValueError, KeyError):
                    continue
                if gap <= PASSAGE_S:
                    near += [s for s in self.holds[x["moment_id"]] if s not in near]
            if (topic_words(m.get("text")) - self.common) & self.head_terms(near):
                out = sorted(near, key=lambda s: self.order.get(s, 0))
        self._passage[mid] = out
        return out

    def stories_of(self, mid):
        """The stories a cut's moment draws its topic from: its own, else its anchored passage's -> [story id]."""
        return self.own(mid) or self.passage(mid)

    def terms(self, cut, mid):
        """A cut's topic terms (a): its own words, and the headline terms of the stories its source moment draws its
        topic from (stories_of)."""
        return topic_words(cut.get("text")) | self.head_terms(self.stories_of(mid))

    def weight(self, t):
        return math.log(self.n / max(1, self.df.get(t, 0))) if self.n else 0.0

    def related(self, t_open, t_sup):
        """(a) An opener's and a supporting clip's topic terms -> (their shared terms less the pool-common ones, the
        rarest first; the sum of their weights ln(N / df), 2 decimals)."""
        sh = sorted((set(t_open) & set(t_sup)) - self.common, key=lambda t: (self.df.get(t, 0), t))
        return sh, round(sum(self.weight(t) for t in sh), 2)


def published(m):
    """A clip's publication time (UTC), or None when it cannot be read."""
    try:
        t = datetime.fromisoformat(str(m.get("published_at")).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def news_day_h(a, b):
    """(b) The hours between two clips' publication, either side; None when either time is unknown (never the same
    news day)."""
    x, y = published(a), published(b)
    return None if x is None or y is None else abs((x - y).total_seconds()) / 3600.0


def cross_lineups(topics, hooks, clips, ks, now, specs, one_story=frozenset(), generated=None, limit=CROSS_MAX):
    """THE CROSS-STORY LINE-UPS of one window. hooks: the cuts that pass free_why as openers, of any pool moment (one that
    no story holds included); clips: the cuts that pass free_why as supporting clips, of moments some story holds; specs:
    {cut id: spec} (a sentence part's source moment); one_story: the one-story line-ups' cut ids in play order.
    THE RELATEDNESS CONDITION (the opener O and EACH supporting clip S; every part holds): (a) TOPIC: O and S share
    topic terms of weight RELATED_W or more. A cut's topic terms are its own words (topic_words) and the headline terms of
    the stories that hold its moment; a moment that no story holds takes those of its passage (Topics.passage: the
    story-held moments of its own video within PASSAGE_S seconds, only when its own words share a topic term with their
    headlines). A shared term weighs ln(N / df), N the window's pool moments and df those whose own words or own stories'
    headlines hold it; a term in more than COMMON_FRAC of them carries no topic and never counts ("bitcoin" in a Bitcoin
    pool). (b) THE SAME NEWS DAY: S was published within NEWS_DAY_H hours of O, either side. (c) EVERY EXISTING RULE: O
    passed free_why as an opener and S as a supporting clip (the pool's rules, the window and freshness at the render's
    clock, the ad-read screen, the stand-alone and topic rules, never a delivered clip); one clip a channel and a video;
    the clips' seconds inside [LO_S, HI_S]. And the line-up is CROSS-STORY: no one story holds every one of its moments
    (else it is a one-story line-up, made by story_lineups), and none duplicates a one-story line-up (the same cuts in the
    same order). PRUNED BEFORE ANY COMBINATION: an opener is combined only with the supporting clips related to it on its
    news day (its RELATED_MAX strongest). RANKED: the weakest link first (the lowest opener-to-support weight, highest
    first: a line-up is as related as its least related pair), then the most channels, the freshest oldest clip, the
    miner's rank; the first `limit` (CROSS_MAX) keys (an opener and a set of supporting clips) are kept, each in every
    play order. -> ([line-up], the stories[CROSS] record). A cross-story line-up is marked: "cross": {stories (every story
    it draws on), primary (the story holding the most of its cuts, then the largest), opener_stories, opener_passage,
    shared {support: [terms]}, weights {support: weight}, weakest, news_day_h (the widest publication gap to the
    opener)}; each clip names its stories (own) and passage. The stories[CROSS] record: playable (every supporting clip
    related to a kept opener: the screen's refills), related ({kept opener: {related supporting clip: {"w": weight,
    "terms": shared terms, "h": hours apart}}}: whatever refills or alternates a slot, it stays related to its opener),
    cut_stories ({cut id: {"stories", "passage"}} of every cut it offers: a cut's record elsewhere may lack them), the
    condition's numbers and what was found."""
    t0 = time.time()
    src = lambda x: (specs.get(x["moment_id"]) or {}).get("moment_id") or x["moment_id"]   # noqa: E731
    memo, pub = {}, {x["moment_id"]: published(x) for x in [*hooks, *clips]}

    def terms(x):
        if x["moment_id"] not in memo:
            memo[x["moment_id"]] = topics.terms(x, src(x))
        return memo[x["moment_id"]]
    found, related, pairs = [], {}, 0
    for h in hooks:
        th, rel, ph = terms(h), [], pub[h["moment_id"]]
        for c in clips:
            if c["channel_id"] == h["channel_id"] or c["video_id"] == h["video_id"]:
                continue
            pc = pub[c["moment_id"]]
            d = None if ph is None or pc is None else abs((ph - pc).total_seconds()) / 3600.0   # (b): news_day_h
            if d is None or d > NEWS_DAY_H:
                continue
            sh, w = topics.related(th, terms(c))
            if w >= RELATED_W:
                rel.append((w, c, sh, round(d, 2)))
        if not rel:
            continue
        rel.sort(key=lambda r: -r[0])                  # the strongest first (stable: then the clips' order)
        rel = rel[:RELATED_MAX]
        related[h["moment_id"]] = rel
        pairs += len(rel)
        own_h = set(topics.own(src(h)))
        for k in ks:
            for cs in itertools.combinations(rel, k):
                segs = [h, *[r[1] for r in cs]]
                if len({m["channel_id"] for m in segs}) != len(segs) or len({m["video_id"] for m in segs}) != \
                        len(segs):
                    continue
                secs = sum(m["duration_s"] for m in segs)
                if not LO_S <= secs <= HI_S:
                    continue
                if own_h.intersection(*[set(topics.own(src(r[1]))) for r in cs]):
                    continue                           # one story holds them all: a one-story line-up, never cross
                ages = [E.age_hours(m["published_at"], now) for m in segs]
                if any(x is None for x in ages):
                    continue
                found.append((h, cs, secs, ages))
    found.sort(key=lambda f: (-min(r[0] for r in f[1]), -(1 + len(f[1])), round(max(f[3]), 1),
                              -sum(m.get("rank_score") or 0 for m in [f[0], *[r[1] for r in f[1]]]),
                              f[0]["moment_id"], tuple(sorted(r[1]["moment_id"] for r in f[1]))))
    kept = found[:limit]

    def clip(x):
        mid = src(x)
        return dict(cut_of(x, specs.get(x["moment_id"]), now), spec=specs.get(x["moment_id"]), stories=topics.own(mid),
                    passage=topics.passage(mid), mined_at=((topics.by.get(mid) or {}).get("mined") or {}).get("at"))
    out = []
    for h, cs, secs, ages in kept:
        mine = [topics.own(src(h)) or topics.passage(src(h))] + [topics.own(src(r[1])) for r in cs]
        member = sorted({s for ss in mine for s in ss}, key=lambda s: topics.order.get(s, 0))
        primary = min(member, key=lambda s: (-sum(1 for ss in mine if s in ss), -topics.size.get(s, 0),
                                              topics.order.get(s, 0))) if member else None
        info = {"stories": member, "primary": primary, "opener_stories": topics.own(src(h)),
                "opener_passage": topics.passage(src(h)),
                "shared": {r[1]["moment_id"]: r[2] for r in cs}, "weights": {r[1]["moment_id"]: r[0] for r in cs},
                "weakest": min(r[0] for r in cs), "news_day_h": max(r[3] for r in cs)}
        for order in itertools.permutations(cs):
            lu = [h, *[r[1] for r in order]]
            ids = [m["moment_id"] for m in lu]
            if tuple(ids) in one_story:
                continue
            out.append({"story": CROSS, "headline": CROSS_HEADLINE, "ids": ids, "channels": len(lu),
                        "seconds": round(secs, 2), "no_line_ok": secs >= NO_LINE_S, "short_flag": secs < LINE_60_S,
                        "oldest_h": round(max(ages), 1), "rank": sum(m.get("rank_score") or 0 for m in lu),
                        "cross": info, "clips": [clip(m) for m in lu]})
    openers = {h["moment_id"] for h, *_ in kept}
    playable = {}
    for o in sorted(openers):
        for w, c, sh, d in related[o]:
            playable.setdefault(c["moment_id"], c)
    used = {src(m) for h, cs, *_ in kept for m in [h, *[r[1] for r in cs]]}
    member = {s for x in out for s in x["cross"]["stories"]}
    gens = [g for g in ((generated or {}).get(s) for s in member) if g]
    rec = {"headline": CROSS_HEADLINE, "file": None, "generated_at": max(gens) if gens else None, "cross": True,
           "moments_in_pool": len(used), "channels_in_pool": len({topics.by[x]["channel_id"] for x in used
                                                                  if x in topics.by}),
           "cuts": len({i for x in out for i in x["ids"]}), "can_open": len(openers), "can_play": len(playable),
           "playable": [clip(c) for c in playable.values()],
           "cut_stories": {x["moment_id"]: {"stories": topics.own(src(x)), "passage": topics.passage(src(x))}
                           for x in [*[m for h, cs, *_ in kept for m in [h, *[r[1] for r in cs]]],
                                     *playable.values()]},
           "related": {o: {r[1]["moment_id"]: {"w": r[0], "terms": r[2], "h": r[3]} for r in related[o]}
                       for o in sorted(openers)},
           "lineups": len(out), "stories": sorted(member, key=lambda s: topics.order.get(s, 0)),
           "condition": {"related_w": RELATED_W, "common_frac": COMMON_FRAC, "news_day_h": NEWS_DAY_H,
                         "passage_s": PASSAGE_S, "related_max": RELATED_MAX, "cap": limit,
                         "common_terms": sorted(topics.common, key=lambda t: (-topics.df[t], t)), "pool_moments": topics.n},
           "found": {"openers": len(hooks), "supports": len(clips), "openers_related": len(related),
                     "pairs_related": pairs, "keys": len(found), "kept": len(kept),
                     "seconds": round(time.time() - t0, 1)}}
    return out, rec


def cross_inputs(stories, moments, cuts_of_moment, why):
    """The cross-story line-ups' cuts, (c) EVERY EXISTING RULE in each role: openers, every cut (the moment itself and
    its sentence parts: cuts_of_moment, parts()) of ANY pool moment, one that no story holds included, that passes the
    free rules as an opener (why(cut, "hook") is None: free_why); supporting clips, every cut of a moment some story of
    the window holds that passes them as a supporting clip (why(cut, "clip") is None). A delivered clip, one over the
    window or stale at the render's clock, an ad read, a role or topic the screen refuses: never offered. -> (openers,
    supporting clips, {cut id: spec}), in the stories' order, then the pool's."""
    by = {m["moment_id"]: m for m in moments}
    hooks, clips, specs, held = {}, {}, {}, set()
    for st in stories:
        for mid in [x for x in st.get("moment_ids") or [] if x in by]:
            held.add(mid)
            for spec, x in cuts_of_moment(by[mid]):
                specs.setdefault(x["moment_id"], spec)
                if not why(x, "hook"):
                    hooks.setdefault(x["moment_id"], x)
                if not why(x, "clip"):
                    clips.setdefault(x["moment_id"], x)
    for m in moments:                               # an opener may be a pool moment no story holds
        if m["moment_id"] in held:
            continue
        for spec, x in cuts_of_moment(m):
            specs.setdefault(x["moment_id"], spec)
            if not why(x, "hook"):
                hooks.setdefault(x["moment_id"], x)
    return list(hooks.values()), list(clips.values()), specs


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


def load_stories(now, story_hours, stories_path, by, aliases=None):
    """The stories the enumeration reads, each story's moment ids mapped from the LEDGER's ids (the stories file names
    moments by the ledger's id; this pool's moments carry it as mined.ledger_moment_id) to this pool's own ids by
    package.in_pool_ids, a ledger row the ledger build dropped as the same speech as another standing for the kept one
    (ledger_build's report["duplicates_of"]: `aliases`; the execution owner, 11 Dec 2026 08:40 ET). -> (stories,
    {story id: file}, a description of the files read)."""
    if story_hours:
        pairs = stories_in_window(now, story_hours)
        stories = PK.in_pool_ids([x for x, _ in pairs], by, aliases)
        return stories, {x.get("story_id"): f for x, f in pairs}, f"{len({f for _, f in pairs})} files in {story_hours:g} h"
    sf = stories_path or newest_stories(now)
    stories, _ = PK.read_stories(sf)
    stories = PK.in_pool_ids(stories, by, aliases)
    return stories, {x.get("story_id"): sf for x in stories}, sf


def parts(m, by, sources, ctx):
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
            got = SM.resolve(spec, by, sources, ctx)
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
    ap.add_argument("--no-cross", action="store_true", help="the one-story line-ups only (no cross-story line-ups)")
    a = ap.parse_args(argv)
    import ledger_build as LB
    import moments as M
    import proof_ledger as PLD
    import proof_saved_runs as PS
    import lean_ops as LO
    t_start = time.time()
    now = datetime.now(timezone.utc)
    w = PPN.window_h()
    ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
    rows, rep = LB.rows(datetime.fromisoformat(a.since.replace("Z", "+00:00")), now, horizon_h=w,
                        expiry_h=w if w != PPN.WINDOW_H else None)
    wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
    moments, sources, b_rep = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                              ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                              word_pass_refused=wp_rep.get("refused") or [])
    delivered, _, _ = PLD.delivered_pins([os.path.join(REPO, x) for x in (a.delivered or LO.DELIVERED)])
    optout = M.optout_ids()
    by = {m["moment_id"]: m for m in moments}
    stories, files, sf = load_stories(now, a.story_hours, a.stories, by, (b_rep or {}).get("duplicates_of"))
    print(f"clock {now.isoformat(timespec='seconds')}, window {w:g} h: {len(rows)} rows, {len(moments)} moments; "
          f"stories {sf} ({len(stories)}); clip seconds for one 8-20-word closing line: {LO_S:.1f}-{HI_S:.1f}; "
          f"with no line: >= {NO_LINE_S:.1f}")
    if a.story_ids:
        keep = set(a.story_ids.split(","))
        stories = [x for x in stories if x.get("story_id") in keep]
    out, story_rec, edge = [], {}, {}
    from m1 import seal_manifest as SM
    memo_parts, memo_why = {}, {}                   # one window: a moment's cuts and a cut's free rules are the same in
    #   every story that holds it (asked once each; the output is unchanged)

    def cuts_of_moment(m):
        if m["moment_id"] not in memo_parts:
            memo_parts[m["moment_id"]] = parts(m, by, sources, ctx)
        return memo_parts[m["moment_id"]]

    def why(x, role):
        k = (x["moment_id"], role)
        if k not in memo_why:
            memo_why[k] = free_why(x, role, ctx, delivered, sources, optout)
        return memo_why[k]
    gens = {}

    for st in stories:
        ids = [x for x in st.get("moment_ids") or [] if x in by]
        ms = [by[x] for x in ids]
        cand = [(spec, x) for m in ms for spec, x in cuts_of_moment(m)]
        specs = {x["moment_id"]: spec for spec, x in cand}
        for _, x in cand:                           # ITEM 1 (a), 10 Dec 2026 03:30 ET: the out edge's free part, every
            edge.setdefault(x["moment_id"], SM.edge_free(x, sources))   # candidate (seal_manifest.edge_free)
        hooks = [x for _, x in cand if not why(x, "hook")]
        clips = [x for _, x in cand if not why(x, "clip")]
        f = files.get(st.get("story_id"))
        try:
            with open(f) as fh:
                gen = json.load(fh).get("generated_at")
        except (OSError, ValueError, TypeError):
            gen = None
        gens[st.get("story_id")] = gen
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
    t_one = time.time() - t_start
    if CROSS_ON and not a.no_cross:                 # then the cross-story line-ups, after every one-story one
        x_hooks, x_clips, x_specs = cross_inputs(stories, moments, cuts_of_moment, why)
        cross, rec = cross_lineups(Topics(moments, stories), x_hooks, x_clips, a.clips, now, x_specs,
                                   frozenset(tuple(x["ids"]) for x in out), generated=gens)
        cutmap = {x["moment_id"]: x for x in x_clips + x_hooks}
        for x in cross:                             # ITEM 1 (a): the out edge's free part of every candidate
            for c in x["clips"]:
                if c["id"] not in edge:
                    edge[c["id"]] = SM.edge_free(cutmap[c["id"]], sources)
        story_rec[CROSS] = rec
        out += cross
        fd = rec["found"]
        print(f"\nCROSS-STORY: {fd['openers']} can open (pool), {fd['supports']} can support (story-held); "
              f"{fd['openers_related']} openers with a related supporting clip ({fd['pairs_related']} pairs: weight >= "
              f"{RELATED_W:g}, within {NEWS_DAY_H:g} h); {fd['keys']} line-up keys found, {fd['kept']} kept (cap "
              f"{CROSS_MAX}); {len(cross)} line-ups in every order; {fd['seconds']} s")
    print(f"\nTIME: one-story part {t_one:.1f} s; in all {time.time() - t_start:.1f} s")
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
