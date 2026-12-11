#!/usr/bin/env python3
"""THE BANKER (the execution owner's order of 11 Dec 2026 12:55 ET, R1: "THE BANK RUNS ALL DAY (the biggest lever)").
A kept-alive loop (tmux pipeline_pp_bank; ONE instance by flock; a heartbeat in the house format) that every PASS_S
(20 min) takes the pool's new sentence-ready cuts and banks them:
- THE CUTS: the live pool (docs/m1/hand_20261210/pool_now.py, free), then FIRST m1/tools/bank_targets.py (the
  never-asked clips of the line-ups that can become ENTIRELY banked, 24 h, then 48 h, then 72 h: what the episode's
  bank route needs), and only when no line-up can, m1/tools/bank_select.py --order fresh (a cut in a story first,
  then the newest, then the best recorded evidence); every cut already banked, refused or expired left out, the
  channels whose crop failed skipped, at most MAX_CANDS a pass;
- THE CHECKS: m1/tools/bank.py, unchanged: every per-clip check cheapest first, a clip stopped at its first refusal,
  the passers banked (BANK.json, merged under its own lock, written whole), the lock service up for the pass only
  (m1/launch.py start ... restore, the restore always);
- THE MONEY: its own daily budget in the SAME capped ledger (the spend day's every bank record summed: a hand bank run
  of the day counts too), DAY_BUDGET_USD a spend day unless BUDGET.json beside it sets the day lower, never letting the
  day's room fall under KEEP_USD (the $2.45 an episode needs under rule G); at its budget it stops paying for the day
  (its free work goes on: the pool, the expiry, the stock, the heartbeat);
- THE RUN LOCK (m1/runlock.py) shared with every launch: a pass never starts while a launch holds it, and a launch
  waits for a running pass to end;
- THE SHARED YOUTUBE PACE: every download of the pass goes through the run's yt-dlp shim (RUN/bin/.yt_pace).
TARGET STOCK at any hour: at least 4 openers and 12 supports inside 48 h on at least 6 channels (bankfile.stock).
THE CLIPS EXPIRE BY THE WINDOWS: every pass first moves the banked clips past their expiry to "expired" (kept).
STATUS: once an hour its own section of docs/m1/STATUS.md (between the BANKER markers; line 1 never touched): the
day's spend, the stock against the target, the last pass.
  python3 -B m1/tools/banker.py serve              # the loop (tmux pipeline_pp_bank)
  python3 -B m1/tools/banker.py once [--dry-run]   # one pass now (the same rules)
  python3 -B m1/tools/banker.py status             # the day's bank spend and the stock (free)"""
