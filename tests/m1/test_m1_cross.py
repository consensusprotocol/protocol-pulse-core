"""JOB 2: LINE-UPS ACROSS STORIES IN THE EPISODE MODE (the execution owner, 10 Dec 2026 07:50 ET; the owner, PBX 10 Dec
07:43 ET: "go ahead and allow it, whatever discernment and your best judgment"). m1/lineups.py adds cross-story
line-ups under THE RELATEDNESS CONDITION (cross_lineups: (a) the opener and EACH supporting clip share topic terms of
weight RELATED_W or more, pool-common words never counted; (b) each supporting clip published within NEWS_DAY_H of the
opener; (c) every existing rule), ranked and capped, after the one-story line-ups, which stay exactly as they were.
Its consumers (the editor, the screen's refills, the manifest) are held in test_m1_cross_consumers, the fair replay's
drift filter in test_m1_cross_replay, both on this file's synthetic pool of 100 moments (no pool, no socket:
tests/m1/conftest.py blocks the network)."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import lineups as L
import eligibility as E
import proof_saved_runs as PS

NOW = datetime(2026, 12, 2, 23, 37, 31, tzinfo=timezone.utc)


def mk(mid, ch, vid, dur, text, h_ago=6.0, start=100.0, mined_h_ago=1.0):
    return {"moment_id": mid, "source_key": f"{vid}@0-300", "video_id": vid, "channel_id": "UC" + ch,
            "channel_name": ch, "start": start, "end": start + dur, "duration_s": dur, "words": [10, 30],
            "sentences": [2, 3], "text": text, "published_at": (NOW - timedelta(hours=h_ago)).isoformat(),
            "transcript_sha256": "t" * 64, "rank_score": 1.0, "on_screen_ok": True, "excluded": [], "risk": [],
            "speaker": {"turn_change_inside": None},
            "mined": {"by": "test", "at": (NOW - timedelta(hours=mined_h_ago)).isoformat(), "ledger_moment_id": "L" + mid},
            "eligibility": {"hook": {"ok": True, "reasons": []}, "clip": {"ok": True, "reasons": []}},
            "title": "a show", "transcript_method": "whisper_words_punct", "timing": "word"}


SEMI = "alpha bravo charlie delta echo foxtrot golf hotel india juliet"     # 10 words, each in 28 of the 100 moments
POOL = [
    # the opener no story holds; its own video's moment 10 s after it (n1) is held by S-Q2
    mk("o1", "A", "vo1", 7.4, "If someone broke the math under RSA, that is your bank and your credit card, not your "
                              "Bitcoin."),
    mk("n1", "A", "vo1", 12.0, "Bitcoin never used RSA for its keys.", start=115.0),
    mk("q1", "B", "vq1", 14.0, "Developers are planning how Bitcoin signatures survive a quantum computer."),
    mk("q3", "D", "vq3", 14.7, "Bitcoin uses SHA-256 and elliptic curves, not RSA, so the quantum scare misreads the "
                               "math."),
    mk("q4", "G", "vq4", 15.7, "Quantum computing fears miss the mark, because banks face that risk long before Bitcoin "
                               "does."),
    mk("q5", "J", "vq5", 15.0, "The quantum scare misreads the math of Bitcoin, which is SHA-256 and not RSA.",
       h_ago=31.0),                                      # related to o1, but 25 h earlier: another news day
    mk("q6", "L", "vq6", 15.2, "Bitcoin signatures are not RSA, and the quantum fear misses the mark on the math."),
    mk("q9", "D", "vq9", 15.0, "Bitcoin's math is SHA-256, not RSA, so quantum fears miss the mark."),   # q3's channel
    # a second opener no story holds (no story-held moment beside it): the cross line-ups' opener alternate
    mk("o3", "N", "vo3", 7.0, "Quantum computing fears miss the mark: Bitcoin's math is SHA-256 and not RSA, and banks "
                              "face the risk."),
    mk("q7", "G", "vq4", 15.0, "Banks face the quantum risk long before Bitcoin does, and the fears miss the mark.",
       start=200.0),                                     # q4's own video, another moment
    mk("p1", "E", "vp1", 15.0, "Bitcoin slid to sixty thousand dollars, the worst month of the year, as funds sold."),
    mk("p2", "F", "vp2", 15.0, "Funds sold Bitcoin all month and the price slide made it the worst month since 2022."),
    # an opener and a support that share only pool-common words (each in more than 25% of the pool's moments)
    mk("o2", "H", "vo2", 7.0, f"Bitcoin {SEMI}."),
    mk("s2", "K", "vs2", 15.0, f"Bitcoin {SEMI} again."),
    mk("s3", "P", "vs3", 15.0, f"Again Bitcoin {SEMI}."),
    # related to o1 by o1's own words only (credit, card, broke, bank): never to o3
    mk("q10", "Q", "vq10", 15.0, "Credit card fraud broke more banks than any card network ever admitted."),
] + [mk(f"f{i:02d}", f"F{i:02d}", f"vf{i:02d}", 15.0, f"Bitcoin keeps running {SEMI if i < 25 else 'for everyone'}.")
     for i in range(84)]
BY = {m["moment_id"]: m for m in POOL}
STORIES = [
    {"story_id": "S-Q1", "headline": "Quantum computing threat to Bitcoin signatures needs an upgrade",
     "moment_ids": ["q1"]},
    {"story_id": "S-Q2", "headline": "Quantum computing fears miss the mark: Bitcoin's math is SHA-256, not RSA",
     "moment_ids": ["n1", "q3", "q5", "q6", "q9"]},
    {"story_id": "S-Q3", "headline": "Quantum computing fears miss the mark as banks face the risk",
     "moment_ids": ["q4", "q7"]},
    {"story_id": "S-P", "headline": "Bitcoin price slides in its worst month in four years", "moment_ids": ["p1", "p2"]},
    {"story_id": "S-X", "headline": "Bitcoin alpha bravo charlie", "moment_ids": ["s2", "s3"]},
    {"story_id": "S-C", "headline": "Credit card fraud and broken bank cards", "moment_ids": ["q10"]},
]


def topics():
    return L.Topics(POOL, STORIES)


def ids(ls):
    return {tuple(x["ids"]) for x in ls}


def keys(ls):
    return {(x["ids"][0], frozenset(x["ids"][1:])) for x in ls}


def cross(hooks, clips, one_story=frozenset(), limit=L.CROSS_MAX):
    return L.cross_lineups(topics(), [BY[x] for x in hooks], [BY[x] for x in clips], [2], NOW, {}, one_story,
                           limit=limit)


SUPPORTS = ["q1", "q3", "q4", "q5", "q6", "q7", "q9", "q10", "p1", "p2", "s2", "s3", "n1"]


class TheCondition(unittest.TestCase):
    def test_a_related_pair_passes_and_the_line_up_is_marked(self):
        t = topics()
        sh, w = t.related(t.terms(BY["o1"], "o1"), t.terms(BY["q3"], "q3"))
        self.assertGreaterEqual(w, L.RELATED_W)
        self.assertTrue({"sha", "256", "rsa", "math"} <= set(sh))
        self.assertEqual(t.passage("o1"), ["S-Q2"])                    # the anchored passage: n1, 10 s after it
        ls, rec = cross(["o1"], SUPPORTS)
        self.assertIn(("o1", "q3", "q4"), ids(ls))
        self.assertIn(("o1", "q4", "q3"), ids(ls))                     # every play order
        x = next(x for x in ls if x["ids"] == ["o1", "q3", "q4"])
        self.assertEqual(x["story"], L.CROSS)
        self.assertEqual(x["cross"]["stories"], ["S-Q2", "S-Q3"])
        self.assertEqual(x["cross"]["opener_stories"], [])
        self.assertEqual(x["cross"]["opener_passage"], ["S-Q2"])
        self.assertTrue(set(x["cross"]["shared"]["q4"]) >= {"fear", "miss", "mark", "bank"})
        self.assertLessEqual(x["cross"]["news_day_h"], L.NEWS_DAY_H)
        self.assertGreaterEqual(x["cross"]["weakest"], L.RELATED_W)
        self.assertEqual(x["seconds"], 37.8)        # the owner's ruling B (11 Dec): over 36.7 s (the openers made longer for it)
        self.assertEqual(sorted(rec["related"]["o1"]), ["q10", "q3", "q4", "q6", "q7", "q9"])
        self.assertTrue(set(rec["related"]["o1"]["q4"]["terms"]) >= {"fear", "miss", "mark", "bank"})
        self.assertLess(t.related(t.terms(BY["o1"], "o1"), t.terms(BY["q1"], "q1"))[1], L.RELATED_W)  # 2 words
        self.assertTrue(rec["cross"])

    def test_a_moment_no_story_holds_takes_only_a_near_passage_it_speaks_to(self):
        near = mk("u1", "A", "vo1", 5.0, "Lo and behold, the worst stretch for my portfolio.", start=130.0)
        far = mk("u2", "A", "vo1", 5.0, "The math under RSA is not the math under Bitcoin.", start=170.0)
        t = L.Topics(POOL + [near, far], STORIES)
        self.assertEqual(t.passage("o1"), ["S-Q2"])                    # 10 s from n1, and it names math and RSA
        self.assertEqual(t.passage("u1"), [])                          # 3 s from n1, but no shared topic term
        self.assertEqual(t.passage("u2"), [])                          # it names math and RSA, but 43 s away
        self.assertEqual(t.passage("q3"), [])                          # a held moment: its own stories only
        self.assertEqual(t.stories_of("q3"), ["S-Q2"])

    def test_an_unrelated_pair_is_refused(self):
        t = topics()
        self.assertLess(t.related(t.terms(BY["o1"], "o1"), t.terms(BY["p1"], "p1"))[1], L.RELATED_W)
        ls, rec = cross(["o1"], SUPPORTS)
        self.assertFalse(any({"p1", "p2"} & set(x["ids"]) for x in ls))
        self.assertNotIn("p1", rec["related"]["o1"])

    def test_a_pair_sharing_only_pool_common_words_is_refused(self):
        t = topics()
        common = set(SEMI.split()) | {"bitcoin"}
        self.assertTrue(common <= t.common)                            # each in more than 25% of the pool's moments
        a, b = t.terms(BY["o2"], "o2"), t.terms(BY["s2"], "s2")
        self.assertTrue(set(SEMI.split()) <= a & b)
        self.assertEqual(t.related(a, b), ([], 0))
        with mock.patch.object(t, "common", frozenset()):              # were they counted, they would relate
            self.assertGreaterEqual(t.related(a, b)[1], L.RELATED_W)
        ls, _ = cross(["o2"], SUPPORTS)
        self.assertEqual(ls, [])
        with mock.patch.object(L, "COMMON_FRAC", 1.0):                 # were they counted: o2, s2, s3 would play
            self.assertIn(("o2", frozenset({"s2", "s3"})), keys(cross(["o2"], SUPPORTS)[0]))

    def test_a_support_from_another_news_day_is_refused(self):
        t = topics()
        self.assertGreaterEqual(t.related(t.terms(BY["o1"], "o1"), t.terms(BY["q5"], "q5"))[1], L.RELATED_W)
        self.assertGreater(L.news_day_h(BY["o1"], BY["q5"]), L.NEWS_DAY_H)
        ls, rec = cross(["o1"], SUPPORTS)
        self.assertFalse(any("q5" in x["ids"] for x in ls))
        self.assertNotIn("q5", rec["related"]["o1"])
        with mock.patch.object(L, "NEWS_DAY_H", 30.0):                 # within 30 h it would play
            self.assertTrue(any("q5" in x["ids"] for x in cross(["o1"], SUPPORTS)[0]))

    def test_a_repeated_channel_or_video_is_refused(self):
        ls, _ = cross(["o1"], SUPPORTS)
        self.assertFalse(any("n1" in x["ids"] for x in ls))           # the opener's own video and channel
        self.assertNotIn(("o1", frozenset({"q3", "q9"})), keys(ls))   # q3 and q9: one channel (D)
        self.assertIn(("o1", frozenset({"q3", "q6"})), keys(ls))
        self.assertNotIn(("o1", frozenset({"q4", "q7"})), keys(ls))   # q4 and q7: one channel and one video
        for x in ls:
            self.assertEqual(len({BY[i]["channel_id"] for i in x["ids"]}), 3)
            self.assertEqual(len({BY[i]["video_id"] for i in x["ids"]}), 3)

    def test_a_delivered_or_stale_clip_never_reaches_the_cross_line_ups(self):
        ctx = E.Context(NOW, PS.REG)
        stale = dict(mk("q8", "M", "vq8", 15.0, BY["q4"]["text"], h_ago=47.0), moment_id="q8")
        pool = POOL + [stale]
        stories = [dict(s, moment_ids=s["moment_ids"] + (["q8"] if s["story_id"] == "S-Q3" else []))
                   for s in STORIES]
        by = {m["moment_id"]: m for m in pool}
        with mock.patch.dict(os.environ, {"PP_WINDOW_H": "48"}):
            why = lambda x, role: L.free_why(x, role, ctx, {"q4", "o3", "n1"}, {}, frozenset())   # noqa: E731
            hooks, clips, specs = L.cross_inputs(stories, pool, lambda m: L.parts(m, by, {}, ctx), why)
            self.assertIn("delivered", why(by["q4"], "clip"))
            self.assertIn("over the window", why(by["q8"], "clip"))
            self.assertIn("delivered", why(by["o3"], "hook"))
            self.assertIsNone(L.free_why(by["n1"], "hook", ctx, set(), {}, frozenset()))   # n1 could open
        self.assertIn("o1", [x["moment_id"] for x in hooks])            # a pool moment no story holds can open
        self.assertNotIn("o3", [x["moment_id"] for x in hooks])         # delivered: never an opener (no story)
        self.assertNotIn("n1", [x["moment_id"] for x in hooks])         # delivered: never an opener (story-held)
        self.assertNotIn("n1", [x["moment_id"] for x in clips])
        self.assertNotIn("q4", [x["moment_id"] for x in clips])
        self.assertNotIn("q8", [x["moment_id"] for x in clips])
        self.assertNotIn("o1", [x["moment_id"] for x in clips])         # a support is a cut of a story-held moment
        ls, _ = L.cross_lineups(L.Topics(pool, stories), hooks, clips, [2], NOW, specs)
        self.assertTrue(ls)
        self.assertFalse(any({"q4", "q8"} & set(x["ids"]) for x in ls))
        with mock.patch.dict(os.environ, {"PP_WINDOW_H": "48"}):       # not delivered: q4 plays
            why2 = lambda x, role: L.free_why(x, role, ctx, set(), {}, frozenset())   # noqa: E731
            h2, c2, s2 = L.cross_inputs(stories, pool, lambda m: L.parts(m, by, {}, ctx), why2)
        self.assertTrue(any("q4" in x["ids"] for x in L.cross_lineups(L.Topics(pool, stories), h2, c2, [2], NOW,
                                                                        s2)[0]))

    def test_the_seconds_band_holds(self):
        ls, _ = cross(["o1"], SUPPORTS)
        self.assertTrue(ls)
        for x in ls:
            self.assertTrue(L.LO_S <= x["seconds"] <= L.HI_S)
        with mock.patch.object(L, "HI_S", 30.0):
            self.assertEqual(cross(["o1"], SUPPORTS)[0], [])

    def test_one_story_holding_them_all_is_not_cross_and_no_one_story_line_up_is_repeated(self):
        st = [dict(s, moment_ids=s["moment_ids"] + ["q4"]) if s["story_id"] == "S-Q2" else s for s in STORIES]
        t = L.Topics(POOL, st)
        ls, _ = L.cross_lineups(t, [BY["q3"]], [BY[x] for x in SUPPORTS], [2], NOW, {})
        self.assertNotIn(("q3", frozenset({"q4", "q6"})), keys(ls))   # S-Q2 holds q3, q4 and q6: one story's
        ls0, _ = cross(["o1"], SUPPORTS)
        lu = next(x for x in ls0 if x["ids"] == ["o1", "q3", "q4"])
        ls1, _ = cross(["o1"], SUPPORTS, one_story=frozenset({tuple(lu["ids"])}))
        self.assertNotIn(tuple(lu["ids"]), ids(ls1))                   # the same cuts in the same order: never twice
        self.assertIn(("o1", "q4", "q3"), ids(ls1))


class TheCap(unittest.TestCase):
    def test_ranked_by_the_weakest_link_and_capped(self):
        ls, rec = cross(["o1"], SUPPORTS)
        n = len(keys(ls))
        self.assertGreater(n, 1)
        weak = []
        for x in ls:
            if not weak or weak[-1][0] != (x["ids"][0], frozenset(x["ids"][1:])):
                weak.append(((x["ids"][0], frozenset(x["ids"][1:])), x["cross"]["weakest"]))
        self.assertEqual([w for _, w in weak], sorted((w for _, w in weak), reverse=True))
        self.assertGreater(weak[0][1], weak[-1][1])                    # the ranking orders something
        top, rec1 = cross(["o1"], SUPPORTS, limit=1)
        self.assertEqual(keys(top), {weak[0][0]})                      # the strongest key, in every order
        self.assertEqual(len(top), 2)
        self.assertEqual((rec1["found"]["keys"], rec1["found"]["kept"]), (n, 1))
        self.assertEqual(rec1["condition"]["cap"], 1)

    def test_related_supports_are_pruned_before_any_combination(self):
        calls = []
        real = L.itertools.combinations

        def spy(it, k):
            it = list(it)
            calls.append(len(it))
            return real(it, k)
        with mock.patch.object(L.itertools, "combinations", spy):
            cross(["o1"], SUPPORTS)
        self.assertEqual(calls, [6])                                   # q3, q4, q6, q7, q9, q10: never all 13
        with mock.patch.object(L, "RELATED_MAX", 2):
            calls.clear()
            with mock.patch.object(L.itertools, "combinations", spy):
                cross(["o1"], SUPPORTS)
            self.assertEqual(calls, [2])


def lu_of(one_story, cross_ls, rec, stories=STORIES):
    st = {s["story_id"]: {"headline": s["headline"], "moments_in_pool": len(s["moment_ids"]), "channels_in_pool": 2,
                          "generated_at": (NOW - timedelta(hours=2)).isoformat(), "lineups": 2,
                          "playable": []} for s in stories}
    st[L.CROSS] = rec
    return {"clock": NOW.isoformat(), "window_h": 48, "tail_s": L.TAIL, "band": [L.LO_S, L.HI_S], "stories": st,
            "lineups": one_story + cross_ls}


def one_story_lineups():
    """One story's line-ups (S-Q2: n1 opens; q3, q5, q6 one channel: so two stories are made to hold enough)."""
    st = {"story_id": "S-P", "headline": STORIES[3]["headline"]}
    hooks = [dict(mk("p0", "R", "vp0", 8.0, "Bitcoin has fallen hard this month."))]   # 38 s: over 36.7 (ruling B)
    clips = [BY["p1"], BY["p2"], dict(mk("p3", "S", "vp3", 15.0, "The worst month in four years for Bitcoin."))]
    return L.story_lineups(st, hooks, clips, [2], NOW, {})


