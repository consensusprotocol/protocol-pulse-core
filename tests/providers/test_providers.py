#!/usr/bin/env python3
"""pipeline/providers.py (law L-x): one interface, a chain per role, the run continues when a vendor is down, verdicts
never on the writer's vendor or model family, every exchange recorded and replayable, an invalid reply never served
again, spend guarded (reserve the upper bound, fail closed, free back-ends never stopped). Offline: fake back-ends."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "pipeline"))
import providers as P  # noqa: E402


class Fake(P.Backend):
    def __init__(self, name, vendor, answer=None, fail=None, usage=None, price=(10, 100), family=None):
        spec = {"model": name.split(":", 1)[1], "price_usd_per_1m": list(price)}
        if family:
            spec["family"] = family
        super().__init__(name, spec, "/nonexistent")
        self.vendor, self.answer, self.fail, self.calls = vendor, answer, fail, 0
        self._usage = usage or {"in": 1000, "out": 100}

    def complete(self, prompt, max_tokens, seed, system=None):
        self.calls += 1
        if isinstance(self.fail, Exception):
            raise self.fail
        if self.fail:
            raise P.Unavailable(self.fail)
        return self.answer, dict(self._usage), 0.01


class FakeSTT(P.STTBackend):
    def __init__(self, name, vendor, result=None, fail=None):
        super().__init__(name, {"model": name.split(":", 1)[1], "price_usd_per_min": 0.01}, "/nonexistent")
        self.vendor, self.result, self.fail, self.calls = vendor, result, fail, 0

    def transcribe(self, wav):
        self.calls += 1
        if self.fail:
            raise P.Unavailable(self.fail)
        return self.result, 0.01


def router(tmp, backends, roles, **kw):
    cfg = os.path.join(tmp, "cfg.json")
    json.dump({"schema": "pp.providers/1",
               "backends": {b.name: {"vendor": "openai", "model": b.model} for b in backends},
               "roles": {r: {"chain": c} for r, c in roles.items()}}, open(cfg, "w"))
    r = P.Router(cfg, env_path="/nonexistent", **kw)
    r.backends = {b.name: b for b in backends}
    return r


def wav(tmp, seconds=2.0):
    import wave
    p = os.path.join(tmp, "a.wav")
    with wave.open(p, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * int(16000 * seconds))
    return p


class Slow(Fake):
    """A back-end that answers only after `delay` seconds (a Heimdall angle call that hangs)."""

    def __init__(self, name, vendor, answer, delay, **kw):
        super().__init__(name, vendor, answer=answer, **kw)
        self.delay = delay

    def complete(self, prompt, max_tokens, seed, system=None):
        import time as _t
        _t.sleep(self.delay)
        return super().complete(prompt, max_tokens, seed, system)


class SlowFail(Slow):
    """A back-end that fails only after `delay` seconds (a call abandoned at its deadline that never answers)."""

    def complete(self, prompt, max_tokens, seed, system=None):
        import time as _t
        _t.sleep(self.delay)
        raise P.Unavailable("HTTP 504 after the deadline")


def wait_for(path, kind, timeout=5.0):
    """The deadline log's lines once one of `kind` is in it (an abandoned thread ends on its own clock)."""
    import time as _t
    t0 = _t.time()
    while _t.time() - t0 < timeout:
        if os.path.exists(path):
            with open(path) as f:
                log = [json.loads(x) for x in f]
            if any(x["kind"] == kind for x in log):
                return log
        _t.sleep(0.05)
    raise AssertionError(f"no {kind} line in {timeout} s")


