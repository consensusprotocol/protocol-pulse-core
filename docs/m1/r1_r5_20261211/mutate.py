#!/usr/bin/env python3
"""Mutations for R1, R2, R3 and R5 (the execution owner's order of 11 Dec 2026 12:55 ET, "tests and mutations for each").
Each mutation replaces one exact text in one committed file, runs the named tests (offline: every seam is a stub), and
is KILLED only when a test FAILS on an assertion (a file that no longer compiles earns no credit); the file is restored
with `git checkout --` after each. An unmutated control runs first and must pass.
  python3 -B docs/m1/r1_r5_20261211/mutate.py"""
import json
import os
import py_compile
import subprocess
import sys

REPO = "/home/ultron/worktrees/pp-m1"
T = {"banker": "tests/m1/test_m1_banker.py", "route": "tests/m1/test_m1_bank_route.py",
     "words": "tests/m1/test_m1_words.py", "chain": "tests/m1/test_m1_chain.py",
     "targets": "tests/m1/test_m1_bank_targets.py", "guard": "tests/m1/test_m1_release_tag_guard.py"}
M = [
    ("B1", "m1/tools/banker.py", "    if round(room - STEP_USD, 6) < keep:", "    if False:", "banker",
     "R1: the room an episode needs never checked"),
    ("B2", "m1/tools/banker.py", '        if r.get("kind") != "bank":\n            continue', '        if False:\n            continue',
     "banker", "R1: every record's dollars counted as the bank's"),
    ("B3", "m1/tools/banker.py", "    if lock is None:\n        rec[\"outcome\"] = f\"skipped: a launch holds the run lock",
     "    if False:\n        rec[\"outcome\"] = f\"skipped: a launch holds the run lock", "banker",
     "R1: a pass beside a launch"),
    ("B4", "m1/tools/banker.py", "        finally:\n            rec[\"restore_exit\"]", "        except ZeroDivisionError:\n            pass\n        if True:\n            rec[\"restore_exit\"]",
     "banker", "R1: the restore skipped when the bank breaks"),
    ("B5", "m1/bankfile.py", "            if t is not None and t <= now:", "            if False:", "banker",
     "R1: clips never expire"),
    ("B6", "m1/tools/bank_select.py", "    return (0 if c.get(\"stories\") else 1,", "    return (0,", "banker",
     "R1: a cut in a story not first"),
    ("B7", "m1/tools/banker.py", "        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)\n    except BlockingIOError:\n        f.close()\n        return None\n    f.seek(0)\n    f.truncate()\n    f.write(json.dumps({\"pid\": os.getpid(), \"at\": time.time()}))",
     "        fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)\n    except BlockingIOError:\n        f.close()\n        return None\n    f.seek(0)\n    f.truncate()\n    f.write(json.dumps({\"pid\": os.getpid(), \"at\": time.time()}))",
     "banker", "R1: two bankers at once"),
    ("B8", "m1/runlock.py", "    except BlockingIOError:\n        f.close()\n        return None", "    except BlockingIOError:\n        pass",
     "banker", "R1: the run lock taken while held"),
    ("R2a", "m1/launch.py", '    mine = [x for x in lu.get("lineups") or [] if x["ids"] and x["ids"][0] in hook and',
     '    mine = [x for x in lu.get("lineups") or [] if x["ids"] and x["ids"][0] in live and', "route",
     "R2: a clip banked only as a support opens"),
    ("R2b", "m1/launch.py", '            if BF.when(x.get("expires_at")) is None or BF.when(x.get("expires_at")) > now}',
     '            if True}', "route", "R2: expired clips used"),
    ("R2c", "m1/launch.py", "BANK_FIRST = True ", "BANK_FIRST = False ", "route", "R2: no bank route"),
    ("R2d", "m1/launch.py", '    br["outcome"] = "no bank line-up sealed: the walk follows"',
     '    return _ep_finish(o, ep, None)\n    br["outcome"] = "no bank line-up sealed: the walk follows"', "route",
     "R2: no walk after the bank"),
    ("R2e", "m1/launch.py", "            if words is None:\n                _infra(ep, \"the writer\"",
     "            if words is None:\n                words = {\"closing\": [\"x\"], \"editor\": {\"by\": \"x\", \"vendor\": \"x\", \"family\": \"x\"}}\n            if False:\n                _infra(ep, \"the writer\"",
     "route", "R2: a seal without words"),
    ("W1", "m1/writer.py", "    return bool(_tokens(title)) and all(any(w == s for s in it) for w in _tokens(title))",
     "    return True", "words", "R3: a fallback title that adds a word"),
    ("W2", "m1/writer.py", "ROUNDS = 2 ", "ROUNDS = 1 ", "words", "R3: no rewrite round"),
    ("W3", "m1/writer.py", "        retry = \"\" if rnd == 0 else RETRY.format(refused=\"\\n\".join(f'- \"{ln}\": {why}' for ln, why in refused),",
     "        retry = \"\" if rnd == 0 else RETRY.format(refused=\"\\n\".join(f'- \"{ln}\"' for ln, why in refused),",
     "words", "R3: the rewrite round not shown the reasons"),
    ("W4", "m1/writer.py", "            if not in_band(ln):", "            if False:", "words",
     "R3: a line outside 8-16 words judged"),
    ("W5", "m1/seal_manifest.py", "            if got.get(\"title_failed\") and t_n + 1 < len(titles):",
     "            if False:", "words", "R3: no title fallback"),
    ("W6", "m1/seal_manifest.py", "                            \"title_failed\": any(v.get(\"slot\") == \"title\" for v in fv)}",
     "                            \"title_failed\": True}", "words", "R3: a refused caption moves the title"),
    ("W7", "m1/writer.py", "    negatives = \"\\n\".join(f'- \"{ln}\" REFUSED: {why}' for ln, why in NEGATIVES)",
     "    negatives = \"\"", "words", "R3: the refusals of 208-211 not shown"),
    ("W8", "m1/writer.py", "MIN_CANDIDATES = 5 ", "MIN_CANDIDATES = 3 ", "words", "R3: fewer than five candidates"),
    ("C1", "m1/tools/chain.py", "        if out != \"DELIVERED\":", "        if False:", "chain",
     "R5: the chain goes on after a non-delivery"),
    ("C2", "m1/tools/chain.py", "        if r < NEED_USD:", "        if False:", "chain", "R5: no wait for the room"),
    ("C3", "m1/episode.py", "ACCEPTANCE_MAX_ATTEMPTS = 30 ", "ACCEPTANCE_MAX_ATTEMPTS = 15 ", "chain",
     "R5: the limit still 15"),
    ("T1", "m1/tools/bank_targets.py", '            if cid in cuts and ED.is_refused(cuts[cid], idx, "opener" if i == 0 else "clip", pred):',
     '            if False:', "targets", "R1: a line-up holding a refused clip targeted"),
    ("T2", "m1/tools/bank_targets.py", "                if not any(i in dead for i in x[\"ids\"]) and",
     "                if True and", "targets", "R1: a line-up with a dead clip targeted"),
    ("T3", "m1/tools/bank_targets.py", "        free.sort(key=lambda x: (sum(1 for i in x[\"ids\"] if i not in banked), x.get(\"rank\", 0)))",
     "        free.sort(key=lambda x: x.get(\"rank\", 0))", "targets", "R1: not the closest to whole first"),
    ("T4", "m1/tools/bank_targets.py", "        if c is None or skipped(c.get(\"channel\")):", "        if c is None:",
     "targets", "R1: a skipped channel's cut asked"),
    ("B9", "m1/tools/banker.py", "            if rc == 3:                                  # no line-up can become entirely banked: the fresh order",
     "            if True:                                  # no line-up can become entirely banked: the fresh order",
     "banker", "R1: the targets never asked first"),
    ("C4", "m1/tools/chain.py", "        if not ok:\n            t = clock() + timedelta(seconds=HOLD_S)",
     "        if False:\n            t = clock() + timedelta(seconds=HOLD_S)", "chain", "R5: an attempt spent on an empty pool"),
    ("BO1", "m1/launch.py", '        if BANK_ONLY["on"] and not o.dry:', '        if False:', "route",
     "14:30: a bank-only attempt walks"),
    ("BO2", "m1/launch.py", '            ok, room, need = _room_to_finish(o, "editor", BANK_FINISH_USD)',
     '            ok, room, need = _room_to_finish(o, "editor")', "route", "14:30: the bank route on the walk's rule G"),
    ("WC1", "m1/writer.py", "    return chain if room is None or room >= CHEAP_FIRST_BELOW_USD else chain[::-1]",
     "    return chain", "words", "14:30: the dear writer first at a low room"),
    ("G1", "m1/launch.py", "    return (bool(hit), f\"the release head", "    return (True, f\"the release head", "guard",
     "R4 5: an untagged divergence accepted"),
    ("G2", "m1/launch.py", '    if rc != 0 or kind.strip() != "tag":', '    if rc != 0:', "guard",
     "R4 5: a lightweight tag taken as approval"),
]


