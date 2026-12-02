"""STEP 4, the fidelity guard (m1/fidelity.py) on REAL render records: the 13 Nov delivered run
(/home/ultron/protocol_pulse/runs/pinned_20261113_211048, read only; its files are copied before any change) against a
plan taken from the pin it rendered. Must-pass: unchanged, the guard passes and records the regenerated sign-off. Must-
fail: every kind of downstream replacement (order, a word, a host line, an added intro, a dropped part in one format,
other pin bytes, a missing record)."""
import copy
import hashlib
import json
import os
import shutil
import tempfile
import unittest

from m1 import fidelity as FG

V = "/home/ultron/protocol_pulse/runs/pinned_20261113_211048"
FILES = ("PINNED_DECISION.json", "edl.json", "cuts_final.json", "vo_audio/VO_MANIFEST.json",
         "qa/concat_manifest_16x9.json", "qa/concat_manifest_9x16.json", "EDITORIAL_REVIEW.json", "EDITORIAL_GATE.json")


def plan_from_pin(pin):
    mp = pin["moments_package"]
    labels = ["hook"] + [f"clip_{i:02d}" for i in range(1, len(pin["segments"]))]
    return {"segments": [{"label": lb, "video_id": s["video_id"], "channel": s["channel"], "start": s["start"],
                          "end": s["end"], "text": s["approved_text"]} for lb, s in zip(labels, pin["segments"])],
            "lines": {"intro": mp["edl_vo"]["intro"], "bridges": list(mp["edl_vo"]["bridges"])},
            "title": mp["title"], "caption": mp["caption"], "signoff_expected": mp["signoff_expected"]}


@unittest.skipUnless(os.path.isdir(V), "the 13 Nov delivered run")
class TheGuard(unittest.TestCase):
    def setUp(self):
        self.run = tempfile.mkdtemp(prefix="m1_fid_")
        for f in FILES:
            os.makedirs(os.path.dirname(os.path.join(self.run, f)), exist_ok=True)
            shutil.copyfile(os.path.join(V, f), os.path.join(self.run, f))
        with open(os.path.join(self.run, "PINNED_DECISION.json")) as f:
            dec = json.load(f)
        self.pin = dec["pin"]
        self.raw = json.dumps(self.pin).encode()
        dec["pin_sha256"] = hashlib.sha256(self.raw).hexdigest()       # the copy reads these bytes
        self.put("PINNED_DECISION.json", dec)
        self.plan = plan_from_pin(self.pin)

    def put(self, rel, obj):
        with open(os.path.join(self.run, rel), "w") as f:
            json.dump(obj, f)

    def get(self, rel):
        with open(os.path.join(self.run, rel)) as f:
            return json.load(f)

    def check(self, plan=None):
        return FG.check(plan or self.plan, self.pin, self.run, pin_bytes=self.raw)

    def test_must_pass_the_delivered_run_against_its_own_pin(self):
        r = self.check()
        self.assertTrue(r["pass"], r["differences"])
        self.assertEqual(r["verdict"], "PASS")
        so = r["recorded"]["signoff"]
        self.assertFalse(so["same"])                                    # the render wrote its sign-off again
        self.assertEqual(so["spoken_script"], "Clips today from Simply Bitcoin, CNBC Television, and Scott Melker. "
                                              "Go follow them. Links are below in the description.")
        self.assertIn("review", r["recorded"]["render_review"])

    def test_must_fail_another_order(self):
        p = copy.deepcopy(self.plan)
        p["segments"][1], p["segments"][2] = p["segments"][2], p["segments"][1]
        p["segments"][1]["label"], p["segments"][2]["label"] = "clip_01", "clip_02"
        r = self.check(p)
        self.assertFalse(r["pass"])
        self.assertTrue(any("video" in d for d in r["differences"]), r["differences"])

    def test_must_fail_one_word_changed(self):
        p = copy.deepcopy(self.plan)
        p["segments"][1]["text"] = p["segments"][1]["text"].replace("8 billion", "9 billion")
        r = self.check(p)
        self.assertFalse(r["pass"])
        self.assertTrue(any("clip_01" in d and "words" in d for d in r["differences"]), r["differences"])

    def test_must_fail_another_host_line(self):
        edl = self.get("edl.json")
        edl["vo"]["bridges"][0]["text"] = "Something the manifest never said."
        self.put("edl.json", edl)
        r = self.check()
        self.assertFalse(r["pass"])
        self.assertTrue(any("lines after clips" in d for d in r["differences"]), r["differences"])

    def test_must_fail_an_intro_the_render_did_not_play(self):
        p = copy.deepcopy(self.plan)
        p["lines"]["intro"] = "A line the render never voiced."
        r = self.check(p)
        self.assertFalse(r["pass"])
        self.assertTrue(any("vo_intro" in d for d in r["differences"]), r["differences"])

    def test_must_fail_a_part_dropped_from_one_format(self):
        m = self.get("qa/concat_manifest_9x16.json")
        m["segments"] = [x for x in m["segments"] if x["label"] != "vo_bridge_01"]
        self.put("qa/concat_manifest_9x16.json", m)
        r = self.check()
        self.assertFalse(r["pass"])
        self.assertTrue(any("concat_manifest_9x16" in d for d in r["differences"]), r["differences"])
        self.assertTrue(any("two formats" in d for d in r["differences"]), r["differences"])

    def test_must_fail_other_pin_bytes(self):
        r = FG.check(self.plan, self.pin, self.run, pin_bytes=self.raw + b" ")
        self.assertFalse(r["pass"])
        self.assertTrue(any("other bytes" in d for d in r["differences"]), r["differences"])

    def test_must_fail_a_missing_record(self):
        os.remove(os.path.join(self.run, "qa", "concat_manifest_16x9.json"))
        r = self.check()
        self.assertFalse(r["pass"])
        self.assertTrue(any("concat_manifest_16x9.json" in d for d in r["differences"]), r["differences"])

    def test_the_cli_exits_1_on_a_difference(self):
        p = copy.deepcopy(self.plan)
        p["title"] = "Another title"
        pp = os.path.join(self.run, "plan.json")
        with open(pp, "w") as f:
            json.dump(p, f)
        pin = os.path.join(self.run, "pin.json")
        with open(pin, "wb") as f:
            f.write(self.raw)
        out = os.path.join(self.run, "FIDELITY.json")
        self.assertEqual(FG.main(["--plan", pp, "--pin", pin, "--run-dir", self.run, "--out", out]), 1)
        with open(out) as f:
            self.assertEqual(json.load(f)["verdict"], f"FAILED: {FG.FAILED}")


if __name__ == "__main__":
    unittest.main()
