#!/usr/bin/env python3
"""Rehearses the web-rc10 install on copies of production's own files, without a network and without production's secrets.

For each case: copy the files the site runs from, install with the real release tool (drill mode), start the site the way the
production service does (waitress, four threads, behind the containment gateway), run the tool's own check-running against it,
open every public page, every picture, script and style sheet the pages name, and the 25 old addresses that lead on again.

  rc9  web-rc9 alone            off  web-rc10, every switch off: must look exactly like rc9, the old addresses excepted
  on   web-rc10 with PP_FEATURE_DESIGN_F=1      r1  web-rc10 plus its recovery release, every switch off

This finds what the tests cannot: a file that exists in this repository but neither in production nor in the bundle.
Not rehearsed: provider keys, background jobs (stubbed), outside data (no network), Cloudflare, the systemd unit itself.

Usage: rehearse_rc10.py BUILD --db COPY_OF_THE_DATABASE [--scratch DIR] [--keep]
"""
import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parents[2]
PROD, GUARD = Path('/home/ultron/protocol_pulse'), Path('/home/ultron/pp_infra_guard_20261217')
WEB1 = Path('/home/ultron/pp_phase0_20261217/web1')
PKGS = '/home/ultron/.local/lib/python3.10/site-packages'
YES = '--approved-by-founder-and-reviewer'
URL = 'http://127.0.0.1:5000'
FAILS_TODAY = {'/terminal/playground', '/subscribe/terminal/success', '/clips', '/meetup-map'}  # 500 in production and in web-rc9; whole with the design on
CASES = {'rc9': (['rc9'], {}), 'off': (['rel_web-rc10'], {}), 'on': (['rel_web-rc10'], {'PP_FEATURE_DESIGN_F': '1'}), 'r1': (['rel_web-rc10', 'rel_web-rc10-r1'], {})}
MOVED = 'tests/release/design/moved.json'  # old addresses: 404 in production and web-rc9; permanent redirects now, ordered by the operator
UNUSED = {f'/static/vendor/images/{n}.png' for n in ('layers', 'layers-2x', 'marker-icon')}  # named in Leaflet's own style sheet for parts our maps do not have
SKIP = shutil.ignore_patterns('__pycache__', '*.bak*', '.env*', '*.db', '*.db-*', '*.ctl', 'nohup.out', 'logs', 'instance', '*.key', '*.pem', 'cookies*', 'credentials*', 'token*')


# ---- inside the sandbox ------------------------------------------------------------------------------------------------
def get(path, limit=20):
    """Status, content type and body of one address; redirects are answers, not followed."""
    class Stay(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a):
            return None
    try:
        r = urllib.request.build_opener(Stay).open(urllib.request.Request(URL + path, headers={'User-Agent': 'rehearsal'}), timeout=limit)
    except urllib.error.HTTPError as e:
        r = e
    return r.status, r.headers.get('Content-Type', ''), r.read(), dict(r.headers)


