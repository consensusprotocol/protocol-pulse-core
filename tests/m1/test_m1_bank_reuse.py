#!/usr/bin/env python3
"""TONIGHT'S EPISODE USES THE BANK, AND DOES NOT PAY FOR IT AGAIN (the execution owner's order of 11 Dec 2026 11:15 ET,
item 3: "confirm by a test or a dry run that tonight's episode actually USES those records in its ranking
(evidence_score) and does not re-pay them"). Offline, no socket:
- THE RANKING: a bank folder written exactly as m1/tools/bank.main writes it (kind, now, the seal's candidate format),
  under the m1 records root, is read by launch_episode's own call (episode.recorded_evidence(), handed to
  editor.ranked_candidates as the registry's evidence), and the screen asks the banked line-up FIRST although its story
  is the smaller one; with no bank folder the bigger story goes first (the control).
- NOT PAID AGAIN: the bank, the screen and the seal build one router on one record (proof_ledger.build_router:
  record_dir=proof_ly.REPLIES), and the router serves an ask identical to a recorded one from that record, live, with
  nothing sent and nothing booked (Reply.cached). The screen's seeded caches (seal_manifest.recorded_caches: the visual
  check's and the out edge's) take the bank folder's answers.
The real records agree (docs/m1/attempt14_20261211/): builds 208, 209 and 210, sealed on banked clips only, recorded no
new visual, exclusion, out-edge, second-listen or hook answer: only the line-up's own checks were paid."""
import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import episode as EP
from m1 import seal_manifest as SM
from m1.tools import bank as B
import providers as P  # noqa: E402

import test_m1_bank as TB
import test_m1_episode as T

REAL_EVIDENCE = EP.recorded_evidence           # TheEpisode's setUp stubs it; these tests put the real one back
STAMP = "screen_20261211T080000Z"


def moment(mid, channel):
    return {"moment_id": mid, "video_id": "v" + mid, "start": 3.0, "end": 16.0, "text": f"the words of {mid}",
            "channel_name": channel, "published_at": "2026-12-11T02:00:00+00:00"}


def bank_folder(root, moments, openers):
    """The bank on these moments (every check stubbed to pass, test_m1_bank's seams), its folder written as bank.main
    writes it. openers: the ids free to open (the rest are supports only)."""
    run = TB.Run(moments)
    run.free_why = {(m["moment_id"], "hook"): "not eligible to open" for m in moments if m["moment_id"] not in openers}
    money = TB.Money()
    out, _alive = TB.Calls(money).run(lambda: B.bank(run, TB.cands(*moments), money, lambda s: None, workers=1))
    d = os.path.join(root, STAMP)
    os.makedirs(d)
    run.rec["candidates"] = out
    with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
        json.dump({"kind": "bank", "argv": ["CANDS.json"], "window_h": 72, "now": "2026-12-11T08:00:00+00:00",
                   "run": run.rec, "bank_usd": 0.0}, f, default=str)
    return d, out


class TonightsEpisodeRanksOnTheBank(unittest.TestCase):
    """launch_episode itself, with TheEpisode's stubbed seams (its setUp, fake screen and seal, fake render)."""
    setUp, fake_seal, fake_render, go, OK = (T.TheEpisode.setUp, T.TheEpisode.fake_seal, T.TheEpisode.fake_render,
                                             T.TheEpisode.go, T.TheEpisode.OK)
    BANKED = ["bo_1", "bs_1", "bt_1"]
    PLAIN = ["pa_1", "pb_1", "pc_1"]
    STORIES = {24: {"S-plain": {"moments_in_pool": 40, "generated_at": "2026-12-11T15:00:00+00:00"},
                    "S-bank": {"moments_in_pool": 5, "generated_at": "2026-12-11T15:00:00+00:00"}}}

    def episode(self, root):
        lineups = {24: T.enum("S-plain", self.PLAIN) + T.enum("S-bank", self.BANKED)}
        with mock.patch.object(EP, "recorded_evidence", REAL_EVIDENCE), mock.patch.object(EP, "SEAL_ROOT", root):
            _fake, ep = self.go(lineups, {24: {"decision": "abstain", "why": "the test stops at the editor"}},
                                stories=self.STORIES)
        return ep

    @staticmethod
    def first_evidence(ep):
        return next(w for w in ep["windows"] if w["window_h"] == 24)["short_list"]["evidence"][0]

    def test_the_banked_line_up_is_screened_first_and_with_no_bank_the_bigger_story_is(self):
        root = os.path.join(self.tmp, "records")
        os.makedirs(root)
        control = self.first_evidence(self.episode(root))              # nothing recorded: the baseline order
        self.assertEqual([s["pick"] for s in self.screens[0]["choice"]["slots"]], self.PLAIN)
        self.assertEqual(control, 0)
        self.screens.clear()
        ML.EPISODE.clear()
        bank_folder(root, [moment("bo_1", "Simply Bitcoin"), moment("bs_1", "Swan Bitcoin"),
                           moment("bt_1", "Bankless")], openers={"bo_1"})
        ep = self.episode(root)
        self.assertEqual([s["pick"] for s in self.screens[0]["choice"]["slots"]], self.BANKED)
        # the opener's seven single-clip checks (the lock, the second listen, the out edge, the hook bar, step A
        # alone, the visual check, the exclusion check) and each support's five, each counted once in its role
        self.assertEqual(self.first_evidence(ep), 7 + 5 + 5)


