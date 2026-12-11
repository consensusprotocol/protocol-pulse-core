#!/usr/bin/env python3
"""THE BANK (the execution owner's order of 11 Dec 2026 03:00 ET, items 1 and 4), offline: every per-clip check on ONE
clip, cheapest first, the clip stopped at its first refusal with nothing costlier asked; an opener refused as an opener
still banked as a support when it is free to support; money checked before every paid step (NOT_ASKED, never a
refusal); and ITEM 4: the readers that already read recorded verdicts take the bank's answers as evidence with nothing
changed in them (fair_replay.evidence, episode.alone_answers, seal_manifest.recorded_caches). The checks' own
functions are stubbed here (each is tested where it lives); what is tested is the bank's order and its record."""
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1.tools import bank as B  # noqa: E402
from m1 import episode as EP  # noqa: E402
from m1 import seal_manifest as SM  # noqa: E402
from m1.tools import fair_replay as FR  # noqa: E402

PK = SM.PK
OPENER = {"moment_id": "aaaa1111", "video_id": "vidA", "start": 3.0, "end": 8.0, "text": "Nobody has cracked a key.",
          "channel_name": "Simply Bitcoin", "published_at": "2026-12-11T02:58:00+00:00"}
SUPPORT = {"moment_id": "bbbb2222", "video_id": "vidB", "start": 10.0, "end": 26.0, "text": "The code around it is weak.",
           "channel_name": "Coin Bureau", "published_at": "2026-12-09T10:00:00+00:00"}


class Money:
    def __init__(self, stop_at=None):
        self.stop_at, self.asked = stop_at, []

    def why_not(self):
        return "the bank's budget: spent" if self.stop_at is not None and len(self.asked) >= self.stop_at else None

    def used(self):
        return 0.0


class Run:
    """The seal Run's surface the bank uses, with no pool, router or lock behind it."""

    def __init__(self, moments):
        self.by_id = {m["moment_id"]: dict(m) for m in moments}
        self.sources, self.ctx, self.router, self.work_dir = {}, None, object(), "/nonexistent"
        self.caches = {"out_edge": None, "hook": None, "step_a": None, "visual": None}
        self.tru, self.hk, self.exc, self.vcache, self.wv, self.wf = {}, {}, {}, {}, set(), set()
        self.rec = {"lock": []}
        self.free_why = {}

    def free(self, m, role):
        return self.free_why.get((m["moment_id"], role))

    def lock(self, lineup):
        self.rec["lock"].append({"lineup": [m["moment_id"] for m in lineup],
                                 "segments": [{"verdict": "pass"} for _ in lineup]})
        return {i: {"verdict": "pass"} for i in range(len(lineup))}, {"ok": True}

    def recorded_visual(self, m):
        return None


class Calls:
    """Every paid check stubbed; `calls` is the order they were asked in. answers: {check: value} overrides."""

    def __init__(self, money, **answers):
        self.calls, self.money, self.a = [], money, answers

    def note(self, what):
        self.calls.append(what)
        self.money.asked.append(what)

    def patches(self):
        a = self.a

        def truth_for(router, m, wd, cache):
            self.note(("second listen", m["moment_id"]))
            return a.get("truth", {"ok": True, "edges": {"cuttable": True}})

        def oe_pool(router, ms, sources, ctx, cache_path=None, log=None, recover=True):
            self.note(("out edge", ms[0]["moment_id"]))
            return a.get("oe", ([ms[0]], {"complete": [ms[0]["moment_id"]]}))

        def onset(m, sources, wd, cache):
            return {"pass": True, "measured": True, "why": "quiet", "lead_ms": 200}

        def ratings(router, ms, ctx, wv, wf, cache=None):
            self.note(("hook bar", ms[0]["moment_id"]))
            return {ms[0]["moment_id"]: {"rating": 4, "why": "stops the scroll"}}, None

        def prescreen(router, ms, *x, **k):
            self.note(("step A alone", ms[0]["moment_id"]))
            return {ms[0]["moment_id"]: {"backend": "heimdall:qwen"}}, {ms[0]["moment_id"]: a.get("step_a", [])}, 0, 0

        def visual_for(router, m, wd, cache):
            self.note(("visual", m["moment_id"]))
            return a.get("visual", {"measured": True, "flags": [], "formats": ["9x16", "16x9"]})

        def exclusion(router, m, sources, cache):
            self.note(("exclusion", m["moment_id"]))
            return {"verdict": "keep", "measured": True, "backend": "heimdall:qwen"}
        import out_edge as OE
        import visual_pin as VP
        return [mock.patch.object(PK, "truth_for", truth_for), mock.patch.object(PK, "lv2_settled", lambda t, v: t),
                mock.patch.object(OE, "pool", oe_pool), mock.patch.object(PK, "hook_onset_for", onset),
                mock.patch.object(PK, "hook_ratings", ratings),
                mock.patch.object(PK, "hook_own", lambda m: {"passes": a.get("hook_passes", True), "rating": 4}),
                mock.patch.object(PK, "can_open", lambda m: a.get("hook_passes", True)),
                mock.patch.object(PK, "prescreen", prescreen), mock.patch.object(PK, "first_bounds", lambda r: {}),
                mock.patch.object(VP, "visual_for", visual_for),
                mock.patch.object(VP, "layout_block", lambda v: v.get("block")),
                mock.patch.object(VP, "hook_block", lambda v: v.get("hook_block")),
                mock.patch.object(PK, "exclusion_for", exclusion)]

    def run(self, fn):
        ps = self.patches()
        for p in ps:
            p.start()
        try:
            return fn()
        finally:
            for p in ps:
                p.stop()


