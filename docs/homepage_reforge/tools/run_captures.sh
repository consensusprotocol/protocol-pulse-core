#!/bin/bash
# Recovered on 2026-11-24 from the interrupted session's scratchpad (it was never committed). This is the batch
# that produced screenshots/{current,A,B,C,states} at 15:47-15:57 ET. It was killed at 16:00 ET during the contact-sheet
# step; the sheets and verify steps were completed by the resumed session (screenshots/run_captures_resume_log.txt).
set -u
cd /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/tools
SH=../screenshots
echo "START $(TZ=America/New_York date '+%F %T %Z')"
rm -f $SH/current/*.png $SH/current/metrics.json
timeout 1500 python3 capture.py shoot --name current --url https://protocolpulse.io/
timeout 600 python3 capture.py shoot --name current --url https://protocolpulse.io/ --viewports mobile --throttle 4g
for n in A B C; do
  rm -rf $SH/$n
  timeout 1500 python3 capture.py shoot --name $n --url http://127.0.0.1:5078/$n/
  timeout 600 python3 capture.py shoot --name $n --url http://127.0.0.1:5078/$n/ --viewports mobile --throttle 4g
done
rm -rf $SH/states
st() { timeout 900 python3 capture.py shoot --name "$1" --url "$2" --viewports "$3" --out "$SH/states/$1"; }
st A_mixed 'http://127.0.0.1:5078/A/?demo=mixed' mobile,desktop
st A_stale 'http://127.0.0.1:5078/A/?demo=stale' mobile
st A_unavailable 'http://127.0.0.1:5078/A/?demo=unavailable' mobile
st B_mixed 'http://127.0.0.1:5078/B/?demo=mixed' mobile,desktop
st B_pulse_absent 'http://127.0.0.1:5078/B/?pulse=absent' mobile,desktop
st C_returning 'http://127.0.0.1:5078/C/?demo=returning' mobile,desktop
st C_unavailable_absent 'http://127.0.0.1:5078/C/?demo=unavailable&pulse=absent' mobile
python3 capture.py sheets --sets 'A,B,C' 'current,A,B,C'
python3 capture.py verify
echo "END $(TZ=America/New_York date '+%F %T %Z')"
