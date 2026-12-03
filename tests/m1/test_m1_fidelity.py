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


class TheRevisionAgainstBuild186(unittest.TestCase):
    """186b (owner PBX, 2 Dec 2026): a revision is identical to the run it revises but for the opener's in point
    (fidelity.against), measured on copies of build 186's own records (the preserved reference)."""
    REF = "/home/ultron/pp_reference/build186_2026-12-02/render_run/pinned_20261203_003727"
    FILES = ("PINNED_DECISION.json", "edl.json", "cuts_final.json", "vo_audio/VO_MANIFEST.json",
             "qa/concat_manifest_16x9.json", "qa/concat_manifest_9x16.json")

    def setUp(self):
        if not os.path.isdir(self.REF):
            self.skipTest("build 186's reference is not on this machine")
        import shutil
        import tempfile
        self.tmp = tempfile.mkdtemp(prefix="m1_against_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.ref = os.path.join(self.tmp, "ref")
        for rel in self.FILES + tuple(f"vo_audio/{n}" for n in os.listdir(os.path.join(self.REF, "vo_audio"))):
            os.makedirs(os.path.dirname(os.path.join(self.ref, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(self.REF, rel), os.path.join(self.ref, rel))
        self.rev = os.path.join(self.tmp, "rev")
        shutil.copytree(self.ref, self.rev)

    def edit(self, rel, fn):
        p = os.path.join(self.rev, rel)
        with open(p) as f:
            d = json.load(f)
        fn(d)
        with open(p, "w") as f:
            json.dump(d, f)

    def hook(self, cuts):
        h = next(c for c in cuts if c["clip_id"] == "hook")
        h.update(cut_in=14.37, fade_in_ms=30, lead_in_pad_s=0.25, cut_duration=5.62,
                 revision_timing={"recorded_frames": 137, "cut_frames": 135, "pad_frames": 2, "pad_s": 0.08})

    def test_only_the_openers_in_point_changed_passes_and_is_reported(self):
        from m1 import fidelity as FG
        self.edit("cuts_final.json", self.hook)
        r = FG.against(self.ref, self.rev)
        self.assertEqual(r["verdict"], "PASS", r["differences"])
        self.assertEqual(r["revised"]["hook"], {"cut_in": [14.32, 14.37], "fade_in_ms": [80, 30],
                                                "lead_in_pad_s": [0.0, 0.25]})

    def test_must_fail_anything_else_that_changed(self):
        from m1 import fidelity as FG
        cases = {
            "a clip's in point": ("cuts_final.json", lambda c: [x.update(cut_in=x["cut_in"] + 0.05) for x in c
                                                                if x["clip_id"] == "clip_01"]),
            "the opener's out point": ("cuts_final.json", lambda c: [x.update(cut_out=x["cut_out"] - 0.1) for x in c
                                                                     if x["clip_id"] == "hook"]),
            "the host line": ("vo_audio/VO_MANIFEST.json", lambda v: v["bridge_01"].update(text="Bitcoin changes.")),
            "the order of the parts": ("qa/concat_manifest_9x16.json",
                                       lambda m: m["segments"].insert(1, m["segments"].pop(3))),
            "the pin": ("PINNED_DECISION.json", lambda d: d.update(pin_sha256="0" * 64)),
            "a revision record on a clip that was not revised": (
                "cuts_final.json", lambda c: [x.update(revision_timing={"pad_s": 0.08}) for x in c
                                              if x["clip_id"] == "clip_01"]),
        }
        for name, (rel, fn) in cases.items():
            with self.subTest(name):
                self.setUp()
                self.edit("cuts_final.json", self.hook)
                self.edit(rel, fn)
                self.assertEqual(FG.against(self.ref, self.rev)["verdict"], f"FAILED: {FG.FAILED}")
        with self.subTest("a voice stem not byte-identical"):
            self.setUp()
            stem = next(n for n in os.listdir(os.path.join(self.rev, "vo_audio")) if n.endswith(".wav"))
            with open(os.path.join(self.rev, "vo_audio", stem), "r+b") as f:
                f.seek(-2, 2)
                f.write(b"\x01\x02")
            self.assertEqual(FG.against(self.ref, self.rev)["verdict"], f"FAILED: {FG.FAILED}")
