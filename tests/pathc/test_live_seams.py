"""The live verifier's seams (pathc/verify.py Live), every module it binds stubbed: what each answer maps to, and
that no answer is never a pass. The live bindings are NOT exercised against the real modules in this assignment."""
import json
import unittest
from unittest import mock

import context_integrity as CI
import lock_precheck as LP
import out_edge as OE
import providers as P
import transcript_truth as TT
from pathc import verify as V

import test_pathc as T

OWN = {"speaker_changes_inside": "no", "view": "own_sincere", "referents": [], "conditions": [], "retraction": "none",
       "time_ok": "yes", "certainty": "certain"}


def clip():
    srcs, meta = T.world()
    from pathc import plan as PL
    return PL.resolve(T.two("B"), srcs, meta), srcs


class Reply:
    def __init__(self, text, backend):
        self.text, self.backend = text, backend


class TheClipSeams(unittest.TestCase):
    def live(self, srcs, router=None):
        return V.Live(router or object(), srcs, "/nonexistent", "heimdall", "gemma")

    def patches(self, heard=None, a1=None, a2=None, edge=None):
        calls = iter([a1, a2])

        def step_a(router, ctx, vendor, seed, writer_family=None):
            x = next(calls)
            if isinstance(x, Exception):
                raise x
            label = list(ctx)[0]
            return ({label: x}, x.get("backend")) if x is not None else ({}, None)
        return [mock.patch.object(TT, "verify_segment", side_effect=heard if isinstance(heard, Exception) else
                                  (lambda *a, **k: heard)),
                mock.patch.object(CI, "_window_text", lambda *a, **k: "excerpt"),
                mock.patch.object(CI, "step_a", side_effect=step_a),
                mock.patch.object(OE, "ask", side_effect=edge if isinstance(edge, Exception) else
                                  (lambda *a, **k: edge))]

    def run_clip(self, **kw):
        c, srcs = clip()
        ps = self.patches(**kw)
        for p in ps:
            p.start()
        try:
            return self.live(srcs).clip("support_1", c)
        finally:
            for p in ps:
                p.stop()

    def test_every_check_answered_and_passing_is_a_pass(self):
        r = self.run_clip(heard={"ok": True}, a1=dict(OWN, backend="xai:grok"), a2=dict(OWN, backend="google:gemini"),
                          edge={"measured": True, "complete": True, "backend": "heimdall:qwen/qwen3.8-27b"})
        self.assertEqual(r["status"], V.PASS, r)

    def test_no_answer_anywhere_is_never_a_pass(self):
        base = dict(heard={"ok": True}, a1=dict(OWN, backend="xai:grok"), a2=dict(OWN, backend="google:gemini"),
                    edge={"measured": True, "complete": True})
        for k, bad in (("heard", P.ProviderError("down")), ("heard", None), ("a1", P.ProviderError("down")),
                       ("a2", None), ("edge", {"measured": False}), ("edge", P.ProviderError("down"))):
            r = self.run_clip(**dict(base, **{k: bad}))
            self.assertEqual(r["status"], V.UNMEASURED, (k, bad, r))

    def test_two_verdicts_of_one_family_are_not_two_families(self):
        r = self.run_clip(heard={"ok": True}, a1=dict(OWN, backend="xai:grok-4.20"), a2=dict(OWN, backend="xai:grok-3"),
                          edge={"measured": True, "complete": True})
        self.assertEqual(r["checks"]["context"]["status"], V.UNMEASURED)

    def test_answered_refusals_fail(self):
        r = self.run_clip(heard={"ok": False, "why": "heard 'forty'"}, a1=dict(OWN, backend="xai:grok"),
                          a2=dict(OWN, backend="google:gemini"), edge={"measured": True, "complete": True})
        self.assertEqual(r["checks"]["second_listen"]["status"], V.FAIL)
        r = self.run_clip(heard={"ok": True}, a1=dict(OWN, view="reading", backend="xai:grok"),
                          a2=dict(OWN, backend="google:gemini"), edge={"measured": True, "complete": True})
        self.assertEqual(r["checks"]["context"]["status"], V.FAIL)
        self.assertIn("NOT_OWN_SINCERE", r["checks"]["context"]["why"])
        r = self.run_clip(heard={"ok": True}, a1=dict(OWN, backend="xai:grok"), a2=dict(OWN, backend="google:gemini"),
                          edge={"measured": True, "complete": False, "why": "the thought runs on"})
        self.assertEqual(r["checks"]["out_edge"]["status"], V.FAIL)


class TheLockAndPackageSeams(unittest.TestCase):
    def test_the_lock_is_one_line_up_request_and_no_verdict_is_unmeasured(self):
        c, srcs = clip()
        lv = V.Live(object(), srcs, "/x", "heimdall", "gemma")
        seen = {}

        def check(ms, rid, **k):
            seen["roles"] = [s["role"] for s in LP.segments_of(ms)]
            return {"ok": True, "segments": [{"verdict": "pass", "why": "ok"}, {"verdict": "error", "why": "late"}]}
        with mock.patch.object(LP, "check", side_effect=check):
            out = lv.lock([("opener", c), ("support_1", c)])
        self.assertEqual(seen["roles"], ["hook", "clip"])
        self.assertEqual((out["opener"]["status"], out["support_1"]["status"]), (V.PASS, V.UNMEASURED))
        with mock.patch.object(LP, "check", side_effect=P.ProviderError("down")):
            out = lv.lock([("opener", c)])
        self.assertEqual(out["opener"]["status"], V.UNMEASURED)

    def test_the_package_check_is_strict_and_off_the_writers_family(self):
        c, srcs = clip()
        good = {"coherence": "yes", "redundant": "no", "supported": "yes", "attributed": "yes", "value": "yes",
                "joins": [{"after": 1, "ok": "yes"}], "culprit": None, "why": "fine"}

        class R:
            def __init__(self, text, backend):
                self.text, self.backend = text, backend

            def call(self, *a, **k):
                return Reply(self.text, self.backend)
        pkg = {"play": [(c, None), (c, None)], "closing": None}
        self.assertEqual(V.Live(R(json.dumps(good), "xai:grok"), srcs, "/x", "h", "gemma").package(pkg)["status"], V.PASS)
        self.assertEqual(V.Live(R(json.dumps(dict(good, value="maybe")), "xai:grok"), srcs, "/x", "h", "gemma")
                         .package(pkg)["status"], V.UNMEASURED)
        self.assertEqual(V.Live(R(json.dumps(good), "local:gemma3"), srcs, "/x", "h", "gemma").package(pkg)["status"],
                         V.UNMEASURED)
        self.assertEqual(V.Live(R(json.dumps(dict(good, redundant="yes", culprit=2)), "xai:grok"), srcs, "/x", "h",
                                "gemma").package(pkg)["culprit"], 2)


if __name__ == "__main__":
    unittest.main()
