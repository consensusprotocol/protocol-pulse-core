#!/bin/bash
# Build 204's pre-launch step, part B (paid): the hook bar on the three candidate openers (hooks_first.py,
# the seal's own call and bar), under the hand attempt's cap $2.10, in the build stage's environment.
set -u
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the hook bar on the three openers (paid)"
$T/stage_env.sh hand204_pre 2.10 python3 -B /home/ultron/pp_m1_out/inputs/hand_20261210/hooks_first.py \
  $T/specs_2016.json $T/hooks_204.json 2ad871589a4c8177ff26 0dfa1780026c18d0d71a be2cb4cb9aa9f6f28f78 --all
echo "hooks rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') done"
