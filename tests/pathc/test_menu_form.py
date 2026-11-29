"""STEP 7: the candidate menu (pathc/menu.py), the fixed slot form (pathc/form.py), the ONE corrective round, and the
must-fail for an out-of-menu id. Synthetic word-timed sources (test_pathc's world: 0.4 s a word); every model is a
scripted stand-in; sockets blocked (conftest)."""
import contextlib
import copy
import json
import os
import tempfile
import unittest

import eligibility as E
from pathc import build as B
from pathc import director as D
from pathc import form as F
from pathc import menu as MN
from pathc import plan as PL

import test_pathc as T


def moment(key, k0, k1, mid=None, published=T.FRESH):
    s = T.source(key)
    a, b = s.sentences[k0][0], s.sentences[k1][1]
    return {"moment_id": mid or f"m{key}{k0}{k1}", "source_key": key, "video_id": s.video_id,
            "channel_id": s.channel_id, "channel_name": s.channel_name, "published_at": published,
            "sentences": [k0, k1], "words": [a, b], "start": s.tokens[a]["start"], "end": s.tokens[b]["end"]}


def the_menu(ms=None, delivered=(), views=None, pictures=None):
    srcs, meta = T.world()
    ms = ms if ms is not None else [moment(k, 0, 0) for k in "ABCDEF"]
    return MN.build_menu(ms, srcs, meta, T.NOW, list(delivered), views, pictures), srcs, meta


def ids_by_channel(menu):
    """The FIRST candidate of each channel (channel Alpha holds A and E; A names Bitcoin)."""
    out = {}
    for c in menu["candidates"]:
        out.setdefault(c["channel"], c["id"])
    return out


def form(menu, opener="Alpha", sup=("Beta", "Gamma"), joins=("DIRECT",), lines=(None,), closing=T.CLOSING):
    by = ids_by_channel(menu)
    supporting = [{"id": by[sup[0]], "alternates": []}]
    for ch, st, ln in zip(sup[1:], joins, lines):
        supporting.append({"id": by[ch], "join": {"state": st, "line": ln}, "alternates": []})
    return {"development": "Bitcoin fell after a hot report.", "why_it_matters": "Holders weigh the next move.",
            "opener": {"id": by[opener], "alternates": []}, "supporting": supporting, "closing_line": closing}


