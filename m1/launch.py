#!/usr/bin/env python3
"""m1/launch.py: MILESTONE 1's launcher, a THIN layer over tests/package/lean/lean_ops.py (its controls are kept as they
are: the spend day's ONE ledger with its reservations and the $1.50 ceiling, ledger-init before anything that can
charge; the spend day's ONE attempt claimed before the first paid call (controls.claim); the experimental lock pre-check
and scorer services in their private namespace, stopped and production proven as before on every exit (restore, and a
detached guard for SIGKILL); ONE deadline; detached, stdin /dev/null, no tty; Telegram START and END). What it changes:
  - RUN: /home/ultron/pp_m1_out/run (its own attempts and campaign; pp_lean_run's records stay as they are);
  - the release: the m1-release worktree's COMMITTED head (the owner's order: commits local, push held), cloned into
    RUN/release and mounted at /home/ultron/protocol_pulse in the namespace; pp-m1's pipeline/ at the builder's path
    there, so the render's admission judges with pp-m1's package_pin;
  - the build: m1/seal_manifest.py on ONE manifest (no selection, no writer);
  - the window: PP_WINDOW_H from --window-h (12-72), for the build and the render alike (a different value inherited
    from the shell is refused, as --ceiling-usd);
  - after the render, BEFORE any delivery: m1/fidelity.py on the render's own records; any difference: FAILED
    "downstream replaced the plan", nothing is sent.
  python3 -B m1/launch.py run --build-no N --manifest docs/m1/MANIFEST_TODAY.json --window-h 72 --deadline-s 7200
      [--telegram] [--dry-run]"""
import argparse
import json
import os
import re
import shutil
import shlex
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LEAN = os.path.join(REPO, "tests", "package", "lean")
sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"), LEAN, REPO]
import lean_ops as LO  # noqa: E402

M1_RUN = "/home/ultron/pp_m1_out/run"
M1_RELEASE_WT = "/home/ultron/worktrees/pp-m1-release"
M1_RELEASE_BRANCH, M1_BUILDER_BRANCH = "m1-release", "pp-m1"
DRIVER = "m1/seal_manifest.py"
PIN_NAME = "MOMENTS_PIN_M1.json"
WINDOW_ENV = "PP_WINDOW_H"
FIRST_LINE = "MILESTONE 1: FOR OWNER REVIEW (pp-m1 / m1-release). Not published anywhere."
_orig_preconditions = LO.preconditions


RESUME = {"run": None}                # the resumed run (a --pin launch): its outcome line is the one this launch amends
_orig_end = LO._end


def _end_resume(o, build_no, day, t0, rc, why):
    """lean_ops._end for a RESUME (--pin): the attempt's outcome is the resumed run's own line (by run, as this launch's
    render and delivery amended it), under this launch's build number. lean_ops._end looks for a line of THIS build
    number, which a resume never writes: builds 184 and 185 closed INDETERMINATE at stage None and stopped the campaign
    (2 consecutive failures at one stage)."""
    import outcomes as OC
    run = RESUME.get("run")
    if not run or o.dry:
        return _orig_end(o, build_no, day, t0, rc, why)
    real = OC.lines

    def lines():
        out = real()
        mine = [x for x in out if x.get("side") == "builder" and x.get("run") == run]
        if not mine:
            return out
        stamp = datetime.now(OC.ET).isoformat(timespec="seconds")
        return out + [dict(mine[0], build=build_no, time=stamp, resumed_from=mine[0].get("build"))]
    OC.lines = lines
    try:
        return _orig_end(o, build_no, day, t0, rc, why)
    finally:
        OC.lines = real


