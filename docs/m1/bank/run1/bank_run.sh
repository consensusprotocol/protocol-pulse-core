#!/bin/bash
# THE BANK (the execution owner's order of 11 Dec 2026 03:00 ET, item 1): the lock service up (m1/launch.py start), the
# bank on CANDS in the build stage's environment (the day's $5.00 cap; the bank's own budget and the $1.20 kept), then
# the lock service down (m1/launch.py restore) whatever happens (the EXIT trap).
#   bank_run.sh CANDS.json RUN_NAME [BUDGET_USD=1.50]
set -u
CANDS="$1"; NAME="$2"; BUDGET="${3:-1.50}"
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') start (the lock service and the scorer)"
trap 'echo "=== $(TZ=America/New_York date "+%H:%M:%S ET") restore"; python3 -B m1/launch.py restore 2>&1 | tail -8' EXIT
PP_WINDOW_H=72 python3 -B m1/launch.py start --ceiling-usd 5.00 2>&1 | tail -6
if ! tmux has-session -t =pipeline_lean_lockcheck 2>/dev/null; then
  echo "the lock service did not come up: no bank"
  exit 2
fi
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the bank on $CANDS (budget \$$BUDGET, keeping \$1.20)"
$T/stage_env.sh "$NAME" 5.00 env PP_WINDOW_H=72 python3 -B m1/tools/bank.py "$CANDS" --budget-usd "$BUDGET" --keep-usd 1.20
echo "bank rc=$?"
