#!/usr/bin/env python3
"""The stories of the last W hours mapped to the pool's moment ids exactly as m1/lineups.py maps them
(package.in_pool_ids on the pool's own moments, their mined.ledger_moment_id), at the clock of pool_72.json (free).
-> {moment_id: [{story, headline}]} and each moment's ledger id."""
import json, os, sys
from datetime import datetime
REPO = "/home/ultron/worktrees/pp-m1"
POOL, OUT, W = sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 72.0
sys.path.insert(0, REPO); os.chdir(REPO)
os.environ["PP_WINDOW_H"] = f"{W:g}"
from m1 import lineups as L  # noqa
import eligibility as E, ledger_build as LB, package as PK, package_pin as PPN, proof_saved_runs as PS  # noqa
j = json.load(open(POOL))
now = datetime.fromisoformat(j["clock"])
w = PPN.window_h()
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, rep = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=w,
                    expiry_h=w if w != PPN.WINDOW_H else None)
wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                      ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                      word_pass_refused=wp_rep.get("refused") or [])
by = {m["moment_id"]: m for m in moments}
pairs = L.stories_in_window(now, W)
stories = PK.in_pool_ids([x for x, _ in pairs], by)
holds = {}
for x in stories:
    for mid in x.get("moment_ids") or []:
        holds.setdefault(mid, []).append({"story": x.get("story_id"), "headline": x.get("headline")})
led = {m["moment_id"]: (m.get("mined") or {}).get("ledger_moment_id") for m in moments}
json.dump({"holds": holds, "ledger_id": led, "moments": len(moments)}, open(OUT, "w"), indent=1)
print(len(moments), "moments;", len(pairs), "stories read;", len(holds), "pool moments held by a story")
