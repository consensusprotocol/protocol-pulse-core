#!/bin/bash
# Isolated preview of this worktree on 127.0.0.1. Production is only read, never written:
# a copy of the database, a copy of small data files, larger data folders and images mounted read-only.
# No environment file, no provider keys, schedulers stubbed, outbound allowlist (preview/preview_site.py).
#
# Usage: tests/release/preview.sh PORT [NAME=VALUE ...]     e.g. preview.sh 5079 PP_FEATURE_DESIGN_F=1
#   env: PP_BOX_DIR  scratch folder (required)    PP_DB  database copy to start from (required)
#        PP_PREVIEW_OFFLINE=1  no outbound connections at all
# Runs in the foreground; use tmux (session name pipeline_...) to keep it up.
set -euo pipefail; umask 077
HERE=$(cd "$(dirname "$0")" && pwd); WT=$(cd "$HERE/../.." && pwd); PORT=$1; shift
PROD=/home/ultron/protocol_pulse; target=/home/ultron/pp_phase0_20261217/stage; pkgs=/home/ultron/.local/lib/python3.10/site-packages
BOX=$(mktemp -d "$PP_BOX_DIR/preview_$PORT.XXXXXX"); python3 -B "$HERE/make_box.py" "$BOX"
cp --reflink=auto "$PP_DB" "$BOX/instance/protocol_pulse.db"
mkdir -p "$BOX/static/images" "$BOX/data/cache"
for f in "$PROD"/data/*; do b=$(basename "$f"); [ -e "$BOX/data/$b" ] && continue
  if [ -d "$f" ] || [ "$(stat -c %s "$f")" -gt 8000000 ]; then ln -s "/prod_data/$b" "$BOX/data/$b"; else cp "$f" "$BOX/data/$b"; fi; done
mkdir -p "$BOX/pv"; cp "$HERE/preview/preview_site.py" "$HERE/rc9/pp_sandbox.py" "$BOX/pv/"
echo "box: $BOX"
exec env -i HOME="$target/home" LANG=C.UTF-8 PATH=/usr/bin:/bin /usr/bin/bwrap --unshare-all --share-net --die-with-parent \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind "$pkgs" "$pkgs" \
  --ro-bind /etc/localtime /etc/localtime --ro-bind /etc/ssl/certs /etc/ssl/certs --ro-bind /etc/resolv.conf /etc/resolv.conf \
  --ro-bind /etc/hosts /etc/hosts --ro-bind /etc/nsswitch.conf /etc/nsswitch.conf --tmpfs /tmp --dev /dev --proc /proc \
  --bind "$BOX" "$target" --bind "$BOX" "$PROD" --ro-bind "$BOX/pv" /opt/pv --ro-bind "$PROD/data" /prod_data \
  --ro-bind "$WT/templates" "$PROD/templates" --ro-bind "$WT/static" "$PROD/static" --ro-bind "$PROD/static/images" "$PROD/static/images" --ro-bind "$WT/static/images/books" "$PROD/static/images/books" \
  --chdir "$PROD/core" -- /usr/bin/env -i PATH=/usr/bin:/bin HOME="$target/home" LANG=C.UTF-8 PYTHONUSERBASE=/home/ultron/.local \
  PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PROD/core" DATABASE_URL="sqlite:///$PROD/instance/protocol_pulse.db" \
  SESSION_SECRET=preview-only-secret-not-production-000000000000000000000000 PP_SENTINEL_ENABLED=0 PP_STARTUP_BATCH_CLASSIFY=0 \
  PP_PAID_PUBLIC_ENABLED=0 TURNSTILE_SITE_KEY=1x00000000000000000000AA PP_PREVIEW_PORT="$PORT" \
  PP_PREVIEW_NETLOG="$PROD/logs/net.jsonl" PP_PREVIEW_OFFLINE="${PP_PREVIEW_OFFLINE:-0}" "$@" \
  python3 /opt/pv/preview_site.py
