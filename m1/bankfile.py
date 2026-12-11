"""THE BANK's file (docs/m1/bank/BANK.json), read and written under its own lock (the execution owner's order of 11 Dec
2026 12:55 ET, R1: "It writes BANK.json atomically and expires clips by the windows"). Light on purpose: no pipeline
import, so the banker's loop and the episode's bank route read it without loading the seal.
- locked(path): BANK.json.lock (flock) around every read-modify-write (m1/tools/bank.merge, expire);
- write(path, b): the whole file replaced at once (a temporary file, fsync, os.replace);
- expire(path, now): a banked clip at or past its expires_at moves to "expired" (kept, with expired_at);
- stock(b, now): the banked openers and supports published inside INSIDE_H hours, and their channels."""
import contextlib
import fcntl
import json
import os
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PATH = os.path.join(REPO, "docs", "m1", "bank", "BANK.json")
INSIDE_H = 48                    # R1's target stock is counted inside 48 h


@contextlib.contextmanager
def locked(path=None):
    path = path or PATH
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".lock", "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def read(path=None):
    try:
        with open(path or PATH) as f:
            b = json.load(f)
        return b if isinstance(b, dict) else {}
    except (OSError, ValueError):
        return {}


def write(path, b):
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w") as f:
        json.dump(b, f, indent=1, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def when(at):
    """An ISO time -> an aware datetime, or None."""
    try:
        t = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo is not None else None


def expire(path, now):
    """THE CLIPS EXPIRE BY THE WINDOWS: a banked clip whose expires_at (the widest window's last render clock, set by
    m1/tools/bank.expires when it was banked) is at or before `now` moves to "expired", kept whole with expired_at;
    nothing is deleted. -> the cuts moved."""
    path = path or PATH
    with locked(path):
        b = read(path)
        moved = []
        for cut, x in list((b.get("banked") or {}).items()):
            t = when(x.get("expires_at"))
            if t is not None and t <= now:
                b.setdefault("expired", {})[cut] = dict(b["banked"].pop(cut), expired_at=now.isoformat(timespec="seconds"))
                moved.append(cut)
        if moved:
            write(path, b)
        return moved


def usable(x, now, window_h):
    """Is a banked clip playable at a render clock `now` in a window of window_h hours: published inside the window and
    not past its own expiry?"""
    pub, ex = when(x.get("published_at")), when(x.get("expires_at"))
    if pub is None or pub < now - timedelta(hours=window_h):
        return False
    return ex is None or ex > now


def stock(b, now, inside_h=INSIDE_H):
    """The bank's stock at `now`: banked clips published inside inside_h hours and not expired -> {"openers",
    "supports", "channels": sorted, "cuts"}."""
    live = {c: x for c, x in (b.get("banked") or {}).items() if usable(x, now, inside_h)}
    return {"openers": sum("hook" in (x.get("roles") or []) for x in live.values()),
            "supports": sum("clip" in (x.get("roles") or []) for x in live.values()),
            "channels": sorted({x.get("channel") for x in live.values() if x.get("channel")}),
            "cuts": sorted(live)}
