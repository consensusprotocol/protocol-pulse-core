#!/usr/bin/env python3
"""THE BANKER'S LINE-UP TARGETS (the execution owner, 11 Dec 2026: 12:45 ET item 3, "bank the short list's never-asked
clips (24 h first ...)", and R1/R2, "the episode tries line-ups made ENTIRELY of banked clips"). A line-up holding a
clip refused on record can never be made only of banked clips, so the bank's money goes first to the never-asked clips
of the line-ups that hold NO clip refused in its role (the registry the episode itself reads: episode.recorded_refusals
and the delivered stories, editor.refused_index / is_refused, each clip in its role after its predecessor):
- the episode's own enumeration (m1/lineups.py at each window, exactly as launch_episode runs it; free);
- the windows narrowest first (24 h, then 48 h, then 72 h); within one, the line-ups with the fewest clips still to
  ask first (the closest to whole), then the enumeration's rank;
- each line-up's clips in their roles (the opener as an opener, the supports as supports), every cut already banked,
  refused or expired left out, the channels whose crop failed skipped (bank_select.skipped_channel);
- written in bank_select's candidate format from the pool read (POOL.json: the cut's spec, channel, video, words).
Exit 3 when no line-up of any window is free of refusals (the banker then takes bank_select --order fresh).
  python3 -B m1/tools/bank_targets.py POOL.json OUT.json [--windows 24,48,72] [--max 8] [--min-openers 1]"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for _p in (os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
           os.path.join(REPO, "tests", "package", "lean"), REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def free_lineups(lu, refused):
    """The enumeration's line-ups none of whose clips the registry refuses in its role (after its predecessor)."""
    from m1 import editor as ED
    from m1 import episode as EP
    idx, cuts, out = ED.refused_index(refused), EP.cut_index(lu), []
    for x in lu.get("lineups") or []:
        prev, ok = None, True
        for i, cid in enumerate(x["ids"]):
            pred = ED.words_sha((cuts.get(prev) or {}).get("text")) if prev else None
            if cid in cuts and ED.is_refused(cuts[cid], idx, "opener" if i == 0 else "clip", pred):
                ok = False
                break
            prev = cid
        if ok:
            out.append(x)
    return out


def targets(lus, refused, banked, dead=(), skip=None):
    """lus: [(window_h, line-ups)] narrowest first; banked: the cut ids already banked; dead: the cut ids refused or
    expired in the bank; skip(channel): True for a channel whose clips the bank never asks (its crop failed) ->
    [{"id", "role", "window_h", "story", "lineup"}] in asking order, each (cut, role) once. A line-up counts only
    when it can become ENTIRELY banked: no clip refused in its role, none dead, none on a skipped channel unless
    already banked."""
    from m1 import episode as EP
    banked, dead = set(banked), set(dead)
    out, seen = [], set()
    for w, lu in lus:
        cuts = EP.cut_index(lu)
        free = [x for x in free_lineups(lu, refused)
                if not any(i in dead for i in x["ids"]) and
                not any(i not in banked and skip and skip((cuts.get(i) or {}).get("channel")) for i in x["ids"])]
        free.sort(key=lambda x: (sum(1 for i in x["ids"] if i not in banked), x.get("rank", 0)))
        for x in free:
            for i, cid in enumerate(x["ids"]):
                role = "hook" if i == 0 else "clip"
                if cid in banked or (cid, role) in seen:
                    continue
                seen.add((cid, role))
                out.append({"id": cid, "role": role, "window_h": w, "story": x.get("story"), "lineup": x["ids"]})
    return out


