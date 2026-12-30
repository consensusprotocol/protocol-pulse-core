"""What is special about web-rc10's copy of the release commands: its pins, its one step, and that nothing of web-rc9 is left
in force. Run: python3 -I -B test_rc10.py      (offline; reads the two bundles beside the package)"""
import hashlib, json, os, re, sys, tempfile, unittest
from datetime import datetime, timedelta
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
rb0 = wt.load(PKG / "rb0_check.py", "rb0_check"); hub = wt.load(HERE / "hub_receipt.py", "hub_receipt")
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest(); text_sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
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

    def test_guard_files_are_revision_3s_own_except_for_the_signer(self):
        """With revision 3's pin put back, revision 3's digests must come out: nothing else has changed."""
        old, now = "c7fbaba0544fe8967afe00121a1748201846c9daa3e96073826b8e9aaf7aaa59", sha(HERE / "hub_receipt.py")
        self.assertEqual(text_sha(re.sub(r"\nSIGNER_PIN = .*\n", "\nSIGNER_PIN = None\n", (HERE / "hub_receipt.py").read_text())), old)
        for name, want in (("verify_containment.py", "93ae93b741219532df87e1f029a0092ba16d5e29c8d68772556cd05bab8cfdd7"), ("verify_containment_hub_receipt.diff", "0d06c8ddaab81b49fdac0c1d2d4a577945be2e752d764868c258bc4e45bf2338")):
            text = (HERE / name).read_text(); self.assertEqual((text.count(now), text_sha(text.replace(now, old))), (1, want), name)
        for name, want in (("site_health_guarded.sh", "b65d53920bdcb5c2a7fd7d88fba93b1a3dd097f25037e6204cc7f2a2bc07d2bf"), ("site_health_guarded.diff", "cf5d6a468bbc9ba6fa32d7d88dfd3fcc90a36591ffa01d687ba5a3604779f788"),
                           ("pp_hub_check.ps1", "975bd1436a592f5fec06ced229b90d7546df4f22a97628fba87c521dec4c76c0")):
            self.assertEqual(sha(HERE / name), want, name)

    def test_signer_is_the_marked_placeholder_or_one_complete_key(self):
        """hub_receipt.py, the key file and the runbook always say the same."""
        line = re.findall(r"\nSIGNER_PIN = (.*)\n", (HERE / "hub_receipt.py").read_text()); key = HERE / "pbx_allowed_signers"
        row = re.findall(r"\n\| Signer of approvals and Hub receipts \| (.*) \|\n", (PKG / "inputs/website_inputs/RUNBOOK_WEB_RC10.md").read_text())
        self.assertEqual((len(line), len(row)), (1, 1))
        if hub.SIGNER_PIN is None:
            self.assertRegex(line[0], "^None  # PLACEHOLDER: "); self.assertIn("PLACEHOLDER: no key yet", row[0]); self.assertFalse(os.path.lexists(key))
        else:
            self.assertEqual((line[0], hub.SIGNER_PIN, key.stat().st_mode & 0o777), ('"%s"' % sha(key), sha(key), 0o600)); self.assertIn("`%s`" % sha(key), row[0])
            self.assertRegex(key.read_text(), r'\APBX namespaces="pp-hub-receipt,pp-web-release" ssh-ed25519 [A-Za-z0-9+/]{68}\n\Z')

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

    def test_runbook_and_command_name_the_same_folders(self):
        text = (PKG / "inputs/website_inputs/RUNBOOK_WEB_RC10.md").read_text(); folder = BUNDLE["rc10"].parent.parent
        for line in ("\nR=%s\n" % folder, "\nA=%s " % wt.PRODUCTION["hub_receipts"], "\nG=%s\n" % wt.PRODUCTION["guard"], "`mkdir -m 700 %s`" % wt.PRODUCTION["hub_receipts"]): self.assertIn(line, text)
        self.assertEqual((wt.PRODUCTION["profiles"], wt.PRODUCTION["source_check"], wt.PRODUCTION["allowed_signers"]),
                         (str(folder / "ops/profiles"), str(folder / "ops/unit_source_check.py"), wt.PRODUCTION["guard"] + "/pbx_allowed_signers"))

    def test_runbook_is_the_pinned_one_and_names_these_pins(self):
        f = PKG / "inputs/website_inputs/RUNBOOK_WEB_RC10.md"; text = f.read_text()
        self.assertEqual(sha(f), rc.PINNED_INPUTS["website_inputs/RUNBOOK_WEB_RC10.md"])
        for pin in (*wt.MANIFESTS.values(), wt.RELEASE_TOOL_PIN, sha(BUNDLE["rc10"].parent / "FREEZE_web-rc10.sha256"), *(" ".join((n, d, "ok")) for n, (_, d) in rc.RELEASES.items())):
            self.assertIn(pin, text)


