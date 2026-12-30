#!/usr/bin/env python3
"""Builds the web-rc10 release (web-rc9 plus the design) from one commit of this branch, as three bundles for web-rc9's
unchanged release tool:

  rel_web-rc10           production as it is served today -> web-rc10. The install, in one step.
  rel_web-rc10-over-rc9  exact web-rc9 -> web-rc10, in case web-rc9 goes first. Its "rollback --full" gives exact web-rc9
                         back, also after an install with the first bundle. It reopens nothing.
  rel_web-rc10-r1        web-rc10 -> web-rc10-r1: six old pages in the form web-rc9-r1 gives them. Same purpose, same six files.

Every file comes from the commit, not from the working copy. The one private file (Library Pulse sample, not in this public
repository) comes from web-rc9's bundle by digest. Production and web-rc9's folders are only read. Everything is written below
OUT, which must not exist yet.

Usage: build_rc10.py OUT [--commit HEAD] [--created UTC]     --created with the time in an earlier FACTS.json repeats that build byte for byte
"""
import argparse
import datetime
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PROD = Path('/home/ultron/protocol_pulse').resolve()
WEB1 = Path('/home/ultron/pp_phase0_20261217/web1')
RC9, RC9_R1 = WEB1 / 'rel_web-rc9', WEB1 / 'recovery9/rel_web-rc9-r1'
PINS = {RC9 / 'MANIFEST.json': '894128f0cf4c53f2289ed156d7aaa8f247a0647158f45071926b977908a8820e',
        RC9_R1 / 'MANIFEST.json': 'a58bca9f93c1c65ff98d07504d5a26836d46a8059a56f70509f7fca4855dcdb4',
        RC9 / 'deploy_phase0.py': 'ccca19a1bea1170f8f11790efd5b475d84f7522398588307f7597c1f3113e63e'}
LIVE_TREE = '238c84ab3'  # this branch's commit of the tree that production serves
SHIPPED = ('core/', 'templates/', 'static/', 'data/', 'services/', 'config/')  # what the site reads; docs, tests and scripts stay here
UNPACK = ('core/design_f/', 'core/blueprints/', 'templates/f/', 'static/css/', 'static/js/', 'static/fonts/', 'static/vendor/', 'static/brand/', 'static/images/books/')
NAME = 'web-rc10'
# The tool's "rollback --presentation" would leave a mixture that nobody tested (and with an empty list it would roll back
# everything, past its own interlock). No file has this name, so the command stops before it changes anything.
NOT_OFFERED = {'presentation': ['not offered for this release: turn PP_FEATURE_DESIGN_F off and restart instead']}

sys.path.insert(0, str(REPO / 'tests/release'))
sys.dont_write_bytecode = True
import make_box  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git(*args, binary=False):
    out = subprocess.run(['git', '-C', str(REPO), *args], check=True, capture_output=True).stdout
    return out if binary else out.decode()


def startup(files):
    """What /health reports after a start from exactly these files (the algorithm of core/app.py)."""
    h = hashlib.sha256()
    for rel in sorted(files):
        h.update(f'{rel}\0{files[rel]}\n'.encode())
    return h.hexdigest()[:16]


