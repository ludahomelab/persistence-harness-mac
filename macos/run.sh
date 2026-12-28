#!/bin/bash
# launchd starts this (macos/launchd.py): the run, and the page. It starts neither again by itself.
# With --run-only, the run alone: macos/start.sh, when the page is open and the run was stopped.
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT"
export PYTHONUNBUFFERED=1 PERSISTENCE_LIFE="$LIFE" PERSISTENCE_PORT="$PORT"
# The harness calls the model server. The key stays out of the run and the logs.
if [[ -z "${HARNESS_MODEL_API_KEY:-}" ]]; then
  HARNESS_MODEL_API_KEY="$("$PYTHON" -m macos.local_server key || true)"
  export HARNESS_MODEL_API_KEY
fi
# On its own, so that the end of the page is not the end of the run: macos/stop.sh ends that gently.
"$PYTHON" -m macos.start --life "$LIFE" </dev/null >>"$SUPPORT/logs/start.log" 2>&1 &
[[ "${1:-}" == --run-only ]] || exec "$PYTHON" -m macos.window
