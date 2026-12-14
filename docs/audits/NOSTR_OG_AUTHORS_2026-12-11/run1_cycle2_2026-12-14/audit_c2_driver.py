#!/usr/bin/env python3
"""Cycle 2 (cross-examination) of the 2026-12-11 heimdall-audit, run on the FINAL code.

heimdall-audit runs its cycle 2 only when its own cycle 1 raised findings. Run 2 (2026-12-14) raised none,
and run 1's cycle 2 never finished (the session ended). This driver reuses heimdall-audit's own code
(ask, SYS2, PANEL, key handling; exec'd from its source without its main call) to put run 1's cycle-1
findings to the panel against the final files, with the tool's own cycle-2 prompt.

usage (cwd = the worktree): python3 -B audit_c2_driver.py <run1_raw_c1_qwen27b.json> <question.txt> <out_dir> <panel>
"""
import asyncio
import json
import os
import sys

TOOL = "/home/ultron/heimdall_probe/pi/bin/heimdall-audit"
RAW1, QFILE, OUT, PANEL_ARG = sys.argv[1:5]
FILES = ["services/nostr_feed_worker.py", "services/nostr_nip05_resolver.py", "services/nostr_signal_service.py",
         "services/nostr_radar_bridge.py", "tests/test_nostr_og_feed.py"]

src = open(TOOL).read()
assert src.rstrip().endswith("asyncio.run(main())")
ns = {"__name__": "heimdall_audit_lib"}
exec(compile(src.rstrip()[: -len("asyncio.run(main())")], TOOL, "exec"), ns)

# run 1's cycle-1 findings, as the tool itself would list them (ref "<seat>:<id>")
raw = json.load(open(RAW1))
content = json.loads(raw["response"])["choices"][0]["message"]["content"]
parsed = ns["extract_json"](content)
allf = [{"ref": f"qwen27b:{f.get('id', 'F?')}", **{k: f.get(k) for k in ("severity", "file", "line", "issue", "evidence", "fix")}}
        for f in parsed["findings"]]

code = ""
for f in FILES:
    lines = open(f).read().splitlines(True)
    code += f"\n===== FILE: {f} =====\n" + "".join(f"{i + 1:4d}  {l}" for i, l in enumerate(lines))
question = ("CYCLE 2 (cross-examination). The findings below were raised in cycle 1 on 2026-12-11, on the code BEFORE "
            "the second pass; their line numbers refer to that earlier code. The CODE shown is the final code. For each "
            "finding, vote AGREE only if it is still a real defect in the code shown, and list under missed anything "
            "real that no cycle-1 finding names.\n\n" + open(QFILE).read())
user2 = f"AUDIT QUESTION: {question}\n\nCODE:\n{code}\n\nFINDINGS TO CROSS-EXAMINE:\n{json.dumps(allf, indent=1)}"
os.makedirs(OUT, exist_ok=True)
panel = [(n, ns["PANEL"][n]) for n in PANEL_ARG.split(",")]


async def run():
    import aiohttp
    async with aiohttp.ClientSession() as s:
        return await asyncio.gather(*[ns["ask"](s, n, m, [{"role": "system", "content": ns["SYS2"]},
                                                          {"role": "user", "content": user2}], OUT, "c2")
                                      for n, m in panel])

c2 = asyncio.run(run())
votes = {f["ref"]: {"agree": [], "disagree": []} for f in allf}
for r in c2:
    for v in ((r["parsed"] or {}).get("votes") or []):
        if v.get("ref") in votes:
            votes[v["ref"]]["agree" if str(v.get("vote", "")).upper().startswith("AGREE") else "disagree"].append(r["name"])
res = {"findings": allf, "votes": votes,
       "missed": [{"by": r["name"], **m} for r in c2 for m in ((r["parsed"] or {}).get("missed") or [])],
       "seats": [{k: r[k] for k in ("name", "model", "status", "latency_s", "cost")} | {"parse_ok": r["parsed"] is not None} for r in c2],
       "total_cost": sum((r["cost"] or 0) for r in c2)}
json.dump(res, open(os.path.join(OUT, "cycle2.json"), "w"), indent=1)
print(json.dumps({k: res[k] for k in ("votes", "missed", "seats", "total_cost")}, indent=1))
