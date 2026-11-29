"""STEP 3: path C (story-first). Every model is stubbed (Fake below); sockets are blocked (tests/pathc/conftest.py).

The sources are synthetic word-timed records (eligibility.Source, 0.4 s a word, a 0.3 s pause between sentences),
so every duration and runtime figure here is computed by the code under test, never typed."""
import copy
import json
import os
import tempfile
import unittest

import eligibility as E
import package_pin
from pathc import build as B
from pathc import checks as CK
from pathc import director as D
from pathc import handoff as H
from pathc import plan as PL
from pathc import pool as POOL
from pathc import transitions as TR
from pathc import verify as V

NOW = __import__("datetime").datetime(2026, 11, 26, 2, 0, tzinfo=__import__("datetime").timezone.utc)
FRESH = "2026-11-25T22:00:00+00:00"            # 4 h before NOW
REG = [{"display_name": n, "slug": n.lower().split()[0], "handles": ["@" + n.lower().split()[0]]}
       for n in ("Alpha", "Beta", "Gamma", "Delta", "Epsilon")]
TEXTS = {
    "A": ["Bitcoin dropped below sixty thousand dollars today after a hot inflation report.",
          "Selling spread across the major exchanges within an hour of the release.",
          "And that is what everyone is watching now."],
    "B": ["Long term holders are not selling into this move at the moment.",
          "Coins on exchanges keep falling every week, which leaves supply very thin."],
    "C": ["The next policy meeting is the real test for risk assets this month.",
          "If rates stay high, the pressure on prices can continue into next year."],
    "D": ["Miners are holding their coins instead of selling them into the weakness.",
          "That support has held through every sharp drop this cycle so far."],
    "E": ["Exchange balances on this desk fell again overnight as buyers moved coins away.",
          "The same pattern showed up before the last two recoveries in price."],
    "F": ["Options traders are paying up for protection against a further slide this week.",
          "Funding rates turned negative on several venues for the first time in months."],
}
CHAN = {"A": "Alpha", "B": "Beta", "C": "Gamma", "D": "Delta", "E": "Alpha", "F": "Epsilon"}
CLOSING = "Watch whether buyers return before the next meeting."
BRIDGE = "Thin supply can turn this around fast."


def source(key, published=FRESH):
    toks, t = [], 100.0
    for s in TEXTS[key]:
        for w in s.split():
            toks.append({"word": w, "start": round(t, 3), "end": round(t + 0.34, 3)})
            t += 0.4
        t += 0.3
    return E.Source("vid" + key, "UC" + CHAN[key].split()[0].lower(), CHAN[key], published, "sha" + key,
                    "whisper_words_punct", tuple(toks), timing="word", file_head=True, vod=True)


def world(published=FRESH):
    srcs = {k: source(k, published) for k in TEXTS}
    meta = {k: {"video_id": s.video_id, "channel_id": s.channel_id, "channel": s.channel_name,
                "published_at": s.published_at} for k, s in srcs.items()}
    return srcs, meta


def two(key):
    """The first two sentences of a source: whole sentences, by word range."""
    s = source(key)
    return {"source_id": key, "w0": 0, "w1": s.sentences[1][1]}


def plan(states=("DIRECT", "DIRECT"), vos=(None, None), alts=None):
    alts = alts or {}
    slots = {"opener": {"purpose": "the drop", "clip": two("A"), "alternates": alts.get("opener", [])},
             "support_1": {"purpose": "holders", "clip": two("B"), "alternates": alts.get("support_1", [])},
             "support_2": {"purpose": "what next", "clip": two("C"), "alternates": alts.get("support_2", [two("D")])}}
    return {"development": "Bitcoin fell after an inflation report.", "why_it_matters": "Holders weigh the next move.",
            "closing_line": CLOSING, "slots": slots, "order": ["opener", "support_1", "support_2"],
            "transitions": [{"from": "opener", "to": "support_1", "state": states[0], "vo": vos[0], "why": ""},
                            {"from": "support_1", "to": "support_2", "state": states[1], "vo": vos[1], "why": ""}]}


def C_CUT_FAILS(pkg):
    """The straight cut into source C is not followable (any other is)."""
    return {2: V.FAIL} if len(pkg["play"]) > 2 and pkg["play"][2][0]["source_id"] == "C" else {}


