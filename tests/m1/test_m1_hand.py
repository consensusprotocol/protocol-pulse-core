"""`m1/launch.py hand` (the owner, PBX 10 Dec 2026 07:43 ET: "Deliver me a video with this new route you're
describing"; the execution owner's Job 1): build 186's route, the line-up chosen by the session by hand, through the
episode's own seal, render, delivery and END card. Held on test_m1_episode's harness (the seal and the render stubbed at
their seams): the hand manifest is sealed with no enumeration, editor or screen; the sealed pin is rendered and
delivered under the route's note; a line-up the checks refused falls to the reserve; none sealed is no delivery with
every refusal named; G: no seal starts that the day's room could not carry through the render; the attempt is marked
hand_route (never acceptance) and the campaign's stop still refuses it; the END card names the route and the note; a
hand delivery is a delivered pin, never an acceptance episode."""
import json
import os
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import episode as EP
import lean_ops as LO  # noqa: E402

import test_m1_episode as T


class TheHandRoute(T.TheEpisode):
    def manifest(self, name, ids):
        path = os.path.join(self.tmp, name)
        with open(path, "w") as f:
            json.dump({"story": {"id": "S-x", "headline": "Freezing old coins"}, "choice": T.choice("S-x", ids)}, f)
        return path

    def hand(self, manifests, spent=0.0, pin=None):
        fake = T.Fake({}, {})
        o = LO.Ops(False, run=fake, p=self.p, out=lambda *_: None)
        ML.EPISODE.clear()
        with mock.patch.object(ML, "_ledger", lambda: (spent, 0.0)):
            ML.launch_hand(o, 401, 20000, manifests, 48.0, pin=pin)
        return fake, ML.EPISODE

    def test_the_hand_manifest_is_sealed_and_delivered_under_the_routes_note(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        man = self.manifest("hand.json", ["a", "b", "c"])
        fake, ep = self.hand([man])
        self.assertEqual([s["manifest"] for s in self.seals], [man])
        self.assertFalse([c for c, _ in fake.calls if "lineups.py" in c or "editor.py" in c])   # no enumeration,
        self.assertEqual(self.screens, [])                                                       # editor or screen
        self.assertEqual(self.seals[0]["window"], "48")
        self.assertEqual(self.renders[0]["label"], ML.HAND_LABEL)
        self.assertIn("Not counted toward the three autonomous episodes", self.renders[0]["label"])
        self.assertEqual((ep["outcome"], ep["route"]), (EP.DELIVERED, "hand"))
        self.assertEqual([e.get("route") for e in EP.read_delivered()], ["hand"])
        pin = self.renders[0]["pin"]
        self.assertIn(pin, EP.delivered_pins([], "/"))                    # its clips are never offered again
        got = [x for x in EP.delivered_stories([pin])]
        self.assertEqual(len(got), 1)
        self.assertNotIn("acceptance", got[0])                            # never an acceptance episode

    def test_a_line_up_the_checks_refused_falls_to_the_reserve(self):
        self.seal_results = [("HARD_REJECTED", "medley"), ("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        first, reserve = self.manifest("hand.json", ["a", "b", "c"]), self.manifest("reserve.json", ["d", "e", "f"])
        fake, ep = self.hand([first, reserve])
        self.assertEqual([s["manifest"] for s in self.seals], [first, reserve])
        self.assertEqual(self.renders[0]["pin"], os.path.join(self.sealed[0], ML.PIN_NAME))
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_none_sealed_is_no_delivery_and_every_refusal_is_named(self):
        self.seal_results = [("HARD_REJECTED", "medley"), ("HARD_REJECTED", "clips")]
        first, reserve = self.manifest("hand.json", ["a", "b", "c"]), self.manifest("reserve.json", ["d", "e", "f"])
        fake, ep = self.hand([first, reserve])
        self.assertEqual(self.renders, [])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.ABSTENTION, "refused by the checks"))
        self.assertIn("hand.json: refused at medley", ep["why"])
        self.assertIn("reserve.json: refused at clips", ep["why"])

    def test_an_infrastructure_failure_at_the_seal_runs_the_manifest_once_more_and_never_the_reserve(self):
        self.seal_results = [("INDETERMINATE", "lock"), ("INDETERMINATE", "lock")]
        first, reserve = self.manifest("hand.json", ["a", "b", "c"]), self.manifest("reserve.json", ["d", "e", "f"])
        fake, ep = self.hand([first, reserve])
        self.assertEqual([s["manifest"] for s in self.seals], [first, first])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "seal (lock)"))
        self.assertIn("m1/launch.py hand", ep["resume"])

    def test_no_seal_starts_that_the_room_could_not_carry_through_the_render(self):
        need = round(ML.FINISH_USD["seal"] + ML.FINISH_USD["render"], 2)
        man = self.manifest("hand.json", ["a", "b", "c"])
        fake, ep = self.hand([man], spent=5.0 - need + 0.01)
        self.assertEqual(self.seals, [])
        self.assertEqual((ep["outcome"], ep["stage"]), (EP.INFRA, "spend room"))
        self.assertIn(f"needs ${need:.2f}", ep["why"])
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.hand([man], spent=5.0 - need)                     # exactly the room: it runs
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_a_sealed_pin_is_rendered_again_without_a_seal(self):
        self.render_results = [dict(self.OK)]
        d = tempfile.mkdtemp(prefix="seal_", dir=self.tmp)
        with open(os.path.join(d, ML.PIN_NAME), "w") as f:
            json.dump(T.PIN, f)
        man = self.manifest("hand.json", ["a", "b", "c"])
        fake, ep = self.hand([man], pin=os.path.join(d, ML.PIN_NAME))
        self.assertEqual(self.seals, [])
        self.assertEqual(self.renders[0]["pin"], os.path.join(d, ML.PIN_NAME))
        self.assertEqual(ep["outcome"], EP.DELIVERED)

    def test_the_end_card_names_the_route_and_its_note(self):
        self.seal_results = [("SEALED", "seal")]
        self.render_results = [dict(self.OK)]
        fake, ep = self.hand([self.manifest("hand.json", ["a", "b", "c"])])
        ep["elapsed_s"] = 3600.0
        card = EP.end_card(ep)
        self.assertTrue(card.startswith("PULSE CHECK by hand, the build 186 route (build 401): DELIVERED"))
        self.assertEqual(card.splitlines()[1], ML.HAND_NOTE)
        self.assertIn("hand: the pipeline_pp_m1 session", card)
        self.assertIn("Sources:", card)


