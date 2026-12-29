#!/bin/bash
# Install Persistence Harness for this macOS user. Does not download the AI's own model.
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
mkdir -p "$SUPPORT"
# The AI's account passes through this folder to its own ones, and sees nothing else in it.
chmod 711 "$SUPPORT"
mkdir -p "$SUPPORT/embedding" "$SUPPORT/logs" "$SUPPORT/checkpoints" "$LIFE"
chmod 700 "$SUPPORT/embedding" "$SUPPORT/logs" "$SUPPORT/checkpoints"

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
echo "Loading the model that searches the AI's own archive (1.3 GB, once)..."
"$PYTHON" -m macos.search_model "$SUPPORT/embedding"
if [[ "${1:-}" == --parts-only ]]; then
  echo "The parts are here. Nothing else was set up."
  exit 0
fi

BACKEND="${PERSISTENCE_BACKEND:-openai-local}"
ENGINE="" MODEL=""
case "$BACKEND" in
openai-local) ;;
llama)
  for ENGINE in "${PERSISTENCE_ENGINE:-}" /opt/homebrew/bin/llama-server /usr/local/bin/llama-server; do
    [[ -n "$ENGINE" && -x "$ENGINE" ]] && break
    ENGINE=""
  done
  MODEL="${PERSISTENCE_MODEL:-}"
  if [[ -z "$ENGINE" || ! -f "$MODEL" ]]; then
    echo "Set PERSISTENCE_ENGINE to llama-server and PERSISTENCE_MODEL to the .gguf file." >&2
    exit 1
  fi
  ;;
*)
  echo "PERSISTENCE_BACKEND must be openai-local or llama." >&2
  exit 1
  ;;
esac

cat > "$SUPPORT/place.txt" <<EOF
machine=
ssh port=
engine=$ENGINE
model=$MODEL
embedding=$SUPPORT/embedding
runs=$SUPPORT
EOF

if [[ ! -f "$LIFE/life.toml" ]]; then
  "$PYTHON" -m harness.run --life "$LIFE" --new >/dev/null
fi
if [[ "$BACKEND" == "llama" ]]; then
  "$PYTHON" -m macos.local_server engine "$LIFE/life.toml" "$ENGINE" "$MODEL"
elif [[ -n "${PERSISTENCE_BASE_URL:-}" ]]; then
  "$PYTHON" -m macos.local_server prepare "$LIFE/life.toml"
else
  echo "The run has no model yet. Run this again with its server's address in PERSISTENCE_BASE_URL,"
  echo "like PERSISTENCE_BASE_URL=http://192.168.1.20:8080/v1, for a computer in your network."
fi

rm -f "${HOME}/Library/LaunchAgents/${LABEL}.plist"
"$PYTHON" -m macos.launchd "$PLIST" "$LABEL" "$ROOT" "$SUPPORT" "$LIFE" "$PORT"

if ! id "$AI_USER" >/dev/null 2>&1; then
  echo "One step is left: $ROOT/macos/setup-sandbox.sh makes the AI's own account. It needs an administrator."
fi
echo "Installed. Start with: $ROOT/macos/start.sh"
echo "The page stays on 127.0.0.1. Phone access is macos/remote-on.sh, and only through Tailscale."
