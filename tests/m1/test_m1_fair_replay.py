"""THE FAIR REPLAY's own rules (m1/tools/fair_replay.py; the execution owner, 9 Dec 2026 22:50 ET, E): every chooser
input frozen at the window's decision clock (a seal or screen folder clocked later is never read); a window the episode
never reached is UNKNOWN, never empty; labels score a line-up in each cut's role and after its actual predecessor:
COMPLETE, PARTIAL (the unknown checks named) or REFUSED (an unconditional code refuses in any role; a contextual one
only alone or after the same predecessor). Records written here; the tool run as a subprocess (no socket)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from m1 import launch as ML  # noqa: F401  (first: it puts tests/package and its lean/ folder on the path)
from m1 import episode as EP
from m1.tools import fair_replay as FR

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALL = {"lock": [{"verdict": "PASS"}], "cuttable": [{"verdict": "PASS"}], "out_edge": [{"verdict": "PASS"}],
       "exclusion": [{"verdict": "PASS"}], "visual": [{"verdict": "PASS"}]}


def ev(**cuts):
    return {k: {**ALL, **v} for k, v in cuts.items()}


class TheLabels(unittest.TestCase):
    def test_complete_partial_and_refused(self):
        e = ev(A={"step_a": [{"verdict": "PASS", "after": None}], "hook": [{"verdict": "PASS"}]},
               B={"step_a": [{"verdict": "PASS", "after": "A"}]}, C={"step_a": [{"verdict": "PASS", "after": None}]})
        self.assertEqual(FR.label(["A", "B", "C"], e)[0], "COMPLETE")
        del e["C"]["visual"]
        st, why, unknown = FR.label(["A", "B", "C"], e)
        self.assertEqual((st, unknown), ("PARTIAL", ["visual"]))
        e["C"]["lock"] = [{"verdict": "FAIL"}]
        self.assertEqual(FR.label(["A", "B", "C"], e)[0], "REFUSED")

    def test_a_contextual_refusal_counts_only_after_the_same_predecessor(self):
        e = ev(A={"step_a": [{"verdict": "PASS"}], "hook": [{"verdict": "PASS"}]},
               X={"step_a": [{"verdict": "PASS"}], "hook": [{"verdict": "PASS"}]},
               B={"step_a": [{"verdict": "FAIL", "after": "A", "codes": ["REFERENT_OUTSIDE"]}]},
               C={"step_a": [{"verdict": "PASS"}]})
        self.assertEqual(FR.label(["A", "B", "C"], e)[0], "REFUSED")
        st, _, unknown = FR.label(["X", "B", "C"], e)                  # after X: not refused, unknown
        self.assertEqual((st, unknown), ("PARTIAL", ["step_a"]))

    def test_an_unconditional_code_refuses_in_any_role_and_after_any_predecessor(self):
        e = ev(X={"step_a": [{"verdict": "PASS"}], "hook": [{"verdict": "PASS"}]},
               B={"step_a": [{"verdict": "FAIL", "after": "A", "codes": ["NOT_OWN_SINCERE", "REFERENT_OUTSIDE"]}]},
               C={"step_a": [{"verdict": "PASS"}]})
        self.assertEqual(FR.label(["X", "B", "C"], e)[0], "REFUSED")
        self.assertEqual(FR.label(["B", "X", "C"], e)[0], "REFUSED")

    def test_an_opener_needs_step_a_alone_and_the_hook(self):
        e = ev(A={"step_a": [{"verdict": "PASS", "after": "Z"}]}, B={"step_a": [{"verdict": "PASS"}]},
               C={"step_a": [{"verdict": "PASS"}]})
        st, _, unknown = FR.label(["A", "B", "C"], e)
        self.assertEqual((st, sorted(unknown)), ("PARTIAL", ["hook", "step_a"]))


class TheFrozenInputs(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="m1_fair_")
        self.addCleanup(shutil.rmtree, self.root, True)

    def seal(self, name, now, cut):
        d = os.path.join(self.root, name)
        os.makedirs(d)
        json.dump({"now": now, "run": {"candidates": {"0.0": {
            "moment_id": cut, "status": "FAIL", "spec": {"moment_id": cut, "text": "w"},
            "checks": {"step_a_first": {"backend": "g", "fails": ["NOT_OWN_SINCERE"]}}}}}},
            open(os.path.join(d, "M1_RECORD.json"), "w"))

    def test_a_folder_clocked_after_the_decision_is_never_read(self):
        self.seal("seal_20261209T010000Z", "2026-12-09T01:00:00+00:00", "early")
        self.seal("seal_20261209T030000Z", "2026-12-09T03:00:00+00:00", "late")
        with mock.patch.object(EP, "SEAL_ROOT", self.root):
            got = FR.frozen_refusals(EP, "2026-12-09T02:00:00+00:00")
        self.assertEqual([x["cut"] for x in got], ["early"])

    def test_a_window_never_reached_is_unknown_and_an_empty_one_is_empty(self):
        empty = os.path.join(self.root, "lineups_empty.json")
        json.dump({"clock": "2026-12-09T02:00:00+00:00", "window_h": 12, "lineups": [], "stories": {}},
                  open(empty, "w"))
        spec = os.path.join(self.root, "SPEC.json")
        json.dump([{"name": "never", "lineups": os.path.join(self.root, "missing.json")},
                   {"name": "empty", "lineups": empty}], open(spec, "w"))
        out = os.path.join(self.root, "SHORT.json")
        r = subprocess.run([sys.executable, "-B", os.path.join(REPO, "m1", "tools", "fair_replay.py"), "shortlists",
                            "--code-root", REPO, "--spec", spec, "--out", out], capture_output=True, text=True,
                           timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        got = {w["name"]: w["status"] for w in json.load(open(out))["windows"]}
        self.assertEqual(got, {"never": "UNKNOWN", "empty": "EMPTY"})


if __name__ == "__main__":
    unittest.main()