import argparse
import fcntl
import glob
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for _p in (REPO, os.path.join(REPO, "pipeline")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from m1 import bankfile as BF  # noqa: E402
from m1 import runlock as RL  # noqa: E402

OUT = "/home/ultron/pp_m1_out"
HOME = os.environ.get("PP_BANKER_HOME") or os.path.join(OUT, "bank")
RECORDS = os.environ.get("PP_BANKER_RECORDS") or OUT                # where bank.py writes its screen_* folders
M1_RUN = os.path.join(OUT, "run")
POOL_NOW = os.path.join(REPO, "docs", "m1", "hand_20261210", "pool_now.py")
SELECT = os.path.join(REPO, "m1", "tools", "bank_select.py")
TARGETS = os.path.join(REPO, "m1", "tools", "bank_targets.py")
STATUS = os.path.join(REPO, "docs", "m1", "STATUS.md")
PASS_S = 1200                       # every 20 min
DAY_BUDGET_USD = 1.20               # the order's daily budget (a spend day: 21:10 ET to 21:10 ET)
KEEP_USD = 2.90                     # the room an episode needs under rule G: launch.FINISH_USD from the screen on, $2.90
#   since 10 Dec 2026 03:30 ET (the screen's visual checks); the order's "$2.45" was the figure before them
CAP_USD = 5.00                      # the day's one cap (never raised here)
STEP_USD = 0.20                     # bank.STEP_USD: the most one paid step reserves
MAX_CANDS = 8                       # a pass asks at most this many cuts (a launch waits for a pass: runlock.WAIT_S)
TARGET = {"openers": 4, "supports": 12, "channels": 6}
SERVICE = "m1_bank"
HEARTBEAT_DIR = os.environ.get("PP_HEARTBEAT_DIR", "/tmp/pulse_heartbeats")
BEAT_S = 60
STATUS_EVERY_S = 3600
LOCK_SESSION = "pipeline_lean_lockcheck"
BEGIN = ("<!-- BANKER:BEGIN (m1/tools/banker.py rewrites this section once an hour: the execution owner's order of "
         "11 Dec 2026 12:55 ET, R1) -->")
END = "<!-- BANKER:END -->"
ET = None


def et(t):
    global ET
    if ET is None:
        from zoneinfo import ZoneInfo
        ET = ZoneInfo("America/New_York")
    return t.astimezone(ET).strftime("%H:%M ET")


def utcnow():
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------- the money -----------------------------------------
def day_window(now):
    """The spend day holding `now` (ruling 118: 21:10 ET to 21:10 ET) -> (start, end, "D<yyyymmdd>")."""
    import spend_ceiling as SC
    s = SC.day_start(now)
    return s, s + timedelta(days=1), f"D{s:%Y%m%d}"


def bank_spent(start, end, root=None):
    """The spend day's bank dollars from the records: every screen_* folder whose M1_RECORD.json is a bank run
    (kind "bank") with its clock inside [start, end): its bank_usd. -> (usd, [(folder, usd)])."""
    total, runs = 0.0, []
    for f in sorted(glob.glob(os.path.join(root or RECORDS, "screen_*", "M1_RECORD.json"))):
        try:
            with open(f) as fh:
                r = json.load(fh)
        except (OSError, ValueError):
            continue
        if r.get("kind") != "bank":
            continue
        t = BF.when(r.get("now"))
        if t is None or not start <= t < end:
            continue
        usd = float(r.get("bank_usd") or 0.0)
        total += usd
        runs.append((os.path.basename(os.path.dirname(f)), round(usd, 6)))
    return round(total, 6), runs


def budget_for(day, path=None):
    """(budget_usd, keep_usd, why, since) for the spend day: BUDGET.json's "days"[day] when set, else its "default",
    else the order's ($1.20, $2.45). A budget is never above DAY_BUDGET_USD (the order's). "since" (an ISO time, or
    None): the bank's spend counts from then (a budget an order granted part-way through a day, on top of what the
    bank spent before it)."""
    try:
        with open(path or os.path.join(HOME, "BUDGET.json")) as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    got = ((cfg.get("days") or {}).get(day) or cfg.get("default") or {})
    budget = min(float(got.get("budget_usd", DAY_BUDGET_USD)), DAY_BUDGET_USD)
    keep = float(got.get("keep_usd", KEEP_USD))
    return (round(budget, 4), round(keep, 4), got.get("why") or "the order's daily budget and rule G's room",
            BF.when(got.get("since")))


def money_gate(spent_today, budget, keep, peek):
    """May a pass pay, and up to what? -> (the pass's budget in USD, None) or (None, why not). The day's room is the
    cap less everything spent and held on the day's one ledger."""
    if not peek.get("exists"):
        return None, "the spend day's ledger is not opened yet (the pass's start opens it)"
    if peek.get("stop"):
        return None, f"the day's ledger is stopped: {peek['stop']}"
    left = round(budget - spent_today, 6)
    if round(left, 6) < STEP_USD:
        return None, f"the day's bank budget is spent: ${spent_today:.4f} of ${budget:.2f}"
    room = round(CAP_USD - float(peek.get("spent") or 0) - float(peek.get("held") or 0), 6)
    if round(room - STEP_USD, 6) < keep:
        return None, f"the day's room ${room:.4f} would fall under the ${keep:.2f} kept (rule G: an episode's need)"
    return left, None


def ledger_peek(now):
    import spend_ceiling as SC
    try:
        return SC.peek(path=SC.ledger_path(now))
    except Exception as e:                                  # noqa: BLE001  an unreadable ledger: no pass pays
        return {"exists": False, "stop": f"the ledger cannot be read: {type(e).__name__}: {e}"}


# ---------------------------------------------------------------- the cuts ------------------------------------------
def wants(st):
    """The pass's selection from the stock: the role the stock lacks first, the channels it lacks first ->
    (openers, supports, stock_channels or None)."""
    short_open = st["openers"] < TARGET["openers"]
    short_sup = st["supports"] < TARGET["supports"]
    if short_open and not short_sup:
        n_open, n_sup = 5, 3
    elif short_sup and not short_open:
        n_open, n_sup = 2, 6
    else:
        n_open, n_sup = 4, 4
    chans = st["channels"] if len(st["channels"]) < TARGET["channels"] else None
    return n_open, n_sup, chans


def stage_env(run_name, base=None):
    """The build stage's environment for bank.py, exactly as the hand route's stage_env.sh (and m1/launch.build_env)
    make it: the ceiling on, booked on the day's one ledger under the $5.00 cap, the 72 h window, the run's downloader
    (its yt-dlp shim, the shared pace) first on PATH."""
    env = dict(base if base is not None else os.environ)
    env.update(PP_SPEND_CEILING="1", PP_SPEND_RUN=run_name,
               PYTHONPATH=os.path.join(REPO, "tests", "package", "lean", "ceiling_site"), PP_OVERSHOOT_POLICY="1",
               PP_LOCK_PRECHECK_RESULTS=os.path.join(M1_RUN, "lock_precheck", "results"),
               PP_SCORER_VERDICTS=os.path.join(M1_RUN, "stand_alone_scorer", "verdicts", "latest.json"),
               PP_SPEND_CAP_USD=f"{CAP_USD:.2f}", PP_WINDOW_H="72", PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1",
               PATH=os.path.join(M1_RUN, "bin") + os.pathsep + env.get("PATH", ""))
    return env


def run(cmd, env, timeout, log):
    """One step of the pass, its output appended to the pass's log -> exit code (124 on its timeout)."""
    with open(log, "a") as f:
        f.write(f"=== {utcnow().isoformat(timespec='seconds')} {' '.join(cmd)}\n")
        f.flush()
        try:
            return subprocess.run(cmd, env=env, cwd=REPO, stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                                  stdin=subprocess.DEVNULL).returncode
        except subprocess.TimeoutExpired:
            f.write(f"=== TIMEOUT after {timeout} s\n")
            return 124


def tmux_up(session):
    return subprocess.run(["tmux", "has-session", "-t", f"={session}"], capture_output=True).returncode == 0


def latest_bank_record(since, root=None):
    """The bank run this pass wrote: the newest screen_* folder whose M1_RECORD.json is kind bank with now >= since."""
    best = None
    for f in glob.glob(os.path.join(root or RECORDS, "screen_*", "M1_RECORD.json")):
        try:
            with open(f) as fh:
                r = json.load(fh)
        except (OSError, ValueError):
            continue
        t = BF.when(r.get("now"))
        if r.get("kind") == "bank" and t is not None and t >= since and (best is None or t > best[0]):
            best = (t, os.path.dirname(f), r)
    return best


# ---------------------------------------------------------------- one pass ------------------------------------------
def one_pass(say, dry=False, cands_file=None, now=None, steps=None):
    """ONE PASS under every rule above -> its record. steps (tests): {"pool", "select", "start", "bank", "restore"}
    callables replacing the subprocesses."""
    now = now or utcnow()
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    d = os.path.join(HOME, "passes", stamp)
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, "pass.log")
    rec = {"at": now.isoformat(timespec="seconds"), "dir": d, "outcome": None, "paid": False, "usd": 0.0}
    st = steps or {}
    lock = RL.try_hold(f"banker pass {stamp}")
    if lock is None:
        rec["outcome"] = f"skipped: a launch holds the run lock ({RL.holder()})"
        return rec
    try:
        rec["expired"] = (BF.expire(BF.PATH, now) if not dry else            # free: the clips past their windows
                          [c for c, x in (BF.read(BF.PATH).get("banked") or {}).items()
                           if BF.when(x.get("expires_at")) and BF.when(x.get("expires_at")) <= now])
        b = BF.read(BF.PATH)
        rec["stock"] = stock = BF.stock(b, now)
        start, end, day = day_window(now)
        budget, keep, why_b, since = budget_for(day)
        spent, runs = bank_spent(max(start, since) if since else start, end)
        rec["money"] = {"day": day, "bank_spent": spent, "budget": budget, "keep": keep, "basis": why_b,
                        "since": since.isoformat() if since else None, "runs_today": len(runs)}
        n_open, n_sup, chans = wants(stock)
        pool = os.path.join(d, "pool.json")
        cands = cands_file or os.path.join(d, "cands.json")
        if not cands_file:
            rc = (st["pool"] if "pool" in st else
                  lambda: run([sys.executable, "-B", POOL_NOW, pool, "72", "3"], dict(os.environ), 1200, log))()
            if rc != 0:
                rec["outcome"] = f"the pool read failed (exit {rc}; {log})"
                return rec
            tgt = [sys.executable, "-B", TARGETS, pool, cands, "--windows", "24,48,72", "--max", str(MAX_CANDS)]
            rc = (st["targets"] if "targets" in st else lambda: run(tgt, dict(os.environ), 2400, log))()
            rec["selection"] = ("line-up targets: the never-asked clips of the line-ups that can become entirely "
                                "banked (m1/tools/bank_targets.py)")
            if rc == 3:                                  # no line-up can become entirely banked: the fresh order
                rec["selection"] = "fresh: no line-up can become entirely banked (bank_select --order fresh)"
                sel = [sys.executable, "-B", SELECT, pool, cands, "--order", "fresh", "--max", str(MAX_CANDS),
                       "--openers", str(n_open), "--supports", str(n_sup)] + \
                    (["--stock-channels", ",".join(chans)] if chans is not None else [])
                rc = (st["select"] if "select" in st else lambda: run(sel, dict(os.environ), 600, log))()
            if rc != 0:
                rec["outcome"] = f"the selection failed (exit {rc}; {log})"
                return rec
        try:
            with open(cands) as f:
                picked = json.load(f)
        except (OSError, ValueError):
            picked = []
        rec["candidates"] = [{"id": c.get("id"), "channel": c.get("channel"), "roles": c.get("roles"),
                              "in_story": bool(c.get("stories"))} for c in picked]
        if not picked:
            rec["outcome"] = "nothing new to bank in the pool"
            return rec
        if not any("hook" in (c.get("roles") or []) for c in picked):
            rec["outcome"] = ("no opener candidate in the pool's new cuts: a support's lock request needs one (L-y 4), "
                              "so nothing is asked")
            return rec
        left, why = money_gate(spent, budget, keep, ledger_peek(now))
        if why and "not opened yet" not in why:
            rec["outcome"] = f"free pass: {why}"
            return rec
        if dry:
            rec["outcome"] = (f"DRY RUN: would bank {len(picked)} cut(s) with a budget of "
                              f"${(left if left is not None else min(budget - spent, budget)):.4f}, keeping ${keep:.2f}")
            return rec
        if tmux_up(LOCK_SESSION):
            rec["outcome"] = "skipped: the lock service is already up (another run's)"
            return rec
        env72 = dict(os.environ, PP_WINDOW_H="72")
        try:
            rc = (st["start"] if "start" in st else
                  lambda: run([sys.executable, "-B", "m1/launch.py", "start", "--ceiling-usd", f"{CAP_USD:.2f}"],
                              env72, 900, log))()
            if rc != 0 or not (st.get("up") or tmux_up)(LOCK_SESSION):
                rec["outcome"] = f"the lock service did not come up (start exit {rc}): nothing asked"
                return rec
            left, why = money_gate(spent, budget, keep, ledger_peek(utcnow()))     # the ledger is open now
            if why:
                rec["outcome"] = f"free pass: {why}"
                return rec
            rec["paid"] = True
            rc = (st["bank"] if "bank" in st else
                  lambda: run([sys.executable, "-B", "m1/tools/bank.py", cands, "--budget-usd", f"{left:.4f}",
                               "--keep-usd", f"{keep:.2f}"], stage_env(f"bank_{stamp}"), 2700, log))()
            rec["bank_exit"] = rc
        finally:
            rec["restore_exit"] = (st["restore"] if "restore" in st else
                                   lambda: run([sys.executable, "-B", "m1/launch.py", "restore"], env72, 900, log))()
        got = latest_bank_record(now)
        if got:
            _t, folder, r = got
            cs = ((r.get("run") or {}).get("candidates") or {}).values()
            rec.update(record=folder, usd=float(r.get("bank_usd") or 0.0),
                       counts={s: sum(1 for c in cs if c.get("status") == s)
                               for s in ("PASS", "FAIL", "UNMEASURED", "NOT_ASKED")})
        rec["outcome"] = (f"banked {rec.get('counts', {}).get('PASS', 0)}, refused {rec.get('counts', {}).get('FAIL', 0)}"
                          f", unmeasured {rec.get('counts', {}).get('UNMEASURED', 0)}, not asked "
                          f"{rec.get('counts', {}).get('NOT_ASKED', 0)}; ${rec['usd']:.4f} (bank exit "
                          f"{rec.get('bank_exit')}, restore exit {rec.get('restore_exit')})")
        rec["stock_after"] = BF.stock(BF.read(BF.PATH), utcnow())
        return rec
    finally:
        RL.release(lock)
        with open(os.path.join(d, "PASS.json"), "w") as f:
            json.dump(rec, f, indent=1, default=str)


