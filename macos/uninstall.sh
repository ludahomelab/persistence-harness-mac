#!/bin/bash
# Close the program and take away its app and its place among the login items. The runs, the settings
# and the keys stay, and so does the AI's own account (macos/teardown-sandbox.sh).
set -euo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT"
"$PYTHON" -m macos.menu --quit
"$PYTHON" -c 'from macos import login_item; login_item.change("", False)'
"$PYTHON" -m macos.bundle --remove
echo "The app is gone. The runs in $SUPPORT were left in place, and the program in $ROOT too."
echo "To remove the AI's own account, run macos/teardown-sandbox.sh."
