#!/usr/bin/env python3
"""Tries set_signer_pin.py from end to end, on copies, with a throwaway key that is deleted at the end.

  python3 test_set_signer_pin.py [RELEASE_FOLDER]      about 5 minutes: the tool runs the 32-check drill. Exit code 0: all passed

Copied: the release folder (build/ and ops/), the runbook, and the guard folder's files except its secret key file. The release
command itself is started in production mode, but in a sandbox without network and with a home folder of its own, where only these
copies exist. There it can neither find the live site nor open the live release lock. At the end the script proves that the guard
folder, the release folder and the live service are as before, and that no part of the throwaway key is left.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_ops
import repin_ops as ro
import set_signer_pin as tool

HOME, REAL, GUARD = Path('/home/ultron'), tool.PACKAGE.parent, Path('/home/ultron/pp_infra_guard_20261217')
REFUSAL = 'no signer key has been approved'
sha, results = ro.sha, []


def check(label, ok, seen=''):
    results.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f'\n       {seen}' if seen and not ok else ''), flush=True)


def tree(folder, skip=('voice.key',)):
    """Every file with its digest and mode. The secret key file is not opened."""
    return {str(f.relative_to(folder)): (sha(f), oct(f.stat().st_mode)) for f in sorted(folder.rglob('*')) if f.is_file() and f.name not in skip}


def live():
    r = subprocess.run(['/usr/bin/systemctl', '--user', 'show', 'ppweb26.service', '-p', 'MainPID,NRestarts,NeedDaemonReload'], capture_output=True, text=True,
                       env={**os.environ, 'XDG_RUNTIME_DIR': f'/run/user/{os.getuid()}'})
    return r.stdout, sorted(n for n in ('.pp_transition', '.pp_transition.lock', '.pp_release_state', 'pp_hub_receipts') if os.path.lexists(HOME / n))


class Trial:
    def __init__(self, d, release):
        self.d, self.release, self.guard, self.book = d, d / 'release', d / 'guard', d / 'runbook.md'
        self.home, self.inbox = d / 'home', d / 'receipts'
        for f in (self.home, self.inbox, d / 'key'):
            f.mkdir(mode=0o700)
        for part in ('build', 'ops'):
            shutil.copytree(release / part, self.release / part)
        self.ops = self.release / 'ops'
        self.guard.mkdir(mode=0o700)
        for f in ('pp_ingress.py', 'verify_containment.py', 'site_health_guarded.sh'):
            shutil.copy2(GUARD / f, self.guard / f)
        shutil.copyfile(self.ops / tool.BOOK, self.book)
        if not (self.ops / 'SHA256SUMS').exists():
            ro.seal(self.ops)
        ro.freeze(self.release)

    def new_key(self, name):
        subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'pp-release', '-f', str(self.d / 'key' / name)], check=True)
        kind, blob = (self.d / 'key' / (name + '.pub')).read_text().split()[:2]
        return f'PBX namespaces="pp-hub-receipt,pp-web-release" {kind} {blob}'

    def tool(self, line, *more, **env):
        r = subprocess.run([sys.executable, '-I', str(HERE / 'set_signer_pin.py'), '--line', line, '--package', str(self.ops), '--runbook', str(self.book), *map(str, more)],
                           capture_output=True, text=True, env={**os.environ, 'HOME': str(self.home), **env})
        return r.returncode, r.stdout + r.stderr

    def command(self, *a):
        """web_transition.py in production mode, in the sandbox, at its real paths."""
        binds = [('--ro-bind', self.release, REAL), ('--ro-bind', self.guard, GUARD), ('--ro-bind', self.inbox, HOME / 'pp_hub_receipts')]
        r = subprocess.run(['/usr/bin/bwrap', '--unshare-all', '--die-with-parent', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
                            '--ro-bind', '/etc', '/etc', '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp', '--tmpfs', str(HOME), *[str(x) for b in binds for x in b], '--clearenv', '--setenv', 'HOME', str(HOME),
                            '--setenv', 'PATH', '/usr/bin:/bin', '/usr/bin/python3', '-I', str(REAL / 'ops/candidate/web_transition.py'), *a], capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()

    def approval(self, name, key='pbx', namespace='pp-web-release'):
        """A draft made by the release command, signed the way pp_hub_check.ps1 does it."""
        code, text = self.command('draft', 'install_off')
        f = self.inbox / name
        f.write_text(text)
        (self.inbox / (name + '.sig')).unlink(missing_ok=True)
        subprocess.run(['ssh-keygen', '-q', '-Y', 'sign', '-f', str(self.d / 'key' / key), '-n', namespace, str(f)], check=True, capture_output=True)
        return f

    def run(self, name):
        ref = json.loads((self.inbox / name).read_text())['approval_ref']
        return self.command('run', 'install_off', '--approval-ref', ref, '--approval', str(HOME / 'pp_hub_receipts' / name))


def refused(t, label, words, line, *more, **env):
    """The tool must stop with these words and leave every copy as it was."""
    before = [tree(x) for x in (t.release, t.guard)], sha(t.book)
    code, text = t.tool(line, *more, **env)
    check(f'refused: {label}', code == 1 and words in text and before == ([tree(x) for x in (t.release, t.guard)], sha(t.book)), text[-300:])


def trial(d, release):
    t = Trial(d, release)
    line, other = t.new_key('pbx'), t.new_key('other')
    frozen = tree(t.release / 'build')

    print('\nWith the placeholder')
    got = check_ops.run(t.ops, t.guard)
    bad = [(e['file'], *e['not_passed'], *e['why']) for e in got if e['exit']]
    check('eight test files: all pass but one, which ends with the refusal of record 0069', len(got) == 8 and bad == [
        ('test_hub_receipt.py', 'test_shipped_pin_is_set_and_equal_in_both_copies', 'shipped.Hold: ' + REFUSAL)], str(bad))
    early = t.approval('early.json')
    code, text = t.run('early.json')
    check('the release command refuses a signed approval in the same words, exit 31', (code, text) == (31, f'STOP: production approval refused: {REFUSAL}'), text)
    b64 = line.split()[-1]
    for label, bad_line in (('curly quotes', line.replace('"', '\u201d')), ('one namespace missing', line.replace(',pp-web-release', '')), ('a further namespace', line.replace('pp-web-release', 'pp-web-release,git')),
                            ('another name than PBX', line.replace('PBX', 'pbx')), ('a cut key', line[:-3]), ('a damaged key', line.replace(b64[:12], 'BBBB' + b64[4:12])), ('two lines', line + '\n' + other),
                            ('another kind of key', line.replace('ssh-ed25519', 'ssh-rsa'))):
        refused(t, label, 'STOP: ', bad_line)
    refused(t, 'installing while the package has the placeholder', 'still has the placeholder', line, '--guard', t.guard, '--reviewed', early)

    print('\nSetting the key (tests and drill run inside the tool)')
    original = tree(t.ops)
    code, text = t.tool(line)
    print('  | ' + text.strip().replace('\n', '\n  | '))
    check('the tool finishes, exit 0', code == 0)
    if code:
        return
    now, data = tree(t.ops), (line + '\n').encode()
    signers = t.ops / 'candidate/pbx_allowed_signers'
    pin = hashlib.sha256(data).hexdigest()
    check('pbx_allowed_signers is exactly the line, mode 600', signers.read_bytes() == data and signers.stat().st_mode & 0o777 == 0o600)
    a, b = ((x / 'candidate/hub_receipt.py').read_text().splitlines() for x in (t.release / 'ops_before_signer', t.ops))
    check('hub_receipt.py: one line changed, the pin is the digest of that file', [(x, y) for x, y in zip(a, b) if x != y] == [(ro.PLACEHOLDER.strip('\n'), f'SIGNER_PIN = "{pin}"')] and len(a) == len(b))
    changed = sorted(n for n in original.keys() | now.keys() if original.get(n) != now.get(n) and not n.startswith('evidence/'))
    check('nothing else changed but what follows from the key', changed == sorted(['CHANGES.diff', 'CHANGES_SINCE_27DEC.diff', 'PACKAGE.md', 'SHA256SUMS', 'candidate/hub_receipt.py', 'candidate/pbx_allowed_signers',
          'candidate/runtime_contract.py', 'candidate/verify_containment.py', 'candidate/verify_containment_hub_receipt.diff', tool.BOOK]), str(changed))
    check('the application is untouched', tree(t.release / 'build') == frozen)
    tool.intact(t.ops)
    check('seal and list are renewed and fit', all(sha(t.release / n) == h for h, n in (l.split('  ') for l in (t.release / ro.FREEZE).read_text().splitlines())))
    check('the runbook outside the package has the same bytes', t.book.read_bytes() == (t.ops / tool.BOOK).read_bytes() and pin in t.book.read_text())
    old, new = ((x / tool.BOOK).read_text() for x in (t.release / 'ops_before_signer', t.ops))
    for name, before, after in tool.PREPARED:
        old = old.replace(before, after) if name == tool.BOOK else old
    left = [(x, y) for x, y in zip(old.split('\n'), new.split('\n')) if x != y]
    check('the runbook got the signer line and the prepared corrections, nothing else', old.count('\n') == new.count('\n') and len(left) == 1 and ro.SIGNER_ROW in left[0][0] and pin in left[0][1], str(left))
    check('every prepared correction is there once, the one of record 0080 in section 6', all((t.ops / n).read_text().count(x) == 1 for n, _, x in tool.PREPARED)
          and tool.PREPARED[0][2] in new.split('\n## 6. ')[1].split('\n## 7. ')[0])
    logs = [f.read_text() for f in sorted((t.ops / 'evidence/tests').glob('*.log'))]
    ran = sum(int(re.search(r'Ran (\d+)', x)[1]) for x in logs)
    check(f'all {ran} tests of the eight files pass with the key', len(logs) == 8 and all(x.endswith('exit 0\n') and '\nOK\n' in x for x in logs))
    s = json.loads((t.ops / 'evidence/drill_real_app/drill.json').read_text())['summary']
    check('the drill with the real app made its 32 checks on these bytes', (s['pass'], s['fail'], s['files']['candidate/hub_receipt.py']) == (32, 0, sha(t.ops / 'candidate/hub_receipt.py')))
    refused(t, 'another key afterwards', 'carries another key', other)
    code, text = t.tool(line)
    check('the same key again changes nothing', code == 0 and 'Nothing changed' in text and tree(t.ops) == now, text)

    print('\nInstalling into the copy of the guard folder')
    record, wrong = d / 'record.md', d / 'wrong.md'
    record.write_text(f'Accepted: {sha(t.release / ro.FREEZE)}\n')
    wrong.write_text('Accepted: something else\n')
    more = ('--guard', t.guard, '--reviewed')
    refused(t, 'no record', '--reviewed must name', line, *more[:2])
    refused(t, 'a record without the digest', 'names neither', line, *more, wrong)
    for name in tool.OPEN_STEP[:2]:
        f = d / 'busy' / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('{}')
        refused(t, f'an open step ({name})', 'a release step is open', line, *more, record, HOME=str(d / 'busy'))
        f.unlink()
    held = d / 'busy/.pp_transition.lock'
    with open(held, 'w') as fh:
        tool.fcntl.flock(fh, tool.fcntl.LOCK_EX)
        refused(t, 'a running step', 'a release step is running', line, *more, record, HOME=str(d / 'busy'))
    monitor = t.guard / 'site_health_guarded.sh'
    keep = monitor.read_bytes()
    monitor.write_bytes(keep + b'# changed by somebody\n')
    refused(t, 'a guard file that somebody changed', 'not the files this revision was made for', line, *more, record)
    monitor.write_bytes(keep)
    code, text = t.tool(line, *more, record)
    print('  | ' + text.strip().replace('\n', '\n  | '))
    check('the tool finishes, exit 0', code == 0)
    check('all four files: the same bytes in both folders, mode 600', all((t.guard / n).read_bytes() == (t.ops / 'candidate' / n).read_bytes() and (t.guard / n).stat().st_mode & 0o777 == 0o600 for n in tool.GUARD_FILES))
    check('the replaced files are kept', {f.name: sha(f) for f in (t.release / 'guard_before').iterdir()} == {k: v for k, v in tool.GUARD_FILES.items() if v})

    print('\nThe release command and both receipt checks with the key')
    code, text = t.run('early.json')
    check('an approval signed for the package before the key is refused', (code, text) == (31, 'STOP: approval pins differ from the files on disk'), text)
    good = t.approval('install.json')
    code, text = t.run('install.json')
    check('a new approval signed with the key is accepted; the sandbox has no service manager, so the next check stops', (code, text) == (31, 'STOP: systemctl show failed'), text)
    t.approval('foreign.json', key='other')
    check('signed with another key: refused', t.run('foreign.json') == (31, 'STOP: approval signature'))
    t.approval('space.json', namespace='pp-hub-receipt')
    check('signed for the other purpose: refused', t.run('space.json') == (31, 'STOP: approval signature'))
    good.write_text(good.read_text().replace('install_off:', 'install_0ff:', 1))
    check('one character changed after signing: refused', t.run('install.json') == (31, 'STOP: approval signature'))
    for folder in (t.ops / 'candidate', t.guard):
        hub = ro_load(folder / 'hub_receipt.py')
        f, seen = t.inbox / 'x.json', []
        for name, space, body in (('pbx', 'pp-hub-receipt', b'{}'), ('other', 'pp-hub-receipt', b'{}'), ('pbx', 'pp-web-release', b'{}'), ('pbx', 'pp-hub-receipt', b'{ }')):
            f.write_bytes(b'{}')
            Path(f'{f}.sig').unlink(missing_ok=True)
            subprocess.run(['ssh-keygen', '-q', '-Y', 'sign', '-f', str(d / 'key' / name), '-n', space, str(f)], check=True, capture_output=True)
            seen.append(hub.signature_ok(body, f'{f}.sig', folder / 'pbx_allowed_signers'))
        check(f'Hub receipts, copy in {"the package" if folder != t.guard else "the guard folder"}: right key accepted; other key, other purpose, other bytes refused', seen == [True, False, False, False], str(seen))


def ro_load(f):
    import types
    m = types.ModuleType('hub_receipt')
    exec(compile(f.read_bytes(), str(f), 'exec'), m.__dict__)
    return m


def main():
    release = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else REAL
    before = tree(GUARD), {n: tree(release / n) for n in ('build', 'ops')}, live(), sha(ro.RUNBOOK)
    d = Path(tempfile.mkdtemp(prefix='pp_signer_trial_'))
    secrets = []
    try:
        trial(d, release)
        secrets = [(d / 'key' / n).read_bytes() for n in ('pbx', 'other')]
        core = [b''.join(s.split(b'\n')[1:-2])[80:160] for s in secrets]  # from the middle of each private key
        leaks = [str(f) for f in d.rglob('*') if f.is_file() and f.parent.name != 'key' and any(c in f.read_bytes().replace(b'\n', b'') for c in core)]
        check('the private keys were never copied out of their folder', not leaks and all(len(c) == 80 for c in core), str(leaks))
    finally:
        for f in (d / 'key').glob('*'):
            f.write_bytes(os.urandom(f.stat().st_size))
        shutil.rmtree(d)
    print('\nAfterwards')
    check('the throwaway keys and all copies are deleted', not d.exists())
    after = tree(GUARD), {n: tree(release / n) for n in ('build', 'ops')}, live(), sha(ro.RUNBOOK)
    for n, label in enumerate(('the installed guard folder', 'the release folder', 'the live service, and no release state or lock in the home folder', 'the runbook in the repository')):
        check(f'unchanged: {label}', before[n] == after[n])
    print(f'\n{sum(results)} of {len(results)} checks passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
