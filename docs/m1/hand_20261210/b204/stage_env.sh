#!/bin/bash
# The build stage's environment for the hand route's paid pre-checks (10 Dec 2026, build 204), exactly as
# m1/launch.py's build_env makes it: lean_ops.env_builder (the ceiling, the run's name, ceiling_site, the overshoot policy,
# the lock pre-check's results, the scorer's verdicts) + PP_SPEND_CAP_USD (--ceiling-usd) + PP_WINDOW_H + the builder's
# downloader first on PATH. Every call is booked on the day's one ledger under the cap given here.
#   stage_env.sh RUN_NAME CAP_USD cmd ...      (run from /home/ultron/worktrees/pp-m1)
set -e
RUN_NAME="$1"; CAP="$2"; shift 2
cd /home/ultron/worktrees/pp-m1
exec env PP_SPEND_CEILING=1 PP_SPEND_RUN="$RUN_NAME" \
  PYTHONPATH=/home/ultron/worktrees/pp-m1/tests/package/lean/ceiling_site \
  PP_OVERSHOOT_POLICY=1 \
  PP_LOCK_PRECHECK_RESULTS=/home/ultron/pp_m1_out/run/lock_precheck/results \
  PP_SCORER_VERDICTS=/home/ultron/pp_m1_out/run/stand_alone_scorer/verdicts/latest.json \
  PP_SPEND_CAP_USD="$CAP" PP_WINDOW_H=48 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
  PATH="/home/ultron/pp_m1_out/run/bin:$PATH" \
  "$@"
