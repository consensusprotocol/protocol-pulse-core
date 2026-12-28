#!/usr/bin/env python3
"""Runs the interruption drills of the release commands with the real systemd, but not with the one the live site runs under.

  drill_ops.py PACKAGE OUT [--build DIR] [--only transition|real]

PACKAGE is the folder written by repin_ops.py. Its drills create throwaway services, kill the release command at every stage and
reload the service manager over and over. This account's service manager also runs the live site, so each drill gets one of its own:
a sandbox with the same systemd program as a second `systemd --user`, with its own process list, network (loopback only), /run, /tmp
and home folder. Inside, the package, the bundles and the gateway file are read-only. The live manager is asked for one thing: to
start the sandbox as a short job with a process group of its own (systemd-run). It reloads nothing for that.

Different from production: file watches never fire inside (NOWATCH below; this account's watch slots can be used up by other
programs), and a small service named ppweb26 stands in for the live one, so that "the live process did not change" is really tested.
Results: OUT/<drill>/drill.json and .log. Exit code 0 only when every check passed. Takes about 17 minutes.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME, GUARD, PROD = Path('/home/ultron'), Path('/home/ultron/pp_infra_guard_20261217'), Path('/home/ultron/protocol_pulse')
PKGS = HOME / '.local/lib/python3.10/site-packages'
DRILLS = {'transition': 'drill_transition.py', 'real': 'drill_real_app.py'}
NOWATCH = '''#include <sys/eventfd.h>
int inotify_init1(int flags) { (void)flags; return eventfd(0, EFD_NONBLOCK | EFD_CLOEXEC); }
int inotify_init(void) { return eventfd(0, EFD_CLOEXEC); }
int inotify_add_watch(int fd, const char *path, unsigned mask) { static int n; (void)fd; (void)path; (void)mask; return ++n; }
int inotify_rm_watch(int fd, int wd) { (void)fd; (void)wd; return 0; }
'''


def live(*a):
    return subprocess.run(['/usr/bin/systemctl', '--user', *a], capture_output=True, text=True, env={**os.environ, 'XDG_RUNTIME_DIR': f'/run/user/{os.getuid()}'})


def group(cmd):
    """Runs as the short job: moves into a process group of its own, which the sandbox then sees as the whole tree."""
    cg = Path('/sys/fs/cgroup' + Path('/proc/self/cgroup').read_text().strip().split('::', 1)[1]) / 'box'
    cg.mkdir()
    (cg / 'cgroup.procs').write_text(str(os.getpid()))
    cmd = json.loads(Path(cmd).read_text())
    os.execv(cmd[0], [str(cg) if a == '@cgroup' else a for a in cmd])


def inside(script):
    """Runs in the sandbox: starts the private service manager and the stand-in for the live service, then the drill itself."""
    units = HOME / '.config/systemd/user'
    units.mkdir(parents=True)
    (units / 'ppweb26.service').write_text('[Unit]\nDescription=Stand-in for the live site\n[Service]\nExecStart=/bin/sleep infinity\nRestart=on-failure\n')
    log = open('/out/systemd.log', 'w')
    subprocess.Popen(['/lib64/ld-linux-x86-64.so.2', '--preload', '/opt/nowatch.so', '/lib/systemd/systemd', '--user', '--unit=basic.target', '--log-target=console', '--log-level=notice'], stdout=log, stderr=log,
                     env={k: v for k, v in os.environ.items() if not k.startswith('PP_')})  # the drills count the PP_ settings of the services it starts
    end = time.time() + 20
    while not Path(os.environ['XDG_RUNTIME_DIR'], 'systemd/private').exists():
        if time.time() > end:
            sys.exit('the private service manager did not start, see systemd.log')
        time.sleep(.1)
    ctl = lambda *a: subprocess.run(['systemctl', '--user', *a], capture_output=True, text=True)
    ctl('start', 'ppweb26.service')
    print('private service manager:', ctl('show', '--property=Version', '--value').stdout.strip(), '| stand-in running:', ctl('is-active', 'ppweb26.service').stdout.strip(), flush=True)
    code = subprocess.run([sys.executable, '-B', script, '/out']).returncode
    ctl('stop', 'ppweb26.service')
    sys.exit(code)


def drill(kind, package, build, out, work):
    out = out / kind
    out.mkdir(parents=True, exist_ok=True)
    guard = work / 'guard'
    binds = [f'--ro-bind {p} {p}'.split() for p in (PKGS, package)] + [['--ro-bind', str(build), str(package.parent / 'build')], ['--ro-bind', str(guard), str(GUARD)],
             ['--ro-bind', str(work / 'registry.json'), str(PROD / 'data/books/registry.json')], ['--ro-bind', str(work / 'nowatch.so'), '/opt/nowatch.so'],
             ['--ro-bind', str(Path(__file__).resolve()), '/opt/drill_ops.py'], ['--bind', str(out), '/out']]
    if kind == 'real':
        binds += [['--ro-bind', str(work / 'tree'), '/opt/tree'], ['--ro-bind', str(PROD / 'data'), '/prod_data']]
    env = {'HOME': str(HOME), 'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'XDG_RUNTIME_DIR': f'/run/user/{os.getuid()}', 'PP_DRILL_TREE': '/opt/tree'}
    cmd = ['/usr/bin/bwrap', '--unshare-user', '--unshare-ipc', '--unshare-pid', '--unshare-net', '--unshare-uts', '--unshare-cgroup', '--die-with-parent', '--new-session',
           '--ro-bind', '/usr', '/usr', '--symlink', 'usr/bin', '/bin', '--symlink', 'usr/sbin', '/sbin', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64', '--ro-bind', '/etc', '/etc',
           '--proc', '/proc', '--dev', '/dev', '--dir', '/sys/fs/cgroup', '--bind', '@cgroup', '/sys/fs/cgroup', '--tmpfs', '/tmp', '--dir', '/run/systemd/system',
           '--perms', '0700', '--dir', env['XDG_RUNTIME_DIR'], '--tmpfs', str(HOME), *[x for b in binds for x in b], '--clearenv', *[x for k, v in env.items() for x in ('--setenv', k, v)], '--chdir', '/',
           '/usr/bin/python3', '-B', '/opt/drill_ops.py', '--inside', f'{package}/drill/{DRILLS[kind]}']
    (work / f'{kind}.json').write_text(json.dumps(cmd))
    with open(out / 'drill.log', 'w') as log:
        code = subprocess.run(['/usr/bin/systemd-run', '--user', f'--unit=pp-f500-drill-{kind}-{os.getpid()}', '--collect', '--quiet', '--wait', '--pipe', '-p', 'Delegate=yes', '-p', 'Nice=10',
                               sys.executable, '-B', str(Path(__file__).resolve()), '--group', str(work / f'{kind}.json')],
                              env={**os.environ, 'XDG_RUNTIME_DIR': f'/run/user/{os.getuid()}'}, stdin=subprocess.DEVNULL, stdout=log, stderr=log).returncode
    f = out / 'drill.json'
    s = json.loads(f.read_text())['summary'] if f.exists() else {}
    ok = code == 0 and s.get('fail') == 0 and s.get('pass', 0) > 0 and s.get('production_process_unchanged') and s.get('files_unchanged_during_run')
    return kind, bool(ok), {k: v for k, v in s.items() if k != 'files'} or f'no result, exit {code}, see {out}/drill.log'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package', type=Path)
    ap.add_argument('out', type=Path)
    ap.add_argument('--build', type=Path)
    ap.add_argument('--only', choices=list(DRILLS))
    a = ap.parse_args()
    package, out = a.package.resolve(), a.out.resolve()
    before = live('show', 'ppweb26.service', '-p', 'MainPID,NRestarts,NeedDaemonReload,ExecMainStartTimestampMonotonic').stdout
    with tempfile.TemporaryDirectory(prefix='pp_drill_ops.') as t:
        work = Path(t)
        (work / 'guard').mkdir()
        for f in ('pp_ingress.py', 'verify_containment.py'):  # nothing else of that folder: it also holds a key
            shutil.copyfile(GUARD / f, work / 'guard' / f)
        shutil.copyfile(PROD / 'data/books/registry.json', work / 'registry.json')
        (work / 'nowatch.c').write_text(NOWATCH)
        subprocess.run(['/usr/bin/gcc', '-shared', '-fPIC', '-O1', '-o', str(work / 'nowatch.so'), str(work / 'nowatch.c')], check=True)
        kinds = [a.only] if a.only else list(DRILLS)
        if 'real' in kinds:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import rehearse_rc10
            (work / 'tree').mkdir()
            rehearse_rc10.copy_production(work / 'tree')
        with ThreadPoolExecutor(2) as pool:
            got = list(pool.map(lambda k: drill(k, package, (a.build or package.parent / 'build').resolve(), out, work), kinds))
    same = before == live('show', 'ppweb26.service', '-p', 'MainPID,NRestarts,NeedDaemonReload,ExecMainStartTimestampMonotonic').stdout
    for kind, ok, s in got:
        print(f"[{'PASS' if ok else 'FAIL'}] {kind}: {json.dumps(s)}")
    print(f"[{'PASS' if same else 'FAIL'}] the live service was not restarted or reloaded meanwhile")
    return 0 if same and all(ok for _, ok, _ in got) else 1


if __name__ == '__main__':
    if sys.argv[1:2] == ['--group']:
        group(sys.argv[2])
    if sys.argv[1:2] == ['--inside']:
        inside(sys.argv[2])
    sys.exit(main())
