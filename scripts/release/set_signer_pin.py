#!/usr/bin/env python3
"""Puts PBX's public signing key into the release commands, and after the review into the guard folder.

  1. set_signer_pin.py --line 'PBX namespaces="pp-hub-receipt,pp-web-release" ssh-ed25519 AAAA...'                        gate 4
  2. set_signer_pin.py --line '(the same)' --guard /home/ultron/pp_infra_guard_20261217 --reviewed RECORD     RB-0b, gate 6

1 works on a copy of ops/. It writes candidate/pbx_allowed_signers (the line, mode 600), sets SIGNER_PIN in hub_receipt.py to the
sha256 of that file, and renews what follows from it: the pin in verify_containment.py and in its diff, the signer line of the
runbook and of PACKAGE.md, the runbook's pin in runtime_contract.py, both change lists. In the same step it puts in the prepared
corrections of text (PREPARED below), so that the package is sealed only once. On the result it runs the eight test files and the
32-check drill, about 4 minutes. Only if everything passes does the copy take the place of ops/, with a new seal and a new list
above it. The earlier folder stays as ops_before_signer/. The runbook in the repository gets the same text; commit it.
Nothing that is installed is touched.

2 leaves the package as it is and puts the four files that pin each other into the guard folder, the same bytes as in the package.
RECORD is the file of the coordination record that accepted the new digests; the digest of the list or of the seal must be in it.
It stops if the package has no key or another one, if a release step is open, or if a guard file is not the one this revision was
made for. The replaced files stay in guard_before/. If the signer tests then fail, the old files are put back.

The line is public. The private key never comes near this server. For a trial on copies: --package, --runbook (see test_set_signer_pin.py).
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_ops
import repin_ops as ro
from repin_ops import need, sha

PACKAGE = Path('/home/ultron/pp_f500_rc10_r4_20261229/ops')
BOOK = 'inputs/website_inputs/RUNBOOK_WEB_RC10.md'
LINE = re.compile(r'PBX namespaces="pp-hub-receipt,pp-web-release" (ssh-ed25519 [A-Za-z0-9+/]{68})')
# In this order: each file is there before the one that pins it. The digests are those of the files installed since 17 Dec.
GUARD_FILES = {'pbx_allowed_signers': None, 'hub_receipt.py': None,
               'site_health_guarded.sh': '9c31742eb325c625e1159486277198b0614be1ca5d26d4c3701d58350d7da27e',
               'verify_containment.py': '9a93181b0060705a8f251b5c0eca711986bf873c2eb9b2ebac7b3d0913ea0160'}
# Corrections of text that wait for the key, so that the package is sealed only once: (file, old text, new text). The first is section 6 of the
# runbook, from record 0080. The other two keep the description of this script true.
PREPARED = (
    (BOOK, 'So during the release somebody has to follow the log. A test message was accepted by Telegram on 29 Dec at 18:15 ET; PBX had not yet confirmed that it arrived.',
     'The test message of 29 Dec, 18:15 ET, arrived: PBX confirmed it at 20:54 ET (2026-12-30T01:54:08Z, record 0080). But an alert is easy to miss in that chat, because the '
     'same scan also sends LOW DISK on nearly every run while less than 200 GB are free. **So during the release the operator follows the log live and does not rely on Telegram.**'),
    (BOOK, 'This changes only the package, and the signer line of this page (commit that).',
     'This changes only the package, and two places of this page: the signer line, and the correction of section 6 from record 0080 (commit that).'),
    ('PACKAGE.md', 'the runbook (its signer line)', 'the runbook (its signer line, and the correction of section 6 from record 0080)'))
OPEN_STEP = ('.pp_transition/record.json', '.pp_transition/HOLD.json', '.pp_release_state/journal.json', '.pp_release_state/.journal.tmp')


def key(line):
    """The bytes of the key file and the fingerprint of the key, as `ssh-keygen -lf pbx_release_key.pub` shows it on PBX's PC."""
    m = LINE.fullmatch(line.strip())
    need(m, 'this is not the line that pp_hub_check.ps1 -Setup prints. It must be exactly PBX namespaces="pp-hub-receipt,pp-web-release" '
            'ssh-ed25519 and 68 characters. Look for curly quotes, a line break or a missing end')
    r = subprocess.run(['/usr/bin/ssh-keygen', '-lf', '-'], input=m[1] + '\n', capture_output=True, text=True)
    mark = re.match(r'256 (SHA256:\S+) .*\(ED25519\)$', r.stdout.strip())
    need(r.returncode == 0 and mark, 'ssh-keygen does not accept this key')
    return (m[0] + '\n').encode(), mark[1]


def current(package):
    """The key digest that hub_receipt.py carries, None for the placeholder."""
    found = re.findall(r'\nSIGNER_PIN = (.*)\n', (package / 'candidate/hub_receipt.py').read_text())
    need(len(found) == 1 and re.fullmatch(r'None  # PLACEHOLDER: .*|"[0-9a-f]{64}"', found[0]), 'hub_receipt.py has no readable SIGNER_PIN line')
    return None if found[0].startswith('None') else found[0].strip('"')


