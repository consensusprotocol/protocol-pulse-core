#!/usr/bin/env python3
"""R3, OUR OWN WORDS NEVER COST A VIDEO (the execution owner, 11 Dec 2026 12:55 ET) and its amendment 1 (13:00 ET: the
owner WANTS a closing line). Offline: the model calls and the checks are stubs.
- THE TITLE'S FALLBACKS (in the seal): a title the gates refuse gives way to the writer's other title, then to a title
  built only from the opener's own words, then to the story's headline; each is judged by the same gates. A fallback
  title holding a word the opener does not say is never offered (from_words). A caption the gates refuse still stops
  the seal (only the title falls back).
- THE WRITER: at least 5 candidates a round, the value check's refusals of builds 208-211 shown as what not to write,
  a line outside 8-16 words never judged, and ONE rewrite round shown each refused line with the judge's own reason;
  the passing lines lead the manifest's closing lines; none passing, the best refused ones go to the seal, which then
  seals without a line, flagged (the last resort)."""
import json
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1 import writer as W  # noqa: E402
import test_m1_seal as TS  # noqa: E402

SM, PK = TS.SM, TS.PK
OPENER = "So, look, I should be able to add quantum protection to my Bitcoin without an expiration date."


class TheOpenersOwnWords(unittest.TestCase):
    def test_its_first_complete_clause_trimmed_to_the_title_length(self):
        self.assertEqual(W.opener_title(OPENER), "I should be able to add quantum protection")
        self.assertEqual(W.opener_title("Bitcoin developers expect to publish a proposal in about a month."),
                         "Bitcoin developers expect to publish a proposal")
        self.assertIsNone(W.opener_title("Yeah."))
        self.assertIsNone(W.opener_title(""))

    def test_a_fallback_title_that_adds_a_word_not_in_the_opener_fails(self):
        self.assertTrue(W.from_words("Add quantum protection", OPENER))
        self.assertFalse(W.from_words("Add quantum protection now", OPENER))           # an added word: a claim
        self.assertFalse(W.from_words("Quantum protection is optional", OPENER))
        self.assertFalse(W.from_words("Protection add", OPENER))                       # the opener's order only
        for text in (OPENER, "In the face of maybe potentially one of Bitcoin's biggest tests, not only are we",
                     "Bitcoin's developers will publish the proposal within a month, they say."):
            got = W.opener_title(text)
            self.assertTrue(got is None or W.from_words(got, text), got)

    def test_the_titles_in_order_each_once(self):
        man = {"title": "A title", "title_alternates": ["Another title", "a title"],
               "story": {"headline": "The story's own headline"}}
        got = W.title_tries(man, [{"text": OPENER}])
        self.assertEqual([t["text"] for t in got], ["A title", "Another title",
                                                    "I should be able to add quantum protection",
                                                    "The story's own headline"])
        self.assertEqual([t["source"].split(":")[0] for t in got][2], "the opener's own words")


class TitleWorld(TS.World):
    def __init__(self, refuse=(), context=(), caption_bad=False, **k):
        super().__init__(**k)
        self.refuse, self.context, self.caption_bad, self.titles = set(refuse), set(context), caption_bad, []

    def paid(self, router, pk, sources, a_by, levels, now, wv, wf, pool):
        fid, cx = super().paid(router, pk, sources, a_by, levels, now, wv, wf, pool)
        t = pk["title"]
        self.titles.append(t)
        if t in self.refuse:
            fid = dict(fid, ok=False, violations=[{"slot": "title", "rule": "COMMENTARY", "why": "fails fact"}])
        if self.caption_bad:
            fid = dict(fid, ok=False, violations=[{"slot": "caption", "rule": "COMMENTARY", "why": "fails fact"}])
        if t in self.context:
            cx = dict(cx, ok=False, violations=[{"rule": "FALSE_RELATION", "segment": "hook+clip_01",
                                                  "why": "the package makes them look agreeing"}])
        return fid, cx


def opener_text():
    return TS.manifest()["slots"][0]["pick"]["text"]