def cands(*ms):
    return [{"id": m["moment_id"], "spec": {"moment_id": m["moment_id"], "text": m["text"]},
             "channel": m["channel_name"], "video": m["video_id"]} for m in ms]


class TheOrder(unittest.TestCase):
    def go(self, money=None, free_why=None, **answers):
        money = money or Money()
        run = Run([OPENER, SUPPORT])
        run.free_why = free_why or {(SUPPORT["moment_id"], "hook"): "not eligible to open"}
        c = Calls(money, **answers)
        out, alive = c.run(lambda: B.bank(run, cands(OPENER, SUPPORT), money, lambda s: None, workers=1))
        return out, c.calls, run

    def test_every_check_cheapest_first_and_both_banked(self):
        out, calls, _ = self.go()
        self.assertEqual([w for w, mid in calls if mid == OPENER["moment_id"]],
                         ["second listen", "out edge", "hook bar", "step A alone", "visual", "exclusion"])
        self.assertEqual([w for w, mid in calls if mid == SUPPORT["moment_id"]],
                         ["second listen", "out edge", "visual", "exclusion"])        # a support's step A: at assembly
        self.assertEqual((out["0.0"]["status"], out["0.0"]["banked"]), ("PASS", ["clip", "hook"]))
        self.assertEqual((out["1.0"]["status"], out["1.0"]["banked"]), ("PASS", ["clip"]))

    def test_a_clip_stops_at_its_first_refusal_with_nothing_costlier_asked(self):
        out, calls, _ = self.go(truth={"ok": True, "edges": {"cuttable": False, "out": {"why": "mid-word"}}})
        self.assertEqual(calls, [("second listen", OPENER["moment_id"]), ("second listen", SUPPORT["moment_id"])])
        self.assertEqual((out["0.0"]["status"], out["0.0"]["stage"]), ("FAIL", "the second listen"))

    def test_an_opener_refused_at_the_hook_bar_is_still_banked_as_a_support(self):
        out, calls, _ = self.go(hook_passes=False)
        self.assertNotIn(("step A alone", OPENER["moment_id"]), calls)         # the opener's own costlier check: no
        self.assertEqual((out["0.0"]["status"], out["0.0"]["banked"]), ("PASS", ["clip"]))
        self.assertEqual(out["0.0"]["checks"]["opener"]["status"], "FAIL")

    def test_an_opener_only_refused_at_step_a_stops_there(self):
        free_why = {(OPENER["moment_id"], "clip"): "no topic", (SUPPORT["moment_id"], "hook"): "not eligible"}
        out, calls, _ = self.go(free_why=free_why, step_a=["HYPOTHETICAL"])
        self.assertNotIn(("visual", OPENER["moment_id"]), calls)
        self.assertEqual((out["0.0"]["status"], out["0.0"]["stage"]), ("FAIL", "step A, first family"))

    def test_a2_an_opener_refused_alone_beyond_the_referent_and_condition_is_refused_in_every_role(self):
        free_why = {(SUPPORT["moment_id"], "hook"): "not eligible"}            # the opener is free in both roles
        out, calls, _ = self.go(free_why=free_why, step_a=["NOT_OWN_SINCERE"])
        self.assertEqual((out["0.0"]["status"], out["0.0"]["stage"], out["0.0"]["banked"]),
                         ("FAIL", "step A, first family", []))
        self.assertNotIn(("visual", OPENER["moment_id"]), calls)                # nothing costlier asked

    def test_a2_an_opener_refused_alone_only_for_a_referent_outside_is_still_banked_as_a_support(self):
        free_why = {(SUPPORT["moment_id"], "hook"): "not eligible"}
        out, calls, _ = self.go(free_why=free_why, step_a=["REFERENT_OUTSIDE"])
        self.assertEqual((out["0.0"]["status"], out["0.0"]["banked"]), ("PASS", ["clip"]))
        self.assertEqual(out["0.0"]["checks"]["opener"]["stage"], "step A, first family")

    def test_a_layout_block_refuses_every_role(self):
        out, _, _ = self.go(visual={"measured": True, "block": "ruling 93: a banner", "formats": ["9x16", "16x9"]})
        self.assertEqual((out["0.0"]["status"], out["0.0"]["stage"], out["0.0"]["banked"]),
                         ("FAIL", "the visual check", []))

    def test_money_stops_before_a_paid_step_never_a_refusal(self):
        out, calls, _ = self.go(money=Money(stop_at=3))
        self.assertEqual(len(calls), 3)
        self.assertIn("NOT_ASKED", {out["0.0"]["status"], out["1.0"]["status"]})
        self.assertTrue(all(x["status"] in ("NOT_ASKED", "PASS", None) or x["stage"] != "the bank" for x in out.values()))

    def test_free_rules_in_both_roles_ask_nothing(self):
        free_why = {(m["moment_id"], r): "the pool's rules" for m in (OPENER, SUPPORT) for r in ("hook", "clip")}
        out, calls, _ = self.go(free_why=free_why)
        self.assertEqual(calls, [])
        self.assertEqual({x["stage"] for x in out.values()}, {"free rules"})