def intact(package):
    ro.sums(package)
    listed = {l.split(None, 1)[1] for l in (package / 'SHA256SUMS').read_text().splitlines()}
    extra = {str(f.relative_to(package)) for f in package.rglob('*') if f.is_file()} - listed - {'SHA256SUMS'}
    need(not extra, f'files that the seal does not know: {sorted(extra)}')


def digests(package, mark):
    c = package / 'candidate'
    print(f'\nKey fingerprint            {mark}\n  PBX compares it with: ssh-keygen -lf pbx_release_key.pub')
    for name, f in (('pbx_allowed_signers', c / 'pbx_allowed_signers'), ('hub_receipt.py', c / 'hub_receipt.py'), ('verify_containment.py', c / 'verify_containment.py'),
                    ('  its diff', c / 'verify_containment_hub_receipt.diff'), ('runtime_contract.py', c / 'runtime_contract.py'), ('runbook', package / BOOK),
                    ('ops/SHA256SUMS', package / 'SHA256SUMS'), (ro.FREEZE, package.parent / ro.FREEZE)):
        print(f'{name:26} {sha(f)}' + ('   = SIGNER_PIN' if name == 'pbx_allowed_signers' else ''))
    print('unchanged: ' + ', '.join(f'{n} {sha(c / n)[:12]}' for n in ('web_transition.py', 'site_health_guarded.sh', 'pp_hub_check.ps1')))


def set_key(package, data, mark, runbook):
    release, pin = package.parent, sha(data)
    earlier = release / 'ops_before_signer'
    need(not earlier.exists(), f'{earlier} exists already')
    need(runbook.read_bytes() == (package / BOOK).read_bytes(), f'{runbook} is not the runbook of this package')
    work = Path(tempfile.mkdtemp(prefix='.signer_', dir=release))
    new, staged = work / 'ops', work / 'guard'
    shutil.copytree(package, new)
    staged.mkdir()

    def change(name, old, text):
        f = new / name
        f.write_text(ro.edit(f.read_text(), name, [(old, text)]))
    hub, book = sha(new / 'candidate/hub_receipt.py'), sha(new / BOOK)
    for correction in PREPARED:
        change(*correction)
    put(new / 'candidate/pbx_allowed_signers', data)
    change('candidate/hub_receipt.py', ro.PLACEHOLDER, f'\nSIGNER_PIN = "{pin}"\n')
    for f in ro.PINS_RECEIPT:
        change(f'candidate/{f}', hub, sha(new / 'candidate/hub_receipt.py'))
    row = f'`SIGNER_PIN` is `{pin}`, the sha256 of `pbx_allowed_signers`. Key fingerprint `{mark}`: `ssh-keygen -lf pbx_release_key.pub` on the signing PC must show the same'
    for f in (BOOK, 'PACKAGE.md'):
        change(f, ro.SIGNER_ROW, row)
    change('candidate/runtime_contract.py', book, sha(new / BOOK))
    ro.changes(new)
    for f in GUARD_FILES:
        shutil.copy2(new / 'candidate' / f, staged / f)

    print('Key set in a copy. Running the eight test files and the 32-check drill (about 4 minutes) ...', flush=True)
    with ThreadPoolExecutor(2) as pool:
        drill = pool.submit(subprocess.run, [sys.executable, '-B', str(HERE / 'drill_ops.py'), str(new), str(work / 'drill'), '--build', str(release / 'build'), '--only', 'real'],
                            capture_output=True, text=True)
        tests = check_ops.run(new, staged, new / 'evidence/tests')
        good, r = check_ops.show(tests), drill.result()
    print(r.stdout + r.stderr[-2000:], flush=True)
    need(good and len(tests) == 8 and r.returncode == 0, f'not everything passed. The package is unchanged; the copy is in {work}')
    result = json.loads((work / 'drill/real/drill.json').read_text())['summary']
    need((result['pass'], result['fail']) == (32, 0), 'the drill did not make its 32 checks')
    (new / 'evidence/drill_real_app').mkdir(parents=True, exist_ok=True)
    for f in ('drill.json', 'drill.log'):
        shutil.copyfile(work / 'drill/real' / f, new / 'evidence/drill_real_app' / f)
    now = datetime.now(timezone.utc).isoformat(timespec='seconds')
    with open(new / 'PACKAGE.md', 'a') as f:
        f.write(f'\n## Signer set, {now}\n\nBy `scripts/release/set_signer_pin.py`. Key fingerprint `{mark}`. With this key: {sum(t["ran"] for t in tests)} of {sum(t["ran"] for t in tests)} offline tests in '
                f'{len(tests)} files, and {result["pass"]} of {result["pass"]} checks of the drill with the real app. Logs in `evidence/tests/` and `evidence/drill_real_app/`, which replace the '
                'ones made with the placeholder. The tests compared this package with a staged copy of the guard folder. In the same step section 6 of the runbook got the correction '
                'of record 0080.\n')
    ro.seal(new)
    package.rename(earlier)
    new.rename(package)
    ro.freeze(release)
    runbook.write_bytes((package / BOOK).read_bytes())
    shutil.rmtree(work)
    print(f'The package now carries the key. The earlier one is in {earlier}.\nThe runbook in the repository has the new signer line and the correction of section 6: {runbook}. Commit it.')


