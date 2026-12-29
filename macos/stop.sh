#!/bin/bash
# Stop the run that works, gently, and wait for it. The program and its page stay open.
# With --quit the program is closed as well.
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT"
[[ "${1:-}" == --quit ]] && exec "$PYTHON" -m macos.menu --quit
exec "$PYTHON" -m macos.menu --stop
