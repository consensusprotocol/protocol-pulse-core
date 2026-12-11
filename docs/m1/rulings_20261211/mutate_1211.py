#!/usr/bin/env python3
"""Must-fail credit for the owner's rulings A, B, C of 11 Dec 2026 (the execution owner's order of 01:05 ET: "Tests and
mutations"). Each MUTATION breaks one guarded behaviour of the committed code in this worktree and must make its test
fail (KILLED). An unmutated control run of every selection must pass first. Each file is restored from its own saved
text after its run, and the tree is checked clean against HEAD at the end. Offline (the tests block sockets).
  python3 -B docs/m1/rulings_20261211/mutate_1211.py OUT.json"""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
OR_, SM, EP, LU, PR = "m1/owner_rulings.py", "m1/seal_manifest.py", "m1/episode.py", "m1/lineups.py", "pipeline/providers.py"
TA, TB, TC = "tests/m1/test_m1_ruling_a.py", "tests/m1/test_m1_lineups.py", "tests/m1/test_m1_ruling_c.py"
TS1, TS2 = "tests/m1/test_m1_refusal_scope.py", "tests/m1/test_m1_step_a_after.py"
MUTATIONS = [  # (id, what breaks, file, old, new, test selection)
    ("A1", "a word the ruling does not name passes (fail open)", OR_,
     'return "refused", f"{raw!r}: not a word the ruling names as understood without an earlier clip"',
     'return "ok", "fail open"', TA),
    ("A2", "a third-person pronoun passes", OR_,
     'return "refused", f"{raw!r}: a third-person pronoun with no antecedent (\\"it will\\", \\"they\\")"',
     'return "ok", "third person"', TA),
    ("A3", "a demonstrative passes", OR_,
     'return "refused", f"{raw!r}: a demonstrative with no antecedent (\\"this\\", \\"these folks\\")"',
     'return "ok", "demonstrative"', TA),
    ("A4", "an unnamed definite thing passes", OR_,
     'return "refused", f"{raw!r}: a definite thing the clip does not name inside it (\\"the proposal\\")"',
     'return "ok", "definite"', TA),
    ("A5", "time or self-reference is never seen", OR_,
     'return bool(DEIXIS & toks) or any(f" {p} " in low for p in DEIXIS_PHRASES)', 'return False', TA),
    ("A6", "any other code beside the two passes too (both guards)", OR_,
     'if not codes or set(codes) - CODES:', 'if not codes:', None),        # paired with A6b below (one mutation)
    ("A7", "a supporting clip is ruled like an opener", SM,
     'if role == "hook" and not (m.get("preceding") or {}).get("text") and a is not None:', 'if a is not None:', TA),
    ("A8", "the screen does not apply the ruling", SM,
     'if i == 0 and a is not None:             # THE OWNER\'S RULING A: the opener judged alone', 'if False:', TA),
    ("A9", "the second family on the opener is not ruled", SM,
     'if segs and segs[0]["moment_id"] not in two and f2.get(segs[0]["moment_id"]) and \\',
     'if False and segs and segs[0]["moment_id"] not in two and f2.get(segs[0]["moment_id"]) and \\', TA),
    ("A10", "a refusal from before the ruling keeps refusing (never asked again)", EP,
     'if entry.get("check") == "step A, first family" and not after and sc == "opener" and ruling_a != OR.RULING_A_ID:',
     'if False:', TS1),
    ("A11", "a refusal made under the ruling is dropped too", EP,
     'and sc == "opener" and ruling_a != OR.RULING_A_ID:', 'and sc == "opener":', TS1),
    ("A12", "a condition the clip itself says counts as the setting", OR_,
     'if n in _norm(clip_text):', 'if False:', TA),
    ("A13", "a condition on the claim (if / unless) counts as the setting", OR_,
     'if toks & CONDITION_MARKERS or any(f" {p} " in f" {n} " for p in CONDITION_PHRASES):', 'if False:', TA),
    ("B1", "the enumerator's floor back at 30 s", LU, 'LO_S = LINE_60_S   #', 'LO_S = 30.0   #', TB),
    ("B2", "the fillers' and the screen's floor at 30 s", EP, 'CLIPS_FLOOR_S = 36.7 ', 'CLIPS_FLOOR_S = 30.0 ', TB),
    ("B3", "the fillers' floor back to the owner's runtime floor less the tail", EP,
     'lo = CLIPS_FLOOR_S                                    # supply exception',
     'lo = RUNTIME_FLOOR_S - float(lu.get("tail_s") or 0)  # supply exception', TB),
    ("C1", "a cost the vendor did not report clears the stop", PR,
     'if not self.spend_path or key is None or not _num(rep):', 'if not self.spend_path or key is None or rep is None:',
     TC),
    ("C2", "something still held does not keep the stop", PR,
     'if st.get("key") != key or held_now > 0 or held is None', 'if st.get("key") != key or held is None', TC),
    ("C3", "a stop of another cause or another call clears", PR,
     'if st.get("key") != key or held_now > 0 or held is None', 'if held_now > 0 or held is None', TC),
    ("C4", "a bill above its reservation clears the stop", PR,
     'or held is None or float(rep) > float(held) + 1e-9:', 'or held is None:', TC),
    ("C5", "the late answer never clears the stop (the ruling not applied)", PR,
     'self._clear_after_late(ab, usage, held)              # THE OWNER\'S RULING C (11 Dec 2026)', 'pass', TC),
]
PAIRED = {"A6": ('if CI.a_failures(ruled):                     # nothing else may refuse it: the ruling covers these two '
                  'codes only', 'if False:', TA)}


