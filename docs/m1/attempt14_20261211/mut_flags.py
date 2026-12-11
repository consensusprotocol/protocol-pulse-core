import subprocess, sys
R = "/home/ultron/worktrees/pp-m1"
MUTS = [
 ("F1 review_flags drops the visual check's", "m1/episode.py",
  "    for x in meaningful_flags(att) + ruling_flags(seal_dir) + visual_flags(pin):",
  "    for x in meaningful_flags(att) + ruling_flags(seal_dir):"),
 ("F2 the launch back to its old composition", "m1/launch.py",
  "    ep[\"flags\"] = EP.review_flags(att, ep.get(\"seal_dir\"), pin)",
  "    ep[\"flags\"] = EP.meaningful_flags(att) + EP.ruling_flags(ep.get(\"seal_dir\"))"),
 ("F3 a logo out of the 9:16 not listed", "m1/episode.py",
  "            if kind == \"burned_in\":\n                what",
  "            if kind == \"burned_in\" and crop != \"out\":\n                what"),
 ("F4 the clip's place off by one", "m1/episode.py",
  "        who = f\"{'The opener' if i == 0 else f'Clip {i}'}",
  "        who = f\"{'The opener' if i == 0 else f'Clip {i + 1}'}"),
 ("F5 each flag not once", "m1/episode.py",
  "        if x not in out:\n            out.append(x)\n    return out",
  "        out.append(x)\n    return out"),
]
for name, f, a, b in MUTS:
    src = open(f"{R}/{f}").read()
    if src.count(a) != 1:
        print(f"{name}: INVALID (pattern found {src.count(a)} times)"); continue
    open(f"{R}/{f}", "w").write(src.replace(a, b))
    try:
        r = subprocess.run(["timeout", "300", "python3", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "tests/m1/test_m1_review_flags.py"], cwd=R, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or ["?"])[-1]
        print(f"{name}: {'KILLED' if r.returncode != 0 else 'SURVIVED'} ({last})")
    finally:
        subprocess.run(["git", "checkout", "--", f], cwd=R, check=True)
print("clean:", subprocess.run(["git", "status", "--short", "m1/"], cwd=R, capture_output=True, text=True).stdout.strip() or "yes")
