#!/usr/bin/env python3
"""shadow_tail_loop.py — watch for new screen folders and ingest into shadow decisions.

Checks every 2 minutes for screen_* folders newer than the cache_watermark
in state.json. Runs ingest_all when new folders are found, updates the
watermark, and prints a status line each cycle.
"""
import glob
import json
import os
import sys
import time
from datetime import datetime

SCREEN_DIR = "/home/ultron/pp_m1_out"
STATE_PATH = "/home/ultron/pp_shadow_out/state.json"
INTERVAL = 120  # 2 minutes
MAX_CYCLES = 60  # 2 hours total

# Ensure the repo root is on the path for imports
sys.path.insert(0, "/home/ultron/worktrees/pp-shadow")


def load_watermark():
    with open(STATE_PATH) as f:
        st = json.load(f)
    return st["cache_watermark"], st


def save_watermark(st, new_wm):
    st["cache_watermark"] = new_wm
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f, indent=2)
        f.write("\n")
    os.replace(tmp, STATE_PATH)


def find_new_folders(watermark):
    """Return screen_* folders whose mtime is strictly newer than watermark."""
    folders = sorted(glob.glob(os.path.join(SCREEN_DIR, "screen_*")))
    new = []
    for d in folders:
        if os.path.isdir(d) and os.stat(d).st_mtime > watermark:
            new.append(d)
    return new


def run_ingest(watermark):
    """Run cache_ingest.ingest_all and return (rows, new_watermark)."""
    from m1.shadow.cache_ingest import ingest_all
    rows, new_wm, _counts = ingest_all(watermark)
    return rows, new_wm


def ts_str():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S ET")


def main():
    print(f"[{ts_str()}] shadow_tail_loop starting — {MAX_CYCLES} cycles, {INTERVAL}s interval")
    print(f"[{ts_str()}] screen dir : {SCREEN_DIR}")
    print(f"[{ts_str()}] state file : {STATE_PATH}")
    print("-" * 80)

    for cycle in range(1, MAX_CYCLES + 1):
        try:
            watermark, st = load_watermark()
            new_folders = find_new_folders(watermark)

            if new_folders:
                names = [os.path.basename(f) for f in new_folders]
                print(f"[{ts_str()}] cycle {cycle:>3}/{MAX_CYCLES} | watermark {watermark:.2f} | "
                      f"NEW: {len(new_folders)} folder(s): {', '.join(names)}")
                rows, new_wm = run_ingest(watermark)
                if new_wm > watermark:
                    save_watermark(st, new_wm)
                print(f"[{ts_str()}]   => ingested {len(rows)} row(s), "
                      f"watermark {watermark:.2f} -> {new_wm:.2f}")
            else:
                print(f"[{ts_str()}] cycle {cycle:>3}/{MAX_CYCLES} | watermark {watermark:.2f} | "
                      f"no new folders")

        except Exception as e:
            print(f"[{ts_str()}] cycle {cycle:>3}/{MAX_CYCLES} | ERROR: {e}", file=sys.stderr)

        sys.stdout.flush()
        sys.stderr.flush()

        if cycle < MAX_CYCLES:
            time.sleep(INTERVAL)

    print("-" * 80)
    print(f"[{ts_str()}] shadow_tail_loop finished after {MAX_CYCLES} cycles")


if __name__ == "__main__":
    main()