class TestDeadline(unittest.TestCase):
    """Orchestrator 22:40 ruling 5: one writer call never waits more than its deadline; it fails over to the next
    back-end, and the failover is recorded. RULING 83 (a) (20:33 Nov 13): the abandoned call is booked at its PROMPT
    tokens at the listed input rate (not the upper bound of a full answer); a late answer's own figure replaces it."""

    def test_a_call_that_passes_its_deadline_fails_over_and_is_recorded(self):
        import tempfile
        import time as _t
        with tempfile.TemporaryDirectory() as d:
            slow = Slow("heimdall:deepseek", "heimdall", '{"ok": 1}', delay=0.8, family="deepseek",
                        usage={"in": 1000, "out": 100, "usd_reported": 0.0123})
            next_ = Fake("heimdall:qwen", "heimdall", answer='{"ok": 2}', family="qwen")
            r = router(d, [slow, next_], {"angle_write": ["heimdall:deepseek", "heimdall:qwen"]},
                       spend_path=os.path.join(d, "SPEND.json"), limit_usd=50.0,
                       deadline_log=os.path.join(d, "DEADLINES.jsonl"))
            t0 = _t.time()
            rep = r.call("angle_write", "p", 100, 7, deadline_s=0.3)
            with open(os.path.join(d, "DEADLINES.jsonl")) as f:                          # item 55: the evidence
                log = [json.loads(x) for x in f]
            self.assertEqual([(x["kind"], x["model"], x["prompt_chars"], x["max_tokens"], x["deadline_s"]) for x in log],
                             [("missed_deadline", "heimdall:deepseek", 1, 100, 0.3)])
            self.assertLess(_t.time() - t0, 1.5)                       # never waited for the slow one
            self.assertEqual((rep.backend, rep.text), ("heimdall:qwen", '{"ok": 2}'))
            self.assertIn("no answer within 0 s", rep.tried[0][1])   # the failover is recorded on the reply
            self.assertIn("abandoned at the deadline; booked at its prompt tokens", rep.tried[0][1])
            led = json.load(open(os.path.join(d, "SPEND.json")))
            booked = slow.prompt_usd("p")                              # ruling 83 (a): 201 tokens at $10 / 1M
            self.assertAlmostEqual(booked, 201 * 10 / 1e6, places=9)
            self.assertLess(booked, slow.upper_usd("p", 100) / 5)     # not the upper bound of a full answer
            self.assertEqual(led["by_backend"]["heimdall:deepseek"]["calls"], 1)
            self.assertAlmostEqual(led["by_backend"]["heimdall:deepseek"]["usd_estimate"], booked, places=6)
            self.assertAlmostEqual(led["usd_unreported_estimate"], booked + next_.usd({"in": 1000, "out": 100}),
                                   places=6)                           # the answer that was used: no vendor figure
            self.assertAlmostEqual(log[0]["booked_usd"], booked, places=9)
            self.assertEqual(led["reserved"], {})                      # no reservation left behind
            log = wait_for(os.path.join(d, "DEADLINES.jsonl"), "late_answer")   # then the vendor's figure arrives
            late = [x for x in log if x["kind"] == "late_answer"]
            self.assertEqual([(x["model"], x["usd_reported"], x["replaced"], x["booked_usd"]) for x in late],
                             [("heimdall:deepseek", 0.0123, True, booked)])
            led = json.load(open(os.path.join(d, "SPEND.json")))
            b = led["by_backend"]["heimdall:deepseek"]
            self.assertEqual((b["calls"], b["in"], b["out"], b["reported_calls"], led["late_answers"]),
                             (1, 1000, 100, 1, 1))                     # still one call, now with its own counts
            self.assertAlmostEqual(b["usd_reported"], 0.0123, places=9)
            self.assertAlmostEqual(b["usd_estimate"], slow.usd({"in": 1000, "out": 100}), places=6)
            self.assertAlmostEqual(led["usd_reported"], 0.0123, places=9)        # the booking is replaced, not added
            self.assertAlmostEqual(led["usd_unreported_estimate"], next_.usd({"in": 1000, "out": 100}), places=6)
            self.assertAlmostEqual(led["usd_estimate"], slow.usd({"in": 1000, "out": 100}) +
                                   next_.usd({"in": 1000, "out": 100}), places=6)
            self.assertEqual(led["reserved"], {})

    def test_ruling_83_a_a_late_error_leaves_the_booking_and_a_late_answer_without_a_figure_is_its_estimate(self):
        import tempfile
        for cls, usage, kind in ((SlowFail, None, "late_error"), (Slow, {"in": 3000, "out": 500}, "late_answer")):
            with tempfile.TemporaryDirectory() as d:
                slow = cls("heimdall:glm", "heimdall", '{"ok": 1}', delay=0.5, family="glm", usage=usage)
                next_ = Fake("heimdall:qwen", "heimdall", answer='{"ok": 2}', family="qwen",
                             usage={"in": 10, "out": 10, "usd_reported": 0.001})
                path = os.path.join(d, "DEADLINES.jsonl")
                r = router(d, [slow, next_], {"check": ["heimdall:glm", "heimdall:qwen"]},
                           spend_path=os.path.join(d, "SPEND.json"), limit_usd=50.0, limit_basis="reported",
                           deadline_log=path)
                self.assertEqual(r.call("check", "pp", 100, 7, deadline_s=0.1).backend, "heimdall:qwen")
                booked = slow.prompt_usd("pp")
                self.assertAlmostEqual(r.spent(), booked + 0.001, places=6)   # the reported basis: booking + figure
                log = wait_for(path, kind)
                led = json.load(open(os.path.join(d, "SPEND.json")))
                if kind == "late_error":                               # no answer: the booking stands
                    self.assertIn("HTTP 504", [x for x in log if x["kind"] == kind][0]["error"])
                    self.assertAlmostEqual(led["usd_unreported_estimate"], booked, places=6)
                    self.assertNotIn("late_answers", led)
                else:                                                  # an answer, no vendor figure: its estimate
                    est = slow.usd(usage)
                    self.assertAlmostEqual(led["usd_unreported_estimate"], est, places=6)
                    self.assertAlmostEqual(r.spent(), est + 0.001, places=6)
                    self.assertIsNone([x for x in log if x["kind"] == kind][0]["usd_reported"])

    def test_ruling_83_a_an_unreadable_ledger_at_the_deadline_stops_the_call_and_the_miss_is_logged(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            spend, path = os.path.join(d, "SPEND.json"), os.path.join(d, "DEADLINES.jsonl")

            class Corrupts(Slow):                                       # the ledger breaks while the call is out
                def complete(self, prompt, max_tokens, seed, system=None):
                    with open(spend, "w") as f:
                        f.write("{ corrupt")
                    return super().complete(prompt, max_tokens, seed, system)
            slow = Corrupts("heimdall:glm", "heimdall", '{"ok": 1}', delay=0.4, family="glm")
            next_ = Fake("heimdall:qwen", "heimdall", answer='{"ok": 2}', family="qwen")
            r = router(d, [slow, next_], {"check": ["heimdall:glm", "heimdall:qwen"]}, spend_path=spend,
                       limit_usd=50.0, deadline_log=path)
            with self.assertRaises(P.SpendLimit):                       # fail closed: no paid call on an unreadable
                r.call("check", "pp", 100, 7, deadline_s=0.1)          # total, as before
            self.assertEqual(next_.calls, 0)
            with open(path) as f:                                       # the miss is on record all the same
                self.assertEqual([json.loads(x)["kind"] for x in f], ["missed_deadline"])
            import time as _t
            _t.sleep(0.6)                                               # the abandoned thread ends: nothing to do
            with open(path) as f:
                self.assertEqual([json.loads(x)["kind"] for x in f], ["missed_deadline"])
            self.assertEqual(open(spend).read(), "{ corrupt")          # never overwritten

    def test_ruling_83_a_a_late_answer_that_cannot_be_booked_is_on_record_and_the_booking_stands(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            spend, path = os.path.join(d, "SPEND.json"), os.path.join(d, "DEADLINES.jsonl")
            slow = Slow("heimdall:glm", "heimdall", '{"ok": 1}', delay=0.5, family="glm",
                        usage={"in": 1000, "out": 100, "usd_reported": 0.0123})
            next_ = Fake("heimdall:qwen", "heimdall", answer='{"ok": 2}', family="qwen")
            r = router(d, [slow, next_], {"check": ["heimdall:glm", "heimdall:qwen"]}, spend_path=spend,
                       limit_usd=50.0, deadline_log=path)
            r.call("check", "pp", 100, 7, deadline_s=0.1)
            with open(spend, "w") as f:                                  # the ledger breaks before the late answer
                f.write("{ corrupt")
            late = [x for x in wait_for(path, "late_answer") if x["kind"] == "late_answer"]
            self.assertEqual((late[0]["replaced"], late[0]["usd_reported"]), (False, 0.0123))
            self.assertIn("SpendLimit", late[0]["ledger_error"])
            self.assertEqual(open(spend).read(), "{ corrupt")

    def test_ruling_83_a_the_booking_always_comes_before_the_late_answer(self):
        import threading
        go, order = threading.Event(), []

        def fn():                                                       # answers only once the test lets it
            go.wait(5)
            order.append("answered")
            return "late"

        def abandon():
            order.append("booked")
            go.set()                                                    # the answer races the booking
            import time as _t
            _t.sleep(0.3)
            order.append("booked done")
            return {"k": 1}
        done = threading.Event()

        def late(ab, value, error):
            order.append(("late", ab, value, error))
            done.set()
        with self.assertRaises(P.DeadlineExceeded):
            P._within(0.05, fn, on_abandon=abandon, on_late=late)
        self.assertTrue(done.wait(5))
        self.assertEqual(order, ["booked", "answered", "booked done", ("late", {"k": 1}, "late", None)])
        self.assertEqual(P._within(1.0, lambda: 7, on_abandon=abandon, on_late=late), 7)   # in time: neither runs
        self.assertEqual(len(order), 4)

    @staticmethod
    def lines(path):
        with open(path) as f:
            return len(f.read().splitlines())

    def test_item_55_a_slow_answer_is_logged_and_no_log_writes_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            class Took(Fake):                                           # a back-end reports its own seconds
                def complete(self, prompt, max_tokens, seed, system=None):
                    text, usage, _ = super().complete(prompt, max_tokens, seed, system)
                    return text, usage, 0.25
            slow = Took("heimdall:deepseek", "heimdall", answer='{"ok": 1}', family="deepseek")
            path = os.path.join(d, "DEADLINES.jsonl")
            r = router(d, [slow], {"check": ["heimdall:deepseek"]}, deadline_log=path, slow_log_s=0.2)
            r.call("check", "pp", 50, 7)                                # no deadline, answered in 0.25 s >= 0.2 s
            with open(path) as f:
                log = [json.loads(x) for x in f]
            self.assertEqual([(x["kind"], x["prompt_chars"], x["in"], x["out"]) for x in log],
                             [("answered_slowly", 2, 1000, 100)])
            self.assertGreaterEqual(log[0]["seconds"], 0.2)
            fast = Fake("heimdall:qwen", "heimdall", answer="{}")
            router(d, [fast], {"check": ["heimdall:qwen"]}, deadline_log=path, slow_log_s=0.2).call("check", "p")
            self.assertEqual(self.lines(path), 1)   # a fast answer is not evidence
            router(d, [Took("heimdall:x", "heimdall", answer="{}")], {"check": ["heimdall:x"]},
                   slow_log_s=0.2).call("check", "p")                   # no deadline_log: nothing written
            self.assertEqual(self.lines(path), 1)

    def test_an_answer_inside_the_deadline_and_an_error_keep_their_meaning(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ok = Slow("heimdall:deepseek", "heimdall", '{"ok": 1}', delay=0.05)
            r = router(d, [ok], {"angle_write": ["heimdall:deepseek"]})
            self.assertEqual(r.call("angle_write", "p", 100, 7, deadline_s=5).text, '{"ok": 1}')
            bad = Fake("heimdall:deepseek", "heimdall", fail="HTTP 503")
            r2 = router(d, [bad], {"angle_write": ["heimdall:deepseek"]})
            with self.assertRaises(P.ProviderError) as cm:            # the back-end's own error, not a deadline
                r2.call("angle_write", "p", 100, 7, deadline_s=5)
            self.assertIn("HTTP 503", str(cm.exception))


class TestRouter(unittest.TestCase):
    def test_the_chain_fails_over_and_names_the_model_that_answered(self):
        with tempfile.TemporaryDirectory() as d:
            a = Fake("openai:x", "openai", fail="HTTP 429 insufficient_quota (final: account)")
            b = Fake("anthropic:y", "anthropic", answer='{"ok": 1}')
            r = router(d, [a, b], {"write": ["openai:x", "anthropic:y"]})
            rep = r.call("write", "p")
            self.assertEqual((rep.text, rep.backend, rep.vendor), ('{"ok": 1}', "anthropic:y", "anthropic"))
            self.assertEqual(rep.tried[0][0], "openai:x")
            r.call("write", "p2")
            self.assertEqual(a.calls, 1)                    # down for the rest of the run: not asked again

    def test_a_refused_request_skips_the_backend_for_that_call_only(self):
        with tempfile.TemporaryDirectory() as d:
            a = Fake("local:g", "local", fail=P.RequestRejected("prompt over the local context"), price=(0, 0))
            b = Fake("xai:z", "xai", answer='{"v": 1}')
            r = router(d, [a, b], {"verdict": ["local:g", "xai:z"]})
            self.assertEqual(r.call("verdict", "a long prompt").backend, "xai:z")
            self.assertNotIn("local:g", r.down)               # never down for the run
            a.fail, a.answer = None, '{"v": 2}'
            self.assertEqual(r.call("verdict", "a short prompt").backend, "local:g")

    def test_a_verdict_never_runs_on_the_vendors_or_families_of_the_text_it_judges(self):
        with tempfile.TemporaryDirectory() as d:
            a = Fake("openai:x", "openai", answer="{}")
            b = Fake("xai:z", "xai", answer='{"v": 1}')
            g = Fake("heimdall:gem", "heimdall", answer='{"v": 2}', family="gemma")
            r = router(d, [a, g, b], {"verdict": ["openai:x", "heimdall:gem", "xai:z"]})
            rep = r.call("verdict", "p", avoid_vendor={"openai", "anthropic"}, avoid_family={"gemma"})
            self.assertEqual(rep.backend, "xai:z")
            self.assertEqual((a.calls, g.calls), (0, 0))
            with self.assertRaises(P.ProviderError):
                router(d, [a], {"verdict": ["openai:x"]}).call("verdict", "p", avoid_vendor="openai")

    def test_every_backend_down_is_a_failed_role_never_a_pass(self):
        with tempfile.TemporaryDirectory() as d:
            r = router(d, [Fake("openai:x", "openai", fail="HTTP 503"), Fake("xai:z", "xai", fail="URLError")],
                       {"mine": ["openai:x", "xai:z", "heimdall:missing"]})
            with self.assertRaises(P.ProviderError) as cm:
                r.call("mine", "p")
            self.assertIn("HTTP 503", str(cm.exception))
            self.assertIn("not in config backends", str(cm.exception))
            with self.assertRaises(P.ProviderError):
                r.call("unknown_role", "p")

    def test_record_then_replay_offline_and_cached_is_not_replayed(self):
        with tempfile.TemporaryDirectory() as d:
            a = Fake("anthropic:y", "anthropic", answer='{"ok": 1}')
            rec = os.path.join(d, "rec")
            r = router(d, [a], {"write": ["anthropic:y"]}, record_dir=rec)
            first = r.call("write", "p", seed=7)
            self.assertEqual((first.replayed, first.cached), (False, False))
            again = r.call("write", "p", seed=7)              # a live run served the recording: cached, not replayed
            self.assertEqual((again.replayed, again.cached, a.calls), (False, True, 1))
            rp = router(d, [Fake("anthropic:y", "anthropic", fail="must not be called")], {"write": ["anthropic:y"]},
                        record_dir=rec, replay=True)
            rep = rp.call("write", "p", seed=7)
            self.assertEqual((rep.text, rep.backend, rep.replayed), ('{"ok": 1}', "anthropic:y", True))
            with self.assertRaises(P.ReplayMiss):
                rp.call("write", "p", seed=8)               # another attempt is its own exchange

    def test_a_rejected_reply_is_asked_again_never_served_again(self):
        with tempfile.TemporaryDirectory() as d:
            a = Fake("anthropic:y", "anthropic", answer="not json")
            r = router(d, [a], {"write": ["anthropic:y"]}, record_dir=os.path.join(d, "rec"))
            bad = r.call("write", "p")
            self.assertTrue(r.reject(bad, "not one JSON object"))
            a.answer = '{"ok": 1}'
            self.assertEqual((r.call("write", "p").text, a.calls), ('{"ok": 1}', 2))

    def test_ruling_48_the_limit_counts_vendor_reported_dollars(self):
        """Ruling 48 (07:02 Nov 13): the cap counts the vendors' own reported dollars, plus the estimate for a call
        whose vendor reports none; the price-table estimate (12x high on xAI) no longer binds."""
        with tempfile.TemporaryDirectory() as d:
            led = os.path.join(d, "SPEND.json")
            json.dump({"usd_estimate": 39.5, "calls": 400, "by_backend": {}, "by_role": {}, "reserved": {},
                       "usd_reported": 3.46, "usd_unreported_estimate": 1.81}, open(led, "w"))
            a = Fake("openai:x", "openai", answer="{}", usage={"in": 1000, "out": 100})        # no vendor figure
            rep = Fake("openai:y", "openai", answer="{}", usage={"in": 1000, "out": 100, "usd_reported": 0.001})
            p = "p" * 150_000                                       # ruling 121's reserve: 1.25 x (50,200 x $10/M +
            with self.assertRaises(P.SpendLimit):                   # 2,000 x $100/M) = $0.88; old basis: 39.5 + it > 40
                router(d, [a], {"write": ["openai:x"]}, spend_path=led, limit_usd=40).call("write", p)
            r = router(d, [a, rep], {"write": ["openai:x"], "judge": ["openai:y"]}, spend_path=led, limit_usd=12,
                       limit_basis="reported")
            self.assertAlmostEqual(r.spent(), 5.27, places=6)
            r.call("write", p)                                      # 5.27 + its upper bound < 12: it runs
            self.assertAlmostEqual(r.spent(), 5.27 + 0.02, places=6)                 # no figure: its estimate counts
            r.call("judge", p)
            self.assertAlmostEqual(r.spent(), 5.29 + 0.001, places=6)                # a figure: only the figure counts
            self.assertGreater(json.load(open(led))["usd_estimate"], 39.5)
            r.limit_usd = r.spent() + 0.05
            with self.assertRaises(P.SpendLimit):                   # spent + this call's upper bound > the limit
                r.call("write", p)
            self.assertEqual(json.load(open(led))["reserved"], {})
            with self.assertRaises(ValueError):
                router(d, [a], {"write": ["openai:x"]}, spend_path=led, limit_basis="dollars")
            json.dump({"usd_estimate": 1.0, "calls": 3, "by_backend": {}, "by_role": {}, "reserved": {}},
                      open(led, "w"))                       # calls, but no reported figures: never a silent 0.0
            with self.assertRaises(P.SpendLimit):
                r.spent()

    def test_ruling_118_heimdall_is_recorded_but_never_capped(self):
        """RULING 118 (05:40 ET Nov 16): the outside vendors' dollars are capped; Heimdall's are recorded in the same
        ledger but never reserved and never counted toward the limit (uncapped=("heimdall",)); the unreported
        estimate keeps no vendor split and counts whole; with no `uncapped` every back-end counts, as before."""
        with tempfile.TemporaryDirectory() as d:
            led = os.path.join(d, "SPEND.json")
            json.dump({"usd_estimate": 6.0, "calls": 10, "by_backend": {
                "heimdall:q": {"calls": 9, "in": 0, "out": 0, "usd_estimate": 5.0, "usd_reported": 4.0},
                "xai:g": {"calls": 1, "in": 0, "out": 0, "usd_estimate": 1.0, "usd_reported": 0.9}},
                "by_role": {}, "reserved": {}, "usd_reported": 4.9, "usd_unreported_estimate": 0.05}, open(led, "w"))
            h = Fake("heimdall:q", "heimdall", answer="{}", usage={"in": 1000, "out": 100, "usd_reported": 0.5})
            x = Fake("xai:g", "xai", answer="{}", usage={"in": 1000, "out": 100, "usd_reported": 0.01})
            kw = dict(spend_path=led, limit_usd=1.0, limit_basis="reported")
            r = router(d, [h, x], {"write": ["heimdall:q"], "judge": ["xai:g"]}, uncapped=("heimdall",), **kw)
            self.assertAlmostEqual(r.spent(), 0.95, places=6)          # the outside figure plus the whole unreported
            r.call("write", "p" * 400_000)                             # an upper bound over $4: neither reserved nor
            led_ = json.load(open(led))                                # refused
            self.assertAlmostEqual(led_["by_backend"]["heimdall:q"]["usd_reported"], 4.5, places=6)   # recorded
            self.assertAlmostEqual(r.spent(), 0.95, places=6)                                        # never counted
            with self.assertRaises(P.SpendLimit):
                r.call("judge", "p")                    # 0.95 + its reserve ($0.25: ruling 121's x 1.25) > $1.00
            self.assertEqual((h.calls, x.calls, json.load(open(led))["reserved"]), (1, 0, {}))
            r.limit_usd = 1.25
            r.call("judge", "p")                                       # it fits under a higher cap: counted
            self.assertAlmostEqual(r.spent(), 0.96, places=6)
            every = router(d, [h, x], {"write": ["heimdall:q"]}, **kw)          # no `uncapped`: all counted, as before
            self.assertAlmostEqual(every.spent(), 4.9 + 0.5 + 0.01 + 0.05, places=6)
            with self.assertRaises(P.SpendLimit):
                every.call("write", "p")
            est = router(d, [h, x], {"write": ["heimdall:q"]}, spend_path=led, limit_usd=1.0, uncapped=("heimdall",))
            self.assertAlmostEqual(est.spent(), json.load(open(led))["by_backend"]["xai:g"]["usd_estimate"],
                                   places=6)                           # the estimate basis: the capped vendors' own

    def test_the_spend_guard_reserves_the_upper_bound_and_never_passes_the_limit(self):
        with tempfile.TemporaryDirectory() as d:
            led = os.path.join(d, "SPEND.json")
            a = Fake("openai:x", "openai", answer="{}", usage={"in": 400_000, "out": 0})        # $4.00 a call
            r = router(d, [a], {"write": ["openai:x"]}, spend_path=led, limit_usd=10)
            p = "p" * 1_200_000             # ruling 121's reserve: 1.25 x (400,200 x $10/M + 2,000 x $100/M) = $5.25
            #   (its characters / 3 as tokens: this prompt bills 400,000, three characters a token)
            r.call("write", p)
            r.call("write", p)
            with self.assertRaises(P.SpendLimit):
                r.call("write", p)                                # 8.00 + 5.25 > 10: refused BEFORE it runs
            d_ = json.load(open(led))
            self.assertEqual((d_["calls"], a.calls, d_["reserved"]), (2, 2, {}))
            self.assertLessEqual(d_["usd_estimate"], 10)
            free = Fake("local:g", "local", answer="{}", price=(0, 0))
            rf = router(d, [free], {"write": ["local:g"]}, spend_path=led, limit_usd=1)
            self.assertEqual(rf.call("write", "p").backend, "local:g")      # a free back-end is never stopped

    def test_an_unreadable_ledger_stops_every_paid_call_and_a_failed_call_releases_its_reservation(self):
        with tempfile.TemporaryDirectory() as d:
            led = os.path.join(d, "SPEND.json")
            open(led, "w").write("{ corrupt")
            r = router(d, [Fake("openai:x", "openai", answer="{}")], {"write": ["openai:x"]}, spend_path=led)
            with self.assertRaises(P.SpendLimit):
                r.call("write", "p")
            self.assertEqual(open(led).read(), "{ corrupt")      # never overwritten from zero
            os.remove(led)
            r2 = router(d, [Fake("openai:x", "openai", fail="HTTP 503")], {"write": ["openai:x"]}, spend_path=led)
            with self.assertRaises(P.ProviderError):
                r2.call("write", "p")
            self.assertEqual(json.load(open(led))["reserved"], {})

    def test_transcription_runs_its_own_chain_with_failover_record_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            res = {"text": "Bitcoin is not going to zero.", "segments": [{"speaker": "A", "start": 0.1, "end": 1.9,
                                                                           "text": "Bitcoin is not going to zero."}]}
            a = FakeSTT("openai_stt:t", "openai", fail="HTTP 429 insufficient_quota (final: account)")
            b = FakeSTT("elevenlabs_stt:s", "elevenlabs", result=res)
            rec = os.path.join(d, "rec")
            r = router(d, [a, b], {"transcribe": ["openai_stt:t", "elevenlabs_stt:s"]}, record_dir=rec)
            got, rep = r.transcribe("transcribe", wav(d))
            self.assertEqual((got, rep.backend, rep.tried[0][0]), (res, "elevenlabs_stt:s", "openai_stt:t"))
            rp = router(d, [FakeSTT("openai_stt:t", "openai", fail="x"), FakeSTT("elevenlabs_stt:s", "elevenlabs",
                                                                                 fail="must not be called")],
                        {"transcribe": ["openai_stt:t", "elevenlabs_stt:s"]}, record_dir=rec, replay=True)
            got2, rep2 = rp.transcribe("transcribe", wav(d))
            self.assertEqual((got2, rep2.replayed), (res, True))

    def test_the_local_backend_without_its_gpu_lease_is_unavailable(self):
        b = P.LocalBackend("local:gemma3:27b", {"model": "gemma3:27b"}, "/nonexistent", llm=None)
        with self.assertRaises(P.Unavailable):
            b.complete("p", 10, 7)

    def test_the_shipped_config_keeps_every_verdict_off_every_possible_writer(self):
        cfg = json.load(open(P.CONFIG))
        be = cfg["backends"]
        for name, spec in be.items():
            self.assertTrue(spec.get("family"), name)                           # law L-x: model family named
            if spec["vendor"] == "heimdall":
                self.assertTrue(spec.get("base_url"), name)
        for role, spec in cfg["roles"].items():
            if role == "trend_brief":
                self.assertIn("fallback", spec)              # the free local baseline is its second back-end
                continue
            if role == "out_edge":                           # RULING 162 (1): ONE model on purpose, the render's own
                self.assertEqual(spec["chain"], ["heimdall:qwen/qwen3.8-27b@low"])   # question asked the render's
                continue                                     # way; no answer is UNVERIFIED (ruling 160 (2a))
            self.assertGreaterEqual(len(spec["chain"]), 2, role)
            for b in spec["chain"]:
                self.assertIn(b, be, (role, b))
        local = [n for n, s in be.items() if s["vendor"] == "local"]
        self.assertEqual(cfg["roles"]["mine"]["chain"][0], local[0])             # Ultron first (L-x)
        self.assertTrue(all(be[b]["vendor"].endswith("_stt") for b in cfg["roles"]["transcribe"]["chain"]))
        for role in ("fidelity_verdict", "context_verdict", "viewer_takeaway", "coherence_verdict"):
            for writer in cfg["roles"]["angle_write"]["chain"]:
                w = be[writer]
                left = [b for b in cfg["roles"][role]["chain"]
                        if be[b]["vendor"] != w["vendor"] and be[b]["family"] != w["family"]]
                self.assertGreaterEqual(len(left), 2, (role, writer))           # still a chain, never one back-end
        miners = cfg["roles"]["mine"]["chain"]
        for m in miners:
            left = [b for b in cfg["roles"]["exclusion_verdict"]["chain"] if b != m]
            self.assertGreaterEqual(len(left), 2, m)

    def test_role_model_maps_failures_into_select_by_id(self):
        import select_by_id as SB
        with tempfile.TemporaryDirectory() as d:
            r = router(d, [Fake("openai:x", "openai", fail="HTTP 503")], {"story": ["openai:x"]})
            with self.assertRaises(SB.ModelError):
                P.RoleModel(r, "story").complete("p", 10, 7)
            ok = router(d, [Fake("xai:z", "xai", answer='{"story": [], "claim": null}')], {"story": ["xai:z"]})
            text, meta = P.RoleModel(ok, "story").complete("p", 10, 7)
            self.assertEqual(meta["backend"], "xai:z")



class TestRuling85Routing(unittest.TestCase):
    """RULING 85 (21:15 Nov 13): Heimdall first for every verdict, Grok last, behind a switch; the two-family rule kept
    INSIDE Heimdall (each family its own maker); the 20:33 order: ruling 82's 120 s on Heimdall for every verdict role,
    and an answer out of contract moves on (providers.call_parsed)."""

    def cfg(self, d, mode="today"):
        p = os.path.join(d, "cfg.json")
        json.dump({"schema": "pp.providers/1",
                   "backends": {"xai:grok": {"vendor": "xai", "model": "grok", "family": "grok"},
                                "heimdall:deepseek": {"vendor": "heimdall", "model": "deepseek", "family": "deepseek"},
                                "heimdall:glm": {"vendor": "heimdall", "model": "glm", "family": "glm"},
                                "heimdall:qwen": {"vendor": "heimdall", "model": "qwen", "family": "qwen"}},
                   "roles": {"coherence_verdict": {"chain": ["xai:grok", "heimdall:deepseek", "heimdall:glm",
                                                             "heimdall:qwen"]},
                             "mine": {"chain": ["heimdall:qwen", "xai:grok"]}},
                   "routing": {"mode": mode, "verdict_roles": ["coherence_verdict"],
                               "verdict_deadline_s": {"heimdall": 120},
                               "heimdall_first": {"coherence_verdict": ["heimdall:deepseek", "heimdall:glm",
                                                                        "heimdall:qwen", "xai:grok"]}}}, open(p, "w"))
        return p

    def fakes(self):
        return [Fake("xai:grok", "xai", answer="x", family="grok"),
                Fake("heimdall:deepseek", "heimdall", answer="d", family="deepseek"),
                Fake("heimdall:glm", "heimdall", answer="g", family="glm"),
                Fake("heimdall:qwen", "heimdall", answer="q", family="qwen")]

    def router(self, d, mode=None, cfg_mode="today"):
        r = P.Router(self.cfg(d, cfg_mode), env_path="/nonexistent", routing=mode)
        fs = self.fakes()
        if r.routing == "heimdall_first":          # the router's own init re-keyed its real back-ends; fakes too
            for b in fs:
                if b.vendor == "heimdall":
                    b.gateway, b.vendor = b.vendor, f"heimdall/{b.family}"
        r.backends = {b.name: b for b in fs}
        return r

    def test_today_is_unchanged_and_heimdall_first_puts_grok_last(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            t = self.router(d)
            self.assertEqual(t.routing, "today")
            self.assertEqual(t.call("coherence_verdict", "p").backend, "xai:grok")
            self.assertEqual(t.chain("mine"), ["heimdall:qwen", "xai:grok"])
            h = self.router(d, "heimdall_first")
            self.assertEqual(h.chain("coherence_verdict"), ["heimdall:deepseek", "heimdall:glm", "heimdall:qwen",
                                                            "xai:grok"])
            self.assertEqual(h.chain("mine"), ["heimdall:qwen", "xai:grok"])   # a role the routing names not: as is
            self.assertEqual(h.call("coherence_verdict", "p").backend, "heimdall:deepseek")
            self.assertEqual(self.router(d, cfg_mode="heimdall_first").routing, "heimdall_first")  # the config's mode
            with self.assertRaises(ValueError):
                P.Router(self.cfg(d), env_path="/nonexistent", routing="grok_only")

    def test_the_two_family_rule_inside_heimdall(self):
        """A Heimdall writer (deepseek) is judged by another Heimdall family (glm) under heimdall_first; today the
        vendor rule leaves only Grok; the router's own init re-keys a real Heimdall back-end's vendor."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            h = self.router(d, "heimdall_first")
            r = h.call("coherence_verdict", "p", avoid_vendor={"heimdall/deepseek"}, avoid_family={"deepseek"})
            self.assertEqual((r.backend, r.vendor), ("heimdall:glm", "heimdall/glm"))
            t = self.router(d)
            r = t.call("coherence_verdict", "p", avoid_vendor={"heimdall"}, avoid_family={"deepseek"})
            self.assertEqual(r.backend, "xai:grok")
            real = P.Router(self.cfg(d), env_path="/nonexistent", routing="heimdall_first")
            b = real.backends["heimdall:glm"]
            self.assertEqual((b.vendor, P.gateway(b), real.backends["xai:grok"].vendor), ("heimdall/glm", "heimdall",
                                                                                           "xai"))
            self.assertEqual(P.gateway(P.Router(self.cfg(d), env_path="/nonexistent").backends["heimdall:glm"]),
                             "heimdall")

    def test_a_verdict_role_gets_120_s_on_heimdall_only(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            h = self.router(d, "heimdall_first")
            self.assertEqual(h.role_deadline("coherence_verdict", h.backends["heimdall:glm"]), 120.0)
            self.assertIsNone(h.role_deadline("coherence_verdict", h.backends["xai:grok"]))
            self.assertIsNone(h.role_deadline("mine", h.backends["heimdall:qwen"]))
            slow = Slow("heimdall:deepseek", "heimdall/deepseek", "d", delay=0.6, family="deepseek")
            slow.gateway = "heimdall"
            h.backends["heimdall:deepseek"] = slow
            h.config["routing"]["verdict_deadline_s"] = {"heimdall": 0.1}
            r = h.call("coherence_verdict", "p")                 # deepseek is abandoned at 0.1 s: glm answers
            self.assertEqual(r.backend, "heimdall:glm")
            self.assertIn("abandoned at the deadline", r.tried[0][1])

    def test_the_real_config_bounds_today_as_ruled_and_heimdall_first_everywhere(self):
        """The 20:33 order bounds fidelity, coherence, step B, speaker and exclusion (120 s on Heimdall); step A's
        first screen and step C stay unbounded today (8 clips a call); under heimdall_first every verdict is bounded."""
        today, hf = P.Router(env_path="/nonexistent"), P.Router(env_path="/nonexistent", routing="heimdall_first")
        ds, xs = "heimdall:deepseek/deepseek-v4.1-flash", "xai:grok-4.20-0309-reasoning"
        for role in ("fidelity_verdict", "coherence_verdict", "viewer_takeaway", "speaker_verdict",
                     "exclusion_verdict"):
            self.assertEqual((today.role_deadline(role, today.backends[ds]), hf.role_deadline(role, hf.backends[ds])),
                             (120.0, 120.0), role)
            self.assertIsNone(today.role_deadline(role, today.backends[xs]))
        self.assertIsNone(today.role_deadline("context_verdict", today.backends[ds]))
        self.assertEqual(hf.role_deadline("context_verdict", hf.backends[ds]), 120.0)
        self.assertIsNone(hf.role_deadline("angle_write", hf.backends[ds]))   # the writer keeps ruling 5's 300 s

    def test_call_parsed_moves_on_past_an_answer_out_of_contract(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            h = self.router(d, "heimdall_first")
            h.backends["heimdall:deepseek"].answer = "not json"
            r, v = P.call_parsed(h, "coherence_verdict", "p", lambda t: {"d": 1, "g": 2}[t])
            self.assertEqual((r.backend, v), ("heimdall:glm", 2))
            for b in h.backends.values():
                b.answer = "bad"
            with self.assertRaises(P.ProviderError) as e:
                P.call_parsed(h, "coherence_verdict", "p", lambda t: {"d": 1}[t])
            self.assertIn("answers out of contract", str(e.exception))
            self.assertEqual({n: b.calls for n, b in h.backends.items()},          # the second run asks each model
                             {"heimdall:deepseek": 2, "heimdall:glm": 2, "heimdall:qwen": 1, "xai:grok": 1})  # once

    def test_the_writes_keep_their_gateway(self):
        """package.build: every write stays on the angle's GATEWAY, so a Heimdall write may still fail over
        deepseek -> qwen under heimdall_first, and Grok never writes there."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            h = self.router(d, "heimdall_first")
            writers = ["heimdall:deepseek", "heimdall:qwen", "xai:grok"]
            avoid = {P.gateway(h.backends[n]) for n in writers} - {P.gateway(h.backends["heimdall:deepseek"])}
            self.assertEqual(avoid, {"xai"})
            self.assertFalse({h.backends["heimdall:qwen"].vendor} & avoid)


class TestRuling86Shadow(TestRuling85Routing):
    """RULING 86 (21:18 Nov 13): the first pins under Heimdall-first are judged twice: Heimdall's families decide, and
    Grok is asked the same prompt in SHADOW (recorded to shadow_log, never deciding)."""

    def shadow_router(self, d, **kw):
        r = P.Router(self.cfg(d), env_path="/nonexistent", routing="heimdall_first", shadow={"*": "xai:grok"},
                     shadow_log=os.path.join(d, "SHADOW.jsonl"), **kw)
        fs = self.fakes()
        for b in fs:
            if b.vendor == "heimdall":
                b.gateway, b.vendor = b.vendor, f"heimdall/{b.family}"
        r.backends = {b.name: b for b in fs}
        return r

    def lines(self, d):
        p = os.path.join(d, "SHADOW.jsonl")
        return [json.loads(x) for x in open(p)] if os.path.exists(p) else []

    def test_a_heimdall_verdict_is_asked_of_grok_in_shadow_and_grok_never_decides(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = self.shadow_router(d)
            rep = r.call("coherence_verdict", "the prompt", 500, 7)
            self.assertEqual((rep.backend, rep.text), ("heimdall:deepseek", "d"))      # Heimdall decides
            self.assertEqual(r.shadow_wait(5), 0)
            got = self.lines(d)
            self.assertEqual([(x["role"], x["prompt"], x["deciding"]["backend"], x["deciding"]["text"],
                               x["shadow"]["backend"], x["shadow"]["text"]) for x in got],
                             [("coherence_verdict", "the prompt", "heimdall:deepseek", "d", "xai:grok", "x")])
            self.assertEqual(r.backends["xai:grok"].calls, 1)
            r.call("mine", "p")                                   # not a verdict: no shadow
            r.backends["heimdall:deepseek"].fail = "down"
            r.backends["heimdall:glm"].fail = "down"
            r.backends["heimdall:qwen"].fail = "down"
            self.assertEqual(r.call("coherence_verdict", "q").backend, "xai:grok")   # Grok decided: nothing to shadow
            self.assertEqual(r.shadow_wait(5), 0)
            self.assertEqual(len(self.lines(d)), 1)

    def test_a_shadow_that_fails_is_on_record_and_stops_nothing(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = self.shadow_router(d)
            r.backends["xai:grok"].fail = "xAI is down"
            self.assertEqual(r.call("coherence_verdict", "p").text, "d")
            self.assertEqual(r.shadow_wait(5), 0)
            (x,) = self.lines(d)
            self.assertIn("xAI is down", x["shadow"]["error"])

    def test_a_recorded_verdict_is_shadowed_too_and_the_shadow_back_end_must_exist(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = self.shadow_router(d, record_dir=os.path.join(d, "rec"))
            r.call("coherence_verdict", "p")
            r.shadow_wait(5)
            r.call("coherence_verdict", "p")                      # served from its recording
            r.shadow_wait(5)
            got = self.lines(d)
            self.assertEqual([x["deciding"]["cached"] for x in got], [False, True])
            self.assertEqual([x["shadow"]["cached"] for x in got], [False, True])   # the shadow's own recording
            self.assertEqual(r.backends["xai:grok"].calls, 1)
            with self.assertRaises(ValueError):
                P.Router(self.cfg(d), env_path="/nonexistent", shadow={"*": "xai:nope"})

    def test_ruling_115_a_verdict_types_own_shadow_asked_on_a_chain_of_its_own(self):
        """RULING 115: the hook job (Grok decides) is shadowed by qwen, keyed "<role>:<kind>", on a chain of its own;
        every other verdict of the role keeps the role's ("*") shadow; each record names its kind."""
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r = P.Router(self.cfg(d), env_path="/nonexistent", routing="heimdall_first",
                         shadow={"*": "xai:grok", "coherence_verdict:hook": "heimdall:qwen"},
                         shadow_log=os.path.join(d, "SHADOW.jsonl"), chains={"coherence_verdict:hook": ["xai:grok"]})
            fs = self.fakes()
            for b in fs:
                if b.vendor == "heimdall":
                    b.gateway, b.vendor = b.vendor, f"heimdall/{b.family}"
            r.backends = {b.name: b for b in fs}
            self.assertEqual(r.call("coherence_verdict", "the hook", 500, 7, kind="hook").backend, "xai:grok")
            self.assertEqual(r.call("coherence_verdict", "a line-up", 500, 7, kind="coherence").backend,
                             "heimdall:deepseek")
            self.assertEqual(r.shadow_wait(5), 0)
            got = sorted((x["kind"], x["prompt"], x["deciding"]["backend"], x["shadow"]["backend"])
                         for x in self.lines(d))
            self.assertEqual(got, [("coherence", "a line-up", "heimdall:deepseek", "xai:grok"),
                                   ("hook", "the hook", "xai:grok", "heimdall:qwen")])
            self.assertEqual((r.chain("shadow86:coherence_verdict:hook"), r.chain("shadow86:coherence_verdict")),
                             (["heimdall:qwen"], ["xai:grok"]))
            self.assertEqual((r.backends["heimdall:qwen"].calls, r.backends["xai:grok"].calls), (1, 2))

class TestRuling121Reserve(unittest.TestCase):
    """RULING 121 (1) (orchestrator 11:25 ET Nov 16): the spend guard reserves a call at its prompt's characters / 3 as
    tokens, the output cap it is really sent, list price, times 1.25; and the xAI back-end is sent at most 12,000 output
    tokens (step A's 4,000 x 8 was 32,000: $0.80 of Grok output at list, more than the day's $1.00 had left)."""
    REPLIES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "package", "fixtures", "replies")

    def xai(self, cap=True, answer='{"ok": true}', frac=True):
        spec = dict(json.load(open(os.path.join(os.path.dirname(P.__file__), "model_providers.json")))["backends"][
            "xai:grok-4.20-0309-reasoning"])
        if not cap:
            spec.pop("max_out_cap", None)
        if not frac:                                  # at list (ruling 123 (1) then reserves Grok at 25 % of it)
            spec.pop("reserve_list_fraction", None)
        b = P.XAIBackend("xai:grok-4.20-0309-reasoning", spec, "/nonexistent")
        b.sent = []
        b.key = lambda name: "k"
        return b

    def test_the_reserve_is_characters_over_3_the_real_cap_list_price_x_1_25(self):
        b = self.xai()
        self.assertEqual((b.max_out(4000), b.max_out(1200), b.max_out(750)), (12000, 9600, 8000))
        self.assertEqual(self.xai(cap=False).max_out(4000), 32000)
        self.assertAlmostEqual(b.upper_usd("p" * 7800, 4000), 1.25 * ((2600 + 200) * 5e-6 + 12000 * 25e-6), places=6)
        self.assertAlmostEqual(b.upper_usd("p" * 7801, 4000, system="s"),             # 7,802 characters / 3 =
                               1.25 * ((2601 + 200) * 5e-6 + 12000 * 25e-6), places=6)    # 2,600.7: rounded up
        v = {"text": "t" * 30, "images": ["i", "i"]}
        self.assertEqual(P.Backend.prompt_tokens_reserve(v), 10 + 200 + 2 * P.IMAGE_TOKENS_UPPER)

    def test_grok_is_sent_the_capped_output(self):
        b = self.xai()
        seen = []
        saved = P._http_json
        P._http_json = lambda url, body, headers, timeout: (seen.append(body) or {
            "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}], "usage": {}})
        try:
            try:
                b.complete("p", 4000, 7)
            except Exception:                          # the reply's own handling is not under test: only what was sent
                pass
        finally:
            P._http_json = saved
        self.assertEqual(seen[0]["max_tokens"], 12000)

    def recorded(self):
        out = []
        for root, _, files in os.walk(self.REPLIES):
            for f in files:
                if not f.endswith(".json"):
                    continue
                d = json.load(open(os.path.join(root, f)))
                if str(d.get("backend")).startswith("xai:grok") and "context_verdict" in str(d.get("role")):
                    out.append(d)
        return out

    def test_no_recorded_grok_step_a_call_cost_more_than_its_reserve(self):
        """The ruling's check: on every recorded Grok step-A call, the reserve (with the cap it was really sent then,
        8 x its max_tokens) is at or above its reported cost; under the 12,000 cap, every call that stayed inside it."""
        calls, old, new = self.recorded(), self.xai(cap=False), self.xai()
        self.assertGreaterEqual(len(calls), 438)
        usd = lambda d: d["usage"].get("usd_reported", d.get("usd"))
        margin, cut = min((old.upper_usd(d["prompt"], d["max_tokens"], d.get("system")) - usd(d), i)
                          for i, d in enumerate(calls)), [d for d in calls if d["usage"]["out"] > 12000]
        self.assertGreaterEqual(margin[0], 0.10)                         # the tightest: +$0.1075 (the $0.40 of Nov 12)
        for d in calls:
            if d["usage"]["out"] <= 12000:
                self.assertLessEqual(usd(d), new.upper_usd(d["prompt"], d["max_tokens"], d.get("system")))
        self.assertTrue(cut)            # RULING 159 (3)(a), the verifier's row: this counted them ("4: none since the
        #   cap"); builds 164-167 recorded more, so it broke with no change in the guard. xAI's reasoning model can
        #   return MORE output than the max_tokens it is sent (14,411 and 12,949 on Nov 23 with 12,000 sent): the cap
        #   does not bound a call. What must hold is the next test's: no vendor-reported cost above its reserve.

    def test_every_vendor_reported_grok_cost_fits_its_reserve(self):
        """RULING 121 / 123 (1), on every recorded Grok call of every role that carries the vendor's own cost: the
        reserve the guard really holds (the router's reserve_list_fraction of the list reserve with the 12,000 cap, x
        1.25) is at or above that cost, the calls that ran past the cap included (tightest: $0.042 left, Nov 13)."""
        new, n, over = self.xai(), 0, 0
        frac = float(new.spec["reserve_list_fraction"])
        for root, _, files in os.walk(self.REPLIES):
            for f in files:
                d = json.load(open(os.path.join(root, f))) if f.endswith(".json") else {}
                if not (str(d.get("backend")).startswith("xai:grok") and "usd_reported" in (d.get("usage") or {})):
                    continue
                n, over = n + 1, over + (d["usage"]["out"] > 12000)
                self.assertLessEqual(d["usage"]["usd_reported"], frac * new.upper_usd(d["prompt"], d["max_tokens"],
                                                                                      d.get("system")), f)
        self.assertGreaterEqual((n, over > 0), (895, True))

    def test_a_step_a_call_fits_what_the_day_has_left(self):
        """The Fox step A of 11:03 ET: two excerpts, about 7,800 characters, max_tokens 4,000; $0.5835 spent of the
        $1.00 day. Capped, it reserves $0.39 and runs; with Grok's old 32,000 cap it reserves $1.02 and is refused."""
        with tempfile.TemporaryDirectory() as d:
            led = os.path.join(d, "SPEND.json")
            json.dump({"usd_estimate": 0.5835, "calls": 1, "by_backend": {"xai:grok-4.20-0309-reasoning": {
                "calls": 1, "in": 0, "out": 0, "usd_estimate": 0.5835, "usd_reported": 0.5835}},
                "by_role": {}, "reserved": {}, "usd_reported": 0.5835, "usd_unreported_estimate": 0.0}, open(led, "w"))
            for cap, fits in ((True, True), (False, False)):
                b = self.xai(cap=cap, frac=False)     # ruling 121's check is at list
                b.complete = lambda prompt, max_tokens, seed, system=None: ('{"ok": true}', {"in": 2000, "out": 3000}, 0.02)
                r = router(d, [b], {"context_verdict": [b.name]}, spend_path=led, limit_usd=1.0, limit_basis="reported")
                if fits:
                    self.assertEqual(r.call("context_verdict", "p" * 7800, 4000).text, '{"ok": true}')
                else:
                    with self.assertRaises(P.SpendLimit):
                        r.call("context_verdict", "p" * 7800, 4000)


class TestRuling154StandInJudge(unittest.TestCase):
    """RULING 154 (1) / 152 (2) (orchestrator Nov 23): in the never-empty pass (router.lx_soft) a verdict whose own
    list gives no answer (its judges the writer's vendor or family, or not answering) goes to (1) a Heimdall family
    that did not write, (2) any Heimdall family, (3) the paid model, the reply marked (ONE flag on the pin); never
    "every back-end unavailable ... same vendor". Never a writer's call, a probe or a panel seat; glm never judges
    (ruling 119); the clean pass: as before."""

    def rig(self, d, down=()):
        def mk(name, vendor, fam, gw):
            b = Fake(name, vendor, answer='{"ok": 1}', family=fam, fail="down (the test)" if fam in down else None)
            b.gateway = gw
            return b
        hs = [mk(f"heimdall:{f}", f"heimdall/{f}", f, "heimdall") for f in ("qwen", "deepseek", "gpt-oss", "glm")]
        x = mk("xai:grok", "xai", "grok", "xai")
        writers = [b.name for b in hs] + [x.name]
        r = router(d, hs + [x], {"coherence_verdict": [x.name], "angle_write": writers,
                                 "coherence_panel": [hs[0].name]})
        r.chains["angle_write"] = writers
        return r

    def ask(self, r, role="coherence_verdict", wrote=("xai", "grok")):
        return r.call(role, "p", avoid_vendor={wrote[0]}, avoid_family={wrote[1]})

    def test_the_ruled_order_and_the_mark(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            with self.assertRaises(P.ProviderError):                   # the clean pass: as before
                self.ask(r)
            r.lx_soft = True
            a = self.ask(r)                                             # Grok wrote; its own list is Grok alone
            self.assertEqual((a.backend, a.lx_soft["step"]), ("heimdall:qwen", 1))
            self.assertIn("same vendor as the text it judges", a.lx_soft["why"])
            b = self.ask(r, wrote=("heimdall/qwen", "qwen"))            # qwen wrote: Grok, its own judge, answers
            self.assertEqual((b.backend, b.lx_soft), ("xai:grok", None))
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("grok",))
            r.lx_soft = True
            b = self.ask(r, wrote=("heimdall/qwen", "qwen"))            # its judge down: a family that did not write
            self.assertEqual((b.backend, b.lx_soft["step"]), ("heimdall:deepseek", 1))
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("grok", "deepseek", "gpt-oss"))
            r.lx_soft = True
            c = self.ask(r, wrote=("heimdall/qwen", "qwen"))            # (2): any Heimdall family, the writer's too
            self.assertEqual((c.backend, c.lx_soft["step"]), ("heimdall:qwen", 2))
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("qwen", "deepseek", "gpt-oss"))
            r.lx_soft = True
            e = self.ask(r)                                             # (3): the paid model, though it wrote
            self.assertEqual((e.backend, e.lx_soft["step"]), ("xai:grok", 3))
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("deepseek", "gpt-oss"))               # Grok AND qwen wrote; both answer: (2) first
            r.lx_soft = True
            f = r.call("coherence_verdict", "p", avoid_vendor={"xai", "heimdall/qwen"}, avoid_family={"grok", "qwen"})
            self.assertEqual((f.backend, f.lx_soft["step"]), ("heimdall:qwen", 2))

    def test_step_a_takes_only_a_family_that_did_not_judge(self):
        """Step A's second screen must come from another family (package.second_screen; ruling 102 holds a clip with
        no verdict): only step (1) stands in there, never the first screen's own family or the paid model it is."""
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("deepseek", "gpt-oss"))               # only qwen (it screened first) and Grok up
            r.chains["context_verdict:step_a_second"] = ["xai:grok"]
            r.lx_soft = True
            with self.assertRaises(P.ProviderError):                   # no verdict: held, never a same-family answer
                r.call("context_verdict", "p", avoid_vendor={"heimdall/qwen", "xai"}, avoid_family={"qwen", "grok"},
                       kind="step_a_second")
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("deepseek",))
            r.chains["context_verdict:step_a_second"] = ["xai:grok"]
            r.lx_soft = True
            a = r.call("context_verdict", "p", avoid_vendor={"heimdall/qwen", "xai"}, avoid_family={"qwen", "grok"},
                       kind="step_a_second")
            self.assertEqual((a.backend, a.lx_soft["step"]), ("heimdall:gpt-oss", 1))   # an independent family

    def test_never_glm_a_writer_a_probe_or_a_panel_seat(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d, down=("grok", "qwen", "deepseek", "gpt-oss"))   # glm alone answers
            r.lx_soft = True
            with self.assertRaises(P.ProviderError) as cm:
                self.ask(r)
            self.assertIn("NO JUDGE ANSWERED, the stand-in judges included", str(cm.exception))   # never silent
        with tempfile.TemporaryDirectory() as d:
            r = self.rig(d)
            r.lx_soft = True
            r.chains["probe87:x"] = ["xai:grok"]
            for role in ("angle_write", "probe87:x", "coherence_panel"):
                with self.assertRaises(P.ProviderError, msg=role):
                    r.call(role, "p", avoid_vendor={"xai", "heimdall/qwen", "heimdall/deepseek", "heimdall/gpt-oss",
                                                    "heimdall/glm"}, avoid_family={"qwen"})
            self.assertIsNone(r.call("coherence_verdict", "p").lx_soft)    # no writer to avoid: never a stand-in


class TestRuling123Reserve(unittest.TestCase):
    """RULING 123 (1) (orchestrator 14:05 ET Nov 16): Grok's reserve at 25 % of list (x 1.25 kept), with a tripwire: the
    first call that bills above 25 % of the list price of what it used puts the reserve back to list for the rest of the
    day (the day's ledger), written in that ledger and announced."""

    def ledger(self, d, spent, name="led.json"):
        led = os.path.join(d, name)
        json.dump({"usd_estimate": spent, "calls": 1, "by_backend": {}, "by_role": {}, "reserved": {},
                   "usd_reported": spent, "usd_unreported_estimate": 0.0}, open(led, "w"))
        return led

    def grok(self, usd_reported):
        g = Fake("xai:g", "xai", answer="{}", price=(5, 25), usage={"in": 1000, "out": 2000, "usd_reported": usd_reported})
        g.spec["reserve_list_fraction"] = 0.25
        return g

    def test_a_quarter_of_list_until_a_call_bills_above_it_then_list_for_the_day(self):
        with tempfile.TemporaryDirectory() as d:
            led = self.ledger(d, 0.69)
            g = self.grok(0.01)                       # its usage at list: 1,000 x $5/M + 2,000 x $25/M = $0.055
            r = router(d, [g], {"judge": ["xai:g"]}, spend_path=led, limit_usd=1.0, limit_basis="reported")
            p = "p" * 3000                            # the reserve at list: 1.25 x (1,200 x $5/M + 12,000 x $25/M) = $0.38
            self.assertAlmostEqual(g.upper_usd(p, 12000), 0.3825, places=6)
            r.call("judge", p, 12000)                 # 0.69 + 0.38 > 1.00 at list; at 25 %: 0.69 + 0.096: it runs
            r.call("judge", p, 12000)                 # billed $0.01 <= 25 % of $0.055: still 25 %
            self.assertEqual((g.calls, json.load(open(led)).get("reserve_tripped")), (2, None))
            g._usage = {"in": 1000, "out": 2000, "usd_reported": 0.02}     # billed above 25 % of list ($0.01375)
            r.call("judge", p, 12000)
            trip = json.load(open(led))["reserve_tripped"]["xai:g"]
            self.assertEqual((trip["billed"], trip["list"], trip["fraction"], trip["reserved"]),
                             (0.02, 0.055, 0.25, round(0.3825 * 0.25, 6)))
            self.assertTrue(any(n.startswith("RESERVE BACK TO LIST: xai:g") for n in r.notices), r.notices)
            with self.assertRaises(P.SpendLimit):     # 0.73 + the list reserve 0.38 > 1.00: refused, for the day
                r.call("judge", p, 12000)
            self.assertEqual(g.calls, 3)
            day2 = router(d, [g], {"judge": ["xai:g"]}, spend_path=self.ledger(d, 0.69, "day2.json"), limit_usd=1.0,
                          limit_basis="reported")
            day2.call("judge", p, 12000)              # a new day's ledger: 25 % again
            self.assertEqual(g.calls, 4)

    def test_ruling_130_a_bill_above_its_reserve_trips_even_below_the_fraction_of_list(self):
        """RULING 130 (3): a reply whose usage runs past its output cap (a vision check's) bills a small share of the
        list price of its usage, so 'billed above the fraction of list' never fires; a bill above what was RESERVED for
        the call trips the reserve back to list for the day."""
        with tempfile.TemporaryDirectory() as d:
            led = self.ledger(d, 0.40)
            v = Fake("xai_vision:v", "xai", answer="{}", price=(5, 25),
                     usage={"in": 1000, "out": 30000, "usd_reported": 0.10})   # its usage at list: $0.755
            v.spec["reserve_list_fraction"] = 0.6
            r = router(d, [v], {"judge": ["xai_vision:v"]}, spend_path=led, limit_usd=0.80, limit_basis="reported")
            p = "p" * 3000                            # upper: 1.25 x (1,200 x $5/M + 12,000 x $25/M) = $0.3825
            r.call("judge", p, 12000)                 # reserved 0.6 x 0.3825 = $0.2295; billed $0.10: no trip
            self.assertIsNone(json.load(open(led)).get("reserve_tripped"))
            v._usage = {"in": 1000, "out": 30000, "usd_reported": 0.25}    # above its $0.2295 reserve, below 0.6 x $0.755
            r.call("judge", p, 12000)
            trip = json.load(open(led))["reserve_tripped"]["xai_vision:v"]
            self.assertEqual((trip["billed"], trip["reserved"]), (0.25, round(0.3825 * 0.6, 6)))
            self.assertIn("above its reserve", trip["why"])
            led2 = self.ledger(d, 0.40, "same_day.json")                    # 0.40 + 0.2295 fits 0.70; 0.40 + 0.3825 not
            json.dump(dict(json.load(open(led2)), reserve_tripped={"xai_vision:v": trip}), open(led2, "w"))
            r2 = router(d, [v], {"judge": ["xai_vision:v"]}, spend_path=led2, limit_usd=0.70, limit_basis="reported")
            with self.assertRaises(P.SpendLimit):     # tripped: at list for the rest of the day
                r2.call("judge", p, 12000)

    def test_ruling_130_the_vision_check_is_reserved_at_its_fraction(self):
        """RULING 130 (3): the configured vision back-end reserves its fraction of the list bound, not the whole."""
        import visual_pin as VP
        spec = json.load(open(P.CONFIG))["backends"]["xai_vision:grok-4.7"]
        with tempfile.TemporaryDirectory() as d:
            v = Fake("xai_vision:grok-4.7", "xai_vision", answer="{}", price=tuple(spec["price_usd_per_1m"]),
                     usage={"in": 3000, "out": 2000, "usd_reported": 0.01})
            v.spec.update({k: x for k, x in spec.items() if k in ("reserve_list_fraction", "min_out")})
            v.vision = True                           # an image back-end (the router's own test)
            v.upper_usd = P.VENDORS["xai_vision"]("xai_vision:grok-4.7", spec, env_path=os.devnull).upper_usd
            prompt = {"text": VP.PROMPT.format(n=12, text="x" * 400), "images": ["A"]}
            up = v.upper_usd(prompt, 1500)
            for spent, runs in ((0.70 - up * spec["reserve_list_fraction"] - 0.001, True),
                                (0.70 - up * spec["reserve_list_fraction"] + 0.001, False)):
                led = self.ledger(d, spent, f"l{spent:.4f}.json")
                r = router(d, [v], {"visual_check": ["xai_vision:grok-4.7"]}, spend_path=led, limit_usd=0.70,
                           limit_basis="reported")
                if runs:
                    r.call("visual_check", prompt, 1500)
                else:
                    with self.assertRaises(P.SpendLimit):
                        r.call("visual_check", prompt, 1500)

    def test_every_vendor_reported_vision_cost_fits_its_reserve(self):
        """THE EXECUTION OWNER, 11 Dec 2026 18:50 ET, item 3 ("if a vision call's estimate is simply too low, correct the
        estimate ... so one honest call cannot stop a day"): on every recorded xai_vision call that carries the vendor's
        own cost, the reserve the guard really holds (the configured reserve_list_fraction of the list bound, the
        recorded prompt's images counted) is at or above that cost. Under RULING 130 (3)'s 0.6 two did not fit: $0.1942
        on 3 Dec (booked, 8.3 % over) and $0.21051 on 11 Dec 16:38 ET (34,194 output tokens: 17.5 % over, which stopped
        the day D20261210). Reasoning tokens are not capped by max_tokens, so the bound is in list dollars on capped
        tokens and the bill is the vendor's dollars on all of them; the largest bills grow (28,400 output tokens on
        16 Nov, 31,337 on 3 Dec, 34,194 on 11 Dec)."""
        import re
        spec = json.load(open(P.CONFIG))["backends"]["xai_vision:grok-4.7"]
        b = P.VENDORS["xai_vision"]("xai_vision:grok-4.7", spec, env_path=os.devnull)
        frac = float(spec.get("reserve_list_fraction", 1.0))
        replies = os.path.join(os.path.dirname(P.CONFIG), "..", "tests", "package", "fixtures", "replies")
        img = re.compile(r"\n\[image sha256=[0-9a-f]{64}\]")
        n, seen = 0, set()
        for root, _, files in os.walk(replies):
            for f in files:
                if not f.endswith(".json"):
                    continue
                with open(os.path.join(root, f)) as fh:
                    d = json.load(fh)
                if d.get("backend") != "xai_vision:grok-4.7" or "usd_reported" not in (d.get("usage") or {}):
                    continue
                prompt = {"text": img.sub("", d["prompt"]), "images": ["A"] * len(img.findall(d["prompt"]))}
                reserve = frac * b.upper_usd(prompt, d["max_tokens"], d.get("system"))
                self.assertLessEqual(d["usage"]["usd_reported"], reserve + 1e-9, f)
                n += 1
                seen.add(round(d["usage"]["usd_reported"], 6))
        self.assertGreaterEqual(n, 95)
        self.assertIn(0.21051, seen)                  # the call that stopped D20261210 is among them

    def test_only_a_back_end_that_names_the_fraction_is_reserved_below_list(self):
        with tempfile.TemporaryDirectory() as d:
            led = self.ledger(d, 0.69)
            o = Fake("openai:o", "openai", answer="{}", price=(5, 25), usage={"in": 10, "out": 10, "usd_reported": 0.0})
            r = router(d, [o], {"judge": ["openai:o"]}, spend_path=led, limit_usd=1.0, limit_basis="reported")
            with self.assertRaises(P.SpendLimit):
                r.call("judge", "p" * 3000, 12000)    # list: 0.69 + 0.38 > 1.00


if __name__ == "__main__":
    unittest.main()