class Fake:
    """A scripted verifier. clip: {(slot, source_id): status}; lock: {slot: status}; joins(pkg) -> {after: status};
    line: {text: status}; tts: {text: answer}; rewrite: {text: new text}; package: status or callable."""

    def __init__(self, clip=None, lock=None, joins=None, line=None, tts=None, rewrite=None, package=V.PASS,
                 culprit=None):
        self.clip_map, self.lock_map, self.joins_fn = clip or {}, lock or {}, joins
        self.line_map, self.tts_map, self.rewrite_map = line or {}, tts or {}, rewrite or {}
        self.package_status, self.culprit = package, culprit
        self.packages, self.clips_asked, self.rewrites = [], [], []

    def clip(self, slot, c):
        self.clips_asked.append((slot, c["source_id"]))
        s = self.clip_map.get((slot, c["source_id"]), V.PASS)
        return {"status": s, "checks": {"context": V.st(s, f"scripted {s}")}, "moment_id": None}

    def lock(self, lineup):
        return {slot: V.st(self.lock_map.get(slot, V.PASS), "scripted") for slot, _ in lineup}

    def package(self, pkg):
        self.packages.append(pkg)
        joins = {i + 1: V.PASS for i in range(len(pkg["play"]) - 1) if pkg["play"][i][1] is None}
        if self.joins_fn:
            joins.update(self.joins_fn(pkg))
        st = self.package_status(pkg) if callable(self.package_status) else self.package_status
        return {"status": st, "why": "scripted", "joins": joins, "culprit": self.culprit, "checks": {}}

    def line(self, slot, text, clips, fam):
        return {"status": self.line_map.get(text, V.PASS), "why": "scripted", "checks": {}}

    def tts(self, slot, text):
        return self.tts_map.get(text, {"ok": True, "seconds": round(CK.HS.words(text) / 2.6, 2), "why": ""})

    def rewrite(self, slot, text, why, ctx):
        self.rewrites.append((slot, text))
        return self.rewrite_map.get(text)


def run(p, fake, published=FRESH, delivered=()):
    srcs, meta = world(published)
    return B.assemble(p, srcs, meta, fake, NOW, list(delivered), REG, "gemma", log=lambda s: None)


class TheFixture(unittest.TestCase):
    def test_the_fixture_fits_the_rules(self):
        pkg, rec = run(plan(), Fake())
        self.assertEqual(rec["gate"]["status"], V.PASS, rec["gate"]["faults"])
        self.assertGreaterEqual(pkg["runtime"]["clips"], CK.MIN_CLIPS_S)
        self.assertTrue(CK.RUNTIME_MIN_S <= pkg["runtime"]["total"] <= CK.RUNTIME_MAX_S, pkg["runtime"])

    def test_the_age_window_is_the_builders(self):
        self.assertEqual(POOL.WINDOW_H, package_pin.WINDOW_H)
        self.assertEqual(CK.WINDOW_H, package_pin.WINDOW_H)


