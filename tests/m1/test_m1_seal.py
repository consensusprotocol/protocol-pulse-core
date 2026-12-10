"""STEP 3: the manifest -> sealed pin driver (m1/seal_manifest.py), its behaviour at the seams. Every paid producer is a
stub (step A, the second listen, the out edge, exclusion, vision, the hook rating, the second family, the clips-alone
verdict, the value verdict, fidelity / context, coherence, speakers, the lock). The REAL seal path runs on what the driver
builds: package.assemble_medley, cheap_checks (house style, the owner's line rules, runtime, R4, L-y), inventory,
lock_precheck.apply / pin_problems, package_pin.gate_problems / window_problems / to_pin. So a sealed pin here is one the
seal module itself accepts.
What is held: the pin carries exactly the manifest's clips, words, order and lines; a failed or unanswered clip is replaced
only by its own slot's alternate, and two rounds is the end; a bridge plays only where the blind check flags its join,
with the manifest's text; the closing line is tried as written, then its rewrites, then omitted and flagged; a package
that ends up with no closing line at 44.3-60 s seals its runtime row FLAGGED (the owner, 2 Dec 2026), which the release
reads; unanswered is never a pass. Sockets are blocked (tests/m1/conftest.py)."""
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import eligibility as E
import lock_precheck as LP
import out_edge as OE
import package as PK
import package_pin as PPN
import speakers as SP
import visual_pin as VP
import proof_saved_runs as PS

from m1 import seal_manifest as SM

NOW = datetime.now(timezone.utc).replace(microsecond=0)
GROK, DEEP = "xai:grok-4.20-0309-reasoning", "heimdall:deepseek/deepseek-v4.1-flash"
CH = {"BM": ("Bitcoin Magazine", "UCtOV5M-T3GcsJAq8QKaf0lg"), "BS": ("BTC Sessions", "UChzLnWVsl3puKQwc5PoO6Zg"),
      "B58": ("Base58", "UCosoJ9ReUBqMIuD4g4IOtyw"), "BE": ("Bitcoin Explained", "UCiNqMaLwoW227jg1BBJ6BwQ"),
      "AA": ("Andreas Antonopoulos", "UCJWCJCWOxBYSi5DhCieLOLQ")}
TEXTS = {
    "h1": "Bitcoin has no chief executive who can be pressured into changing the rules for a friend.",
    "c1": "Every Bitcoin node checks every block against the same rules, so a bad block is simply ignored.",
    "c2": "Self custody means nobody can freeze your coins, and that changes how people plan their savings.",
    "a1": "Bitcoin miners cannot change the rules either, because the nodes would reject their blocks.",
    "a2": "Holding your own keys turns Bitcoin from a ticker into money that only you control.",
    "h2": "Bitcoin was built so that no single company or government sits at the center of it.",
    "x1": "Bitcoin nodes do not take orders from anyone, they only check the rules.",
}


def moment(mid, ch, vid, dur, age_h=5.0):
    name, cid = CH[ch]
    start = 100.0
    return {"moment_id": mid, "source_key": f"{vid}@90.000-160.000", "video_id": vid, "channel_id": cid,
            "channel_name": name, "start": start, "end": start + dur, "duration_s": dur, "words": [10, 30],
            "sentences": [2, 3], "text": TEXTS[mid[:2]], "published_at": (NOW - timedelta(hours=age_h)).isoformat(),
            "transcript_sha256": "t" * 64, "rank_score": 10, "on_screen_ok": True, "excluded": [], "risk": [],
            "speaker": {"turn_change_inside": None}, "mined": {"by": "heimdall:qwen/qwen3.8-27b"},
            "eligibility": {"hook": {"ok": True, "reasons": []}, "clip": {"ok": True, "reasons": []}},
            "title": "a show", "transcript_method": "whisper_words_punct", "timing": "word"}


def pool(age_h=5.0):
    return [moment("h1", "BM", "vidhook0001", 16.0, age_h), moment("c1", "BS", "vidclip0001", 16.0, age_h),
            moment("c2", "B58", "vidclip0002", 15.0, age_h), moment("a1", "BE", "vidaltr0001", 15.5, age_h),
            moment("a2", "BE", "vidaltr0002", 15.0, age_h), moment("h2", "BE", "vidhook0002", 16.0, age_h),
            moment("x1", "AA", "vidaltr0003", 16.0, age_h)]


BRIDGE = {"clip_01 -> clip_02": {"text": "Rules are one half; who holds the keys is the other.",
                                  "why": "the jump from nodes to custody needs one line"}}
INTRO = {"hook -> clip_01": {"text": "Every node checks the same rules.",
                             "why": "the opener's claim needs its mechanism named before the next clip"}}


def short_pool():
    ms = pool()
    for m in ms:
        m["end"], m["duration_s"] = m["start"] + 14.0, 14.0
    return ms