# ---------------------------------------------------------------- STATUS, heartbeat ---------------------------------
def section(state, now):
    st, m = state.get("stock") or {}, state.get("money") or {}
    last = state.get("last") or {}
    short = [f"{k} {len(st.get(k) or []) if k == 'channels' else st.get(k, 0)} of {v}" for k, v in TARGET.items()
             if (len(st.get(k) or []) if k == "channels" else st.get(k, 0)) < v]
    return "\n".join([
        BEGIN,
        f"## THE BANKER (R1: m1/tools/banker.py in tmux pipeline_pp_bank; this section written {et(now)})",
        f"- THE MONEY, spend day {m.get('day')}: the bank ${float(m.get('bank_spent') or 0):.4f} of its "
        f"${float(m.get('budget') or 0):.2f}, keeping ${float(m.get('keep') or 0):.2f} of the day's room "
        f"({m.get('basis')}).",
        f"- THE STOCK inside 48 h: {st.get('openers', 0)} openers, {st.get('supports', 0)} supports on "
        f"{len(st.get('channels') or [])} channels (target 4 / 12 / 6): "
        + ("MET." if not short else "SHORT: " + "; ".join(short) + "."),
        f"- THE LAST PASS ({last.get('at', '-')}): {last.get('outcome')}",
        f"- Passes since the banker started: {state.get('passes', 0)} ({state.get('paid', 0)} paid). Next pass about "
        f"{state.get('next') or '-'}.",
        END])


