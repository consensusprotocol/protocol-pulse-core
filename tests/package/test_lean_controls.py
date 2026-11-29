#!/usr/bin/env python3
"""pp-pathc STEP 6: the launcher's controls (tests/package/lean/controls.py and their wiring in lean_ops.run).
Every socket and name lookup is blocked in this process (setUpModule) and no test can reach the delivery channel:
controls.send refuses without the launcher's explicit opt-in, and the channel itself is stubbed where it is asked."""
import json
import os
import shutil
import socket
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for _p in ("pipeline", "tests/package", "tests/package/lean"):
    sys.path.insert(0, os.path.join(REPO, _p))
import controls as CT  # noqa: E402
import lean_ops as LO  # noqa: E402

_SAVED = {}
D1 = datetime(2026, 11, 29, 20, 0, tzinfo=timezone.utc)      # 15:00 ET: spend day 2026-11-28 (from 21:10 ET Nov 28)
D2 = datetime(2026, 11, 30, 3, 0, tzinfo=timezone.utc)       # 22:00 ET Nov 29: spend day 2026-11-29


def setUpModule():
    def blocked(*a, **k):
        raise OSError("test_lean_controls: network blocked")
    for k in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyaddr", "getnameinfo"):
        _SAVED[k] = getattr(socket, k)
        setattr(socket, k, blocked)
    for k in ("connect", "connect_ex"):
        _SAVED["s." + k] = getattr(socket.socket, k)
        setattr(socket.socket, k, blocked)
    _SAVED["env"] = os.environ.pop(CT.SEND_ENV, None)


def tearDownModule():
    for k, v in _SAVED.items():
        if k == "env":
            if v is not None:
                os.environ[CT.SEND_ENV] = v
        elif k.startswith("s."):
            setattr(socket.socket, k[2:], v)
        else:
            setattr(socket, k, v)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)


class TheDailyAttempt(Base):
    def test_one_attempt_a_spend_day_even_after_the_first_has_ended(self):
        rec = CT.claim(self.d, 174, 1.50, now=D1)
        self.assertEqual(rec["day"], "2026-11-28")
        self.assertTrue(os.path.exists(CT.attempt_path(self.d, "2026-11-28")))
        CT.close(self.d, "2026-11-28", "HARD_REJECTED", "line-ups")       # the first attempt has ended
        with self.assertRaises(CT.Refused) as e:
            CT.claim(self.d, 175, 1.50, now=D1)
        self.assertIn("already had its attempt", str(e.exception))
        self.assertEqual(CT.claim(self.d, 175, 1.50, now=D2)["day"], "2026-11-29")   # the next spend day: allowed

    def test_the_attempt_file_is_created_atomically(self):
        with mock.patch.object(CT.os, "open", wraps=os.open) as op:
            CT.claim(self.d, 174, 1.50, now=D1)
        flags = op.call_args[0][1]
        self.assertTrue(flags & os.O_CREAT and flags & os.O_EXCL)


class TheCampaign(Base):
    def day(self, i):
        return datetime(2026, 12, 1 + i, 3, 0, tzinfo=timezone.utc)

    def test_at_most_seven_attempts(self):
        for i in range(7):
            CT.claim(self.d, 200 + i, 1.50, now=self.day(i))
            CT.close(self.d, CT.spend_day(self.day(i)), "SEALED" if i % 2 else "HARD_REJECTED", f"stage{i}")
        with self.assertRaises(CT.Refused) as e:
            CT.claim(self.d, 207, 0.01, now=self.day(7))
        self.assertIn("its 7 attempts", str(e.exception))

    def test_at_most_ten_fifty_of_ceilings(self):
        for i in range(3):
            CT.claim(self.d, 300 + i, 3.00, now=self.day(i))
            CT.close(self.d, CT.spend_day(self.day(i)), "SEALED", "seal")
        with self.assertRaises(CT.Refused) as e:
            CT.claim(self.d, 303, 3.00, now=self.day(3))                  # 12.00 > 10.50
        self.assertIn("above $10.50", str(e.exception))
        self.assertEqual(CT.claim(self.d, 303, 1.50, now=self.day(3))["ceiling_usd"], 1.50)   # 10.50 fits

    def test_two_consecutive_failures_at_the_same_stage_stop_it(self):
        CT.claim(self.d, 400, 1.50, now=self.day(0))
        CT.close(self.d, CT.spend_day(self.day(0)), "HARD_REJECTED", "line-ups")
        CT.claim(self.d, 401, 1.50, now=self.day(1))
        c = CT.close(self.d, CT.spend_day(self.day(1)), "INDETERMINATE", "line-ups")
        self.assertIn("2 consecutive failures at stage 'line-ups'", c["stopped"]["why"])
        with self.assertRaises(CT.Refused) as e:
            CT.claim(self.d, 402, 1.50, now=self.day(2))
        self.assertIn("STOPPED", str(e.exception))
        CT.clear_campaign_stop(self.d, "the owner", "test")
        self.assertEqual(CT.claim(self.d, 402, 1.50, now=self.day(2))["build_no"], 402)

    def test_different_stages_or_a_success_in_between_do_not_stop_it(self):
        for i, (out, st) in enumerate((("HARD_REJECTED", "line-ups"), ("HARD_REJECTED", "lock pre-check"),
                                       ("SEALED", "seal"), ("HARD_REJECTED", "lock pre-check"))):
            CT.claim(self.d, 500 + i, 1.50, now=self.day(i))
            c = CT.close(self.d, CT.spend_day(self.day(i)), out, st)
            self.assertIsNone(c.get("stopped"), (i, c.get("stopped")))


