#!/usr/bin/env python3
"""Drills the three web-rc10 bundles with web-rc9's unchanged release tool. Scratch copies only: every step runs with a home
folder of its own and in the tool's drill mode, which refuses the real production tree.

Usage: drill_rc10.py BUILD [--scratch DIR]        BUILD is a folder written by build_rc10.py

Each step names the exit code it expects (0 done, 1 refused, 2 interrupted, 3 the running process does not match, 97 the crash
that the drill asked for). Exit code 0 only when every step did what it should.
"""
import argparse
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROD = Path('/home/ultron/protocol_pulse')  # read only, for files that a release lists and production already has
WEB1 = Path('/home/ultron/pp_phase0_20261217/web1')
RC9, RC9_R1 = WEB1 / 'rel_web-rc9', WEB1 / 'recovery9/rel_web-rc9-r1'
YES = '--approved-by-founder-and-reviewer'
NONE = 'unversioned None unknown'


def identity(live):
    """What a process started from this tree reports on /health (the algorithm of core/app.py)."""
    try:
        meta = json.loads((live / 'core/RELEASE.json').read_text())
    except OSError:
        return NONE
    h, ok = hashlib.sha256(), True
    for rel in sorted(meta['files']):
        p = live / rel
        now = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        ok = ok and now == meta['files'][rel]
        h.update(f'{rel}\0{now}\n'.encode())
    return f"{meta['release']} {h.hexdigest()[:16]} {'ok' if ok else 'mismatch'}"