class BeforeAStep(unittest.TestCase):
    """rb0_check.py: the timing rule of record 0074 and the disk rule of record 0073."""
    START = datetime(2026, 12, 29, 4, 15, 12, tzinfo=rb0.ET)

    def test_refresh_windows_follow_the_start_time(self):
        ok = lambda m, need=5: rb0.timing(self.START, self.START + timedelta(minutes=m), need)[0]
        self.assertEqual([m for m in range(0, 121) if not ok(m, 0)], [*range(30, 40), *range(60, 70), *range(90, 100), 120])
        self.assertEqual([m for m in range(40, 60) if not ok(m)], [56, 57, 58, 59]); self.assertEqual([m for m in range(40, 60) if ok(m, 12)], [*range(40, 49)])
        later = self.START + timedelta(hours=14, minutes=33)                 # 18:48:12, the refresh that record 0074 watched began at 18:15:50
        self.assertEqual([a.strftime("%H:%M:%S") for a, _ in rb0.windows(self.START, later, 2)], ["18:45:12", "19:15:12"])

    def test_disk_rule(self):
        now = self.START; at = lambda hours, gib: (now - timedelta(hours=hours), gib)
        self.assertTrue(rb0.disk(100, [at(12, 150), at(6, 100), at(0, 93)], now)[0])                       # 107 GB six hours ago
        for free, seen in ((49.9, [at(6, 46)]), (100, [at(6, 103)]), (100, []), (100, [at(5.5, 93)])):      # too little, too fast, no reading, none near enough
            self.assertFalse(rb0.disk(free, seen, now)[0], (free, seen))

    def test_reads_only_time_and_size_from_the_scan_log(self):
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"2026-12-29 04:00:03,825 [WATCHDOG] ERROR: https://x/secret disk=1GB z\n2026-12-29 04:00:03,825 [WATCHDOG] INFO: Health: loop=True disk=99GB grade=B\ncut off"); f.flush()
            self.assertEqual(rb0.scan(f.name), [(datetime(2026, 12, 29, 4, 0, 3, tzinfo=rb0.ET), 99)])

    def test_what_cannot_be_read_is_a_stop(self):
        with mock.patch.object(rb0, "started", side_effect=ValueError("the service is activating, loaded")), mock.patch.object(rb0, "scan", side_effect=OSError()), mock.patch("builtins.print") as out:
            self.assertEqual(rb0.main(), 1)
        self.assertEqual(out.call_args[0][0], "STOP")

    def test_stopped_site_only_the_disk_counts(self):
        """Record 0077, correction 3: RB-5 with a stopped site. Every state that is neither running nor clearly stopped stays a STOP."""
        now = datetime.now(rb0.ET)
        def run(load, state, pid, gib_before, since=""):
            answer = SimpleNamespace(stdout="LoadState=%s\nActiveState=%s\nMainPID=%s\nActiveEnterTimestamp=%s\n" % (load, state, pid, since))
            with mock.patch.object(rb0.subprocess, "run", return_value=answer), mock.patch.object(rb0, "scan", return_value=[(now - rb0.SPAN, gib_before)]), \
                 mock.patch.object(rb0.shutil, "disk_usage", return_value=SimpleNamespace(free=100e9)), mock.patch("builtins.print") as out:
                code = rb0.main(12)
            text = [c[0][0] for c in out.call_args_list]; self.assertEqual(text[-1], "STOP" if code else "GO")
            return code, next(x for x in text if x.startswith("Timing"))[7:11]
        for state in ("inactive", "failed"):
            self.assertEqual(run("loaded", state, 0, 100), (0, "n/a "))                                # 107 GB six hours ago
            self.assertEqual(run("loaded", state, 0, 110), (1, "n/a "))                                # 118 GB: too much gone
        for unit in (("loaded", "activating", 0), ("loaded", "deactivating", 77), ("loaded", "inactive", 77), ("not-found", "inactive", 0), ("", "", "")):
            self.assertEqual(run(*unit, 100), (1, "STOP"), unit)
        start = lambda minutes: (now - timedelta(minutes=minutes)).astimezone(rb0.timezone.utc).strftime("%a %Y-%m-%d %H:%M:%S.%f UTC")
        self.assertEqual([run("loaded", "active", 77, 100, start(m)) for m in (5, 35)], [(0, "ok  "), (1, "STOP")])     # a running site keeps the timing rule


if __name__ == "__main__":
    unittest.main()
