#!/bin/bash
# Open the program: the same as a double-click on its app.
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT"
if [[ ! -x "$PYTHON" || ! -f "$SUPPORT/place.txt" ]]; then
  echo "Run macos/install.sh first." >&2
  exit 1
fi
open "$("$PYTHON" -c 'from macos.bundle import place; print(place())')" --args "$@"
