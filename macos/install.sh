#!/bin/bash
# Install Persistence Harness for this macOS user, or repair it, or put in a newer version. Runs, settings
# and keys stay as they are. No model is loaded: that one runs in a program or on a computer of your own.
#     macos/install.sh [--parts-only | --no-open]
set -euo pipefail
source "$(dirname "$0")/common.sh"
source "$ROOT/macos/python.sh"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "This install is for a Mac." >&2
  exit 1
fi
if [[ "$(sw_vers -productVersion | cut -d. -f1)" -lt 14 ]]; then
  echo "This harness needs macOS 14 (Sonoma) or later." >&2
  exit 1
fi

cd "$ROOT"
if [[ -x "$PYTHON" && "${1:-}" != --parts-only ]] && "$PYTHON" -m macos.menu --state >/dev/null 2>&1; then
  echo "Persistence Harness is open. Quit it first, from its icon in the menu bar, then run this again." >&2
  exit 1
fi
mkdir -p "$SUPPORT"
# The AI's account passes through this folder to its own ones, and sees nothing else in it.
chmod 711 "$SUPPORT"
mkdir -p "$SUPPORT/embedding" "$SUPPORT/logs"
chmod 700 "$SUPPORT/embedding" "$SUPPORT/logs"

if [[ -x "$PYTHON" ]] && ! right_python "$PYTHON"; then
  echo "The Python in $VENV is not $PYTHON_LINE. Move that folder away, then run this again." >&2
  exit 1
fi
if [[ ! -x "$PYTHON" ]]; then
  FOUND="$(find_python)" || { install_python; FOUND="$(find_python)"; }
  "$FOUND" -m venv "$VENV"
fi
echo "Loading the parts the harness needs..."
"$PYTHON" -m macos.packages "$SUPPORT/packages.txt"
"$PYTHON" -m pip install --quiet --disable-pip-version-check --only-binary :all: -r "$SUPPORT/packages.txt"
echo "The model that searches the AI's own archive (1.3 GB, loaded once)..."
"$PYTHON" -m macos.search_model "$SUPPORT/embedding"
echo "The AI's own browser (100 MB, loaded when there is a newer one)..."
"$PYTHON" -m macos.ai_browser "$SUPPORT/browser"
if [[ "${1:-}" == --parts-only ]]; then
  echo "The parts are here. Nothing else was set up."
  exit 0
fi

# The AI's own account. This is the one step that needs an administrator, once.
if ! sudo -n -u "$AI_USER" -- /usr/bin/true 2>/dev/null; then
  echo "Making the AI's own account on this Mac. macOS asks for your password for that."
  "$ROOT/macos/setup-sandbox.sh"
fi

echo "Trying the AI's browser..."
"$PYTHON" -m macos.ai_browser "$SUPPORT/browser" try

cat > "$SUPPORT/place.txt" <<EOF
machine=
ssh port=
engine=
model=
embedding=$SUPPORT/embedding
runs=$SUPPORT
EOF
"$PYTHON" -m macos.first
APP="$("$PYTHON" -m macos.bundle)"
echo "Installed: $APP"
if [[ "${1:-}" != --no-open ]]; then
  open "$APP"
  echo "It is opening. Its icon is in the menu bar, and its page comes up in your browser."
fi