class TheTransitions(unittest.TestCase):
    def test_1_direct_transition_with_no_vo(self):
        f = Fake()
        pkg, _ = run(plan(), f)
        self.assertEqual([d["plays"] for d in pkg["transitions"]], ["DIRECT", "DIRECT"])
        self.assertTrue(all(d["vo"] is None for d in pkg["transitions"]))
        self.assertTrue(all(ln is None for _, ln in f.packages[0]["play"]))
        self.assertEqual([b["state"] for b in H.edl(pkg, {"headline": "x"})["vo"]["bridges"]], ["CLOSING"])

    def test_1b_a_direct_cut_that_is_not_followable_never_plays(self):
        f = Fake(joins=C_CUT_FAILS)
        pkg, rec = run(plan(), f)                         # support_2 repaired with its alternate D
        self.assertEqual(pkg["play"][2]["clip"]["source_id"], "D")
        self.assertTrue(any(r["stage"] == "lines" for r in rec["rejected"]))

    def test_2_optional_vo_inserted(self):
        f = Fake(line={CLOSING: V.FAIL})                                # no closing line: the room is the bridge's
        pkg, _ = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), f)
        d = pkg["transitions"][1]
        self.assertEqual((d["plays"], d["action"], d["vo"]), ("BRIDGE", "keep", BRIDGE))
        self.assertEqual(f.packages[0]["play"][1][1], BRIDGE)          # the package check saw it in place
        bridges = H.edl(pkg, {"headline": "x"})["vo"]["bridges"]
        self.assertEqual(bridges, [{"text": BRIDGE, "after_clip": 1, "state": "OPTIONAL_BRIDGE"}])
        pkg, rec = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), Fake())   # with the closing line: the
        self.assertEqual(rec["r4_room"], 1)                                          # optional line yields its room
        self.assertEqual((pkg["transitions"][1]["plays"], pkg["closing"]["kept"]), ("DIRECT", CLOSING))
        self.assertIn("R4", pkg["transitions"][1]["why"])

    def test_3_failed_optional_vo_omitted_only_when_direct_is_valid(self):
        f = Fake(line={BRIDGE: V.FAIL})
        pkg, rec = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), f)
        d = pkg["transitions"][1]
        self.assertEqual((d["plays"], d["action"]), ("DIRECT", "omit"))
        self.assertIsNone(f.packages[0]["play"][1][1])                   # judged as the straight cut it becomes
        self.assertEqual(rec["package_checks"][0]["joins"][2], V.PASS)
        f = Fake(line={BRIDGE: V.FAIL}, joins=C_CUT_FAILS)              # the straight cut is not followable
        pkg, rec = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), f)
        self.assertEqual(pkg["play"][2]["clip"]["source_id"], "D")       # repaired, never omitted over a bad cut
        with self.assertRaises(B.Abstain):                                # and with no alternate: abstain
            run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE), alts={"support_2": []}),
                Fake(line={BRIDGE: V.FAIL}, joins=lambda pkg: {2: V.FAIL}))

    def test_4_required_vo_connects_a_context_deficient_transition(self):
        f = Fake(joins=C_CUT_FAILS)                       # the straight cut alone would not be followable
        pkg, _ = run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE)), f)
        d = pkg["transitions"][1]
        self.assertEqual((d["plays"], d["state"], d["vo"]), ("BRIDGE", "REQUIRED_BRIDGE", BRIDGE))
        self.assertEqual((pkg["closing"]["kept"], pkg["closing"]["flag"]), (None, B.NO_ROOM_FLAG))   # R4 room
        self.assertEqual(pkg["play"][2]["clip"]["source_id"], "C")
        self.assertEqual(f.packages[0]["play"][1][1], BRIDGE)
        line = next(x for x in pkg["lines"] if x["slot"] == "bridge_2")
        self.assertEqual((line["basis"], line["required"]), ("measured", True))

    def test_5_failed_required_vo_triggers_repair_or_abstain(self):
        good = "Thin supply can reverse this quickly."
        f = Fake(line={BRIDGE: V.FAIL}, rewrite={BRIDGE: good}, joins=C_CUT_FAILS)
        pkg, rec = run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE)), f)
        self.assertEqual(pkg["transitions"][1]["vo"], good)                         # repaired: one rewrite
        self.assertEqual(f.rewrites, [("bridge_2", BRIDGE)])
        self.assertEqual(len(rec["rounds"]), 1)
        f = Fake(line={BRIDGE: V.FAIL})                                             # no rewrite: the next clip
        pkg, rec = run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE)), f)
        d = pkg["transitions"][1]
        self.assertEqual((d["state"], d["was"], d["plays"], d["action"]), ("DIRECT", "REQUIRED_BRIDGE", "DIRECT", "direct"))
        self.assertEqual(pkg["play"][2]["clip"]["source_id"], "D")
        with self.assertRaises(B.Abstain) as e:                                     # nothing left: abstain
            run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE), alts={"support_2": []}), Fake(line={BRIDGE: V.FAIL}))
        self.assertIn("no alternate left", e.exception.why)

    def test_6_unsupported_vo_rejected(self):
        for bad, check in (("Prices could fall 40 percent from here next.", "V_UNSUPPORTED_NUMBER"),
                           ("Both analysts agree the drop is over now.", "V_AGREEMENT"),
                           ("Beta says supply is thin right now for holders.", "V_NAMES_CHANNEL"),
                           ("And supply is thin right now for holders.", "V_CONTINUES")):
            f = CK.line_rules("bridge_2", bad, [" ".join(TEXTS["B"]), " ".join(TEXTS["C"])], CK.channel_names(REG))
            self.assertIn(check, [x["check"] for x in f], bad)
            pkg, rec = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, bad)), Fake())
            self.assertEqual(pkg["transitions"][1]["plays"], "DIRECT", bad)        # never plays
            self.assertIn(check, [x["check"] for x in rec["gate"]["faults"]])

    def test_7_mid_sentence_defect_repaired_or_rejected_never_covered_by_vo(self):
        srcs, meta = world()
        snapped = PL.resolve({"source_id": "A", "w0": 0, "w1": srcs["A"].sentences[1][1] - 2}, srcs, meta)
        self.assertEqual(snapped["w1"], srcs["A"].sentences[1][1])                   # repaired: snapped, recorded
        self.assertTrue(snapped["snapped"])
        with self.assertRaises(PL.Refused) as e:
            PL.resolve({"source_id": "B", "w0": 0, "w1": srcs["B"].sentences[1][1] - 6}, srcs, meta)
        self.assertEqual(e.exception.code, "MID_SENTENCE")
        p = plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE))                    # a line right after the defect
        p["slots"]["support_1"]["clip"]["w1"] -= 6
        p["slots"]["support_1"]["alternates"] = [two("D")]
        pkg, rec = run(p, Fake())
        self.assertEqual(pkg["play"][1]["clip"]["source_id"], "D")                  # rejected, replaced
        self.assertEqual(rec["rejected"][0]["why"][0]["check"], "RESOLVE_MID_SENTENCE")
        p["slots"]["support_1"]["alternates"] = []
        with self.assertRaises(B.Abstain):                                          # the line never rescues it
            run(p, Fake())

    def test_8_measured_vo_duration_over_budget_handled(self):
        f = Fake(tts={BRIDGE: {"ok": True, "seconds": 9.5}}, line={CLOSING: V.FAIL})   # measured far longer
        pkg, rec = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), f)
        self.assertEqual(pkg["transitions"][1]["plays"], "DIRECT")                  # the optional line is dropped
        self.assertLessEqual(pkg["runtime"]["total"], CK.RUNTIME_MAX_S)
        self.assertIn("runtime", pkg["transitions"][1]["why"])
        f = Fake(tts={BRIDGE: {"ok": True, "seconds": 9.5}}, joins=C_CUT_FAILS)
        with self.assertRaises(B.Abstain) as e:                                     # a REQUIRED line over budget
            run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE), alts={"support_2": []}), f)
        self.assertEqual(e.exception.stage, "seal")
        self.assertIn("measured", e.exception.why)

    def test_9_tts_failure_handled(self):
        down = {"ok": False, "seconds": None, "why": "the voice is down"}
        pkg, _ = run(plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE)), Fake(tts={BRIDGE: down}))
        self.assertEqual((pkg["transitions"][1]["plays"], pkg["transitions"][1]["action"]), ("DIRECT", "omit"))
        f = Fake(tts={BRIDGE: down, CLOSING: down}, rewrite={CLOSING: CLOSING})
        pkg, rec = run(plan(), f)
        self.assertIsNone(pkg["closing"]["kept"])                                    # no line, and it says so
        self.assertEqual(pkg["closing"]["flag"], B.NO_LINE_FLAG)
        self.assertEqual(len(pkg["closing"]["attempts"]), 1 + B.CLOSING_REPAIRS)
        self.assertEqual([b for b in H.edl(pkg, {"headline": "x"})["vo"]["bridges"] if b["state"] == "CLOSING"], [])
        self.assertEqual(H.edl(pkg, {"headline": "x"})["closing_flag"], B.NO_LINE_FLAG)

    def test_10_repair_and_budget_exhaustion_end_cleanly(self):
        f = Fake(clip={("support_2", "C"): V.UNMEASURED, ("support_2", "D"): V.UNMEASURED,
                       ("support_2", "F"): V.UNMEASURED})
        p = plan(alts={"support_2": [two("D"), two("F")]})
        with self.assertRaises(B.Abstain) as e:
            run(p, f)
        self.assertEqual(e.exception.status, V.UNMEASURED)
        self.assertEqual(B.classify(e.exception), ("INDETERMINATE", "clips"))
        rec = e.exception.rec
        self.assertEqual(len(rec["rounds"]), B.ROUNDS)
        self.assertEqual([r["slot"] for r in rec["rejected"]], ["support_2"] * 3)
        self.assertTrue(all(r["why"] for r in rec["rejected"]))
        f = Fake(clip={("support_1", "B"): V.FAIL, ("support_2", "C"): V.FAIL})     # two slots at once: one round
        pkg, rec = run(plan(alts={"support_1": [two("D")], "support_2": [two("F")]}), f)
        self.assertEqual(len(rec["rounds"]), 1)
        self.assertEqual([p["clip"]["source_id"] for p in pkg["play"]], ["A", "D", "F"])


