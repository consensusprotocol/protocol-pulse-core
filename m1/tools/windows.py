"""Every manifest clip (picks and alternates, and any extra moment ids given) resolved by the driver's own resolver ->
JSON [{label, moment_id, video_id, channel, start, end, published_at}]. Free: no model, no network."""
import json, os, sys
sys.path[:0] = ["", "pipeline", "tests/select_by_id", "tests/moments", "tests/package", "tests/package/lean"]
from datetime import datetime, timezone
import eligibility as E, ledger_build as LB, proof_saved_runs as PS
from m1 import seal_manifest as SM
man_path, out_path, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
now = datetime.now(timezone.utc)
ctx = E.Context(now, PS.REG, ledger=PS.ledger_entries())
rows, _ = LB.rows(datetime.fromisoformat("2026-11-13T03:01:09+00:00"), now, horizon_h=48, expiry_h=48)
wp, wpr = LB.word_pass_index(LB.WORD_PASS)
moments, sources, _ = LB.build_inputs(rows, ctx, log=lambda *_: None, word_pass=wp, ledger_store=os.path.join(LB.INGEST_ROOT, "data", "editorial"), word_pass_refused=wpr.get("refused") or [])
by = {m["moment_id"]: m for m in moments}
man = SM.read_manifest(man_path)
specs = [(f"{'hook' if i == 0 else 'clip_%02d' % i}{'' if j == 0 else ' alt%d' % j}", sp)
         for i, s in enumerate(man["slots"]) for j, sp in enumerate([s["pick"]] + s["alternates"])]
specs += [(f"extra {x}", {"moment_id": x}) for x in extra]
out = []
for lab, sp in specs:
    m = SM.resolve(sp, by, sources, ctx) if "text" in sp else by.get(sp["moment_id"])
    if not isinstance(m, dict):
        print("UNRESOLVED", lab, m); continue
    out.append({"label": lab, "moment_id": m["moment_id"], "video_id": m["video_id"], "channel": m.get("channel") or m.get("channel_name"),
                "start": float(m["start"]), "end": float(m["end"]), "published_at": m["published_at"], "text": m["text"]})
    print(f"{lab:12s} {m['moment_id'][:8]} {m['video_id']} {float(m['start']):9.3f}-{float(m['end']):9.3f}")
json.dump(out, open(out_path, "w"), indent=1)
