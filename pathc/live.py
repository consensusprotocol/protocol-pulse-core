"""pathc/live.py: STEP 8 (owner directive, 29 Nov 2026 17:34 ET), the build stage of the ONE live path C run.

Path C chooses; the lean builder builds what it chose:
1. THE FRESH POOL from ingestion, read exactly as the lean driver reads it (ledger_build.rows since --since on the
   launch's clock, the word pass, the delivered pins' spans), at the NARROWEST window of OWNER_WINDOWS_H that yields an
   eligible story (owner revision 1; docs/pathc/OWNER_REVISIONS_2026-11-29.md);
2. THE STORY: path C's free pick, three channels preferred, then two, then one (owner revision 2);
3. THE MENU AND THE SLOT FORM (pathc/menu.py, pathc/form.py): the local director (gemma3:27b on GPU0, under the lease)
   first, with its one corrective round; when its plan fails the gate, the PAID director through the build's router
   (role pathc_director = the existing writers' chain: no new provider), with its one corrective round;
4. THE BUILD: the plan's clips and their alternates become the lean driver's --only set, and the lean driver
   (tests/package/proof_ledger.py, run as __main__ with every argument the launcher gave it, plus --only and --hours)
   verifies them with real calls, writes and voices the lines, and pins the package (its pin carries the lean
   builder's gates, which the existing render requires). The launcher renders and delivers that pin.
With no eligible story at any window, or a plan that fails both directors, nothing is built: the lean driver is not
run, and this records why (exit 3; the launcher then names the blocker).
Records: /home/ultron/pp_pathc_out/live_<UTC stamp>/PATHC_LIVE.json (every window's counts, the story, the menu, each
director's rounds), MENU.txt, DIRECTOR_PROMPT.txt, ONLY.json.
  python3 -B pathc/live.py --probe [--since ISO]        the free part only (pool, story, menu): no model, no paid call
  python3 -B pathc/live.py <the lean driver's arguments>  the launcher's build stage (DRIVER)"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "tests", "package"))
import pathc  # noqa: E402,F401  (sys.path: pipeline, tests/select_by_id, tests/package)

OUT_ROOT = "/home/ultron/pp_pathc_out"
STORIES = "/home/ultron/pulse_intel/stories"
LEAN_DRIVER = os.path.join(REPO, "tests", "package", "proof_ledger.py")
OWNER_WINDOWS_H = (12.0, 24.0, 48.0, 72.0)     # owner revision 1: the narrowest that yields an eligible story
CHANNEL_PREFERENCE = (3, 2, 1)                 # owner revision 2: three preferred; two and one permitted
SINCE = "2026-11-13T03:01:09Z"                 # the launcher's --since (lean_ops.SINCE)
NO_PLAN_EXIT = 3
DIRECTOR_DEADLINE_S = 240                       # one paid director answer waits at most this long


def stories_file(now):
    """The newest stories file generated at or before `now` (the last four UTC days)."""
    best = None
    for k in range(4):
        day = (now - timedelta(days=k)).strftime("%Y-%m-%d")
        for f in sorted(glob.glob(os.path.join(STORIES, day, "stories_*.json"))):
            try:
                with open(f) as fh:
                    g = datetime.fromisoformat(json.load(fh)["generated_at"].replace("Z", "+00:00"))
            except (OSError, ValueError, KeyError, TypeError):
                continue
            if g <= now and (best is None or g > best[0]):
                best = (g, f)
    return best[1] if best else None


def fresh_pool(now, since, hours, delivered_paths, log):
    """The lean driver's own pool reading (proof_ledger._main's inputs step, without its variants) -> (moments,
    delivered spans, the adapter's report, ctx)."""
    import eligibility as E
    import ledger_build as LB
    import proof_ledger as PLD
    import proof_saved_runs as PS
    delivered, _last, _pins = PLD.delivered_pins(delivered_paths)
    ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
    rows, rep = LB.rows(since, now, horizon_h=hours)
    wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
    moments, _sources, _inputs = LB.build_inputs(rows, ctx, log=log, word_pass=wp,
                                                 ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                                 word_pass_refused=wp_rep.get("refused") or [])
    return moments, delivered, rep, ctx


def choose(now, since, delivered_paths, log):
    """Every window in order, every channel count in order: the first eligible story. -> (pick or None, trace)."""
    from pathc import pool as POOL
    sf = stories_file(now)
    trace = {"stories_file": sf, "windows": []}
    if sf is None:
        return None, trace
    for h in OWNER_WINDOWS_H:
        moments, delivered, rep, ctx = fresh_pool(now, since, h, delivered_paths, lambda *_: None)
        srcs, why_src = POOL.window_sources(moments, ctx)
        stories, _srec = POOL.read_stories(sf, moments)
        w = {"hours": h, "moments": len(moments), "windows_loaded": len(srcs), "stories": len(stories),
             "adapter_excluded": rep.get("excluded"), "by_channels": {}}
        trace["windows"].append(w)
        for n in CHANNEL_PREFERENCE:
            story, rows = POOL.pick_story(stories, moments, srcs, now, delivered, min_channels=n, window_h=h)
            w["by_channels"][n] = rows
            if story is not None:
                log(f"  window {h:g} h: story {story['story_id']} '{story.get('headline')}' with "
                    f"{next(r['channels'] for r in rows if r.get('chosen'))} channel(s) (asked >= {n})")
                return {"hours": h, "min_channels": n, "story": story, "moments": moments, "sources": srcs,
                        "delivered": delivered, "ctx": ctx, "stories_file": sf}, trace
        log(f"  window {h:g} h: {len(moments)} moments, {len(stories)} stories, no eligible story at 3, 2 or 1 "
            f"channel(s)")
    return None, trace


def json_only(text):
    """A writer's reply -> its one JSON object's text (markdown fences or words around it removed); unchanged when
    there is no braces pair (then the form check refuses it as not JSON)."""
    t = str(text or "")
    if "```" in t:
        parts = t.split("```")
        t = max((x[4:] if x.startswith("json") else x for x in parts[1::2]), key=len, default=t)
    a, b = t.find("{"), t.rfind("}")
    return t[a:b + 1] if 0 <= a < b else t


class RouterClient:
    """The paid director's client: MenuDirector's ask_messages over ONE router role (the conversation flattened into
    one prompt for the corrective round)."""

    def __init__(self, router, role):
        self.router, self.role, self.backends = router, role, []

    def ask_messages(self, messages, max_tokens, seed=7):
        if len(messages) == 1:
            prompt = messages[0]["content"]
        else:
            prompt = "\n\n".join(f"--- {m['role'].upper()} ---\n{m['content']}" for m in messages) + \
                "\n\n--- ASSISTANT ---\n"
        r = self.router.call(self.role, prompt, max_tokens, seed, deadline_s=DIRECTOR_DEADLINE_S)
        self.backends.append(getattr(r, "backend", None))
        return json_only(r.text)


def plan_story(pick, out, router_factory, log):
    """The menu, the local director, then the paid one. -> (plan, menu, record) or (None, menu, record)."""
    from pathc import form as F
    from pathc import menu as MN
    from pathc import pool as POOL
    from pathc.build import source_meta
    from pathc import director as D
    story, moments, srcs, now = pick["story"], pick["moments"], pick["sources"], pick["ctx"].now
    meta = source_meta(moments, srcs)
    by_mid = {m["moment_id"]: m for m in moments}
    in_pool = [by_mid[x] for x in story.get("moment_ids") or [] if x in by_mid]
    caches = os.path.join(REPO, "tests", "package", "proof")
    views, pictures = MN.load_recorded(os.path.join(out, "no_build_dir"), caches, moments)
    menu = MN.build_menu(in_pool, srcs, meta, now, pick["delivered"], views, pictures, window_h=pick["hours"])
    mtext = MN.menu_text(menu)
    with open(os.path.join(out, "MENU.txt"), "w") as f:
        f.write(mtext + "\n\nOPENER IDS: " + ", ".join(menu["opener_ids"]) + "\n")
    chans = len({c["channel_id"] for c in menu["candidates"]})
    rec = {"menu": {"size": len(menu["candidates"]), "channels": chans, "opener_ids": menu["opener_ids"],
                    "removed": menu["removed"],
                    "candidates": [{k: c[k] for k in ("id", "channel", "video_id", "start", "end", "duration", "flags",
                                                      "opener_ok", "text", "moment_id")} for c in menu["candidates"]]},
           "directors": []}
    log(f"  menu: {len(menu['candidates'])} candidate(s) on {chans} channel(s), {len(menu['opener_ids'])} "
        f"opener-eligible; removed {json.dumps(menu['removed'])}")
    registry = POOL.registry()
    ed = F.edition(menu, now, pick["delivered"], registry, window_h=pick["hours"], clips_floor=False)
    rec["edition"] = ed
    log(f"  edition (software, no model): {ed['min_channels']} channel(s) at least; an example line-up that passes "
        f"{ed['example']}; tried {ed['tried']}" + (f"; capped at {ed['capped']}" if ed["capped"] else ""))
    if not menu["opener_ids"] or ed["min_channels"] is None:
        rec["why"] = (f"no line-up of the menu's {len(menu['candidates'])} candidate(s) ({chans} channel(s), "
                      f"{len(menu['opener_ids'])} opener-eligible) passes the deterministic checks: no model asked")
        rec["no_lineup"] = True
        return None, menu, rec
    menu["edition"] = ed
    prompt = F.prompt(story, menu, now)
    with open(os.path.join(out, "DIRECTOR_PROMPT.txt"), "w") as f:
        f.write(prompt)

    def check(pl):
        return F.plan_check(pl, menu, now, pick["delivered"], registry)

    from pathc.local_model import LocalModel
    lm = LocalModel(log=log)
    d = {"director": "local gemma3:27b"}
    try:
        with lm.session():
            plan, dinfo = F.MenuDirector(lm).plan(prompt, menu, check)
        d.update(status="VALID", rounds=dinfo)
        rec["directors"].append(d)
        return plan, menu, rec
    except D.PlanInvalid as e:                    # FormInvalid included
        d.update(status=f"PLAN FAILURE: {type(e).__name__}", faults=e.faults, rounds=getattr(e, "rec", None),
                 kind="malformed" if isinstance(e, F.FormInvalid) else "checks")
    except BaseException as e:                    # noqa: BLE001  the lease, the listener: a failed plan step
        if isinstance(e, (KeyboardInterrupt, SystemExit)):
            raise
        d.update(status=f"NO PLAN: {type(e).__name__}: {str(e)[:300]}")
    finally:
        d["local_model"] = {"evidence": lm.evidence, "calls": lm.calls, "cache_hits": lm.hits}
    rec["directors"].append(d)
    log(f"  local director: {d['status']}; the paid director ({D.PaidDirector.ROLE}) next")
    client = RouterClient(router_factory(), D.PaidDirector.ROLE)
    d2 = {"director": f"paid ({D.PaidDirector.ROLE})"}
    try:
        plan, dinfo = F.MenuDirector(client).plan(prompt, menu, check)
        d2.update(status="VALID", rounds=dinfo, backends=client.backends)
        rec["directors"].append(d2)
        return plan, menu, rec
    except D.PlanInvalid as e:
        d2.update(status=f"PLAN FAILURE: {type(e).__name__}", faults=e.faults, rounds=getattr(e, "rec", None),
                  backends=client.backends, kind="malformed" if isinstance(e, F.FormInvalid) else "checks")
    except Exception as e:                        # noqa: BLE001  a provider error: no plan
        d2.update(status=f"NO PLAN: {type(e).__name__}: {str(e)[:300]}", backends=client.backends)
    rec["directors"].append(d2)
    return None, menu, rec


def only_set(plan, menu):
    """The plan's clips, then each slot's alternates -> the lean driver's --only ids (parent moment ids, in order)."""
    ids = [plan["ids"][s] for s in plan["order"]]
    for s in plan["order"]:
        ids += plan["alternate_ids"].get(s) or []
    return list(dict.fromkeys(menu["by_id"][i]["moment_id"].split("~")[0] for i in ids))


def router_for(routing):
    """The lean driver's own router (its ledger, ceiling, chains), with pathc_director on the writers' chain."""
    import proof_ledger as PLD
    import proof_ly as PL
    from pathc import director as D
    r = PLD.build_router(routing, None, None)
    if D.PaidDirector.ROLE not in r.chains:
        r.chains[D.PaidDirector.ROLE] = list(PL.WRITERS)
    return r


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--since", default=SINCE)
    ap.add_argument("--routing", default="heimdall_first")
    ap.add_argument("--delivered", nargs="+", default=None)
    ap.add_argument("--out-dir-file", default=None)
    ap.add_argument("--build-no", type=int, default=None)
    a, _rest = ap.parse_known_args(argv)
    import lean.lean_ops as LO  # noqa: F401  (the launcher's DELIVERED list, when not given)
    delivered_paths = a.delivered or [os.path.join(REPO, x) for x in LO.DELIVERED]   # the probe's default
    delivered_paths = [x if os.path.isabs(x) else os.path.join(REPO, x) for x in delivered_paths]
    now = datetime.now(timezone.utc)
    since = datetime.fromisoformat(a.since.replace("Z", "+00:00"))
    out = os.path.join(OUT_ROOT, f"live_{now.strftime('%Y%m%dT%H%M%SZ')}")
    os.makedirs(out)
    logf = open(os.path.join(out, "pathc_live.log"), "a")

    def log(s):
        print(s, flush=True)
        logf.write(s + "\n")
        logf.flush()
    log(f"=== PATH C LIVE ({'PROBE: no model, no paid call' if a.probe else 'the build stage'}) "
        f"{now.isoformat(timespec='seconds')}: out {out}")
    rec = {"now": now.isoformat(), "since": since.isoformat(), "probe": a.probe, "argv": argv}
    t0 = time.time()
    pick, trace = choose(now, since, delivered_paths, log)
    rec["choose"] = {"stories_file": trace["stories_file"], "windows": [
        {k: w[k] for k in ("hours", "moments", "windows_loaded", "stories", "adapter_excluded")} |
        {"by_channels": {str(n): [{k: r.get(k) for k in ("story_id", "headline", "usable", "channels", "seconds",
                                                         "chosen", "why")} for r in rows]
                         for n, rows in w["by_channels"].items()}} for w in trace["windows"]]}
    rc = NO_PLAN_EXIT
    try:
        if pick is None:
            rec["outcome"] = "NO ELIGIBLE STORY at 12, 24, 48 or 72 h with 3, 2 or 1 channel(s)"
            log("NO ELIGIBLE STORY: " + json.dumps([{"hours": w["hours"], "stories": w["stories"]}
                                                     for w in trace["windows"]]))
            if not a.probe:
                outcome(out, a.build_no, None, "NO_ELIGIBLE_STORY", "pool", rec["outcome"], log)
            return rc
        chosen_row = next(r for r in pick_rows(trace, pick) if r.get("chosen"))
        rec["pick"] = {"hours": pick["hours"], "min_channels": pick["min_channels"], "story_id":
                       pick["story"]["story_id"], "headline": pick["story"].get("headline"),
                       "channels": chosen_row["channels"], "usable": chosen_row["usable"],
                       "seconds": chosen_row["seconds"]}
        if a.probe:
            from pathc import menu as MN
            from pathc.build import source_meta
            by_mid = {m["moment_id"]: m for m in pick["moments"]}
            in_pool = [by_mid[x] for x in pick["story"].get("moment_ids") or [] if x in by_mid]
            menu = MN.build_menu(in_pool, pick["sources"], source_meta(pick["moments"], pick["sources"]), now,
                                 pick["delivered"], window_h=pick["hours"])
            rec["menu"] = {"size": len(menu["candidates"]), "opener_ids": menu["opener_ids"],
                           "channels": len({c["channel_id"] for c in menu["candidates"]}), "removed": menu["removed"]}
            log(f"PROBE: menu {rec['menu']}")
            rec["outcome"] = "PROBE"
            return 0
        try:
            plan, menu, prec = plan_story(pick, out, lambda: router_for(a.routing), log)
        except Exception as e:                    # noqa: BLE001  recorded as the build's one outcome, never hidden
            rec["outcome"] = f"the plan step failed: {type(e).__name__}: {str(e)[:300]}"
            log(rec["outcome"])
            outcome(out, a.build_no, pick["story"], "INDETERMINATE", "director", rec["outcome"], log)
            raise
        rec.update(prec)
        if plan is None:
            rec["outcome"] = "NO PLAN: " + "; ".join(d["status"] for d in prec["directors"]) if prec["directors"] \
                else "NO PLAN: " + prec.get("why", "")
            log(rec["outcome"])
            if prec.get("no_lineup"):             # STEP 9: software found no passing line-up: no model was asked
                outcome(out, a.build_no, pick["story"], "NO_ELIGIBLE_STORY", "menu", rec["outcome"], log)
                return rc
            last = (prec["directors"] or [{}])[-1]   # a malformed form or no answer is no decision: INDETERMINATE
            unanswered = last.get("status", "").startswith("NO PLAN") or last.get("kind") == "malformed"
            outcome(out, a.build_no, pick["story"], "INDETERMINATE" if unanswered else "HARD_REJECTED", "director",
                    rec["outcome"], log)
            return rc
        ids = only_set(plan, menu)
        rec["plan"] = {"ids": plan["ids"], "alternate_ids": plan["alternate_ids"],
                       "transitions": plan["transitions"], "closing_line": plan["closing_line"], "only": ids}
        only_path = os.path.join(out, "ONLY.json")
        with open(only_path, "w") as f:
            json.dump({"ids": ids, "why": f"path C STEP 8: story {pick['story']['story_id']} "
                                          f"'{pick['story'].get('headline')}', window {pick['hours']:g} h, the "
                                          f"{prec['directors'][-1]['director']} director's plan and alternates"}, f)
        cmd = [sys.executable, "-B", LEAN_DRIVER, *argv, "--only", only_path, "--hours", f"{pick['hours']:g}"]
        log(f"  the lean driver builds the plan's {len(ids)} moment(s): {' '.join(cmd)}")
        rec["lean_cmd"] = cmd
        _write(out, rec)
        rc = subprocess.call(cmd, cwd=REPO)
        rec["lean_exit"] = rc
        rec["outcome"] = f"the lean driver exited {rc}"
        log(rec["outcome"])
        return rc
    finally:
        rec["seconds"] = round(time.time() - t0, 1)
        _write(out, rec)
        logf.close()


def outcome(out, build_no, story, kind, stage, why, log):
    """The build's ONE outcome line when path C stops before the lean driver runs (the launcher's end message reads it)."""
    import outcomes as O
    from pathc.build import outcome_line
    line = outcome_line(os.path.basename(out), build_no, story, {"outcome": kind, "stage": stage, "gate": why,
                                                                "why": why})
    O.write_once(line)
    log(f"  outcome line: {kind} at {stage}: {line['note']}")


def pick_rows(trace, pick):
    w = next(x for x in trace["windows"] if x["hours"] == pick["hours"])
    return w["by_channels"][pick["min_channels"]]


def _write(out, rec):
    with open(os.path.join(out, "PATHC_LIVE.json"), "w") as f:
        json.dump(rec, f, indent=1, default=str)


if __name__ == "__main__":
    sys.exit(main())