def manifest(**kw):
    m = {"schema": SM.SCHEMA, "story": {"id": "S-test", "headline": "Nobody runs Bitcoin"},
         "editor": {"by": "test editor", "vendor": "anthropic", "family": "claude"},
         "slots": [{"role": "hook", "pick": {"moment_id": "h1", "text": TEXTS["h1"]},
                    "alternates": [{"moment_id": "h2", "text": TEXTS["h2"]}]},
                   {"role": "clip", "pick": {"moment_id": "c1", "text": TEXTS["c1"]},
                    "alternates": [{"moment_id": "a1", "text": TEXTS["a1"]}]},
                   {"role": "clip", "pick": {"moment_id": "c2", "text": TEXTS["c2"]},
                    "alternates": [{"moment_id": "a2", "text": TEXTS["a2"]}]}],
         "bridges": {},
         "closing": ["No one is in charge, so the rules stay put.",
                     "The rules hold because nobody can bend them.",
                     "Nobody is in charge, and that is the design."],
         "title": "Nobody runs Bitcoin", "caption": "no chief executive, no committee. just rules and keys."}
    m.update(kw)
    return m


class World:
    """The stubbed producers. fail: {moment id: (check, status)}; flagged: the joins the blind check flags; value_ok:
    {line: bool}; lock: {moment id: verdict}."""

    def __init__(self, fail=None, flagged=(), value_ok=None, lock=None, medley_low=()):
        self.fail, self.flagged, self.value_ok = dict(fail or {}), list(flagged), dict(value_ok or {})
        self.lock_v, self.medley_low = dict(lock or {}), set(medley_low)
        self.asked = {"step_a": [], "lock": [], "value": [], "visual": [], "out_edge": []}
        self.router = types.SimpleNamespace(backends={GROK: types.SimpleNamespace(vendor="xai", family="grok"),
                                                      DEEP: types.SimpleNamespace(vendor="heimdall", family="deepseek")},
                                            down={}, chain=lambda *a, **k: [GROK], deadline_at=None)

    def st(self, mid, check):
        return self.fail.get(mid, (None, None))[1] if self.fail.get(mid, (None,))[0] == check else None

    def prescreen(self, router, ms, sources, ctx, wv, wf=None, **k):
        out, fails = {}, {}
        for m in ms:
            self.asked["step_a"].append(m["moment_id"])
            s = self.st(m["moment_id"], "step_a")
            if s == "UNMEASURED":
                fails[m["moment_id"]] = [PK.HELD + ": no answer"]
                continue
            out[m["moment_id"]] = {"backend": DEEP, "speaker_changes_inside": "no", "view": "own_sincere",
                                   "referents": [], "conditions": [], "retraction": "none", "time_ok": "yes",
                                   "certainty": "certain", "replayed": False, "speaker_verified": False}
            fails[m["moment_id"]] = ["RETRACTION"] if s == "FAIL" else []
        return out, fails, set(), set()

    def truth(self, router, m, work_dir, cache):
        return {"ok": True, "model": "elevenlabs_stt:scribe_v1", "replayed": False, "edges": {"cuttable": True},
                "speakers": {"turn_change_inside": False}}

    def out_edge(self, router, ms, sources, ctx, **k):
        self.asked["out_edge"] += [m["moment_id"] for m in ms]
        keep = [dict(m, out_edge={"measured": True, "complete": True, "backend": "heimdall:qwen/qwen3.8-27b@low",
                                  "version": "v", "sha256": "s", "why": "ends"})
                for m in ms if self.st(m["moment_id"], "out_edge") is None]
        refused = {m["moment_id"]: "runs on" for m in ms if self.st(m["moment_id"], "out_edge") == "FAIL"}
        unverified = {m["moment_id"]: "no answer from the out-edge model (test)" for m in ms
                      if self.st(m["moment_id"], "out_edge") == "UNMEASURED"}
        return keep, {"complete": [m["moment_id"] for m in keep], "refused": refused, "unverified": unverified}

    def exclusion(self, router, m, sources, cache, seed=7):
        return {"verdict": "keep", "measured": True, "replayed": False, "backend": DEEP, "why": "editorial"}

    def visual(self, router, m, work_dir, cache, seed=7, log=print):
        """fail (m, "visual"): "FAIL" a lower third the 9:16 crop cuts mid-word (ruling 93); "HOOK" a third person shown
        (ruling 70: the opener's own); "UNMEASURED" no contact sheet."""
        self.asked["visual"].append(m["moment_id"])
        s = self.st(m["moment_id"], "visual")
        if s == "UNMEASURED":
            return {"version": VP.VERSION, "measured": False, "why": "no contact sheet (test)"}
        rec = {"version": VP.VERSION, "measured": True, "flags": [], "burned_in": [], "advertising": [],
               "third_person": {"shown": False, "how": None, "words_negative": False, "finding": "",
                                "name_on_screen": None},
               "on_screen_text": [], "lower_third": None, "backend": "xai_vision:grok-4.7", "replayed": False}
        if s == "FAIL":
            rec["burned_in"] = [{"kind": "lower_third", "text": "LIVE ON BMTV: A NAME / A TITLE", "whole_in_16x9": True,
                                 "in_9x16": "cut", "covers_speaker": False}]
        if s == "HOOK":
            rec["flags"] = [{"kind": "third_person", "text": "a still of another person while the words accuse him",
                             "name_on_screen": None}]
        return rec

    def onset(self, m, sources, work_dir, cache):
        return {"pass": True, "measured": True, "lead_ms": 140, "cut_in": float(m["start"]) - 0.2, "why": "ok"}

    def hooks(self, router, ms, ctx, wv, wf=None, cache=None, seed=7):
        return {m["moment_id"]: {"scroll": 4, "alone": 4, "setup": 4, "rating": 4, "backend": GROK, "why": "ok",
                                 "cached": False, "replayed": False} for m in ms}, None

    def second(self, router, cleared, a_by, sources, ctx, log=print, cache=None, batch=None):
        two, fail = {}, {}
        for mid in cleared:
            if self.st(mid, "second") == "FAIL":
                fail[mid] = ["STALE_TIME"]
            else:
                two[mid] = [a_by[mid], dict(a_by[mid], backend=GROK)]
        return two, fail

    def medley(self, router, segs, ctx, wv, seed=7, writer_family=None):
        labs = PK.labels(len(segs))
        js = PK.joins(labs)
        clips = {lb: (2 if segs[i]["moment_id"] in self.medley_low else 4) for i, lb in enumerate(labs) if i}
        own = PK.hook_own(segs[0])
        v = {"through_line": "nobody can change the rules of bitcoin", "clips": dict(clips, hook=own["rating"]),
             "joins": {j: {"followable": j not in self.flagged, "why": "a jump"} for j in js},
             "flagged": [j for j in js if j in self.flagged], "hook_own": own, "backend": GROK, "measured": True,
             "replayed": False, "bar": "standard", "floors": {"clip": 4}}
        ok = min(clips.values()) >= 4 and len(v["flagged"]) <= 1
        return ok, v

    def value(self, router, segs, ctx, line, wv, wf, seed=7):
        self.asked["value"].append(line)
        ok = self.value_ok.get(line, True)
        return {"text": line, "words": len(line.split()), "cap": 20, "measured": True, "ok": ok, "backend": GROK,
                "replayed": False, "adds": "yes" if ok else "no", "no_restate": "yes", "missed": "yes",
                "short": "yes", "why": "stub"}

    def paid(self, router, pk, sources, a_by, levels, now, wv, wf, pool):
        fid = {"ok": True, "measured": True, "violations": [], "backend": "heimdall:qwen/qwen3.8-27b",
               "replayed": False, "runs": 1, "verdict": {"ok": True, "claims": []},
               "deterministic": {"ok": True, "violations": [], "price_now_measured": True}}
        cx = {"ok": True, "measured": True, "violations": [], "replayed": False,
              "backends": {"A": DEEP, "B": GROK, "C": GROK}}
        return fid, cx

    def coherence(self, router, pk, wv, seed=7, writer_family=None, hook=None):
        return True, {"through_line": "nobody can change bitcoin's rules", "clips": {"hook": 4, "clip_01": 4,
                                                                                      "clip_02": 4},
                      "vo_point": 4, "backend": GROK, "measured": True, "replayed": False, "bar": "standard",
                      "floors": {"clip": 4, "vo_point": 4}}

    def speakers(self, router, pk, sources, log=print, **k):
        for s in pk["segments"]:
            s["speaker"] = {"name": "unknown", "role": None, "line": None, "basis": None, "why": "stub",
                            "people": [], "measured": True, "replayed": False}
        return pk

    def lock_check(self, segs):
        rows = []
        for s in LP.segments_of(segs):
            mid = next(m["moment_id"] for m in segs if m["video_id"] == s["video_id"])
            v = self.lock_v.get(mid, "pass")
            self.asked["lock"].append(mid)
            row = dict(s, verdict=v, outcome={"pass": "no_difference", "hold": "hold", "error": None,
                                              "adopt": "adopt_spoken"}[v], why="stub",
                       relisten=None, unstable_second_reading=None, entry={"request_id": "r", "at": "x"})
            if v == "adopt":
                row.update(spoken_text=s["approved_text"].replace("simply", "just"), differences=[],
                           adoption=None)
            rows.append(row)
        return {"ok": all(r["verdict"] in ("pass", "adopt") for r in rows), "request_id": "r", "segments": rows,
                "error": None if all(r["verdict"] != "error" for r in rows) else "no answer"}

    def patches(self):
        return [mock.patch.object(PK, "prescreen", self.prescreen), mock.patch.object(PK, "truth_for", self.truth),
                mock.patch.object(OE, "pool", self.out_edge), mock.patch.object(PK, "exclusion_for", self.exclusion),
                mock.patch.object(VP, "visual_for", self.visual), mock.patch.object(PK, "hook_onset_for", self.onset),
                mock.patch.object(PK, "hook_ratings", self.hooks), mock.patch.object(PK, "second_screen", self.second),
                mock.patch.object(PK, "medley", self.medley), mock.patch.object(PK, "takeaway_value", self.value),
                mock.patch.object(PK, "paid_gates", self.paid), mock.patch.object(PK, "coherence", self.coherence),
                mock.patch.object(SP, "attribute_package", self.speakers),
                mock.patch.object(PK, "current_levels", lambda *a, **k: {})]


