#!/usr/bin/env python3
"""May a release step start now? Prints the site's refresh windows and the disk, then GO or STOP. Reads only.

  python3 -I rb0_check.py [MINUTES]     exit 0: GO, exit 1: STOP. MINUTES: how long it must stay free, 5 if not given

Timing (coordination record 0074): every 30 minutes after its start the site refreshes its podcast feeds inside its own process and
answers slowly for about five minutes. So leave it alone from 30 to 40 minutes after its start, and in the same ten minutes of each
later half hour. The windows move with every restart; they are computed here from the start time that systemd reports now.
A stopped site has no refresh to wait for (runbook RB-5, record 0077): the timing line does not apply, only the disk line counts.
Disk (record 0073): stop below 50 GB free, or when more than 10 GB went in the last 6 hours. The earlier value comes from the health
scan, which writes one every 15 minutes. Only that number is read from its log; nothing else of the log is printed.
What cannot be read counts as STOP.
"""
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UNIT, HOME = "ppweb26.service", "/home/ultron"
SCAN_LOG = HOME + "/protocol_pulse/logs/watchdog_llm.log"
PERIOD, LENGTH = timedelta(minutes=30), timedelta(minutes=10)
MIN_FREE_GB, MAX_LOST_GB, SPAN, NEAR = 50, 10, timedelta(hours=6), timedelta(minutes=20)
READING = re.compile(rb"(?m)^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ \[WATCHDOG\] INFO: Health: [^\n]* disk=(\d+)GB ")


def windows(start, now, count=4):
    """The refresh windows that are open now or still to come."""
    n = max(1, (now - start - LENGTH) // PERIOD)
    out = []
    while len(out) < count:
        a = start + n * PERIOD
        if now < a + LENGTH:
            out.append((a, a + LENGTH))
        n += 1
    return out


def timing(start, now, minutes=5):
    """(may start, why). It must stay free for that many minutes."""
    a, b = windows(start, now, 1)[0]
    clock = lambda t: t.astimezone(ET).strftime("%H:%M:%S")
    if a <= now:
        return False, "inside a refresh window until %s" % clock(b)
    if a - now < timedelta(minutes=minutes):
        return False, "the next window starts at %s, less than %d minutes from now" % (clock(a), minutes)
    return True, "free until %s" % clock(a)


def disk(free_gb, readings, now):
    """(may start, why). readings: (time, GiB) as the health scan writes them; the one closest to 6 hours ago counts."""
    if free_gb < MIN_FREE_GB:
        return False, "%.0f GB free, less than %d" % (free_gb, MIN_FREE_GB)
    then = min(readings, key=lambda r: abs(r[0] - (now - SPAN)), default=None)
    if then is None or abs(then[0] - (now - SPAN)) > NEAR:
        return False, "%.0f GB free, but no reading from 6 hours ago; compare by hand" % free_gb
    lost = then[1] * 1.073741824 - free_gb
    text = "%.0f GB free; %.0f GB at %s" % (free_gb, then[1] * 1.073741824, then[0].astimezone(ET).strftime("%H:%M"))
    return (False, text + ", more than %d GB lost" % MAX_LOST_GB) if lost > MAX_LOST_GB else (True, text)


def scan(path=SCAN_LOG, tail=5_000_000):  # about ten days of readings
    with open(path, "rb") as f:
        f.seek(max(0, os.fstat(f.fileno()).st_size - tail))
        return [(datetime.strptime(t.decode(), "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET), int(g)) for t, g in READING.findall(f.read())]


def started():
    """When the running site started. None if it is stopped: the service is known, inactive or failed, and has no process."""
    env = dict(os.environ, XDG_RUNTIME_DIR="/run/user/%d" % os.getuid())
    out = subprocess.run(["/usr/bin/systemctl", "--user", "show", UNIT, "--timestamp=us+utc", "--property=LoadState,ActiveState,MainPID,ActiveEnterTimestamp"],
                         env=env, capture_output=True, text=True, timeout=20).stdout
    u = dict(x.split("=", 1) for x in out.splitlines() if "=" in x)
    load, state = u.get("LoadState") or "unknown", u.get("ActiveState") or "unknown"
    if load == "loaded" and state in ("inactive", "failed") and u.get("MainPID") == "0":
        return None
    if state != "active":
        raise ValueError("the service is %s, %s" % (state, load))
    return datetime.strptime(u["ActiveEnterTimestamp"].split(" ", 1)[1], "%Y-%m-%d %H:%M:%S.%f UTC").replace(tzinfo=timezone.utc)


def main(minutes=5):
    now, good = datetime.now(timezone.utc), []
    print("Now %s ET" % now.astimezone(ET).strftime("%Y-%m-%d %H:%M:%S"))
    try:
        start = started()
        if start is None:
            good.append((None, "the site is stopped, so only the disk line counts. That is for RB-5; every other step needs a running site"))
        else:
            print("Site started %s ET. Leave it alone: %s" % (start.astimezone(ET).strftime("%Y-%m-%d %H:%M:%S"),
                  ", ".join("%s to %s" % tuple(t.astimezone(ET).strftime("%H:%M:%S") for t in w) for w in windows(start, now))))
            good.append(timing(start, now, minutes))
    except Exception as e:
        good.append((False, "start time not readable: %s" % e))
    try:
        good.append(disk(shutil.disk_usage(HOME).free / 1e9, scan(), now))
    except Exception as e:
        good.append((False, "disk not readable: %s" % type(e).__name__))
    for name, (ok, why) in zip(("Timing", "Disk"), good):
        print("%-7s%s  %s" % (name, {True: "ok  ", False: "STOP", None: "n/a "}[ok], why))
    go = all(ok is not False for ok, _ in good)
    print("GO" if go else "STOP")
    return 0 if go else 1


if __name__ == "__main__":
    sys.exit(main(*map(int, sys.argv[1:2])))
