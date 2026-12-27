#!/usr/bin/env python3
"""
evidence_manifest.py — SHA-256 manifest of capture artefacts (pilot of EVIDENCE_RETENTION.md §2.3).
For every PNG listed in the metrics.json files under the given screenshot folders, records path, bytes, pixel size,
SHA-256 and the capture metadata of its run, plus the tool's git commit. Usage:
  python3 evidence_manifest.py --out ../evidence/D/MANIFEST.json ../screenshots/D ../screenshots/states/D_*
"""
import argparse
import datetime as dt
import hashlib
import json
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    from PIL import Image
    sha = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%h", "--", "tools/capture.py"], capture_output=True, text=True).stdout.strip()
    entries = []
    for d in a.dirs:
        d = Path(d).resolve()
        m = json.loads((d / "metrics.json").read_text())
        for key, r in m["runs"].items():
            for kind in ("viewport", "full"):
                p = d / r["screens"][kind]["path"]
                data = p.read_bytes()
                with Image.open(p) as im:
                    size = list(im.size)
                entries.append({"path": str(p.relative_to(ROOT)), "bytes": len(data), "pixels": size,
                                "sha256": hashlib.sha256(data).hexdigest(), "kind": kind, "run": key,
                                "url": r["url"], "viewport": r["viewport"], "dpr": r["dpr"], "throttle": r["throttle"],
                                "captured_at_et": r["captured_at_et"], "metrics": str((d / "metrics.json").relative_to(ROOT))})
    out = {"schema": "pp-evidence-manifest/1", "generated_at_et": dt.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %H:%M:%S %Z"),
           "tool": f"tools/capture.py@{sha}", "entries": entries}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(f"manifest: {len(entries)} files, {sum(e['bytes'] for e in entries)/1e6:.1f} MB -> {a.out}")


if __name__ == "__main__":
    main()
