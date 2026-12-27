#!/bin/bash
# Prototype F QA batch (owner ruling 6, 2026-11-25 16:10 ET): E's batch re-run on F. Both themes at the 5 viewports + throttled
# mobile; every forced state at mobile and desktop in both themes (E's states plus F's verify=updated and verify=url-only); CLS
# worst of 3 and a11y (contrast + focus) per viewport per theme; links. State assertions run separately (state_checks_f.py).
# Full-resolution PNGs stay local (screenshots/.gitignore, EVIDENCE_RETENTION.md); metrics and evidence are committed.
set -u
cd /home/ultron/worktrees/homepage-reforge/docs/homepage_reforge/tools
SH=../screenshots; EV=../evidence/F; B=http://127.0.0.1:5078/F/
mkdir -p "$EV"
echo "START $(TZ=America/New_York date '+%F %T %Z')"
for t in dark light; do
  rm -rf "$SH/F_$t"
  timeout 1500 python3 -u capture.py shoot --name "F_$t" --url "$B" --color-scheme "$t"
  timeout 600 python3 -u capture.py shoot --name "F_$t" --url "$B" --viewports mobile --throttle 4g --color-scheme "$t"
done
st() { for t in dark light; do rm -rf "$SH/states/$1_$t"; timeout 900 python3 -u capture.py shoot --name "$1_$t" --url "$2" --viewports mobile,desktop --out "$SH/states/$1_$t" --color-scheme "$t"; done; }
st F_no_episode        "${B}?pulse=absent"
st F_authorized_fresh  "${B}?pulse=approved"
st F_stale_episode     "${B}?pulse=stale"
st F_old_episode       "${B}?pulse=old"
st F_no_lead           "${B}?lead=none"
st F_all_unavailable   "${B}?demo=unavailable"
st F_mixed_data        "${B}?demo=mixed"
st F_sywh_populated    "${B}?demo=returning"
st F_gates_diagnostics "${B}?qa=gates"
st F_verified_fixture  "${B}?verify=fixture"
st F_verify_updated    "${B}?verify=updated"
st F_verify_url_only   "${B}?verify=url-only"
st F_eligibility       "${B}?qa=eligibility"
for t in dark light; do for v in mobile se ipad desktop desktop_xl; do
  timeout 600 python3 -u cls_probe.py --url "$B" --viewport "$v" --runs 3 --color-scheme "$t" > "$EV/cls_${v}_${t}.txt" 2>&1
  timeout 900 python3 -u a11y_check.py --url "$B" --viewport "$v" --out "$EV/a11y_${v}_${t}.json" --color-scheme "$t" > "$EV/job_a11y_${v}_${t}_log.txt" 2>&1
done; done
timeout 900 python3 -u link_check.py --url "$B" --out "$EV/links.json"
echo "END $(TZ=America/New_York date '+%F %T %Z')"
