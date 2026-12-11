#!/usr/bin/env python3
"""THE RENDER'S LOCK ON A LINE-UP OF BANKED CLIPS, in its play order (the opener the hook's role, the rest the clips'),
asked of the RUNNING lock service in its own request folder (m1/tools/bank.service_requests) through the seal's own
check (seal_manifest.lock_for -> lock_precheck.check: an answer on file is used, else the line-up is sent and awaited).
Its answers are filed where the seal and m1/tools/step_a_after.py read them. Run in the build stage's environment with
the service up (m1/launch.py start). Cuts from BANK.json's banked specs, by prefix.
  python3 -B lineup_lock.py OPENER,SUPPORT,SUPPORT [...]"""
import json
import os
import sys
from datetime import datetime, timezone

REPO = "/home/ultron/worktrees/pp-m1"
sys.path[:0] = [REPO, os.path.join(REPO, "pipeline"), os.path.join(REPO, "tests", "package"),
                os.path.join(REPO, "tests", "package", "lean")]
os.chdir(REPO)
from m1 import seal_manifest as SM  # noqa: E402
from m1.tools import bank as B  # noqa: E402
import eligibility as E  # noqa: E402
import ledger_build as LB  # noqa: E402
import package_pin as PPN  # noqa: E402
import proof_saved_runs as PS  # noqa: E402

banked = json.load(open(os.path.join(REPO, "docs", "m1", "bank", "BANK.json")))["banked"]
d, why = B.service_requests()
if d is None:
    sys.exit(f"REFUSED: {why}")
now = datetime.now(timezone.utc)
w = PPN.window_h()
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, _ = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=w,
                  expiry_h=w if w != PPN.WINDOW_H else None)
wp, wpr = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                      ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                      word_pass_refused=wpr.get("refused") or [])
by = {m["moment_id"]: m for m in moments}
check = SM.lock_for("on", "/lineup_" + now.strftime("%Y%m%dT%H%M%SZ"), print, None, d, None)
for lu in sys.argv[1:]:
    ids = lu.split(",")
    keys = [next(k for k in banked if k.startswith(x)) for x in ids]
    ms = [SM.resolve(banked[k]["spec"], by, sources, ctx) for k in keys]
    if not all(isinstance(m, dict) for m in ms):
        print(f"{lu}: NOT RESOLVED: {[m for m in ms if not isinstance(m, dict)]}", flush=True)
        continue
    r = check(ms)
    print(f"=== the line-up's lock {lu}: ok={r['ok']} request {r['request_id']}; error {r['error']}", flush=True)
    for x, s in zip(ids, r["segments"]):
        print(f"    {x} ({s['role']}): {s['verdict']} ({s.get('outcome')}): {str(s.get('why'))[:200]}", flush=True)