class TheRenderHandoff(unittest.TestCase):
    def test_11_a_narrated_package_reaches_the_renderer_in_both_formats(self):
        for p, f, want in ((plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE)), Fake(joins=C_CUT_FAILS),
                            [(1, BRIDGE)]),
                           (plan(), Fake(), [(2, CLOSING)])):
            pkg, _ = run(p, f)
            e = H.edl(pkg, {"headline": "Bitcoin falls after a hot report"})
            out = H.check(pkg, e, {"clips_context_ok": True, "lines_ok": True}, REG)
            self.assertEqual(out["formats"], ["16x9", "9x16"])
            self.assertEqual([(b["after_clip"], b["text"]) for b in out["bridges"]], want)
        self.assertTrue(all(r["pass"] for r in out["rules"] if r["rule"] in ("rule_r1", "rule_r3", "rule_r4",
                                                                             "rule_r5", "rule_r6")))

    def test_12_must_fail_a_required_bridge_cannot_be_silently_omitted(self):
        """MUST-FAIL fixture: a package whose REQUIRED line was dropped without a verified straight cut."""
        pkg, _ = run(plan(("DIRECT", "REQUIRED_BRIDGE"), (None, BRIDGE)), Fake(joins=C_CUT_FAILS))
        e = H.edl(pkg, {"headline": "x"})
        H.check(pkg, e, {"clips_context_ok": True, "lines_ok": True}, REG)           # the honest package passes
        silent = copy.deepcopy(pkg)
        silent["transitions"][1].update(plays="DIRECT", vo=None, action="keep")
        with self.assertRaises(H.HandoffRefused) as x:
            H.check(silent, H.edl(silent, {"headline": "x"}), {"clips_context_ok": True, "lines_ok": True}, REG)
        self.assertIn("REQUIRED line is missing", str(x.exception))
        cut = copy.deepcopy(e)
        cut["vo"]["bridges"] = [b for b in cut["vo"]["bridges"] if b["text"] != BRIDGE]
        with self.assertRaises(H.HandoffRefused) as x:
            H.check(pkg, cut, {"clips_context_ok": True, "lines_ok": True}, REG)
        self.assertIn("not in the render's EDL", str(x.exception))
        unvoiced = copy.deepcopy(pkg)
        for ln in unvoiced["lines"]:
            ln["basis"] = "estimated"
        with self.assertRaises(H.HandoffRefused) as x:
            H.check(unvoiced, H.edl(unvoiced, {"headline": "x"}), {"clips_context_ok": True, "lines_ok": True}, REG)
        self.assertIn("no measured voice", str(x.exception))
        d = TR.decide(TR.REQUIRED, False, "the line failed", V.PASS)                 # the contract itself
        self.assertNotEqual(d["plays"], TR.DIRECT)
        self.assertEqual(d["action"], "repair")

    def test_a_bridge_after_the_opener_is_refused_not_moved(self):
        pkg, rec = run(plan(("OPTIONAL_BRIDGE", "DIRECT"), (BRIDGE, None)), Fake())
        self.assertEqual(pkg["transitions"][0]["plays"], "DIRECT")
        self.assertIn("V_NOT_RENDERABLE", [x["check"] for x in rec["gate"]["faults"]])


