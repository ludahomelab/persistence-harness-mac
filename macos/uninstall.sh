#!/bin/bash
# Stop, and remove the launchd job. The runs, the models and the settings stay.
set -euo pipefail
source "$(dirname "$0")/common.sh"
"$ROOT/macos/stop.sh"
"$ROOT/macos/remote-off.sh" || true
rm -f "$PLIST" "${HOME}/Library/LaunchAgents/${LABEL}.plist"
echo "The launchd job is gone. The runs in $SUPPORT were left in place."
echo "To remove the AI's own account, run macos/teardown-sandbox.sh."