def drive(world, man=None, moments=None):
    out = tempfile.mkdtemp(prefix="m1_seal_")
    ctx = E.Context(NOW, PS.REG)
    ps = [p.start() for p in world.patches()]
    try:
        run = SM.Run(man or manifest(), world.router, moments or pool(), {}, ctx, [], out, out, world.lock_check,
                     lambda *_: None)
        try:
            pk = run.run()
        except SM.Stop as e:
            return None, run, e
        return pk, run, None
    finally:
        mock.patch.stopall()


class TheManifestIsTheOnlyAuthority(unittest.TestCase):
    def test_a_clean_run_seals_exactly_the_manifest(self):
        w = World()
        pk, run, stop = drive(w)
        self.assertIsNone(stop, stop)
        man = manifest()
        self.assertEqual([s["text"] for s in pk["segments"]], [s["pick"]["text"] for s in man["slots"]])
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "c1", "c2"])
        self.assertIsNone(pk["vo"]["intro"])
        self.assertEqual(pk["vo"]["bridges"], [man["closing"][0]])         # no flagged join: no bridge
        self.assertEqual((pk["title"], pk["caption"]), (man["title"], man["caption"]))
        self.assertEqual(run.rec["amendments"], [])
        self.assertEqual(PPN.gate_problems(pk["gates"], PPN.required_gates(pk)), [])
        pin = PPN.to_pin(pk, "test")                                       # the seal module accepts it
        self.assertEqual(pin["moments_package"]["package_sha256"], PPN.pin_seal(pin))
        self.assertEqual([s["approved_text"] for s in pin["segments"]], [s["pick"]["text"] for s in man["slots"]])
        self.assertTrue(all(isinstance(s.get("age_h_at_seal"), float) for s in pin["segments"]))
        self.assertEqual(pin["moments_package"]["freshness"]["window_h"], PPN.window_h())

    def test_words_that_are_not_the_sources_are_refused_before_anything_is_asked(self):
        man = manifest()
        man["slots"][1]["pick"]["text"] = TEXTS["c1"].replace("ignored", "rejected")
        man["slots"][1]["alternates"] = []
        w = World()
        pk, run, stop = drive(w, man)
        self.assertIsNone(pk)
        self.assertIn("not the source's words", json.dumps(run.rec["candidates"]["1.0"]))
        self.assertEqual(w.asked["lock"], [])                              # never asked: refused for free