class TheBankUnderA2(unittest.TestCase):
    """BANK.json under A.2 (apply_a2, run by merge): an entry banked as a support whose opener refusal is step A
    judged alone with a code beyond the referent and the condition moves to "refused"; an opener refusal at the hook, or
    for a referent alone, stays banked as a support."""

    def test_apply_a2_moves_only_what_a2_refuses_and_is_idempotent(self):
        def entry(stage, why):
            return {"run": "screen_x", "key": "0.0", "moment_id": "m", "spec": {}, "channel": "c", "video": "v",
                    "at": "t", "roles": ["clip"], "opener_refused": {"status": "FAIL", "stage": stage, "why": why}}
        b = {"banked": {"q": entry("step A, first family", "['NOT_OWN_SINCERE', 'REFERENT_OUTSIDE']"),
                        "h": entry("the hook", "the hook bar: scroll 2 < 3"),
                        "r": entry("step A, first family", "['REFERENT_OUTSIDE', 'CONDITION_OUTSIDE']")},
             "refused": {}}
        self.assertEqual(B.apply_a2(b), ["q"])
        self.assertEqual(sorted(b["banked"]), ["h", "r"])
        self.assertEqual(b["refused"]["q"]["stage"], "step A, first family")
        self.assertEqual(B.apply_a2(b), [])