class TheMenu(unittest.TestCase):
    def test_candidates_are_8_to_25_s_whole_sentences_with_stable_ids(self):
        m1, srcs, _ = the_menu()
        m2, _, _ = the_menu()
        self.assertEqual([(c["id"], c["source_id"], c["w0"], c["w1"]) for c in m1["candidates"]],
                         [(c["id"], c["source_id"], c["w0"], c["w1"]) for c in m2["candidates"]])
        self.assertEqual([c["id"] for c in m1["candidates"]], [f"C{i:02d}" for i in range(1, 7)])
        self.assertEqual([c["channel"] for c in m1["candidates"]],
                         sorted((c["channel"] for c in m1["candidates"]), key=str.lower))
        for c in m1["candidates"]:
            self.assertTrue(MN.MIN_S <= c["duration"] <= MN.MAX_S, c)
            s = srcs[c["source_id"]]
            self.assertIn(c["w0"], [a for a, _ in s.sentences])               # starts a sentence
            self.assertIn(c["w1"], [b for _, b in s.sentences])               # ends one
            self.assertEqual(c["snapped"], [])
        self.assertEqual(m1["candidates"][0]["k1"], 1)                        # one 4.6 s sentence grew to two

    def test_a_moment_with_no_8_to_25_s_span_is_dropped_and_counted(self):
        srcs, meta = T.world()
        one = T.source("A")
        one = E.Source(one.video_id, one.channel_id, one.channel_name, one.published_at, "x", "whisper_words_punct",
                       one.tokens[:12], timing="word", file_head=True, vod=True)      # one 4.6 s sentence, nothing more
        srcs["A"] = one
        menu = MN.build_menu([moment("A", 0, 0)], srcs, meta, T.NOW)
        self.assertEqual(menu["candidates"], [])
        self.assertEqual(menu["removed"], {"no 8-25 s whole-sentence span": 1})

    def test_the_free_flags_and_the_opener_prefilter(self):
        menu, _, _ = the_menu([moment("A", 0, 0), moment("A", 1, 2, mid="and"), moment("B", 0, 0)])
        by = {c["moment_id"]: c for c in menu["candidates"]}
        self.assertIn("names Bitcoin", by["mA00"]["flags"])
        self.assertTrue(by["mA00"]["opener_ok"])
        self.assertIn("does not name Bitcoin", by["mB00"]["flags"])
        self.assertFalse(by["mB00"]["opener_ok"])                             # O_KEYWORD, opener only
        self.assertEqual(menu["opener_ids"], [by["mA00"]["id"]])

    def test_hard_rules_remove_and_count_each_reason(self):
        old = "2026-11-25T10:00:00+00:00"                                     # 16 h before NOW: video B is stale
        srcs = {k: T.source(k, old if k == "B" else T.FRESH) for k in T.TEXTS}
        meta = {k: {"video_id": x.video_id, "channel_id": x.channel_id, "channel": x.channel_name,
                    "published_at": x.published_at} for k, x in srcs.items()}
        ms = [moment(k, 0, 0, published=old if k == "B" else T.FRESH) for k in "ABCDEF"]
        c_span = T.source("C")
        menu = MN.build_menu(ms, srcs, meta, T.NOW, [{"video_id": "vidC", "start": c_span.tokens[0]["start"] + 1,
                                                      "end": c_span.tokens[0]["start"] + 2}],
                             {"mD00": {"view": "ad_read"}}, [("vidE", 0.0, 9999.0, "ruling 93: a ticker")])
        self.assertEqual(menu["removed"], {"the 12 h rule (C_AGE)": 1, "never reused (C_REUSE)": 1,
                                           "a known ad marker": 1, "a recorded picture ruling": 1})
        self.assertEqual(sorted(c["channel"] for c in menu["candidates"]), ["Alpha", "Epsilon"])


class TheRecordedInputs(unittest.TestCase):
    """The free recorded inputs: a variant id ('~trim', '~heard') belongs to its parent; a block removes on any overlap;
    "picture checked" needs an OK ruling covering the WHOLE span; an ad read on any variant marks the parent."""

    def write(self, d, name, obj):
        path = os.path.join(d, name)
        with open(path, "w") as f:
            json.dump(obj, f)
        return path

    def test_variants_map_to_their_parent_and_the_rulings_apply(self):
        import visual_pin as VP
        ms = [moment(k, 0, 0) for k in "ABCDEF"]
        srcs, meta = T.world()
        base, _, _ = the_menu(ms)
        span = {c["moment_id"]: (c["start"], c["end"]) for c in base["candidates"]}
        ok_rec = {"version": VP.VERSION, "measured": True}
        blocked = dict(ok_rec, test_block=True)

        def layout_block(cur):                                  # the records come back from the file: match a field
            return "ruling 93: a lower third" if cur.get("test_block") else None
        a0, a1 = span["mA00"]
        b0, b1 = span["mB00"]
        c0, c1 = span["mC00"]
        vis = {f"mA00~trim:{a0 - 1:.3f}-{a1 + 1:.3f}:{VP.VERSION}:x": ok_rec,           # covers A's whole span
               f"mB00~heard:{b0 + 1:.3f}-{b0 + 2:.3f}:{VP.VERSION}:y": blocked,         # overlaps B: removes it
               f"mC00:{c0 + 1:.3f}-{c1 - 1:.3f}:{VP.VERSION}:z": ok_rec,                # covers part of C only
               f"mD00:{c0:.3f}-{c1:.3f}:visual-3:w": {"version": "visual-3", "measured": True}}   # old: no ruling
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "VISUAL_CACHE.json", vis)
            self.write(d, "step_a.json", {"mE00:rules": {"view": "own"}, "mE00~trim:rules": {"view": "ad_read"}})
            orig_cur, orig_block = VP.current, VP.layout_block
            VP.current, VP.layout_block = (lambda rec: rec), layout_block
            try:
                views, pics = MN.load_recorded(d, d, ms)
            finally:
                VP.current, VP.layout_block = orig_cur, orig_block
        self.assertEqual(views["mE00"]["view"], "ad_read")
        self.assertEqual(sorted(v for v, *_ in pics), ["vidA", "vidB", "vidC"])
        menu = MN.build_menu(ms, srcs, meta, T.NOW, [], views, pics)
        by = {c["moment_id"]: c for c in menu["candidates"]}
        self.assertEqual(menu["removed"], {"a recorded picture ruling": 1, "a known ad marker": 1})
        self.assertNotIn("mB00", by)
        self.assertNotIn("mE00", by)
        self.assertIn("picture checked", by["mA00"]["flags"])
        self.assertNotIn("picture checked", by["mC00"]["flags"])
        self.assertNotIn("picture checked", by["mD00"]["flags"])

    def test_the_opener_prefilter_is_the_binding_rule_code(self):
        menu, _, _ = the_menu()
        for c in menu["candidates"]:
            o = [f for f in __import__("pathc.checks", fromlist=["x"]).clip_rules("opener", c, T.NOW, [])
                 if f["check"].startswith("O_")]
            self.assertEqual(c["opener_ok"], not o, c["id"])
            self.assertEqual(c["id"] in menu["opener_ids"], not o, c["id"])