class AFailedClipIsReplacedOnlyByItsAlternate(unittest.TestCase):
    def test_step_a_failure_takes_the_slots_alternate_and_says_so(self):
        w = World(fail={"c2": ("step_a", "FAIL")})
        pk, run, stop = drive(w)
        self.assertIsNone(stop, stop)
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "c1", "a2"])
        self.assertEqual(run.rec["amendments"][0]["kind"], "clip replaced by its alternate")
        self.assertEqual(run.rec["amendments"][0]["slot"], "clip_02")
        self.assertEqual(len(run.rec["rounds"]), 1)

    def test_unanswered_is_never_a_pass(self):
        w = World(fail={"c1": ("step_a", "UNMEASURED"), "a1": ("step_a", "UNMEASURED")})
        pk, run, stop = drive(w)
        self.assertIsNone(pk)
        self.assertEqual(stop.outcome, "INDETERMINATE")
        self.assertIn("no alternate left", stop.why)

    def test_two_rounds_is_the_end(self):
        w = World(fail={"c1": ("out_edge", "FAIL"), "a2": ("second", "FAIL"), "c2": ("second", "FAIL")})
        pk, run, stop = drive(w)
        self.assertIsNone(pk)
        self.assertEqual(stop.outcome, "HARD_REJECTED")
        self.assertEqual(len(run.rec["rounds"]), 2)

    def test_a_third_round_is_refused_even_with_an_alternate_left(self):
        man = manifest()
        man["slots"][1]["alternates"].append({"moment_id": "x1", "text": TEXTS["x1"]})
        w = World(fail={"c1": ("step_a", "FAIL"), "c2": ("second", "FAIL")}, medley_low={"a1"})
        pk, run, stop = drive(w, man)     # round 1: c1 -> a1; round 2: c2 -> a2; then the blind check rates a1 low
        self.assertIsNone(pk)
        self.assertIn("replacement rounds are spent", stop.why)          # x1 was left, never tried
        self.assertEqual(len(run.rec["rounds"]), 2)
        self.assertNotIn("x1", w.asked["step_a"])

    def test_a_clip_the_lock_holds_is_replaced(self):
        w = World(lock={"c1": "hold"})
        pk, run, stop = drive(w)
        self.assertIsNone(stop, stop)
        self.assertEqual([s["moment_id"] for s in pk["segments"]], ["h1", "a1", "c2"])

    def test_the_lock_is_asked_before_any_paid_verdict(self):
        w = World(lock={"c1": "error", "a1": "error"})
        pk, run, stop = drive(w)
        self.assertIsNone(pk)
        self.assertEqual(stop.outcome, "INDETERMINATE")
        self.assertNotIn("c1", w.asked["step_a"])                         # no paid verdict on a clip with no lock

    def test_a_lock_that_answers_nothing_stops_at_once(self):
        w = World(lock={m: "error" for m in ("h1", "c1", "c2")})
        pk, run, stop = drive(w)
        self.assertIsNone(pk)
        self.assertEqual((stop.outcome, stop.stage), ("INDETERMINATE", "lock"))
        self.assertEqual(run.rec["rounds"], [])                          # no alternate burned on a silent service
        self.assertEqual(w.asked["step_a"], [])


