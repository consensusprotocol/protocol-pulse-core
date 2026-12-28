#!/usr/bin/env python3
"""Copy what the website needs from this worktree into a fresh folder for the isolated test run.

The test runner mounts that folder over /home/ultron/protocol_pulse (several modules use that
absolute path) and over the path web-rc9's tests expect. Nothing here reads production, an
environment file or the live database.

Usage: make_box.py OUT_DIR
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEEP = ('core/', 'templates/', 'services/', 'config/', 'data/books/', 'static/pp26/', 'static/css/', 'static/js/', 'static/fonts/',
        'static/vendor/', 'static/brand/', 'static/images/books/', 'static/images/default-covers/')
FILES = {'scripts/refresh_book_metrics.py', 'data/convergence_config.yaml', 'data/media_preview.json', 'data/referrals.json',
         'data/media_topics.json', 'data/sentiment_config.yaml', 'data/tpa_calibration.json',
         'data/tpa_scenario_correlations.json', 'data/tpa_scenarios.json', 'static/sw.js', 'static/manifest.json',
         'static/favicon.ico', 'static/robots.txt'}
SKIP = ('core/static/', 'core/archive/')
# Private staging data (Library Pulse, data rights unresolved). Never commit it: this repository is public.
# The tests that need it take it from the web-rc9 bundle, by digest.
PRIVATE = {'data/books/pulse_archive_private.json': '61442e42adc291f843299be6e22da34f04e2571839264d6740ddab0e9e2b1e9f'}
RC9_BUNDLE = Path('/home/ultron/pp_phase0_20261217/web1/rel_web-rc9/files')
MAX_BYTES = 5 * 1024 * 1024  # the app's own asset ceiling: nothing the pages use is larger


def wanted(path):
    return (path.startswith(KEEP) or path in FILES) and not path.startswith(SKIP)


# Everything the design adds to web-rc9's 65 files. A release lists each of them in core/RELEASE.json, and the site
# checks that list when it starts, so a partly copied release reports "mismatch" on /health.
DESIGN = ('core/design_f/*.py', 'core/design_f/*.json', 'core/blueprints/intelligence.py', 'core/blueprints/panopticon.py', 'templates/f/**/*.html', 'static/css/pp-system.css', 'static/css/pp-pages.css', 
          'static/css/pp-books.css', 'static/images/books/*-*.jpg', 'static/js/pp-*.js', 'static/vendor/*', 'static/fonts/*', 'static/brand/*')


def release_json(root, name):
    """The release identity of the tree at root: web-rc9's file list plus the design's files, with their digests."""
    files = set(json.loads((ROOT / 'core' / 'RELEASE.json').read_text())['files'])
    files |= {str(p.relative_to(root)) for pattern in DESIGN for p in Path(root).glob(pattern) if p.is_file()}
    return {'release': name, 'files': {f: hashlib.sha256((Path(root) / f).read_bytes()).hexdigest() for f in sorted(files)}}


def main(out):
    out = Path(out)
    listing = subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                             capture_output=True, check=True).stdout.decode('utf-8', 'surrogateescape').split('\0')
    n = 0
    for rel in sorted({p for p in listing if p and wanted(p)}):
        src, dst = ROOT / rel, out / rel
        if not src.is_symlink() and (not src.is_file() or src.stat().st_size > MAX_BYTES):
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst, follow_symlinks=False)  # links point at /home/ultron/protocol_pulse, which is this copy
        n += 1
    for rel, digest in PRIVATE.items():
        raw = (RC9_BUNDLE / rel).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            sys.exit(f'{rel}: the bundle copy does not match its pinned digest')
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(raw)
    for extra in ('home', 'instance', 'logs', 'tests'):
        (out / extra).mkdir(parents=True, exist_ok=True)
    release = ROOT / 'tests' / 'release'
    for folder in ('rc9', 'design'):
        for test in sorted((release / folder).glob('*.py')):
            shutil.copy2(test, out / 'tests' / test.name)
    shutil.copy2(release / 'box_conftest.py', out / 'tests' / 'conftest.py')
    shutil.copy2(release / 'qa' / 'paths.txt', out / 'tests' / 'paths.txt')
    shutil.copy2(release / 'design' / 'moved.json', out / 'tests' / 'moved.json')
    shutil.copy2(release / 'rc9' / 'run.sh', out / 'run.sh')
    (out / 'core' / 'RELEASE.json').write_text(json.dumps(release_json(out, 'web-rc10-dev'), indent=1) + '\n')
    links = [p for p in out.rglob('*') if p.is_symlink()]
    dead = [str(p.relative_to(out)) for p in links
            if not (out / os.path.relpath(os.readlink(p), '/home/ultron/protocol_pulse')).exists()]
    print(f'{n} files, {len(links)} links, dead links: {dead}')


if __name__ == '__main__':
    main(sys.argv[1])
