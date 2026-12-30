#!/usr/bin/env python3
"""Runs the eight offline test files of the release commands, all at once (about 15 seconds).

  check_ops.py PACKAGE [--guard DIR] [--logs DIR]

PACKAGE is the folder written by repin_ops.py. --guard names the guard folder whose hub_receipt.py has to equal the package's copy;
without it the tests look at the installed one, and only read it. --logs keeps the output of each file there.
Exit code 0 only when every test passed. With the signer placeholder exactly one test refuses, with the words of record 0069:
"no signer key has been approved".
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def one(test, guard):
    env = {k: v for k, v in os.environ.items() if not k.startswith('PP_')}
    if guard:
        env['PP_GUARD_DIR'] = str(guard)
    r = subprocess.run([sys.executable, '-I', '-B', str(test)], cwd=test.parent, env=env, capture_output=True, text=True, timeout=300)
    text = r.stdout + r.stderr
    bad = re.findall(r'(?m)^(?:ERROR|FAIL): (\w+)', text)
    ran = re.search(r'(?m)^Ran (\d+) tests? in', text)
    why = [x for x in re.findall(r'(?m)^(?:\w+\.)*\w*(?:Hold|Error|Refusal|Stop): .*', text)]
    return {'file': test.name, 'ran': int(ran[1]) if ran else 0, 'not_passed': bad, 'why': why, 'exit': r.returncode}, text + f'exit {r.returncode}\n'


def run(package, guard=None, logs=None, only=None):
    """Returns one entry per file. A file that did not run counts as not passed through its exit code."""
    tests = [t for t in sorted((Path(package) / 'candidate').glob('test_*.py')) if not only or t.name in only]
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(lambda t: one(t, guard), tests))
    if logs:
        Path(logs).mkdir(parents=True, exist_ok=True)
        for entry, text in got:
            (Path(logs) / (entry['file'] + '.log')).write_text(text)
    return [entry for entry, _ in got]


def show(entries):
    for e in entries:
        print(f"  {'ok  ' if e['exit'] == 0 else 'STOP'} {e['file']:27} {e['ran']:3} tests" + ''.join(f'\n       {t}: {w}' for t, w in zip(e['not_passed'], e['why'] or ['see the log'] * 9)))
    ran, bad = sum(e['ran'] for e in entries), sum(len(e['not_passed']) for e in entries)
    print(f'  {len(entries)} files, {ran} tests, {ran - bad} passed, {bad} not passed', flush=True)
    return all(e['exit'] == 0 and e['ran'] for e in entries)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('package', type=Path)
    ap.add_argument('--guard', type=Path)
    ap.add_argument('--logs', type=Path)
    a = ap.parse_args()
    sys.exit(0 if show(run(a.package.resolve(), a.guard and a.guard.resolve(), a.logs)) else 1)