class TheBuildStep(unittest.TestCase):
    """build.direct: the menu, the form, the one correction and the record, as build.main runs them."""

    def run_direct(self, replies=None, model_factory=None, ms=None):
        srcs, _ = T.world()
        ms = ms if ms is not None else [moment(k, 0, 0) for k in "ABCDEF"]
        p = {"moments": ms, "delivered": []}
        story = {"story_id": "S-0000aaaa-1", "headline": "Bitcoin falls", "moment_ids": [m["moment_id"] for m in ms]}
        record, result = {}, {"yield": {st: {"entered": 0, "refused": 0} for st in B.STAGES}}
        d = tempfile.mkdtemp()
        director = "local"
        if replies is not None:
            director = "recorded:" + os.path.join(d, "replies.json")
            with open(director.split(":", 1)[1], "w") as f:
                json.dump({"replies": replies}, f)
        try:
            out = B.direct(story, p, srcs, T.NOW, d, director, d, d, record, result, lambda *_: None,
                           registry=T.REG, model_factory=model_factory)
            return out, None, record, result, d
        except B.Abstain as e:
            return None, e, record, result, d

    def menu(self):
        return the_menu()[0]

    def test_a_passing_form_is_the_plan_and_every_file_is_written(self):
        out, e, record, result, d = self.run_direct([json.dumps(form(self.menu()))])
        self.assertIsNone(e)
        self.assertEqual(record["director"]["status"], "VALID")
        self.assertEqual(record["director"]["calls"], 1)
        self.assertEqual(record["menu"]["size"], 6)
        self.assertEqual(sorted(os.listdir(d)), ["DIRECTOR_PROMPT.txt", "MENU.txt", "PLAN.json", "replies.json"])
        self.assertEqual(len(out[0]["transitions"]), len(out[0]["order"]) - 1)
        self.assertEqual(result["yield"]["director"], {"entered": 1, "refused": 0})

    def test_a_form_still_failing_after_its_correction_is_hard_rejected_at_the_director(self):
        over = json.dumps(form(self.menu(), joins=("REQUIRED_BRIDGE",), lines=(T.BRIDGE,)))
        out, e, record, result, _ = self.run_direct([over, over])
        self.assertIsNotNone(e)
        self.assertEqual(B.classify(e), ("HARD_REJECTED", "director"))
        import outcomes as O
        self.assertEqual(O.plain_note("HARD_REJECTED", B.NOTE_STAGE[e.stage]),
                         "Our director's plan still broke the video's rules after one correction, so the build stopped.")
        self.assertEqual(record["director"]["rounds"]["calls"], 2)
        self.assertEqual([[f["check"] for f in r] for r in record["director"]["rounds"]["faults"]],
                         [["R4_ROOM"], ["R4_ROOM"]])
        self.assertTrue(record["director"]["fallback"].startswith("not called"))
        self.assertEqual(result["yield"]["director"], {"entered": 1, "refused": 1})

    def test_a_malformed_form_is_indeterminate_at_the_director(self):
        bad = form(self.menu())
        bad["supporting"][0]["id"] = "C99"
        out, e, record, _, _ = self.run_direct([json.dumps(bad)])
        self.assertEqual(B.classify(e), ("INDETERMINATE", "director"))
        self.assertEqual(record["director"]["status"], "PLAN FAILURE (a malformed form)")
        self.assertEqual(record["director"]["rounds"]["calls"], 1)

    def test_a_menu_without_three_channels_stops_at_the_pool(self):
        out, e, record, _, _ = self.run_direct([], ms=[moment("A", 0, 0), moment("B", 0, 0)])
        self.assertEqual(e.stage, "pool")
        self.assertEqual(record["menu"]["channels"], 2)

    def test_the_local_model_evidence_is_recorded_on_a_failed_plan(self):
        over = json.dumps(form(self.menu(), joins=("REQUIRED_BRIDGE",), lines=(T.BRIDGE,)))

        class Stub:
            def __init__(self, log=None):
                self.evidence, self.calls, self.hits, self.replies = [], 0, 0, [over, over]

            @contextlib.contextmanager
            def session(self):
                self.evidence.append({"lease": "taken"})
                try:
                    yield self
                finally:
                    self.evidence.append({"release_all": "done"})

            def ask_messages(self, messages, max_tokens, seed=7):
                self.calls += 1
                return self.replies.pop(0)
        out, e, record, _, _ = self.run_direct(model_factory=Stub)
        self.assertEqual(B.classify(e), ("HARD_REJECTED", "director"))
        self.assertEqual(record.get("local_model"), {"evidence": [{"lease": "taken"}, {"release_all": "done"}],
                                                     "calls": 2, "cache_hits": 0})


