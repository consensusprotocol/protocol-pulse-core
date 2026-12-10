"""JOB 2's consumers (the execution owner, 10 Dec 2026 07:50 ET): the editor counts the cross-story group as ONE story
inside PER_STORY and MAX_STORIES, never on top, keeps its alternates related to every opener candidate, leaves out one
that draws on a story this acceptance delivered, and is told in a line why each cross-story line-up belongs together
(nothing else in its prompt changes); the screen refills a cross-story slot only from cuts related to every opener
candidate; the manifest of a cross-story choice names its stories and passes read_manifest. On test_m1_cross's synthetic
pool (no socket: tests/m1/conftest.py)."""
import json
import os
import tempfile
import unittest

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import lineups as L
from m1 import editor as ED
from m1 import episode as EP
from test_m1_cross import BY, NOW, STORIES, SUPPORTS, cross, lu_of, one_story_lineups  # noqa: F401


class TheEditor(unittest.TestCase):
    def setUp(self):
        self.cls, self.rec = cross(["o1", "o3"], SUPPORTS)
        self.one = one_story_lineups()
        self.lu = lu_of(self.one, self.cls, self.rec)

    def test_cross_counts_as_one_story_inside_the_caps(self):
        for ps, ms in ((1, 1), (1, 2), (2, 2), (4, 8)):
            cands, *_ = ED.ranked_candidates(self.lu, {"keys": [], "moments": []}, per_story=ps, max_stories=ms)
            self.assertLessEqual(len({c["story"] for c in cands}), ms)
            self.assertLessEqual(sum(1 for c in cands if c["story"] == L.CROSS), ps)
            self.assertLessEqual(len(cands), ps * ms)
        cands, *_ = ED.ranked_candidates(self.lu, {"keys": [], "moments": []}, per_story=4, max_stories=8)
        self.assertTrue(any(c["story"] == L.CROSS for c in cands))
        self.assertTrue(all(c.get("cross") for c in cands if c["story"] == L.CROSS))
        self.assertFalse(any("cross" in c for c in cands if c["story"] != L.CROSS))

    def test_the_one_story_candidates_are_unchanged(self):
        ex = {"keys": [], "moments": []}
        base, *_ = ED.ranked_candidates(lu_of(self.one, [], {}, STORIES) | {"stories": {
            k: v for k, v in self.lu["stories"].items() if k != L.CROSS}}, ex)
        got, *_ = ED.ranked_candidates(self.lu, ex)
        strip = lambda cs: [{k: v for k, v in c.items() if k != "n"} for c in cs if c["story"] != L.CROSS]   # noqa
        self.assertEqual(strip(got), strip(base))

    def test_the_prompt_marks_each_cross_line_up_and_its_request_stays_bounded(self):
        cands, cuts, sets, rankpos, _ = ED.ranked_candidates(self.lu, {"keys": [], "moments": []})
        text, labels, alts = ED.prompt_of(self.lu, cands, cuts, rankpos, {})
        lines = text.splitlines()
        xs = [c for c in cands if c["story"] == L.CROSS]
        self.assertTrue(xs)
        for c in cands:
            note = [ln for ln in lines if ln.strip().startswith(f"#{c['n']} is CROSS-STORY")]
            self.assertEqual(len(note), 1 if c["story"] == L.CROSS else 0)
            if c["story"] == L.CROSS:
                self.assertIn("Quantum computing fears miss the mark", note[0])
                self.assertIn("published within", note[0])
                for y in c["support"]:
                    lab = next(k for k, v in labels.items() if v == y)
                    self.assertIn(f"{lab} shares \"", note[0])
        self.assertLessEqual(sum(1 for ln in lines if ln.startswith("STORY ")), ED.MAX_STORIES)
        self.assertLessEqual(sum(1 for ln in lines if ln.lstrip().startswith("#") and ": " in ln
                                 and "CROSS-STORY" not in ln), ED.PER_STORY * ED.MAX_STORIES)
        self.assertIn(L.CROSS_HEADLINE, text)
        base_text = ED.prompt_of(self.lu, [c for c in cands if c["story"] != L.CROSS], cuts, rankpos, {})[0]
        self.assertNotIn("CROSS-STORY", base_text)
        for blk in (ED.STANDARD, ED.INSTRUCTIONS):                     # nothing else in the prompt changes
            self.assertIn(blk, text)

    def test_the_cross_line_names_a_story_held_opener_truthfully(self):
        ls, rec = cross(["q3", "o1"], SUPPORTS)
        x = next(x for x in ls if x["ids"][0] == "q3")
        c = {"n": 1, "story": L.CROSS, "hook": "q3", "support": x["ids"][1:]}
        one = {y: {"id": y} for y in x["ids"]}                       # a one-story line-up's records: no stories
        note = ED.cross_note(c, {y: f"A{i}" for i, y in enumerate(x["ids"])}, lu_of([], ls, rec), one)
        self.assertIn("its opener is in one of them", note)
        self.assertNotIn("no story", note)
        self.assertIn(STORIES[1]["headline"], note)                  # S-Q2 holds q3
        o = next(x for x in ls if x["ids"][0] == "o1")
        note = ED.cross_note({"n": 2, "story": L.CROSS, "hook": "o1", "support": o["ids"][1:]},
                             {y: f"B{i}" for i, y in enumerate(o["ids"])}, lu_of([], ls, rec), {})
        self.assertIn(f"its opener is in no story (the moments beside it in its own video are in "
                      f"\"{STORIES[1]['headline']}\")", note)

    def test_cross_alternates_stay_related_to_every_opener_candidate(self):
        rel = {"o1": {"q3", "q4"}, "o9": {"q3", "q7"}}
        got = ED.related_only({"opener": ["o9"], "q3": ["q6"], "q4": ["q7", "q4b"]}, "o1", rel)
        self.assertEqual(got["opener"], ["o9"])
        self.assertEqual(got["q3"], [])                               # q6: related to neither opener candidate
        self.assertEqual(got["q4"], [])                               # q7: not related to o1
        rel["o1"] |= {"q7"}
        self.assertEqual(ED.related_only({"opener": ["o9"], "q4": ["q7"]}, "o1", rel)["q4"], ["q7"])
        cands, *_ = ED.ranked_candidates(self.lu, {"keys": [], "moments": []})
        rmap = {o: set(v) for o, v in self.rec["related"].items()}
        for c in cands:
            if c["story"] != L.CROSS:
                continue
            for o in [c["hook"], *c["alts"]["opener"]]:
                for y in [*c["support"], *[z for k, v in c["alts"].items() if k != "opener" for z in v]]:
                    self.assertIn(y, rmap[o])

    def test_a_cross_survivors_alternates_stay_related(self):
        self.assertIn("q10", self.rec["related"]["o1"])
        self.assertNotIn("q10", self.rec["related"]["o3"])
        surv = [{"story": L.CROSS, "headline": L.CROSS_HEADLINE, "slots": [
            {"pick": "o1", "alternates": ["o3"]}, {"pick": "q3", "alternates": []}, {"pick": "q4", "alternates": []}]}]
        cands, *_ = ED.ranked_candidates(self.lu, {"keys": [], "moments": [], "survivors": surv})
        self.assertEqual(len(cands), 1)
        al = cands[0]["alts"]
        self.assertIn("o3", al["opener"])
        for y in al["q3"] + al["q4"]:
            self.assertIn(y, self.rec["related"]["o1"])
            self.assertIn(y, self.rec["related"]["o3"])
        self.assertTrue(al["q3"] + al["q4"])

    def test_a_cross_line_up_drawing_on_a_delivered_acceptance_story_is_left_out(self):
        ex = {"keys": [], "moments": [], "delivered": [{"story_id": "S-Q3", "acceptance": True}]}
        cands, *_ = ED.ranked_candidates(self.lu, ex, per_story=50)    # every cross line-up with alternates shown
        self.assertTrue(any(c["story"] == L.CROSS for c in cands))
        self.assertFalse(any(c["story"] == L.CROSS and "S-Q3" in c["cross"]["stories"] for c in cands))
        ex["delivered"][0]["acceptance"] = False                         # delivered, but not in this acceptance
        cands, *_ = ED.ranked_candidates(self.lu, ex, per_story=50)
        self.assertTrue(any(c["story"] == L.CROSS and "S-Q3" in c["cross"]["stories"] for c in cands))


