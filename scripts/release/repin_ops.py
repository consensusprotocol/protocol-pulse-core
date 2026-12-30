#!/usr/bin/env python3
"""Makes web-rc10's release commands, revision 4, from web-rc9's reviewed ones (WEB_OPS_R3_20261226), by named changes only.

  repin_ops.py BUILD OUT     BUILD: folder written by build_rc10.py. OUT: a new folder.
  repin_ops.py --seal OUT    after the tests: writes OUT/SHA256SUMS over everything in it, and the one list above both folders.

Every change is written down here and must fit exactly as often as it says, otherwise the script stops. Whatever it does not name
stays byte for byte: above all the monitor and the Hub check. hub_receipt.py differs in one line, the signer, which is a marked
placeholder until set_signer_pin.py puts PBX's key there; verify_containment.py differs in the pin of that file.
OUT/CHANGES.diff shows the result against revision 3, OUT/CHANGES_SINCE_27DEC.diff against the package reviewed in record 0069.
Both older packages are only read.
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNBOOK = HERE.parents[1] / 'docs/integration/CUTOVER_RUNBOOK.md'
R3 = Path('/home/ultron/pp_operations/WEB_OPS_R3_20261226')
R3_SUMS = 'b554251f9fa5b15c08eba01c8a7f7d7835df116ec7416ac9a388643d2a5d5cc9'
CHECK = Path('/home/ultron/pp_operations/GPT2_RC9_QUAL_20261222_231305Z/unit_source_check.py')
CHECK_SHA = '26761648d23a51468a720bf73c68a3c25bc4bd803d1f0c5fca05721f7b1450d9'
RELEASE_TOOL = 'ccca19a1bea1170f8f11790efd5b475d84f7522398588307f7597c1f3113e63e'
FIRST = Path('/home/ultron/pp_f500_rc10_20261227/ops')  # the package of 27 Dec that record 0069 reviewed
FIRST_SUMS = '297dde68c8fab81147e9839702f8835b4a2ea751fdea434628d0d8649b261f61'
FREEZE = 'FREEZE_web-rc10-ops-r4.sha256'  # one list, one digest for all of revision 4: the application's freeze list and the package's
UNCHANGED = ('pp_hub_check.ps1', 'site_health_guarded.sh', 'site_health_guarded.diff')
NO_KEY = '\nSIGNER_PIN = None\n'
PLACEHOLDER = "\nSIGNER_PIN = None  # PLACEHOLDER: PBX's public key line is not posted yet; scripts/release/set_signer_pin.py sets this\n"
PINS_RECEIPT = ('verify_containment.py', 'verify_containment_hub_receipt.diff')  # both name the digest of hub_receipt.py
SIGNER_ROW = "**PLACEHOLDER: no key yet.** `SIGNER_PIN` is not set, so every production step is refused. `scripts/release/set_signer_pin.py` sets it and fills in this line"
KEEP = ('0057_GPT2_RC9_RUNTIME_CORRECTIONS_20261223.md',)  # the name of a record that exists; every other mention of rc9 moves on
FLAG = 'PP_FEATURE_DESIGN_F'


def sha(x):
    return hashlib.sha256(x if isinstance(x, bytes) else Path(x).read_bytes()).hexdigest()


def need(ok, why):
    if not ok:
        raise SystemExit(f'STOP: {why}')


def sums(folder, want=None):
    """Checks a folder against its own SHA256SUMS."""
    index = folder / 'SHA256SUMS'
    need(want is None or sha(index) == want, f'{index} is not the reviewed list')
    for line in index.read_text().splitlines():
        digest, name = line.split(None, 1)
        need(sha(folder / name.lstrip('*')) == digest, f'{folder.name}/{name} differs from the list')


def edit(text, where, changes):
    """changes: (old, new) or (old, new, how often old must occur)."""
    for old, new, *n in changes:
        got = text.count(old)
        need(got == (n[0] if n else 1), f'{where}: expected {n[0] if n else 1} times, found {got}: {old[:90]!r}')
        text = text.replace(old, new)
    return text


def rename(text):
    parts = re.split('(' + '|'.join(map(re.escape, KEEP)) + ')', text)
    return ''.join(p if p in KEEP else re.sub(r'\bR9\b', 'R10', p.replace('rc9', 'rc10').replace('RC9', 'RC10')) for p in parts)


def pins(build):
    """Everything about the release that the commands have to know, read from the bundles themselves."""
    for line in (build / 'FREEZE_web-rc10.sha256').read_text().splitlines():
        digest, name = line.split(None, 1)
        need(sha(build / name) == digest, f'{name} differs from the freeze list')
    facts = json.loads((build / 'FACTS.json').read_text())
    p = {'releases': {}, 'manifests': {}}
    for key, name in (('rc10', 'web-rc10'), ('r1', 'web-rc10-r1')):
        d = build / f'rel_{name}'
        need(sha(d / 'deploy_phase0.py') == RELEASE_TOOL, f'release tool of {name}')
        raw = (d / 'files/core/RELEASE.json').read_bytes()
        meta = json.loads(raw)
        start = hashlib.sha256(''.join(f'{f}\0{meta["files"][f]}\n' for f in sorted(meta['files'])).encode()).hexdigest()[:16]
        need(meta['release'] == name and facts['startup' if key == 'rc10' else 'startup_r1'] == f'{name} {start} ok', f'identity of {name}')
        p['releases'][name], p['manifests'][key], p[key + '_files'] = (sha(raw), start), sha(d / 'MANIFEST.json'), len(meta['files'])
    before = {f: v[0] for f, v in json.loads((build / 'rel_web-rc10/MANIFEST.json').read_text())['files'].items()}
    need(len(before) == p['rc10_files'] == p['r1_files'], 'the release and its recovery must cover the same number of files')
    p['count'], p['old'], p['absent'] = len(before), sum(v is not None for v in before.values()), sum(v is None for v in before.values())
    p['baseline'] = sha(json.dumps(dict(sorted(before.items())), sort_keys=True, separators=(',', ':')).encode())  # the contract's own rule for "production as served"
    return p


def contract(text, p, prof, check_sha):
    old = json.loads((R3 / 'inputs/profile_receipt.json').read_text())['source_hashes']
    return edit(text, 'runtime_contract.py', [
        ('and impossible disk-and-process combinations are refused, six real pins filled from recorded evidence.\n',
         'and impossible disk-and-process combinations are refused, six real pins filled from recorded evidence.\n'
         'Revision 3 (26 Dec 2026) re-pinned for web-rc9, the release that carries the new design as well: a twelfth flag, two\n'
         'profiles instead of four, new file pins and counts. The rules are unchanged; scripts/release/repin_ops.py lists every edit.\n'
         'Revision 4 (29 Dec 2026): new runbook, and with it its pin below.\n'),
        ('FLAGS = (\n', f'FLAGS = (\n    "{FLAG}",\n'),
        ('''STAGES = ("off", "articles", "media", "home")
_ENABLED = {
    "off": (),
    "articles": ("PP_FEATURE_ARTICLES_V2",),
    "media": ("PP_FEATURE_ARTICLES_V2", "PP_FEATURE_MEDIA_V2"),
    "home": ("PP_FEATURE_ARTICLES_V2", "PP_FEATURE_MEDIA_V2", "PP_FEATURE_HOME_LIBRARY"),
}
''', f'''STAGES = ("off", "design")
_ENABLED = {{
    "off": (),
    "design": ("{FLAG}",),
}}
'''),
        (f'''    "off": "{old['off']}",
    "articles": "{old['articles']}",
    "media": "{old['media']}",
    "home": "{old['home']}",
''', f'''    "off": "{sha(prof['off'])}",
    "design": "{sha(prof['design'])}",
'''),
        ('# --- Frozen release pins (transition_guard.py, decision.md) -----------------', '# --- Frozen release pins (files/core/RELEASE.json and MANIFEST.json of the two bundles) ---'),
        ('"fc182f40b12b07fe86cb5a08e9e36cba8a55e986d06eec5b96f57d30b598d44e", "1afec8cb044dab94"', '"%s", "%s"' % p['releases']['web-rc10']),
        ('"d367736b35ed60c9e36d26f116287b29920cf54e852b211bcf5757856dfcfed1", "f06ed0f96806e4ed"', '"%s", "%s"' % p['releases']['web-rc10-r1']),
        ('DEPENDENCY_COUNT = 65            # transition_guard.py (65 files); baseline: 38 originals + 27 absences',
         f"DEPENDENCY_COUNT = {p['count']}           # both RELEASE.json and the manifest; baseline: {p['old']} originals + {p['absent']} absences"),
        ('argv, Hub host, 21 targets, baseline inventory.', 'argv, Hub host, 21 targets.'),
        ('# Baseline tuples observed read-only on 127.0.0.1:5000 on 24 Dec 2026 (evidence/baseline_observation.json).',
         '# Baseline tuples observed read-only on 127.0.0.1:5000 on 24 Dec 2026 (evidence/baseline_observation.json).\n'
         "    # The inventory covers this release's own files: the originals in its manifest, same rule as GPT 2's pin a3a3d2aa for the release before this one."),
        ('a3a3d2aab7af4b9a87c1729d5113052dadee7d25fd24e1809fc77fb310a7c633', p['baseline']),
        ('"website_inputs/RUNBOOK_WEB_RC9.md": "6f4f74f9f675bf7c130b883019c30dc30ed2fd8da8c4f67c21436bb8c8877e38"', f'"website_inputs/RUNBOOK_WEB_RC9.md": "{sha(RUNBOOK)}"'),
        (f'''    "website_inputs/profiles/articles.conf": "{old['articles']}",
    "website_inputs/profiles/home.conf": "{old['home']}",
    "website_inputs/profiles/media.conf": "{old['media']}",
    "website_inputs/profiles/off.conf": "{old['off']}",
''', f'''    "website_inputs/profiles/design.conf": "{sha(prof['design'])}",
    "website_inputs/profiles/off.conf": "{sha(prof['off'])}",
'''),
        (f'"website_inputs/unit_source_check.py": "{CHECK_SHA}"', f'"website_inputs/unit_source_check.py": "{check_sha}"'),
        ('Exact 11-key allowlist', 'Exact 12-key allowlist'), ('all 11 keys reported', 'all 12 keys reported'),
        ('and the 65 files must be exactly one end', f"and the {p['count']} files must be exactly one end")])


def command(text, p, build, out, check_sha):
    return edit(text, 'web_transition.py', [
        ('No approval and no signer key exist today.', "Without PBX's key in hub_receipt.py (scripts/release/set_signer_pin.py) it refuses every step. Made from the reviewed WEB_OPS_R3_20261226 by scripts/release/repin_ops.py."),
        ('W = "/home/ultron/pp_phase0_20261217/web1"', f'W = "{build}"'),
        ('"rc9": W + "/rel_web-rc9", "r1": W + "/recovery9/rel_web-rc9-r1"', '"rc9": W + "/rel_web-rc9", "r1": W + "/rel_web-rc9-r1"'),
        ('"/home/ultron/pp_operations/GPT2_RC8_GATE_20261222_211139Z/profiles"', f'"{out}/profiles"'),
        (f'"{CHECK}"', f'"{out}/unit_source_check.py"'),
        ('894128f0cf4c53f2289ed156d7aaa8f247a0647158f45071926b977908a8820e', p['manifests']['rc10']),
        ('a58bca9f93c1c65ff98d07504d5a26836d46a8059a56f70509f7fca4855dcdb4', p['manifests']['r1']),
        (f'SOURCE_CHECK_PIN = "{CHECK_SHA}"', f'SOURCE_CHECK_PIN = "{check_sha}"'),
        ('only these 11 names', 'only these 12 names')])


def source_check(text, prof):
    return edit(text, 'unit_source_check.py', [
        (re.search(r"PROFILE=\{.*?\}", text, re.S)[0], f"PROFILE={{'off':'{sha(prof['off'])}',\n         'design':'{sha(prof['design'])}'}}"),
        ('expected off|articles|media|home and web-rc9|web-rc9-r1', 'expected off|design and web-rc9|web-rc9-r1')])


STAGES = [('"articles"', '"design"'), ('"media"', '"second"'), ('"home"', '"third"')]  # web-rc10 has one step; the two further ones exist in tests only


def stages(text, where, a=0, m=0, h=0, more=()):
    return edit(text, where, [(*s, n) for s, n in zip(STAGES, (a, m, h))] + list(more))


def fixtures(text):
    return stages(text, 'synthetic_fixtures.py', 7, 3, 0, [
        ('P = rc.SYNTHETIC_PINS\n', '''# web-rc9 has one real step, off -> design. The contract keeps its rules for longer chains, so two INVENTED stages keep them tested.
REAL_STAGES = rc.STAGES
for _name, _extra in (("second", ("PP_FEATURE_ARTICLES_V2",)), ("third", ("PP_FEATURE_ARTICLES_V2", "PP_FEATURE_MEDIA_V2"))):
    rc.PROFILES[_name] = {f: rc.PROFILES["design"][f] or f in _extra for f in rc.FLAGS}
    rc.PROFILE_SHA[_name] = hashlib.sha256(b"SYNTHETIC-PROFILE-" + _name.encode()).hexdigest()
rc.STAGES = REAL_STAGES + ("second", "third")

P = rc.SYNTHETIC_PINS
'''),
        ('(off -> articles)', '(off -> design)'), ('Interrupted off->articles', 'Interrupted off->design'), ('interrupted media->articles revert', 'interrupted second->design revert')])


def tests(name, text, p):
    if name == 'test_r2.py':
        return stages(text, name, 15, 8, 3, [
            ('("checked", 64)', f"(\"checked\", {p['count'] - 1})"), ('# process on articles, disk back on off', '# process on design, disk back on off'),
            ('# forward articles->media stopped', '# forward design->second stopped'),
            ('test_profiles_list_all_eleven_flags_explicitly', 'test_profiles_list_all_twelve_flags_explicitly'),
            ('        for p in rc.STAGES:\n            raw = ', '        for p in fx.REAL_STAGES:\n            raw = ')])
    if name == 'test_runtime_contract.py':
        return stages(text, name, 1, 3, 2, [
            ('''        held = [f for f in rc.FLAGS if f not in ("PP_FEATURE_ARTICLES_V2", "PP_FEATURE_MEDIA_V2",
                                                 "PP_FEATURE_HOME_LIBRARY")]
        for p in rc.STAGES:
''', f'''        held = [f for f in rc.FLAGS if f != "{FLAG}"]
        for p in fx.REAL_STAGES:
'''),
            ('test_44_single_flag_mutations', 'test_48_single_flag_mutations'), ('self.assertEqual(n, 44)', 'self.assertEqual(n, 48)'),
            ('test_stage_skip_off_to_home', 'test_stage_skip_off_to_third'), ('"f06ed0f96806e4ed"', '"%s"' % p['releases']['web-rc10-r1'][1]),
            ('byte-level recompute of all 14 pins\n        for p in rc.STAGES:', 'byte-level recompute of every pin\n        for p in fx.REAL_STAGES:')])
    if name == 'test_operational_r3.py':
        return stages(text, name, 6)
    if name == 'test_review_fixes.py':
        return stages(text, name, 2, 0, 1)
    return text


def signer(name, text, old, new):
    """The files that change because of the signer. old, new: digest of hub_receipt.py in revision 3 and here."""
    if name == 'hub_receipt.py':
        return edit(text, name, [(NO_KEY, PLACEHOLDER)])
    if name in PINS_RECEIPT:
        return edit(text, name, [(old, new)])
    if name == 'test_hub_gate.py':  # must work with the placeholder and with a key
        return edit(text, name, [('self.shipped.replace("\\nSIGNER_PIN = None\\n", "\\nSIGNER_PIN = %r\\n" % sha(a))', 're.sub(r"\\nSIGNER_PIN = .*\\n", "\\nSIGNER_PIN = %r\\n" % sha(a), self.shipped, count=1)')])
    return edit(text, name, [
        ('import copy, hashlib, json, subprocess, sys, tempfile, unittest\n', 'import copy, hashlib, json, os, subprocess, sys, tempfile, types, unittest\n'),
        ('''    def test_shipped_file_has_no_key(self):
        self.assertIn("\\nSIGNER_PIN = None\\n", (HERE / "hub_receipt.py").read_text())
''', '''    def test_shipped_pin_is_set_and_equal_in_both_copies(self):
        """0069, item 1: web_transition.py loads the copy in this package, the containment check the one in the guard folder.
        While the pin is the placeholder this test ends with the refusal itself: no signer key has been approved."""
        guard = Path(os.environ.get("PP_GUARD_DIR") or "/home/ultron/pp_infra_guard_20261217")
        f = self.d / "foreign.json"; f.write_text("{}"); digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        subprocess.run(["ssh-keygen", "-q", "-Y", "sign", "-f", str(self.d / "other"), "-n", "pp-web-release", str(f)], check=True, capture_output=True)
        seen = []
        for folder in (HERE, guard):
            shipped = types.ModuleType("shipped"); exec(compile((folder / "hub_receipt.py").read_bytes(), str(folder / "hub_receipt.py"), "exec"), shipped.__dict__)
            self.assertFalse(shipped.signature_ok(b"{}", str(f) + ".sig", folder / "pbx_allowed_signers", "pp-web-release"))       # signed with another key
            seen.append((shipped.SIGNER_PIN, digest(folder / "pbx_allowed_signers"), digest(folder / "hub_receipt.py"), digest(folder / "verify_containment.py")))
        self.assertEqual(seen[0], seen[1]); self.assertEqual(seen[0][0], seen[0][1])
''')])


def drills(name, text):
    if name == 'drill_transition.py':
        real = '"/home/ultron/pp_operations/GPT2_RC8_GATE_20261222_211139Z/profiles"'
        return edit(text, name, [
            ('W = Path("/home/ultron/pp_phase0_20261217/web1")', 'W = HERE.parent.parent / "build"'),
            ('W / "recovery9/rel_web-rc9-r1"', 'W / "rel_web-rc9-r1"', 2),
            (f'"profiles": {real}', '"profiles": str(HERE.parent / "profiles")'), (f'prof = Path({real})', 'prof = HERE.parent / "profiles"'),
            (f'"source_check": "{CHECK}"', '"source_check": str(HERE.parent / "unit_source_check.py")'), (f'h("{CHECK}")', 'h(HERE.parent / "unit_source_check.py")'),
            ('both frozen bundles, the frozen release tool, the four profiles,', 'both frozen bundles, the frozen release tool, the two profiles,'),
            ('''(("install_off", (R9, "off", R9)), ("forward", (R9, "articles", R9)), ("forward", (R9, "media", R9)),
                       ("forward", (R9, "home", R9)), ("back", (R9, "media", R9)), ("back", (R9, "articles", R9)), ("back", (R9, "off", R9)),
''', '''(("install_off", (R9, "off", R9)), ("forward", (R9, "design", R9)), ("back", (R9, "off", R9)), ("forward", (R9, "design", R9)),
                       ("back", (R9, "off", R9)),
'''),
            ('''            check(b, "run " + op, [rc, *b.state()], [30, *st, "clear", "free"], last[0])
        check(b, "back past all-off refused"''', '''            check(b, "run " + op, [rc, *b.state()], [30, *st, "clear", "free"], last[0])
            if st[1] == "design":
                check(b, "forward past the design refused", b.t("run", "forward")[0], 31)
                check(b, "recovery release refused while the design is on", [b.t("run", "enter_recovery")[0], *b.state()], [31, *st, "clear", "free"])
        check(b, "back past all-off refused"'''),
            ('''        path(b, "install_off", "forward")
        b.t("run", "forward", kill="dropin")
        check(b, "recovery itself interrupted"''', '''        path(b, "install_off")
        b.t("run", "forward", kill="dropin")
        check(b, "recovery itself interrupted"'''),
            ('check(b, "second recovery completes", [rc, *b.state()], [30, R9, "articles", R9, "clear", "free"], last[0])', 'check(b, "second recovery completes", [rc, *b.state()], [30, R9, "off", R9, "clear", "free"], last[0])'),
            ('still starts with all 11 flags off", [len(env), set(env.values()) == {"0"}], [11, True]', 'still starts with all 12 flags off", [len(env), set(env.values()) == {"0"}], [12, True]'),
            ('[31, "articles", "record"]', '[31, "design", "record"]', 2), ('[31, True, "articles", True]', '[31, True, "design", True]')])
    if name == 'drill_real_app.py':
        return edit(text, name, [
            ('''        shutil.copytree(d.W / "stage", self.tree)
''', '''        shutil.copytree(os.environ["PP_DRILL_TREE"], self.tree, symlinks=True)     # production's program files, as rehearse_rc10.py copies them
'''),
            ('import json, shutil, subprocess, sys, time', 'import json, os, shutil, subprocess, sys, time'),
            ('''("forward", (d.R9, "articles")), ("forward", (d.R9, "media")), ("forward", (d.R9, "home")),
                           ("back", (d.R9, "media")), ("back", (d.R9, "articles")), ("back", (d.R9, "off")),''',
             '''("forward", (d.R9, "design")), ("back", (d.R9, "off")),''')])
    return text


def seal(out):
    files = sorted(f for f in out.rglob('*') if f.is_file() and f.name != 'SHA256SUMS' and '__pycache__' not in f.parts)
    (out / 'SHA256SUMS').write_text(''.join(f'{sha(f)}  {f.relative_to(out)}\n' for f in files))
    return len(files)


def freeze(folder):
    """The list above build/ and ops/. Its digest names all of revision 4."""
    f = folder / FREEZE
    f.write_text(''.join(f'{sha(folder / n)}  {n}\n' for n in ('build/FREEZE_web-rc10.sha256', 'build/FACTS.json', 'ops/SHA256SUMS')))
    return f


def changes(out):
    """Writes both diffs. Returns the number of added and removed lines of each."""
    counts = {}
    for name, old, label, skip in (('CHANGES.diff', R3, 'revision3', '*.md'), ('CHANGES_SINCE_27DEC.diff', FIRST, 'package-of-27-dec', 'PACKAGE.md')):
        options = [f'--exclude={x}' for x in ('evidence', 'SHA256SUMS', 'CHANGES*.diff', '__pycache__', skip)]
        lines = subprocess.run(['diff', '-ruN', *options, str(old), str(out)], capture_output=True, text=True).stdout.splitlines()
        for n, l in enumerate(lines):  # file headers: no times, no options, no folders of this machine
            if l.startswith(('diff -', f'--- {old}/', f'+++ {out}/')):
                lines[n] = re.sub(r'\t.*', '', re.sub(r'^diff .*? (?=/)', 'diff ', l)).replace(f'{old}/', f'{label}/').replace(f'{out}/', 'revision4/')
        (out / name).write_text(''.join(l + '\n' for l in lines))
        counts[name] = [sum(l.startswith(c) and not l.startswith(c * 3) for l in lines) for c in '+-']
    return counts


def main():
    if sys.argv[1:2] == ['--seal']:
        out = Path(sys.argv[2]).resolve()
        n = seal(out)
        return print(f'{n} files sealed: {sha(out / "SHA256SUMS")}\n{FREEZE}: {sha(freeze(out.parent))}')
    build, out = (Path(a).resolve() for a in sys.argv[1:3])
    need(not out.exists() or not any(out.iterdir()), f'{out} is not empty')
    sums(R3, R3_SUMS)
    sums(FIRST, FIRST_SUMS)
    need(RUNBOOK.read_text().count(SIGNER_ROW) == 1, 'the runbook must carry the signer placeholder exactly once')
    need(sha(CHECK) == CHECK_SHA, 'unit_source_check.py is not the reviewed one')
    p = pins(build)

    def put(rel, data):
        f = out / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data if isinstance(data, bytes) else data.encode())

    off = (R3 / 'inputs/website_inputs/profiles/off.conf').read_text()
    prof = {'off': edit(off, 'off.conf', [('[Service]\n', f'[Service]\nEnvironment={FLAG}=0\n')]).encode()}
    prof['design'] = prof['off'].replace(f'{FLAG}=0'.encode(), f'{FLAG}=1'.encode())
    check = rename(source_check(CHECK.read_text(), prof))
    put('unit_source_check.py', check)
    for name, data in prof.items():
        put(f'profiles/{name}.conf', data)
        put(f'inputs/website_inputs/profiles/{name}.conf', data)
    for f in (R3 / 'inputs').rglob('*'):  # the records the contract was derived from stay as they are
        rel = f.relative_to(R3)
        if f.is_file() and 'profiles' not in rel.parts and f.name not in ('RUNBOOK_WEB_RC9.md', 'unit_source_check.py'):
            put(rel, f.read_bytes())
    put('inputs/website_inputs/unit_source_check.py', check)
    put('inputs/website_inputs/RUNBOOK_WEB_RC10.md', RUNBOOK.read_bytes())
    shipped = R3 / 'candidate/hub_receipt.py'
    marked = signer(shipped.name, shipped.read_text(), None, None)
    for f in sorted((R3 / 'candidate').iterdir()):
        if f.name in UNCHANGED:
            put(f'candidate/{f.name}', f.read_bytes())
        elif f.name in (shipped.name, *PINS_RECEIPT, 'test_hub_gate.py', 'test_hub_receipt.py'):
            put(f'candidate/{f.name}', signer(f.name, f.read_text(), sha(shipped), sha(marked.encode())))
        elif f.suffix == '.py':
            text = f.read_text()
            text = contract(text, p, prof, sha(check.encode())) if f.name == 'runtime_contract.py' else command(text, p, build, out, sha(check.encode())) if f.name == 'web_transition.py' \
                else fixtures(text) if f.name == 'synthetic_fixtures.py' else tests(f.name, text, p)
            put(f'candidate/{f.name}', rename(text))
    put('candidate/test_rc10.py', (HERE / 'ops/test_rc10.py').read_bytes())
    put('rb0_check.py', (HERE / 'ops/rb0_check.py').read_bytes())
    for f in sorted((R3 / 'drill').glob('*.py')):
        put(f'drill/{f.name}', rename(drills(f.name, f.read_text())))
    for folder in ('candidate', 'drill', 'inputs'):
        for f in (out / folder).rglob('*'):
            shutil.copymode(R3 / f.relative_to(out), f) if (R3 / f.relative_to(out)).exists() else None
    counts = changes(out)
    print(json.dumps({'out': str(out), 'files': p['count'], 'baseline_inventory': p['baseline'], 'releases': p['releases'], 'profiles': {k: sha(v) for k, v in prof.items()},
                      'unit_source_check': sha(check.encode()), 'runbook': sha(RUNBOOK), 'web_transition': sha(out / 'candidate/web_transition.py'),
                      'runtime_contract': sha(out / 'candidate/runtime_contract.py'), 'hub_receipt': sha(marked.encode()),
                      'verify_containment': sha(out / 'candidate/verify_containment.py'), 'lines_added_and_removed': counts}, indent=1))


if __name__ == '__main__':
    main()
