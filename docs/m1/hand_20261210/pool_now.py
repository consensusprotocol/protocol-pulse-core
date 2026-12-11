#!/usr/bin/env python3
"""The live pool at one clock, FREE (the hand route of 10 Dec 2026, the owner's order of 07:43 ET): every moment and
whole-sentence part of the window's pool (stories or not), its free rules in both roles (m1/lineups.free_why, at the
render's clock MARGIN later), its out edge's free part, the stories that hold it, and every recorded verdict on the
exact cut (m1/tools/fair_replay.evidence over every seal_* and screen_* folder).
  python3 -B pool_now.py OUT.json [WINDOW_H=72] [MARGIN_H=3]"""
import json
import os
import sys
from datetime import datetime, timezone

REPO = "/home/ultron/worktrees/pp-m1"
OUT = sys.argv[1]
W = sys.argv[2] if len(sys.argv) > 2 else "72"
MARGIN = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
sys.path.insert(0, REPO)
os.chdir(REPO)
os.environ["PP_WINDOW_H"] = W
from m1 import lineups as L  # noqa: E402
from m1 import episode as EP  # noqa: E402
from m1 import seal_manifest as SM  # noqa: E402
from m1.tools import fair_replay as FR  # noqa: E402
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402
import moments as M  # noqa: E402
import package as PK  # noqa: E402
import package_pin as PPN  # noqa: E402
import proof_ledger as PLD  # noqa: E402
import proof_saved_runs as PS  # noqa: E402
import lean_ops as LO  # noqa: E402

now = datetime.now(timezone.utc)
w = PPN.window_h()
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, rep = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=w,
                    expiry_h=w if w != PPN.WINDOW_H else None)
wp, wp_rep = LB.word_pass_index(LB.WORD_PASS)
moments, sources, b_rep = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                      ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                      word_pass_refused=wp_rep.get("refused") or [])
pins = EP.delivered_pins(LO.DELIVERED, REPO)
delivered, _, _ = PLD.delivered_pins(pins)
optout = M.optout_ids()
by = {m["moment_id"]: m for m in moments}
holds = {}
st_mapped, _, _ = L.load_stories(now, float(w), None, by, (b_rep or {}).get("duplicates_of"))   # the stories name the
for st in st_mapped:                                       # LEDGER's ids: mapped to this pool's own (11 Dec 08:40 ET; the
    for mid in st.get("moment_ids") or []:                 # raw comparison matched nothing)
        holds.setdefault(mid, []).append({"story": st.get("story_id"), "headline": st.get("headline")})
ev = FR.evidence(EP.SEAL_ROOT)
out = []
for m in moments:
    for spec, x in L.parts(m, by, sources, ctx):
        rec = L.cut_of(x, spec, now)
        rec.update(spec=spec, channel_id=x.get("channel_id"), published_at=x.get("published_at"),
                   hook_why=L.free_why(x, "hook", ctx, delivered, sources, optout, margin_h=MARGIN),
                   clip_why=L.free_why(x, "clip", ctx, delivered, sources, optout, margin_h=MARGIN),
                   time_sensitive=bool(PK.time_sensitive(x)), edge=SM.edge_free(x, sources),
                   stories=holds.get(m["moment_id"]) or [], evidence=ev.get(FR.base(x["moment_id"])) or {},
                   rank=x.get("rank_score"), eligibility=x.get("eligibility"))
        out.append(rec)
with open(OUT, "w") as f:
    json.dump({"clock": now.isoformat(), "window_h": w, "margin_h": MARGIN, "rows": len(rows),
               "moments": len(moments), "delivered_pins": pins, "cuts": out}, f, indent=1, ensure_ascii=False,
              default=str)
ok = [c for c in out if not c["clip_why"]]
print(f"clock {now.isoformat(timespec='seconds')} window {w:g} h margin {MARGIN:g} h: {len(rows)} rows, "
      f"{len(moments)} moments, {len(out)} cuts; {len(ok)} can play, "
      f"{sum(1 for c in out if not c['hook_why'])} can open; with any recorded verdict: "
      f"{sum(1 for c in out if c['evidence'])}")
