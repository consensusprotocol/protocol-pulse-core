#!/bin/bash
# Builds path C's private environment: /home/ultron/worktrees/pp-pathc/.venv (gitignored). The downloader is pinned;
# path C runs it by explicit path (pathc/fetch.py YTDLP). The shared /usr/bin/yt-dlp is never touched.
set -euo pipefail
cd "$(dirname "$0")/../.."
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip -q install "yt-dlp[default]==2026.10.21"
.venv/bin/yt-dlp --version