class BridgesAndTheClosingLine(unittest.TestCase):
    def test_a_flagged_join_takes_the_manifests_bridge_confirmed_by_the_blind_check(self):
        w = World(flagged=["clip_01 -> clip_02"])
        pk, run, stop = drive(w, manifest(bridges=dict(BRIDGE)), short_pool())   # 42 s of clips: fits 60-70 s
        self.assertIsNone(stop, stop)
        b = BRIDGE["clip_01 -> clip_02"]["text"]
        self.assertEqual(pk["vo"]["bridges"], [b, manifest()["closing"][0]])
        self.assertEqual(pk["vo"]["bridges_after_clip"], [1, 2])
        self.assertEqual(pk["bridge"]["confirmed_by"]["join"], "clip_01 -> clip_02")
        self.assertEqual(PPN.gate_problems(pk["gates"], PPN.required_gates(pk)), [])

    def test_a_bridge_that_overruns_is_rewritten_then_the_clip_after_its_join_is_replaced(self):
        w = World(flagged=["clip_01 -> clip_02"])
        man = manifest(bridges={"clip_01 -> clip_02": dict(BRIDGE["clip_01 -> clip_02"])})
        man["bridges"]["clip_01 -> clip_02"]["rewrite"] = "Rules are half of it; keys are the other half."
        pk, run, stop = drive(w, man)       # 47 s of clips + 10 words (5.0 s) + the shortest closing (4.2 s) > 70 s
        kinds = [a["kind"] for a in run.rec["amendments"]]
        self.assertIn("bridge rewritten (the manifest's one rewrite)", kinds)
        self.assertEqual(run.rec["rounds"][0]["replaced"], {"clip_02": 1})

    def test_a_flagged_join_with_no_offered_bridge_replaces_the_clip_after_it(self):
        w = World(flagged=["hook -> clip_01"])
        pk, run, stop = drive(w)
        self.assertEqual(run.rec["rounds"][0]["replaced"], {"clip_01": 1})

    def test_the_closing_line_rewrites_in_order_then_none_flagged(self):
        man = manifest()
        w = World(value_ok={man["closing"][0]: False})
        pk, run, stop = drive(w)
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["vo"]["bridges"], [man["closing"][1]])
        self.assertEqual(w.asked["value"], man["closing"][:2])
        w2 = World(value_ok={x: False for x in man["closing"]})
        pk2, run2, stop2 = drive(w2)
        self.assertIsNone(stop2, stop2)
        self.assertEqual(pk2["vo"]["bridges"], [])
        self.assertEqual(pk2["gates"]["no_closing_line"]["status"], "FLAGGED")
        self.assertEqual(PPN.review_flags_of(pk2["gates"]), [PK.NO_LINE_FLAG])
        self.assertEqual(PPN.gate_problems(pk2["gates"], PPN.required_gates(pk2)), [])
        self.assertEqual(w2.asked["value"], man["closing"])



REL_PIPELINE = "/home/ultron/worktrees/pp-m1-release/pipeline"