def put(f, data):
    """Complete or not at all, readable for this account only."""
    tmp = f.with_name(f'.{f.name}.new')
    try:
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'wb') as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, f)
    finally:
        tmp.unlink(missing_ok=True)


def install(package, data, guard, record):
    release, home = package.parent, Path.home()
    seal, whole = sha(package / 'SHA256SUMS'), sha(release / ro.FREEZE)
    need(record and record.is_file(), '--reviewed must name the file of the record that accepted the new digests')
    need(seal in record.read_text() or whole in record.read_text(), f'{record.name} names neither {ro.FREEZE} ({whole}) nor ops/SHA256SUMS ({seal})')
    need(f'{seal}  ops/SHA256SUMS' in (release / ro.FREEZE).read_text(), f'{ro.FREEZE} belongs to another package')
    left = [n for n in OPEN_STEP if os.path.lexists(home / n)]
    need(not left, f'a release step is open: {", ".join(left)}')
    lock = home / '.pp_transition.lock'
    held = open(lock) if lock.exists() else None  # kept open, and with it shared, until the end: no step can start meanwhile
    if held:
        try:
            fcntl.flock(held, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            need(False, 'a release step is running')
    new = {n: (package / 'candidate' / n).read_bytes() for n in GUARD_FILES}
    old = {n: (guard / n).read_bytes() if os.path.lexists(guard / n) else None for n in GUARD_FILES}
    foreign = [n for n in GUARD_FILES if old[n] != new[n] and (old[n] and sha(old[n])) != GUARD_FILES[n]]
    need(not foreign, f'not the files this revision was made for: {", ".join(foreign)}. Somebody changed them; find out who before replacing them')
    kept = release / 'guard_before'
    kept.mkdir(mode=0o700, exist_ok=True)
    for n in GUARD_FILES:
        if old[n] not in (None, new[n]):
            need(not (kept / n).exists() or (kept / n).read_bytes() == old[n], f'{kept / n} holds another version')
            if not (kept / n).exists():
                put(kept / n, old[n])
    try:
        for n in GUARD_FILES:
            put(guard / n, new[n])
        need(all((guard / n).read_bytes() == new[n] for n in GUARD_FILES), 'the two copies are not equal')
        need(check_ops.show(check_ops.run(package, guard, only=('test_hub_receipt.py', 'test_hub_gate.py'))), 'the signer tests failed with the installed files')
    except BaseException:
        for n in GUARD_FILES:
            put(guard / n, old[n]) if old[n] is not None else (guard / n).unlink(missing_ok=True)
        print('The old guard files are back.', flush=True)
        raise
    note = {'installed_utc': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'guard': str(guard), 'record': record.name, 'record_sha256': sha(record),
            'files': {n: {'before': old[n] and sha(old[n]), 'now': sha(new[n])} for n in GUARD_FILES}}
    (release / 'evidence').mkdir(exist_ok=True)
    (release / 'evidence/guard_installed.json').write_text(json.dumps(note, indent=1) + '\n')
    print(f'Installed in {guard}. The replaced files are in {kept}.')
    for n in GUARD_FILES:
        print(f'  {n:24} guard folder and package: {sha(guard / n)} = {sha(package / "candidate" / n)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--line', required=True, help="PBX's line, in single quotes")
    ap.add_argument('--package', type=Path, default=PACKAGE)
    ap.add_argument('--runbook', type=Path, default=ro.RUNBOOK)
    ap.add_argument('--guard', type=Path, help='only after the review')
    ap.add_argument('--reviewed', type=Path, metavar='RECORD')
    a = ap.parse_args()
    data, mark = key(a.line)
    package = a.package.resolve()
    intact(package)
    now = current(package)
    need(now in (None, sha(data)), f'the package carries another key: {now}')
    if a.guard:
        need(now, 'the package still has the placeholder. Set the key first, without --guard, and have the new digests reviewed')
        install(package, data, a.guard.resolve(), a.reviewed)
    elif now:
        print('The package already carries this key. Nothing changed.')
    else:
        set_key(package, data, mark, a.runbook.resolve())
    digests(package, mark)
    if not a.guard:
        print('\nNothing is installed yet. Next: the review of these digests, then the same command with --guard and --reviewed.')


if __name__ == '__main__':
    main()
