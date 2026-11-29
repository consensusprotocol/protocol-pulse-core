#!/bin/bash
# STEP 2: run pathc/tools/replay_1113.py in a namespace with NO network and /home/ultron READ-ONLY (only SCRATCH,
# under /tmp, is writable). Usage: replay_1113.sh SCRATCH RUN_NO
set -euo pipefail
S="$1"; N="${2:-1}"; H="$(cd "$(dirname "$0")" && pwd)/replay_1113.py"
exec unshare --user --map-root-user --mount --net bash -c '
  mount --rbind /home/ultron /home/ultron && mount -o remount,bind,ro /home/ultron || { echo "REFUSED: read-only mount failed"; exit 9; }
  touch /home/ultron/.pathc_rw_probe 2>/dev/null && { echo "REFUSED: /home/ultron is writable"; exit 9; }
  exec python3 -B "$0" "$1" "$2"' "$H" "$S" "$N"