def inside(bundle):
    import threading
    t0 = time.time()
    sys.path[:0] = ['/opt/rehearsal']
    import pp_sandbox
    pp_sandbox.load_app()  # the stubs for the background jobs, then the app
    import pp_ingress
    import waitress
    site = pp_ingress.make_gateway()
    threading.Thread(target=lambda: waitress.serve(site, host='127.0.0.1', port=5000, threads=4, channel_timeout=300), daemon=True).start()
    for _ in range(100):
        try:
            health = json.loads(get('/health')[2])
            break
        except OSError:
            time.sleep(.2)
    out = {'start_seconds': round(time.time() - t0, 1), 'health': {k: health.get(k) for k in ('release', 'release_digest', 'release_integrity')}}
    r = subprocess.run([sys.executable, '-I', f'/opt/build/{bundle}/deploy_phase0.py', 'check-running', '--url', URL + '/health'], capture_output=True, text=True,
                       env={'HOME': '/opt/home', 'PATH': '/usr/bin:/bin', 'PP_DEPLOY_DRILL': '1'})
    out['check_running'] = [r.returncode, (r.stdout + r.stderr).strip()[-200:]]
    out['blocked'] = {p: get(p)[0] for p in sorted(pp_ingress.DENY)}
    pages, assets = {}, {}
    paths = [p for p in Path('/opt/rehearsal/paths.txt').read_text().split() if p.startswith('/')] + ['/no-such-page', '/sitemap.xml', '/robots.txt', '/sw.js', '/favicon.ico']

    def page(p):
        t = time.time()
        status, kind, body, head = get(p, 60)
        return p, status, kind, body.decode('utf-8', 'replace') if 'text' in kind or 'xml' in kind else '', head.get('Location', ''), len(body), round(time.time() - t, 2)
    with ThreadPoolExecutor(4) as pool:
        for p, status, kind, text, where, size, took in pool.map(page, paths):
            pages[p] = {'status': status, 'to': where, 'bytes': size, 'seconds': took, 'text': text}
            for a in re.findall(r'(?:src|href|content|data-src|poster)="((?:https://protocolpulse\.io)?/(?:static|media/cover)/[^"]+)"', text) + [
                    u.split()[0] for s in re.findall(r'srcset="([^"]+)"', text) for u in s.split(',') if u.strip().startswith('/')]:
                assets.setdefault(html.unescape(a).replace('https://protocolpulse.io', ''), p)
        for sheet in [a for a in assets if '.css' in a]:  # the fonts and pictures that a style sheet asks for
            for u in re.findall(r'url\([\'"]?(?!data:|https?:|#)([^)\'"#]+)', get(sheet)[2].decode('utf-8', 'replace')):
                assets.setdefault(urljoin(sheet, u), sheet)
        out['assets'] = {a: get(a)[0] for a in assets}
    out['asset_page'] = assets
    out['moved'] = {p: [(r := get(p))[0], r[3].get('Location', '')] for p in json.loads(Path('/opt/rehearsal/moved.json').read_text())}
    out['pages'] = pages
    Path('/opt/home/result.json').write_text(json.dumps(out))
    os._exit(0)


# ---- outside -----------------------------------------------------------------------------------------------------------
def copy_production(live):
    for d in ('core', 'templates', 'services', 'config'):
        skip = (lambda folder, names, top=PROD / d: set(SKIP(folder, names)) | ({'static'} if Path(folder) == PROD / 'core' else set()))
        shutil.copytree(PROD / d, live / d, symlinks=True, ignore=skip)
    for d in ('css', 'js', 'fonts', 'vendor', 'brand', 'pp26', 'images/books'):
        if (PROD / 'static' / d).is_dir():
            shutil.copytree(PROD / 'static' / d, live / 'static' / d, symlinks=True, ignore=SKIP)
    (live / 'static').mkdir(exist_ok=True)
    for f in (PROD / 'static').iterdir():
        if f.is_file() and not f.is_symlink() and f.stat().st_size < 1_000_000:
            shutil.copyfile(f, live / 'static' / f.name)
    (live / 'data').mkdir()
    for f in (PROD / 'data').iterdir():
        if f.name == 'books':
            shutil.copytree(f, live / 'data/books', ignore=SKIP)
        elif f.is_dir() or f.stat().st_size > 8_000_000:
            (live / 'data' / f.name).symlink_to(f'/prod_data/{f.name}')
        elif f.suffix == '.db' or not SKIP(str(f.parent), [f.name]):  # small databases of the alert and signal jobs
            shutil.copyfile(f, live / 'data' / f.name)
    for d in ('instance', 'logs'):
        (live / d).mkdir()
    if (live / 'data/cache').is_symlink():  # the pages' readings: nothing is there after a real install either
        (live / 'data/cache').unlink()


