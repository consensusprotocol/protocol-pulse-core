#!/usr/bin/env python3
"""R2, THE EPISODE BUILDS FROM THE BANK FIRST (the execution owner, 11 Dec 2026 12:55 ET), through launch_episode itself
with test_m1_episode's stubbed seams (no process, no model, no message):
- a line-up made ENTIRELY of banked clips (each in its banked role, none expired; its alternates banked too) is
  screened, given our own words (m1/writer.py) and sealed BEFORE any walk: the editor is never asked, and the delivery
  is the episode's as before (the same seal, the same render path, the same label);
- a line-up holding one clip the bank does not hold, or an expired one, is not the bank's: the walk as before;
- a bank line-up the seal refuses falls to the walk, its refusal already known to the walk's editor;
- the writer with no usable answer ends the episode as an infrastructure failure (never a sealed line-up without
  words)."""
import json
import os
import unittest
from datetime import datetime, timedelta, timezone

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import bankfile as BF  # noqa: F401
import test_m1_episode as T

WORDS = {"closing": ["Holders can wait for the final proposal before they move any coins."], "landed": True,
         "title": "A quantum choice for holders", "title_alt": "Holders decide on quantum", "caption": "A caption.",
         "editor": {"by": "openai:gpt-6.1-sol, our own words' writer: m1/writer.py", "vendor": "openai",
                    "family": "gpt"}}
IDS = ["bo_1", "bs_1", "bt_1"]


class Fake(T.Fake):
    def __init__(self, *a, writer_rc=0, **k):
        super().__init__(*a, **k)
        self.writer_rc, self.writer_calls = writer_rc, []

    def __call__(self, cmd, env, timeout, log):
        s = " ".join(map(str, cmd))
        if "m1/writer.py" in s:
            self.calls.append((s, dict(env or {})))
            with open(cmd[cmd.index("--segs") + 1]) as f:
                self.writer_calls.append(json.load(f))
            if self.writer_rc:
                return self.writer_rc
            with open(cmd[cmd.index("--out") + 1], "w") as f:
                json.dump(WORDS, f)
            return 0
        return super().__call__(cmd, env, timeout, log)


def bank_entry(roles, hours=10):
    now = datetime.now(timezone.utc)
    return {"roles": roles, "channel": "x", "published_at": (now - timedelta(hours=5)).isoformat(timespec="seconds"),
            "expires_at": (now + timedelta(hours=hours)).isoformat(timespec="seconds")}


