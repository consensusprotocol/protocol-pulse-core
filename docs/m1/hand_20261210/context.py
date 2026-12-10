#!/usr/bin/env python3
"""Each named cut's sentence before and the two after it in its source (free), at pool_72.json's clock."""
import json, os, sys
from datetime import datetime
REPO = "/home/ultron/worktrees/pp-m1"
sys.path.insert(0, REPO); os.chdir(REPO)
os.environ["PP_WINDOW_H"] = "72"
from m1 import lineups as L  # noqa
import eligibility as E, ledger_build as LB, package_pin as PPN, proof_saved_runs as PS  # noqa
j = json.load(open("/home/ultron/pp_m1_out/inputs/hand_20261210/pool_72.json"))
now = datetime.fromisoformat(j["clock"])
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, rep = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=72, expiry_h=72)
wp, wpr = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp,
                                      ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"),
                                      word_pass_refused=wpr.get("refused") or [])
by = {m["moment_id"]: m for m in moments}
cuts = {c["id"]: c for c in j["cuts"]}
for pref in sys.argv[1:]:
    c = next(x for k, x in cuts.items() if k.startswith(pref))
    sp = c.get("spec") or {}
    m = by[sp.get("moment_id") or c["id"]]
    src = sources.get(m.get("source_key") or m["video_id"])
    k0, k1 = sp.get("k") or m["sentences"]
    sents = getattr(src, "sentences", None) or []
    def txt(i):
        try:
            return E.Span(src, i, i).text if 0 <= i < len(sents) else None
        except Exception as e:
            return f"({type(e).__name__})"
    print(f"== {pref} {c['channel']} k={k0}-{k1}: {c['text'][:120]}")
    print(f"   BEFORE [{k0-1}]: {txt(k0-1)}")
    print(f"   AFTER  [{k1+1}]: {txt(k1+1)}")
    print(f"   AFTER  [{k1+2}]: {txt(k1+2)}")
