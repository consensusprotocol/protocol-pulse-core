"""The supporting-clip reading on trial (the execution owner, 9 Dec 2026 20:37 ET; the owner, 20:35 ET: "go with your
expertise and careful assement"): for the first three delivered videos, every delivery lists, in the episode record
and the Telegram note, each supporting clip that passed step A ONLY with the preceding words as context (it was
refused alone, or never asked alone), its words and the preceding clip's side by side. Held on small seal and screen
records written here (nothing is asked): who is listed and who is not, the note's form, the three deliveries, and the
order of the messages at a delivery."""
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML                    # first: it puts tests/package and its lean/ folder on the path
from m1 import episode as EP
import lean_ops as LO  # noqa: E402

G = "xai:grok-4.20-0309-reasoning"
PIN = {"headline": "a story", "segments": [
    {"role": "hook", "channel": "Chan A", "video_id": "vA", "start": 10, "end": 16, "approved_text": "opener words"},
    {"role": "clip", "channel": "Chan B", "video_id": "vB", "start": 20, "end": 30, "approved_text": "first clip words"},
    {"role": "clip", "channel": "Chan C", "video_id": "vC", "start": 40, "end": 50, "approved_text": "second clip words"}],
    "bridge": {"after_clip": 1, "text": "the host's bridge line"}}


def cand(mid, fails=(), after=None, status="PASS"):
    return {"moment_id": mid, "status": status, "spec": {"moment_id": mid},
            "checks": {"step_a_first": {"backend": G, "fails": list(fails), "after": after}}}


class TheTrial(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="m1_trial_")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.seal = self.folder("seal_20261210T020000Z", {"lineups": [{"ids": ["h", "c1", "c2"], "round": 0}],
                                                          "candidates": {"0.0": cand("h"), "1.0": cand("c1", after="h"),
                                                                         "2.0": cand("c2", after="c1")}})
        self.folder("seal_20261209T020000Z", {"candidates": {"1.0": cand("c1", ["REFERENT_OUTSIDE"], status="FAIL")}})

    def folder(self, name, run, screen=None):
        d = os.path.join(self.root, name)
        os.makedirs(d)
        with open(os.path.join(d, "M1_RECORD.json"), "w") as f:
            json.dump({"now": "2026-12-10T02:00:00Z", "run": run}, f)
        if screen is not None:
            with open(os.path.join(d, "SCREEN.json"), "w") as f:
                json.dump({"candidates": screen}, f)
        return d

    def test_a_clip_refused_alone_and_one_never_asked_alone_are_listed_beside_the_words_before_them(self):
        got = EP.trial_pairings(self.seal, PIN, self.root)
        self.assertEqual([(x["slot"], x["cut"]) for x in got], [(1, "c1"), (2, "c2")])
        self.assertEqual(got[0]["alone"], f"refused alone: {G}: ['REFERENT_OUTSIDE'] (seal_20261209T020000Z)")
        self.assertEqual((got[0]["words"], got[0]["preceding"]["words"], got[0]["preceding"]["cut"]),
                         ("first clip words", "opener words", "h"))
        self.assertEqual(got[1]["alone"], "not asked alone in the m1 seal or screen records")
        self.assertEqual((got[1]["words"], got[1]["preceding"]["words"], got[1]["bridge"]),
                         ("second clip words", "first clip words", "the host's bridge line"))
        self.assertIsNone(got[0]["bridge"])

    def test_a_clip_that_passed_alone_somewhere_or_was_asked_alone_is_not_listed(self):
        self.folder("screen_20261209T030000Z", {}, screen={"2.0": {"moment_id": "c2", "status": "PASS",
                                                                   "step_a_backend": G}})
        self.assertEqual([x["cut"] for x in EP.trial_pairings(self.seal, PIN, self.root)], ["c1"])
        alone = self.folder("seal_20261210T030000Z", {"lineups": [{"ids": ["h", "c3", "c4"]}],
                                                      "candidates": {"0.0": cand("h"), "1.0": cand("c3"),
                                                                     "2.0": cand("c4", after="c3")}})
        self.assertEqual([x["cut"] for x in EP.trial_pairings(alone, PIN, self.root)], ["c4"])

    def test_a_slot_without_a_step_a_record_is_listed_not_passed_over(self):
        bare = self.folder("seal_20261210T040000Z", {"lineups": [{"ids": ["h", "c5", "c6"]}],
                                                     "candidates": {"0.0": cand("h"), "1.0": {"moment_id": "c5"},
                                                                    "2.0": cand("c6")}})
        got = EP.trial_pairings(bare, PIN, self.root)
        self.assertEqual([(x["cut"], x["alone"][:40]) for x in got],
                         [("c5", "the seal's record holds no step-A answer")])

    def test_the_note_puts_each_pairing_side_by_side_and_never_cuts_one(self):
        ep = {"build_no": 198, "episode_no": 1, "trial": {"number": 1, "pairings": EP.trial_pairings(self.seal, PIN,
                                                                                                     self.root)}}
        msgs = EP.trial_messages(ep)
        self.assertEqual(len(msgs), 1)
        self.assertIn("TRIAL, delivery 1 of 3", msgs[0])
        self.assertIn('Clip 1 (Chan B), refused alone', msgs[0])
        self.assertIn('BEFORE IT, the opener (Chan A): "opener words"', msgs[0])
        self.assertIn('Clip 1: "first clip words"', msgs[0])
        self.assertIn('then the host\'s bridge: "the host\'s bridge line"', msgs[0])
        long = [dict(x, words="w " * 1200) for x in ep["trial"]["pairings"]]
        msgs = EP.trial_messages(dict(ep, trial={"number": 2, "pairings": long}))
        self.assertEqual(len(msgs), 2)
        self.assertTrue(all("w " * 1200 in m.replace('"', " ") or ("w " * 1199) in m for m in msgs))
        self.assertEqual(EP.trial_messages({"trial": {"number": 1, "pairings": []}, "episode_no": 1, "build_no": 1})[0]
                         .split("\n")[1][:5], "None:")
        self.assertIn("could not be read", EP.trial_messages({"trial": {"number": 1, "pairings": None,
                                                                        "error": "OSError: x"}})[0])
        self.assertEqual(EP.trial_messages({}), [])

    def test_the_trial_runs_for_the_first_three_deliveries_from_its_start(self):
        path = os.path.join(self.root, "DELIVERED.json")
        EP.record_delivered({"build_no": 186, "at": "2026-12-03T05:00:00+00:00"}, path)     # before the trial
        self.assertEqual(EP.trial_number(path), 1)
        for b in (198, 199, 200):
            EP.record_delivered({"build_no": b, "at": "2026-12-10T03:00:00+00:00"}, path)
        self.assertEqual(EP.trial_number(path), 4)
        self.assertGreater(EP.trial_number(path), EP.TRIAL_DELIVERIES)


