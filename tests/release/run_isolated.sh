#!/bin/bash
# Release suite in network-isolated sandboxes: web-rc9's own tests (rc9/, byte for byte) plus the
# design tests (design/). Each part runs in parallel on its own copy, so parts cannot affect each other.
#
# Usage: tests/release/run_isolated.sh [part-name]      env: PP_BOX_DIR=<scratch dir>
#        PP_BOX_ENV="PP_FEATURE_DESIGN_F=1" runs web-rc9's tests against the new pages: read its failures one by one,
#        some of those tests look for the old pages' markup (docs/integration/15_SITE_QA.md lists them).
# Exit code 0 only when every part passed.
set -uo pipefail; umask 077
HERE=$(cd "$(dirname "$0")" && pwd); BASE=$(mktemp -d "${PP_BOX_DIR:-${TMPDIR:-/tmp}}/ppsuite.XXXXXX")
target=/home/ultron/pp_phase0_20261217/stage; pkgs=/home/ultron/.local/lib/python3.10/site-packages
mkdir "$BASE/src"; python3 -B "$HERE/make_box.py" "$BASE/src" || exit 2
# "name@i/n files" runs the i-th of n shares of the files' tests (box_conftest.py).
PARTS=("phase0 test_phase0.py" "rc2-1@1/2 test_rc2.py" "rc2-2@2/2 test_rc2.py" "rc3-1@1/3 test_rc3.py" "rc3-2@2/3 test_rc3.py" "rc3-3@3/3 test_rc3.py"
       "web1 test_web1.py" "eligibility test_eligibility.py"
       "small test_auth_invariants.py test_independent.py test_rc8_assets.py test_rc9_contrast.py")
for t in "$HERE"/design/test_*.py; do [ -e "$t" ] && PARTS+=("$(basename "$t" .py) $(basename "$t")"); done
run() { # run <copy> <share or ""> <test files...>
  local R=$1 share=$2; shift 2; local files=(); for f in "$@"; do files+=("../tests/$f"); done
  env -i HOME="$target/home" LANG=C.UTF-8 PATH=/usr/bin:/bin /usr/bin/bwrap --unshare-all --die-with-parent --new-session \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind "$pkgs" "$pkgs" \
    --ro-bind /etc/localtime /etc/localtime --ro-bind /etc/ssl/certs /etc/ssl/certs --ro-bind /etc/fonts /etc/fonts \
    --tmpfs /tmp --dev /dev --proc /proc --bind "$R" "$target" --bind "$R" /home/ultron/protocol_pulse \
    --chdir "$target/core" -- /bin/bash "$target/run.sh" env PP_SHARE="$share" PP_READING_PREVIEW=1 PP_BRIEF_PREVIEW=1 ${PP_BOX_ENV:-} \
    timeout 600 python3 -m pytest -p no:cacheprovider -W ignore -rfE --tb=short "${files[@]}"
}
pids=(); names=()
ONLY=${1:-}
for p in "${PARTS[@]}"; do set -- $p; name=${1%@*}; share=; [[ "$1" == *@* ]] && share=${1#*@}; shift; [[ "$name" == *"$ONLY"* ]] || continue
  cp -a "$BASE/src" "$BASE/$name"; run "$BASE/$name" "$share" "$@" > "$BASE/$name.log" 2>&1 & pids+=($!); names+=("$name"); done
[ ${#pids[@]} -gt 0 ] || { echo "no part of the suite is called '$ONLY'"; exit 2; }
rc=0; for i in "${!pids[@]}"; do wait "${pids[$i]}"; c=$?; [ $c -eq 0 ] || rc=1
  printf '%-22s exit %s  %s\n' "${names[$i]}" "$c" "$(grep -E '^=+ .*(passed|failed|error)' "$BASE/${names[$i]}.log" | tail -1)"; done
echo "total passed: $(cat "$BASE"/*.log | grep -oE '^=+ .*[0-9]+ passed' | grep -oE '[0-9]+ passed' | awk '{n+=$1} END{print n+0}')"
echo "logs: $BASE"; exit $rc