class TheHandClaim(unittest.TestCase):
    def setUp(self):
        import controls as CT
        saved = {k: getattr(CT, k) for k in ("why_not", "claim", "attempt_path")}
        self.addCleanup(lambda: [setattr(CT, k, v) for k, v in saved.items()])
        self.d = tempfile.mkdtemp(prefix="m1_hand_claim_")
        self.CT = CT

    def campaign(self, **kw):
        c = {"attempts": [{"day": "2026-12-09", "build_no": b, "acceptance": True, "outcome": "INDETERMINATE",
                           "stage": "x"} for b in range(187, 213)], "stopped": None, **kw}
        with open(os.path.join(self.d, "CAMPAIGN.json"), "w") as f:
            json.dump(c, f)

    def test_the_attempt_is_marked_hand_route_with_the_owners_words_and_never_acceptance(self):
        self.campaign()
        ML._marked_claim(402, "hand", ML.why_not_hand, {"hand_route": True}, "PBX 10 Dec: deliver me a video")
        rec = self.CT.claim(self.d, 402, 5.0)
        self.assertTrue(rec["hand_route"])
        with open(os.path.join(self.d, "CAMPAIGN.json")) as f:
            last = json.load(f)["attempts"][-1]
        self.assertEqual((last.get("hand_route"), last.get("acceptance"), last.get("owner_order")),
                         (True, None, "PBX 10 Dec: deliver me a video"))
        self.assertTrue(os.path.exists(os.path.join(self.d, f"ATTEMPT_{rec['day']}.hand.402.json")))
        with open(os.path.join(self.d, "CAMPAIGN.json")) as f:
            c = json.load(f)
        self.assertEqual(sum(1 for a in c["attempts"] if a.get("acceptance")), 26)   # the acceptance's count unchanged

    def test_the_campaigns_stop_and_the_days_ceiling_still_refuse(self):
        self.assertIn("STOPPED", ML.why_not_hand({"stopped": {"why": "2 failures"}, "attempts": []}, 5.0))
        self.assertIn("above $5.00", ML.why_not_hand({"stopped": None, "attempts": []}, 5.01))
        self.assertIsNone(ML.why_not_hand({"stopped": None, "attempts": [{}] * 40}, 5.0))   # not the m1 campaign's 14


class TheHandCommandLine(unittest.TestCase):
    def run_main(self, *args):
        with mock.patch.object(ML, "configure_hand", side_effect=AssertionError("configured")), \
                mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PP_SPEND_CAP_USD", None)
            os.environ.pop("PP_WINDOW_H", None)
            return ML.main(["hand", *args, "--dry-run"])

    def test_hand_refuses_without_the_owners_words_or_with_an_episode_or_run_argument(self):
        base = ["--build-no", "402", "--manifest", "docs/m1/MANIFEST_TODAY.json", "--window-h", "48",
                "--ceiling-usd", "5.00"]
        self.assertEqual(self.run_main(*base), 2)                                       # no --owner-order
        self.assertEqual(self.run_main(*base, "--owner-order", "  "), 2)
        self.assertEqual(self.run_main(*base, "--owner-order", "x", "--owner-override", "y"), 2)
        with mock.patch.object(ML, "configure_episode", side_effect=AssertionError("configured")):
            self.assertEqual(ML.main(["episode", "--build-no", "402", "--ceiling-usd", "5.00", "--reserve",
                                      "docs/m1/MANIFEST_TODAY.json", "--dry-run"]), 2)


for _name in [n for n in dir(T.TheEpisode) if n.startswith("test_")]:      # the harness only, not its tests twice
    setattr(TheHandRoute, _name, None)


if __name__ == "__main__":
    unittest.main()
