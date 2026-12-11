#!/usr/bin/env python3
"""FREE, read-only: does the pool hold material newer than the 20:16 ET read of 10 Dec (pool_72_2016.json)? The ledger
rows and moments at the 72 h window (ledger_build, as pool_now.py reads them), compared with that read's moments; the
story builder's latest file. Prints one line; exit 0 when NEW material is there, 3 when the pool is as stale as then.
  python3 -B fresh_probe.py [BASE_POOL.json]"""
import json
import os
import sys
from datetime import datetime, timezone

REPO = "/home/ultron/worktrees/pp-m1"
BASE = sys.argv[1] if len(sys.argv) > 1 else "/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72_2016.json"
sys.path.insert(0, REPO)
os.chdir(REPO)
os.environ.setdefault("PP_WINDOW_H", "72")
from m1 import lineups as L  # noqa: E402,F401  (puts the pipeline on the path)
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402
import package_pin as PPN  # noqa: E402
import proof_saved_runs as PS  # noqa: E402

now = datetime.now(timezone.utc)
w = PPN.window_h()
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, _ = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=w,
                  expiry_h=w if w != PPN.WINDOW_H else None)
wp, wpr = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                      ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                      word_pass_refused=wpr.get("refused") or [])
base = json.load(open(BASE))
old = {(c.get("spec") or {}).get("moment_id") or c["id"] for c in base["cuts"]}
old_new = max((c.get("published_at") or "" for c in base["cuts"]), default="")
new = [m for m in moments if m["moment_id"] not in old]
newer = [m for m in moments if (m.get("published_at") or "") > old_new]
pubs = sorted((m.get("published_at") or "" for m in moments))
try:
    st = json.load(open("/home/ultron/pulse_intel/stories/latest.json"))
    sc = st.get("counts") or {}
    story = f"story builder {st.get('generated_at')}: {sc.get('claims_in_window')} claims, {sc.get('stories_written')} stories"
except (OSError, ValueError):
    story = "story builder: unreadable"
fresh = bool(new) and bool(newer)
print(f"{now.astimezone().strftime('%d %b %H:%M %Z')} window {w:g} h: {len(rows)} rows, {len(moments)} moments "
      f"(the base read {base['moments']}); moments not in the base: {len(new)}; published after the base's newest "
      f"({old_new[:16]}Z): {len(newer)}; newest now {pubs[-1][:16] if pubs else '-'}Z; {story}; "
      f"{'FRESH MATERIAL' if fresh else 'STALE'}", flush=True)
for m in sorted(newer, key=lambda m: m.get("published_at") or "")[-8:]:
    print(f"   {m['moment_id'][:8]} {m.get('channel_name')} {m.get('published_at', '')[:16]}Z {m['duration_s']} s: "
          f"{(m.get('text') or '')[:110]}", flush=True)
sys.exit(0 if fresh else 3)