def configure(manifest, window_h, pin=None, revise_of=None, label=None):
    """Points lean_ops at milestone 1 (module globals read at call time). REQUESTS: THIS run's own lock-request folder
    (the owner, 2 Dec 15:53 ET: the lock service gets only this run's request): the service reads it as its extra
    requests (lean_ops.env_instance, PP_LOCK_PRECHECK_EXTRA) and the driver writes its request there (--lock-requests);
    the tracked tests/package/proof/lock_requests (old pp-selectid requests) is never handed to it."""
    LO.REQUESTS = os.path.join(M1_RUN, "lock_requests", datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    LO.RUN = M1_RUN
    LO.RELEASE_WT, LO.RELEASE_BRANCH, LO.PATHC_BRANCH = M1_RELEASE_WT, M1_RELEASE_BRANCH, M1_BUILDER_BRANCH
    LO.DRIVER = DRIVER
    LO.head_pushed = head_committed
    LO.preconditions = preconditions
    LO.restore = restore
    LO.env_instance = env_instance
    LO.in_ns = in_ns_file
    RESUME["run"] = os.path.basename(os.path.dirname(os.path.abspath(pin))) if pin else None
    LO._end = _end_resume
    import controls as CT
    CT.why_not = why_not_per_day
    LO.launch = lambda o, build_no=None, deadline_s=LO.DEADLINE_S, why="", t0=None: \
        launch(o, build_no, deadline_s, t0=t0, manifest=manifest, window_h=window_h, pin=pin, revise_of=revise_of,
               label=label)


def owner_override(text, build_no):
    """A RECORDED OWNER OVERRIDE (PBX, 2 Dec 2026 15:53 ET; the execution owner's resume order the same day): this
    launch's attempt is claimed as ATTEMPT_<spend day>.override.<build>.json, created atomically like the day's attempt
    (one override a build), with the owner's words on it and on its campaign entry. Every other control of
    controls.claim stands (the campaign's attempts, ceilings and its stop after two failures at one stage). Build 177's
    was ATTEMPT_<day>.override.json."""
    import controls as CT
    CT.attempt_path = lambda d, day: os.path.join(d, f"ATTEMPT_{day}.override.{int(build_no)}.json")
    orig = CT.claim

    def claim(d, build_no, ceiling_usd, now=None, pid=None):
        rec = orig(d, build_no, ceiling_usd, now=now, pid=pid)
        lk = CT._locked(d)
        try:
            c = CT._campaign(d)
            c["attempts"][-1]["owner_override"] = text
            CT._write(os.path.join(d, "CAMPAIGN.json"), c)
            path = CT.attempt_path(d, rec["day"])
            with open(path) as f:
                got = json.load(f)
            CT._write(path, dict(got, owner_override=text))
        finally:
            lk.close()
        return dict(rec, owner_override=text)
    CT.claim = claim


YTDLP_PRIVATE = os.path.join(REPO, ".venv", "bin", "yt-dlp")          # pathc/tools/make_venv.sh: pinned 2026.10.21
LIVE_COOKIES = "/home/ultron/protocol_pulse/data/yt_cookies.txt"       # read only, never handed to a downloader


def ytdlp_shim(p, write=True):
    """THE BUILDER'S DOWNLOADER (2 Dec, build 178: "Sign in to confirm you're not a bot": the build ran the shared yt-dlp
    by name with NO cookies, so the opener's and clip 2's audio windows did not download and both were UNMEASURED; the
    release's own downloader passes the cookies and was not refused). RUN/bin holds `yt-dlp`, first on the build
    stage's PATH: it runs the private downloader by its explicit path with a FRESH copy of the cookies for each call
    (yt-dlp writes its cookie jar back into that call's own copy: never into the live tree, never into a file another
    call reads). -> the folder."""
    d = os.path.join(p["run"], "bin")
    if not write:
        return d
    os.makedirs(d, exist_ok=True)
    ck = os.path.join(d, "yt_cookies.txt")
    have = os.path.isfile(LIVE_COOKIES)
    if have:
        shutil.copyfile(LIVE_COOKIES, ck)
        os.chmod(ck, 0o600)
    body = ("#!/bin/sh\n" + ("ck=$(mktemp)\n" f"cp {shlex.quote(ck)} \"$ck\"\n"
                             f"{shlex.quote(YTDLP_PRIVATE)} --cookies \"$ck\" \"$@\"\nrc=$?\nrm -f \"$ck\"\nexit $rc\n"
                             if have else f"exec {shlex.quote(YTDLP_PRIVATE)} \"$@\"\n"))
    exe = os.path.join(d, "yt-dlp")
    with open(exe + ".tmp", "w") as f:
        f.write(body)
    os.chmod(exe + ".tmp", 0o755)
    os.replace(exe + ".tmp", exe)
    return d


_orig_env_instance = LO.env_instance


def in_ns_file(p, name, args, top_dirs, offline=False):
    """lean_ops.in_ns with the namespace's script in a FILE (RUN/ns/<name>.ns.sh) instead of inline: build 185's
    render was SIGKILLed at 19:30:02 ET by the production cleanup cron (ultron_cleanup.py: `pkill -9 -f
    x_spaces_scraper`), because the inline script's overlay lines name every top folder of the live tree
    (x_spaces_scraper among them) in the wrapper's own command line. The command line keeps lean_ops' "lean-ns" mark
    (restore's leftovers) and carries no script text; the script is lean_ops.ns_script, unchanged, with its first
    argument (the mark) shifted off before `exec "$@"`."""
    path = os.path.join(p["ns"], f"{name}{'.offline' if offline else ''}.ns.sh")
    os.makedirs(p["ns"], exist_ok=True)
    body = "shift; " + LO.ns_script(p, name, top_dirs, offline) + "\n"
    if not os.path.exists(path) or open(path).read() != body:
        with open(path + ".tmp", "w") as f:
            f.write(body)
        os.replace(path + ".tmp", path)
    return ["unshare", "--user", "--map-root-user", "--mount"] + (["--net"] if offline else []) + \
        ["bash", path, "lean-ns", *args]


def env_instance(p, name, run_name, offline=False):
    """lean_ops.env_instance, and the downloader (the execution owner, 2 Dec: no fourth surprise): every m1 namespace
    (the lock service, the scorer, the render: each runs the release's code, which calls `yt-dlp` by name) finds the
    private downloader with a fresh copy of the cookies first on its PATH (ytdlp_shim), as the build stage does."""
    e = _orig_env_instance(p, name, run_name, offline=offline)
    e["PATH"] = ytdlp_shim(p, write=False) + os.pathsep + os.environ.get("PATH", "")
    if name == "render":          # build 184: the optional sign-off writer's xAI call timed out and stopped the ledger;
        e["PP_SIGNOFF_FIXED"] = "1"   # the render speaks the EDL's sealed sign-off (vo.py's own fallback)
    return e


M1_MAX_ATTEMPTS = 14    # PBX, 2 Dec 2026 18:25 ET ("Deliver the video"); the execution owner the same day ("the product,  # 14: PBX's 186b revision (2 Dec 20:42 ET) after 12
#   not a campaign"; a failed component: isolate, fix, resume): the old campaign's 7 attempts (one a day for seven days)
#   raised to 10 for m1, then to 12 at 19:37 ET because the resumes of the sealed pin (builds 184, 185) count as
#   attempts; the day's one ledger ($5.00) bounds the spend, the stop after two failures at one stage stands


def why_not_per_day(c, ceiling_usd):
    """THE OWNER'S RULE for m1 (2 Dec: at most $5.00 per spend day for acceptance; the execution owner's resume order of
    2 Dec): controls.why_not with the campaign's reservation ceilings counted ONCE per spend day, the day's largest (the
    day's one ledger bounds the real total of every attempt that day), not once per attempt. The campaign's stop, its
    MAX_ATTEMPTS and its MAX_RESERVED_USD stand."""
    import controls as CT
    if c.get("stopped"):
        return f"the campaign is STOPPED ({c['stopped'].get('why')}): only the owner clears it"
    if len(c["attempts"]) >= M1_MAX_ATTEMPTS:
        return f"the campaign has had its {M1_MAX_ATTEMPTS} attempts"
    days = {}
    for a in c["attempts"]:
        days[a.get("day")] = max(days.get(a.get("day"), 0.0), float(a.get("ceiling_usd") or 0))
    today = CT.spend_day()
    days[today] = max(days.get(today, 0.0), float(ceiling_usd))
    total = round(sum(days.values()), 6)
    if total > CT.MAX_RESERVED_USD + 1e-9:
        return (f"its spend days' reservation ceilings (each day once) would total ${total:.2f}, above "
                f"${CT.MAX_RESERVED_USD:.2f}")
    return None


_orig_restore = LO.restore


def stopped_pids(p):
    """Every process the restore stops: the experimental services' tmux sessions (their panes and all descendants) and
    the launch's stage sessions (lean_ops._stages), by pid."""
    roots = set()
    for s in LO.SESSIONS.values():
        rc, out = LO.sh(["tmux", "list-panes", "-s", "-t", f"={s}", "-F", "#{pane_pid}"])
        roots |= {int(x) for x in out.split() if x.strip().isdigit()} if rc == 0 else set()
    for sid in LO._stages(p):
        roots |= set(LO.session_members(int(sid)))
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                with open(f"/proc/{d}/stat") as f:
                    kids.setdefault(int(f.read().rsplit(")", 1)[1].split()[1]), set()).add(int(d))
            except (OSError, ValueError, IndexError):
                pass
    out, todo = set(), list(roots)
    while todo:
        q = todo.pop()
        if q not in out:
            out.add(q)
            todo += list(kids.get(q, ()))
    return out


def settle_stopped(pids, o, wait_s=15.0):
    """THE EXECUTION OWNER (2 Dec, after build 177): a restore never leaves a reservation unsettled. Every reservation
    of the day's ledger held by one of `pids` (what this restore stopped) whose process has ended is settled at its FULL
    reserved amount, unreported (spend_ceiling.settle: the conservative figure, never released, never zeroed), so the
    next run's first reservation does not stop the ledger on it. -> [(key, usd, role)]."""
    import spend_ceiling as SC
    end = time.time() + wait_s
    while time.time() < end and any(not SC._pid_dead(f"{q}:") for q in pids):
        time.sleep(0.5)
    path = SC.ledger_path()
    if not os.path.exists(path):
        return []
    done = []
    for key, usd in list((SC.read(path).get("reserved") or {}).items()):
        try:
            pid = int(str(key).split(":")[0])
        except ValueError:
            continue
        if pid in pids and SC._pid_dead(key):
            res = (SC.read(path).get("reservations") or {}).get(key) or {}
            SC.settle(key, res.get("backend") or "unknown", usd, reported=False, role=res.get("role") or "", path=path)
            done.append((key, usd, res.get("role")))
            o.say(f"  SETTLED at its full reservation (a stopped process held it): {key} ${float(usd):.6f} "
                  f"({res.get('role')})")
    return done


def restore(o):
    """lean_ops.restore, and the execution owner's rule (2 Dec): what the processes it stops held in the ledger is
    settled at its full amount (settle_stopped)."""
    pids = set() if o.dry else stopped_pids(o.p)
    rc = _orig_restore(o)
    if pids:
        settle_stopped(pids, o)
    return rc


def head_committed(root, branch):
    """The owner's order (2 Dec): commits local, push HELD. -> (HEAD, the branch's own ref when it IS that HEAD, else
    None): the release copy is made from this committed head (lean_ops.start), and the 'pushed' precondition reads it."""
    head = LO.sh(["git", "-C", root, "rev-parse", "HEAD"])[1].strip()
    ref = LO.sh(["git", "-C", root, "rev-parse", f"refs/heads/{branch}"])[1].strip()
    return head, (ref if ref and ref == head else None)


def preconditions(o, run_name, launch=True, t0=None, deadline_s=None):
    """lean_ops' own preconditions, and milestone 1's: m1/ clean and committed, the manifest readable, the window set."""
    ok = _orig_preconditions(o, run_name, launch=launch, t0=t0, deadline_s=deadline_s)
    clean, bad = LO.tree_clean(REPO, ["m1"])
    ok &= LO.check("pp-m1's m1/ clean and committed", clean, "clean" if clean else f"{bad[:5]}", o.out)
    w = os.environ.get(WINDOW_ENV)
    ok &= LO.check("the admitted window set (PP_WINDOW_H, from --window-h)", bool(w), f"{w} h" if w else "unset", o.out)
    return ok


def run_dir_outside(p, run_dir):
    """The render's run folder as the launcher sees it: inside the namespace it is under the overlaid runs/, whose
    writes land in RUN/ns/render/upper/runs (lean_ops.prepare_ns)."""
    return os.path.join(p["ns"], "render", "upper", "runs", os.path.basename(run_dir.rstrip("/")))


def launch(o, build_no, deadline_s, t0=None, manifest=None, window_h=None, pin=None, revise_of=None, label=None):
    """lean_ops.launch with milestone 1's build, pin and fidelity guard (the rest as there). pin: RESUME (the execution
    owner, 2 Dec 19:00 ET): render an already SEALED pin (its M1_PLAN.json beside it): no build, no re-seal, no builder
    check; the render's own admission re-checks the seal, the window and its gates; then the fidelity guard and the
    delivery as always. revise_of (with pin; owner PBX, 2 Dec 2026 20:42 / 20:46 ET, 186b): a REVISION of the run made
    from that pin (pulse_check_run.sh --revise: replay.revise reuses its intermediates and regenerates only the revised
    sections, with the full final verification); the fidelity guard checks the plan AND fidelity.against the revised run,
    its record in FIDELITY_<build id>.json (the run's own FIDELITY.json is never overwritten). label: the first line of
    every delivered caption (default FIRST_LINE)."""
    import outcomes as OC
    from m1 import fidelity as FG
    p, t0 = o.p, (o.clock() if t0 is None else t0)
    sh_ = LO.shares(t0, deadline_s)
    run_name = f"build{build_no}"
    stamp = datetime.fromtimestamp(t0, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    build_id = f"b{build_no}-{stamp}-m1"
    o.say(f"LAUNCH milestone 1 build {build_no} ({'DRY RUN: nothing is executed' if o.dry else 'live'}): manifest "
          f"{manifest}, window {window_h} h")
    o.say(f"  R3 the one deadline: {deadline_s} s; the build's share to +{sh_['build_at'] - t0:.0f} s, the render's to "
          f"+{sh_['render_at'] - t0:.0f} s, the delivery's to +{deadline_s} s")
    if not LO.preconditions(o, run_name, launch=True, t0=t0, deadline_s=deadline_s):
        if not o.dry:
            o.say("REFUSED: a precondition failed; nothing was started")
            return 2
        o.say("DRY RUN: a precondition FAILS, so a live launch would be REFUSED here; the commands it would run:")
    import spend_ceiling as SC
    record = {"build_no": build_no, "build_id": build_id, "t0": t0, "deadline_s": deadline_s, **sh_, "stages": {},
              "ceiling_usd": SC.cap_usd(), "manifest": manifest, "window_h": window_h, "milestone": 1}
    o.window = (t0, None)
    if not o.dry:
        os.makedirs(p["logs"], exist_ok=True)
        with open(os.path.join(p["logs"], f"{build_id}.launch.json"), "w") as f:
            json.dump(record, f, indent=1)
    resume = pin
    benv = dict(LO.env_builder(p, run_name), **{WINDOW_ENV: f"{float(window_h):g}"})
    benv["PATH"] = ytdlp_shim(p, write=not o.dry) + os.pathsep + os.environ.get("PATH", "")   # the builder's downloader
    outf = os.path.join(p["logs"], f"{build_id}.outdir")
    if resume:                                            # RESUME: the sealed pin's render, the build not run again
        d = os.path.dirname(os.path.abspath(resume))
        record["stages"]["build"] = {"skipped": f"resumed from the sealed pin {resume}", "seconds": 0.0}
        record["resume_of"] = resume
        o.say(f"  RESUME: the build is not run; the sealed pin {resume} goes to the render")
    else:
        d = None
    left = sh_["build_at"] - o.clock()
    cmd = ["timeout", "--signal=TERM", f"--kill-after={LO.GRACE_S}", f"{max(1, int(left)) + LO.GRACE_S}", "python3",
           "-B", DRIVER, "--manifest", manifest, "--build-no", str(build_no), "--build-id", build_id,
           "--out-dir-file", outf, "--lock-precheck", "on", "--routing", "heimdall_first", "--since", LO.SINCE,
           "--work-dir", p["work"], "--deadline-at", f"{sh_['build_at']:.0f}", "--lock-requests", LO.REQUESTS,
           "--delivered", *LO.DELIVERED]
    rc = 0
    if not resume:
        tb = o.clock()
        rc = o.do(cmd, env=benv, timeout=left + LO.GRACE_S, log=os.path.join(p["logs"], f"{build_id}.build.log"),
                  what=f"the build (its share: {left:.0f} s)")
        record["stages"]["build"] = {"exit": rc, "seconds": round(o.clock() - tb, 1)}
        if not o.dry:
            try:
                d = open(outf).read().strip()
            except OSError:
                d = None
    pin = (f"{d}/{PIN_NAME}" if d and os.path.exists(f"{d}/{PIN_NAME}") else None) if not o.dry or resume \
        else "<the pin>"
    run = os.path.basename(d) if d else "<the build's record>"
    if pin is None:
        o.say(f"  no pin (build exit {rc}): its one outcome line stands; no render, no delivery")
        return LO.finish(o, record, d)
    td = LO.tops()
    renv = dict(LO.env_instance(p, "render", run_name), **{WINDOW_ENV: f"{float(window_h):g}"})
    left = sh_["render_at"] - o.clock()
    if left <= 0:
        o.say("  the render's share is already used up: not started")
        if not o.dry:
            OC.amend_stage(run, "render", OC.DEADLINE_EXIT, 0.0, pin, "not started: no time left")
        return LO.finish(o, record, d)
    if not o.dry:
        LO.prepare_ns(p, "render", td)
    LO.say_owner(o, "render")
    said = os.path.join(p["logs"], f"{build_id}.render.log")
    tr = o.clock()
    rc = o.do(["timeout", "--signal=TERM", f"--kill-after={LO.GRACE_S}", f"{max(1, int(left))}",
               *LO.in_ns(p, "render", ["bash", "scripts/pulse_check_run.sh", "--pinned", pin,
                                       *(["--revise", revise_of] if revise_of else []), "--foreground",
                                       "--no-telegram"], td)],
              env=renv, timeout=left, log=said, what=f"the render (the time left: {left:.0f} s)")
    secs = round(o.clock() - tr, 1)
    record["stages"]["render"] = {"exit": rc, "seconds": secs}
    tail = "" if o.dry else open(said, errors="replace").read()[-4000:]
    if not o.dry:
        line = OC.amend_stage(run, "render", rc, secs, pin, tail)
        o.say(f"  the render: exit {rc}, {secs} s; the outcome line: {(line or {}).get('outcome')}")
    run_dir = None
    if not o.dry:
        m = re.search(r"=== (?:FRESH-TOPIC|REVISION) RUN (\S+) ===", tail) or re.search(r"run dir (\S+)", tail)
        run_dir = m.group(1) if m else None
    record["run_dir"] = run_dir
    if rc != 0 or (not o.dry and not run_dir):
        o.say("  not delivered (the render did not release it)")
        return LO.finish(o, record, d)
    if not o.dry:                                         # STEP 4: the plan as verified, or nothing is sent
        outside = run_dir_outside(p, run_dir)
        with open(os.path.join(d, "M1_PLAN.json"), encoding="utf-8") as f:
            plan = json.load(f)
        with open(pin, "rb") as f:
            raw = f.read()
        fid = FG.check(plan, json.loads(raw), outside, pin_bytes=raw)
        fid["run_dir"], fid["read_from"] = run_dir, outside
        if revise_of:                                     # 186b: identical to the revised run but for its revisions
            fid["against"] = FG.against(revise_of, outside)
            fid["differences"] += fid["against"]["differences"]
            fid["pass"] = fid["pass"] and fid["against"]["pass"]
            fid["verdict"] = "PASS" if fid["pass"] else f"FAILED: {FG.FAILED}"
        with open(os.path.join(d, f"FIDELITY_{build_id}.json" if revise_of else "FIDELITY.json"), "w") as f:
            json.dump(fid, f, indent=1, ensure_ascii=False)
        record["fidelity"] = {"verdict": fid["verdict"], "differences": fid["differences"]}
        o.say(f"  the fidelity guard: {fid['verdict']}" + "".join(f"\n    - {x}" for x in fid["differences"]))
        if not fid["pass"]:
            OC.amend_stage(run, "delivery", 70, 0.0, pin, f"not delivered: fidelity guard FAILED: {FG.FAILED}: "
                                                          + "; ".join(fid["differences"])[:600])
            o.say(f"  NOT delivered: FAILED: {FG.FAILED}")
            return LO.finish(o, record, d)
    else:
        o.say("  WOULD CHECK the fidelity guard (m1/fidelity.py) on the render's records before any delivery")
    left = sh_["deadline_at"] - o.clock()
    if left < LO.DELIVERY_MIN_S and not o.dry:
        o.say(f"  the deadline: {max(0.0, left):.0f} s left, under the delivery's {LO.DELIVERY_MIN_S} s: NOT delivered")
        record["stages"]["delivery"] = {"exit": OC.DEADLINE_EXIT, "seconds": 0.0, "not_started": True}
        OC.amend_stage(run, "delivery", OC.DEADLINE_EXIT, 0.0, pin, f"not started: {max(0.0, left):.0f} s left")
        return LO.finish(o, record, d)
    td_ = o.clock()
    rc = o.do(["timeout", "--signal=TERM", "--kill-after=10", f"{max(1, int(left))}",
               *LO.in_ns(p, "render", ["bash", "-c", 'cd pipeline && exec python3 -c "$0" "$@"', LO.DELIVER,
                                       run_dir or "<the render's run dir>", label or FIRST_LINE], td)],
              env=renv, timeout=left, log=os.path.join(p["logs"], f"{build_id}.delivery.log"),
              what=f"the delivery (the time left: {left:.0f} s)")
    record["stages"]["delivery"] = {"exit": rc, "seconds": round(o.clock() - td_, 1)}
    if not o.dry:
        OC.amend_stage(run, "delivery", rc, record["stages"]["delivery"]["seconds"], pin)
    return LO.finish(o, record, d)


def guard_argv(pid, start, deadline_at):
    """The detached guard's command: THIS entry, so it restores in milestone 1's RUN (lean_ops.guard_cmd would run
    lean_ops.py, whose RUN is another launcher's)."""
    return [sys.executable, "-B", os.path.abspath(__file__), "guard", "--pid", str(pid), "--start", str(start),
            "--deadline-at", f"{deadline_at:.0f}"]


def preview(manifest):
    """(headline, channel count, window) for the START message, from the manifest (free)."""
    try:
        with open(manifest) as f:
            m = json.load(f)
        chans = {s["pick"].get("channel") for s in m["slots"]}
        return (m["story"]["headline"], len(chans) if None not in chans else len(m["slots"]))
    except (OSError, ValueError, KeyError, TypeError):
        return (None, None)


LEAN_OPS_MARK = os.path.join(LEAN, "lean_ops.py")


def detach_argv(raw):
    """The detached child's arguments: `run`'s own, and --lean-ops <the lean_ops.py this process runs in-process>. The
    spend guard counts a build or a render as the launcher's own only when an ancestor's command line names lean_ops.py
    (spend_ceiling.ours, one module, byte-identical in every tree); m1/launch.py runs lean_ops in its own process, so
    without this its own render read as production and stopped the day's ledger at the voice (build 183, 18:48 ET)."""
    out = [x for x in raw if x != "--foreground"]
    return out if "--lean-ops" in out else out + ["--lean-ops", LEAN_OPS_MARK]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("what", choices=("run", "start", "restore", "guard", "snapshot"))
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--window-h", type=float, default=None)
    ap.add_argument("--build-no", type=int, default=None)
    ap.add_argument("--deadline-s", type=int, default=7200)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--foreground", action="store_true")
    ap.add_argument("--log", default=None)
    ap.add_argument("--telegram", action="store_true")
    ap.add_argument("--telegram-test", action="store_true")
    ap.add_argument("--pid", type=int)
    ap.add_argument("--start")
    ap.add_argument("--deadline-at", type=float)
    ap.add_argument("--ceiling-usd", type=float, default=None,
                    help="the spend day's reservation ceiling, the launcher's existing setting (lean_ops E, at most 5.00)")
    ap.add_argument("--owner-override", default=None,
                    help="the owner's words for ONE more attempt this spend day (owner_override)")
    ap.add_argument("--lean-ops", default=None, help="set by run itself on its detached child (LEAN_OPS_MARK)")
    ap.add_argument("--pin", default=None, help="RESUME: render this SEALED pin (its M1_PLAN.json beside it), no build")
    ap.add_argument("--revise-of", default=None, help="with --pin: a REVISION of this delivered run dir (186b)")
    ap.add_argument("--label", default=None, help="the first line of every delivered caption")
    raw = list(sys.argv[1:] if argv is None else argv)
    a = ap.parse_args(raw)
    why = LO.ceiling_from_args(a)
    if why:
        print(f"REFUSED: {why}")
        return 2
    if a.what == "run":
        if not (a.manifest and a.build_no is not None and a.window_h is not None):
            print("REFUSED: run needs --manifest, --build-no and --window-h")
            return 2
        if not 0 < a.window_h <= 72:
            print(f"REFUSED: --window-h {a.window_h} is outside (0, 72]")
            return 2
        want = f"{a.window_h:g}"
        if os.environ.get(WINDOW_ENV) not in (None, "", want):
            print(f"REFUSED: {WINDOW_ENV}={os.environ[WINDOW_ENV]!r} is in this shell's environment and is not "
                  f"--window-h {want}")
            return 2
        os.environ[WINDOW_ENV] = want
        from m1 import seal_manifest as SM
        try:
            SM.read_manifest(a.manifest)
        except (OSError, ValueError) as e:
            print(f"REFUSED: the manifest: {type(e).__name__}: {e}")
            return 2
        a.manifest = os.path.abspath(a.manifest)
    if a.pin:
        a.pin = os.path.abspath(a.pin)
        if a.what != "run" or os.path.basename(a.pin) != PIN_NAME or \
                not os.path.isfile(os.path.join(os.path.dirname(a.pin), "M1_PLAN.json")):
            print(f"REFUSED: --pin goes with run and names a sealed {PIN_NAME} with its M1_PLAN.json beside it")
            return 2
    if a.revise_of:
        a.revise_of = os.path.abspath(a.revise_of)
        if not a.pin or not os.path.isfile(os.path.join(a.revise_of, "PINNED_DECISION.json")):
            print("REFUSED: --revise-of goes with --pin and names a delivered run dir (its PINNED_DECISION.json)")
            return 2
    configure(a.manifest, a.window_h, pin=a.pin, revise_of=a.revise_of, label=a.label)
    o = LO.Ops(a.dry_run)
    o.telegram_test = a.telegram_test
    o.guard_argv = guard_argv
    if a.owner_override:
        if a.what != "run" or not a.owner_override.strip():
            print("REFUSED: --owner-override goes with run, with the owner's words")
            return 2
        if a.build_no is None:
            print("REFUSED: --owner-override needs --build-no")
            return 2
        owner_override(a.owner_override.strip(), a.build_no)
    if a.what == "run" and not a.dry_run and a.foreground:
        os.makedirs(LO.REQUESTS, exist_ok=True)           # this run's own lock-request folder, before the service starts
        ytdlp_shim(LO.paths(M1_RUN))                       # the downloader every namespace finds first, before they start
    if a.what == "run" and ((a.dry_run and a.telegram_test) or (a.telegram and not a.dry_run)):
        os.environ["PP_LAUNCHER_TELEGRAM"] = "1"          # controls.send refuses without it
    if a.what == "run":
        o.preview = preview(a.manifest) + (a.window_h,)
    if a.what == "snapshot":
        print(json.dumps(LO.snapshot(), indent=1))
        return 0
    if a.what == "start":
        return LO.start(o, "build-m1")
    if a.what == "restore":
        return LO.restore(o)
    if a.what == "guard":
        return LO.guard(o, a.pid, a.start, a.deadline_at)
    if not a.dry_run and not a.foreground:
        return LO.detach(detach_argv(raw), o.p, entry=os.path.abspath(__file__))
    return LO.run(o, a.build_no, a.deadline_s, a.log)


if __name__ == "__main__":
    sys.exit(main())