def manifest():
    """The seal tests' manifest with a story headline of its own (theirs is the title itself)."""
    m = TS.manifest()
    m["story"] = dict(m["story"], headline="A network with no one in charge")
    return m


class TheSealsTitleFallbacks(unittest.TestCase):
    def test_a_refused_title_walks_on_and_the_same_gates_judge_each(self):
        man = manifest()
        ot = W.opener_title(opener_text())
        self.assertTrue(ot)
        w = TitleWorld(refuse={man["title"]})
        pk, run, stop = TS.drive(w, man)
        self.assertIsNone(stop, stop)
        # the opener's own clause is refused by the house rule DUPLICATE (a title repeats no clip's words: a run of 5
        # tokens with 3 content words), a free gate, so the story's headline is the title the paid gates passed
        self.assertEqual(pk["title"], man["story"]["headline"])
        self.assertEqual(w.titles, [man["title"], man["story"]["headline"]])
        kinds = [a["kind"] for a in run.rec["amendments"] if a["kind"].startswith("title fallback")]
        self.assertEqual([k.split(" (")[0] for k in kinds], ["title fallback 1", "title fallback 2"])
        dup = [x for x in run.rec["lines"] if any(v.get("rule") == "DUPLICATE" and v.get("slot") == "title"
                                                  for v in x.get("cheap") or [])]
        self.assertTrue(dup)                                               # judged, by the same gate as any title

    def test_every_title_refused_stops_the_seal_at_the_lines(self):
        man = manifest()
        refuse = {man["title"], W.opener_title(opener_text()), man["story"]["headline"]}
        w = TitleWorld(refuse=refuse)
        pk, run, stop = TS.drive(w, man)
        self.assertIsNone(pk)
        self.assertEqual(stop.stage, "lines")
        self.assertEqual(set(w.titles), {man["title"], man["story"]["headline"]})    # the opener's: refused free

    def test_the_contexts_framing_with_no_line_playing_is_the_titles(self):
        man = manifest()
        w = TitleWorld(context={man["title"]}, value_ok={x: False for x in man["closing"]})
        pk, run, stop = TS.drive(w, man)
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["title"], man["story"]["headline"])
        self.assertEqual(pk["gates"]["no_closing_line"]["status"], "FLAGGED")

    def test_a_refused_caption_still_stops_the_seal_the_title_never_moves(self):
        man = manifest()
        w = TitleWorld(caption_bad=True)
        pk, run, stop = TS.drive(w, man)
        self.assertIsNone(pk)
        self.assertEqual(stop.stage, "lines")
        self.assertEqual(set(w.titles), {man["title"]})
        self.assertFalse(any(a["kind"].startswith("title fallback") for a in run.rec["amendments"]))


SEGS = [{"channel_id": None, "channel_name": "Swan Bitcoin", "text": OPENER},
        {"channel_id": None, "channel_name": "Bankless", "text": "If you don't want to use the new scheme, you don't."},
        {"channel_id": None, "channel_name": "Simply Bitcoin", "text": "Developers expect a proposal in a month."}]
REFUSED = [f"Candidate line number {i} restates the clips about the quantum upgrade plan." for i in range(5)]
PASSING = ["Holders can wait for the final proposal before moving any coins at all.",
           "Watch for the proposal next month before you change how you hold coins."]


