# Shared paths for the macOS scripts. Sourced, not run.
umask 077
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Outside the home folder and without a space (harness/sandbox_paths.py says why).
SUPPORT="${PERSISTENCE_SUPPORT:-/Users/Shared/PersistenceHarness}"
VENV="$ROOT/.venv"
PYTHON="$VENV/bin/python"
AI_USER=persistence-sandbox
[[ -n "${PERSISTENCE_SUPPORT:-}" ]] && export PERSISTENCE_SUPPORT
if [[ "$SUPPORT" != /* || "$SUPPORT" == *[[:space:]]* ]]; then
  echo "PERSISTENCE_SUPPORT must be a full path without spaces." >&2
  exit 1
fi
if [[ "$(id -u)" == 0 ]]; then
  echo "Run this as yourself, without sudo. It asks for administrator rights where it needs them." >&2
  exit 1
fi
