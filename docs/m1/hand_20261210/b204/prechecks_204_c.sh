#!/bin/bash
# Build 204's pre-launch step, part C (paid): the blind clips-alone verdict (package.medley, the seal's own call) on the
# main ordering and on the reserve's, each asked on its own (the tool stops at the first candidate that passes), under the
# hand attempt's cap $2.10, in the build stage's environment. Its recorded reply answers the seal's identical ask unpaid.
#   prechecks_204_c.sh MAIN_IDS RESERVE_IDS      (comma-separated full cut ids, the opener first)
set -u
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
MAIN=${1:-2ad871589a4c8177ff26,365a954321672117a850,9c1de87d29fd4c87ca0c}
RES=${2:-2ad871589a4c8177ff26,9c1de87d29fd4c87ca0c,2ffac6dd1f9de1dd381f}
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the blind clips-alone verdict, MAIN $MAIN (paid)"
$T/stage_env.sh hand204_pre 2.10 python3 -B m1/tools/clips_alone_first.py $T/specs_2016.json $T/blind_204_main.json "MAIN:$MAIN"
echo "main rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the blind clips-alone verdict, RESERVE $RES (paid)"
$T/stage_env.sh hand204_pre 2.10 python3 -B m1/tools/clips_alone_first.py $T/specs_2016.json $T/blind_204_reserve.json "RESERVE:$RES"
echo "reserve rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') done"