def run_tests(key):
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", T[key]], cwd=REPO, capture_output=True,
                       text=True, timeout=600)
    return r.returncode, (r.stdout + r.stderr)[-1200:]


def main():
    out = {"control": {}, "mutations": []}
    for k in T:
        rc, tail = run_tests(k)
        out["control"][k] = rc
        if rc != 0:
            print(f"CONTROL FAILS on {k}: {tail}")
            return 2
    for mid, f, old, new, key, what in M:
        path = os.path.join(REPO, f)
        s = open(path).read()
        if s.count(old) != 1:
            out["mutations"].append({"id": mid, "what": what, "result": f"NOT APPLIED (found {s.count(old)} times)"})
            print(mid, "NOT APPLIED", s.count(old))
            continue
        try:
            open(path, "w").write(s.replace(old, new))
            try:
                py_compile.compile(path, doraise=True)
            except py_compile.PyCompileError as e:
                out["mutations"].append({"id": mid, "what": what, "result": f"NO CREDIT: does not compile ({e})"})
                print(mid, "NO CREDIT (compile)")
                continue
            rc, tail = run_tests(key)
            killed = rc != 0 and ("AssertionError" in tail or "assert" in tail or "Error" in tail)
            out["mutations"].append({"id": mid, "file": f, "what": what, "tests": T[key],
                                     "result": "KILLED" if killed else "SURVIVED", "tail": tail[-400:]})
            print(mid, "KILLED" if killed else "SURVIVED", what)
        finally:
            subprocess.run(["git", "checkout", "--", f], cwd=REPO, check=True)
    with open(os.path.join(REPO, "docs", "m1", "r1_r5_20261211", "mutations.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    n = sum(m["result"] == "KILLED" for m in out["mutations"])
    print(f"{n} of {len(out['mutations'])} KILLED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