def put_section(text, block):
    """The BANKER section replaced, or put right after line 1 (line 1 is never touched)."""
    if BEGIN in text and END in text:
        a = text.index(BEGIN)
        z = text.index(END, a) + len(END)
        return text[:a] + block + text[z:]
    first, _, rest = text.partition("\n")
    return first + "\n" + block + "\n" + rest


def write_status(state, now, path=None):
    path = path or STATUS
    with open(path) as f:
        text = f.read()
    new = put_section(text, section(state, now))
    if new != text:
        tmp = f"{path}.banker{os.getpid()}"
        with open(tmp, "w") as f:
            f.write(new)
        os.replace(tmp, path)


class Heartbeat:
    """The house heartbeat (production pipeline/heartbeat.py's format: {service, pid, at, pass_at, passes, info} in
    HEARTBEAT_DIR/<service>.json, refreshed every BEAT_S from a daemon thread), so the alarms read it like the others."""

    def __init__(self, service=SERVICE, d=None):
        self.service, self.d = service, d or HEARTBEAT_DIR
        self.state = {"pass_at": None, "passes": 0, "info": {}}
        self.lk = threading.Lock()

    def write(self, now=None):
        with self.lk:
            rec = {"service": self.service, "pid": os.getpid(), "at": time.time() if now is None else now, **self.state}
        try:
            os.makedirs(self.d, exist_ok=True)
            tmp = os.path.join(self.d, f"{self.service}.json.tmp{os.getpid()}")
            with open(tmp, "w") as f:
                json.dump(rec, f, default=str)
            os.replace(tmp, os.path.join(self.d, f"{self.service}.json"))
        except OSError as e:
            print(f"heartbeat {self.service}: {e} (the banker goes on)", flush=True)
        return rec

    def mark_pass(self, **info):
        with self.lk:
            self.state.update(pass_at=time.time(), passes=self.state["passes"] + 1, info=info)
        return self.write()

    def start(self, stop):
        self.write()

        def loop():
            while not stop.wait(BEAT_S):
                self.write()
        threading.Thread(target=loop, name=f"heartbeat-{self.service}", daemon=True).start()