class TheOwnersLengthRule(unittest.TestCase):
    """THE OWNER (2 Dec 2026, the review of the day's manifest): no hard length rule. A package that ends up with no
    closing line at 44.3-60 s ships with the release's sealed runtime flag (ruling 148 (1)); a closing line still lands
    60-70 s (no other gate changed); under the 30 s line-up floor nothing is flagged."""

    def test_no_closing_line_at_56_s_seals_flagged_and_the_release_reads_the_flag(self):
        man = manifest()
        w = World(value_ok={x: False for x in man["closing"]})
        pk, run, stop = drive(w, man, short_pool())                       # 42 s of clips: 56.3 s with no line
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["vo"]["bridges"], [])
        flag = PK.RUNTIME_SHORT.format(n=56)
        row = pk["gates"]["runtime"]
        self.assertEqual((row["status"], row["flags"], row["replayed"], row["authority"]),
                         ("FLAGGED", [flag], False, SM.OWNER_RUNTIME))
        self.assertEqual(PPN.gate_problems(pk["gates"], PPN.required_gates(pk)), [])
        pin = PPN.to_pin(pk, "test")                                      # the seal itself accepts it
        self.assertEqual(set(pin["moments_package"]["review_flags"]), {PK.NO_LINE_FLAG, flag})
        self.assertIn("runtime flagged, not stopped (the owner, 2 Dec 2026)", [a["kind"] for a in run.rec["amendments"]])
        if not os.path.isdir(REL_PIPELINE):
            self.skipTest("the m1-release worktree")
        d = tempfile.mkdtemp(prefix="m1_r148_")                           # as pinned.prepare writes it in the run
        with open(os.path.join(d, "PINNED_DECISION.json"), "w") as f:
            json.dump({"pin": pin}, f)
        code = ("import json, sys; sys.path.insert(0, sys.argv[1]); import edl_rules; "
                "print(json.dumps(edl_rules.flagged_runtime_row(sys.argv[2])))")
        out = subprocess.run([sys.executable, "-B", "-c", code, REL_PIPELINE, d], capture_output=True, text=True,
                             timeout=120, cwd=REL_PIPELINE)
        self.assertEqual(out.returncode, 0, out.stderr[-800:])
        self.assertEqual(json.loads(out.stdout.strip().splitlines()[-1]), pin["moments_package"]["gates"]["runtime"])

    def test_must_fail_a_closing_line_under_60_s_is_still_refused_never_flagged(self):
        ms = pool()
        for m in ms:
            m["end"], m["duration_s"] = m["start"] + 13.0, 13.0             # 39 s: 58.3 s with a 10-word line
        w = World()                                                        # every line would pass its checks
        pk, run, stop = drive(w, manifest(), ms)
        self.assertIsNone(pk)
        self.assertEqual(stop.stage, "lines")
        self.assertIn("only the length rules", stop.why)
        self.assertEqual(w.asked["value"], [])

    def test_must_fail_under_the_30_s_floor_at_60_s_or_with_a_closing_line_nothing_is_flagged(self):
        ctx = E.Context(NOW, PS.REG)
        man = manifest()

        def pk_of(dur, closing=None):
            ms = {m["moment_id"]: m for m in pool()}
            for m in ms.values():
                m["end"], m["duration_s"] = m["start"] + dur, dur
            ids = ["h1", "c1", "c2"]
            f = {"type": "moments", "angle": "a", "takeaway": {"text": closing, "cites": ids} if closing else None,
                 "bridge": None, "bridge_after": None, "title": {"text": man["title"], "cites": ids},
                 "caption": {"text": man["caption"], "cites": ids}, "supply_exception": None,
                 "no_voice": None if closing else {"why": "no closing line passed its checks", "ruling": "162 (2)"}}
            return SM.m1_assemble(ids, {k: ms[k] for k in ids}, f, ctx, "test")
        self.assertEqual(SM.m1_short(pk_of(10.0)), PK.RUNTIME_SHORT.format(n=44))     # 30.0 s of clips: 44.3 s
        self.assertIsNone(SM.m1_short(pk_of(9.98)))                                    # 29.94 s: under the floor
        self.assertIsNone(SM.m1_short(pk_of(15.3)))                                    # 60.2 s: no flag needed
        self.assertIsNone(SM.m1_short(pk_of(13.0, closing=man["closing"][0])))       # a closing line plays


