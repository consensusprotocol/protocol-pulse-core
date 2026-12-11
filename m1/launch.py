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
      [--telegram] [--dry-run]
THE EPISODE (the owner, PBX 3 Dec 2026 00:59 ET; launch_episode): the live pool, the editor's choice (m1/editor.py), the
manifest, then the same seal, render, fidelity guard and delivery:
  python3 -B m1/launch.py episode --build-no N --ceiling-usd 5.00 --deadline-s 10800 [--episode-no K] [--telegram]
      [--dry-run]"""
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
from m1 import episode as EP  # noqa: E402
ED_CHAIN = ("openai:gpt-6.1-sol", "google:gemini-2.5-pro")    # m1/editor.py's EDITOR_CHAIN (the START message only)

M1_RUN = "/home/ultron/pp_m1_out/run"
M1_RELEASE_WT = "/home/ultron/worktrees/pp-m1-release"
M1_RELEASE_BRANCH, M1_BUILDER_BRANCH = "m1-release", "pp-m1"
APPROVAL_TAGS = ("m1-release-r4-approved-20261211",)   # THE APPROVED-TAG GUARD (the execution owner, 11 Dec 2026 15:40
ROLLBACK_TAGS = ("m1-release-pre-r4-20261211",)        # ET, item 5): pushes stay held, so the release branch can never
#   equal an origin (origin holds no m1-release at all); once an approval tag exists (a LOCAL ANNOTATED tag), the
#   release's head must be exactly an approval or rollback tag's commit, and any other head is refused
DRIVER = "m1/seal_manifest.py"
PIN_NAME = "MOMENTS_PIN_M1.json"
WINDOW_ENV = "PP_WINDOW_H"
FIRST_LINE = "MILESTONE 1: FOR OWNER REVIEW (pp-m1 / m1-release). Not published anywhere."
_orig_preconditions = LO.preconditions


PROD_LOCK_MARK = "lock_precheck.py serve"   # build 193 (8 Dec 16:18 ET), refused at its preflight: "production process
#   lock_precheck pid 1485153 ... is gone or restarted". Production's lock pre-check is a shell loop in its tmux session
#   pipeline_pp_lockcheck (`while true; do python3 pipeline/lock_precheck.py once ...; sleep 5; done`): each `once` is a
#   process of a few seconds, so lean_ops.snapshot's mark "lock_precheck.py" recorded one at start and the launch check
#   found it ended (as it always does). The loop itself stays tracked through that session's pane pid (snapshot
#   "panes"); a long-lived production lock pre-check (`lock_precheck.py serve`) stays tracked as a process.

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
    LO.SERVICES = dict(LO.SERVICES, lock_precheck=PROD_LOCK_MARK)
    LO.RELEASE_WT, LO.RELEASE_BRANCH, LO.PATHC_BRANCH = M1_RELEASE_WT, M1_RELEASE_BRANCH, M1_BUILDER_BRANCH
    LO.DRIVER = DRIVER
    LO.head_pushed = head_committed
    LO.preconditions = preconditions
    LO.start = start_m1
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


YTDLP_ROLLBACK = os.path.join(REPO, ".venv", "bin", "yt-dlp")         # pathc/tools/make_venv.sh: pinned 2026.10.21
YTDLP_PRIVATE = os.environ.get("PP_M1_YTDLP") or os.path.join(M1_RUN, "venvs", "ytdlp-2026.12.6", "bin", "yt-dlp")
#   THE EXECUTION OWNER, 11 Dec 2026 09:25 ET ("upgrade yt-dlp in the pipeline's own environment ... keep the old binary
#   beside it for rollback"): yt-dlp 2026.12.6 with yt-dlp-ejs 0.9.0 in a private Python 3.12 venv (uv), outside the
#   repo and production; the 2026.10.21 venv stays as it was (YTDLP_ROLLBACK; PP_M1_YTDLP=<its path> rolls back)
DENO = os.path.expanduser("~/.deno/bin/deno")   # yt-dlp's JavaScript runtime: without one it cannot solve YouTube's
#   player challenge, and YouTube answers "Sign in to confirm you're not a bot" (measured 09:20 ET: no runtime refused,
#   deno passed, the same video, the same minute)
LIVE_COOKIES = "/home/ultron/protocol_pulse/data/yt_cookies.txt"       # read only, never handed to a downloader
SHIM_TRIES, SHIM_PAUSE_S = 3, 15.0     # the call without cookies (ytdlp_shim): YouTube's bot check comes and goes
SHIM_GAP_S = 4.0                       # the shared pacing guard: at least this long between two pp-m1 YouTube calls


def ytdlp_shim(p, write=True):
    """THE BUILDER'S DOWNLOADER: RUN/bin/yt-dlp, first on every m1 PATH (the build stage, the lock service, the scorer,
    the render: each calls `yt-dlp` by name) and the release's own private routes (PP_YTDLP, env_instance).
    - THE PRIVATE yt-dlp (YTDLP_PRIVATE: 2026.12.6 in its own venv; YTDLP_ROLLBACK the 2026.10.21 one) WITH ITS
      JAVASCRIPT RUNTIME (deno, yt-dlp's documented --js-runtimes): without one, YouTube answers "Sign in to confirm
      you're not a bot" (11 Dec 2026 09:20 ET, measured on one video in one minute: no runtime refused, deno passed,
      and a 40 s section downloaded).
    - WITHOUT COOKIES FIRST, up to SHIM_TRIES calls SHIM_PAUSE_S apart (build 210: the refusal came and went); the
      caller's own --cookies is removed. THEN, the last resort, ONE call with a FRESH private copy of the cookies
      (yt-dlp writes its jar back into that copy, never into the live tree): since about 03:15 ET the cookie session
      gets HTTP 403 on every media URL, with the runtime too, so it is no longer first (build 178's cookies-first came
      from the same missing runtime).
    - THE SHARED PACING GUARD: every call waits until SHIM_GAP_S since the last pp-m1 YouTube call (RUN/bin/.yt_pace,
      under flock), so no job bursts (the execution owner, 11 Dec 09:25 ET).
    -> the folder."""
    d = os.path.join(p["run"], "bin")
    if not write:
        return d
    os.makedirs(d, exist_ok=True)
    ck = os.path.join(d, "yt_cookies.txt")
    have = os.path.isfile(LIVE_COOKIES)
    if have:
        shutil.copyfile(LIVE_COOKIES, ck)
        os.chmod(ck, 0o600)
    exe_q = shlex.quote(YTDLP_PRIVATE)
    js = f" --js-runtimes {shlex.quote('deno:' + DENO)}" if os.path.isfile(DENO) else ""
    pace_q, lock_q = shlex.quote(os.path.join(d, ".yt_pace")), shlex.quote(os.path.join(d, ".yt_pace.lock"))
    gap = "${PP_SHIM_GAP_S:-" + f"{SHIM_GAP_S:g}" + "}"
    pause = "${PP_SHIM_PAUSE_S:-" + f"{SHIM_PAUSE_S:g}" + "}"
    #   THE SHARED PACING GUARD (11 Dec 09:25 ET): every call waits until the gap since the last pp-m1 YouTube call
    #   (RUN/bin/.yt_pace under flock: the bank's workers, the lock service and the render share it)
    pace = ("pace() {\n  ( flock -x 9\n"
            f"    last=$(cat {pace_q} 2>/dev/null || echo 0)\n"
            "    w=$(awk -v l=\"$last\" -v n=\"$(date +%s.%N)\" -v g=\"" + gap + "\" "
            "'BEGIN { x = l + g - n; if (x > 0) printf \"%.3f\", x; else print 0 }')\n"
            "    [ \"$w\" != 0 ] && sleep \"$w\"\n"
            f"    date +%s.%N > {pace_q}\n"
            f"  ) 9>{lock_q}\n}}\n")
    without = ("skip=0\nfor a in \"$@\"; do\n  shift\n  if [ $skip -eq 1 ]; then skip=0; continue; fi\n"
               "  case \"$a\" in --cookies) skip=1; continue;; --cookies=*) continue;; esac\n"
               "  set -- \"$@\" \"$a\"\ndone\n")
    #   WITHOUT COOKIES FIRST, up to SHIM_TRIES calls SHIM_PAUSE_S apart (build 210: the bot check came and went; the
    #   render's own window limit is 120 s); the cookies (a fresh private copy) are the last resort: since about 03:15
    #   ET the cookie session gets 403 on every media URL, with the JavaScript runtime too (measured 09:2x ET)
    again = (f"n=0\nwhile :; do\n  pace\n  {exe_q}{js} \"$@\"\n  rc=$?\n  [ $rc -eq 0 ] && exit 0\n  n=$((n + 1))\n"
             f"  [ $n -ge {SHIM_TRIES} ] && break\n"
             "  echo \"yt-dlp (the run's shim): exit $rc without the cookies (try $n of " + f"{SHIM_TRIES}" +
             "); again in " + pause + " s\" >&2\n"
             "  sleep \"" + pause + "\"\ndone\n")
    last = ("echo \"yt-dlp (the run's shim): exit $rc without the cookies; once more with them\" >&2\n"
            "ck=$(mktemp)\n" f"cp {shlex.quote(ck)} \"$ck\"\n" "pace\n"
            f"{exe_q}{js} --cookies \"$ck\" \"$@\"\nrc=$?\nrm -f \"$ck\"\n") if have else ""
    body = "#!/bin/sh\n" + pace + without + again + last + "exit $rc\n"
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
    e["PP_YTDLP"] = os.path.join(ytdlp_shim(p, write=False), "yt-dlp")   # the release's own private routes
    #   (post_live_prefetch.YTDLP_PRIVATE reads PP_YTDLP) through the shim too: one downloader, one pace (09:25 ET)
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


def quarantine_queue(p, o):
    """The execution owner, 8 Dec 2026: only the current run's requests are served. The lock service serves its own
    queue (RUN/lock_precheck/requests/*.json) before the builder's folder (PP_LOCK_PRECHECK_EXTRA: this run's own since
    build 177); m1 never writes to that queue, so a file there was left by another run. Each one is moved to
    requests/stale_<UTC stamp>/ (kept, never deleted) before the service starts. -> [the files moved]."""
    import glob
    q = os.path.join(p["lock"], "requests")
    left = sorted(glob.glob(os.path.join(q, "*.json")))
    if left:
        d = os.path.join(q, "stale_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
        os.makedirs(d, exist_ok=True)
        for f in left:
            os.replace(f, os.path.join(d, os.path.basename(f)))
            o.say(f"  QUARANTINED a request another run left in the lock service's queue: {f} -> {d}")
    return left


_orig_start = LO.start


def start_m1(o, run_name="build172", strict=False):
    """lean_ops.start, after the lock service's own queue is emptied of what another run left (quarantine_queue)."""
    if not o.dry:
        quarantine_queue(o.p, o)
    return _orig_start(o, run_name, strict=strict)


def annotated(root, tag):
    """The commit of a LOCAL ANNOTATED tag, or None (absent, or a lightweight tag: never an approval)."""
    rc, kind = LO.sh(["git", "-C", root, "cat-file", "-t", f"refs/tags/{tag}"])
    if rc != 0 or kind.strip() != "tag":
        return None
    rc, sha = LO.sh(["git", "-C", root, "rev-parse", f"refs/tags/{tag}^{{commit}}"])
    return sha.strip() if rc == 0 and sha.strip() else None


def release_tag_guard(root=None):
    """THE APPROVED-TAG GUARD (the execution owner, 11 Dec 2026 15:40 ET, item 5: "make the guard accept, as the equal
    of origin, a LOCAL annotated tag ... keeping the old tag for rollback; the guard refuses any other divergence").
    -> (ok, why). Before any approval tag exists, the release head is read as since 2 Dec (head_committed: the
    committed branch head). Once one exists, the head must be an approval or rollback tag's commit. A lightweight tag
    under an approval tag's name is no approval: with it present and no annotated one, the guard refuses."""
    root = root or M1_RELEASE_WT
    named = [t for t in APPROVAL_TAGS if LO.sh(["git", "-C", root, "rev-parse", "-q", "--verify",
                                                 f"refs/tags/{t}"])[0] == 0]
    if not named:
        return True, "no approval tag yet: the release's committed head, as since 2 Dec"
    allowed = {t: annotated(root, t) for t in APPROVAL_TAGS + ROLLBACK_TAGS}
    if not any(allowed[t] for t in APPROVAL_TAGS):
        return False, f"{named} exists but is not a local ANNOTATED tag: no approval"
    head = LO.sh(["git", "-C", root, "rev-parse", "HEAD"])[1].strip()
    hit = [t for t, sha in allowed.items() if sha and sha == head]
    return (bool(hit), f"the release head {head[:12]} is {hit[0]}'s commit" if hit else
            f"the release head {head[:12]} is no approved tag's commit "
            f"({ {t: (v or '')[:12] for t, v in allowed.items()} }): an untagged divergence is refused")


def preconditions(o, run_name, launch=True, t0=None, deadline_s=None):
    """lean_ops' own preconditions, and milestone 1's: m1/ clean and committed, the manifest readable, the window set,
    the lock pre-check's decoder in lockstep with the release (decoder_lockstep)."""
    ok = _orig_preconditions(o, run_name, launch=launch, t0=t0, deadline_s=deadline_s)
    clean, bad = LO.tree_clean(REPO, ["m1"])
    ok &= LO.check("pp-m1's m1/ clean and committed", clean, "clean" if clean else f"{bad[:5]}", o.out)
    w = os.environ.get(WINDOW_ENV)
    ok &= LO.check("the admitted window set (PP_WINDOW_H, from --window-h)", bool(w), f"{w} h" if w else "unset", o.out)
    ok &= decoder_lockstep(o, o.p, copy=launch)
    good, why = release_tag_guard()
    ok &= LO.check("the release head is an approved tag's when an approval tag exists (the execution owner, 11 Dec "
                   "2026 15:40 ET, item 5)", good, why, o.out)
    import glob
    q = sorted(glob.glob(os.path.join(o.p["lock"], "requests", "*.json")))
    ok &= LO.check("the lock service's own queue holds no other run's request (only this run's folder is served)",
                   not q, "empty" if not q else f"{[os.path.basename(x) for x in q][:5]} (start quarantines them)",
                   o.out)
    return ok


def release_decoder(pipeline_dir):
    """The release's own lock pre-check decoder sha: ITS lock_precheck.decoder_sha() (sha256 over its CODE files), run
    in a child Python inside that release pipeline folder -> the 64-hex digest, or None when it cannot be computed."""
    rc, out = LO.sh([sys.executable, "-B", "-c", "import lock_precheck as L; print(L.decoder_sha())"], timeout=120,
                    cwd=pipeline_dir)
    v = out.strip().splitlines()[-1] if rc == 0 and out.strip() else ""
    return v if re.fullmatch(r"[0-9a-f]{64}", v) else None


def decoder_lockstep(o, p, copy=True):
    """THE LOCKSTEP (the execution owner, 3 Dec, after build 190: the seal read no lock answer for 1216 s because the
    builder's constant still named the pre-186b decoder 9326604699a7 while the service filed its answers under
    e72c2b85b4c8): the builder looks the lock service's answers up under pipeline/lock_precheck.DECODER, and the service
    (the release's code) files them under the release's decoder_sha. They must be one, or the launch is REFUSED here,
    before any paid step: checked on the m1-release worktree (the release copy is made from its committed head) and on
    the release copy itself when it exists (the code the lock service and the render run). copy=False (the start's own
    preconditions, before it moves the copy to the m1-release worktree's head: lean_ops.start): a copy left by an
    earlier run is the start's to replace, so it is named, not judged; the launch's preconditions after the start
    (copy=True) judge the copy the services run (8 Dec 2026, build 197: the first release change since build 190). -> ok."""
    import lock_precheck as LPB                           # the builder's (pp-m1 pipeline/ is first on the path)
    want = str(getattr(LPB, "DECODER", "") or "")
    ok = True
    for name, where in (("the m1-release worktree", os.path.join(M1_RELEASE_WT, "pipeline")),
                        ("the release copy", os.path.join(p["release"], "pipeline"))):
        if name == "the release copy" and not os.path.isfile(os.path.join(where, "lock_precheck.py")):
            continue
        if name == "the release copy" and not copy:
            sha = release_decoder(where)
            o.say(f"  [INFO] the release copy left by an earlier run ({sha[:12] if sha else 'not computable'}) is moved "
                  f"to the m1-release worktree's head by the start, then judged by the launch's own preconditions")
            continue
        sha = release_decoder(where)
        good = bool(sha) and len(want) >= 12 and sha.startswith(want)
        ok &= LO.check(f"the builder's lock pre-check DECODER is {name}'s decoder_sha (the lock service files its "
                       f"answers under it; build 190)", good,
                       f"builder {want or 'unset'}, {name} {sha[:12] if sha else 'not computable'}", o.out)
    return ok


def run_dir_outside(p, run_dir):
    """The render's run folder as the launcher sees it: inside the namespace it is under the overlaid runs/, whose
    writes land in RUN/ns/render/upper/runs (lean_ops.prepare_ns)."""
    return os.path.join(p["ns"], "render", "upper", "runs", os.path.basename(run_dir.rstrip("/")))


def build_env(o, p, run_name, window_h):
    """The build stage's environment: lean_ops' own, the window, and the builder's downloader first on its PATH."""
    benv = dict(LO.env_builder(p, run_name), **{WINDOW_ENV: f"{float(window_h):g}"})
    benv["PATH"] = ytdlp_shim(p, write=not o.dry) + os.pathsep + os.environ.get("PATH", "")   # the builder's downloader
    return benv


def seal_stage(o, p, build_no, build_id, manifest, sh_, benv, delivered=None, screen=False):
    """THE BUILD: m1/seal_manifest.py on ONE manifest, inside the build's share of the deadline -> (exit, the seal
    folder or None, seconds). delivered: the pins whose clips are never used again (default lean_ops.DELIVERED).
    screen: the episode's shortlist screen instead (--screen: the free rules, the render's lock and step A's first
    family on every candidate, recorded answers reused; it never seals)."""
    outf = os.path.join(p["logs"], f"{build_id}.outdir")
    left = sh_["build_at"] - o.clock()
    cmd = ["timeout", "--signal=TERM", f"--kill-after={LO.GRACE_S}", f"{max(1, int(left)) + LO.GRACE_S}", "python3",
           "-B", DRIVER, "--manifest", manifest, "--build-no", str(build_no), "--build-id", build_id,
           "--out-dir-file", outf, "--lock-precheck", "on", "--routing", "heimdall_first", "--since", LO.SINCE,
           "--work-dir", p["work"], "--deadline-at", f"{sh_['build_at']:.0f}", "--lock-requests", LO.REQUESTS,
           "--delivered", *(delivered or LO.DELIVERED), *(["--screen"] if screen else [])]
    tb = o.clock()
    rc = o.do(cmd, env=benv, timeout=left + LO.GRACE_S,
              log=os.path.join(p["logs"], f"{build_id}.{'screen' if screen else 'build'}.log"),
              what=(f"the screen (the lock and step A on the shortlist; its share: {left:.0f} s)" if screen else
                    f"the build (its share: {left:.0f} s)"))
    d = None
    if not o.dry:
        try:
            d = open(outf).read().strip()
        except OSError:
            d = None
    return rc, d, round(o.clock() - tb, 1)


def launch(o, build_no, deadline_s, t0=None, manifest=None, window_h=None, pin=None, revise_of=None, label=None):
    """lean_ops.launch with milestone 1's build, pin and fidelity guard (the rest as there). pin: RESUME (the execution
    owner, 2 Dec 19:00 ET): render an already SEALED pin (its M1_PLAN.json beside it): no build, no re-seal, no builder
    check; the render's own admission re-checks the seal, the window and its gates; then the fidelity guard and the
    delivery as always. revise_of (with pin; owner PBX, 2 Dec 2026 20:42 / 20:46 ET, 186b): a REVISION of the run made
    from that pin (pulse_check_run.sh --revise: replay.revise reuses its intermediates and regenerates only the revised
    sections, with the full final verification); the fidelity guard checks the plan AND fidelity.against the revised run,
    its record in FIDELITY_<build id>.json (the run's own FIDELITY.json is never overwritten). label: the first line of
    every delivered caption (default FIRST_LINE)."""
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
    benv = build_env(o, p, run_name, window_h)
    if resume:                                            # RESUME: the sealed pin's render, the build not run again
        d = os.path.dirname(os.path.abspath(resume))
        record["stages"]["build"] = {"skipped": f"resumed from the sealed pin {resume}", "seconds": 0.0}
        record["resume_of"] = resume
        o.say(f"  RESUME: the build is not run; the sealed pin {resume} goes to the render")
    else:
        d = None
    rc = 0
    if not resume:
        rc, d, secs = seal_stage(o, p, build_no, build_id, manifest, sh_, benv)
        record["stages"]["build"] = {"exit": rc, "seconds": secs}
    pin = (f"{d}/{PIN_NAME}" if d and os.path.exists(f"{d}/{PIN_NAME}") else None) if not o.dry or resume \
        else "<the pin>"
    run = os.path.basename(d) if d else "<the build's record>"
    if pin is None:
        o.say(f"  no pin (build exit {rc}): its one outcome line stands; no render, no delivery")
        return LO.finish(o, record, d)
    render_deliver(o, record, d, pin, run, sh_, run_name, build_id, window_h, revise_of=revise_of, label=label)
    return LO.finish(o, record, d)


def render_deliver(o, record, d, pin, run, sh_, run_name, build_id, window_h, revise_of=None, label=None):
    """The render of a SEALED pin, the fidelity guard, the delivery (each on the launch's one deadline); record["stages"]
    filled as before. -> {"stage": the last stage reached ("render" | "fidelity" | "delivery"), "ok": delivered (a dry
    run: would deliver), "run_dir", "exit", "said": the render log}."""
    import outcomes as OC
    from m1 import fidelity as FG
    p = o.p
    td = LO.tops()
    renv = dict(LO.env_instance(p, "render", run_name), **{WINDOW_ENV: f"{float(window_h):g}"})
    left = sh_["render_at"] - o.clock()
    if left <= 0:
        o.say("  the render's share is already used up: not started")
        if not o.dry:
            OC.amend_stage(run, "render", OC.DEADLINE_EXIT, 0.0, pin, "not started: no time left")
        return {"stage": "render", "ok": False, "exit": OC.DEADLINE_EXIT, "why": "not started: no time left"}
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
        return {"stage": "render", "ok": False, "exit": rc, "run_dir": run_dir, "said": said}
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
            return {"stage": "fidelity", "ok": False, "exit": 70, "run_dir": run_dir, "why": "; ".join(
                fid["differences"])[:600]}
    else:
        o.say("  WOULD CHECK the fidelity guard (m1/fidelity.py) on the render's records before any delivery")
    left = sh_["deadline_at"] - o.clock()
    if left < LO.DELIVERY_MIN_S and not o.dry:
        o.say(f"  the deadline: {max(0.0, left):.0f} s left, under the delivery's {LO.DELIVERY_MIN_S} s: NOT delivered")
        record["stages"]["delivery"] = {"exit": OC.DEADLINE_EXIT, "seconds": 0.0, "not_started": True}
        OC.amend_stage(run, "delivery", OC.DEADLINE_EXIT, 0.0, pin, f"not started: {max(0.0, left):.0f} s left")
        return {"stage": "delivery", "ok": False, "exit": OC.DEADLINE_EXIT, "run_dir": run_dir,
                "why": f"not started: {max(0.0, left):.0f} s left"}
    td_ = o.clock()
    rc = o.do(["timeout", "--signal=TERM", "--kill-after=10", f"{max(1, int(left))}",
               *LO.in_ns(p, "render", ["bash", "-c", 'cd pipeline && exec python3 -c "$0" "$@"', LO.DELIVER,
                                       run_dir or "<the render's run dir>", label or FIRST_LINE], td)],
              env=renv, timeout=left, log=os.path.join(p["logs"], f"{build_id}.delivery.log"),
              what=f"the delivery (the time left: {left:.0f} s)")
    record["stages"]["delivery"] = {"exit": rc, "seconds": round(o.clock() - td_, 1)}
    if not o.dry:
        OC.amend_stage(run, "delivery", rc, record["stages"]["delivery"]["seconds"], pin)
    return {"stage": "delivery", "ok": rc == 0, "exit": rc, "run_dir": run_dir}


# ── THE EPISODE (the owner, PBX 3 Dec 2026 00:59 ET; the execution owner's acceptance assignment, 01:00 ET) ──

EPISODE = {}                       # the running episode's record: launch_episode writes it, end_episode reads it
EPISODE_LABEL = "PULSE CHECK episode {n}: FOR OWNER REVIEW (pp-m1 / m1-release). Not published anywhere."
RENDER_NEED_S = 3300               # a second render's share: 2 Dec's renders took 2507-3051 s (builds 186-188)


def _ledger():
    """The spend day's ledger now -> (capped spent, uncapped in-house spent) in USD; (0, 0) when it cannot be read."""
    import spend_ceiling as SC
    try:
        d = SC.read(SC.ledger_path())
    except Exception:                                    # noqa: BLE001 (no ledger yet: nothing spent)
        return 0.0, 0.0
    heim = sum(float(v.get("usd_reported") or 0) for k, v in (d.get("by_backend") or {}).items() if not SC.capped(k))
    return round(SC.spent(d), 6), round(heim, 6)


def why_not_acceptance(c, ceiling_usd):
    """THE ACCEPTANCE's campaign rule (the owner, PBX 3 Dec 00:59 ET: "The acceptance spending ceiling remains $5 per
    day, inclusive of retries"; three consecutive episodes without intervention): the campaign's stop after two
    failures at one stage stands; the acceptance counts its OWN attempts (marked "acceptance"; the m1 campaign's 14 are
    its history) up to episode.ACCEPTANCE_MAX_ATTEMPTS; a launch's ceiling is at most $5.00 (the spend day's one ledger
    bounds every attempt and retry of that day)."""
    if c.get("stopped"):
        return f"the campaign is STOPPED ({c['stopped'].get('why')}): only the owner clears it"
    n = sum(1 for a in c["attempts"] if a.get("acceptance"))
    if n >= EP.ACCEPTANCE_MAX_ATTEMPTS:
        return f"the acceptance has had its {EP.ACCEPTANCE_MAX_ATTEMPTS} attempts"
    if float(ceiling_usd) > EP.ACCEPTANCE_DAY_USD + 1e-9:
        return f"the ceiling ${float(ceiling_usd):.2f} is above the acceptance's ${EP.ACCEPTANCE_DAY_USD:.2f} a spend day"
    return None


def acceptance_claim(build_no):
    """The episode's attempt: ATTEMPT_<spend day>.episode.<build>.json (created atomically like the day's attempt, one a
    build), marked "acceptance" with the owner's order on it and on its campaign entry; why_not_acceptance decides."""
    _marked_claim(build_no, "episode", why_not_acceptance, {"acceptance": True}, EP.ACCEPTANCE_ORDER)


def _marked_claim(build_no, kind, why_not, marks, order):
    """controls.claim with this launch's own attempt file ATTEMPT_<spend day>.<kind>.<build>.json, `why_not` deciding,
    and `marks` with the owner's order written on the attempt and on its campaign entry."""
    import controls as CT
    CT.attempt_path = lambda d, day: os.path.join(d, f"ATTEMPT_{day}.{kind}.{int(build_no)}.json")
    CT.why_not = why_not
    orig = CT.claim

    def claim(d, build_no_, ceiling_usd, now=None, pid=None):
        rec = orig(d, build_no_, ceiling_usd, now=now, pid=pid)
        lk = CT._locked(d)
        try:
            c = CT._campaign(d)
            c["attempts"][-1].update(marks, owner_order=order)
            CT._write(os.path.join(d, "CAMPAIGN.json"), c)
            path = CT.attempt_path(d, rec["day"])
            with open(path) as f:
                got = json.load(f)
            CT._write(path, dict(got, **marks, owner_order=order))
        finally:
            lk.close()
        return dict(rec, **marks)
    CT.claim = claim


def why_not_hand(c, ceiling_usd):
    """THE HAND ROUTE's campaign rule (the owner, PBX 10 Dec 2026 07:43 ET: "Deliver me a video with this new route"):
    the campaign's stop after two failures at one stage stands, and a launch's ceiling is at most $5.00 a spend day (the
    day's one ledger bounds every attempt of that day). Neither the acceptance's attempts (a hand attempt is never
    marked "acceptance") nor the m1 campaign's 14 of 2 Dec are this route's."""
    if c.get("stopped"):
        return f"the campaign is STOPPED ({c['stopped'].get('why')}): only the owner clears it"
    if float(ceiling_usd) > EP.ACCEPTANCE_DAY_USD + 1e-9:
        return f"the ceiling ${float(ceiling_usd):.2f} is above ${EP.ACCEPTANCE_DAY_USD:.2f} a spend day"
    return None


def _resume_episode(build_no):
    return (f"cd {REPO} && python3 -B m1/launch.py episode --build-no {build_no + 1} --ceiling-usd 5.00 "
            f"--deadline-s 10800 --telegram")


def _infra(ep, stage, why, preserved, resume):
    ep.update(outcome=EP.INFRA, stage=stage, why=why, preserved=preserved, resume=resume)


def _add(ep, stage, seconds, **info):
    """R6 (the execution owner, 11 Dec 2026 12:55 ET, the three-hour clock): one stage's elapsed seconds on the
    episode's own record."""
    if seconds is not None:
        ep.setdefault("clock", []).append(dict({"stage": stage, "seconds": round(float(seconds), 1)}, **info))


def stage_minutes(ep, record, p):
    """R6: the episode's elapsed minutes by stage: its own clock (the enumeration, the screen with the pair checks it
    asks, our words, the editor, the seal) and the render's own records (the render to its last frame, the gates and
    verify from the run's status.json, the Telegram delivery) -> {stage: minutes}."""
    out = {}
    for c in ep.get("clock") or []:
        out[c["stage"]] = out.get(c["stage"], 0.0) + float(c["seconds"])
    st = (record or {}).get("stages") or {}
    gates = None
    rd = ep.get("run_dir") or next((r.get("run_dir") for r in reversed(ep.get("renders") or []) if r.get("run_dir")),
                                   None)
    if rd and p:
        try:
            with open(os.path.join(run_dir_outside(p, rd), "status.json")) as f:
                ss = {x["name"]: float(x.get("seconds") or 0) for x in json.load(f).get("stages") or []}
            gates = ss.get("gates", 0.0) + ss.get("verify", 0.0)
        except (OSError, ValueError, TypeError, KeyError):
            gates = None
    if (st.get("render") or {}).get("seconds") is not None:
        out["render"] = float(st["render"]["seconds"]) - (gates or 0.0)
        if gates is not None:
            out["gates"] = gates
    if (st.get("delivery") or {}).get("seconds") is not None:
        out["Telegram"] = float(st["delivery"]["seconds"])
    return {k: round(v / 60.0, 1) for k, v in out.items()}


def _ep_save(ep):
    if ep.get("dir") and os.path.isdir(ep["dir"]):
        EP.write(os.path.join(ep["dir"], "EPISODE.json"), {k: v for k, v in ep.items() if k != "record"})


def _ep_finish(o, ep, d):
    """The episode's launch ends: its record saved, the launch record written as lean_ops.finish writes it."""
    ep["stage_minutes"] = stage_minutes(ep, ep.get("record"), getattr(o, "p", None))    # R6
    if not o.dry:
        _ep_save(ep)
    rec = ep.get("record")
    return LO.finish(o, rec, d) if rec else 0


def render_cause(said):
    """The render's own verdict lines ("=== VERDICT: HOLD ..." and its "HOLD:" lines), or the last lines of a render
    that stopped without one -> (text, had_verdict)."""
    try:
        t = open(said, errors="replace").read()[-8000:]
    except (OSError, TypeError):
        return "the render wrote no log", False
    m = re.search(r"=== VERDICT: ([^\n]*)\n((?:[ \t]+HOLD:[^\n]*\n?)*)", t)
    if m:
        holds = "; ".join(x.strip() for x in m.group(2).splitlines() if x.strip())
        return (f"VERDICT {m.group(1).split(' ===')[0].strip()}" + (f": {holds}" if holds else ""))[:600], True
    last = [x.strip() for x in t.splitlines() if x.strip()][-3:]
    return ("no verdict (the render stopped): " + " | ".join(last))[:600], False


def launch_episode(o, build_no, deadline_s, t0=None, episode_no=None, windows=EP.WINDOWS):
    """THE EPISODE (lean_ops.launch's place in `episode` mode): the live pool's line-ups at the narrowest window of
    `windows` that has any (m1/lineups.py, free; never a delivered clip: episode.delivered_pins); THE ORDER OF PAID
    STEPS (the execution owner, 9 Dec 2026 22:50 ET, D): the free filters and the deterministic ranking
    (editor.ranked_candidates), the screen on that short list inside its own time budget (_screen_short_list: recorded
    answers first), and only when a line-up survived it, the editor's one call on the survivors as screened
    (m1/editor.py: up to three ranked line-ups, alternates for every slot), each choice's manifest
    (m1/write_manifest.py), the seal (m1/seal_manifest.py: a refused clip falls to its alternate there), and for the
    first SEALED pin the proven path unchanged (render_deliver: the release's render and final gates, the fidelity
    guard, the Telegram review delivery). Recovery: a refused line-up falls to the editor's next choice, then to the next
    window, where the editor is asked again with every refusal named and refused line-ups left out; an infrastructure
    failure at the seal runs the same manifest once more (the router serves every recorded paid answer, so nothing is
    paid twice); the editor's call with no answer is asked once more; a render that stopped WITHOUT a verdict runs once
    more when its share allows; a verdict HOLD is never retried or relaxed. -> lean_ops.finish's code; the outcome
    (exactly one of DELIVERED, EDITORIAL ABSTENTION, INFRASTRUCTURE FAILURE) is EPISODE's."""
    import spend_ceiling as SC
    p, t0 = o.p, (o.clock() if t0 is None else t0)
    sh_ = LO.shares(t0, deadline_s)
    run_name = f"build{build_no}"
    stamp = datetime.fromtimestamp(t0, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base_id = f"b{build_no}-{stamp}-m1"
    ep_dir = os.path.join(EP.EP_ROOT, f"episode_b{build_no}_{stamp}")
    ep = EPISODE
    capped0, inhouse0 = _ledger()
    ep.update({"schema": "pp.m1.episode/1", "build_no": build_no, "episode_no": episode_no, "t0": t0,
               "deadline_s": deadline_s, **sh_, "dir": ep_dir, "windows": [], "seals": [], "outcome": None,
               "ledger_at_start": {"capped": capped0, "inhouse": inhouse0}})
    o.say(f"EPISODE{' ' + str(episode_no) if episode_no else ''} build {build_no} "
          f"({'DRY RUN: nothing is executed' if o.dry else 'live'}): windows {', '.join(f'{w:g}' for w in windows)} h; "
          f"its record {ep_dir}/EPISODE.json")
    o.say(f"  R3 the one deadline: {deadline_s} s; the build's share (line-ups, editor, seals) to "
          f"+{sh_['build_at'] - t0:.0f} s, the render's to +{sh_['render_at'] - t0:.0f} s, the delivery's to "
          f"+{deadline_s} s")
    if not LO.preconditions(o, run_name, launch=True, t0=t0, deadline_s=deadline_s):
        if not o.dry:
            o.say("REFUSED: a precondition failed; nothing was started")
            _infra(ep, "preflight", "a launch precondition failed (the run log names it)", "nothing was started",
                   _resume_episode(build_no))
            return _ep_finish(o, ep, None)
        o.say("DRY RUN: a precondition FAILS, so a live launch would be REFUSED here; the commands it would run:")
    if not o.dry:
        os.makedirs(ep_dir, exist_ok=True)
        os.makedirs(p["logs"], exist_ok=True)
    record = {"build_no": build_no, "build_id": base_id, "t0": t0, "deadline_s": deadline_s, **sh_, "stages": {},
              "ceiling_usd": SC.cap_usd(), "episode": ep_dir, "milestone": 1}
    ep["record"] = record
    o.window = (t0, None)
    pins = EP.delivered_pins(LO.DELIVERED, REPO)
    ep["delivered_pins"] = pins
    if not o.dry:                                     # ruling 87's own probe when the health reads plan_b (build
        hp = os.path.join(ep_dir, "heimdall_probe.log")  # 194: a stale plan_b narrowed vision to one back-end)
        o.do(["timeout", "--signal=TERM", "--kill-after=10", "600", "python3", "-B", "m1/tools/heimdall_probe.py"],
             env=build_env(o, p, run_name, windows[0]), timeout=600, log=hp,
             what="the Heimdall health check: ruling 87's probe when it reads plan_b (free)")
        try:
            ep["heimdall_health"] = [x.strip() for x in open(hp) if x.startswith(("HEIMDALL", "  probe"))]
        except OSError:
            ep["heimdall_health"] = None
    refused = {"keys": [], "notes": [], "moments": EP.recorded_refusals(),    # C: recorded answers first (free)
               "delivered": EP.delivered_stories(pins),                       # what the owner has already had
               "verdicts": EP.recorded_verdicts(),                            # item 4 (8 Dec 22:50 ET): shown
               "evidence": EP.recorded_evidence()}                            # (2), 9 Dec 23:30 ET: it orders
    ep["recorded_refusals"] = len(refused["moments"])
    ep["screens"], ep["fallbacks"] = [], []
    if BANK_FIRST:                                    # R2 (the execution owner, 11 Dec 2026 12:55 ET): the bank's own
        got = _bank_route(o, ep, p, build_no, base_id, record, sh_, pins, refused, windows, run_name,  # line-ups
                          episode_no)                                                                # first
        if got is not None:
            return got
        if BANK_ONLY["on"] and not o.dry:            # the order of 14:30 ET, 2: a same-day attempt on the bank alone
            tried = (ep.get("bank_route") or {}).get("tried") or []
            ep.update(outcome=EP.ABSTENTION, stage="editorial", bank_only=True,
                      why=("a bank-only attempt (the execution owner, 11 Dec 2026 14:30 ET): " +
                           ("; ".join(f"{t['choice']} at {t['window_h']:g} h refused: {t.get('refused')}" for t in tried)
                            if tried else "the bank made no line-up to screen") +
                           "; the walk is not run on this attempt (its rule G needs $2.45 of room)")[:900])
            return _ep_finish(o, ep, None)
    seals, short, money = len(ep["seals"]), None, None
    for w in windows:
        wrec = {"window_h": w}
        ep["windows"].append(wrec)
        env = build_env(o, p, run_name, w)
        left = sh_["build_at"] - o.clock()
        if left < EP.SEAL_NEED_S and not o.dry:
            short = wrec["stopped"] = f"{left:.0f} s left of the build's share (a seal needs {EP.SEAL_NEED_S} s)"
            break
        lj, _lu0, rc = _lineups_at(o, ep, ep_dir, w, env, sh_, pins)
        wrec["lineups_exit"] = rc
        if o.dry:
            o.say("  DRY RUN: then the short list (free) screened in rank order inside the screen's budget (the lock, "
                  "step A and the second listen), the editor (m1/editor.py, one model call) on what survived, its "
                  "manifest (m1/write_manifest.py), the seal, and the render of the first sealed pin:")
            seal_stage(o, p, build_no, f"{base_id}-scr1", "<the choice's shortlist manifest>", sh_, env, delivered=pins,
                       screen=True)
            seal_stage(o, p, build_no, base_id, "<the editor's manifest>", sh_, env, delivered=pins)
            render_deliver(o, record, None, "<the pin>", "<the seal>", sh_, run_name, base_id, w,
                           label=EPISODE_LABEL.format(n=episode_no or ""))
            return _ep_finish(o, ep, None)
        if rc != 0:
            _infra(ep, "line-ups", f"m1/lineups.py exit {rc} at {w:g} h (its log lineups_w{w:g}.log)",
                   f"nothing paid; the episode folder {ep_dir}", _resume_episode(build_no))
            return _ep_finish(o, ep, None)
        with open(lj) as f:
            lu = json.load(f)
        wrec["lineups"] = len({(x["story"], frozenset(x["ids"])) for x in lu["lineups"]})
        wrec["stories"] = len({x["story"] for x in lu["lineups"]})
        if not lu["lineups"]:
            o.say(f"  {w:g} h: no line-up lands the runtime: the next window")
            continue
        cj = os.path.join(ep_dir, f"choices_w{w:g}.json")
        exf = os.path.join(ep_dir, f"refused_w{w:g}.json")
        survivors, finals = _screen_short_list(o, ep, p, build_no, base_id, w, wrec, lj, lu, env, sh_, pins, refused)
        if survivors is None:
            return _ep_finish(o, ep, None)
        if wrec.get("money") and not survivors:            # G: no further screen could be finished: stop here
            money = wrec["money"]
            break
        if not survivors:
            o.say(f"  {w:g} h: no line-up of the short list passed the screen before the editor "
                  f"({wrec.get('screen_stopped') or 'every one screened'}): the next window, no editor call")
            continue
        ok, room, need = _room_to_finish(o, "editor")
        if not ok:
            money = wrec["stopped"] = _money_why("editor", room, need)
            break
        EP.write(exf, dict(refused, survivors=[finals[json.dumps(k_)] for k_ in survivors]))   # D: the editor's
        #   one call on what survived the screen, as screened (a filler-completed line-up included)
        t_e = o.clock()
        for tries in (1, 2):                              # a call with no answer is asked once more
            left = min(sh_["build_at"] - o.clock(), 900)
            rc = o.do(["timeout", "--signal=TERM", "--kill-after=10", f"{max(1, int(left))}", "python3", "-B",
                       "m1/editor.py", "--lineups", lj, "--out", cj, "--exclude", exf, "--deadline-at",
                       f"{sh_['build_at']:.0f}"], env=env, timeout=left,
                      log=os.path.join(ep_dir, f"editor_w{w:g}_{tries}.log"),
                      what=f"the editor at {w:g} h (one model call)")
            if rc != 3:
                break
        _add(ep, "editor", o.clock() - t_e, window_h=w)
        wrec["editor_exit"] = rc
        try:
            with open(cj) as f:
                ch = json.load(f)
        except (OSError, ValueError):
            ch = {}
        wrec["editor"] = {k: ch.get(k) for k in ("decision", "why", "candidates", "without_alternates", "refused",
                                                  "calls", "answered_by", "editor_note")}
        ep["editor_note"] = ch.get("editor_note") or ep.get("editor_note")
        if rc != 0:
            _infra(ep, "editor", f"m1/editor.py exit {rc}: {ch.get('error') or ch.get('why') or 'no record'}"[:600],
                   f"the line-ups at {w:g} h (free) in {ep_dir}", _resume_episode(build_no))
            return _ep_finish(o, ep, None)
        if ch["decision"] == "abstain":
            o.say(f"  {w:g} h: the editor abstained: {ch.get('why')}")
            continue
        for k, choice in enumerate(ch["choices"], 1):
            if seals >= EP.MAX_SEALS:
                break
            left = sh_["build_at"] - o.clock()
            if left < EP.SEAL_NEED_S:
                short = wrec["stopped"] = f"{left:.0f} s left of the build's share (a seal needs {EP.SEAL_NEED_S} s)"
                break
            same = finals.get(json.dumps(EP.survivor_key(choice)))
            if same and (choice.get("again_after") or
                         [s_["pick"] for s_ in same["slots"]] != [s_["pick"] for s_ in choice["slots"]] or
                         EP.slots_refused(same["slots"], lu, refused, picks_only=True)):
                same = None                             # a retry, another order, or a PICK refused since: screened
            if same:                                    # the seal's fallbacks: the screened alternates first, then
                picks = [x["pick"] for x in same["slots"]]  # the editor's (build 200: a screened slot can have none),
                same = dict(same, slots=[                   # each refused since left out (build 201)
                    {"pick": ss["pick"], "alternates": EP.live_alternates(list(dict.fromkeys(
                        [a for a in list(ss.get("alternates") or []) + list(cs.get("alternates") or [])
                         if a not in set(picks)])), i, picks, lu, refused)[:2]}
                    for i, (ss, cs) in enumerate(zip(same["slots"], choice["slots"]))])
            try:                                        # D: the survivor itself when the editor kept it as screened
                final, why = (dict(choice, slots=same["slots"], screened_before_the_editor=True,
                                   **{x: same[x] for x in ("supply_exception", "filled_from_story") if same.get(x)}),
                              None) if same else \
                    _screen_choice(o, ep, p, build_no, base_id, w, k, choice, lj, lu, env, sh_, pins, refused)
            except _ScreenFailed as e:
                _infra(ep, "screen", str(e)[:600], f"the line-ups and choices at {w:g} h in {ep_dir}; every recorded "
                       f"answer", _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            if final is None:
                refused["keys"].append(EP.exclude_key(choice))
                refused["notes"].append(EP.refusal_note(choice, {"stage": "the screen", "why": why}))
                o.say(f"  choice {k} at {w:g} h refused before any seal: {why[:300]}")
                continue
            man = os.path.join(ep_dir, f"manifest_w{w:g}_{k}.json")
            chf = man[:-5] + ".choice.json"
            EP.write(chf, final)
            rc = o.do(["python3", "-B", "m1/write_manifest.py", "--choice", chf, "--lineups", lj, "--out-json", man,
                       "--out-md", man[:-5] + ".md"], env=env, timeout=120,
                      log=os.path.join(ep_dir, f"manifest_w{w:g}_{k}.log"), what=f"choice {k}'s manifest (free)")
            if rc != 0:
                refused["keys"].append(EP.exclude_key(choice))
                refused["notes"].append(EP.refusal_note(choice, {"stage": "the manifest", "why":
                                                                 f"m1/write_manifest.py exit {rc}"}))
                continue
            ok, room, need = _room_to_finish(o, "seal")
            if not ok:
                money = wrec["stopped"] = _money_why("seal", room, need)
                break
            for attempt in (1, 2):
                seals += 1
                bid = base_id if seals == 1 else f"{base_id}-s{seals}"
                rc, d, secs = seal_stage(o, p, build_no, bid, man, sh_, env, delivered=pins)
                _add(ep, "seal", secs, window_h=w)
                res = EP.seal_result(d)
                kind = EP.classify_seal(res)
                ep["seals"].append({"build_id": bid, "window_h": w, "choice": k, "manifest": man, "exit": rc,
                                    "seconds": secs, "seal_dir": d, "result": res, "kind": kind})
                record["stages"][f"build_{seals}"] = {"exit": rc, "seconds": secs, "kind": kind}
                o.say(f"  the seal {bid}: {kind}: {(res or {}).get('outcome')} at {(res or {}).get('stage')}: "
                      f"{str((res or {}).get('why'))[:300]}")
                _ep_save(ep)
                if kind != "infrastructure" or attempt == 2 or seals >= EP.MAX_SEALS or \
                        sh_["build_at"] - o.clock() < EP.SEAL_NEED_S:
                    break
                o.say("  an infrastructure failure at the seal: the same manifest once more (the router serves every "
                      "recorded paid answer)")
            if kind == "sealed":
                return _render_episode(o, ep, record, d, man, final, w, sh_, run_name, bid, episode_no)
            if kind == "infrastructure":
                stage = (res or {}).get("stage") or "no record"
                _infra(ep, f"seal ({stage})", f"{(res or {}).get('outcome') or f'exit {rc}'}: "
                                              f"{(res or {}).get('why') or 'the seal wrote no record'}"[:600],
                       f"the manifest {man}; the seal folder {d}; every recorded paid answer (the router's replies)",
                       f"cd {REPO} && python3 -B m1/launch.py run --build-no {build_no + 1} --manifest {man} "
                       f"--window-h {w:g} --deadline-s 7200 --ceiling-usd 5.00 --owner-override \"<the owner's "
                       f"words>\" --telegram")
                return _ep_finish(o, ep, d)
            new = EP.refusals_of(d)                     # A: what the seal refused is never offered again
            refused["moments"] += new
            _merge_verdicts(refused, d)
            _merge_evidence(refused, d)
            refused["keys"].append(EP.exclude_key(final))
            refused["notes"].append(EP.refusal_note(final, res))
            mine = {c for s_ in final["slots"] for c in [s_["pick"], *s_.get("alternates", [])]}
            if not final.get("again_after") and any(x.get("cut") in mine for x in new) and \
                    seals < EP.MAX_SEALS and sh_["build_at"] - o.clock() >= 2 * EP.SEAL_NEED_S:
                again = dict(final, again_after=res)        # B: the same story once more: its refused cuts out, an
                ch["choices"].insert(k, again)              #   exhausted supporting slot filled from the story
                o.say(f"  the seal refused cuts of choice {k}: the same choice once more, without them (B)")
        if seals >= EP.MAX_SEALS or short or money:
            break
    whys = []
    for x in ep["windows"]:
        e = x.get("editor") or {}
        whys.append(f"{x['window_h']:g} h: " + (x.get("stopped") or (
            "no line-up lands the runtime" if not x.get("lineups") else
            f"the editor abstained ({e.get('why')})" if e.get("decision") == "abstain" else
            f"{len([s for s in ep['seals'] if s['window_h'] == x['window_h']])} line-up(s) refused by the checks")))
    unfinished = [u for x in ep["windows"] for u in (x.get("unfinished") or [])]
    if money:
        _infra(ep, "spend room", money, f"the episode folder {ep_dir}; every recorded answer",
               _resume_episode(build_no))
    elif short and not ep["seals"]:
        _infra(ep, "build share", f"the deadline's build share ran out before a seal: {short}",
               f"the episode folder {ep_dir}", _resume_episode(build_no))
    elif unfinished and not ep["seals"] and not any(x.get("survivors") for x in ep["windows"]):
        _infra(ep, "screen (unanswered)",                # the execution owner's rule (9 Dec 22:50 ET, E): never turn
               f"no line-up reached the editor, and {len(unfinished)} line-up(s) of the short list were left "  # an
               f"unfinished for want of answers (no answer is never a refusal): " +              # infrastructure
               "; ".join(f"the line-up opened by {u['key'][1][:8]}: {', '.join(u['unanswered'])}"     # outcome into
                         for u in unfinished[:4]),
               f"the episode folder {ep_dir}; every recorded answer", _resume_episode(build_no))  # a refusal (10 Dec:
        #   the out edge (Heimdall) and the paid visual check now run in the screen, so an outage there ends here)
    else:
        ep.update(outcome=EP.ABSTENTION, stage="editorial",
                  why="no suitable material passed: " + "; ".join(whys) + (
                      "; refusals: " + " | ".join(refused["notes"]) if refused["notes"] else ""))
    return _ep_finish(o, ep, None)


BANK_FIRST = True        # R2 (the execution owner, 11 Dec 2026 12:55 ET): line-ups made ENTIRELY of banked clips first
BANK_TRIES = 3           # at most this many bank line-ups an episode (each: its screen, its words, its seal)


def _lineups_at(o, ep, ep_dir, w, env, sh_, pins):
    """The line-ups at w h (m1/lineups.py, free), enumerated ONCE an episode: the bank route (R2) and the walk read the
    same file. -> (its path, the line-ups or None (a dry run, a failure), the exit code)."""
    lj = os.path.join(ep_dir, f"lineups_w{w:g}.json")
    done = ep.setdefault("lineups_exit", {})
    if f"{w:g}" not in done:
        left = sh_["build_at"] - o.clock()
        t0 = o.clock()
        done[f"{w:g}"] = o.do(["timeout", "--signal=TERM", "--kill-after=10", f"{max(1, int(left))}", "python3", "-B",
                               "-u", "m1/lineups.py", "--story-hours", f"{w:g}", "--top", "0", "--json", lj,
                               "--delivered", *pins], env=env, timeout=left,
                              log=os.path.join(ep_dir, f"lineups_w{w:g}.log"), what=f"the line-ups at {w:g} h (free)")
        _add(ep, "enumeration", o.clock() - t0, window_h=w)
    rc = done[f"{w:g}"]
    if rc != 0 or o.dry:
        return lj, None, rc
    with open(lj) as f:
        return lj, json.load(f), rc


def bank_lineups(lu, bank, now):
    """R2: the enumeration's line-ups made ENTIRELY of banked clips, each in its banked role (the opener banked as an
    opener, every support as a support), none past its expiry; the stories' playable cuts narrowed to the banked
    ones, so a slot's alternates and any filler come from the bank too. -> the narrowed line-ups (lineups.py's
    format), or None when the bank makes none."""
    from m1 import bankfile as BF
    live = {c: x for c, x in (bank.get("banked") or {}).items()
            if BF.when(x.get("expires_at")) is None or BF.when(x.get("expires_at")) > now}
    hook = {c for c, x in live.items() if "hook" in (x.get("roles") or [])}
    clip = {c for c, x in live.items() if "clip" in (x.get("roles") or [])}
    mine = [x for x in lu.get("lineups") or [] if x["ids"] and x["ids"][0] in hook and
            all(i in clip for i in x["ids"][1:])]
    if not mine:
        return None
    stories = {sid: dict(st, playable=[c for c in st.get("playable") or [] if c.get("id") in live])
               for sid, st in (lu.get("stories") or {}).items()}
    return dict(lu, lineups=mine, stories=stories, bank={"openers": len(hook), "supports": len(clip)})


def _bank_words(o, ep, w, k, final, blu, env, sh_):
    """R3 and its amendment 1: our own words for one screened bank line-up (m1/writer.py: at least five closing lines a
    round, the value check's refusals shown, one rewrite round) -> the writer's record, or None (no usable answer)."""
    cuts = EP.cut_index(blu)
    segs = [{"channel_id": (cuts.get(s_["pick"]) or {}).get("channel_id"),
             "channel_name": (cuts.get(s_["pick"]) or {}).get("channel"),
             "text": (cuts.get(s_["pick"]) or {}).get("text")} for s_ in final["slots"]]
    sj = os.path.join(ep["dir"], f"words_w{w:g}_{k}.segs.json")
    wj = os.path.join(ep["dir"], f"words_w{w:g}_{k}.json")
    EP.write(sj, segs)
    left, t_w = min(sh_["build_at"] - o.clock(), 900), o.clock()
    rc = o.do(["timeout", "--signal=TERM", "--kill-after=10", f"{max(1, int(left))}", "python3", "-B", "m1/writer.py",
               "--segs", sj, "--headline", str(final.get("headline") or ""), "--out", wj, "--deadline-at",
               f"{sh_['build_at']:.0f}", "--cuts", ",".join(s_["pick"] for s_ in final["slots"])], env=env,
              timeout=left, log=wj[:-5] + ".log", what=f"our own words for {k} at {w:g} h (m1/writer.py: R3)")
    _add(ep, "words", o.clock() - t_w, window_h=w, choice=k)
    try:
        with open(wj) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return None
    return got if rc == 0 and got.get("editor") and got.get("closing") else None


def _bank_route(o, ep, p, build_no, base_id, record, sh_, pins, refused, windows, run_name, episode_no):
    """R2, THE EPISODE BUILDS FROM THE BANK FIRST (the execution owner, 11 Dec 2026 12:55 ET): before the walk, at each
    window narrowest first, the line-ups made ENTIRELY of banked clips (bank_lineups: alternates from the bank too)
    in the deterministic ranking (editor.ranked_candidates: every recorded refusal and delivered story left out), each
    through the screen (its single-clip answers on record: only the pair-dependent step A is paid there), our own words
    (m1/writer.py, R3), its manifest and the seal (the second family after the predecessor, the blind clips-alone
    verdict and the words' checks), and the first SEALED pin rendered and delivered on the proven path. Every rule
    of the walk holds: G before each paid stage, the build's share, MAX_SEALS, an infrastructure failure ends the
    episode. -> the episode's finish when it ended here, or None: the bank made no line-up that sealed, and the walk
    follows (its refusals already in the registry)."""
    from m1 import bankfile as BF
    from m1 import editor as ED
    br = ep["bank_route"] = {"windows": [], "tried": []}
    if o.dry:
        o.say("  DRY RUN: R2 first: at each window the line-ups made only of banked clips (docs/m1/bank/BANK.json), each "
              "screened, given our own words (m1/writer.py) and sealed; only if none seals, the walk below:")
        return None
    tries = 0
    for w in windows:
        wb = {"window_h": w}
        br["windows"].append(wb)
        if sh_["build_at"] - o.clock() < EP.SEAL_NEED_S or tries >= BANK_TRIES or len(ep["seals"]) >= EP.MAX_SEALS:
            wb["stopped"] = "the build's share, the bank's tries or the episode's seals"
            break
        env = build_env(o, p, run_name, w)
        lj, lu, rc = _lineups_at(o, ep, ep["dir"], w, env, sh_, pins)
        if rc != 0:
            _infra(ep, "line-ups", f"m1/lineups.py exit {rc} at {w:g} h (its log lineups_w{w:g}.log)",
                   f"nothing paid; the episode folder {ep['dir']}", _resume_episode(build_no))
            return _ep_finish(o, ep, None)
        blu = bank_lineups(lu, BF.read(BF.PATH), datetime.now(timezone.utc))
        wb["bank_lineups"] = len((blu or {}).get("lineups") or [])
        if not blu:
            o.say(f"  R2 {w:g} h: the bank makes no line-up at this window")
            continue
        bj = os.path.join(ep["dir"], f"bank_lineups_w{w:g}.json")
        EP.write(bj, blu)
        cands, _c, _s, _r, without = ED.ranked_candidates(blu, refused, need_alternates=False)   # 17:50 ET, item 2:
        #   no alternate is required on the bank route (each clip passed every per-clip check; a refused pair check
        #   moves on to the next bank line-up)
        wb.update(candidates=len(cands), without_alternates=without, bank=blu["bank"])
        o.say(f"  R2 {w:g} h: {wb['bank_lineups']} line-up(s) made only of banked clips; {len(cands)} on the short list")
        for c in cands:
            if tries >= BANK_TRIES or sh_["build_at"] - o.clock() < EP.SEAL_NEED_S:
                break
            pre = EP.choice_of(c, w, need_alternates=False)
            if pre is None:
                continue
            tries += 1
            k = f"bank{tries}"
            t = {"window_h": w, "choice": k, "story": c["story"], "picks": [s_["pick"] for s_ in pre["slots"]]}
            br["tried"].append(t)
            for stage in ("screen",):
                ok, room, need = _room_to_finish(o, stage, BANK_FINISH_USD)
                if not ok:
                    _infra(ep, "spend room", _money_why(stage, room, need, BANK_FINISH_USD), f"the episode folder {ep['dir']}",
                           _resume_episode(build_no))
                    return _ep_finish(o, ep, None)
            try:
                final, why = _screen_choice(o, ep, p, build_no, base_id, w, k, pre, bj, blu, env, sh_, pins, refused)
            except _ScreenFailed as e:
                _infra(ep, "screen (the bank route)", str(e)[:600], f"the episode folder {ep['dir']}; every recorded "
                       f"answer", _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            if final is None:
                t["refused"] = f"the screen: {why}"[:400]
                refused["keys"].append(EP.exclude_key(pre))
                refused["notes"].append(EP.refusal_note(pre, {"stage": "the screen", "why": why}))
                continue
            ok, room, need = _room_to_finish(o, "editor", BANK_FINISH_USD)             # the words take the editor's place and share
            if not ok:
                _infra(ep, "spend room", _money_why("editor", room, need, BANK_FINISH_USD), f"the episode folder {ep['dir']}",
                       _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            words = _bank_words(o, ep, w, k, final, blu, env, sh_)
            if words is None:
                _infra(ep, "the writer", f"m1/writer.py gave no usable answer for {k} at {w:g} h", f"the screened "
                       f"line-up in {ep['dir']}; every recorded answer", _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            t["words"] = {"landed": words.get("landed"), "closing": words.get("closing"), "title": words.get("title")}
            final = dict(final, closing=list(words["closing"])[:3], title=words.get("title") or final["headline"],
                         caption=words.get("caption") or words.get("title") or final["headline"],
                         title_alternates=[x for x in [words.get("title_alt")] if x], bridges={},
                         editor=words["editor"], screen_only=False, bank_route=True,
                         why=f"the bank route (R2): a line-up made only of banked clips, its single-clip answers on "
                             f"record; our own words by m1/writer.py ({'a closing line landed' if words.get('landed') else 'no line passed the value check before the seal'})")
            man = os.path.join(ep["dir"], f"manifest_w{w:g}_{k}.json")
            chf = man[:-5] + ".choice.json"
            EP.write(chf, final)
            rc = o.do(["python3", "-B", "m1/write_manifest.py", "--choice", chf, "--lineups", bj, "--out-json", man,
                       "--out-md", man[:-5] + ".md"], env=env, timeout=120,
                      log=os.path.join(ep["dir"], f"manifest_w{w:g}_{k}.log"), what=f"{k}'s manifest (free)")
            if rc != 0:
                _infra(ep, "manifest (the bank route)", f"m1/write_manifest.py exit {rc} on {k}",
                       f"the episode folder {ep['dir']}", _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            ok, room, need = _room_to_finish(o, "seal", BANK_FINISH_USD)
            if not ok:
                _infra(ep, "spend room", _money_why("seal", room, need, BANK_FINISH_USD), f"the episode folder {ep['dir']}",
                       _resume_episode(build_no))
                return _ep_finish(o, ep, None)
            for attempt in (1, 2):
                n = len(ep["seals"]) + 1
                bid = base_id if n == 1 else f"{base_id}-s{n}"
                rc, d, secs = seal_stage(o, p, build_no, bid, man, sh_, env, delivered=pins)
                _add(ep, "seal", secs, window_h=w)
                res = EP.seal_result(d)
                kind = EP.classify_seal(res)
                ep["seals"].append({"build_id": bid, "window_h": w, "choice": k, "manifest": man, "exit": rc,
                                    "seconds": secs, "seal_dir": d, "result": res, "kind": kind, "bank_route": True})
                record["stages"][f"build_{n}"] = {"exit": rc, "seconds": secs, "kind": kind}
                o.say(f"  the seal {bid} (R2, {k}): {kind}: {(res or {}).get('outcome')} at {(res or {}).get('stage')}"
                      f": {str((res or {}).get('why'))[:300]}")
                _ep_save(ep)
                if kind != "infrastructure" or attempt == 2 or len(ep["seals"]) >= EP.MAX_SEALS or \
                        sh_["build_at"] - o.clock() < EP.SEAL_NEED_S:
                    break
            if kind == "sealed":
                ep["route"] = "bank"
                return _render_episode(o, ep, record, d, man, final, w, sh_, run_name, bid, episode_no)
            if kind == "infrastructure":
                _infra(ep, f"seal ({(res or {}).get('stage') or 'no record'})", f"{(res or {}).get('outcome') or rc}:"
                       f" {(res or {}).get('why') or 'the seal wrote no record'}"[:600], f"the manifest {man}; the seal "
                       f"folder {d}", _resume_episode(build_no))
                return _ep_finish(o, ep, d)
            t["refused"] = f"the seal: {(res or {}).get('stage')}: {(res or {}).get('why')}"[:400]
            refused["moments"] += EP.refusals_of(d)
            _merge_verdicts(refused, d)
            _merge_evidence(refused, d)
            refused["keys"].append(EP.exclude_key(final))
            refused["notes"].append(EP.refusal_note(final, res))
    br["outcome"] = "no bank line-up sealed: the walk follows"
    o.say(f"  R2: {br['outcome']} ({len(br['tried'])} bank line-up(s) tried)")
    return None


class _ScreenFailed(Exception):
    """The screen answered nothing twice (no SCREEN.json): an infrastructure failure, never a refusal."""


def _merge_evidence(refused, d):
    """(2): one new seal's or screen's recorded answers joined to the ranking's evidence (episode.evidence_of)."""
    for cut, rows in EP.evidence_of(d).items():
        refused.setdefault("evidence", {}).setdefault(cut, []).extend(rows)


def _merge_verdicts(refused, d):
    """A seal's or a screen's recorded answers joined to the registry's per-cut notes (the editor's next call shows
    them: the execution owner, 8 Dec 2026 22:50 ET, item 4)."""
    v = refused.setdefault("verdicts", {})
    for cut, ns in EP.verdicts_of(d).items():
        v[cut] = list(dict.fromkeys(ns + list(v.get(cut) or [])))[:4]


def _label(i):
    return "the opener" if i == 0 else f"clip_{i:02d}"


VISION_USD = 0.15       # one visual check as xAI reports it: $0.082-0.136 a call (the day ledgers of 7-9 Dec 2026)
FINISH_USD = {"screen": round(0.20 + 3 * EP.VISUAL_PER_SLOT * VISION_USD, 2), "editor": 0.60, "seal": 0.60,
              "render": 0.60}   # G (the execution owner, 9 Dec 2026
#   22:50 ET: "protect enough room to finish the selected line-up through seal and render"): each step's dollars, from
#   the records and the stated bounds: a screen $0.170-0.184 (build 198) and, since item 1 of 10 Dec 03:30 ET ("the
#   visual check asked in the screen ... inside the screen's cost and rule G"), up to VISUAL_PER_SLOT visual checks for
#   each of its three slots at VISION_USD each, the editor $0.21-0.55 (13 answers; its call
#   reserves about $1.20 first, which $1.80 covers), a seal $0.197 for one round (198; up to three rounds), the render's
#   chargeable calls at their stated bounds (spend_ceiling: the sign-off $0.05, an xAI vision call $0.50, Scribe $0.012
#   a minute)
FINISH_ORDER = ("screen", "editor", "seal", "render")
BANK_FINISH_USD = {"screen": 0.05, "editor": 0.10, "seal": 0.15, "render": 0.10}   # the bank route's G (the execution
#   owner, 11 Dec 2026 14:30 ET: "$0.40 (a bank-route seal, pair checks and a closing line's voice)"; builds 207-211:
#   a seal from the bank $0.02-0.08, the render no charge but the line's voice); "editor" is our words' share
#   (m1/writer.py, which asks its cheaper model first when the room is low: writer.chain_for)
BANK_ONLY = {"on": False}            # `episode --bank-only` (the order of 14:30 ET, 2): the bank route alone, no walk


def _room_to_finish(o, stage, table=None):
    """G: may this stage start? The day's room on the ceiling's own basis (the cap less everything spent, reported and
    estimated: _ledger) against this stage and every one after it (a screen before the editor: the screen, the
    editor, a seal and the render; the editor: itself, a seal and the render; a seal: itself and the render) -> (ok,
    room, need). A dry run never stops here."""
    import spend_ceiling as SC
    if o.dry:
        return True, None, None
    table = table or FINISH_USD
    need = round(sum(table[x] for x in FINISH_ORDER[FINISH_ORDER.index(stage):]), 2)
    room = round(SC.cap_usd() - _ledger()[0], 4)
    return room >= need, room, need


def _money_why(stage, room, need, table=None):
    table = table or FINISH_USD
    return (f"the day's room ${room:.4f} cannot finish a line-up from the {stage} on (needs ${need:.2f}: "
            f"{', '.join(f'{x} ${table[x]:.2f}' for x in FINISH_ORDER[FINISH_ORDER.index(stage):])}): G, no "
            f"paid step started that could not be finished")


def _screen_short_list(o, ep, p, build_no, base_id, w, wrec, lj, lu, env, sh_, pins, refused):
    """D (the execution owner, 9 Dec 2026 22:50 ET: "free filters and ranking -> screen on the short list using
    recorded evidence first -> the editor's one call on what survives -> seal"): the enumeration's short list
    (editor.ranked_candidates: the free filters (recorded refusals by exact cut, role and predecessor; delivered
    stories; an alternate for every slot) and its deterministic ranking), each line-up screened in rank order with its
    alternates (_screen_choice: the recorded answers first, then the lock, step A and the second listen), inside the
    screen's own time budget (episode.SCREEN_BUDGET_S, and never into the time the editor and a seal need), until
    SURVIVORS_WANTED line-ups have every pick PASSED. A line-up the screen did not finish (unmeasured, the budget, the
    episode's screens) is neither a survivor nor a refusal. -> ([survivor key], {key json: screened choice}), or
    (None, None) after an infrastructure failure (the episode recorded it)."""
    from m1 import editor as ED
    cands, _cuts, _sets, _rank, without = ED.ranked_candidates(lu, refused)
    wrec["short_list"] = {"candidates": len(cands), "without_alternates": without,
                          "evidence": [c.get("evidence") for c in cands]}
    wrec["controls"] = ED.control_sample(lu, refused, cands, seed=f"{build_no}-{w:g}-{lu.get('clock')}")   # (3) F:
    #   drawn now, before any label; labelled later from recorded answers only (no paid label is asked)
    survivors, finals = [], {}
    screen_end = sh_["build_at"] - EP.SEAL_NEED_S - EP.EDITOR_NEED_S     # a STARTED screen's own deadline: the build
    budget_end = min(o.clock() + EP.SCREEN_BUDGET_S, screen_end)          # share less the editor and a seal (build
    #   199, 10 Dec 2026: the budget's end given to a screen cut it off before it wrote its answers, and two screens
    #   without answers ended the episode); the budget only gates STARTING a screen
    for c in cands:
        if len(survivors) >= EP.SURVIVORS_WANTED:
            break
        if o.clock() >= budget_end or len(ep["screens"]) >= EP.MAX_SCREENS - 2:
            wrec["screen_stopped"] = ("the screen's time budget" if o.clock() >= budget_end else
                                      f"{EP.MAX_SCREENS - 2} screens before the editor (two kept for its choice)")
            break
        ok, room, need = _room_to_finish(o, "screen")
        if not ok:
            wrec["screen_stopped"] = wrec["money"] = _money_why("screen", room, need)
            break
        pre = EP.choice_of(c, w)
        if pre is None:
            continue
        k = f"r{c['n']}"
        try:
            final, why = _screen_choice(o, ep, p, build_no, base_id, w, k, pre, lj, lu, env,
                                        dict(sh_, build_at=screen_end), pins, refused)
        except _ScreenFailed as e:
            if "exit 124" in str(e):                    # cut off by its deadline: unfinished, never the episode's
                wrec["screen_stopped"] = (f"a screen ran out of the build's time before it wrote its answers "
                                          f"({str(e)[:200]}): unfinished, neither a survivor nor a refusal")
                break
            _infra(ep, "screen", str(e)[:600], f"the line-ups at {w:g} h in {ep['dir']}; every recorded answer",
                   _resume_episode(build_no))
            return None, None
        if final is None and str(why).startswith("m1/write_manifest.py"):   # the mode's own failure: never silent
            _infra(ep, "screen manifest", str(why)[:600], f"the line-ups at {w:g} h in {ep['dir']}",
                   _resume_episode(build_no))
            return None, None
        passed = {x for s_ in ep["screens"] if s_["window_h"] == w and s_["choice"] == k for x in s_["passed"]}
        if final is not None and all(s_["pick"] in passed for s_ in final["slots"]):
            key = EP.survivor_key(final)
            if json.dumps(key) not in finals:
                survivors.append(key)
                finals[json.dumps(key)] = final
            o.say(f"  {w:g} h: short-list line-up #{c['n']} passed the screen: {[s_['pick'][:8] for s_ in final['slots']]}")
        elif final is None and not str(why).startswith(("the episode's", "m1/write_manifest.py")):
            refused["keys"].append(EP.exclude_key(pre))
            refused["notes"].append(EP.refusal_note(pre, {"stage": "the screen", "why": why}))
        elif final is not None:                         # unfinished: a pick unanswered (neither survivor nor refusal)
            wrec.setdefault("unfinished", []).append({"key": EP.exclude_key(pre), "unanswered": _unanswered(
                ep, w, k, [s_["pick"] for s_ in final["slots"] if s_["pick"] not in passed])})
    wrec["survivors"] = survivors
    return survivors, finals


def _unanswered(ep, w, k, picks):
    """The screen's own words for picks it left UNMEASURED (choice k at w h, its latest screen) -> ["cut: stage: why"]."""
    d = next((s_.get("dir") for s_ in reversed(ep["screens"]) if s_["window_h"] == w and s_["choice"] == k), None)
    try:
        with open(os.path.join(d, "SCREEN.json")) as f:
            cands = json.load(f).get("candidates") or {}
    except (OSError, TypeError, ValueError):
        cands = {}
    by = {c.get("moment_id"): c for c in cands.values()}
    return [f"{x[:8]}: {(by.get(x) or {}).get('stage')}: {str((by.get(x) or {}).get('why'))[:120]}" for x in picks]


def _screen_choice(o, ep, p, build_no, base_id, w, k, choice, lj, lu, env, sh_, pins, refused):
    """C and B (the execution owner, 3 Dec 2026): one choice's shortlist before any full seal. Its candidates already
    refused (the episode's refusals, recorded or in this run: A) are taken out first; the rest go through the screen
    (m1/seal_manifest.py --screen: the free rules, the render's lock, step A's first family; recorded answers reused),
    and what the screen refuses joins the refusals. A supporting slot left with no passing candidate is filled from the
    same story (episode.fillers: a third channel first, else the opener's once, the supply exception recorded) and
    screened in its turn. -> (the choice to seal, None) or (None, why refused). Raises _ScreenFailed when the screen
    answered nothing twice."""
    from m1 import editor as ED
    idx = ED.refused_index(refused)
    cuts = EP.cut_index(lu)
    cur = dict(choice, slots=[], filled_from_story=[])
    for i_, s_ in enumerate(choice["slots"]):           # A: the refused ones are out before anything is asked, each
        prev = cur["slots"][i_ - 1]["pick"] if i_ else None        # in its role after the clip before it (A.2,
        pred = ED.words_sha((cuts.get(prev) or {}).get("text")) if prev else None     # 9 Dec 2026 22:50 ET)
        ids = [x for x in [s_["pick"], *s_.get("alternates", [])]
               if not (x in cuts and ED.is_refused(cuts[x], idx, "opener" if i_ == 0 else "clip", pred))]
        cur["slots"].append({"pick": ids[0] if ids else None, "alternates": ids[1:3]})
    filled = False
    for rnd in (1, 2):                                  # at most two screens: the shortlist, then once filled (B)
        empty = [i for i, s_ in enumerate(cur["slots"]) if not s_["pick"]]
        if 0 in empty:
            return None, "the opener has no candidate left that the checks have not refused"
        if empty:                                       # B: the same story's remaining clips, once
            if filled:
                return None, (f"{', '.join(_label(i) for i in empty)}: no passing candidate, the same story's "
                              f"remaining clips included")
            filled = True
            for i in empty:
                fl = EP.fillers(lu, choice["story"], cur["slots"], i, idx)
                if not fl:
                    return None, f"{_label(i)}: no passing candidate and no other playable clip of the story fits"
                cur["slots"][i] = {"pick": fl[0]["id"], "alternates": [c["id"] for c in fl[1:3]]}
                cur["filled_from_story"].append({"slot": _label(i), "cuts": [c["id"] for c in fl]})
            op_chans = {(cuts.get(x) or {}).get("channel") for x in [cur["slots"][0]["pick"],
                                                                      *cur["slots"][0]["alternates"]] if x}
            twice = [i for i in empty for x in [cur["slots"][i]["pick"], *cur["slots"][i]["alternates"]]
                     if (cuts.get(x) or {}).get("channel") in op_chans]      # any opener candidate may play (replay)
            if twice:
                ch_ = sorted({(cuts.get(x) or {}).get("channel") for i in twice
                              for x in [cur["slots"][i]["pick"], *cur["slots"][i]["alternates"]]} & op_chans)
                cur["supply_exception"] = (f"{EP.SUPPLY_WORDS}: no clip from a third channel passed for "
                                           f"{', '.join(sorted({_label(i) for i in twice}))} in this story, so the "
                                           f"opener's channel ({', '.join(ch_)}) may play once more")
            ep["fallbacks"].append({"window_h": w, "choice": k, "filled": cur["filled_from_story"][-len(empty):],
                                    "supply_exception": cur.get("supply_exception")})
        n = len(ep["screens"]) + 1
        if n > EP.MAX_SCREENS:
            return None, f"the episode's {EP.MAX_SCREENS} screens are spent"
        chf = os.path.join(ep["dir"], f"screen_w{w:g}_{k}_{n}.choice.json")
        man = chf[:-12] + ".manifest.json"
        EP.write(chf, cur)
        rc = o.do(["python3", "-B", "m1/write_manifest.py", "--choice", chf, "--lineups", lj, "--out-json", man,
                   "--out-md", man[:-5] + ".md"], env=env, timeout=120, log=chf[:-12] + ".manifest.log",
                  what=f"choice {k}'s shortlist manifest (free)")
        if rc != 0:
            return None, f"m1/write_manifest.py exit {rc} on the shortlist (its log {chf[:-12]}.manifest.log)"
        scr = None
        for attempt in (1, 2):
            rc, d, secs = seal_stage(o, p, build_no, f"{base_id}-scr{n}{'' if attempt == 1 else 'b'}", man, sh_, env,
                                     delivered=pins, screen=True)
            _add(ep, "screen", secs, window_h=w, choice=k)
            try:
                with open(os.path.join(d, "SCREEN.json")) as f:
                    scr = json.load(f)
                break
            except (OSError, TypeError, ValueError):
                scr = None
        new = EP.refusals_of(d) if d else []
        refused["moments"] += new
        if d:
            _merge_verdicts(refused, d)
            _merge_evidence(refused, d)
        idx = ED.refused_index(refused)
        ep["screens"].append({"window_h": w, "choice": k, "round": rnd, "dir": d, "exit": rc, "seconds": secs,
                              "refused": [(x["cut"], x["check"]) for x in new],
                              "passed": sorted(x["moment_id"] for x in ((scr or {}).get("candidates") or {}).values()
                                               if x.get("status") == "PASS")})
        _ep_save(ep)
        if scr is None:
            raise _ScreenFailed(f"the screen of choice {k} at {w:g} h wrote no answers twice (exit {rc}, {d})")
        slots, empty = EP.screened(cur, scr, band=EP.runtime_band(lu))   # A.3: the best whole line-up
        cur["slots"] = slots
        if not empty:
            return cur, None
    return None, "no line-up of this choice passed the screen"


def _render_episode(o, ep, record, d, man, choice, w, sh_, run_name, bid, episode_no):
    """The first sealed pin of the episode: the proven render path; a render that stopped without a verdict runs once
    more when its share allows (the pin kept, nothing re-sealed); a verdict HOLD ends the episode as an infrastructure
    failure with the render's own words."""
    pin = f"{d}/{PIN_NAME}"
    run = os.path.basename(d)
    ep.update(manifest=man, seal_dir=d, pin=pin, window_h=w, story=choice.get("headline"), choice=choice)
    label = ep.get("label") or EPISODE_LABEL.format(n=ep.get("episode_no") or "")
    ep["renders"] = []
    for attempt in (1, 2):
        st = render_deliver(o, record, d, pin, run, sh_, run_name, bid if attempt == 1 else f"{bid}-r{attempt}", w,
                            label=label)
        cause, verdict = render_cause(st.get("said")) if st["stage"] == "render" else (st.get("why"), True)
        ep["renders"].append(dict(st, cause=cause))
        _ep_save(ep)
        if st["ok"] or st["stage"] != "render" or verdict or attempt == 2 or \
                sh_["render_at"] - o.clock() < RENDER_NEED_S:
            break
        o.say(f"  the render stopped without a verdict ({cause[:200]}): once more, the sealed pin kept")
    if st["ok"]:
        ep.update(outcome=EP.DELIVERED, stage="delivered", run_dir=st["run_dir"])
        _delivered_facts(o, ep)
        EP.record_delivered({"build_no": ep["build_no"], "episode_no": ep.get("episode_no"), "pin": pin,
                             "story": ep.get("story"), "run_dir": st["run_dir"], "messages": ep.get("messages"),
                             "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             **({"route": "hand"} if ep.get("route") == "hand" else {})})
    else:
        rd = st.get("run_dir")
        resume = (f"cd {REPO} && python3 -B m1/launch.py run --build-no {ep['build_no'] + 1} --manifest {man} "
                  f"--window-h {w:g} --deadline-s 3600 --ceiling-usd 5.00 --pin {pin} --owner-override \"<the "
                  f"owner's words>\" --telegram") if ep.get("route") != "hand" else \
            (f"cd {REPO} && python3 -B m1/launch.py hand --build-no {ep['build_no'] + 1} --manifest {man} --window-h "
             f"{w:g} --deadline-s 3600 --ceiling-usd 5.00 --pin {pin} --owner-order \"<the owner's words>\" --telegram")
        if st["stage"] == "delivery":
            resume = (f"the run {rd} is rendered and attested: resend it with the release's telegram.deliver_run "
                      f"(it resumes after the last sent message), as docs/m1/RUNBOOK.md section 7 did for build 189")
        _infra(ep, st["stage"], (ep["renders"][-1].get("cause") or st.get("why") or f"exit {st.get('exit')}"),
               f"the sealed pin {pin}" + (f"; the render run {rd}" if rd else ""), resume)
    return _ep_finish(o, ep, d)


def _delivered_facts(o, ep):
    """What the END card and the two paste messages need, read from the delivered run (its own files)."""
    from m1 import editor as ED
    rd = run_dir_outside(o.p, ep["run_dir"])

    def j(name):
        try:
            with open(os.path.join(rd, name)) as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}
    with open(ep["pin"]) as f:
        pin = json.load(f)
    tg, edl, att = j("TELEGRAM_DELIVERY.json"), j("edl.json"), j("ATTESTATION.json")
    ep["messages"] = [str(m.get("message_id")) for m in tg.get("messages") or []]
    kit = next((m.get("publish_kit") for m in tg.get("messages") or [] if m.get("key") == "kit"), None)
    ep["first_comment"] = EP.first_comment(kit)
    ep["caption_paste"], ep["caption_repairs_at_delivery"] = ED.caption_form(edl.get("caption") or "")
    ep["title"] = edl.get("title")
    ep["sources"] = EP.sources(pin)
    ep["channels"] = [s["channel"] for s in ep["sources"]]
    ep["story"] = pin.get("headline") or ep.get("story")
    ep["flags"] = EP.review_flags(att, ep.get("seal_dir"), pin)    # the execution owner, 11 Dec 06:55 ET (the narrow
    #   rulings) and 11:15 ET item 3 (every flag the visual check sealed on the pin: the ruling-93 logo)
    n = EP.trial_number()                            # the execution owner, 9 Dec 2026 20:37 ET: while the supporting-
    if n <= EP.TRIAL_DELIVERIES:                     # clip reading is on trial, every delivery lists its pairings
        try:
            ep["trial"] = {"order": EP.TRIAL, "number": n, "pairings": EP.trial_pairings(ep["seal_dir"], pin)}
        except Exception as e:                       # noqa: BLE001 (named in the note; it never hides the delivery)
            ep["trial"] = {"order": EP.TRIAL, "number": n, "pairings": None, "error": f"{type(e).__name__}: {e}"}


def _voice_characters(p, t0):
    """The render's voice through ElevenLabs since t0 (RUN/spend/integrator_outside.jsonl: unpriced, billed in
    characters against the plan's monthly quota) -> characters."""
    n = 0
    since = datetime.fromtimestamp(t0, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with open(os.path.join(p["spend"], "integrator_outside.jsonl")) as f:
            for line in f:
                try:
                    x = json.loads(line)
                except ValueError:
                    continue
                if x.get("service") == "render" and str(x.get("at")) >= since and "elevenlabs" in str(x.get("vendor")):
                    n += int((x.get("units") or {}).get("characters") or 0)
    except OSError:
        pass
    return n


def end_episode(o, build_no, day, t0, rc, why):
    """lean_ops._end in `episode` mode: the episode's outcome (exactly one of three) closes the attempt in the campaign
    (DELIVERED and EDITORIAL_ABSTENTION are never failures; an infrastructure failure closes with the failing stage's
    own failure code, so the two-failures-at-one-stage stop stands), then, for a delivery, the paste-ready caption and
    the first comment, each a message of its own; then the END card."""
    import controls as CT
    import spend_ceiling as SC
    ep = EPISODE
    ep.setdefault("build_no", build_no)
    ep.setdefault("t0", t0)
    if not ep.get("outcome"):
        _infra(ep, "start" if not ep.get("record") else "episode", why or "an error", "the run log under RUN/logs",
               ep.get("resume_default") or _resume_episode(build_no))
    ep["elapsed_s"] = round(o.clock() - t0, 1)
    try:
        st = SC.peek() if o.dry else SC.status()
    except Exception as e:                               # noqa: BLE001 (an unreadable ledger is named, not hidden)
        st = {"held": None, "spent": None, "room": None, "why": f"{type(e).__name__}: {e}"}
    capped1, inhouse1 = _ledger()
    a0 = ep.get("ledger_at_start") or {"capped": capped1, "inhouse": inhouse1}
    ep["spend"] = {"capped_episode": round(capped1 - a0["capped"], 6), "capped_day": capped1,
                   "ceiling": SC.cap_usd(), "inhouse_episode": round(inhouse1 - a0["inhouse"], 6),
                   "voice_characters": _voice_characters(o.p, t0), "held": st.get("held")}
    if ep["outcome"] in EP.CLOSE_AS:
        close_as = EP.CLOSE_AS[ep["outcome"]]
    else:
        stg = str(ep.get("stage") or "")
        close_as = "RENDER_FAILED" if stg in ("render", "fidelity", "delivery") else \
            "DEADLINE_STOPPED" if "share" in stg else "INDETERMINATE"
    ep["closed_as"] = close_as
    if not o.dry:
        try:
            CT.close(o.attempts, day, close_as, ep.get("stage"), st.get("held"), st.get("spent"))
        except Exception as e:                           # noqa: BLE001 (the END message still goes out)
            o.say(f"  the attempt's close failed: {type(e).__name__}: {e}")
    if ep["outcome"] == EP.DELIVERED:
        LO._message(o, ep.get("caption_paste") or "(no caption in the delivered run)", "paste-ready caption")
        LO._message(o, ep.get("first_comment") or "(no first comment in the delivered kit)", "first comment")
        for k, text in enumerate(EP.trial_messages(ep), 1):
            LO._message(o, text, f"trial listing {k}")
    LO._message(o, EP.end_card(ep), "end")
    if not o.dry:
        _ep_save(ep)


def configure_episode(build_no, episode_no, windows):
    """`episode` mode: lean_ops pointed at milestone 1 (configure), the episode's own attempt (acceptance_claim), its
    launch (launch_episode) and its end (end_episode). The window setting is each stage's own (build_env); the
    preconditions see the widest."""
    configure(None, max(windows))
    os.environ[WINDOW_ENV] = f"{max(windows):g}"
    acceptance_claim(build_no)
    LO._end = end_episode
    LO.launch = lambda o, build_no=None, deadline_s=LO.DEADLINE_S, why="", t0=None: \
        launch_episode(o, build_no, deadline_s, t0=t0, episode_no=episode_no, windows=windows)


# ── THE HAND ROUTE (the owner, PBX 10 Dec 2026 07:43 ET: "Deliver me a video with this new route you're describing";
#    the execution owner's Job 1, 07:50 ET): build 186's route, the line-up chosen by the session by hand ──

HAND_NOTE = ("Line-up chosen by the pipeline session by hand (the build 186 route), on the owner's order of 10 Dec "
             "07:43 ET. Not counted toward the three autonomous episodes.")
HAND_LABEL = HAND_NOTE + " FOR OWNER REVIEW (pp-m1 / m1-release). Not published anywhere."


def _hand_resume(build_no, man, w, pin=None):
    return (f"cd {REPO} && python3 -B m1/launch.py hand --build-no {build_no + 1} --manifest {man} --window-h {w:g} "
            f"--deadline-s {3600 if pin else 7200} --ceiling-usd 5.00" + (f" --pin {pin}" if pin else "") +
            " --owner-order \"<the owner's words>\" --telegram")


def launch_hand(o, build_no, deadline_s, manifests, window_h, label=HAND_LABEL, pin=None, t0=None):
    """THE HAND ROUTE (lean_ops.launch's place in `hand` mode): build 186's route through the episode's own seal,
    render, delivery and END card. The line-up is the session's hand choice (its manifest, m1/write_manifest.py), then
    each reserve line-up in turn; no enumeration, no editor, no screen. For each manifest: G first (the day's room must
    carry a seal and the render, FINISH_USD's two), the seal (m1/seal_manifest.py, every check as it stands; a refused
    clip falls to its alternate there; an infrastructure failure runs the same manifest once more), and the first
    SEALED pin the proven way (_render_episode: the render, the fidelity guard, the delivery under `label`; then
    end_episode: the paste-ready caption, the first comment, the trial's listing, the END card). A manifest the checks
    refused falls to the next; none sealed: nothing rendered, every refusal named. pin: RESUME the render of an already
    sealed pin (its M1_PLAN.json beside it), nothing sealed again."""
    p, t0 = o.p, (o.clock() if t0 is None else t0)
    sh_ = LO.shares(t0, deadline_s)
    run_name = f"build{build_no}"
    stamp = datetime.fromtimestamp(t0, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base_id = f"b{build_no}-{stamp}-m1"
    ep_dir = os.path.join(EP.EP_ROOT, f"hand_b{build_no}_{stamp}")
    ep = EPISODE
    capped0, inhouse0 = _ledger()
    ep.update({"schema": "pp.m1.episode/1", "route": "hand", "note": HAND_NOTE, "label": label,
               "editor_note": "hand: the pipeline_pp_m1 session (the build 186 route)", "build_no": build_no,
               "episode_no": None, "t0": t0, "deadline_s": deadline_s, **sh_, "dir": ep_dir,
               "windows": [{"window_h": window_h}], "seals": [], "outcome": None, "manifests": list(manifests),
               "ledger_at_start": {"capped": capped0, "inhouse": inhouse0},
               "resume_default": _hand_resume(build_no, manifests[0], window_h, pin)})
    o.say(f"HAND ROUTE build {build_no} ({'DRY RUN: nothing is executed' if o.dry else 'live'}): "
          f"{'the sealed pin ' + pin if pin else 'manifests ' + ', '.join(manifests)}, window {window_h:g} h; its "
          f"record {ep_dir}/EPISODE.json")
    if not LO.preconditions(o, run_name, launch=True, t0=t0, deadline_s=deadline_s):
        if not o.dry:
            o.say("REFUSED: a precondition failed; nothing was started")
            _infra(ep, "preflight", "a launch precondition failed (the run log names it)", "nothing was started",
                   ep["resume_default"])
            return _ep_finish(o, ep, None)
        o.say("DRY RUN: a precondition FAILS, so a live launch would be REFUSED here; the commands it would run:")
    if not o.dry:
        os.makedirs(ep_dir, exist_ok=True)
        os.makedirs(p["logs"], exist_ok=True)
    import spend_ceiling as SC
    record = {"build_no": build_no, "build_id": base_id, "t0": t0, "deadline_s": deadline_s, **sh_, "stages": {},
              "ceiling_usd": SC.cap_usd(), "episode": ep_dir, "milestone": 1, "route": "hand"}
    ep["record"] = record
    o.window = (t0, None)
    pins = EP.delivered_pins(LO.DELIVERED, REPO)
    ep["delivered_pins"] = pins
    env = build_env(o, p, run_name, window_h)
    if pin:                                              # RESUME: the sealed pin's render, nothing sealed again
        d = os.path.dirname(pin)
        man = manifests[0]
        with open(man) as f:
            choice = {"headline": json.load(f)["story"]["headline"]}
        return _render_episode(o, ep, record, d, man, choice, window_h, sh_, run_name, base_id, None)
    notes = []
    for k, man in enumerate(manifests, 1):
        ok, room, need = _room_to_finish(o, "seal")      # G for this route: a seal and the render (no screen, no editor)
        if not ok:
            _infra(ep, "spend room", _money_why("seal", room, need), f"the manifests; the record {ep_dir}",
                   _hand_resume(build_no, man, window_h))
            return _ep_finish(o, ep, None)
        if sh_["build_at"] - o.clock() < EP.SEAL_NEED_S and not o.dry:
            _infra(ep, "build share", f"{sh_['build_at'] - o.clock():.0f} s left of the build's share (a seal needs "
                                      f"{EP.SEAL_NEED_S} s)", f"the record {ep_dir}", _hand_resume(build_no, man, window_h))
            return _ep_finish(o, ep, None)
        if o.dry:
            seal_stage(o, p, build_no, base_id, man, sh_, env, delivered=pins)
            render_deliver(o, record, None, "<the pin>", "<the seal>", sh_, run_name, base_id, window_h, label=label)
            return _ep_finish(o, ep, None)
        for attempt in (1, 2):
            bid = base_id if not ep["seals"] else f"{base_id}-s{len(ep['seals']) + 1}"
            rc, d, secs = seal_stage(o, p, build_no, bid, man, sh_, env, delivered=pins)
            res = EP.seal_result(d)
            kind = EP.classify_seal(res)
            ep["seals"].append({"build_id": bid, "window_h": window_h, "choice": k, "manifest": man, "exit": rc,
                                "seconds": secs, "seal_dir": d, "result": res, "kind": kind})
            record["stages"][f"build_{len(ep['seals'])}"] = {"exit": rc, "seconds": secs, "kind": kind}
            o.say(f"  the seal {bid} ({os.path.basename(man)}): {kind}: {(res or {}).get('outcome')} at "
                  f"{(res or {}).get('stage')}: {str((res or {}).get('why'))[:300]}")
            _ep_save(ep)
            if kind != "infrastructure" or attempt == 2 or sh_["build_at"] - o.clock() < EP.SEAL_NEED_S:
                break
            o.say("  an infrastructure failure at the seal: the same manifest once more (the router serves every "
                  "recorded paid answer)")
        if kind == "sealed":
            with open(man) as f:
                choice = {"headline": json.load(f)["story"]["headline"]}
            return _render_episode(o, ep, record, d, man, choice, window_h, sh_, run_name, bid, None)
        if kind == "infrastructure":
            stage = (res or {}).get("stage") or "no record"
            _infra(ep, f"seal ({stage})", f"{(res or {}).get('outcome') or f'exit {rc}'}: "
                                          f"{(res or {}).get('why') or 'the seal wrote no record'}"[:600],
                   f"the manifest {man}; the seal folder {d}; every recorded paid answer (the router's replies)",
                   _hand_resume(build_no, man, window_h))
            return _ep_finish(o, ep, d)
        notes.append(f"{os.path.basename(man)}: refused at {(res or {}).get('stage')}: {(res or {}).get('why')}")
    ep.update(outcome=EP.ABSTENTION, stage="refused by the checks",
              why="the hand line-up and its reserve were refused by the checks: " + " | ".join(notes)[:1200])
    return _ep_finish(o, ep, None)


def configure_hand(build_no, manifests, window_h, order, label=HAND_LABEL, pin=None):
    """`hand` mode: lean_ops pointed at milestone 1 (configure), the route's own attempt (marked "hand_route" with the
    owner's words: why_not_hand), its launch (launch_hand) and the episode's end (end_episode: the END card)."""
    configure(manifests[0], window_h, pin=pin, label=label)
    _marked_claim(build_no, "hand", why_not_hand, {"hand_route": True}, order)
    LO._end = end_episode
    LO.launch = lambda o, build_no=None, deadline_s=LO.DEADLINE_S, why="", t0=None: \
        launch_hand(o, build_no, deadline_s, manifests, window_h, label=label, pin=pin, t0=t0)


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
    ap.add_argument("what", choices=("run", "episode", "hand", "start", "restore", "guard", "snapshot"))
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
    ap.add_argument("--episode-no", type=int, default=None, help="episode: its number in the acceptance (the card)")
    ap.add_argument("--reserve", action="append", default=[], help="hand: a reserve line-up's manifest, tried when "
                    "the line-ups before it were refused by the checks (repeatable, in order)")
    ap.add_argument("--owner-order", default=None, help="hand: the owner's words ordering the hand route (on the "
                    "attempt)")
    ap.add_argument("--bank-only", action="store_true", help="episode: the bank route alone, no walk (the execution "
                    "owner's order of 11 Dec 2026 14:30 ET: a same-day attempt when the bank makes a line-up)")
    ap.add_argument("--windows", default=",".join(f"{w:g}" for w in EP.WINDOWS),
                    help="episode: the source windows in hours, narrowest first (default 12,24,48,72)")
    raw = list(sys.argv[1:] if argv is None else argv)
    a = ap.parse_args(raw)
    why = LO.ceiling_from_args(argparse.Namespace(**dict(vars(a), what="run" if a.what in ("episode", "hand") else
                                                          a.what)))
    if why:
        print(f"REFUSED: {why}")
        return 2
    if a.what == "hand" and not (a.manifest and a.build_no is not None and a.window_h is not None and
                                 a.ceiling_usd is not None and (a.owner_order or "").strip()):
        print("REFUSED: hand needs --manifest, --build-no, --window-h, --ceiling-usd and --owner-order (the owner's words)")
        return 2
    if (a.reserve or a.owner_order) and a.what != "hand":
        print("REFUSED: --reserve and --owner-order go with hand")
        return 2
    if a.what == "hand" and (a.owner_override or a.revise_of):
        print("REFUSED: hand takes the owner's words as --owner-order (no --owner-override, no --revise-of)")
        return 2
    if a.what in ("run", "hand"):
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
        for m_ in [a.manifest, *a.reserve]:
            try:
                SM.read_manifest(m_)
            except (OSError, ValueError) as e:
                print(f"REFUSED: the manifest {m_}: {type(e).__name__}: {e}")
                return 2
        a.manifest = os.path.abspath(a.manifest)
        a.reserve = [os.path.abspath(x) for x in a.reserve]
    windows = None
    if a.what == "episode":                             # the owner, 3 Dec 00:59 ET: the episode chooses its own story
        if a.build_no is None or a.ceiling_usd is None:
            print("REFUSED: episode needs --build-no and --ceiling-usd")
            return 2
        if a.manifest or a.pin or a.revise_of or a.window_h is not None or a.label or a.owner_override:
            print("REFUSED: episode chooses its own story, manifest, windows and words (no --manifest, --pin, "
                  "--revise-of, --window-h, --label or --owner-override)")
            return 2
        try:
            windows = tuple(float(x) for x in a.windows.split(","))
        except ValueError:
            windows = ()
        if not windows or list(windows) != sorted(set(windows)) or not all(0 < w <= 72 for w in windows):
            print(f"REFUSED: --windows {a.windows!r}: ascending hours in (0, 72]")
            return 2
        if os.environ.get(WINDOW_ENV) not in (None, "", f"{max(windows):g}"):
            print(f"REFUSED: {WINDOW_ENV}={os.environ[WINDOW_ENV]!r} is in this shell's environment (each stage of an "
                  f"episode gets its own window)")
            return 2
    if a.pin:
        a.pin = os.path.abspath(a.pin)
        if a.what not in ("run", "hand") or os.path.basename(a.pin) != PIN_NAME or \
                not os.path.isfile(os.path.join(os.path.dirname(a.pin), "M1_PLAN.json")):
            print(f"REFUSED: --pin goes with run and names a sealed {PIN_NAME} with its M1_PLAN.json beside it")
            return 2
    if a.revise_of:
        a.revise_of = os.path.abspath(a.revise_of)
        if not a.pin or not os.path.isfile(os.path.join(a.revise_of, "PINNED_DECISION.json")):
            print("REFUSED: --revise-of goes with --pin and names a delivered run dir (its PINNED_DECISION.json)")
            return 2
    if a.bank_only and a.what != "episode":
        print("REFUSED: --bank-only goes with episode")
        return 2
    BANK_ONLY["on"] = bool(a.bank_only)
    if a.what == "episode":
        configure_episode(a.build_no, a.episode_no, windows)
    elif a.what == "hand":
        configure_hand(a.build_no, [a.manifest, *a.reserve], a.window_h, a.owner_order.strip(),
                       label=a.label or HAND_LABEL, pin=a.pin)
    else:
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
    if a.what in ("run", "episode", "hand") and not a.dry_run and a.foreground:
        os.makedirs(LO.REQUESTS, exist_ok=True)           # this run's own lock-request folder, before the service starts
        ytdlp_shim(LO.paths(M1_RUN))                       # the downloader every namespace finds first, before they start
    if a.what in ("run", "episode", "hand") and ((a.dry_run and a.telegram_test) or (a.telegram and not a.dry_run)):
        os.environ["PP_LAUNCHER_TELEGRAM"] = "1"          # controls.send refuses without it
    if a.what in ("run", "hand"):
        o.preview = preview(a.manifest) + (a.window_h,)
    elif a.what == "episode":
        o.preview = (f"chosen in this run by the episode's editor (one model call, {' then '.join(ED_CHAIN)} as the "
                     f"fallback) from the live pool at {'/'.join(f'{w:g}' for w in windows)} h", None, None)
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
    if a.what in ("run", "episode", "hand") and not a.dry_run:
        from m1 import runlock as RL                    # R1 (the execution owner, 11 Dec 2026 12:55 ET): a launch never
        if RL.hold(f"m1/launch.py {a.what} build {a.build_no}", say=print) is None:    # runs beside a bank pass: it
            print(f"REFUSED: the run lock {RL.PATH} was not free within {RL.WAIT_S} s (held by {RL.holder()}): "  # waits
                  f"nothing was started")                                                       # for the pass to end
            return 2
    return LO.run(o, a.build_no, a.deadline_s, a.log)


if __name__ == "__main__":
    sys.exit(main())
