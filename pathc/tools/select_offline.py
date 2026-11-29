"""Offline format selection on a frozen table (tests/pathc/fixtures/formats_*.json): no network, no download.
Run with path C's own interpreter: .venv/bin/python -I pathc/tools/select_offline.py <fixture> <format spec>
Prints the selected format ids joined by '+', or NONE when the request selects nothing."""
import copy
import json
import sys

import yt_dlp


def main(fixture, spec):
    with open(fixture, encoding="utf-8") as f:
        info = json.load(f)
    info = {k: v for k, v in info.items() if k != "_frozen_from"}
    opts = {"quiet": True, "no_warnings": True, "simulate": True, "format": spec, "check_formats": False}
    with yt_dlp.YoutubeDL(opts) as ydl:
        try:
            out = ydl.process_ie_result(copy.deepcopy(info), download=False)
        except (yt_dlp.utils.DownloadError, yt_dlp.utils.ExtractorError):
            print("NONE")
            return
    reqs = out.get("requested_formats") or [out]
    print("+".join(f"{r['format_id']}:{r.get('protocol')}" for r in reqs))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