class OneAuthority(unittest.TestCase):
    """The execution owner's check (2 Dec): no verdict and no shape rule may change, drop, reorder or rewrite a clip or
    a host line of the manifest; what cannot play as written stops the run."""

    def test_a_manifest_line_the_blind_check_does_not_confirm_stops_the_run_never_dropped(self):
        w = World()                                                       # the join is followable: no confirmation
        pk, run, stop = drive(w, manifest(bridges=dict(BRIDGE)))
        self.assertIsNone(pk)
        self.assertEqual((stop.outcome, stop.stage), ("HARD_REJECTED", "medley"))
        self.assertIn("never drops a manifest line", stop.why)
        self.assertEqual(w.asked["value"], [])                            # no line was written or judged without it

    def test_item_g_the_closing_line_omitted_keeps_the_confirmed_line_after_the_opener(self):
        man = manifest(bridges=dict(INTRO))
        w = World(flagged=["hook -> clip_01"], value_ok={x: False for x in man["closing"]})
        pk, run, stop = drive(w, man)                                      # 47 s + the intro (6.6 s) + 14.3 s: 67.9 s
        self.assertIsNone(stop, stop)
        self.assertEqual(pk["vo"]["intro"], INTRO["hook -> clip_01"]["text"])
        self.assertEqual(pk["vo"]["bridges"], [])
        self.assertEqual(pk["gates"]["no_closing_line"]["status"], "FLAGGED")
        self.assertEqual(pk["gates"]["ly_shape"]["status"], "PASS")
        self.assertEqual(pk["gates"]["ly_shape"]["by"], SM.M1_SHAPE_BY)
        self.assertFalse(PK.ly_shape(pk)[0])                              # the old rule would have refused it
        pin = PPN.to_pin(pk, "test")
        self.assertEqual(pin["moments_package"]["edl_vo"], {"intro": INTRO["hook -> clip_01"]["text"], "bridges": []})
        self.assertEqual(pin["moments_package"]["review_flags"], [PK.NO_LINE_FLAG])

    def test_a_closing_line_that_is_only_too_long_is_not_omitted(self):
        ms = pool()
        for m in ms:
            m["end"], m["duration_s"] = m["start"] + 17.5, 17.5            # 52.5 s of clips: no closing line fits 70 s
        w = World()
        pk, run, stop = drive(w, manifest(), ms)
        self.assertIsNone(pk)
        self.assertIn("only the length rules", stop.why)
        self.assertEqual(w.asked["value"], [])

    def test_m1_assemble_is_assemble_medley_whenever_a_closing_line_plays(self):
        by = {m["moment_id"]: m for m in pool()}
        ctx = E.Context(NOW, PS.REG)
        ids = ["h1", "c1", "c2"]
        base = {"type": "moments", "angle": "a", "title": {"text": "T", "cites": ids},
                "caption": {"text": "c", "cites": ids}, "supply_exception": None, "no_voice": None,
                "takeaway": {"text": "The rules hold.", "cites": ids}}
        for extra in ({"bridge": None, "bridge_after": None},
                      {"bridge": {"text": "B.", "cites": ids[:2], "why": "w"}, "bridge_after": 0,
                       "bridge_confirmed_by": {"join": "hook -> clip_01"}},
                      {"bridge": {"text": "B.", "cites": ids[1:], "why": "w"}, "bridge_after": 1,
                       "bridge_confirmed_by": {"join": "clip_01 -> clip_02"}}):
            f = dict(base, **extra)
            self.assertEqual(SM.m1_assemble(ids, by, f, ctx, "k"), PK.assemble_medley(ids, by, f, ctx, "k"))
        f = dict(base, takeaway=None, no_voice={"why": "x"}, bridge={"text": "B.", "cites": ids[:2], "why": "w"},
                 bridge_after=0)
        with self.assertRaises(ValueError):                               # the one difference
            PK.assemble_medley(ids, by, f, ctx, "k")
        vo = SM.m1_assemble(ids, by, f, ctx, "k")["vo"]
        self.assertEqual({k: v for k, v in vo.items() if k != "signoff"},
                         {"intro": "B.", "bridges": [], "bridges_after_clip": []})

    def test_the_manifest_holds_at_most_one_line_before_the_closing_line(self):
        p = os.path.join(tempfile.mkdtemp(prefix="m1_man_"), "m.json")
        with open(p, "w") as f:
            json.dump(manifest(bridges=dict(BRIDGE, **INTRO)), f)
        with self.assertRaises(SM.ManifestError):
            SM.read_manifest(p)