def pytest(sel):
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", sel], cwd=REPO, capture_output=True,
                       text=True, timeout=600)
    return r.returncode, (r.stdout.strip().splitlines() or [""])[-1]


def main():
    out_path = sys.argv[1]
    sels = sorted({m[5] for m in MUTATIONS if m[5]} | {TS2, TA})
    control = {s: pytest(s) for s in sels}
    res = {"control": {s: {"rc": rc, "last": last} for s, (rc, last) in control.items()}, "mutations": []}
    if any(rc != 0 for rc, _ in control.values()):
        print("CONTROL FAILED: no mutation is credited", control)
        json.dump(res, open(out_path, "w"), indent=1)
        sys.exit(2)
    for mid, what, f, old, new, sel in MUTATIONS:
        path = os.path.join(REPO, f)
        orig = open(path).read()
        assert orig.count(old) == 1, (mid, old[:60])
        text = orig.replace(old, new)
        if mid in PAIRED:                                   # one mutation across two places in the same file
            old2, new2, sel = PAIRED[mid]
            assert text.count(old2) == 1, (mid, old2)
            text = text.replace(old2, new2)
        open(path, "w").write(text)
        try:
            compile(text, path, "exec")                     # a mutation that breaks the syntax is no credit
            rc, last = pytest(sel)
        except SyntaxError as e:
            rc, last = 0, f"NOT CREDITED: the mutated file does not compile ({e})"
        finally:
            open(path, "w").write(orig)
        verdict = "KILLED" if rc != 0 else "SURVIVED"
        print(f"{mid} {verdict}: {what} ({sel}: {last})", flush=True)
        res["mutations"].append({"id": mid, "what": what, "file": f, "test": sel, "rc": rc, "last": last,
                                 "verdict": verdict})
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", OR_, SM, EP, LU, PR], cwd=REPO).returncode == 0
    res["tree_clean_after"] = clean
    json.dump(res, open(out_path, "w"), indent=1)
    k = sum(m["verdict"] == "KILLED" for m in res["mutations"])
    print(f"{k} of {len(res['mutations'])} KILLED; the files as committed after: {clean}")


if __name__ == "__main__":
    main()
