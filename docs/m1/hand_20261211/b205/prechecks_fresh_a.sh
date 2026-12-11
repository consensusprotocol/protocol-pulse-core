#!/bin/bash
# Step (1) of the execution owner's order of 11 Dec 2026 01:05 ET (paid, cents): the hook bar (hooks_first.py, the seal's
# own call and bar) on the fresh openers (the new Altcoin Daily video, published 10 Dec 18:49 ET), at the 72 h window,
# under the day's $5.00 cap, in the build stage's environment. Its recorded replies answer the seal's identical asks unpaid.
set -u
H=/home/ultron/pp_m1_out/inputs/hand_20261211
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
S=$(cat $H/snap_stamp.txt)
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the hook bar on the fresh openers (paid)"
$T/stage_env.sh hand_fresh_pre 5.00 env PP_WINDOW_H=72 python3 -B /home/ultron/pp_m1_out/inputs/hand_20261210/hooks_first.py \
  $H/fresh_specs_$S.json $H/hooks_fresh_a.json "$@" --all
echo "hooks rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') done"