class TheEntryPointSealsTheManifestByteForByte(unittest.TestCase):
    """The owner's test: a manifest fed through the driver's REAL entry point (main) with stubbed verdicts; the sealed
    pin's clips, order, word ranges and host lines are byte-equal to the manifest's. The pool read, the router and the
    lock are stubs; every selection and writing function of the old path is wired to fail if it is ever touched."""

    def run_main(self, man, world):
        import ledger_build as LB
        import outcomes as OC
        import proof_ledger as PLD
        tmp = tempfile.mkdtemp(prefix="m1_main_")
        mp = os.path.join(tmp, "MANIFEST.json")
        with open(mp, "w") as f:
            json.dump(man, f, ensure_ascii=False)
        ms = pool()

        def never(*a, **k):
            raise AssertionError("the old path's selection or writer was called")
        import signal
        prev = signal.getsignal(signal.SIGTERM)
        self.addCleanup(lambda: signal.signal(signal.SIGTERM, prev))
        pts = world.patches() + [
            mock.patch.object(LB, "rows", lambda *a, **k: ([{"moment_id": m["moment_id"]} for m in ms], {})),
            mock.patch.object(LB, "word_pass_index", lambda *a, **k: ({}, {})),
            mock.patch.object(LB, "build_inputs", lambda *a, **k: ([dict(m) for m in ms], {}, {})),
            mock.patch.object(PS, "ledger_entries", lambda: ()),
            mock.patch.object(PLD, "build_router", lambda *a, **k: world.router),
            mock.patch.object(SM, "lock_for", lambda *a, **k: world.lock_check),
            mock.patch.object(OC, "OUTCOMES", os.path.join(tmp, "outcomes.jsonl")),
            mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(tmp, "spend")}),
            *[mock.patch.object(PK, n, never) for n in ("build", "_build", "write_takeaway", "write_line",
                                                          "search_lineups", "lineup_for", "check_angles")],
            mock.patch.object(PLD, "_main", never), mock.patch.object(PLD, "main", never)]
        for pt in pts:
            pt.start()
        try:
            rc = SM.main(["--manifest", mp, "--out-root", tmp, "--out-dir-file", os.path.join(tmp, "out")])
        finally:
            mock.patch.stopall()
        with open(os.path.join(tmp, "out")) as f:
            out = f.read().strip()
        with open(os.path.join(out, SM.PIN_NAME), "rb") as f:
            raw = f.read()
        return rc, json.loads(raw), {m["moment_id"]: m for m in ms}, out

    def assert_byte_equal(self, man, pin, by):
        segs = pin["segments"]
        self.assertEqual(len(segs), len(man["slots"]))
        for s, slot in zip(segs, man["slots"]):
            m = by[slot["pick"]["moment_id"]]
            self.assertEqual(s["approved_text"], slot["pick"]["text"])                       # the words, byte for byte
            self.assertEqual((s["video_id"], s["start"], s["end"]),
                             (m["video_id"], round(m["start"], 3), round(m["end"], 3)))     # the word range's span
        self.assertEqual([s["role"] for s in segs], ["hook"] + ["clip"] * (len(segs) - 1))   # the order: as listed
        mp = pin["moments_package"]
        want_intro = (man["bridges"].get("hook -> clip_01") or {}).get("text")
        mids = [(int(j.split("clip_")[1][:2]), v["text"]) for j, v in man["bridges"].items() if j != "hook -> clip_01"]
        want = [{"text": t, "after_clip": k} for k, t in mids] + [{"text": man["closing"][0],
                                                                  "after_clip": len(segs) - 1}]
        self.assertEqual(mp["edl_vo"], {"intro": want_intro, "bridges": want})              # the host lines
        self.assertEqual((mp["title"], mp["caption"]), (man["title"], man["caption"]))
        self.assertEqual(mp["package_sha256"], PPN.pin_seal(pin))

    def test_the_pin_is_the_manifest(self):
        man = manifest()
        rc, pin, by, out = self.run_main(man, World())
        self.assertEqual(rc, 0)
        self.assert_byte_equal(man, pin, by)
        with open(os.path.join(out, "MANIFEST.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), man)                           # the manifest it read, kept beside the pin

    def test_the_pin_is_the_manifest_with_a_line_after_the_opener(self):
        man = manifest(bridges=dict(INTRO))
        rc, pin, by, out = self.run_main(man, World(flagged=["hook -> clip_01"]))
        self.assertEqual(rc, 0)
        self.assert_byte_equal(man, pin, by)


class TheWindowAndTheAge(unittest.TestCase):
    def test_a_72h_window_seals_a_30h_clip_and_records_its_age(self):
        w = World()
        with mock.patch.dict(os.environ, {PPN.WINDOW_ENV: "72"}):
            pk, run, stop = drive(w, moments=pool(age_h=30.0))
            self.assertIsNone(stop, stop)
            self.assertTrue(all(29.9 < s["age_h_at_seal"] < 30.2 for s in pk["segments"]))
        with mock.patch.dict(os.environ, {PPN.WINDOW_ENV: "24"}):
            pk2, run2, stop2 = drive(World(), moments=pool(age_h=30.0))
        self.assertIsNone(pk2)                                            # every clip expired at 24 h: refused free
        self.assertIn("ruling 76 (a)", json.dumps(run2.rec["candidates"]))


class TheRenderClockMargin(unittest.TestCase):
    """The render checks every age again on its own clock, up to the build's share later: a clip that would be over the
    window, or a time-sensitive clip that would be over 24 h, then is refused before anything is asked."""

    def test_must_fail_a_time_sensitive_clip_23h_old(self):
        ms = pool(age_h=5.0)
        ms[2]["risk"] = ["time_sensitive"]
        ms[2]["published_at"] = (NOW - timedelta(hours=23.0)).isoformat()
        man = manifest()
        man["slots"][2]["alternates"] = []
        w = World()
        with mock.patch.dict(os.environ, {PPN.WINDOW_ENV: "72"}):
            pk, run, stop = drive(w, man, ms)
        self.assertIsNone(pk)
        self.assertIn("time-sensitive words", json.dumps(run.rec["candidates"]["2.0"]))
        self.assertEqual(w.asked["lock"], [])

    def test_must_fail_71h_at_a_72h_window_and_pass_70h(self):
        for age, sealed in ((71.0, False), (70.0, True)):
            with mock.patch.dict(os.environ, {PPN.WINDOW_ENV: "72"}):
                pk, run, stop = drive(World(), moments=pool(age_h=age))
            self.assertEqual(pk is not None, sealed, (age, stop))


class TheManifestsShape(unittest.TestCase):
    def write(self, m):
        p = os.path.join(tempfile.mkdtemp(prefix="m1_man_"), "m.json")
        with open(p, "w") as f:
            json.dump(m, f)
        return p

    def test_malformed_manifests_are_refused(self):
        bad = [manifest(schema="x"), manifest(closing=["a", "b", "c", "d"]), manifest(closing=[]),
               manifest(bridges={"hook -> clip_09": {"text": "x", "why": "y"}}), manifest(title=""),
               manifest(editor={"by": "x"})]
        m = manifest()
        m["slots"][1]["alternates"] = [m["slots"][1]["pick"]] * 3
        bad.append(m)
        m = manifest()
        m["slots"][2]["pick"]["k"] = [5, 2]
        bad.append(m)
        m = manifest()
        m["slots"] = m["slots"][:2]
        bad.append(m)
        for x in bad:
            with self.assertRaises(SM.ManifestError, msg=json.dumps(x)[:120]):
                SM.read_manifest(self.write(x))
        self.assertEqual(SM.read_manifest(self.write(manifest()))["story"]["id"], "S-test")


if __name__ == "__main__":
    unittest.main()
