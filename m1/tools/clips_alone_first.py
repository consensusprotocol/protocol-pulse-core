"""The execution owner's spend order (2 Dec 2026): the blind clips-alone verdict FIRST (package.medley, the driver's own
call, the build's own router and the day's one ledger), on candidate line-ups in order, stopping at the first that
passes: through-line stated, every clip at or over the floor, at most one join not followable. Run it in the BUILD
stage's environment (m1/launch.py: lean_ops.env_builder + PP_SPEND_CAP_USD + the downloader shim; RUNBOOK.md).
  python3 -B m1/tools/clips_alone_first.py SPECS.json OUT.json NAME:id,id,id [NAME:id,...] [--heard ID=TEXT]
SPECS.json: {cut id: manifest spec}. --heard: a clip's text as the lock adopted it (package.heard), so the prompt is the
run's own (its recorded reply then answers the run unpaid)."""
import json, os, sys, time
SPECS, OUT = sys.argv[1], sys.argv[2]
ARGS = sys.argv[3:]
sys.path[:0] = ["", "pipeline", "tests/select_by_id", "tests/moments", "tests/package", "tests/package/lean"]
from datetime import datetime, timezone
import eligibility as E, ledger_build as LB, proof_saved_runs as PS, package as PK, spend_ceiling as SC
from m1 import seal_manifest as SM
import proof_ledger as PLD
now = datetime.now(timezone.utc)
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
import package_pin as PPN
W = PPN.window_h()                       # the run's own window (PP_WINDOW_H), as the seal reads the pool (was a fixed
#   48 h: a clip of a 72 h hand line-up older than 48 h did not resolve, 11 Dec 2026)
rows, _ = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=W,
                  expiry_h=W if W != PPN.WINDOW_H else None)
wp, wpr = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp, ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"), word_pass_refused=wpr.get("refused") or [])
by = {m["moment_id"]: m for m in moments}
specs = json.load(open(SPECS))
seg = {k: SM.resolve(v, by, sources, ctx) for k, v in specs.items()}
HEARD = {}
CANDS, i = [], 0
while i < len(ARGS):
    if ARGS[i] == "--heard":
        k, v = ARGS[i + 1].split("=", 1)
        HEARD[k] = v
        i += 2
        continue
    name, ids = ARGS[i].split(":", 1)
    CANDS.append((name, ids.split(",")))
    i += 1
for k, v in HEARD.items():
    seg[k] = dict(seg[k], text=v)
router = PLD.build_router("heimdall_first", None, None)
router.deadline_at = time.time() + 900
L = SC.ledger_path()
d0 = SC.read(L)
print(f"ledger {L}: spent ${SC.spent(d0):.6f}, cap ${SC.cap_usd():.2f}", flush=True)
out = []
for name, ids in CANDS:
    segs = [seg[i] for i in ids]
    bad = [f"{i}: {s_}" for i, s_ in zip(ids, segs) if not isinstance(s_, dict)]
    if bad:                                  # a cut that does not resolve at the window: said, never asked
        print(f"=== candidate {name}: NOT ASKED: {bad}", flush=True)
        out.append({"candidate": name, "ids": ids, "passes": False, "error": bad})
        continue
    ok, med = PK.medley(router, segs, ctx, {"anthropic"}, writer_family={"claude"})
    v = {k: med.get(k) for k in ("through_line", "clips", "joins", "flagged", "backend", "measured", "bar", "floors",
                                 "cached", "replayed", "error")}
    floor = (med.get("floors") or {}).get("clip", 3)
    labs = PK.labels(len(segs))
    clip_r = {lb: (med.get("clips") or {}).get(lb) for lb in labs[1:]}
    passes = bool(med.get("measured")) and PK._line_ok(med.get("through_line") or "") and \
        all(isinstance(x, int) and x >= floor for x in clip_r.values()) and len(med.get("flagged") or []) <= PK.LY_MAX_BRIDGES
    secs = sum(m["duration_s"] for m in segs)
    out.append({"candidate": name, "ids": [m["moment_id"] for m in segs], "seconds": round(secs, 2), "passes": passes, "verdict": v})
    print(f"=== candidate {name} {[(sources[m['source_key']].channel_name, m['moment_id'][:8]) for m in segs]} ({secs:.2f} s): "
          f"PASSES={passes}\n{json.dumps(v, indent=1)}", flush=True)
    if passes:
        break
d1 = SC.read(L)
print(f"ledger after: spent ${SC.spent(d1):.6f} (these verdicts ${SC.spent(d1) - SC.spent(d0):.6f}), held ${SC.held(d1):.6f}", flush=True)
json.dump(out, open(OUT, "w"), indent=1)