class TheReadersTakeTheBanksAnswers(unittest.TestCase):
    """ITEM 4: confirmed, nothing changed in the readers; and (the execution owner, 11 Dec 06:20 ET: "make the episode
    mode's screen read the bank") the episode's refusal registry reads the bank's opener refusals too."""

    def test_the_episodes_registry_reads_the_banks_opener_refusals_with_their_scope(self):
        from m1 import owner_rulings as OR
        rule = EP.step_a_rule(None)
        cands = {
            "0.0": {"moment_id": "aaaa1111", "spec": {"moment_id": "aaaa1111", "text": "x"}, "status": "PASS",
                    "banked": ["clip"], "checks": {"opener": {"status": "FAIL", "stage": "the hook",
                                                              "why": "the hook bar: scroll 2 < 3"}}},
            "1.0": {"moment_id": "bbbb2222", "spec": {"moment_id": "bbbb2222", "text": "y"}, "status": "PASS",
                    "banked": ["clip"], "checks": {"step_a_first": {"fails": ["REFERENT_OUTSIDE"], "rule": rule,
                                                                     "ruling_a": OR.RULING_A_ID},
                                                   "opener": {"status": "FAIL", "stage": "step A, first family",
                                                              "why": "['REFERENT_OUTSIDE']"}}},
            "2.0": {"moment_id": "cccc3333", "spec": {"moment_id": "cccc3333", "text": "z"}, "status": "FAIL",
                    "stage": "step A, first family", "banked": [],
                    "checks": {"step_a_first": {"fails": ["NOT_OWN_SINCERE"], "backend": "x", "rule": rule,
                                                "ruling_a": OR.RULING_A_ID}}},
            "3.0": {"moment_id": "dddd4444", "spec": {"moment_id": "dddd4444", "text": "w"}, "status": "PASS",
                    "banked": ["clip", "hook"], "checks": {}}}
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "screen_20261211T080000Z")
            os.makedirs(d)
            with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
                json.dump({"kind": "bank", "now": "2026-12-11T08:00:00+00:00", "run": {"lock": [],
                                                                                   "candidates": cands}}, f)
            got = {(x["cut"], x["check"], x["scope"]) for x in EP.refusals_of(d)}
        self.assertEqual(got, {("aaaa1111", "the hook", "opener"),
                               ("bbbb2222", "step A, first family", "opener"),
                               ("cccc3333", "step A, first family", "any")})

    def test_evidence_alone_answers_and_recorded_caches(self):
        run = Run([OPENER, SUPPORT])
        run.free_why = {(SUPPORT["moment_id"], "hook"): "not eligible to open"}
        money = Money()
        out, alive = Calls(money).run(lambda: B.bank(run, cands(OPENER, SUPPORT), money, lambda s: None, workers=1))
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "screen_20261211T080000Z")
            os.makedirs(d)
            run.rec["candidates"] = out                     # exactly as bank.main writes it
            with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
                json.dump({"kind": "bank", "run": run.rec}, f, default=str)
            key = "aaaa1111:3.000-8.000:v:x"
            with open(os.path.join(d, "VISUAL_CACHE.json"), "w") as f:
                json.dump({key: {"measured": True, "flags": []}}, f)
            ev = FR.evidence(root)
            for cut in (OPENER["moment_id"], SUPPORT["moment_id"]):
                for check in ("lock", "cuttable", "out_edge", "visual", "exclusion"):
                    self.assertEqual([r["verdict"] for r in ev[cut][check]], ["PASS"], (cut, check))
            self.assertEqual([r["verdict"] for r in ev[OPENER["moment_id"]]["hook"]], ["PASS"])
            self.assertEqual([(r["verdict"], r["after"]) for r in ev[OPENER["moment_id"]]["step_a"]], [("PASS", None)])
            self.assertNotIn("step_a", ev[SUPPORT["moment_id"]])              # never asked alone here
            self.assertEqual(EP.alone_answers(root)[OPENER["moment_id"]]["passed"], ["screen_20261211T080000Z"])
            later = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)
            self.assertIn(key, SM.recorded_caches(root, "visual", later))


