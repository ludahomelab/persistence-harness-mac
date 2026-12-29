#!/bin/bash
# Stop the run gently, then close its page.
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT"
CODE=0
if [[ -x "$PYTHON" && -f "$LIFE/life.toml" ]]; then
  "$PYTHON" -m harness.owner --life "$LIFE" stop || CODE=$?
fi
if [[ "$CODE" != 0 ]]; then
  echo "The run may still be going, so its page stays open. macos/emergency-stop.sh ends it at once." >&2
  exit "$CODE"
fi
launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true
rm -f "$SUPPORT/page.txt" "$SUPPORT/window.token"
echo "Stopped."
