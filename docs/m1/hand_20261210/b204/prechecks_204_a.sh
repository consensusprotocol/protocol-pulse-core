#!/bin/bash
# Build 204's pre-launch steps, part A (10 Dec 2026, after 21:10 ET, the new spend day D20261210):
#   1. the spend day's ledger-init (the launcher's own step 1, B1 (a): tests/package/lean/ceiling_seed.py --write) --
#      a paid call before it is refused (spend_ceiling.before_reserve); a dry run first;
#   2. ruling 87's probe (m1/tools/heimdall_probe.py; in-house, uncapped), in the build stage's environment;
#   then the new day's room, read only (part B, the paid hook bar, starts only after it is read).
# Refuses to start before 21:10:05 ET (the stopped D20261209 day).
set -u
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
NOW=$(date +%s)
START=$(TZ=America/New_York date -d "2026-12-10 21:10:05" +%s)
if [ "$NOW" -lt "$START" ]; then echo "REFUSED: before 21:10:05 ET"; exit 2; fi
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') 1. ledger-init (dry run, then --write)"
python3 -B tests/package/lean/ceiling_seed.py || { echo "REFUSED at the dry run"; exit 2; }
python3 -B tests/package/lean/ceiling_seed.py --write || { echo "REFUSED at the ledger-init"; exit 2; }
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') 2. ruling 87's probe"
$T/stage_env.sh hand204_pre 2.10 python3 -B m1/tools/heimdall_probe.py
echo "probe rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the room on the new day (read only)"
for CAP in 2.10 5.00; do PP_SPEND_CAP_USD=$CAP python3 -B -c "import sys; sys.path[:0]=['pipeline']; import spend_ceiling as SC; s=SC.status(SC.ledger_path()); print(f'cap \${s[\"cap\"]:.2f}: spent \${s[\"spent\"]:.4f}, held \${s[\"held\"]:.4f}, room \${s[\"room\"]:.4f}, stop {s[\"stop\"]}, carried in {s[\"carried_in\"]}, init by {(s[\"init\"] or {}).get(\"by\")}')"; done
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') part A done (free); the paid hook bar is part B"