def rehearse(name, build, db, scratch):
    bundles, env = CASES[name]
    home = Path(tempfile.mkdtemp(prefix=f'rehearsal-{name}.', dir=scratch))
    live, box = home / 'protocol_pulse', home / 'box'
    live.mkdir()
    box.mkdir()
    copy_production(live)
    shutil.copyfile(db, live / 'instance/protocol_pulse.db')
    steps = []
    for b in bundles:
        tool = (WEB1 / 'rel_web-rc9' if b == 'rc9' else build / b) / 'deploy_phase0.py'
        for args in (['verify'], ['apply', YES], ['verify']):
            r = subprocess.run([sys.executable, '-I', str(tool), *args], capture_output=True, text=True, env={'HOME': str(home), 'PATH': '/usr/bin:/bin', 'PP_DEPLOY_DRILL': '1'})
            steps.append((f'{b} {args[0]}', r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1][:160]))
    for f in (REPO / 'tests/release/rc9/pp_sandbox.py', REPO / 'tests/release/qa/paths.txt', REPO / MOVED, GUARD / 'pp_ingress.py', Path(__file__).resolve()):
        shutil.copyfile(f, box / f.name)
    (box / 'voice.key').write_text('0' * 64)  # a made-up key; the real one is never read
    at = str(PROD)
    static = []
    for d in sorted((PROD / 'static').iterdir()):
        if d.is_dir() and not d.is_symlink() and (d.name == 'images' or not (live / 'static' / d.name).exists()):
            static += ['--ro-bind', str(d), f'{at}/static/{d.name}']
    cmd = ['/usr/bin/bwrap', '--unshare-all', '--die-with-parent', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
           '--ro-bind', PKGS, PKGS, '--ro-bind', '/etc/localtime', '/etc/localtime', '--ro-bind', '/etc/ssl/certs', '/etc/ssl/certs', '--tmpfs', '/tmp', '--dev', '/dev', '--proc', '/proc',
           '--bind', str(home), '/opt/home', '--ro-bind', str(box), '/opt/rehearsal', '--ro-bind', str(build), '/opt/build', '--ro-bind', str(WEB1 / 'rel_web-rc9'), '/opt/rc9', '--ro-bind', str(PROD / 'data'), '/prod_data',
           '--bind', str(live), at, *static, '--ro-bind', str(live / 'static/images/books'), f'{at}/static/images/books', '--chdir', f'{at}/core', '--', '/usr/bin/python3', '/opt/rehearsal/rehearse_rc10.py', '--inside', '../rc9' if name == 'rc9' else bundles[-1]]
    settings = {'PATH': '/usr/bin:/bin', 'HOME': '/opt/home', 'LANG': 'C.UTF-8', 'PYTHONUSERBASE': '/home/ultron/.local', 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': f'{at}/core',
                'DATABASE_URL': f'sqlite:///{at}/instance/protocol_pulse.db', 'SESSION_SECRET': 'rehearsal-only-secret-not-production-00000000000000000000',
                'PP_SENTINEL_ENABLED': '0', 'PP_STARTUP_BATCH_CLASSIFY': '0', 'PP_PAID_PUBLIC_ENABLED': '0', 'TURNSTILE_SITE_KEY': '1x00000000000000000000AA', **env}
    with open(home / 'site.log', 'w') as log:
        code = subprocess.run(cmd, env=settings, stdout=log, stderr=log, timeout=280).returncode
    result = json.loads((home / 'result.json').read_text()) if (home / 'result.json').is_file() else None
    said = (home / 'site.log').read_text()
    return {'home': str(home), 'steps': steps, 'exit': code, 'result': result, 'tracebacks': said.count('Traceback (most recent call last)'),
            'missing_templates': sorted(set(re.findall(r'TemplateNotFound: (\S+)', said))), 'missing_modules': sorted(set(re.findall(r"No module named '([^']+)'", said)))}