class TheDeterministicChecks(unittest.TestCase):
    def setUp(self):
        self.srcs, self.meta = world()

    def clip(self, key, slot="support_1"):
        return PL.resolve(two(key), self.srcs, self.meta)

    def test_opener_rules_apply_to_the_opener_only(self):
        c = PL.resolve({"source_id": "A", "w0": self.srcs["A"].sentences[2][0], "w1": self.srcs["A"].sentences[2][1]},
                       self.srcs, self.meta)                     # "And that is what everyone is watching now."
        self.assertEqual({f["check"] for f in CK.clip_rules("opener", c, NOW, [])} & {"O_KEYWORD", "O_OPENING_WORD"},
                         {"O_KEYWORD", "O_OPENING_WORD"})
        self.assertFalse({f["check"] for f in CK.clip_rules("support_1", c, NOW, [])} &
                         {"O_KEYWORD", "O_OPENING_WORD", "O_STATEMENT"})

    def test_age_reuse_sponsor_attribution(self):
        old = "2026-11-25T13:00:00+00:00"                        # 13 h before NOW
        srcs, meta = world(old)
        c = PL.resolve(two("B"), srcs, meta)
        self.assertIn("C_AGE", [f["check"] for f in CK.clip_rules("support_1", c, NOW, [])])
        c = self.clip("B")
        self.assertIn("C_REUSE", [f["check"] for f in CK.clip_rules(
            "support_1", c, NOW, [{"video_id": "vidB", "start": c["start"] + 1, "end": c["end"] + 5}])])
        for t, check in (("Use code PULSE for ten percent off your first order today.", "C_SPONSOR"),
                         ("He tweeted that the bottom is in and buyers are back.", "C_ATTRIBUTION")):
            self.assertIn(check, [f["check"] for f in CK.clip_rules("support_1", dict(c, text=t), NOW, [])])
        named = dict(c, text="Michael Saylor posted that the bottom is in for this cycle.")
        self.assertNotIn("C_ATTRIBUTION", [f["check"] for f in CK.clip_rules("support_1", named, NOW, [])])

    def test_three_channels_thirty_seconds_and_the_runtime_with_every_line(self):
        play = [("opener", self.clip("A")), ("support_1", self.clip("E")), ("support_2", self.clip("C"))]
        lines = [{"slot": "signoff", "text": "Clips today from Alpha and Gamma.", "seconds": 4.0,
                  "basis": "estimated"}]
        f = CK.package_rules(play, lines, CK.runtime_of(play, lines))
        self.assertIn("P_CHANNELS", [x["check"] for x in f])     # A and E are one channel
        short = [(s, dict(c, duration=8.0)) for s, c in play]
        self.assertIn("P_CLIPS_S", [x["check"] for x in CK.package_rules(short, lines, CK.runtime_of(short, lines))])
        long = lines + [{"slot": "closing", "text": CLOSING, "seconds": 16.0, "basis": "measured"}]
        self.assertIn("P_RUNTIME", [x["check"] for x in CK.package_rules(play, long, CK.runtime_of(play, long))])


