import subprocess
R = "/home/ultron/worktrees/pp-m1"
GLOB = 'for d in sorted(glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))):'
MUTS = [
 ("R1 the episode hands the ranking no evidence", "m1/launch.py",
  '"evidence": EP.recorded_evidence()}', '"evidence": {}}'),
 ("R2 recorded_evidence skips the bank's screen_ folders", "m1/episode.py",
  'if until else None\n    ' + GLOB, 'if until else None\n    ' + GLOB.replace(' + glob.glob(os.path.join(root, "screen_*"))', '')),
 ("R3 evidence_score counts nothing", "m1/editor.py",
  "        score += len(got)\n    return score", "        score += 0\n    return score"),
 ("R4 the router never serves its record live", "pipeline/providers.py",
  'if self.record_dir and not role.startswith("probe87:") else None      # ruling 87: a probe is live\n            if path and os.path.exists(path):',
  'if self.record_dir and not role.startswith("probe87:") else None      # ruling 87: a probe is live\n            if False and path and os.path.exists(path):'),
 ("R5 the screen's seeded caches skip the bank's folders", "m1/seal_manifest.py",
  '    ds = glob.glob(os.path.join(root, "seal_*")) + glob.glob(os.path.join(root, "screen_*"))',
  '    ds = glob.glob(os.path.join(root, "seal_*"))'),
 ("R6 the ranking ignores the evidence in its order", "m1/editor.py",
  "                               -best.get(st, 0),", "                               0,"),
]
for name, f, a, b in MUTS:
    src = open(f"{R}/{f}").read()
    if src.count(a) != 1:
        print(f"{name}: INVALID (pattern found {src.count(a)} times)"); continue
    open(f"{R}/{f}", "w").write(src.replace(a, b))
    try:
        r = subprocess.run(["timeout", "300", "python3", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "tests/m1/test_m1_bank_reuse.py"], cwd=R, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["?"])[-1]
        print(f"{name}: {'KILLED' if r.returncode != 0 else 'SURVIVED'} ({last})")
    finally:
        subprocess.run(["git", "checkout", "--", f], cwd=R, check=True)
print("clean:", subprocess.run(["git", "status", "--short", "m1/", "pipeline/providers.py"], cwd=R, capture_output=True, text=True).stdout.strip() or "yes")