class Drill:
    def __init__(self, name, build, scratch):
        self.home = Path(tempfile.mkdtemp(prefix=f'drill-{name}.', dir=scratch))
        self.name, self.live, self.lines, self.good, self.bad = name, self.home / 'protocol_pulse', [], 0, 0
        self.facts = json.loads((build / 'FACTS.json').read_text())
        self.new, self.over, self.r1 = (build / n for n in ('rel_web-rc10', 'rel_web-rc10-over-rc9', 'rel_web-rc10-r1'))
        listed = set(json.loads((self.new / 'files/core/RELEASE.json').read_text())['files']) | set(json.loads((RC9 / 'MANIFEST.json').read_text())['files'])
        for rel in listed:  # production as it is served: the bundles' originals, else production's own copy of the file
            src = next((p for p in (self.new / 'original' / rel, RC9 / 'original' / rel, PROD / rel) if p.is_file()), None)
            if src and not (src.is_relative_to(PROD) and rel in json.loads((self.new / 'MANIFEST.json').read_text())['files']):
                (self.live / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, self.live / rel)

    def note(self, ok, what, detail=''):
        self.good, self.bad = self.good + ok, self.bad + (not ok)
        self.lines.append(f"[{'PASS' if ok else 'FAIL'}] {self.name}: {what}" + (f'\n       {detail}' if detail and not ok else ''))

    def run(self, bundle, *args, **env):
        return subprocess.run([sys.executable, '-I', str(bundle / 'deploy_phase0.py'), *args], capture_output=True, text=True,
                              env={'HOME': str(self.home), 'PATH': '/usr/bin:/bin', 'PP_DEPLOY_DRILL': '1', **env})

    def expect(self, code, what, bundle, *args, says='', **env):
        r = self.run(bundle, *args, **env)
        said = r.stdout + r.stderr
        self.note(r.returncode == code and says in said, f'{what} (exit {code})', f'exit {r.returncode}: {said.strip()[-300:]}')

    def is_(self, want, what):
        got = identity(self.live)
        self.note(got == want, f'{what}: {want}', f'got {got}')

    def state(self):
        return hashlib.sha256(b''.join(str(p.relative_to(self.live)).encode() + p.read_bytes() for p in sorted(self.live.rglob('*')) if p.is_file())).hexdigest()

    def unchanged(self, code, what, bundle, *args, **env):
        before = self.state()
        self.expect(code, what, bundle, *args, **env)
        self.note(self.state() == before, f'{what}: nothing changed')

    def running(self, code, what, bundle, says):
        """check-running against a process that reports `says` on /health."""
        r, d, i = says.split(' ')
        body = json.dumps({'release': r, 'release_digest': d, 'release_integrity': i}).encode()

        class Health(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        s = http.server.HTTPServer(('127.0.0.1', 0), Health)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.expect(code, what, bundle, 'check-running', '--url', f'http://127.0.0.1:{s.server_port}/health')
        s.shutdown()

    def deny(self, leave_out=None):
        """An ingress policy that covers every path the original code would open again, or all but one."""
        m = json.loads((self.new / 'MANIFEST.json').read_text())
        paths = [p for p in m['reopen_paths'] + m['legacy_bearer_paths'] if p != leave_out]
        f = self.home / f'ingress{len(paths)}.py'
        f.write_text(f'DENY = frozenset(({", ".join(map(repr, paths))},))\n')
        return str(f)


def direct(d):
    """One step: production as served -> web-rc10."""
    f = d.facts
    d.is_(NONE, 'production has no release marker')
    d.expect(0, 'verify before the install', d.new, 'verify', says='consistent: ORIGINAL')
    d.unchanged(1, 'install without the approval word', d.new, 'apply')
    d.unchanged(1, 'install while the containment check fails', d.new, 'apply', YES, PP_DRILL_CONTAINMENT_EXIT='2')
    holder = threading.Thread(target=lambda: d.expect(0, 'install', d.new, 'apply', YES, PP_DEPLOY_HOLD_LOCK='5'))
    holder.start()
    time.sleep(1.5)
    for args in (('verify',), ('apply', YES), ('recover',)):
        d.expect(1, f'{args[0]} while another copy of the tool is at work', d.over, *args, says='another release operation')
    holder.join()
    d.expect(0, 'verify after the install', d.new, 'verify', says='consistent: PATCHED')
    d.is_(f['startup'], 'identity after the install')
    d.running(0, 'the restarted process matches', d.new, f['startup'])
    d.running(3, 'the old process still runs', d.new, NONE)
    d.running(3, 'same name, other files', d.new, 'web-rc10 0000000000000000 ok')
    d.running(3, 'the process reports a mismatch', d.new, f['startup'].replace(' ok', ' mismatch'))
    d.unchanged(1, 'a second install', d.new, 'apply', YES)
    page = d.live / 'templates/f/index.html'
    kept = page.read_bytes()
    page.write_bytes(kept + b'<!-- drift -->')
    d.expect(1, 'verify notices a changed file', d.new, 'verify')
    d.running(3, 'check-running notices a changed file', d.new, f['startup'])
    d.note(identity(d.live).endswith('mismatch'), 'the site would report the changed file')
    page.write_bytes(kept)
    d.expect(0, 'verify with the file put back', d.new, 'verify')


def never(d):
    """What must not be possible after the one-step install."""
    d.expect(0, 'install', d.new, 'apply', YES)
    for b, name in ((d.new, 'web-rc10'), (d.over, 'over-rc9')):
        d.unchanged(1, f'{name}: rollback --presentation is not offered', b, 'rollback', '--presentation')
    d.unchanged(1, 'full rollback to the original code without ingress rules', d.new, 'rollback', '--full', '--acknowledge-reopened-risks', PP_INGRESS_POLICY=str(d.home / 'none.py'))
    m = json.loads((d.new / 'MANIFEST.json').read_text())
    d.unchanged(1, 'full rollback with one path not denied', d.new, 'rollback', '--full', '--acknowledge-reopened-risks', PP_INGRESS_POLICY=d.deny(m['reopen_paths'][0]))
    d.unchanged(1, 'full rollback without the acknowledgement', d.new, 'rollback', '--full', PP_INGRESS_POLICY=d.deny())
    d.is_(d.facts['startup'], 'still web-rc10')


def way_back(d):
    """After the one-step install: back to exact web-rc9, and from there to web-rc9's own recovery."""
    f = d.facts
    d.expect(0, 'install in one step', d.new, 'apply', YES)
    d.expect(0, 'the over-rc9 bundle accepts the tree', d.over, 'verify', says='consistent: PATCHED')
    d.expect(0, 'rollback --full of the over-rc9 bundle', d.over, 'rollback', '--full')
    d.is_(f['startup_rc9'], 'exact web-rc9')
    d.expect(0, "web-rc9's own bundle agrees", RC9, 'verify', says='consistent: PATCHED')
    d.note(not (d.live / 'core/design_f').exists() or not any((d.live / 'core/design_f').iterdir()), 'no file of the design is left')
    d.expect(0, "web-rc9's recovery can be installed", RC9_R1, 'apply', YES)
    d.expect(0, 'and taken back', RC9_R1, 'rollback', '--full')
    d.expect(0, 'web-rc10 again, over web-rc9', d.over, 'apply', YES)
    d.is_(f['startup'], 'the same web-rc10')


def after_rc9(d):
    """web-rc9 first, web-rc10 later, with crashes both ways."""
    f = d.facts
    d.unchanged(1, 'over-rc9 on a tree without web-rc9', d.over, 'apply', YES)
    d.expect(0, 'install web-rc9', RC9, 'apply', YES)
    d.is_(f['startup_rc9'], 'web-rc9')
    d.unchanged(1, 'the one-step bundle on web-rc9', d.new, 'apply', YES)
    d.expect(97, 'crash after 40 of the files', d.over, 'apply', YES, PP_DEPLOY_FAIL_AFTER='40')
    d.expect(2, 'verify says interrupted', d.over, 'verify')
    d.unchanged(1, 'no second install over an interrupted one', d.over, 'apply', YES)
    d.expect(0, 'recover goes back', d.over, 'recover')
    d.is_(f['startup_rc9'], 'exact web-rc9 again')
    d.expect(97, 'crash after 120 of the files', d.over, 'apply', YES, PP_DEPLOY_FAIL_AFTER='120')
    d.expect(0, 'recover --forward finishes', d.over, 'recover', '--forward')
    d.is_(f['startup'], 'web-rc10')
    d.expect(97, 'crash in the rollback', d.over, 'rollback', '--full', PP_DEPLOY_FAIL_AFTER='60')
    d.expect(0, 'recover goes back', d.over, 'recover')
    d.is_(f['startup'], 'web-rc10 still')


def crash(d):
    """A crash during the one-step install: only forward, unless the ingress rules cover the original code."""
    f = d.facts
    d.expect(97, 'crash after 100 of the files', d.new, 'apply', YES, PP_DEPLOY_FAIL_AFTER='100')
    d.note(not identity(d.live).endswith(' ok'), 'a partly copied release never reports ok')
    d.expect(2, 'verify says interrupted', d.new, 'verify')
    d.unchanged(1, 'recover without ingress rules', d.new, 'recover', PP_INGRESS_POLICY=str(d.home / 'none.py'))
    d.unchanged(1, 'recover --forward while the containment check fails', d.new, 'recover', '--forward', PP_DRILL_CONTAINMENT_EXIT='1')
    d.expect(0, 'recover --forward finishes the install', d.new, 'recover', '--forward')
    d.is_(f['startup'], 'web-rc10')
    d.expect(0, 'verify', d.new, 'verify', says='consistent: PATCHED')
    (d.live / 'core/.app.py.phase0-tmp').write_text('')
    d.expect(1, 'verify notices a left-over temporary file', d.new, 'verify')
    d.expect(0, 'recover removes it', d.new, 'recover')
    d.expect(0, 'verify', d.new, 'verify')


def recovery(d):
    """web-rc10-r1: there, back, crashes, wrong trees, a changed file."""
    f = d.facts
    d.unchanged(1, 'r1 on production as served', d.r1, 'apply', YES)
    d.expect(0, 'install web-rc9', RC9, 'apply', YES)
    d.unchanged(1, 'r1 on web-rc9', d.r1, 'apply', YES)
    d.expect(0, 'web-rc10 over web-rc9', d.over, 'apply', YES)
    d.unchanged(1, "web-rc9's r1 on web-rc10", RC9_R1, 'apply', YES)
    d.unchanged(1, 'r1 while the containment check fails', d.r1, 'apply', YES, PP_DRILL_CONTAINMENT_EXIT='2')
    d.expect(0, 'install r1', d.r1, 'apply', YES)
    d.is_(f['startup_r1'], 'recovery release')
    d.running(3, 'the old process still runs', d.r1, f['startup'])
    d.running(0, 'the restarted process matches', d.r1, f['startup_r1'])
    d.unchanged(1, 'r1: rollback --presentation is not offered', d.r1, 'rollback', '--presentation')
    d.expect(0, 'back to web-rc10', d.r1, 'rollback', '--full')
    d.is_(f['startup'], 'web-rc10')
    d.expect(97, 'crash during r1', d.r1, 'apply', YES, PP_DEPLOY_FAIL_AFTER='4')
    d.expect(0, 'recover goes back', d.r1, 'recover')
    d.is_(f['startup'], 'web-rc10')
    d.expect(97, 'crash during r1', d.r1, 'apply', YES, PP_DEPLOY_FAIL_AFTER='5')
    d.expect(0, 'recover --forward finishes', d.r1, 'recover', '--forward')
    d.is_(f['startup_r1'], 'recovery release')
    page = d.live / 'templates/media_hub.html'
    page.write_bytes(page.read_bytes() + b'<!-- drift -->')
    d.expect(1, 'verify notices a changed page', d.r1, 'verify')
    d.unchanged(1, 'no way back over a changed page', d.r1, 'rollback', '--full')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('--scratch', default=os.environ.get('PP_BOX_DIR') or tempfile.gettempdir())
    a = ap.parse_args()
    build = a.build.resolve()
    before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in build.rglob('*') if p.is_file()}
    drills = [Drill(f.__name__, build, a.scratch) for f in (direct, never, way_back, after_rc9, crash, recovery)]
    with ThreadPoolExecutor(len(drills)) as pool:
        done = [pool.submit(f, d) for f, d in zip((direct, never, way_back, after_rc9, crash, recovery), drills)]
        for job in done:
            job.result()
    for d in drills:
        print('\n'.join(d.lines))
        shutil.rmtree(d.home)
    same = before == {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in build.rglob('*') if p.is_file()}
    good, bad = sum(d.good for d in drills), sum(d.bad for d in drills) + (not same)
    print(f"bundles unchanged by the drills: {'yes' if same else 'NO'}\nDRILL TOTAL: PASS={good + same} FAIL={bad}")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