class TheDirectorContract(unittest.TestCase):
    def reply(self):
        p = plan(("DIRECT", "OPTIONAL_BRIDGE"), (None, BRIDGE))
        return {"development": p["development"], "why_it_matters": p["why_it_matters"],
                "closing_line": p["closing_line"], "order": p["order"], "transitions": p["transitions"],
                "slots": [dict(slot=k, **v) for k, v in p["slots"].items()]}

    def test_a_whole_reply_validates(self):
        self.assertEqual(D.validate(self.reply(), set(TEXTS))["order"], ["opener", "support_1", "support_2"])

    def test_harmless_variations_are_accepted(self):
        r = self.reply()
        r["slots"][0]["clip"]["w1"] = float(r["slots"][0]["clip"]["w1"])
        r["transitions"][0]["state"] = " direct "
        r["slots"][1].pop("alternates")
        self.assertEqual(D.validate(r, set(TEXTS))["transitions"][0]["state"], "DIRECT")

    def test_every_defect_is_a_plan_failure(self):
        cases = {
            "unknown source": lambda r: r["slots"][0]["clip"].update(source_id="ZZZ"),
            "w0 99 > w1 1": lambda r: r["slots"][1]["clip"].update(w0=99, w1=1),
            "must be integers": lambda r: r["slots"][1]["clip"].update(w0="3"),
            "missing ['support_2']": lambda r: r["slots"].pop(2),
            "the opener must play first": lambda r: r.update(order=["support_1", "opener", "support_2"]),
            "DIRECT carries no host line": lambda r: r["transitions"][0].update(vo="Something else."),
            "needs its host line": lambda r: r["transitions"][1].update(vo=None),
            "unknown key(s) ['notes']": lambda r: r.update(notes="x"),
            "unknown state": lambda r: r["transitions"][1].update(state="BRIDGE"),
            "does not join": lambda r: r["transitions"][1].update(to="opener"),
            "a list of at most 2": lambda r: r["slots"][0].update(alternates=[two("B")] * 3),
            "closing_line: a non-empty string": lambda r: r.update(closing_line="  "),
        }
        for want, mutate in cases.items():
            r = self.reply()
            mutate(r)
            with self.assertRaises(D.PlanInvalid, msg=want) as e:
                D.validate(r, set(TEXTS))
            self.assertTrue(any(want in f for f in e.exception.faults), (want, e.exception.faults))

    def test_the_paid_director_is_wired_but_never_called_here(self):
        with self.assertRaises(PermissionError):
            D.PaidDirector(router=object())

    def test_the_local_model_answers_only_inside_its_session(self):
        from pathc.local_model import LocalModel
        with self.assertRaises(RuntimeError):
            LocalModel(cache_dir=tempfile.mkdtemp()).ask("x", 10)


