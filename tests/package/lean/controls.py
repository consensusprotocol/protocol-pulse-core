#!/usr/bin/env python3
"""tests/package/lean/controls.py: the launcher's controls (pp-pathc STEP 6), used by lean_ops.run. Not exercised live.

1. THE DAILY ATTEMPT. One build attempt a spend day (21:10 to 21:10 ET, spend_ceiling.day_start). Its file
   RUN/attempts/ATTEMPT_<spend day>.json is created atomically (O_CREAT | O_EXCL) BEFORE anything that can pay, and it
   stays: a second start the same spend day is refused, even after the first has exited.
2. THE CAMPAIGN (RUN/attempts/CAMPAIGN.json, under a lock): at most MAX_ATTEMPTS attempts; their reservation ceilings
   together at most MAX_RESERVED_USD; and it STOPS after SAME_STAGE_STOP consecutive failures at the same stage (a
   stop only the owner clears: clear_campaign_stop).
3. THE MESSAGES. A start message (build number, channel count, story, deadline, ceiling) and an end message (outcome,
   reserved, actual, the day's remaining ceiling, the video or the named blocker), sent by the launcher itself through
   the existing delivery channel: pipeline/telegram._send_bot_api("message", ...), its keys read by NAME through the
   MAIN tree's video_pipeline_v3/relay.py, loaded by its path (the house rule; the worktree's copy finds no key)."""
import fcntl
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "pipeline"))
import spend_ceiling as SC  # noqa: E402

MAX_ATTEMPTS = 7
MAX_RESERVED_USD = 10.50
SAME_STAGE_STOP = 2
MAIN_RELAY = "/home/ultron/protocol_pulse/video_pipeline_v3/relay.py"
TEST_MARK = "TEST - pp-pathc launcher dry run: nothing was built, rendered or spent."
FAILED = ("HARD_REJECTED", "INDETERMINATE", "BUDGET_STOPPED", "RENDER_FAILED", "DEADLINE_STOPPED", "NO_ELIGIBLE_STORY")


class Refused(Exception):
    pass


def spend_day(now=None):
    return SC.day_start(now).date().isoformat()


def attempt_path(d, day):
    return os.path.join(d, f"ATTEMPT_{day}.json")


def _campaign(d):
    try:
        with open(os.path.join(d, "CAMPAIGN.json")) as f:
            c = json.load(f)
    except FileNotFoundError:
        c = {"attempts": [], "stopped": None}
    if not isinstance(c, dict) or not isinstance(c.get("attempts"), list):
        raise Refused("CAMPAIGN.json cannot be read: no attempt starts (fail closed)")
    return c


def _write(path, obj):
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=1)
    os.replace(tmp, path)


def _locked(d):
    os.makedirs(d, exist_ok=True)
    f = open(os.path.join(d, "CAMPAIGN.lock"), "w")
    fcntl.flock(f, fcntl.LOCK_EX)
    return f


def why_not(c, ceiling_usd):
    """The campaign's refusal of one more attempt, or None."""
    if c.get("stopped"):
        return f"the campaign is STOPPED ({c['stopped'].get('why')}): only the owner clears it"
    if len(c["attempts"]) >= MAX_ATTEMPTS:
        return f"the campaign has had its {MAX_ATTEMPTS} attempts"
    total = round(sum(float(a.get("ceiling_usd") or 0) for a in c["attempts"]) + float(ceiling_usd), 6)
    if total > MAX_RESERVED_USD + 1e-9:
        return f"its reservation ceilings would total ${total:.2f}, above ${MAX_RESERVED_USD:.2f}"
    return None