class TheLockRequestsGoWhereTheRunningServiceReads(unittest.TestCase):
    """BANK RUN 1 (11 Dec 03:14 ET): the bank wrote its 13 lock requests into lean_ops' default folder, which no m1 lock
    service reads, and every one timed out unanswered. Here main() runs with everything around the lock stubbed and the
    lock check it hands the seal's Run is asked once: the request lands in the folder the service's start script names
    (PP_LOCK_PRECHECK_EXTRA); a script naming none, or a folder not this run's, is refused before any folder is made."""

    def go(self, root, script_line):
        import ledger_build as LB
        import lock_precheck as LP
        import moments as MM
        import proof_ledger as PLD
        import proof_saved_runs as PS
        import spend_ceiling as SC
        import visual_pin as VP
        start = os.path.join(root, "run", "ns", "lockcheck.start.sh")
        os.makedirs(os.path.dirname(start))
        with open(start, "w") as f:
            f.write("#!/bin/bash\n" + script_line + "\n")
        cands = os.path.join(root, "cands.json")
        with open(cands, "w") as f:
            json.dump([], f)
        got = {"sent_to": []}
        real_send, inside = LP.send, os.path.realpath(root) + os.sep

        def send(segments, request_id, requests_dir=None):
            got["sent_to"].append(os.path.realpath(requests_dir or LP.REQUESTS))
            if got["sent_to"][-1].startswith(inside):           # written only under this test's folder, whatever
                return real_send(segments, request_id, requests_dir)   # a broken bank names (never a real one)

        class FakeRun:
            def __init__(self, man, router, moments, sources, ctx, delivered, work, out_dir, lock, say, **k):
                got["lock"], self.rec, self.caches, self.vcache = lock, {}, {"visual": None}, {}
        tmux = mock.Mock(return_value=mock.Mock(returncode=0))
        ps = [mock.patch.dict(os.environ, {"PP_SPEND_CEILING": "1"}),
              mock.patch.object(B, "LOCK_START", start), mock.patch.object(B, "M1_RUN", os.path.join(root, "run")),
              mock.patch.object(B.subprocess, "run", tmux),
              mock.patch.object(SC, "peek", lambda: {"exists": True, "spent": 0.0, "held": 0.0, "room": 5.0}),
              mock.patch.object(SM, "OUT_ROOT", root), mock.patch.object(SM, "Run", FakeRun),
              mock.patch.object(PS, "ledger_entries", lambda: []),
              mock.patch.object(LB, "rows", lambda *a, **k: ([], {})),
              mock.patch.object(LB, "word_pass_index", lambda *a, **k: ({}, {})),
              mock.patch.object(LB, "build_inputs", lambda *a, **k: ([], {}, None)),
              mock.patch.object(PLD, "delivered_pins", lambda *a, **k: ([], None, None)),
              mock.patch.object(PLD, "build_router", lambda *a, **k: object()),
              mock.patch.object(MM, "optout_ids", lambda: set()),
              mock.patch.object(B, "bank", lambda *a, **k: ({}, set())),
              mock.patch.object(VP, "save_cache", lambda *a, **k: None),
              mock.patch.object(LP, "send", send),
              mock.patch.object(LP, "TIMEOUT_S", 0.0),                 # asked once, never waited on
              mock.patch.object(LP, "answer", lambda *a, **k: None)]   # no answer on file (nothing read from disk)
        for p in ps:
            p.start()
        try:
            rc = B.main([cands, "--bank", os.path.join(root, "BANK.json")])
            if "lock" in got:
                got["result"] = got["lock"]([dict(OPENER)])
        finally:
            for p in reversed(ps):
                p.stop()
        return rc, got

    def test_the_request_lands_in_the_folder_the_service_reads(self):
        with tempfile.TemporaryDirectory() as root:
            want = os.path.join(root, "run", "lock_requests", "20261211T081429Z")
            rc, got = self.go(root, f"env --unset=PP_X PP_LOCK_PRECHECK_DIR={root}/run/lock_precheck "
                                    f"PP_LOCK_PRECHECK_EXTRA={want} bash -c 'exec python3 -B serve.py'")
            self.assertEqual(rc, 0)
            self.assertEqual(got["sent_to"], [os.path.realpath(want)])
            sent = [f for f in os.listdir(want) if f.endswith(".json")]
            self.assertEqual(len(sent), 1, sent)
            self.assertTrue(sent[0].startswith("pp-m1.screen_"), sent)
            with open(os.path.join(want, sent[0])) as f:
                self.assertEqual([s["video_id"] for s in json.load(f)["segments"]], [OPENER["video_id"]])
            self.assertFalse(got["result"]["ok"])                       # unanswered: no verdict, never a pass

    def test_a_script_naming_no_folder_is_refused_before_anything_is_made(self):
        with tempfile.TemporaryDirectory() as root:
            rc, got = self.go(root, f"env PP_LOCK_PRECHECK_DIR={root}/run/lock_precheck bash -c 'exec python3 serve.py'")
            self.assertEqual(rc, 2)
            self.assertNotIn("lock", got)
            self.assertEqual([d for d in os.listdir(root) if d.startswith("screen_")], [])

    def test_a_folder_not_this_runs_is_refused(self):
        with tempfile.TemporaryDirectory() as root:
            other = os.path.join(root, "tests", "package", "proof", "lock_requests")
            rc, got = self.go(root, f"env PP_LOCK_PRECHECK_EXTRA={other} bash -c 'exec python3 serve.py'")
            self.assertEqual(rc, 2)
            self.assertNotIn("lock", got)
            self.assertFalse(os.path.exists(other))


if __name__ == "__main__":
    unittest.main()