def single(path=None):
    """ONE banker: its own flock, held for the process's life -> the open file, or None when another banker runs."""
    path = path or os.path.join(HOME, "BANKER.lock")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    f = open(path, "a+")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        f.close()
        return None
    f.seek(0)
    f.truncate()
    f.write(json.dumps({"pid": os.getpid(), "at": time.time()}))
    f.flush()
    return f


def serve(say=print, passes=None, sleep=None, clock=None):
    me = single()
    if me is None:
        say("REFUSED: another banker runs (its lock is held)")
        return 3
    stop = threading.Event()
    hb = Heartbeat()
    hb.start(stop)
    state = {"passes": 0, "paid": 0, "started": utcnow().isoformat(timespec="seconds")}
    last_status, n = 0.0, 0
    clock, sleep = clock or time.time, sleep or time.sleep
    try:
        while passes is None or n < passes:
            n += 1
            t0 = clock()
            try:
                rec = one_pass(say)
            except Exception as e:                          # noqa: BLE001  a pass's own defect never ends the banker
                rec = {"at": utcnow().isoformat(timespec="seconds"), "outcome": f"the pass failed: "
                       f"{type(e).__name__}: {str(e)[:300]}", "paid": False}
            state.update(passes=state["passes"] + 1, paid=state["paid"] + int(bool(rec.get("paid"))), last=rec,
                         stock=rec.get("stock_after") or rec.get("stock") or state.get("stock"),
                         money=rec.get("money") or state.get("money"),
                         next=et(datetime.fromtimestamp(t0 + PASS_S, timezone.utc)))
            say(f"{et(utcnow())} pass {n}: {rec.get('outcome')}")
            hb.mark_pass(outcome=rec.get("outcome"), paid=rec.get("paid"), usd=rec.get("usd"))
            with open(os.path.join(HOME, "BANKER_STATE.json.tmp"), "w") as f:
                json.dump(state, f, indent=1, default=str)
            os.replace(os.path.join(HOME, "BANKER_STATE.json.tmp"), os.path.join(HOME, "BANKER_STATE.json"))
            if clock() - last_status >= STATUS_EVERY_S:
                try:
                    write_status(state, utcnow())
                    last_status = clock()
                except OSError as e:
                    say(f"  the STATUS section could not be written: {e}")
            if passes is not None and n >= passes:
                break
            while clock() < t0 + PASS_S:
                sleep(min(30, max(0.0, t0 + PASS_S - clock())))
                hb.write()
    finally:
        stop.set()
        RL.release(me)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("serve", "once", "status"))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--cands", default=None, help="once: bank these candidates (bank_select's format) instead of "
                    "selecting from the pool")
    a = ap.parse_args(argv)
    os.makedirs(HOME, exist_ok=True)
    if a.what == "serve":
        return serve()
    if a.what == "once":
        rec = one_pass(print, dry=a.dry_run, cands_file=os.path.abspath(a.cands) if a.cands else None)
        print(json.dumps(rec, indent=1, default=str))
        return 0
    now = utcnow()
    start, end, day = day_window(now)
    budget, keep, why, since = budget_for(day)
    spent, runs = bank_spent(max(start, since) if since else start, end)
    print(json.dumps({"day": day, "bank_spent": spent, "runs": runs, "budget": budget, "keep": keep, "basis": why,
                      "stock": BF.stock(BF.read(BF.PATH), now), "ledger": ledger_peek(now)}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