def claim(d, build_no, ceiling_usd, now=None, pid=None):
    """The day's ONE attempt: refused (Refused) when the campaign refuses or the spend day already has its attempt.
    -> the attempt record. Call it before anything that can pay."""
    day = spend_day(now)
    lk = _locked(d)
    try:
        c = _campaign(d)
        why = why_not(c, ceiling_usd)
        if why:
            raise Refused(why)
        rec = {"day": day, "build_no": build_no, "ceiling_usd": float(ceiling_usd), "pid": pid or os.getpid(),
               "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "outcome": None, "stage": None}
        try:
            fd = os.open(attempt_path(d, day), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            with open(attempt_path(d, day)) as f:
                old = json.load(f)
            raise Refused(f"spend day {day} already had its attempt (build {old.get('build_no')}, started "
                          f"{old.get('at')}): one attempt a spend day, even after it has ended") from None
        with os.fdopen(fd, "w") as f:
            json.dump(rec, f, indent=1)
        c["attempts"].append(dict(rec))
        _write(os.path.join(d, "CAMPAIGN.json"), c)
        return rec
    finally:
        lk.close()


def close(d, day, outcome, stage, reserved=None, actual=None):
    """The attempt's end: its outcome and stage on its file and in the campaign; two consecutive failures at the same
    stage stop the campaign."""
    lk = _locked(d)
    try:
        c = _campaign(d)
        a = next((x for x in reversed(c["attempts"]) if x.get("day") == day), None)
        if a is None:
            raise Refused(f"no attempt of spend day {day} to close")
        a.update(outcome=outcome, stage=stage, reserved_usd=reserved, actual_usd=actual,
                 ended=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        ended = [x for x in c["attempts"] if x.get("outcome")]
        last = ended[-SAME_STAGE_STOP:]
        if len(last) == SAME_STAGE_STOP and all(x["outcome"] in FAILED for x in last) and \
                len({x.get("stage") for x in last}) == 1 and not c.get("stopped"):
            c["stopped"] = {"why": f"{SAME_STAGE_STOP} consecutive failures at stage {last[-1].get('stage')!r} "
                                   f"({', '.join(x['outcome'] for x in last)})",
                            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        _write(os.path.join(d, "CAMPAIGN.json"), c)
        path = attempt_path(d, day)
        with open(path) as f:
            rec = json.load(f)
        rec.update(outcome=outcome, stage=stage, reserved_usd=reserved, actual_usd=actual, ended=a["ended"])
        _write(path, rec)
        return c
    finally:
        lk.close()


def clear_campaign_stop(d, by, why):
    """The owner's step, never a program's."""
    lk = _locked(d)
    try:
        c = _campaign(d)
        if c.get("stopped"):
            c.setdefault("stops_cleared", []).append(dict(c.pop("stopped"), cleared_by=by, cleared_why=why))
            c["stopped"] = None
            _write(os.path.join(d, "CAMPAIGN.json"), c)
        return c
    finally:
        lk.close()


def start_message(build_no, channels, story, deadline_s, ceiling_usd, test=False, window_h=None):
    lines = ([TEST_MARK] if test else []) + [
        f"PULSE CHECK build {build_no}: STARTED",
        f"Story: {story or 'chosen by the build (before any paid call)'}",
        f"Channels in the story's pool: {channels if channels is not None else 'counted by the build'}",
        *([f"Source window used: {float(window_h):g} h (the narrowest of 12/24/48/72 h with an eligible story)"]
          if window_h is not None else []),
        f"Deadline: {deadline_s} s",
        f"Ceiling: ${float(ceiling_usd):.2f} (the spend day's reservation limit)"]
    return "\n".join(lines)


def end_message(build_no, outcome, stage, reserved, actual, remaining, video=None, blocker=None, test=False):
    lines = ([TEST_MARK] if test else []) + [
        f"PULSE CHECK build {build_no}: {outcome}" + (f" at {stage}" if stage else ""),
        f"Reserved (still held): ${float(reserved or 0):.4f}",
        f"Actual (settled): ${float(actual or 0):.4f}",
        f"Remaining under the day's ceiling: ${float(remaining or 0):.4f}",
        (f"Video: {video}" if video else f"Blocker: {blocker or 'no video, and no blocker was named'}")]
    return "\n".join(lines)


def main_relay():
    """The MAIN tree's relay, loaded by its path (never sys.path); keys are read by name, never printed."""
    if "relay" in sys.modules and getattr(sys.modules["relay"], "__file__", None) == MAIN_RELAY:
        return sys.modules["relay"]
    if not os.path.exists(MAIN_RELAY):
        raise FileNotFoundError(f"the key loader is missing: {MAIN_RELAY}")
    spec = importlib.util.spec_from_file_location("relay", MAIN_RELAY)
    mod = importlib.util.module_from_spec(spec)
    saved = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = saved
    sys.modules["relay"] = mod
    return mod


SEND_ENV = "PP_LAUNCHER_TELEGRAM"     # set ONLY by lean_ops.main for `run --telegram` or `run --dry-run --telegram-test`


class NotOptedIn(Exception):
    pass


def send(text, sender=None):
    """One plain message through the existing delivery channel. -> the Telegram message id. Refused (NotOptedIn) unless
    the launcher's main was given --telegram (live) or --telegram-test (a dry run): no other caller, and no test, can
    reach the channel (pp-pathc incident of 29 Nov: the first version let the launcher's tests send)."""
    if sender is not None:
        return sender(text)
    if os.environ.get(SEND_ENV) != "1":
        raise NotOptedIn("not sent: the launcher was not given --telegram / --telegram-test")
    import telegram as T
    main_relay()
    return T._send_bot_api("message", None, {"text": T._fit(text, T.TEXT_MAX)})