class TheOneStoryOutput(unittest.TestCase):
    """The whole enumerator (main) on one stubbed window, with and without the cross part: the one-story output (its
    line-ups in order, its stories' records, their out-edge records) is the same."""

    class Frozen(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    D = tempfile.mkdtemp(prefix="m1_cross_main_")

    def run_main(self, extra):
        sf, out = os.path.join(self.D, "stories.json"), tempfile.mktemp(prefix="lineups_", dir=self.D)
        pool = POOL + [mk("p0", "R", "vp0", 6.0, "Bitcoin has fallen hard this month."),
                       mk("p3", "S", "vp3", 15.0, "The worst month in four years for Bitcoin.")]
        stories = [dict(s, moment_ids=s["moment_ids"] + (["p0", "p3"] if s["story_id"] == "S-P" else []))
                   for s in STORIES]
        with open(sf, "w") as f:
            json.dump({"generated_at": (NOW - timedelta(hours=2)).isoformat(), "stories": [
                {"story_id": s["story_id"], "headline": s["headline"], "channels": [], "n_claims": 1,
                 "moments": [{"moment_id": "L" + x} for x in s["moment_ids"]]} for s in stories]}, f)
        with mock.patch("ledger_build.rows", return_value=([], {})), \
                mock.patch("ledger_build.word_pass_index", return_value=({}, {})), \
                mock.patch("ledger_build.build_inputs", return_value=(pool, {}, None)), \
                mock.patch("proof_ledger.delivered_pins", return_value=(set(), None, None)), \
                mock.patch("moments.optout_ids", return_value=frozenset()), \
                mock.patch("proof_saved_runs.ledger_entries", return_value=[]), \
                mock.patch.object(L, "datetime", self.Frozen), \
                mock.patch.dict(os.environ, {"PP_WINDOW_H": "48"}), \
                mock.patch("builtins.print"):
            self.assertEqual(L.main(["--stories", sf, "--top", "0", "--json", out, *extra]), 0)
        with open(out) as f:
            return json.load(f)

    def test_the_one_story_part_is_unchanged(self):
        a, b = self.run_main([]), self.run_main(["--no-cross"])
        self.assertTrue(any(x["story"] == L.CROSS for x in a["lineups"]))
        self.assertFalse(any(x["story"] == L.CROSS for x in b["lineups"]))
        self.assertTrue(b["lineups"])
        self.assertEqual([x for x in a["lineups"] if x["story"] != L.CROSS], b["lineups"])
        self.assertEqual(a["lineups"][:len(b["lineups"])], b["lineups"])   # every cross line-up after them
        self.assertEqual({k: v for k, v in a["stories"].items() if k != L.CROSS}, b["stories"])
        self.assertEqual({k: v for k, v in a["edge_free"].items() if k in b["edge_free"]}, b["edge_free"])
        self.assertEqual({k: v for k, v in a.items() if k not in ("lineups", "stories", "edge_free")},
                         {k: v for k, v in b.items() if k not in ("lineups", "stories", "edge_free")})


if __name__ == "__main__":
    unittest.main()