class TheForm(unittest.TestCase):
    def test_software_builds_the_transitions_from_the_form(self):
        menu, _, _ = the_menu()
        f = form(menu, sup=("Beta", "Gamma", "Delta"), joins=("OPTIONAL_BRIDGE", "DIRECT"), lines=(T.BRIDGE, None))
        plan = F.validate_form(f, menu)
        self.assertEqual(plan["order"], ["opener", "support_1", "support_2", "support_3"])
        self.assertEqual([(t["from"], t["to"], t["state"]) for t in plan["transitions"]],
                         [("opener", "support_1", "DIRECT"), ("support_1", "support_2", "OPTIONAL_BRIDGE"),
                          ("support_2", "support_3", "DIRECT")])
        self.assertEqual(len(plan["transitions"]), len(plan["order"]) - 1)
        self.assertEqual(plan["slots"]["support_2"]["clip"],
                         {k: menu["by_id"][ids_by_channel(menu)["Gamma"]][k] for k in ("source_id", "w0", "w1")})

    def test_must_fail_an_out_of_menu_id_is_a_failed_plan(self):
        """MUST-FAIL: an id the menu does not hold (or a source id, or a span) never becomes a clip."""
        menu, _, _ = the_menu()
        for bad in ("C99", "A", "vidA@100.0-120.0", "c01 extra"):
            f = form(menu)
            f["supporting"][1]["id"] = bad
            with self.assertRaises(F.FormInvalid, msg=bad) as e:
                F.validate_form(f, menu)
            self.assertTrue(any("is not a menu id" in x for x in e.exception.faults), e.exception.faults)
        f = form(menu)
        f["opener"]["alternates"] = ["C42"]
        with self.assertRaises(F.FormInvalid):
            F.validate_form(f, menu)

    def test_every_structural_defect_is_a_failed_plan(self):
        menu, _, _ = the_menu()
        cases = {
            "unknown state": lambda f: f["supporting"][1]["join"].update(state="BRIDGE"),
            "unknown key(s) ['join']": lambda f: f["supporting"][0].update(join={"state": "DIRECT", "line": None}),
            "exactly {state, line} is required": lambda f: f["supporting"][1].update(join="DIRECT"),
            "a list of at most 3 picks": lambda f: f.update(supporting="C02"),
            "unknown key(s) ['notes']": lambda f: f.update(notes="x"),
            "missing key(s) ['closing_line']": lambda f: f.pop("closing_line"),
        }
        for want, mutate in cases.items():
            f = form(menu)
            mutate(f)
            with self.assertRaises(F.FormInvalid, msg=want) as e:
                F.validate_form(f, menu)
            self.assertTrue(any(want in x for x in e.exception.faults), (want, e.exception.faults))
        f = form(menu, sup=("Beta", "Gamma", "Delta", "Epsilon"), joins=("DIRECT",) * 3, lines=(None,) * 3)
        with self.assertRaises(F.FormInvalid):
            F.validate_form(f, menu)

    def test_a_rule_fault_goes_to_the_corrective_round_not_to_a_failed_plan(self):
        menu, _, _ = the_menu()
        by = ids_by_channel(menu)
        cases = {
            "F_OPENER": lambda f: f["opener"].update(id=by["Beta"]),
            "F_OTHER_CHANNEL": lambda f: f["supporting"][0].update(                # E: the opener A's channel
                id=[c["id"] for c in menu["candidates"] if c["channel"] == "Alpha"][-1]),
            "F_TWICE": lambda f: f["supporting"][1].update(id=f["supporting"][0]["id"]),
            "F_LINE_STATE": lambda f: f["supporting"][1]["join"].update(line="A line."),
            "F_JOIN": lambda f: f["supporting"][1].pop("join"),                  # STEP 9: a missing join
        }
        for code, mutate in cases.items():
            f = form(menu)
            mutate(f)
            plan = F.validate_form(f, menu)                                  # not a failed plan
            self.assertIn(code, [x["check"] for x in plan["rule_faults"]], code)
            self.assertIn(code, [x["check"] for x in F.plan_check(plan, menu, T.NOW, [], T.REG)], code)

    def test_an_alternate_its_slot_cannot_use_is_dropped_and_recorded(self):
        menu, _, _ = the_menu()
        by = ids_by_channel(menu)
        f = form(menu)
        f["opener"]["alternates"] = [by["Beta"]]                             # Beta does not name Bitcoin
        plan = F.validate_form(f, menu)
        self.assertEqual(plan["alternate_ids"]["opener"], [])
        self.assertTrue(any("dropped" in x for x in plan["dropped_alternates"]))
        self.assertEqual(plan["rule_faults"], [])


