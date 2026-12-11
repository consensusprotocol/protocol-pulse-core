#!/usr/bin/env python3
"""Attempt 14's enumeration, dry (the execution owner's order of 11 Dec 2026 11:15 ET, item 1): m1/lineups.py at each
window exactly as m1/launch.launch_episode runs it (--story-hours W --top 0 --json LJ --delivered <the episode's pins>,
in build_env's environment: lean_ops.env_builder + PP_WINDOW_H=W + the run's downloader first on PATH). Free: the
enumeration reads the pool and the stories; nothing is asked of any vendor.
  enumerate_dry.py OUT_DIR [W ...]"""
import json, os, subprocess, sys, time
REPO = "/home/ultron/worktrees/pp-m1"
sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean"), REPO]
os.chdir(REPO)
from m1 import launch as ML          # noqa: E402  (its own imports: lean_ops as LO, m1.episode as EP)
LO, EP = ML.LO, ML.EP


class Dry:
    dry = True                      # build_env(write=not o.dry): the shim is never rewritten here


out = sys.argv[1]
ws = [float(x) for x in sys.argv[2:]] or list(EP.WINDOWS)
os.makedirs(out, exist_ok=True)
pins = EP.delivered_pins(LO.DELIVERED, REPO)
p = LO.paths(ML.M1_RUN)
json.dump({"pins": pins, "at": time.time()}, open(os.path.join(out, "pins.json"), "w"), indent=1)
for w in ws:
    env = dict(os.environ, **ML.build_env(Dry(), p, "build212", w))
    lj = os.path.join(out, f"lineups_w{w:g}.json")
    t = time.time()
    with open(os.path.join(out, f"lineups_w{w:g}.log"), "w") as lf:
        rc = subprocess.run(["python3", "-B", "-u", "m1/lineups.py", "--story-hours", f"{w:g}", "--top", "0",
                             "--json", lj, "--delivered", *pins], env=env, cwd=REPO, stdout=lf,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=3600).returncode
    print(f"{w:g} h: exit {rc} in {time.time() - t:.0f} s -> {lj}", flush=True)
