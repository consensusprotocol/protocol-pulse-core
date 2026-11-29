#!/bin/bash
# PROOF P1 in a namespace where /home/ultron is READ-ONLY except the P1 output folder and the user's model cache
# (~/.cache: Whisper / HF locks). The host network stays (YouTube downloads by path C's yt-dlp); GPU0 under its lease.
set -euo pipefail
H="$(cd "$(dirname "$0")" && pwd)/p1_render.py"
mkdir -p /home/ultron/pp_pathc_out/P1
exec unshare --user --map-root-user --mount bash -c '
  mount --rbind /home/ultron /home/ultron && mount -o remount,bind,ro /home/ultron || { echo "REFUSED: read-only mount failed"; exit 9; }
  for W in /home/ultron/pp_pathc_out /home/ultron/.cache; do mount --bind "$W" "$W" && mount -o remount,bind,rw "$W" || { echo "REFUSED: cannot make $W writable"; exit 9; }; done
  touch /home/ultron/protocol_pulse/.pathc_rw_probe 2>/dev/null && { echo "REFUSED: the main tree is writable"; exit 9; }
  touch /home/ultron/pp_pathc_out/P1/.rw && rm /home/ultron/pp_pathc_out/P1/.rw || { echo "REFUSED: P1 not writable"; exit 9; }
  exec python3 -B "$0"' "$H"