def as_candidates(tg, pool_cuts, skipped, max_n, min_openers=1):
    """The targets in bank_select's candidate format (the pool's spec, channel, video, words), each cut once with all
    its roles, the crop-failed channels skipped, at most max_n, at least min_openers opener candidates first when any
    exists (a support's lock request needs an opener on another video: bank.lock_groups, L-y 4)."""
    by = {c["id"]: c for c in pool_cuts}
    roles, order = {}, []
    for t in tg:
        c = by.get(t["id"])
        if c is None or skipped(c.get("channel")):
            continue
        if t["id"] not in roles:
            roles[t["id"]] = []
            order.append(t)
        if t["role"] not in roles[t["id"]]:
            roles[t["id"]].append(t["role"])
    openers = [t for t in order if "hook" in roles[t["id"]]][:min_openers]
    rest = [t for t in order if t not in openers]
    out = []
    for t in (openers + rest)[:max_n]:
        c = by[t["id"]]
        out.append({"id": c["id"], "spec": c.get("spec") or {"moment_id": c["id"], "text": c.get("text")},
                    "channel": c.get("channel"), "video": c.get("video"), "published_at": c.get("published_at"),
                    "age_h": c.get("age_h"), "s": c.get("s"), "roles": sorted(roles[t["id"]]), "text": c.get("text"),
                    "stories": [t.get("story")], "target": {"window_h": t["window_h"], "lineup": t["lineup"]}})
    return out


def enumerate_windows(out_dir, windows):
    """m1/lineups.py at each window exactly as launch_episode runs it (free) -> [(window_h, line-ups)]."""
    from m1 import launch as ML

    class Dry:
        dry = True                                   # build_env(write=False): the run's shim is never rewritten here
    pins = ML.EP.delivered_pins(ML.LO.DELIVERED, REPO)
    p = ML.LO.paths(ML.M1_RUN)
    got = []
    for w in windows:
        env = dict(os.environ, **ML.build_env(Dry(), p, "banker", w))
        lj = os.path.join(out_dir, f"lineups_w{w:g}.json")
        with open(os.path.join(out_dir, f"lineups_w{w:g}.log"), "w") as lf:
            rc = subprocess.run(["python3", "-B", "-u", "m1/lineups.py", "--story-hours", f"{w:g}", "--top", "0",
                                 "--json", lj, "--delivered", *pins], env=env, cwd=REPO, stdout=lf,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=1800).returncode
        if rc == 0:
            with open(lj) as f:
                got.append((w, json.load(f)))
    return got, pins


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pool")
    ap.add_argument("out")
    ap.add_argument("--windows", default="24,48,72")
    ap.add_argument("--max", type=int, default=8)
    ap.add_argument("--min-openers", type=int, default=1)
    ap.add_argument("--bank", default=os.path.join(REPO, "docs", "m1", "bank", "BANK.json"))
    a = ap.parse_args(argv)
    os.chdir(REPO)
    from m1 import episode as EP
    from m1 import bankfile as BF
    from m1.tools import bank_select as BS
    t0 = time.time()
    lus, pins = enumerate_windows(os.path.dirname(os.path.abspath(a.out)),
                                  [float(x) for x in a.windows.split(",") if x])
    refused = {"keys": [], "notes": [], "moments": EP.recorded_refusals(), "delivered": EP.delivered_stories(pins),
               "verdicts": EP.recorded_verdicts(), "evidence": EP.recorded_evidence()}
    b = BF.read(a.bank)
    tg = targets(lus, refused, set(b.get("banked") or {}), set(b.get("refused") or {}) | set(b.get("expired") or {}),
                 BS.skipped_channel)
    with open(a.pool) as f:
        pool = json.load(f)
    cands = as_candidates(tg, pool.get("cuts") or [], BS.skipped_channel, a.max, a.min_openers)
    free = {f"{w:g}": len(free_lineups(lu, refused)) for w, lu in lus}
    print(f"line-ups free of refusals by window: {free}; {len(tg)} never-asked (cut, role) targets; "
          f"{len(cands)} candidates ({time.time() - t0:.0f} s)")
    for c in cands:
        print(f"  {'/'.join(c['roles']):10} {str(c['channel'])[:22]:22} {c['id'][:8]} {c['target']['window_h']:g} h "
              f"line-up {[i[:8] for i in c['target']['lineup']]}")
    with open(a.out, "w") as f:
        json.dump(cands, f, indent=1, ensure_ascii=False)
    return 0 if cands else 3


if __name__ == "__main__":
    sys.exit(main())
