#!/bin/bash
# Start the run and its page. The page listens on 127.0.0.1 only.
set -euo pipefail
source "$(dirname "$0")/common.sh"

if [[ ! -x "$PYTHON" || ! -f "$SUPPORT/place.txt" || ! -f "$PLIST" ]]; then
  echo "Run macos/install.sh first." >&2
  exit 1
fi
works() {
  (cd "$ROOT" && "$PYTHON" -c 'import sys
from pathlib import Path
from harness.life_folder import harness_running
sys.exit(0 if harness_running(Path(sys.argv[1]) / "data" / "harness.lock") else 1)' "$LIFE")
}
if launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -q 'state = running'; then
  if works; then
    echo "It is running already. Its page: $(cat "$SUPPORT/page.txt" 2>/dev/null)"
    exit 0
  fi
  "$(dirname "$0")/run.sh" --run-only
  for _ in $(seq 100); do
    works && break
    sleep 0.2
  done
  if ! works; then
    echo "The run did not start. What it said:" >&2
    tail -n 5 "$SUPPORT/logs/start.log" >&2 || true
    exit 1
  fi
  echo "Started. Its page was open already: $(cat "$SUPPORT/page.txt" 2>/dev/null)"
  exit 0
fi
launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true
rm -f "$SUPPORT/page.txt"
launchctl bootstrap "gui/$(id -u)" "$PLIST"
# (the first time after an installation macOS looks at every part of Python: up to a minute on a slow Mac)
for _ in $(seq 450); do
  [[ -s "$SUPPORT/page.txt" ]] && break
  sleep 0.2
done
if [[ ! -s "$SUPPORT/page.txt" ]]; then
  echo "The page did not open. What it said:" >&2
  tail -n 5 "$SUPPORT/logs/launchd.err" >&2 || true
  exit 1
fi
echo "Started. Open this address on this Mac: $(cat "$SUPPORT/page.txt")"