class TheCombineRule(unittest.TestCase):
    def test_pending_or_unanswered_is_never_a_pass(self):
        P, F, U = V.st(V.PASS), V.st(V.FAIL), V.st(V.UNMEASURED)
        self.assertEqual(V.combine([P, P, P]), V.PASS)
        self.assertEqual(V.combine([P, U, P]), V.UNMEASURED)
        self.assertEqual(V.combine([P, U, F]), V.FAIL)
        self.assertEqual(V.combine([]), V.UNMEASURED)
        self.assertEqual(V.combine([P, V.st("PENDING")]), V.UNMEASURED)


class TheStoryPick(unittest.TestCase):
    def test_a_thin_or_stale_story_is_no_eligible_story_and_the_first_eligible_wins(self):
        srcs, _ = world()
        ms = [{"moment_id": k * 3, "source_key": k, "channel_id": srcs[k].channel_id, "video_id": srcs[k].video_id,
               "published_at": FRESH, "start": 100.0, "end": 111.0, "duration_s": 11.0} for k in "ABCD"]
        stories = [{"story_id": "S-thin", "headline": "two channels", "moment_ids": ["AAA", "BBB"]},
                   {"story_id": "S-ok", "headline": "three channels", "moment_ids": ["AAA", "BBB", "CCC", "DDD"]}]
        story, rows = POOL.pick_story(stories, ms, srcs, NOW, [])
        self.assertEqual(story["story_id"], "S-ok")
        self.assertIn("2 channel(s) < 3", rows[0]["why"])
        self.assertIsNone(POOL.pick_story(stories[:1], ms, srcs, NOW, [])[0])          # thin: NO_ELIGIBLE_STORY
        stale = [dict(m, published_at="2026-11-25T10:00:00+00:00") for m in ms]        # 16 h before NOW
        self.assertIsNone(POOL.pick_story(stories, stale, srcs, NOW, [])[0])
        used = [{"video_id": "vidC", "start": 105.0, "end": 106.0}, {"video_id": "vidD", "start": 100.0, "end": 101.0}]
        self.assertIsNone(POOL.pick_story(stories, ms, srcs, NOW, used)[0])             # delivered spans never reused


class TheOutcomeLine(unittest.TestCase):
    def test_one_line_in_the_existing_format(self):
        import outcomes as O
        r = {"outcome": "INDETERMINATE", "stage": "clips", "gate": "no answer", "why": "no answer",
             "yield": {s: {"entered": 1, "refused": 0} for s in B.STAGES}}
        line = B.outcome_line("ledger_20261126_021125", 173, {"headline": "h", "story_id": "S-1"}, r)
        for k in ("time", "build", "run", "story", "story_id", "side", "dollars", "pin", "backfilled", "note", "yield",
                  "outcome", "stage", "gate", "clip", "model", "detail"):
            self.assertIn(k, line)
        self.assertIn(line["outcome"], O.KINDS)
        path = os.path.join(tempfile.mkdtemp(), "outcomes.jsonl")
        self.assertTrue(O.write_once(line, path))
        self.assertFalse(O.write_once(line, path))                # exactly one a run
        with open(path) as f:
            self.assertEqual(json.loads(f.readline())["path"], "C")


if __name__ == "__main__":
    unittest.main()