class TheRefills(unittest.TestCase):
    def test_a_cross_slot_is_refilled_only_from_related_cuts(self):
        ls, rec = cross(["o1", "o3"], SUPPORTS)
        far = L.cut_of(BY["p1"], None, NOW)                             # playable, related to no opener
        rec = dict(rec, playable=list(rec["playable"]) + [dict(far, spec=None)])
        lu = lu_of([], ls, rec)
        slots = [{"pick": "o1", "alternates": []}, {"pick": "q3", "alternates": []}, {"pick": None, "alternates": []}]
        got = [c["id"] for c in EP.fillers(lu, L.CROSS, slots, 2, {}, limit=10)]
        self.assertTrue(got)
        self.assertTrue(set(got) <= set(rec["related"]["o1"]))
        self.assertNotIn("p1", got)
        slots[0]["alternates"] = ["o3"]                                 # every opener candidate: o1 and o3
        both = set(rec["related"]["o1"]) & set(rec["related"]["o3"])
        got2 = [c["id"] for c in EP.fillers(lu, L.CROSS, slots, 2, {}, limit=10)]
        self.assertTrue(got2)
        self.assertTrue(set(got2) <= both)
        slots[0] = {"pick": "q4", "alternates": []}                     # an opener the record does not hold: none
        self.assertNotIn("q4", rec["related"])
        self.assertEqual(EP.fillers(lu, L.CROSS, slots, 2, {}, limit=10), [])

    def test_a_one_story_slot_is_refilled_as_before(self):
        lu = lu_of([], [], {"headline": "h", "playable": [dict(L.cut_of(BY[x], None, NOW), spec=None)
                                                          for x in ("p1", "p2")]})
        lu["stories"]["S-P"]["playable"] = lu["stories"][L.CROSS]["playable"]
        lu["stories"]["S-Q2"]["playable"] = [dict(L.cut_of(BY[x], None, NOW), spec=None) for x in ("o1", "q3")]
        slots = [{"pick": "o1", "alternates": []}, {"pick": "q3", "alternates": []}, {"pick": None, "alternates": []}]
        self.assertEqual([c["id"] for c in EP.fillers(lu, "S-P", slots, 2, {}, limit=10)], ["p1", "p2"])