def put(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def bundle(out, tree, before, paths, facts):
    """One bundle: files/ from tree, original/ from before(path) (a file, or None when the path is new)."""
    files = {}
    for rel in sorted(paths):
        old, new = before(rel), tree / rel
        if old and sha(old) == sha(new):  # already there, for example the book registry
            continue
        put(new, out / 'files' / rel)
        if old:
            put(old, out / 'original' / rel)
        files[rel] = [sha(old) if old else None, sha(new)]
    shutil.copyfile(RC9 / 'deploy_phase0.py', out / 'deploy_phase0.py')
    (out / 'MANIFEST.json').write_text(json.dumps({**facts, 'files': files, 'groups': NOT_OFFERED}, indent=1) + '\n')
    return files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('--commit', default='HEAD')
    ap.add_argument('--created', help='creation time to write into the bundles; default: now')
    a = ap.parse_args()
    for p, want in PINS.items():
        assert sha(p) == want, f'not the reviewed file: {p}'
    commit, out = git('rev-parse', a.commit).strip(), a.out.resolve()
    out.mkdir(parents=True, mode=0o700)

    # What is released: every file of the site that this branch changed against the live tree. The tests run on a tree whose
    # list is made another way (make_box.release_json): both lists must be the same.
    diff = [line.split('\t') for line in git('diff', '--name-status', '--no-renames', LIVE_TREE, commit, '--', *SHIPPED).splitlines()]
    assert not [d for d in diff if d[0] not in 'AM'], 'a release cannot remove files'
    rc9 = json.loads((RC9 / 'MANIFEST.json').read_text())
    rc9_list = json.loads((RC9 / 'files/core/RELEASE.json').read_text())['files']
    want = ({d[1] for d in diff} | set(rc9_list)) - {'core/RELEASE.json'}
    tree, there = out / 'tree', set(git('ls-tree', '-r', '--name-only', commit).splitlines())
    unpack = [f for f in there if f in want or f.startswith(UNPACK)]
    with tarfile.open(fileobj=io.BytesIO(git('archive', '--format=tar', commit, *sorted(unpack), binary=True))) as t:
        t.extractall(tree)
    for rel, pinned in make_box.PRIVATE.items():
        put(RC9 / 'files' / rel, tree / rel)
        assert sha(tree / rel) == pinned
    release = make_box.release_json(tree, NAME)
    assert set(release['files']) == want, f"the tested list and the changed files differ: {sorted(set(release['files']) ^ want)}"
    (tree / 'core/RELEASE.json').write_text(json.dumps(release, indent=1) + '\n')
    paths, digest = want | {'core/RELEASE.json'}, startup(release['files'])

    # The live tree must still be the one web-rc9 was built against.
    drift = [f for f, (old, _) in rc9['files'].items() if sha(PROD / f) != old]
    assert not drift, f'production has changed under web-rc9: {drift}'
    links = [f for f in paths if (PROD / f).is_symlink() or (PROD / f).parent.resolve() != (PROD / f).parent]
    assert not links, f'the tool refuses links in production: {links}'
    now = a.created or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
    base = {'release': NAME, 'created_utc': now, 'commit': commit, 'expected_startup': {'release': NAME, 'digest': digest, 'integrity': 'ok'}}
    rc9_start = {'release': 'web-rc9', 'digest': startup(rc9_list), 'integrity': 'ok'}

    one = bundle(out / 'rel_web-rc10', tree, lambda f: PROD / f if (PROD / f).is_file() else None, paths,
                 {**base, 'original_is': 'production as served at build time', 'reopen_paths': rc9['reopen_paths'], 'legacy_bearer_paths': rc9['legacy_bearer_paths'],
                  'full_rollback_reopens': rc9['full_rollback_reopens'],
                  'notes': ['web-rc9 plus the design; everything new is off unless PP_FEATURE_DESIGN_F=1',
                            'never "rollback --full" of this bundle: it would bring the code before web-rc9 back',
                            'the way back is rel_web-rc10-over-rc9: its "rollback --full" gives exact web-rc9']})

    def in_rc9(f):
        p = RC9 / 'files' / f
        return p if p.is_file() else PROD / f if (PROD / f).is_file() else None
    two = bundle(out / 'rel_web-rc10-over-rc9', tree, in_rc9, paths,
                 {**base, 'from_release': 'web-rc9', 'return_startup': rc9_start, 'reopen_paths': [], 'legacy_bearer_paths': [], 'full_rollback_reopens': [],
                  'notes': ['original = exact web-rc9 bytes; "rollback --full" of this bundle restores exact web-rc9 and reopens nothing',
                            'turn PP_FEATURE_DESIGN_F off and restart before that rollback']})
    for f, (_, new) in one.items():
        assert f not in two or two[f][1] == new
    assert all(f in one or sha(PROD / f) == sha(tree / f) for f in two), 'the two bundles do not end in the same tree'

    r1 = json.loads((RC9_R1 / 'MANIFEST.json').read_text())
    pages = sorted(f for f in r1['files'] if f != 'core/RELEASE.json')
    assert all(sha(tree / f) == r1['files'][f][0] for f in pages), "web-rc10 changed one of the six pages: r1's form no longer fits"
    old_tree, r1_tree = tree, out / 'tree_r1'
    for f in pages:
        put(RC9_R1 / 'files' / f, r1_tree / f)
        assert sha(r1_tree / f) == r1['files'][f][1]
    r1_files = {f: sha(r1_tree / f) if f in pages else h for f, h in release['files'].items()}
    (r1_tree / 'core').mkdir()
    (r1_tree / 'core/RELEASE.json').write_text(json.dumps({'release': NAME + '-r1', 'files': r1_files}, indent=1) + '\n')
    three = bundle(out / 'rel_web-rc10-r1', r1_tree, lambda f: old_tree / f, [*pages, 'core/RELEASE.json'],
                   {'release': NAME + '-r1', 'from_release': NAME, 'created_utc': now, 'commit': commit,
                    'expected_startup': {'release': NAME + '-r1', 'digest': startup(r1_files), 'integrity': 'ok'}, 'return_startup': base['expected_startup'],
                    'reopen_paths': [], 'legacy_bearer_paths': [], 'full_rollback_reopens': [], 'sources': r1['sources'],
                    'notes': ['recovery for web-rc10 with every PP_FEATURE_* switch off; the same six pages in the same form as web-rc9-r1',
                              '"rollback --full" of this bundle restores exact web-rc10; it reopens nothing']})

    changed = sorted(f for f in rc9_list if sha(tree / f) != rc9_list[f])
    for d in (tree, r1_tree):  # everything that counts is in the bundles now
        shutil.rmtree(d)
    freeze = '\n'.join(f'{sha(p)}  {p.relative_to(out)}' for p in sorted(out.glob('rel_*/**/*')) if p.is_file()) + '\n'
    (out / f'FREEZE_{NAME}.sha256').write_text(freeze)
    facts = {'release': NAME, 'commit': commit, 'created_utc': now, 'startup': f'{NAME} {digest} ok', 'startup_r1': f"{NAME}-r1 {startup(r1_files)} ok",
             'startup_rc9': f"web-rc9 {rc9_start['digest']} ok", 'listed_files': len(release['files']),
             'bundles': {n: {'files': len(m), 'new': sum(1 for v in m.values() if v[0] is None), 'manifest_sha256': sha(out / n / 'MANIFEST.json')}
                         for n, m in (('rel_web-rc10', one), ('rel_web-rc10-over-rc9', two), ('rel_web-rc10-r1', three))},
             'freeze_sha256': hashlib.sha256(freeze.encode()).hexdigest(), 'release_tool_sha256': PINS[RC9 / 'deploy_phase0.py'],
             'rc9_files_changed_by_the_design': changed}
    (out / 'FACTS.json').write_text(json.dumps(facts, indent=1) + '\n')
    print(json.dumps(facts, indent=1))


if __name__ == '__main__':
    main()