class TheDelivery(unittest.TestCase):
    """At a delivery: the launcher's facts carry the trial's record, and its listing goes out after the first comment
    and before the END card, which names it."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="m1_trial_delivery_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.sent, self.closed = [], []
        import controls as CT
        for pt in (mock.patch.object(LO, "_message", lambda o, text, what: self.sent.append((what, text))),
                   mock.patch.object(CT, "close", lambda *a: self.closed.append(a)),
                   mock.patch.object(ML, "_ledger", lambda: (0.0, 0.0)),
                   mock.patch.object(EP, "SEAL_ROOT", os.path.join(self.tmp, "out")),
                   mock.patch.object(EP, "DELIVERED_FILE", os.path.join(self.tmp, "DELIVERED.json")),
                   mock.patch.dict(os.environ, {"PP_SPEND_LEDGER_DIR": os.path.join(self.tmp, "spend")})):
            pt.start()
            self.addCleanup(pt.stop)
        self.o = LO.Ops(False, run=lambda *a: 0, p=LO.paths(os.path.join(self.tmp, "run")), out=lambda *_: None)
        self.seal = os.path.join(self.tmp, "out", "seal_20261210T020000Z")
        os.makedirs(self.seal)
        with open(os.path.join(self.seal, "M1_RECORD.json"), "w") as f:
            json.dump({"run": {"lineups": [{"ids": ["h", "c1", "c2"]}], "candidates": {
                "0.0": cand("h"), "1.0": cand("c1", after="h"), "2.0": cand("c2")}}}, f)
        self.pin = os.path.join(self.seal, ML.PIN_NAME)
        with open(self.pin, "w") as f:
            json.dump(PIN, f)
        rd = ML.run_dir_outside(self.o.p, "/x/runs/run_198")
        os.makedirs(rd)
        for name, obj in (("TELEGRAM_DELIVERY.json", {"messages": [{"key": "video:16x9", "message_id": "1"}]}),
                          ("edl.json", {"caption": "A caption.", "title": "t"}), ("ATTESTATION.json", {})):
            with open(os.path.join(rd, name), "w") as f:
                json.dump(obj, f)

    def deliver(self):
        ML.EPISODE.clear()
        ML.EPISODE.update({"build_no": 198, "episode_no": 1, "t0": self.o.clock() - 60, "outcome": EP.DELIVERED,
                           "stage": "delivered", "run_dir": "/x/runs/run_198", "pin": self.pin, "seal_dir": self.seal})
        ML._delivered_facts(self.o, ML.EPISODE)
        ML.end_episode(self.o, 198, "2026-12-09", ML.EPISODE["t0"], 0, "the launch ended")
        return ML.EPISODE

    def test_the_record_and_the_messages_carry_the_listing(self):
        ep = self.deliver()
        self.assertEqual(ep["trial"]["number"], 1)
        self.assertEqual([x["cut"] for x in ep["trial"]["pairings"]], ["c1"])
        self.assertEqual([w for w, _ in self.sent], ["paste-ready caption", "first comment", "trial listing 1", "end"])
        self.assertIn('BEFORE IT, the opener (Chan A): "opener words"', self.sent[2][1])
        self.assertIn("Trial (the supporting-clip reading, delivery 1 of 3): 1 supporting clip(s)", self.sent[3][1])
        self.assertIn("the trial's listing (1 message) are the messages above this one", self.sent[3][1])

    def test_after_three_trial_deliveries_no_listing_is_made(self):
        for b in (198, 199, 200):
            EP.record_delivered({"build_no": b, "at": "2026-12-10T03:00:00+00:00"})
        ep = self.deliver()
        self.assertNotIn("trial", ep)
        self.assertEqual([w for w, _ in self.sent], ["paste-ready caption", "first comment", "end"])

    def test_an_unreadable_seal_record_is_named_and_the_delivery_still_closes(self):
        os.remove(os.path.join(self.seal, "M1_RECORD.json"))
        ep = self.deliver()
        self.assertIn("FileNotFoundError", ep["trial"]["error"])
        self.assertIn("could not be read", self.sent[2][1])
        self.assertEqual(ep["closed_as"], "DELIVERED")


if __name__ == "__main__":
    unittest.main()
