#!/usr/bin/env python3
"""THE BANKER (the execution owner's order of 11 Dec 2026 12:55 ET, R1), offline: no subprocess, no tmux, no ledger of
the machine's, no model. Every pass step is a stub; every file is in a temporary folder.
- THE MONEY: its own daily budget on the day's one ledger (every bank record of the spend day summed), never letting the
  room fall under the $2.45 an episode needs (rule G); a stopped or unopened ledger pays nothing.
- THE RUN LOCK: a pass never starts while a launch holds it; a launch waits for a pass, then is refused in time.
- THE PASS: start, bank, restore in that order, the restore always; no opener candidate, no money or no lock service:
  nothing asked.
- THE BANK FILE: expiry by the windows (moved, never deleted), the stock inside 48 h, writes whole under its lock.
- THE ORDER (bank_select --order fresh): a cut in a story first, then the newest, then the best evidence; --max.
- ONE BANKER: a second one is refused. STATUS: its section only, line 1 untouched. The heartbeat: the house format."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
from m1 import bankfile as BF  # noqa: E402
from m1 import runlock as RL  # noqa: E402
from m1.tools import banker as BK  # noqa: E402

NOW = datetime(2026, 12, 11, 19, 0, tzinfo=timezone.utc)          # 14:00 ET, inside spend day D20261210
DAY = (datetime(2026, 12, 11, 2, 10, tzinfo=timezone.utc), datetime(2026, 12, 12, 2, 10, tzinfo=timezone.utc),
       "D20261210")


def iso(t):
    return t.isoformat(timespec="seconds")


def banked(ch, roles, pub_h_ago, exp_h_ahead=30):
    return {"channel": ch, "roles": roles, "published_at": iso(NOW - timedelta(hours=pub_h_ago)),
            "expires_at": iso(NOW + timedelta(hours=exp_h_ahead))}


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_banker_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bank = os.path.join(self.tmp, "BANK.json")
        for p in (mock.patch.object(BF, "PATH", self.bank), mock.patch.object(BK, "HOME", self.tmp),
                  mock.patch.object(BK, "RECORDS", self.tmp),
                  mock.patch.object(RL, "PATH", os.path.join(self.tmp, "M1_RUN.lock")),
                  mock.patch.object(BK, "day_window", lambda now: DAY)):
            p.start()
            self.addCleanup(p.stop)

    def record(self, name, kind, at, usd):
        d = os.path.join(self.tmp, name)
        os.makedirs(d)
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"kind": kind, "now": iso(at), "bank_usd": usd, "run": {}}, f)


class TheMoney(Tmp):
    PEEK = {"exists": True, "stop": None, "spent": 1.00, "held": 0.0}

    def test_the_pass_budget_is_the_days_budget_left(self):
        self.assertEqual(BK.money_gate(0.30, 1.20, 2.45, self.PEEK), (0.9, None))

    def test_the_budget_spent_pays_nothing(self):
        left, why = BK.money_gate(1.05, 1.20, 2.45, self.PEEK)
        self.assertIsNone(left)
        self.assertIn("bank budget is spent", why)

    def test_never_under_the_room_an_episode_needs(self):
        left, why = BK.money_gate(0.0, 1.20, 2.45, dict(self.PEEK, spent=2.50))   # room 2.50 - a step 0.20 < 2.45
        self.assertIsNone(left)
        self.assertIn("rule G", why)
        self.assertEqual(BK.money_gate(0.0, 1.20, 2.45, dict(self.PEEK, spent=2.35))[0], 1.2)   # 2.65 - 0.20 = 2.45

    def test_a_stopped_or_unopened_ledger_pays_nothing(self):
        self.assertIsNone(BK.money_gate(0.0, 1.20, 2.45, dict(self.PEEK, stop={"why": "x"}))[0])
        left, why = BK.money_gate(0.0, 1.20, 2.45, {"exists": False})
        self.assertIsNone(left)
        self.assertIn("not opened yet", why)

    def test_every_bank_record_of_the_spend_day_counts_and_nothing_else(self):
        self.record("screen_a", "bank", NOW - timedelta(hours=3), 0.2198)           # the banker's or a hand run
        self.record("screen_b", "bank", NOW - timedelta(hours=1), 0.0500)
        self.record("screen_c", "screen", NOW - timedelta(hours=1), 0.9)           # an episode's screen: not the bank's
        self.record("screen_d", "bank", DAY[0] - timedelta(minutes=1), 0.4)        # the day before
        usd, runs = BK.bank_spent(DAY[0], DAY[1])
        self.assertEqual(usd, 0.2698)
        self.assertEqual(sorted(r[0] for r in runs), ["screen_a", "screen_b"])

    def test_the_days_budget_comes_from_its_file_and_never_above_the_orders(self):
        with open(os.path.join(self.tmp, "BUDGET.json"), "w") as f:
            json.dump({"default": {"budget_usd": 9.0, "keep_usd": 2.45},
                       "days": {"D20261210": {"budget_usd": 0.45, "keep_usd": 1.20, "why": "12:45 ET"}}}, f)
        self.assertEqual(BK.budget_for("D20261210")[:2], (0.45, 1.2))
        self.assertEqual(BK.budget_for("D20261211")[:2], (1.2, 2.45))          # 9.0 capped at the order's $1.20
        os.remove(os.path.join(self.tmp, "BUDGET.json"))
        self.assertEqual(BK.budget_for("D20261211")[:2], (1.2, 2.9))           # rule G's need from the screen on

    def test_a_budget_granted_part_way_through_a_day_counts_the_bank_from_then(self):
        with open(os.path.join(self.tmp, "BUDGET.json"), "w") as f:
            json.dump({"days": {"D20261210": {"budget_usd": 0.45, "keep_usd": 1.20,
                                              "since": iso(NOW - timedelta(hours=2))}}}, f)
        self.record("screen_morning", "bank", NOW - timedelta(hours=8), 0.8508)       # before the grant
        self.record("screen_after", "bank", NOW - timedelta(hours=1), 0.1000)
        with mock.patch.object(BK, "ledger_peek", lambda now: {"exists": True, "spent": 3.29, "held": 0.0}), \
                mock.patch.object(BK, "tmux_up", lambda s: False):
            rec = BK.one_pass(lambda s: None, now=NOW, steps={"pool": lambda: 0, "targets": lambda: 3,
                                                              "select": lambda: 0}, dry=True)
        self.assertEqual(rec["money"]["bank_spent"], 0.1)


class TheBankFile(Tmp):
    def write(self, b):
        with open(self.bank, "w") as f:
            json.dump(b, f)

    def test_expired_clips_move_whole_and_nothing_is_deleted(self):
        b = {"banked": {"a": banked("A", ["hook"], 10), "b": banked("B", ["clip"], 70, exp_h_ahead=-1)},
             "refused": {"r": {"stage": "lock"}}}
        self.write(b)
        self.assertEqual(BF.expire(self.bank, NOW), ["b"])
        got = BF.read(self.bank)
        self.assertEqual(sorted(got["banked"]), ["a"])
        self.assertEqual(sorted(got["expired"]), ["b"])
        self.assertEqual(got["expired"]["b"]["channel"], "B")
        self.assertEqual(got["refused"], b["refused"])
        self.assertEqual(BF.expire(self.bank, NOW), [])                    # idempotent
        self.assertFalse([f for f in os.listdir(self.tmp) if ".tmp" in f])  # written whole

    def test_the_stock_counts_inside_48_h_only(self):
        b = {"banked": {"o1": banked("A", ["hook", "clip"], 5), "o2": banked("B", ["hook"], 47),
                        "s1": banked("C", ["clip"], 49), "s2": banked("A", ["clip"], 2, exp_h_ahead=-1)}}
        st = BF.stock(b, NOW)
        self.assertEqual((st["openers"], st["supports"], st["channels"]), (2, 1, ["A", "B"]))


def pool_cut(i, ch, video, pub_h_ago, stories=True, passes=0, s=12.0):
    ev = {"lock": [{"verdict": "PASS", "at": "x"}] * passes}
    return {"id": f"{i:08x}", "spec": {"moment_id": f"m{i}"}, "channel": ch, "video": video, "age_h": pub_h_ago,
            "published_at": iso(NOW - timedelta(hours=pub_h_ago)), "s": s, "text": f"words {i}", "hook_why": None,
            "clip_why": None, "stories": [{"story": "S1"}] if stories else [], "evidence": ev}


class TheOrder(Tmp):
    def select(self, cuts, *args):
        pool, out = os.path.join(self.tmp, "pool.json"), os.path.join(self.tmp, "c.json")
        with open(pool, "w") as f:
            json.dump({"clock": iso(NOW), "cuts": cuts}, f)
        r = subprocess.run([sys.executable, "-B", os.path.join(REPO, "m1", "tools", "bank_select.py"), pool, out,
                            "--bank", self.bank, "--order", "fresh", *args], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [c["id"][-2:] for c in json.load(open(out))]

    def test_a_cut_in_a_story_first_then_the_newest_then_the_best_evidence(self):
        cuts = [pool_cut(1, "A", "v1", 1, stories=False), pool_cut(2, "B", "v2", 9), pool_cut(3, "C", "v3", 3),
                pool_cut(4, "D", "v4", 3, passes=2)]
        self.assertEqual(self.select(cuts), ["04", "03", "02", "01"])

    def test_at_most_max_candidates(self):
        cuts = [pool_cut(i, f"C{i}", f"v{i}", i) for i in range(1, 9)]
        self.assertEqual(self.select(cuts, "--max", "3"), ["01", "02", "03"])

    def test_a_channel_the_bank_does_not_hold_first_when_the_stock_lacks_channels(self):
        cuts = [pool_cut(1, "Held", "v1", 1), pool_cut(2, "New", "v2", 5)]
        self.assertEqual(self.select(cuts, "--stock-channels", "Held"), ["02", "01"])
        self.assertEqual(self.select(cuts), ["01", "02"])

    def test_known_cuts_are_never_asked_again_expired_ones_included(self):
        with open(self.bank, "w") as f:
            json.dump({"banked": {}, "refused": {}, "expired": {pool_cut(1, "A", "v1", 1)["id"]: {}}}, f)
        self.assertEqual(self.select([pool_cut(1, "A", "v1", 1), pool_cut(2, "B", "v2", 2)]), ["02"])


class ThePass(Tmp):
    PEEK = {"exists": True, "stop": None, "spent": 1.0, "held": 0.0}

    def setUp(self):
        super().setUp()
        self.calls = []
        self.cands = [{"id": "aa", "channel": "A", "roles": ["hook"], "stories": ["S1"]},
                      {"id": "bb", "channel": "B", "roles": ["clip"], "stories": ["S1"]}]
        for p in (mock.patch.object(BK, "ledger_peek", lambda now: self.PEEK),
                  mock.patch.object(BK, "tmux_up", lambda s: False)):
            p.start()
            self.addCleanup(p.stop)

    def steps(self, cands=None, bank_rc=0, up=True, bank_raises=False):
        c = self.cands if cands is None else cands

        def select():
            self.calls.append("select")
            d = max(os.path.join(self.tmp, "passes", x) for x in os.listdir(os.path.join(self.tmp, "passes")))
            with open(os.path.join(d, "cands.json"), "w") as f:
                json.dump(c, f)
            return 0

        def bank():
            self.calls.append("bank")
            if bank_raises:
                raise RuntimeError("the bank broke")
            return bank_rc
        return {"pool": lambda: self.calls.append("pool") or 0, "select": select,
                "targets": lambda: self.calls.append("targets") or 3,
                "start": lambda: self.calls.append("start") or 0, "bank": bank,
                "restore": lambda: self.calls.append("restore") or 0, "up": lambda s: up}

    def test_start_bank_restore_in_order(self):
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps())
        self.assertEqual(self.calls, ["pool", "targets", "select", "start", "bank", "restore"])
        self.assertTrue(rec["paid"])
        self.assertIn("fresh", rec["selection"])

    def test_the_line_up_targets_first_and_the_fresh_order_only_without_them(self):
        st = self.steps()

        def targets():
            self.calls.append("targets")
            d = max(os.path.join(self.tmp, "passes", x) for x in os.listdir(os.path.join(self.tmp, "passes")))
            with open(os.path.join(d, "cands.json"), "w") as f:
                json.dump(self.cands, f)
            return 0
        st["targets"] = targets
        rec = BK.one_pass(lambda s: None, now=NOW, steps=st)
        self.assertEqual(self.calls, ["pool", "targets", "start", "bank", "restore"])
        self.assertIn("line-up targets", rec["selection"])

    def test_the_restore_runs_even_when_the_bank_breaks(self):
        with self.assertRaises(RuntimeError):
            BK.one_pass(lambda s: None, now=NOW, steps=self.steps(bank_raises=True))
        self.assertEqual(self.calls[-2:], ["bank", "restore"])
        self.assertIsNotNone(RL.try_hold("after"))                      # the run lock was given back

    def test_a_launch_holding_the_run_lock_skips_the_pass_whole(self):
        held = RL.try_hold("m1/launch.py episode build 212")
        self.addCleanup(RL.release, held)
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps())
        self.assertEqual(self.calls, [])
        self.assertIn("a launch holds the run lock", rec["outcome"])

    def test_no_money_asks_nothing(self):
        self.record("screen_x", "bank", NOW - timedelta(hours=1), 1.10)              # the day's $1.20 nearly spent
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps())
        self.assertNotIn("start", self.calls)
        self.assertNotIn("bank", self.calls)
        self.assertIn("bank budget is spent", rec["outcome"])

    def test_no_opener_candidate_asks_nothing(self):
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps(cands=[self.cands[1]]))
        self.assertNotIn("start", self.calls)
        self.assertIn("no opener candidate", rec["outcome"])

    def test_no_lock_service_no_bank_and_the_restore_still_runs(self):
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps(up=False))
        self.assertEqual(self.calls[-2:], ["start", "restore"])
        self.assertNotIn("bank", self.calls)
        self.assertIn("did not come up", rec["outcome"])

    def test_the_pass_is_recorded(self):
        rec = BK.one_pass(lambda s: None, now=NOW, steps=self.steps())
        with open(os.path.join(rec["dir"], "PASS.json")) as f:
            self.assertEqual(json.load(f)["outcome"], rec["outcome"])


class TheRunLock(Tmp):
    def test_a_launch_waits_for_a_pass_then_is_refused_in_time(self):
        held = RL.try_hold("banker pass")
        self.addCleanup(RL.release, held)
        t = [0.0]
        said = []
        got = RL.hold("launch", say=said.append, wait_s=60, clock=lambda: t[0],
                      sleep=lambda s: t.__setitem__(0, t[0] + s), poll_s=10)
        self.assertIsNone(got)
        self.assertGreaterEqual(t[0], 60)
        self.assertIn("banker pass", said[0])

    def test_a_free_lock_is_taken_at_once_and_names_its_holder(self):
        got = RL.hold("m1/launch.py episode build 212", say=lambda s: None, wait_s=0)
        self.addCleanup(RL.release, got)
        self.assertIsNotNone(got)
        self.assertEqual(RL.holder()["what"], "m1/launch.py episode build 212")
        self.assertIsNone(RL.try_hold("a pass"))


class OneBankerAndItsWords(Tmp):
    def test_a_second_banker_is_refused(self):
        first = BK.single(os.path.join(self.tmp, "BANKER.lock"))
        self.addCleanup(RL.release, first)
        with mock.patch.object(BK, "single", lambda path=None: None):
            self.assertEqual(BK.serve(say=lambda s: None, passes=1), 3)
        self.assertIsNone(BK.single(os.path.join(self.tmp, "BANKER.lock")))

    def test_the_status_section_is_its_own_and_line_1_is_untouched(self):
        p = os.path.join(self.tmp, "STATUS.md")
        with open(p, "w") as f:
            f.write("BLOCKED: line one\n## HANDOFF NOW\n- x\n")
        state = {"stock": {"openers": 1, "supports": 3, "channels": ["A"]}, "passes": 2, "paid": 1,
                 "money": {"day": "D20261210", "bank_spent": 0.2, "budget": 0.45, "keep": 1.2, "basis": "b"},
                 "last": {"at": "t", "outcome": "banked 1"}}
        BK.write_status(state, NOW, p)
        BK.write_status(dict(state, passes=3), NOW, p)
        text = open(p).read()
        self.assertTrue(text.startswith("BLOCKED: line one\n" + BK.BEGIN))
        self.assertEqual(text.count(BK.BEGIN), 1)
        self.assertIn("Passes since the banker started: 3", text)
        self.assertIn("SHORT: openers 1 of 4; supports 3 of 12; channels 1 of 6.", text)
        self.assertTrue(text.endswith("## HANDOFF NOW\n- x\n"))

    def test_the_heartbeat_is_in_the_house_format(self):
        hb = BK.Heartbeat(d=self.tmp)
        hb.mark_pass(outcome="banked 1", paid=True, usd=0.1)
        with open(os.path.join(self.tmp, "m1_bank.json")) as f:
            rec = json.load(f)
        self.assertEqual(sorted(rec), ["at", "info", "pass_at", "passes", "pid", "service"])
        self.assertEqual((rec["service"], rec["passes"], rec["info"]["outcome"]), ("m1_bank", 1, "banked 1"))


if __name__ == "__main__":
    unittest.main()
