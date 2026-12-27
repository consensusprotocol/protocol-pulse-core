#!/bin/bash
# Run a command inside the isolated Phase 0 staging sandbox.
# - no production .env is loaded (none exists under stage/)
# - all API keys absent; outbound HTTP(S) forced to a dead proxy
# - DATABASE_URL points at a throwaway staging DB
# - HOME redirected so ~-relative writes land in the sandbox
S=/home/ultron/pp_phase0_20261217/stage
cd "$S/core"
exec env -i \
  PATH=/usr/local/bin:/usr/bin:/bin \
  HOME="$S/home" \
  PYTHONUSERBASE=/home/ultron/.local \
  PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$S/core:$S/tests" \
  LANG=C.UTF-8 \
  DATABASE_URL="sqlite:///$S/instance/stage.db" \
  HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 \
  http_proxy=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 \
  NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1 \
  PP_STAGING=1 \
  SESSION_SECRET=synthetic-staging-session-secret-not-production-0000000000000000 \
  "$@"