class TheBankRoute(unittest.TestCase):
    """launch_episode with TheEpisode's stubbed seams (its setUp, fake screen and seal, fake render), not its tests."""
    setUp, fake_seal, fake_render, OK = (T.TheEpisode.setUp, T.TheEpisode.fake_seal, T.TheEpisode.fake_render,
                                         T.TheEpisode.OK)

    def bank(self, entries):
        with open(BF.PATH, "w") as f:
            json.dump({"banked": entries, "refused": {}}, f)

    def full_bank(self, hours=10):
        e = {"bo_1": bank_entry(["hook"], hours), "bo_1_alt": bank_entry(["hook"], hours)}
        for x in ("bs_1", "bt_1", "bs_1_alt", "bt_1_alt"):
            e[x] = bank_entry(["clip"], hours)
        return e

    def run_ep(self, lineups, choices, writer_rc=0):
        fake = Fake(lineups, choices, writer_rc=writer_rc)
        o = T.LO.Ops(False, run=fake, p=self.p, out=lambda *_: None)
        ML.launch_episode(o, 301, 20000, episode_no=1)
        return fake, ML.EPISODE

    def editor_calls(self, fake):
        return [c for c, _ in fake.calls if "m1/editor.py" in c]

    def test_the_bank_lineup_is_sealed_first_and_the_editor_is_never_asked(self):
        self.bank(self.full_bank())
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)}, {})
        self.assertEqual(self.editor_calls(fake), [])
        self.assertEqual(len(fake.writer_calls), 1)
        self.assertEqual([m["text"] for m in fake.writer_calls[0]], [f"the words of {x}" for x in IDS])
        sealed = self.seals[0]["choice"]
        self.assertEqual([s_["pick"] for s_ in sealed["slots"]], IDS)
        self.assertTrue(all(a in self.full_bank() for s_ in sealed["slots"] for a in s_.get("alternates") or []))
        self.assertEqual((sealed["closing"], sealed["title"], sealed["editor"]["vendor"]),
                         (WORDS["closing"], WORDS["title"], "openai"))
        self.assertEqual(sealed["title_alternates"], [WORDS["title_alt"]])
        self.assertEqual(ep["route"], "bank")
        self.assertEqual(ep["outcome"], ML.EP.DELIVERED)
        self.assertEqual(self.renders[0]["label"], ML.EPISODE_LABEL.format(n=1))      # the episode's own label
        self.assertEqual(len(self.screens), 1)                                        # the pair checks: one screen

    def test_a_bank_lineup_with_no_alternate_in_the_bank_is_screened_and_sealed_without_one(self):
        """The execution owner, 11 Dec 2026 17:50 ET, item 2: "for the bank route an alternate is not required (every
        clip already passed every per-clip check; a failed pair check simply moves on to the next bank line-up)". Only
        the three picks are banked (none of the enumeration's alternates): the bank route screens and seals the line-up
        with no alternate in any slot; the walk's own rule stands (the same line-up ranked for the walk is counted
        without alternates and never shown, and its choice is None)."""
        e = {"bo_1": bank_entry(["hook"])}
        for x in ("bs_1", "bt_1"):
            e[x] = bank_entry(["clip"])
        self.bank(e)
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)}, {})
        self.assertEqual(self.editor_calls(fake), [])
        sealed = self.seals[0]["choice"]
        self.assertEqual([s_["pick"] for s_ in sealed["slots"]], IDS)
        self.assertEqual([list(s_.get("alternates") or []) for s_ in sealed["slots"]], [[], [], []])
        self.assertEqual((ep["route"], ep["outcome"]), ("bank", ML.EP.DELIVERED))
        self.assertEqual(next(x for x in ep["bank_route"]["windows"] if x["window_h"] == 24)["without_alternates"], 1)
        from m1 import editor as ED
        lu = {"lineups": [T.lineup("S-bank", IDS)], "stories": {}}
        walk, _c, _s, _r, without = ED.ranked_candidates(lu, {})
        self.assertEqual((walk, without), ([], 1))                     # the walk: never shown without alternates
        bank, _c, _s, _r, without = ED.ranked_candidates(lu, {}, need_alternates=False)
        self.assertEqual(([c["hook"] for c in bank], without), (["bo_1"], 1))
        self.assertIsNone(ML.EP.choice_of(bank[0], 24))                # the walk's choice: None as before
        self.assertEqual([s_["alternates"] for s_ in ML.EP.choice_of(bank[0], 24, need_alternates=False)["slots"]],
                         [[], [], []])

    def test_r6_every_stage_of_the_run_is_on_its_clock(self):
        self.bank(self.full_bank())
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)}, {})
        self.assertTrue({"enumeration", "screen", "words", "seal"} <= set(ep["stage_minutes"]), ep["stage_minutes"])
        self.assertEqual([c["window_h"] for c in ep["clock"] if c["stage"] == "enumeration"], [12, 24])
        self.assertNotIn("editor", ep["stage_minutes"])                  # the bank route asks no editor

    def test_r6_the_render_the_gates_and_telegram_from_the_runs_own_records(self):
        rd = "/home/ultron/protocol_pulse/runs/pinned_test"
        out = ML.run_dir_outside(self.p, rd)
        os.makedirs(out)
        with open(os.path.join(out, "status.json"), "w") as f:
            json.dump({"stages": [{"name": "render", "seconds": 600}, {"name": "gates", "seconds": 840},
                                  {"name": "verify", "seconds": 480}]}, f)
        ep = {"clock": [{"stage": "seal", "seconds": 300}, {"stage": "seal", "seconds": 60}], "run_dir": rd}
        rec = {"stages": {"render": {"seconds": 2880.0}, "delivery": {"seconds": 18.0}}}
        self.assertEqual(ML.stage_minutes(ep, rec, self.p),
                         {"seal": 6.0, "render": 26.0, "gates": 22.0, "Telegram": 0.3})

    def test_a_bank_only_attempt_abstains_on_a_refusal_and_never_walks(self):
        self.bank(self.full_bank())
        self.seal_results = [("HARD_REJECTED", "medley")] * ML.BANK_TRIES     # each bank line-up it tries (17:50 ET:
        #   a refusal moves on to the next bank line-up, alternates or not)
        ML.BANK_ONLY["on"] = True
        self.addCleanup(ML.BANK_ONLY.__setitem__, "on", False)
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)},
                               {24: {"decision": "choose", "choices": [T.choice("S-bank", IDS)]}})
        self.assertEqual(self.editor_calls(fake), [])                     # no walk: the editor never asked
        self.assertTrue(ep["bank_route"]["tried"] and all("refused" in t for t in ep["bank_route"]["tried"]))
        self.assertEqual((ep["outcome"], ep["stage"]), (ML.EP.ABSTENTION, "editorial"))
        self.assertIn("bank-only", ep["why"])

    def test_the_bank_route_runs_on_its_own_40_cents_where_the_walk_needs_2_45(self):
        self.bank(self.full_bank())
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        from unittest import mock
        with mock.patch.object(ML, "_ledger", lambda: (4.55, 0.0)):        # $0.45 of room on the $5.00 cap
            fake, ep = self.run_ep({24: T.enum("S-bank", IDS)}, {})
            ok, room, need = ML._room_to_finish(T.LO.Ops(False, run=fake, p=self.p, out=lambda *_: None), "screen")
        self.assertEqual(ep["outcome"], ML.EP.DELIVERED)
        self.assertEqual(round(sum(ML.BANK_FINISH_USD.values()), 2), 0.40)
        self.assertEqual((ok, room, need), (False, 0.45, 2.9))            # the walk's own rule refuses that room

    def test_one_support_the_bank_does_not_hold_is_not_the_banks_the_walk_as_before(self):
        e = self.full_bank()
        e.pop("bt_1")
        e.pop("bt_1_alt")                                               # (17:50 ET: bo_1, bs_1, bt_1_alt would be
        self.bank(e)                                                    #   a whole bank line-up of its own)
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)},
                               {24: {"decision": "choose", "choices": [T.choice("S-bank", IDS)]}})
        self.assertEqual(fake.writer_calls, [])
        self.assertEqual(len(self.editor_calls(fake)), 1)
        self.assertNotEqual(ep.get("route"), "bank")

    def test_a_clip_banked_only_as_a_support_never_opens_a_bank_lineup(self):
        e = self.full_bank()
        e["bo_1"] = bank_entry(["clip"])                                # banked, but not as an opener
        self.bank(e)
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)},
                               {24: {"decision": "choose", "choices": [T.choice("S-bank", IDS)]}})
        with open(os.path.join(ep["dir"], "bank_lineups_w24.json")) as f:
            opened = [x["ids"][0] for x in json.load(f)["lineups"]]
        self.assertEqual(opened, ["bo_1_alt"])                         # the one banked opener opens; bo_1 never

    def test_expired_bank_clips_make_no_bank_lineup(self):
        self.bank(self.full_bank(hours=-1))
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)},
                               {24: {"decision": "choose", "choices": [T.choice("S-bank", IDS)]}})
        self.assertEqual(fake.writer_calls, [])
        self.assertEqual(ep["bank_route"]["windows"][1]["bank_lineups"], 0)

    def test_a_bank_lineup_the_seal_refuses_falls_to_the_walk_with_its_refusal_known(self):
        self.bank({"bo_1": bank_entry(["hook"]), "bs_1": bank_entry(["clip"]), "bt_1": bank_entry(["clip"])})   # the
        #   bank's only line-up (17:50 ET: with its alternates banked too, the route moves on to them first)
        self.seal_results = [("HARD_REJECTED", "medley"), ("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        other = ["wo_1", "ws_1", "wt_1"]
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS) + T.enum("S-walk", other)},
                               {24: {"decision": "choose", "choices": [T.choice("S-walk", other)]}})
        self.assertEqual(len(fake.writer_calls), 1)
        self.assertEqual(len(self.editor_calls(fake)), 1)
        ex = fake.excludes[24]
        self.assertTrue(any("bo_1" in json.dumps(k) for k in ex["keys"]))            # known before the editor is asked
        self.assertEqual([s_["pick"] for s_ in self.seals[1]["choice"]["slots"]], other)
        self.assertIn("the seal", ep["bank_route"]["tried"][0]["refused"])

    def test_no_words_from_the_writer_is_an_infrastructure_failure_never_a_seal_without_words(self):
        self.bank(self.full_bank())
        fake, ep = self.run_ep({24: T.enum("S-bank", IDS)}, {}, writer_rc=3)
        self.assertEqual(self.seals, [])
        self.assertEqual((ep["outcome"], ep["stage"]), (ML.EP.INFRA, "the writer"))


if __name__ == "__main__":
    unittest.main()
