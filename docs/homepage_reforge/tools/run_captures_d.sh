#!/bin/bash
# Prototype D capture batch (owner build authorisation, 2026-11-24): 5 viewports + throttled mobile, then every forced
# state at mobile and desktop. Output: screenshots/D/, screenshots/states/D_*/. Run with python3 -u semantics (line-buffered log).
set -u
cd /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/tools
SH=../screenshots
B=http://127.0.0.1:5078/D/
echo "START $(TZ=America/New_York date '+%F %T %Z')"
rm -rf $SH/D
timeout 1500 python3 -u capture.py shoot --name D --url $B
timeout 600 python3 -u capture.py shoot --name D --url $B --viewports mobile --throttle 4g
st() { rm -rf "$SH/states/$1"; timeout 900 python3 -u capture.py shoot --name "$1" --url "$2" --viewports mobile,desktop --out "$SH/states/$1"; }
st D_no_episode        "${B}?pulse=absent"
st D_authorized_fresh  "${B}?pulse=approved"
st D_stale_episode     "${B}?pulse=stale"
st D_old_episode       "${B}?pulse=old"
st D_all_unavailable   "${B}?demo=unavailable"
st D_mixed_data        "${B}?demo=mixed"
st D_sywh_populated    "${B}?demo=returning"
st D_gates_diagnostics "${B}?qa=gates"
st D_verified_fixture  "${B}?verify=fixture"
st D_eligibility       "${B}?qa=eligibility"
echo "END $(TZ=America/New_York date '+%F %T %Z')"
