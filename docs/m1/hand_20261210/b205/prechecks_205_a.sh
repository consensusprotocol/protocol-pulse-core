#!/bin/bash
# Build 205's pre-launch step, part A (paid; 10 Dec 2026 after 23:24 ET, spend day D20261210): the day's room read first
# (read only), then the hook bar (hooks_first.py: the seal's own call and bar) on the three candidate openers, under the
# third hand attempt's cap $2.55 (the day's $5.00 less G's $2.45 kept for one more autonomous episode), in the build
# stage's environment at the hand launch's window, 72 h (stage_env.sh fixes 48 h; the first run, at 48 h, resolved none
# of the three and paid nothing: prechecks_205_a.first_48h.log). Its recorded replies answer the seal's identical asks unpaid.
set -u
T=/home/ultron/pp_m1_out/inputs/hand_20261210/tonight
cd /home/ultron/worktrees/pp-m1 || exit 2
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the room (read only)"
for CAP in 2.55 5.00; do PP_SPEND_CAP_USD=$CAP python3 -B -c "import sys; sys.path[:0]=['pipeline']; import spend_ceiling as SC; s=SC.status(SC.ledger_path()); print(f'cap \${s[\"cap\"]:.2f}: spent \${s[\"spent\"]:.4f}, held \${s[\"held\"]:.4f}, room \${s[\"room\"]:.4f}, stop {s[\"stop\"]}')"; done
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') the hook bar on the three openers (paid)"
$T/stage_env.sh hand205_pre 2.55 env PP_WINDOW_H=72 python3 -B /home/ultron/pp_m1_out/inputs/hand_20261210/hooks_first.py \
  $T/b205/specs_2324.json $T/b205/hooks_205.json b281a3dc14db002a8ebb 0f4aec2e6561d78641f1 dda8c68dc00bd4fe6de6 --all
echo "hooks rc=$?"
echo "=== $(TZ=America/New_York date '+%H:%M:%S ET') done"
