#!/usr/bin/env python3
"""Mutation check for tests/test_nostr_og_feed.py, run in scratch copies (never the worktree).
usage: python3 -B mutate.py <worktree> <scratch_dir>
A control run (unmutated) must pass first; each mutation must make at least one test fail."""
import os
import shutil
import subprocess
import sys

WT, SCR = sys.argv[1], sys.argv[2]
W, R = "services/nostr_feed_worker.py", "services/nostr_nip05_resolver.py"
MUTATIONS = {
    "M1 reply filter removed": (W, 'if marker in ("", "root", "reply"):\n                return True', 'if False:\n                return True'),
    "M2 signature check removed": (W, "return PublicKeyXOnly(bytes.fromhex(pubkey)).verify(bytes.fromhex(sig), bytes.fromhex(event_id))", "return True"),
    "M3 author filter removed": (W, 'if event.get("pubkey") not in authors or _is_reply(event):', 'if _is_reply(event):'),
    "M4 REQ back to #t tags": (W, '"authors": list(authors),', '"#t": ["bitcoin"],'),
    "M5 eviction by arrival again": (W, "            if event.get(\"created_at\", 0) <= oldest.get(\"created_at\", 0):\n                return False\n            _events_cache.remove(oldest)\n", ""),
    "M6 resolver follows redirects": (R, "_OPENER = urllib.request.build_opener(_RefuseRedirect)", "_OPENER = urllib.request.build_opener()"),
    "M7 resolver takes any string": (R, "if not isinstance(value, str) or not _HEX_PUBKEY.fullmatch(value):", "if not isinstance(value, str):"),
    "M8 worker starts with no keys": (W, "    if not authors:\n        logger.warning(\"Nostr feed worker NOT started: no OG_ROSTER entry has a hex pubkey\")\n        return\n", ""),
    "M9 hash check removed": (W, "if hashlib.sha256(serial.encode(\"utf-8\")).hexdigest() != event_id:", "if False:"),
    "M10 cache write error escapes": (R, "    try:\n        _save_cache(cache)\n    except OSError as e:  # the lookup's answer stands; only its record is lost\n        logger.warning(\"NIP-05 cache not written (%s): %s\", CACHE_PATH, e)\n", "    _save_cache(cache)\n"),
    "M11 stats read outside lock": (W, "        # under the lock: a relay thread starting up adds its key to _relay_status\n        connected_count = sum(\n            1 for s in _relay_status.values() if s.get(\"connected\")\n        )\n", "    connected_count = sum(1 for s in _relay_status.values() if s.get(\"connected\"))\n"),
}


def fresh_copy(dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(os.path.join(dst, "tests"))
    shutil.copytree(os.path.join(WT, "services"), os.path.join(dst, "services"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy2(os.path.join(WT, "tests/test_nostr_og_feed.py"), os.path.join(dst, "tests"))
    os.makedirs(os.path.join(dst, "data"))


def run(dst):
    p = subprocess.run([sys.executable, "-B", "-m", "pytest", "tests/test_nostr_og_feed.py", "-q", "-rf",
                        "--tb=no", "-p", "no:cacheprovider"], cwd=dst, capture_output=True, text=True,
                       env={**os.environ, "COLUMNS": "2000"}, timeout=300)
    failed = [l.split(" - ")[0].replace("FAILED tests/test_nostr_og_feed.py::", "") for l in p.stdout.splitlines() if l.startswith("FAILED")]
    return p.returncode, p.stdout.strip().splitlines()[-1] if p.stdout.strip() else p.stderr[-300:], failed


dst = os.path.join(SCR, "mut_copy")
fresh_copy(dst)
rc, summary, failed = run(dst)
print(f"CONTROL (unmutated): rc={rc} {summary}")
if rc != 0:
    sys.exit("control failed: mutation results would be meaningless")
survivors = 0
for name, (path, old, new) in MUTATIONS.items():
    fresh_copy(dst)
    f = os.path.join(dst, path)
    src = open(f).read()
    assert src.count(old) == 1, f"{name}: target text found {src.count(old)} times"
    open(f, "w").write(src.replace(old, new))
    rc, summary, failed = run(dst)
    verdict = "KILLED" if rc != 0 else "SURVIVED"
    survivors += rc == 0
    print(f"{name:34s} {verdict:8s} {summary}  failing: {failed}")
shutil.rmtree(dst)
print(f"survivors: {survivors}")
