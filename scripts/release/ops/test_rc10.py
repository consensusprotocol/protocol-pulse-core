"""What is special about web-rc10's copy of the release commands: its pins, its one step, and that nothing of web-rc9 is left
in force. Run: python3 -I -B test_rc10.py      (offline; reads the two bundles beside the package)"""
import hashlib, json, os, re, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import runtime_contract as rc
REAL = {k: json.loads(json.dumps(getattr(rc, k))) for k in ("STAGES", "PROFILES", "PROFILE_SHA")}      # before the test fixtures add their invented stages
import synthetic_fixtures as fx
import web_transition as wt
PKG = HERE.parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BUNDLE = {k: Path(wt.PRODUCTION[k]) for k in ("rc10", "r1")}
manifest = lambda k: json.loads((BUNDLE[k] / "MANIFEST.json").read_text())


class Pins(unittest.TestCase):
    def test_bundles_are_the_pinned_ones(self):
        for k, name in (("rc10", "web-rc10"), ("r1", "web-rc10-r1")):
            self.assertEqual(sha(BUNDLE[k] / "MANIFEST.json"), wt.MANIFESTS[k])
            self.assertEqual(sha(BUNDLE[k] / "deploy_phase0.py"), wt.RELEASE_TOOL_PIN)
            f = BUNDLE[k] / "files/core/RELEASE.json"; meta = json.loads(f.read_text())
            start = hashlib.sha256("".join("%s\0%s\n" % (n, meta["files"][n]) for n in sorted(meta["files"])).encode()).hexdigest()[:16]
            self.assertEqual((meta["release"], (sha(f), start), len(meta["files"])), (name, rc.RELEASES[name], rc.DEPENDENCY_COUNT))
        self.assertEqual(set(rc.RELEASES), {"web-rc10", "web-rc10-r1"})

    def test_baseline_is_what_the_release_expects_to_replace(self):
        old = {f: v[0] for f, v in manifest("rc10")["files"].items()}
        self.assertEqual(len(old), rc.DEPENDENCY_COUNT)
        self.assertEqual(hashlib.sha256(json.dumps(dict(sorted(old.items())), sort_keys=True, separators=(",", ":")).encode()).hexdigest(), rc.REAL_PINS["baseline_inventory_sha256"])

    def test_same_rule_gives_the_accepted_pin_of_web_rc9(self):
        f = Path("/home/ultron/pp_phase0_20261217/web1/rel_web-rc9/MANIFEST.json")
        old = {n: v[0] for n, v in json.loads(f.read_text())["files"].items()}
        self.assertEqual(hashlib.sha256(json.dumps(dict(sorted(old.items())), sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                         "a3a3d2aab7af4b9a87c1729d5113052dadee7d25fd24e1809fc77fb310a7c633")

    def test_recovery_release_touches_only_files_of_the_release(self):
        self.assertLess(set(manifest("r1")["files"]), set(manifest("rc10")["files"]))
        files = json.loads((BUNDLE["rc10"] / "files/core/RELEASE.json").read_text())["files"]
        for f, (before, after) in manifest("r1")["files"].items():
            self.assertEqual(before, files[f] if f in files else sha(BUNDLE["rc10"] / "files/core/RELEASE.json"), f)

    def test_guard_files_are_revision_3s_own(self):
        for name, want in (("hub_receipt.py", "c7fbaba0544fe8967afe00121a1748201846c9daa3e96073826b8e9aaf7aaa59"), ("pp_hub_check.ps1", "975bd1436a592f5fec06ced229b90d7546df4f22a97628fba87c521dec4c76c0")):
            self.assertEqual(sha(HERE / name), want)
        for name in ("verify_containment.py", "site_health_guarded.sh"):
            self.assertNotRegex((HERE / name).read_text(), r"(?i)web-rc\d+")

    def test_nothing_of_web_rc9_is_in_force(self):
        for f in [*HERE.glob("*.py"), *(PKG / "drill").glob("*.py"), PKG / "unit_source_check.py"]:
            if f.name != Path(__file__).name:
                self.assertEqual([x for x in re.findall(r"\S*rc9\S*", f.read_text(), re.I) if "0057_GPT2_RC9_" not in x], [], f.name)
        for release in ("rel_web-rc9", "recovery9/rel_web-rc9-r1"):
            self.assertNotIn(sha(Path("/home/ultron/pp_phase0_20261217/web1") / release / "files/core/RELEASE.json"), [x for x, _ in rc.RELEASES.values()])


class OneStep(unittest.TestCase):
    def test_the_only_step_switches_exactly_the_design(self):
        self.assertEqual((REAL["STAGES"], set(REAL["PROFILES"]), set(REAL["PROFILE_SHA"])), (["off", "design"], {"off", "design"}, {"off", "design"}))
        self.assertEqual([f for f, on in REAL["PROFILES"]["design"].items() if on], ["PP_FEATURE_DESIGN_F"]); self.assertEqual(set(REAL["PROFILES"]["off"].values()), {False})
        self.assertEqual(len(rc.FLAGS), 12)

    def test_profile_files(self):
        for p in REAL["STAGES"]:
            for d in ("profiles", "inputs/website_inputs/profiles"): self.assertEqual(sha(PKG / d / (p + ".conf")), REAL["PROFILE_SHA"][p])
            lines = (PKG / "profiles" / (p + ".conf")).read_text().splitlines()
            self.assertEqual(lines, ["[Service]"] + ["Environment=%s=%d" % (f, REAL["PROFILES"][p][f]) for f in rc.FLAGS])
        self.assertEqual({x.name for x in (PKG / "profiles").iterdir()}, {"off.conf", "design.conf"})

    def test_source_check(self):
        self.assertEqual({sha(PKG / "unit_source_check.py"), sha(PKG / "inputs/website_inputs/unit_source_check.py"), rc.PINNED_INPUTS["website_inputs/unit_source_check.py"]}, {wt.SOURCE_CHECK_PIN})
        sc = wt.load(PKG / "unit_source_check.py", "sc")
        self.assertEqual((sc.PROFILE, str(sc.TARGET), sc.PIN), (REAL["PROFILE_SHA"], rc.DROP_IN_PATH, rc.UNIT_PIN))
        d = dict(DropInPaths="", FragmentPath="", WorkingDirectory="", ActiveState="", SubState="", MainPID="0", NeedDaemonReload="no", NRestarts="0")
        got = {(p, r) for p in REAL["STAGES"] for r in ("web-rc10", "web-rc10-r1", "web-rc9", "web-rc9-r1") if sc.inspect(d, p, r)["source_checks"]["launch_scope"]}
        self.assertEqual(got, {("off", "web-rc10"), ("design", "web-rc10"), ("off", "web-rc10-r1")})

    def test_the_switch_is_the_one_the_program_reads(self):
        m = wt.load(BUNDLE["rc10"] / "files/core/features.py", "features_of_the_bundle")      # runs the bytes; leaves nothing in the bundle's folder
        for value, want in (("1", True), ("0", False), ("", False), (None, False)):
            with mock.patch.dict(os.environ, {} if value is None else {"PP_FEATURE_DESIGN_F": value}, clear=True): self.assertIs(m.on("design_f"), want)

    def test_plan(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(rc, "STAGES", tuple(REAL["STAGES"])):
            h = SimpleNamespace(rc=rc, dropin=Path(t) / "50-rc10.conf")
            self.assertEqual(wt.plan(h, "install_off"), ("install_off", "baseline-original", "web-rc10", "none", "off"))
            with self.assertRaises(wt.Stop): wt.plan(h, "forward")               # not installed yet
            h.dropin.write_bytes((PKG / "profiles/off.conf").read_bytes())
            self.assertEqual(wt.plan(h, "forward"), ("stage_forward", "web-rc10", "web-rc10", "off", "design"))
            with self.assertRaises(wt.Stop): wt.plan(h, "back")
            h.dropin.write_bytes((PKG / "profiles/design.conf").read_bytes())
            self.assertEqual(wt.plan(h, "back"), ("stage_back", "web-rc10", "web-rc10", "design", "off"))
            with self.assertRaises(wt.Stop): wt.plan(h, "forward")
            self.assertEqual(wt.plan(h, "enter_recovery")[1:], ("web-rc10", "web-rc10-r1", "off", "off"))

    def test_recovery_release_with_the_design_on_is_refused(self):
        with self.assertRaises(rc.Refusal) as e: rc.validate(fx.build("enter_recovery", "web-rc10", "web-rc10-r1", "design", "design"), fx.config())
        self.assertEqual(e.exception.code, "RECOVERY_NOT_ALL_OFF")

    def test_runbook_is_the_pinned_one_and_names_these_pins(self):
        f = PKG / "inputs/website_inputs/RUNBOOK_WEB_RC10.md"; text = f.read_text()
        self.assertEqual(sha(f), rc.PINNED_INPUTS["website_inputs/RUNBOOK_WEB_RC10.md"])
        for pin in (*wt.MANIFESTS.values(), wt.RELEASE_TOOL_PIN, sha(BUNDLE["rc10"].parent / "FREEZE_web-rc10.sha256"), *(" ".join((n, d, "ok")) for n, (_, d) in rc.RELEASES.items())):
            self.assertIn(pin, text)


if __name__ == "__main__":
    unittest.main()
