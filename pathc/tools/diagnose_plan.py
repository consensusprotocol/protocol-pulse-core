"""DIAGNOSTIC ONLY (never an outcome): what each clip a director's reply named would have met, had the plan been
valid. Each reference is resolved (pathc/plan.py), put through the deterministic clip rules (pathc/checks.py) and
asked of the recorded verifier (pathc/verify.py Recorded): an answer exists only for a span the build recorded.
  python3 -B pathc/tools/diagnose_plan.py <inputs.json> <director reply cache .json> <caches dir> <out.json>"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pathc import netguard  # noqa: E402

netguard.install()
from pathc import checks as CK  # noqa: E402
from pathc import plan as PL  # noqa: E402
from pathc import pool as POOL  # noqa: E402
from pathc import verify as V  # noqa: E402
import eligibility as E  # noqa: E402


def main(inputs, reply_file, caches, out):
    p = POOL.load_pool(inputs)
    ctx = E.Context(p["now"], POOL.registry())
    srcs, _ = POOL.window_sources(p["moments"], ctx)
    meta = {k: {"video_id": s.video_id, "channel_id": next((m["channel_id"] for m in p["moments"]
                                                             if m["source_key"] == k), None),
                "channel": s.channel_name, "published_at": s.published_at} for k, s in srcs.items()}
    with open(reply_file) as f:
        reply = json.loads(json.load(f)["reply"])
    ver = V.Recorded(p["moments"], os.path.join(os.path.dirname(inputs), "step_a.json"),
                     os.path.join(caches, "STEP_A_CACHE.json"), os.path.join(caches, "OUT_EDGE_CACHE.json"),
                     os.path.join(caches, "HOOK_CACHE.json"), "/home/ultron/protocol_pulse/data/lock_precheck/results",
                     srcs)
    rows = []
    for s in reply.get("slots") or []:
        for j, ref in enumerate([s.get("clip")] + list(s.get("alternates") or [])):
            row = {"slot": s.get("slot"), "candidate": j, "ref": ref}
            try:
                c = PL.resolve(ref, srcs, meta)
            except PL.Refused as e:
                row.update(resolved=False, why=f"{e.code}: {e.why}")
                rows.append(row)
                continue
            row.update(resolved=True, channel=c["channel"], seconds=c["duration"], text=c["text"], snapped=c["snapped"],
                       rules=[f"{f['check']}: {f['why']}" for f in CK.clip_rules(s.get("slot"), c, p["now"],
                                                                               p["delivered"])])
            v = ver.clip(s.get("slot"), c)
            row.update(verification=v["status"], recorded_moment=v.get("moment_id"),
                       checks={k: f"{x['status']}: {x['why']}"[:200] for k, x in v["checks"].items()})
            rows.append(row)
    with open(out, "w") as f:
        json.dump({"DIAGNOSTIC": "not an outcome", "reply": reply_file, "rows": rows}, f, indent=1)
    for r in rows:
        print(f"{r['slot']}#{r['candidate']}: " + (f"{r['channel']} {r['seconds']} s, rules {r['rules'] or 'none'}, "
                                                   f"verification {r['verification']} (moment {r['recorded_moment']})"
                                                   if r["resolved"] else f"NOT RESOLVED: {r['why']}"))


if __name__ == "__main__":
    main(*sys.argv[1:5])