class TheWriter(unittest.TestCase):
    def ctx(self):
        return TS.E.Context(TS.NOW, TS.PS.REG)

    def run_writer(self, answers, passing=()):
        prompts, judged = [], []

        def call(prompt, seed):
            prompts.append(prompt)
            return json.dumps(answers[len(prompts) - 1]), "openai:gpt-6.1-sol"

        def judge(line, vendor, family):
            judged.append((line, vendor, family))
            ok = line in passing
            return {"ok": ok, "measured": True, "adds": "yes" if ok else "no", "no_restate": "yes" if ok else "no",
                    "missed": "no", "short": "yes", "why": f"why {line[-12:]}", "backend": TS.GROK}
        rec = W.land(None, SEGS, self.ctx(), "A quantum upgrade Bitcoin holders can choose", say=lambda s: None,
                     call=call, judge=judge)
        return rec, prompts, judged

    def test_five_candidates_asked_the_negatives_shown_then_one_rewrite_round_shown_each_reason(self):
        a1 = {"closing": REFUSED, "title": "A quantum choice", "title_alt": "An upgrade you choose", "caption": "c"}
        a2 = {"closing": PASSING + [REFUSED[0]], "title": "x", "title_alt": "y", "caption": "z"}
        rec, prompts, judged = self.run_writer([a1, a2], passing=PASSING)
        self.assertEqual(len(prompts), 2)
        self.assertIn('"closing": 5 DIFFERENT candidate closing lines', prompts[0].replace("\n", " ").replace("1. ", ""))
        for line, why in W.NEGATIVES:
            self.assertIn(line, prompts[0])
            self.assertIn(why, prompts[0])
        for line in REFUSED:                                            # the rewrite round sees each line and reason
            self.assertIn(f'- "{line}": why {line[-12:]}', prompts[1])
        self.assertTrue(rec["landed"])
        self.assertEqual(rec["closing"], PASSING)
        self.assertEqual((rec["title"], rec["title_alt"]), ("A quantum choice", "An upgrade you choose"))
        self.assertEqual({(v, f) for _, v, f in judged}, {("openai", "gpt")})   # the judge avoids the writer
        self.assertEqual(len(rec["rounds"]), 2)

    def test_a_line_outside_8_to_16_words_is_never_judged(self):
        long = "This line is far too long to be spoken in one breath by any host at the end of a video."
        a1 = {"closing": ["Too short line.", long] + PASSING, "title": "t", "title_alt": "u", "caption": "c"}
        rec, prompts, judged = self.run_writer([a1], passing=PASSING)
        self.assertEqual([j[0] for j in judged], PASSING)
        self.assertEqual(rec["closing"], PASSING)
        self.assertEqual(len(prompts), 1)                                 # landed in the first round

    def test_a_rulings_condition_on_our_words_holds_when_its_clip_plays(self):
        forbid, notes = W.ruled(["63d4eb7f11877b23af1d", "2ad871589a4c8177ff26"])
        self.assertEqual(forbid, {"official"})
        self.assertEqual(W.ruled(["2ad871589a4c8177ff26"]), (set(), []))
        bad = "Watch whether the official proposal preserves the choice described here today."
        a = {"closing": [bad] + PASSING, "title": "The official quantum plan", "title_alt": "Holders decide on quantum",
             "caption": "An official proposal is coming."}
        prompts, judged = [], []

        def call(prompt, seed):
            prompts.append(prompt)
            return json.dumps(a), "openai:gpt-6.1-sol"

        def judge(line, vendor, family):
            judged.append(line)
            return {"ok": True, "measured": True, "why": "ok", "backend": TS.GROK}
        rec = W.land(None, SEGS, TS.E.Context(TS.NOW, TS.PS.REG), "h", say=lambda s: None, call=call, judge=judge,
                     forbid=forbid, notes=notes)
        self.assertNotIn(bad, judged)
        self.assertEqual(rec["closing"], PASSING)
        self.assertIsNone(rec["title"])
        self.assertIsNone(rec["caption"])
        self.assertEqual(rec["title_alt"], "Holders decide on quantum")
        self.assertIn("never call it official", prompts[0])

    def test_a_low_room_asks_the_cheaper_writer_first(self):
        self.assertEqual(W.chain_for(None)[0], "openai:gpt-6.1-sol")
        self.assertEqual(W.chain_for(1.37)[0], "openai:gpt-6.1-sol")
        self.assertEqual(W.chain_for(0.60), ["google:gemini-2.5-pro", "openai:gpt-6.1-sol"])

    def test_none_passing_the_best_refused_go_to_the_seal_which_seals_flagged(self):
        a = {"closing": REFUSED, "title": "t", "title_alt": "u", "caption": "c"}
        rec, prompts, judged = self.run_writer([a, a])
        self.assertFalse(rec["landed"])
        self.assertEqual(len(rec["closing"]), 3)
        self.assertEqual(len(prompts), 2)                                 # one rewrite round, no more


if __name__ == "__main__":
    unittest.main()
