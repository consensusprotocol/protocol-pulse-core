#!/usr/bin/env python3
"""Inputs for the paid pair checks, FROM THE BANK ONLY (the execution owner's order of 11 Dec 2026 03:00 ET, item 2):
SPECS.json {8-character cut id: the banked spec} for m1/tools/clips_alone_first.py, and the --heard arguments (the
words as the lock adopted them, where they differ from the spec's text: the seal's own prompt, so its identical ask is
served from the router's record unpaid). A cut that is not banked is refused, never written.
  python3 bank_specs.py SPECS.json ID [ID ...] [--bank BANK.json]"""
import json
import shlex
import sys

args = sys.argv[1:]
bank_path = "/home/ultron/worktrees/pp-m1/docs/m1/bank/BANK.json"
if "--bank" in args:
    i = args.index("--bank")
    bank_path = args[i + 1]
    del args[i:i + 2]
out, ids = args[0], args[1:]
banked = json.load(open(bank_path))["banked"]
specs, heard = {}, []
for x in ids:
    hits = [k for k in banked if k.startswith(x)]
    if len(hits) != 1:
        sys.exit(f"REFUSED: {x} names {len(hits)} banked cuts (one is needed; never an unbanked clip)")
    v = banked[hits[0]]
    specs[x] = v["spec"]
    if v.get("words") and v["words"] != v["spec"].get("text"):
        heard += ["--heard", f"{x}={v['words']}"]
json.dump(specs, open(out, "w"), indent=1, ensure_ascii=False)
print(f"{len(specs)} banked specs -> {out}", file=sys.stderr)
print(" ".join(shlex.quote(h) for h in heard))