class TheShapes(unittest.TestCase):
    """STEP 9 (the owner's 29 Nov revision): 1 to 3 supporting clips; two channels = opener + 1 supporting; a
    single-channel edition (0 or 1 supporting clip from the opener's channel) ONLY when no two-channel line-up passes;
    the 30 s floor on the finished length (clips + host lines)."""

    def menu_of(self, ms):
        srcs, meta = T.world()
        menu = MN.build_menu(ms, srcs, meta, T.NOW, [])
        menu["edition"] = F.edition(menu, T.NOW, [], T.REG, clips_floor=False)
        return menu

    def form_ids(self, menu, opener, sup, closing=T.CLOSING):
        supporting = [{"id": sup[0], "alternates": []}] if sup else []
        supporting += [{"id": i, "join": {"state": "DIRECT", "line": None}, "alternates": []} for i in sup[1:]]
        return {"development": "Bitcoin fell after a hot report.", "why_it_matters": "Holders weigh the next move.",
                "opener": {"id": opener, "alternates": []}, "supporting": supporting, "closing_line": closing}

    def faults(self, menu, f):
        plan = F.validate_form(f, menu)
        return {x["check"] for x in F.plan_check(plan, menu, T.NOW, [], T.REG)}, plan

    def test_two_channels_opener_plus_one_supporting_is_a_valid_plan(self):
        menu = self.menu_of([moment("A", 0, 2), moment("B", 0, 1)])
        self.assertEqual(menu["edition"]["min_channels"], 2)
        codes, plan = self.faults(menu, self.form_ids(menu, "C01", ["C02"]))
        self.assertEqual(codes, set())
        self.assertEqual(plan["order"], ["opener", "support_1"])
        self.assertEqual([t["state"] for t in plan["transitions"]], ["DIRECT"])

    def test_a_single_channel_edition_when_no_two_channel_line_up_passes(self):
        menu = self.menu_of([moment("A", 0, 2), moment("E", 0, 1)])          # A and E: both Alpha
        self.assertEqual(menu["edition"]["min_channels"], 1)
        codes, plan = self.faults(menu, self.form_ids(menu, "C01", ["C02"]))     # opener + 1 from its own channel
        self.assertEqual(codes, set())
        codes, plan = self.faults(menu, self.form_ids(menu, "C01", []))          # the opener alone: a valid SHAPE
        self.assertNotIn("F_SHAPE", codes)                                        # (13.5 s: under 30 s finished)
        self.assertEqual((plan["order"], plan["transitions"]), (["opener"], []))
        self.assertIn("P_RUNTIME", codes)
        codes, _ = self.faults(menu, self.form_ids(menu, "C01", ["C02", "C02"]))
        self.assertIn("F_SHAPE", codes)                                           # a single edition takes 0 or 1

    def test_must_fail_a_single_channel_shape_when_a_two_channel_plan_passes(self):
        """MUST-FAIL: with a passing two-channel line-up on the menu, the opener alone, or the opener plus a clip
        from its own channel, is refused (F_SHAPE / F_OTHER_CHANNEL), never planned."""
        menu = self.menu_of([moment("A", 0, 2), moment("B", 0, 1), moment("E", 0, 1)])
        self.assertEqual(menu["edition"]["min_channels"], 2)
        alpha2 = next(c["id"] for c in menu["candidates"] if c["channel"] == "Alpha" and c["id"] != "C01")
        self.assertIn("F_SHAPE", self.faults(menu, self.form_ids(menu, "C01", []))[0])
        self.assertIn("F_OTHER_CHANNEL", self.faults(menu, self.form_ids(menu, "C01", [alpha2]))[0])
        with self.assertRaises(F.FormInvalid):                                   # more than three: a failed plan
            F.validate_form(self.form_ids(menu, "C01", ["C03", "C03", "C03", "C03"]), menu)

    def test_a_single_channel_edition_refuses_a_clip_from_another_channel(self):
        menu = self.menu_of([moment("A", 0, 2), moment("B", 0, 1), moment("E", 0, 1)])
        menu["edition"] = dict(menu["edition"], min_channels=1)                  # the edition as single (the shape)
        beta = next(c["id"] for c in menu["candidates"] if c["channel"] == "Beta")
        plan = F.validate_form(self.form_ids(menu, "C01", [beta]), menu)
        self.assertIn("F_SAME_CHANNEL", [x["check"] for x in plan["rule_faults"]])

    def test_the_edition_prefers_three_channels_and_none_without_a_passing_line_up(self):
        menu = self.menu_of([moment(k, 0, 0) for k in "ABCDEF"])
        self.assertEqual(menu["edition"]["min_channels"], 3)
        self.assertEqual(len({menu["by_id"][i]["channel_id"] for i in menu["edition"]["example"]}), 3)
        self.assertIsNone(self.menu_of([moment("A", 0, 2)])["edition"]["min_channels"])   # 13.5 s: nothing fits

    def test_the_budget_told_up_front_matches_the_checks(self):
        """The clips' total the prompt states (lo-hi) is where P_RUNTIME changes, for the closing lines it allows."""
        menu = self.menu_of([moment("A", 0, 2), moment("B", 0, 1)])
        b = F.budget(menu)
        long_line = "Watch whether buyers come back before the next big policy decision lands here."   # 14 words
        for total, line, want in ((b["hi"] + 0.6, long_line, True), (b["hi"] - 0.6, long_line, False),
                                  (b["lo"] - 0.6, T.CLOSING, True), (b["lo"] + 0.6, T.CLOSING, False)):
            m = copy.deepcopy(menu)
            m["by_id"]["C01"]["duration"], m["by_id"]["C02"]["duration"] = total - 10.0, 10.0
            codes, _ = self.faults(m, self.form_ids(m, "C01", ["C02"], closing=line))
            self.assertEqual("P_RUNTIME" in codes, want, (total, line, codes))


