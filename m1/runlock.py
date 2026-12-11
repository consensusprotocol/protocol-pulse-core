"""THE RUN LOCK (the execution owner's order of 11 Dec 2026 12:55 ET, R1: a kept-alive banker beside the episodes).
One flock that every launch (m1/launch.py run, episode and hand, in the process that runs the build and the render)
holds for its whole life, and that the banker (m1/tools/banker.py) holds for each pass. Both bring the lock service up
and down (m1/launch.py start / restore) and both spend on the day's one ledger, so they never overlap: a bank pass
never starts while a launch holds the lock (it is skipped and asked again at the next tick), and a launch waits for a
running pass to end (at most WAIT_S, then it is refused before anything starts). The holder is written into the file
(pid, what, when) for the waiting side's message; the lock itself is the kernel's and ends with its process."""
import fcntl
import json
import os
import time

PATH = os.environ.get("PP_M1_RUN_LOCK") or "/home/ultron/pp_m1_out/run/M1_RUN.lock"
WAIT_S = 1800                    # a launch waits this long for a bank pass (a pass asks at most banker.MAX_CANDS cuts)
POLL_S = 10
_HELD = []                       # this process's held lock files: kept open for the process's whole life


def try_hold(what, path=None):
    """The lock now, or None when another process holds it. -> the open file (keep it open: closing it releases)."""
    path = path or PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.close()
        return None
    f.seek(0)
    f.truncate()
    f.write(json.dumps({"pid": os.getpid(), "what": what, "at": time.time()}))
    f.flush()
    return f


def holder(path=None):
    """What the file says about its holder (pid, what, at), or None."""
    try:
        with open(path or PATH) as f:
            got = json.load(f)
        return got if isinstance(got, dict) else None
    except (OSError, ValueError):
        return None


def hold(what, say=print, wait_s=None, path=None, clock=time.time, sleep=time.sleep, poll_s=None):
    """A launch's lock: wait while a bank pass holds it, at most wait_s. -> the open file (held for the process's
    life), or None when it was not free in time (the launch is then refused before anything starts)."""
    wait_s = WAIT_S if wait_s is None else wait_s
    end, told = clock() + wait_s, False
    while True:
        f = try_hold(what, path)
        if f is not None:
            _HELD.append(f)
            if told:
                say(f"  the run lock is ours now ({what})")
            return f
        if clock() >= end:
            return None
        if not told:
            say(f"  WAITING for the run lock {path or PATH}: held by {holder(path)} (a bank pass ends first; at most "
                f"{wait_s:.0f} s)")
            told = True
        sleep(POLL_S if poll_s is None else poll_s)


def release(f):
    """Give a held lock back (the banker, after its pass)."""
    if f is None:
        return
    try:
        fcntl.flock(f, fcntl.LOCK_UN)
    finally:
        f.close()
        if f in _HELD:
            _HELD.remove(f)
