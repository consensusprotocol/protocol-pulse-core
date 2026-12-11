#!/usr/bin/env python3
"""THE BANK (the execution owner's order of 11 Dec 2026 03:00 ET, item 1): every per-clip check on SINGLE candidates,
cheapest first, each clip stopped at its first refusal, through the seal's own Run, router and calls (seal_manifest:
ask_clip's calls on one clip; the screen's lock requests). Ordering, not a new check: every answer is the one a seal
or a screen asks and decides the same way. The router serves its recorded exchanges unpaid when they are asked again,
and this run's folder is a screen_<UTC> folder holding M1_RECORD.json in the seal's own candidate format and the seal's
caches, so every existing reader takes its answers as recorded evidence (seal_manifest.recorded_caches: the visual and
out-edge answers; episode.recorded_evidence / alone_answers and fair_replay.evidence: the per-clip verdicts).
ORDER: the free rules (both roles) -> the render's lock -> the second listen (CUTTABLE) -> the out edge -> an opener's
hook onset and hook bar -> an opener's step A judged alone (the owner's ruling A applies) -> the visual check (9:16;
an opener also ruling 70) -> the exclusion screen. A clip passing every check of a role is BANKED for that role
(docs/m1/bank/BANK.json: merged over runs). A supporting clip's step A is pair-dependent: asked at assembly, not here.
MONEY: at most --budget-usd over the day's spent + held at the start, and always --keep-usd of the day's room, checked
before every paid step (a step not asked for money is NOT_ASKED, never a refusal); the router's ceiling refuses past
the cap in any case.
  launch.py start; stage_env.sh RUN 5.00 env PP_WINDOW_H=72 python3 -B m1/tools/bank.py CANDS.json; launch.py restore
CANDS.json (m1/tools/bank_select.py): [{"id", "spec", "channel", "video", "published_at", "s", ...}] in asking order."""
import argparse
import json
import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
LEAN = os.path.join(REPO, "tests", "package", "lean")
for _p in (REPO, LEAN, os.path.join(REPO, "tests", "package"), os.path.join(REPO, "pipeline")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from m1 import seal_manifest as SM  # noqa: E402

PK, E, PPN = SM.PK, SM.E, SM.PPN
PASS, FAIL, UNMEASURED, NOT_ASKED = SM.PASS, SM.FAIL, SM.UNMEASURED, "NOT_ASKED"
BANK = os.path.join(REPO, "docs", "m1", "bank", "BANK.json")
EDITOR = {"by": "the bank (m1/tools/bank.py; the execution owner's order of 11 Dec 2026 03:00 ET)",
          "vendor": "anthropic", "family": "claude"}        # the hand route's editor: every verdict avoids it
STEP_USD = 0.20               # the most one paid step reserves (a vision call reserves about 0.178 of list)
LOCK_SESSION = "pipeline_lean_lockcheck"
M1_RUN = "/home/ultron/pp_m1_out/run"
LOCK_START = os.path.join(M1_RUN, "ns", "lockcheck.start.sh")   # what the lock service's tmux session runs


def service_requests(start_script=None, run_root=None):
    """The folder the RUNNING lock service reads requests from: PP_LOCK_PRECHECK_EXTRA in the start script the service's
    session runs (written by `m1/launch.py start`, whose own process names it RUN/lock_requests/<its UTC stamp>; the
    service globs it on every poll, so the folder is made here). BANK RUN 1 (11 Dec 03:14 ET) wrote its 13 requests into
    lean_ops' default folder (tests/package/proof/lock_requests), which no m1 lock service reads: all 13 timed out
    unanswered (UNMEASURED at the lock, never a verdict). -> (folder, None), or (None, why not)."""
    import shlex
    start_script, run_root = start_script or LOCK_START, run_root or M1_RUN
    try:
        lines = open(start_script).read().splitlines()
    except OSError as e:
        return None, f"the lock service's start script cannot be read: {type(e).__name__}: {e}"
    found = []
    for ln in lines:
        try:
            toks = shlex.split(ln)
        except ValueError:
            continue
        found += [t.split("=", 1)[1] for t in toks if t.startswith("PP_LOCK_PRECHECK_EXTRA=")]
    if len(set(found)) != 1:
        return None, f"the start script {start_script} names {len(set(found))} request folders (one is needed)"
    d = os.path.realpath(found[0])
    under = os.path.realpath(os.path.join(run_root, "lock_requests")) + os.sep
    if not d.startswith(under):
        return None, f"the service's request folder {d} is not this run's (under {under})"
    os.makedirs(d, exist_ok=True)
    return d, None


class Budget:
    """The bank's money: spent + held over the start <= budget, and the day's room never under `keep`."""

    def __init__(self, sc, budget, keep):
        self.sc, self.keep = sc, keep
        p = sc.peek()
        self.start = p["spent"] + p["held"]
        self.limit = self.start + budget

    def why_not(self):
        p = self.sc.peek()
        used = p["spent"] + p["held"]
        if p.get("stop"):
            return f"the ledger is stopped: {p['stop']}"
        if used + STEP_USD > self.limit:
            return f"the bank's budget: ${used - self.start:.4f} used of ${self.limit - self.start:.2f}"
        if p["room"] - STEP_USD < self.keep:
            return f"the day's room ${p['room']:.4f} would fall under the ${self.keep:.2f} kept for a seal and render"
        return None

    def used(self):
        p = self.sc.peek()
        return round(p["spent"] + p["held"] - self.start, 6)


def a2_every_role(codes):
    """A.2 (the execution owner, 9 Dec 2026 22:50 ET; m1/episode.scope_of, unchanged): a step-A refusal of the cut
    judged ALONE refuses it as an opener only when every code is a referent or a condition outside it
    (episode.OPENER_ONLY); any other code (NOT_OWN_SINCERE, RETRACTION, ...) refuses the exact cut in every role. ->
    True when it refuses every role."""
    from m1 import episode as EP
    return EP.scope_of("step A, first family", str(list(codes or [])), None) == "any"


def apply_a2(b):
    """BANK.json under A.2: a banked entry whose opener refusal is step A judged alone with a code beyond the
    referent and the condition is moved to "refused" (the stage and the codes kept). Idempotent. -> the cuts moved."""
    moved = []
    for cut, x in list((b.get("banked") or {}).items()):
        op = x.get("opener_refused") or {}
        if op.get("status") == FAIL and op.get("stage") == "step A, first family" and \
                a2_every_role(EP_codes(op.get("why"))):
            b["banked"].pop(cut)
            b.setdefault("refused", {})[cut] = {k: x[k] for k in ("run", "key", "moment_id", "spec", "channel", "video",
                                                                  "at") if k in x}
            b["refused"][cut].update(stage="step A, first family", why=op.get("why"),
                                     rule="A.2: a code beyond the referent and the condition refuses every role")
            moved.append(cut)
    return moved


def EP_codes(why):
    from m1 import episode as EP
    return EP._codes(why)


def expires(m, window_h):
    """When the cut leaves the window at the render's clock (seal_manifest.free's rule), ISO UTC; None if unknown."""
    try:
        pub = datetime.fromisoformat(str(m.get("published_at")).replace("Z", "+00:00"))
    except ValueError:
        return None
    h = window_h - SM.RENDER_MARGIN_H
    if PK.time_sensitive(m):
        h = min(h, PK.TIME_SENSITIVE_H - SM.RENDER_MARGIN_H)
    return (pub + timedelta(hours=h)).astimezone(timezone.utc).isoformat(timespec="seconds")


def check_one(run, budget, m, roles, lock_row, say):
    """The paid checks after the lock, cheapest first, on ONE clip -> {"status", "stage", "why", "banked", "checks",
    "moment"}. Each call as ask_clip makes it on one clip (so a seal's identical ask is served from the record)."""
    import out_edge as OE
    import visual_pin as VP
    mid, ch = m["moment_id"], {}
    r = {"status": None, "stage": None, "why": None, "banked": [], "checks": ch, "moment": m}

    def stop(status, stage, why):
        r.update(status=status, stage=stage, why=str(why)[:400])
        return r

    def paid(stage):
        w = budget.why_not()
        if w:
            stop(NOT_ASKED, stage, f"not asked: {w}")
        return w is None

    if not paid("the second listen"):
        return r
    t = PK.lv2_settled(PK.truth_for(run.router, m, run.work_dir, run.tru), (lock_row or {}).get("verdict"))
    edges = t.get("edges") or {}
    ch["second_listen"] = {k: t.get(k) for k in ("ok", "model", "disagree", "error", "word_check")}
    ch["cuttable"] = edges.get("cuttable")
    if t.get("error"):
        return stop(UNMEASURED, "the second listen", t["error"])
    if not t.get("ok") or edges.get("cuttable") is not True:
        return stop(FAIL, "the second listen", f"ok {t.get('ok')}, cuttable {edges.get('cuttable')}: in: "
                    f"{(edges.get('in') or {}).get('why')}; out: {(edges.get('out') or {}).get('why')}")
    if not paid("the out edge"):
        return r
    kept, oe = OE.pool(run.router, [m], run.sources, run.ctx, cache_path=run.caches["out_edge"], log=say,
                       recover=False)
    ch["out_edge"] = {"complete": oe.get("complete"), "refused": oe.get("refused"), "unverified": oe.get("unverified")}
    if not kept:
        return stop(UNMEASURED if oe.get("unverified") else FAIL, "the out edge",
                    oe.get("refused") or oe.get("unverified"))
    m = r["moment"] = kept[0]
    opener = None                                   # the opener role's refusal: (status, stage, why), or None
    if "hook" in roles:
        if not paid("the hook bar"):
            return r
        m["hook_onset"] = PK.hook_onset_for(m, run.sources, run.work_dir, run.hk)
        rated, err = PK.hook_ratings(run.router, [m], run.ctx, run.wv, run.wf, cache=run.caches["hook"])
        m["hook_rating"] = rated.get(mid) or {"rating": None, "why": f"not rated: {err}"}
        own = PK.hook_own(m)
        ch["hook"] = {"onset": {k: m["hook_onset"].get(k) for k in ("pass", "measured", "why", "lead_ms")},
                      "rating": m["hook_rating"], "own": own}
        if m["hook_onset"].get("measured") is not True or own is None:
            opener = (UNMEASURED, "the hook", m["hook_onset"].get("why") if m["hook_onset"].get("measured") is not True
                      else (m["hook_rating"] or {}).get("why"))
        elif not PK.can_open(m):
            opener = (FAIL, "the hook", m["hook_onset"].get("why") if m["hook_onset"].get("pass") is not True
                      else f"the hook bar: {own}")
        if opener is None:
            if not paid("step A judged alone"):
                return r
            a_by, fails, _, _ = PK.prescreen(run.router, [m], run.sources, run.ctx, run.wv, run.wf, store=None,
                                             log=say, cache=run.caches["step_a"], kind="step_a_first",
                                             **PK.first_bounds(run.router))
            a, f = a_by.get(mid), fails.get(mid)
            ch["step_a_first"] = {"backend": (a or {}).get("backend"), "fails": f, "after": None, "after_words": None,
                                  "rule": SM.step_a_rule(m)}
            if a is not None:                       # the owner's ruling A: the opener judged alone
                ch["step_a_first"]["ruling_a"] = SM.owner_rulings().RULING_A_ID
                a, f, ruled = SM.opener_ruling_a(m, a, f)
                if ruled:
                    ch["step_a_first"].update(fails=[], verdict=SM.owner_rulings().PASS_BY_RULING, **ruled)
            if a is not None and list(f or []) == ["RETRACTION"]:    # the RETRACTION rulings, as the seal applies
                got = SM.owner_rulings().retraction_ruling(m, a)       # them (the narrow 63d4eb7f ruling; Resolution D)
                if got:
                    a, f = got[2], []
                    ch["step_a_first"].update(fails=[], verdict=got[0], why=got[1])
            if a is None or f:
                opener = (UNMEASURED if (a is None or PK.is_held(f)) else FAIL, "step A, first family", f or "no verdict")
                if opener[0] == FAIL and a2_every_role(f):     # A.2 (the execution owner, 9 Dec 2026 22:50 ET): a
                    return stop(FAIL, "step A, first family", f)   # code beyond the referent and the condition refuses
        if opener is not None:                                     # the cut in EVERY role (episode.scope_of)
            ch["opener"] = {"status": opener[0], "stage": opener[1], "why": str(opener[2])[:400]}
    live = (["hook"] if "hook" in roles and opener is None else []) + (["clip"] if "clip" in roles else [])
    if not live:
        return stop(*opener)
    if not paid("the visual check"):
        return r
    v = run.recorded_visual(m) or VP.visual_for(run.router, m, run.work_dir, run.vcache)
    ch["visual"] = {k: v.get(k) for k in ("measured", "flags", "formats", "backend", "why", "cached", "usd")}
    if not v.get("measured"):
        return stop(UNMEASURED, "the visual check", v.get("why"))
    stage, why = SM.visual_block(v, False)
    if stage:
        ch["visual"]["block"] = why
        return stop(FAIL, stage, why)
    if "hook" in live and VP.hook_block(v):         # ruling 70: the hook's own (an opener only)
        live.remove("hook")
        ch["opener"] = {"status": FAIL, "stage": "the hook", "why": str(VP.hook_block(v))[:400]}
        if not live:
            return stop(FAIL, "the hook", VP.hook_block(v))
    if not paid("the exclusion screen"):
        return r
    e = PK.exclusion_for(run.router, m, run.sources, run.exc)
    ch["exclusion"] = {k: e.get(k) for k in ("verdict", "why", "backend", "measured")}
    if not e.get("measured"):
        return stop(UNMEASURED, "the exclusion screen", e.get("why"))
    if e.get("verdict") != "keep":
        return stop(FAIL, "the exclusion screen", e.get("why"))
    r.update(status=PASS, stage="banked", banked=sorted(live))
    return r


def bank(run, cands, budget, say, workers=4):
    """Every candidate through the free rules, the lock (the screen's requests), then check_one in parallel ->
    {key: record}; key "<i>.0" (i: the candidate's place), the seal record's own key form."""
    out, alive, roles = {}, {}, {}
    for i, c in enumerate(cands):
        k = f"{i}.0"
        got = SM.resolve(c["spec"], run.by_id, run.sources, run.ctx)
        out[k] = {"spec": c["spec"], "cut": c["id"], "channel": c.get("channel"), "video": c.get("video"),
                  "resolved": isinstance(got, dict), "moment_id": got["moment_id"] if isinstance(got, dict) else
                  c["spec"]["moment_id"], "status": None, "stage": None, "why": None, "banked": [], "checks": {}}
        if not isinstance(got, dict):
            out[k].update(status=FAIL, stage="the pool", why=got)
            continue
        free = {role: run.free(got, role) for role in ("hook", "clip")}
        out[k]["checks"]["free"] = free
        roles[k] = [role for role, w in free.items() if not w]
        if not roles[k]:
            out[k].update(status=FAIL, stage="free rules", why="; ".join(f"{r_}: {w}" for r_, w in free.items()))
            continue
        out[k]["checks"]["edge_free"] = SM.edge_free(got, run.sources)
        alive[k] = got
    hooks = [k for k in alive if "hook" in roles[k]]
    clips = [k for k in alive if "hook" not in roles[k]]
    groups, left = SM.lock_groups(hooks, clips, lambda k: (alive[k]["video_id"], float(alive[k]["start"]),
                                                          float(alive[k]["end"])))
    for k in (clips if not hooks else left):
        out[k].update(status=UNMEASURED, stage="lock", why="not asked: no opener candidate on another video leads "
                                                           "a request (one clip a video, L-y 4)")
    say(f"  the lock: {len(groups)} request(s) for {sum(map(len, groups))} candidate(s)")
    rows_of = {}
    with ThreadPoolExecutor(max_workers=max(1, min(6, len(groups)))) as ex:
        for g, (rows, pre) in ex.map(lambda g: (g, run.lock([alive[x] for x in g])), groups):
            for n, k in enumerate(g):
                row = rows.get(n) if rows else None
                v = (row or {}).get("verdict")
                out[k]["checks"]["lock"] = {"verdict": v, "why": (row or {}).get("why") or pre.get("error")}
                if v == "hold":
                    out[k].update(status=FAIL, stage="lock", why=f"hold: {row.get('why')}")
                elif v not in ("pass", "adopt"):
                    out[k].update(status=UNMEASURED, stage="lock", why=f"{v or 'no verdict'}: "
                                                                        f"{(row or {}).get('why') or pre.get('error')}")
                else:
                    cm = PK.heard(alive[k], row) if v == "adopt" else None
                    alive[k] = cm if cm is not None else alive[k]
                    rows_of[k] = row
    lk = threading.Lock()

    def one(k):
        try:
            r = check_one(run, budget, alive[k], roles[k], rows_of[k], say)
        except Exception as e:                      # noqa: BLE001  never a pass: recorded, the others go on
            r = {"status": UNMEASURED, "stage": "the bank", "why": f"{type(e).__name__}: {str(e)[:300]}", "banked": [],
                 "checks": {}, "moment": alive[k]}
        with lk:
            say(f"  {k} {out[k]['channel']} {out[k]['cut'][:8]}: {r['status']} at {r['stage']}"
                f"{(': ' + str(r['why'])[:160]) if r['why'] and r['status'] != PASS else ''} "
                f"(the bank's spend so far ${budget.used():.4f})")
        return k, r
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k, r in ex.map(one, [k for k in alive if k in rows_of]):
            m = r.pop("moment")
            out[k]["checks"].update(r.pop("checks"))
            out[k].update(r, moment_id=m["moment_id"], start=m.get("start"), end=m.get("end"),
                          published_at=m.get("published_at"), text=m.get("text"),
                          seconds=round(float(m["end"]) - float(m["start"]), 2))
            alive[k] = m
    return out, alive


def merge(path, run_name, out, alive, window_h, now):
    """docs/m1/bank/BANK.json: {"banked": {cut: entry}, "refused": {cut: entry}, "runs": [...]}, merged by cut id (a
    later answer on the same cut replaces the earlier); NOT_ASKED and UNMEASURED cuts are left to be asked again.
    Under the bank's own lock (m1/bankfile.locked), written whole (atomic: bankfile.write; the execution owner's order
    of 11 Dec 2026 12:55 ET, R1: the banker and a hand run never lose each other's answers)."""
    from m1 import bankfile as BF
    with BF.locked(path):
        return _merge(path, run_name, out, alive, window_h, now)


def _merge(path, run_name, out, alive, window_h, now):
    try:
        with open(path) as f:
            b = json.load(f)
    except (OSError, ValueError):
        b = {}
    b.setdefault("banked", {})
    b.setdefault("refused", {})
    b.setdefault("runs", [])
    for k, x in out.items():
        cut = x["cut"]
        rec = {"run": run_name, "key": k, "moment_id": x["moment_id"], "spec": x["spec"], "channel": x["channel"],
               "video": x["video"], "at": now.isoformat(timespec="seconds")}
        if x["status"] == PASS:
            m = alive[k]
            b["refused"].pop(cut, None)
            b["banked"][cut] = dict(rec, roles=x["banked"], words=x.get("text"), seconds=x.get("seconds"),
                                    start=x.get("start"), end=x.get("end"), published_at=x.get("published_at"),
                                    expires_at=expires(m, window_h),
                                    checks={c: ("PASS" if c != "opener" else v) for c, v in x["checks"].items()
                                            if c not in ("free", "edge_free")},
                                    opener_refused=x["checks"].get("opener"))
        elif x["status"] == FAIL:
            b["banked"].pop(cut, None)
            b["refused"][cut] = dict(rec, stage=x["stage"], why=x["why"])
    apply_a2(b)                                       # A.2 over what is banked (idempotent)
    b["runs"].append({"run": run_name, "at": now.isoformat(timespec="seconds"),
                      "counts": {s: sum(1 for x in out.values() if x["status"] == s)
                                 for s in (PASS, FAIL, UNMEASURED, NOT_ASKED)}})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    from m1 import bankfile as BF
    BF.write(path, b)
    return b


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cands")
    ap.add_argument("--budget-usd", type=float, default=1.50)
    ap.add_argument("--keep-usd", type=float, default=1.20)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--bank", default=BANK)
    a = ap.parse_args(argv)
    import lean_ops as LO
    import moments as M
    import proof_ledger as PLD
    import proof_saved_runs as PS
    import ledger_build as LB
    import spend_ceiling as SC
    if os.environ.get("PP_SPEND_CEILING") != "1" or not SC.peek().get("exists"):
        print("REFUSED: run in the build stage's environment (stage_env.sh: the ceiling and the day's ledger)")
        return 2
    if subprocess.run(["tmux", "has-session", "-t", f"={LOCK_SESSION}"], capture_output=True).returncode != 0:
        print(f"REFUSED: the lock service ({LOCK_SESSION}) is not up: `m1/launch.py start` first, `restore` after")
        return 2
    requests_dir, why = service_requests()
    if requests_dir is None:
        print(f"REFUSED: {why}")
        return 2
    cands = json.load(open(a.cands))
    window = PPN.window_h()
    now = datetime.now(timezone.utc)
    out_dir = os.path.join(SM.OUT_ROOT, "screen_" + now.strftime("%Y%m%dT%H%M%SZ"))
    os.makedirs(out_dir)
    logf = open(os.path.join(out_dir, "m1_seal.log"), "a")
    lk = threading.Lock()

    def say(s):
        with lk:
            print(s, flush=True)
            logf.write(s + "\n")
            logf.flush()
    budget = Budget(SC, a.budget_usd, a.keep_usd)
    say(f"=== THE BANK {os.path.basename(out_dir)}: {len(cands)} candidates from {a.cands}, window {window:g} h, clock "
        f"{now.isoformat(timespec='seconds')}; budget ${a.budget_usd:.2f}, keeping ${a.keep_usd:.2f} of the day's room")
    ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
    since = datetime.fromisoformat(LO.SINCE.replace("Z", "+00:00"))
    rows, rep = LB.rows(since, now, horizon_h=window, expiry_h=window if window != PPN.WINDOW_H else None)
    wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
    moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                          ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                          word_pass_refused=wp_rep.get("refused") or [])
    delivered, _last, _pins = PLD.delivered_pins(list(LO.DELIVERED))
    say(f"  pool: {len(rows)} rows, {len(moments)} moments; the lock's requests go to {requests_dir} (the running "
        f"service's, {LOCK_START})")
    router = PLD.build_router("heimdall_first", None, None)
    work = os.path.join(SM.OUT_ROOT, "run", "work")              # the launches' shared work folder (their sheets)
    man = {"editor": EDITOR, "slots": [], "story": {"id": "BANK", "headline": "the bank"}}
    run = SM.Run(man, router, moments, sources, ctx, delivered, work, out_dir,
                 SM.lock_for("on", out_dir, say, None, requests_dir, None), say, optout=M.optout_ids(),
                 records_root=SM.OUT_ROOT)
    rec = {"kind": "bank", "argv": sys.argv[1:], "window_h": window, "now": now.isoformat(), "run": run.rec}
    try:
        out, alive = bank(run, cands, budget, say, a.workers)
        run.rec["candidates"] = out
    finally:
        import visual_pin as VP
        VP.save_cache(run.caches["visual"], run.vcache)
        rec["bank_usd"] = budget.used()
        with open(os.path.join(out_dir, "M1_RECORD.json"), "w") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False, default=str)
    b = merge(a.bank, os.path.basename(out_dir), out, alive, window, now)
    n = {s: sum(1 for x in out.values() if x["status"] == s) for s in (PASS, FAIL, UNMEASURED, NOT_ASKED)}
    say(f"=== THE BANK {os.path.basename(out_dir)}: {n}; spent ${budget.used():.4f}; BANK.json now "
        f"{len(b['banked'])} banked ({sum('hook' in x['roles'] for x in b['banked'].values())} openers, "
        f"{sum('clip' in x['roles'] for x in b['banked'].values())} supports on "
        f"{len({x['channel'] for x in b['banked'].values()})} channels)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
