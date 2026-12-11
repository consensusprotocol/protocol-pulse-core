#!/bin/bash
# THE LINE-UP'S LOCK, THEN THE BANK (the execution owner's order of 11 Dec 2026 03:00 ET, items 2 and 1): the lock
# service up (m1/launch.py start); the main line-up's lock answers asked in its play order (lineup_lock.py); the bank
# on CANDS; the lock service down after (restore, the EXIT trap) whatever happens.
#   bank_run3.sh LINEUP CANDS.json RUN_NAME BUDGET_USD
set -u
LINEUP="$1"; CANDS="$2"; NAME="$3"; BUDGET="$4"
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
H=/home/ultron/pp_m1_out/inputs/hand_20261211
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') start (the lock service and the scorer)"
trap 'echo "=== $(TZ=America/New_York date "+%H:%M:%S ET") restore"; python3 -B m1/launch.py restore 2>&1 | tail -8' EXIT
PP_WINDOW_H=72 python3 -B m1/launch.py start --ceiling-usd 5.00 2>&1 | tail -6
if ! tmux has-session -t =pipeline_lean_lockcheck 2>/dev/null; then
  echo "the lock service did not come up: nothing asked"
  exit 2
fi
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the line-up's lock: $LINEUP"
$T/stage_env.sh "${NAME}_lock" 5.00 env PP_WINDOW_H=72 python3 -B $H/lineup_lock.py "$LINEUP"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') LINEUP LOCK DONE; the bank on $CANDS (budget \$$BUDGET, keeping \$1.20)"
$T/stage_env.sh "$NAME" 5.00 env PP_WINDOW_H=72 python3 -B m1/tools/bank.py "$CANDS" --budget-usd "$BUDGET" --keep-usd 1.20
echo "bank rc=$?"