class Scripted:
    def __init__(self, replies):
        self.replies, self.asked = list(replies), []

    def ask_messages(self, messages, max_tokens, seed=7):
        self.asked.append(copy.deepcopy(messages))
        return self.replies.pop(0)


class TheCorrectiveRound(unittest.TestCase):
    def setUp(self):
        self.menu, _, _ = the_menu()

    def check(self, plan):
        return F.plan_check(plan, self.menu, T.NOW, [], T.REG)

    def test_a_form_that_passes_is_asked_once(self):
        c = Scripted([json.dumps(form(self.menu))])
        plan, rec = F.MenuDirector(c).plan("P", self.menu, self.check)
        self.assertEqual((rec["calls"], len(c.asked)), (1, 1))
        self.assertEqual(rec["faults"], [[]])

    def test_a_failed_check_goes_back_once_with_its_exact_text_and_the_correction_passes(self):
        over = form(self.menu, joins=("REQUIRED_BRIDGE",), lines=(T.BRIDGE,))    # a bridge AND the closing line:
        c = Scripted([json.dumps(over), json.dumps(form(self.menu))])            # two lines, room for one (R4)
        plan, rec = F.MenuDirector(c).plan("P", self.menu, self.check)
        self.assertEqual(rec["calls"], 2)
        fb = c.asked[1][-1]["content"]
        self.assertIn("R4_ROOM", fb)
        self.assertIn("room for 1", fb)
        self.assertEqual([m["role"] for m in c.asked[1]], ["user", "assistant", "user"])
        self.assertEqual(plan["transitions"][1]["state"], "DIRECT")

    def test_a_second_failure_fails_the_plan_and_there_is_never_a_third_call(self):
        over = json.dumps(form(self.menu, joins=("REQUIRED_BRIDGE",), lines=(T.BRIDGE,)))
        c = Scripted([over, over, over])
        with self.assertRaises(D.PlanInvalid) as e:
            F.MenuDirector(c).plan("P", self.menu, self.check)
        self.assertEqual(len(c.asked), 2)
        self.assertTrue(any("R4_ROOM" in x for x in e.exception.faults))

    def test_a_malformed_form_is_a_failed_plan_with_no_correction(self):
        bad = form(self.menu)
        bad["opener"]["id"] = "C77"
        c = Scripted([json.dumps(bad), json.dumps(form(self.menu))])
        with self.assertRaises(F.FormInvalid):
            F.MenuDirector(c).plan("P", self.menu, self.check)
        self.assertEqual(len(c.asked), 1)

    def test_the_checks_are_the_deterministic_ones(self):
        """Length, channels, 30-45 s with the lines, R4: a short-clips form fails P_CLIPS_S."""
        plan = F.validate_form(form(self.menu), self.menu)
        self.assertEqual(self.check(plan), [])
        short = copy.deepcopy(self.menu)
        for c in short["candidates"]:
            c["duration"] = 8.0
        codes = {f["check"] for f in F.plan_check(F.validate_form(form(short), short), short, T.NOW, [], T.REG)}
        self.assertIn("P_CLIPS_S", codes)


if __name__ == "__main__":
    unittest.main()
