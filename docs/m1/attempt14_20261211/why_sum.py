import json, os, sys, collections
REPO = "/home/ultron/worktrees/pp-m1"
sys.path[:0] = [os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"), os.path.join(REPO, "tests", "package", "lean"), REPO]
os.chdir(REPO)
from m1 import launch as ML
from m1 import editor as ED
LO, EP = ML.LO, ML.EP
enum, w = sys.argv[1], float(sys.argv[2])
pins = json.load(open(os.path.join(enum, "pins.json")))["pins"]
refused = {"keys": [], "notes": [], "moments": EP.recorded_refusals(), "delivered": EP.delivered_stories(pins),
           "verdicts": EP.recorded_verdicts(), "evidence": EP.recorded_evidence()}
idx = ED.refused_index(refused)
series = {x.get("story_id") for x in refused["delivered"] if x.get("acceptance") and x.get("story_id")}
lu = json.load(open(os.path.join(enum, f"lineups_w{w:g}.json")))
sets, cuts, rankpos = set(), {}, {}
for x in lu["lineups"]:
    sets.add((x["story"], x["ids"][0], frozenset(x["ids"][1:])))
    for c in x["clips"]:
        cuts.setdefault(c["id"], dict(c, story=x["story"], headline=x["headline"])); rankpos.setdefault(c["id"], len(rankpos))
index = ED.set_index(sets)
seen, why, blockers, per_story, kept = set(), collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter), []
for x in lu["lineups"]:
    key = (x["story"], x["ids"][0], frozenset(x["ids"][1:]))
    if key in seen: continue
    seen.add(key)
    st = "CROSS" if x.get("cross") else x["story"]
    if x["story"] in series or (x.get("cross") and series & set(x["cross"].get("stories") or ())):
        why["delivered story"] += 1; per_story[(st, x["headline"][:60])]["delivered story"] += 1; continue
    bad = []
    for i, c in enumerate(x["clips"]):
        pred = ED.words_sha(x["clips"][i-1].get("text")) if i else None
        if ED.is_refused(c, idx, "opener" if i == 0 else "clip", pred):
            e = idx.get(c["id"]) or {}
            hits = list(e.get("any") or []) + (list(e.get("opener") or []) if i == 0 else []) + (list((e.get("after") or {}).get(pred) or []) if pred else [])
            bad.append((c["id"], c["channel"], "opener" if i == 0 else "clip", hits[0].get("check") if hits else "?"))
    if bad:
        why["refused clip"] += 1; per_story[(st, x["headline"][:60])]["refused clip"] += 1
        for b in bad: blockers[b] += 1
        continue
    al = ED.alternates(sets, rankpos, x["story"], key[1], list(x["ids"][1:]), cuts, idx, index=index)
    if ED.assign_alternates([al["opener"], *[al[y] for y in x["ids"][1:]]]) is None:
        why["no alternate for a slot"] += 1; per_story[(st, x["headline"][:60])]["no alternate"] += 1
        kept.append((x["story"][:22], [i[:8] for i in x["ids"]], {k[:8]: len(v) for k, v in al.items()}))
        continue
    why["KEPT"] += 1; per_story[(st, x["headline"][:60])]["KEPT"] += 1
print(f"{w:g} h: {len(seen)} opener+set keys:", dict(why))
print("per story:")
for k, v in sorted(per_story.items(), key=lambda kv: -sum(kv[1].values())): print("  ", k, dict(v))
print("the cuts that block the most line-ups (cut, channel, role, check):")
for b, n in blockers.most_common(25): print("  ", n, b[0][:8], b[1], b[2], b[3])
print("no-alternate examples:", kept[:6])
