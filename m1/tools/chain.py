#!/usr/bin/env python3
"""R5, THE CHAIN (the execution owner's order of 11 Dec 2026 12:55 ET: "Tonight right after 21:10 ET: attempt 14; when
one delivers, the next starts at once on a different story, until three in a row are delivered or the day's room is
short (then right after the next 21:10)"). Each attempt is the ordinary `m1/launch.py episode` (detached, its own run
lock, every gate, the seal and the label as before); the chain only waits for it to end and reads its outcome from its
EPISODE.json:
- DELIVERED: the next attempt at once (build + 1, episode + 1). A delivered story and its clips are never offered
  again (episode.delivered_stories / delivered_pins), so the next one is on a different story;
- three delivered in a row (counting --delivered-before): the chain ends;
- anything else (an editorial abstention, an infrastructure failure, a refused launch): the chain ends and says why;
- the day's room short of what an episode needs under rule G (launch.FINISH_USD from the screen on: $2.90): it waits
  for the next spend day (21:10 ET) and goes on.
- NO MATERIAL, NO ATTEMPT (the execution owner, 12:45 ET: "if the short list is still empty at 20:30 ET, HOLD attempt 14
  (do not spend it on an empty pool)"): before each launch, the episode's own enumeration at every window (free) and
  both short lists, the bank route's (launch.bank_lineups, editor.ranked_candidates) and the walk's; when both are
  empty at every window the chain HOLDS and looks again after HOLD_S (the banker's tick), launching the moment
  either holds a line-up.
  python3 -B m1/tools/chain.py --build-no 212 --episode-no 1 [--delivered-before 0]"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for _p in (REPO, os.path.join(REPO, "pipeline")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
OUT = os.environ.get("PP_CHAIN_HOME") or "/home/ultron/pp_m1_out/chain"
EP_ROOT = "/home/ultron/pp_m1_out/episodes"
CAP_USD = 5.00
NEED_USD = 2.90            # launch.FINISH_USD from the screen on (rule G): what one episode must have room for ($2.90
#                            since 10 Dec 2026 03:30 ET, the screen's visual checks; the order quoted the earlier $2.45)
WANTED = 3                 # three in a row
POLL_S = 30
HOLD_S = 1200              # a hold looks again after the banker's tick


def launch(build_no, episode_no):
    """The ordinary episode launch (detached) -> (pid or None, its log or the refusal's words)."""
    r = subprocess.run([sys.executable, "-B", "m1/launch.py", "episode", "--build-no", str(build_no), "--ceiling-usd",
                        f"{CAP_USD:.2f}", "--deadline-s", "10800", "--telegram", "--episode-no", str(episode_no)],
                       cwd=REPO, capture_output=True, text=True, timeout=600)
    pid = re.search(r"RUN DETACHED: pid (\d+)", r.stdout or "")
    log = re.search(r"LOG: (\S+)", r.stdout or "")
    if not pid:
        return None, ((r.stdout or "") + (r.stderr or "")).strip()[-600:]
    return int(pid.group(1)), log.group(1) if log else None


def wait(pid, sleep=time.sleep):
    while os.path.exists(f"/proc/{pid}"):
        sleep(POLL_S)


def outcome(build_no, root=None):
    """The attempt's own record: the newest episode_b<build>_*/EPISODE.json -> (outcome, stage, why, story)."""
    found = sorted(glob.glob(os.path.join(root or EP_ROOT, f"episode_b{build_no}_*", "EPISODE.json")))
    if not found:
        return None, None, "no EPISODE.json for this build", None
    with open(found[-1]) as f:
        ep = json.load(f)
    return ep.get("outcome"), ep.get("stage"), ep.get("why"), ep.get("story")


def room(now):
    import spend_ceiling as SC
    try:
        p = SC.peek(path=SC.ledger_path(now))
    except Exception:                                   # noqa: BLE001  an unreadable ledger: no room known
        return 0.0
    if not p.get("exists"):
        return CAP_USD                                  # a new spend day not opened yet: the whole cap
    return round(CAP_USD - float(p.get("spent") or 0) - float(p.get("held") or 0), 6)


def material(say=print):
    """Both short lists at every window, read exactly as the episode reads them (free) -> (any line-up to screen,
    {window: [bank short list, walk short list]})."""
    from m1 import bankfile as BF
    from m1 import editor as ED
    from m1 import episode as EP
    from m1 import launch as ML
    from m1.tools import bank_targets as BT
    d = os.path.join(OUT, f"material_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}")
    os.makedirs(d, exist_ok=True)
    lus, pins = BT.enumerate_windows(d, EP.WINDOWS)
    refused = {"keys": [], "notes": [], "moments": EP.recorded_refusals(), "delivered": EP.delivered_stories(pins),
               "verdicts": EP.recorded_verdicts(), "evidence": EP.recorded_evidence()}
    now, bank, got = datetime.now(timezone.utc), BF.read(BF.PATH), {}
    for w, lu in lus:
        blu = ML.bank_lineups(lu, bank, now)
        got[f"{w:g}"] = [len(ED.ranked_candidates(blu, refused)[0]) if blu else 0,
                         len(ED.ranked_candidates(lu, refused)[0])]
    with open(os.path.join(d, "MATERIAL.json"), "w") as f:
        json.dump(got, f)
    return any(b or w_ for b, w_ in got.values()), got


def next_day(now):
    import spend_ceiling as SC
    return SC.day_start(now) + timedelta(days=1, minutes=2)


def run(build_no, episode_no, before=0, say=print, steps=None, clock=None, sleep=time.sleep):
    """The chain -> its record. steps (tests): {"launch", "wait", "outcome", "room", "next_day"} stubs."""
    st = steps or {}
    clock = clock or (lambda: datetime.now(timezone.utc))
    rec = {"started": clock().isoformat(timespec="seconds"), "attempts": [], "ended": None}
    in_row = before
    while True:
        r = (st.get("room") or room)(clock())
        if r < NEED_USD:
            t = (st.get("next_day") or next_day)(clock())
            say(f"the day's room ${r:.4f} is short of an episode's ${NEED_USD:.2f} (rule G): waiting for {t.isoformat()}")
            rec["attempts"].append({"waited_until": t.isoformat(), "room": r})
            while clock() < t:
                sleep(min(600, max(1.0, (t - clock()).total_seconds())))
            continue
        ok, got = (st.get("material") or material)()
        if not ok:
            t = clock() + timedelta(seconds=HOLD_S)
            say(f"HOLD: no short list at any window (bank, walk: {got}): no attempt is spent on an empty pool; "
                f"again at {t.isoformat(timespec='seconds')}")
            rec["attempts"].append({"held_at": clock().isoformat(timespec="seconds"), "material": got})
            while clock() < t:
                sleep(min(600, max(1.0, (t - clock()).total_seconds())))
            continue
        pid, log = (st.get("launch") or launch)(build_no, episode_no)
        a = {"build_no": build_no, "episode_no": episode_no, "pid": pid, "log": log,
             "at": clock().isoformat(timespec="seconds")}
        rec["attempts"].append(a)
        if pid is None:
            rec["ended"] = f"the launch of build {build_no} was refused: {log}"
            break
        say(f"build {build_no} (episode {episode_no}) runs: pid {pid}, log {log}")
        (st.get("wait") or wait)(pid)
        out, stage, why, story = (st.get("outcome") or outcome)(build_no)
        a.update(outcome=out, stage=stage, why=str(why)[:400], story=story)
        say(f"build {build_no}: {out} ({stage}): {str(why)[:200]}")
        if out != "DELIVERED":
            rec["ended"] = f"build {build_no} ended {out} at {stage}: the chain stops"
            break
        in_row += 1
        if in_row >= WANTED:
            rec["ended"] = f"{in_row} delivered in a row: the acceptance's three"
            break
        build_no, episode_no = build_no + 1, episode_no + 1
    say(f"THE CHAIN ENDS: {rec['ended']}")
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--build-no", type=int, required=True)
    ap.add_argument("--episode-no", type=int, required=True)
    ap.add_argument("--delivered-before", type=int, default=0)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    rec = run(a.build_no, a.episode_no, a.delivered_before)
    path = os.path.join(OUT, f"CHAIN_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json")
    with open(path, "w") as f:
        json.dump(rec, f, indent=1)
    print(f"the chain's record: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
