#!/bin/bash
# The regression suite on pp-pathc: pp-lean's file set (tests/package, tests/moments, tests/select_by_id,
# tests/eligibility, tests/providers, pipeline/test_stand_alone.py) plus tests/pathc. ONE file at a time (parallel lanes
# give a false failure: memory suites-judge-by-exit-code), each judged by pytest's EXIT CODE; network blocked by a dead
# proxy (the path C tests also install pathc.netguard). Usage: bash pathc/tools/suites.sh OUT_DIR
R="$(cd "$(dirname "$0")/../.." && pwd)"; O=$1
mkdir -p "$O"; rm -f "$O"/*.log "$O"/files.tsv "$O"/DONE
cd "$R" || exit 2
ls tests/package/test_*.py tests/moments/test_*.py tests/select_by_id/test_*.py tests/eligibility/test_*.py \
   tests/providers/test_*.py pipeline/test_stand_alone.py tests/pathc/test_*.py > "$O/list.txt"
while read -r t; do
  log="$O/$(echo "$t" | tr '/' '_').log"
  env http_proxy=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 \
      HTTPS_PROXY=http://127.0.0.1:9 timeout 1500 python3 -B -m pytest -q -p no:cacheprovider "$t" > "$log" 2>&1
  rc=$?
  s=$(grep -E "[0-9]+ (passed|failed|error)" "$log" | tail -1)
  p=$(echo "$s" | grep -o "[0-9]* passed" | cut -d' ' -f1)
  printf '%s\t%s\t%s\t%s\n' "$t" "$rc" "${p:-0}" "$s" >> "$O/files.tsv"
done < "$O/list.txt"
n=$(wc -l < "$O/files.tsv"); f=$(awk -F'\t' '$2!=0' "$O/files.tsv" | wc -l); tot=$(awk -F'\t' '{s+=$3} END {print s}' "$O/files.tsv")
echo "suite files $n of $(wc -l < "$O/list.txt"), failing $f, tests passed $tot" | tee "$O/DONE"
awk -F'\t' '$2!=0 {print "FAIL rc="$2" "$1": "$4}' "$O/files.tsv"