class TheMessages(Base):
    def test_the_start_and_end_messages_carry_every_field(self):
        s = CT.start_message(174, 7, "Bitcoin crashes in brutal bear market", 2700, 1.50)
        for want in ("build 174", "STARTED", "Bitcoin crashes", "Channels in the story's pool: 7", "2700 s", "$1.50"):
            self.assertIn(want, s)
        self.assertNotIn("TEST", s)
        e = CT.end_message(174, "HARD_REJECTED", "line-ups", 0.0, 0.4512, 1.0488, blocker="the clips did not fit")
        for want in ("HARD_REJECTED at line-ups", "Reserved (still held): $0.0000", "Actual (settled): $0.4512",
                     "Remaining under the day's ceiling: $1.0488", "Blocker: the clips did not fit"):
            self.assertIn(want, e)
        self.assertIn("Video: delivered", CT.end_message(174, "SEALED", "seal", 0, 0.7, 0.8, video="delivered"))
        self.assertTrue(CT.start_message(1, None, None, 1, 1.5, test=True).startswith(CT.TEST_MARK))

    def test_must_fail_nothing_is_sent_without_the_launchers_opt_in(self):
        """The 29 Nov incident's trap: a caller with no stub sender and no opt-in reaches NO channel."""
        os.environ.pop(CT.SEND_ENV, None)
        import telegram as T
        with mock.patch.object(T, "_send_bot_api", side_effect=AssertionError("the channel was reached")):
            with self.assertRaises(CT.NotOptedIn):
                CT.send("x")

    def test_with_the_opt_in_it_is_the_existing_channel_with_the_main_trees_key_loader(self):
        import telegram as T
        got = {}

        def channel(kind, path, fields, data=None):
            got.update(kind=kind, path=path, fields=fields)
            return 4242
        with mock.patch.dict(os.environ, {CT.SEND_ENV: "1"}), mock.patch.object(T, "_send_bot_api", channel), \
                mock.patch.object(CT, "main_relay", lambda: got.setdefault("relay", CT.MAIN_RELAY)):
            self.assertEqual(CT.send("hello"), 4242)
        self.assertEqual((got["kind"], got["path"], got["fields"]), ("message", None, {"text": "hello"}))
        self.assertEqual(got["relay"], "/home/ultron/protocol_pulse/video_pipeline_v3/relay.py")


class TheLauncherWiring(Base):
    def ops(self, dry, run=None):
        p = LO.paths(os.path.join(self.d, "run"))
        said = []
        o = LO.Ops(dry, run=run or (lambda *a: 0), out=said.append, p=p)
        o.guard_argv = lambda pid, st, dl: ["true"]
        return o, said

    def test_a_dry_run_sends_nothing_without_telegram_test_and_creates_nothing(self):
        o, said = self.ops(True)
        sent = []
        o.sender = None
        with mock.patch.object(CT, "send", lambda *a, **k: sent.append(a)), \
                mock.patch.object(LO, "start", lambda *a, **k: 0), mock.patch.object(LO, "launch", lambda *a, **k: 0), \
                mock.patch.object(LO, "restore", lambda o_: 0), mock.patch.object(LO, "services_ready", lambda o_: True), \
                mock.patch.object(LO, "spawn_guard", lambda *a, **k: None):
            LO.run(o, 174, 2700)
        self.assertEqual(sent, [])
        self.assertFalse(os.path.exists(o.p["run"]))
        self.assertEqual(sum("WOULD SEND the" in x for x in said), 2)

    def test_a_dry_run_with_telegram_test_sends_one_pair_marked_test(self):
        o, said = self.ops(True)
        o.telegram_test = True
        sent = []
        o.sender = lambda text: sent.append(text) or len(sent)
        with mock.patch.object(LO, "start", lambda *a, **k: 0), mock.patch.object(LO, "launch", lambda *a, **k: 0), \
                mock.patch.object(LO, "restore", lambda o_: 0), mock.patch.object(LO, "services_ready", lambda o_: True), \
                mock.patch.object(LO, "spawn_guard", lambda *a, **k: None):
            LO.run(o, 174, 2700)
        self.assertEqual(len(sent), 2)
        self.assertTrue(all(t.startswith(CT.TEST_MARK) for t in sent))
        self.assertIn("STARTED", sent[0])
        self.assertIn("DRY RUN", sent[1])
        self.assertFalse(os.path.exists(o.p["run"]))

    def test_live_the_attempt_is_claimed_before_start_and_a_second_start_is_refused(self):
        seen = {}

        def start(o_, *a, **k):
            seen["attempt"] = os.listdir(o_.attempts)
            return 0
        o, said = self.ops(False)
        o.sender = lambda text: 1
        with mock.patch.object(LO, "start", start), mock.patch.object(LO, "launch", lambda *a, **k: 0), \
                mock.patch.object(LO, "restore", lambda o_: 0), mock.patch.object(LO, "services_ready", lambda o_: True), \
                mock.patch.object(LO, "spawn_guard", lambda *a, **k: None):
            LO.run(o, 174, 2700)
            self.assertTrue(any(x.startswith("ATTEMPT_") for x in seen["attempt"]), seen)
            o2, said2 = self.ops(False)
            o2.sender = lambda text: 1
            seen.clear()
            self.assertEqual(LO.run(o2, 175, 2700), 2)                   # the same spend day, after the first ended
        self.assertEqual(seen, {})                                        # nothing started
        self.assertTrue(any("already had its attempt" in x for x in said2))

    def test_the_builder_runs_with_the_overshoot_policy(self):
        self.assertEqual(LO.env_builder(LO.paths(self.d), "build174").get("PP_OVERSHOOT_POLICY"), "1")


if __name__ == "__main__":
    unittest.main()