def plain(text):
    """A page without what differs between two starts: form tokens, session values, clocks, and two random numbers of the old pages."""
    text = re.sub(r'TX: 0x\d+\.\.\.\d+|(bitfeed_ultimate\.js\?v=)\d+', r'\1RANDOM', text)
    text = re.sub(r'(csrf[^>]{0,60}?(?:value|content)=")[^"]+', r'\1T', text)
    text = re.sub(r'\b\d{4}-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d(?:\.\d+)?)?Z?|\b\d{1,2}:\d\d(?::\d\d)?(?: ?[AP]M)?\b|\b1[78]\d{8}(?:\d{3})?\b', 'TIME', text)
    return re.sub(r'\b[0-9a-f]{32}\b|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b|"[A-Za-z0-9_-]{40,}(?:\.[A-Za-z0-9_-]+)*"', 'TOKEN', text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('build', type=Path)
    ap.add_argument('--db', type=Path, required=True)
    ap.add_argument('--scratch', default=os.environ.get('PP_BOX_DIR') or tempfile.gettempdir())
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()
    build = a.build.resolve()
    facts = json.loads((build / 'FACTS.json').read_text())
    with ThreadPoolExecutor(len(CASES)) as pool:
        runs = dict(zip(CASES, pool.map(lambda n: rehearse(n, build, a.db, a.scratch), CASES)))
    bad = 0

    def note(ok, what, detail=''):
        nonlocal bad
        bad += not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {what}" + (f'\n       {detail}' if detail and not ok else ''))
    moved = json.loads((REPO / MOVED).read_text())
    want = {'rc9': facts['startup_rc9'], 'off': facts['startup'], 'on': facts['startup'], 'r1': facts['startup_r1']}
    for n, run in runs.items():
        note(all(c == 0 for _, c, _ in run['steps']), f"{n}: installed ({', '.join(s for s, _, _ in run['steps'])})", str(run['steps']))
        r = run['result']
        if not r:
            note(False, f'{n}: the site started', f"exit {run['exit']}, log {run['home']}/site.log")
            continue
        h = r['health']
        note(' '.join(map(str, h.values())) == want[n], f"{n}: /health reports {want[n]} ({r['start_seconds']} s after the start)", str(h))
        note(r['check_running'][0] == 0, f'{n}: check-running of the release tool', str(r['check_running']))
        note(set(r['blocked'].values()) == {403}, f"{n}: the gateway refuses its {len(r['blocked'])} addresses", str(r['blocked']))
        broken = {p: v['status'] for p, v in r['pages'].items() if v['status'] >= 500}
        dead = {x: (s, r['asset_page'][x]) for x, s in r['assets'].items() if s != 200 and x not in UNUSED}
        slow = sorted(((v['seconds'], p) for p, v in r['pages'].items()), reverse=True)[:3]
        known = set() if n == 'on' else FAILS_TODAY
        note(set(broken) <= known, f"{n}: {len(r['pages'])} addresses, no error of the server" + (f' except on the {len(known)} pages that fail in production too' if known else ''), str(broken))
        odd = {p: got for p, got in r['moved'].items() if (got[0] != 404 if n == 'rc9' else got != [301, moved[p]])}
        note(not odd, f"{n}: {len(moved)} old addresses {'answer 404, as in production' if n == 'rc9' else 'lead on'}", str(odd))
        if n == 'on':
            note(not run['missing_templates'], 'on: no missing template', str(run['missing_templates']))
            note(not dead, f"on: all {len(r['assets'])} pictures, scripts and style sheets named by the pages are there", str(dead)[:900])
        else:
            print(f"       {n}: {len(r['pages'])} addresses; as in production: missing templates {run['missing_templates']}, missing files {len(dead)} of {len(r['assets'])}")
        print(f"       {n}: slowest {slow}; tracebacks in the log {run['tracebacks']}; missing modules {run['missing_modules'][:12]}")
    if runs['rc9']['result'] and runs['off']['result']:
        x, y = runs['rc9']['result']['pages'], runs['off']['result']['pages']
        note((x['/newsletter']['status'], y['/newsletter']['status'], y['/newsletter']['to']) == (404, 301, '/subscribe/ghl'), 'off: /newsletter leads to the form')
        other = [p for p in x if p != '/newsletter' and ((x[p]['status'], x[p]['to']) != (y[p]['status'], y[p]['to']) or plain(x[p]['text']) != plain(y[p]['text']))]
        note(not other, f'off = rc9: the other {len(x) - 1} addresses with the same answer and the same page', str(other))
        Path(a.scratch, 'rehearsal_diff.json').write_text(json.dumps({p: [plain(x[p]['text']), plain(y[p]['text'])] for p in other}))
    summary = {n: {**run, 'result': run['result'] and {**run['result'], 'pages': {p: {k: v for k, v in d.items() if k != 'text'} for p, d in run['result']['pages'].items()}}} for n, run in runs.items()}
    Path(a.scratch, 'rehearsal.json').write_text(json.dumps(summary, indent=1))
    if not a.keep and not bad:
        for run in runs.values():
            shutil.rmtree(run['home'])
    print(f"REHEARSAL: {'all as expected' if not bad else f'{bad} not as expected'}; details {a.scratch}/rehearsal.json")
    return 1 if bad else 0


if __name__ == '__main__':
    if sys.argv[1:2] == ['--inside']:
        inside(sys.argv[2])
    sys.exit(main())