class TheManifest(unittest.TestCase):
    def test_a_cross_choice_names_its_stories_and_passes_read_manifest(self):
        from m1 import write_manifest as WM
        from m1 import seal_manifest as SM
        ls, rec = cross(["o1"], SUPPORTS)
        lu = lu_of([], ls, rec)
        d = tempfile.mkdtemp(prefix="m1_cross_")
        lj, chf = os.path.join(d, "lineups.json"), os.path.join(d, "choice.json")
        with open(lj, "w") as f:
            json.dump(lu, f)
        ch = {"story": L.CROSS, "window_h": 48, "why": "three channels on one point", "title": "Quantum is not RSA",
              "caption": "Bitcoin does not use RSA.", "closing": ["Bitcoin's math is not the bank's math, so the "
                                                                    "quantum scare misses."] * 3, "bridges": {},
              "slots": [{"pick": "o1", "alternates": []}, {"pick": "q3", "alternates": ["q6"]},
                        {"pick": "q4", "alternates": ["q7"]}]}
        with open(chf, "w") as f:
            json.dump(ch, f)
        out = os.path.join(d, "m.json")
        self.assertEqual(WM.main(["--choice", chf, "--lineups", lj, "--out-json", out, "--out-md", out + ".md"]), 0)
        man = SM.read_manifest(out)
        st = man["story"]
        self.assertEqual(st["id"], L.CROSS)
        self.assertTrue(st.get("cross"))
        self.assertEqual(st.get("headline_from"), "S-Q2")              # holds q3, and o1's passage: two picks
        self.assertEqual(st["headline"], STORIES[1]["headline"])
        named = {z["id"]: z for z in st.get("stories") or []}
        self.assertEqual(sorted(named), ["S-Q2", "S-Q3"])
        self.assertEqual(named["S-Q2"]["holds"], ["q3"])
        self.assertEqual(named["S-Q2"]["beside"], ["o1"])
        self.assertEqual(named["S-Q3"]["holds"], ["q4"])
        self.assertEqual(named["S-Q3"]["headline"], STORIES[2]["headline"])
        with open(out + ".md") as f:
            self.assertIn("Cross-story", f.read())

    def test_a_one_story_manifest_is_unchanged(self):
        from m1 import write_manifest as WM
        ls = one_story_lineups()
        lu = lu_of(ls, [], {})
        del lu["stories"][L.CROSS]
        self.assertIsNone(WM.cross_story(lu, {"story": "S-P", "slots": [{"pick": x} for x in ls[0]["ids"]]},
                                         {c["id"]: c for c in ls[0]["clips"]}))


if __name__ == "__main__":
    unittest.main()