class NothingIsPaidTwice(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_reuse_")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_an_ask_identical_to_a_recorded_one_is_served_live_with_nothing_sent_or_booked(self):
        spend = os.path.join(self.tmp, "SPEND.json")
        r = P.Router(record_dir=os.path.join(self.tmp, "replies"), spend_path=spend, limit_usd=1.0,
                     routing="heimdall_first")
        sent = []

        def never(*a, **k):
            sent.append(a)
            raise AssertionError("a recorded ask was sent again")
        for b in r.backends.values():
            b.complete = never
        role, prompt = "exclusion_verdict", "THE CLIP: 'the words of bo_1'. Is it an ad read? Answer in JSON."
        for name, b in r.backends.items():                       # the bank's recorded answer, whichever back-end the
            path = r._path(role, name, prompt, 2000, 7, None)    # role's chain tries first
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                json.dump({"role": role, "backend": name, "prompt": prompt, "text": '{"verdict": "keep"}',
                           "usage": {"in": 100, "out": 10}, "usd": 0.0227, "seconds": 2.0,
                           "recorded_at": "2026-12-11T08:00:00+00:00"}, f)
        rep = r.call(role, prompt)
        self.assertEqual((rep.text, rep.cached, rep.replayed, sent), ('{"verdict": "keep"}', True, False, []))
        booked = json.load(open(spend)) if os.path.exists(spend) else {}
        self.assertFalse(booked.get("calls"), booked)                             # nothing booked
        self.assertFalse(booked.get("reservations"), booked)                      # nor reserved

    def test_the_screen_seeds_the_bank_folders_visual_and_out_edge_answers(self):
        d = os.path.join(self.tmp, STAMP)
        os.makedirs(d)
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"kind": "bank", "now": "2026-12-11T08:00:00+00:00", "run": {}}, f)
        vis = {"bo_1:3.000-16.000:visual-4:6ae4b8194c9f6b14": {"measured": True, "flags": []},
               "bs_1:3.000-16.000:visual-4:6ae4b8194c9f6b14": {"measured": False}}            # never an unmeasured one
        edge = {"bo_1:3.000-16.000:d509ad194f42834e:3fd52fa627e1e081": {"measured": True, "complete": True}}
        for name, obj in (("VISUAL_CACHE.json", vis), ("OUT_EDGE_CACHE.json", edge)):
            with open(os.path.join(d, name), "w") as f:
                json.dump(obj, f)
        later = datetime(2026, 12, 11, 21, 10, tzinfo=timezone.utc)
        self.assertEqual(sorted(SM.recorded_caches(self.tmp, "visual", later)),
                         ["bo_1:3.000-16.000:visual-4:6ae4b8194c9f6b14"])
        self.assertEqual(sorted(SM.recorded_caches(self.tmp, "out_edge", later)), sorted(edge))
        earlier = datetime(2026, 12, 11, 7, 0, tzinfo=timezone.utc)                # a replay's clock before the bank
        self.assertEqual(SM.recorded_caches(self.tmp, "visual", earlier), {})


if __name__ == "__main__":
    unittest.main()
