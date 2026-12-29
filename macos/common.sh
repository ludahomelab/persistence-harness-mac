# Shared paths for the macOS scripts. Sourced, not run.
umask 077
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Outside the home folder and without a space (harness/sandbox_paths.py says why).
SUPPORT="${PERSISTENCE_SUPPORT:-/Users/Shared/PersistenceHarness}"
LIFE="${PERSISTENCE_LIFE:-$SUPPORT/life}"
PORT="${PERSISTENCE_PORT:-8770}"
VENV="$ROOT/.venv"
PYTHON="$VENV/bin/python"
AI_USER=persistence-sandbox
LABEL="local.persistence-harness"
if [[ -n "${PERSISTENCE_SUPPORT:-}" ]]; then
  export PERSISTENCE_SUPPORT
  LABEL="$LABEL.$(printf '%s' "$SUPPORT" | shasum | cut -c1-8)"
fi
# Kept outside ~/Library/LaunchAgents so launchd never loads it at login; start.sh loads it.
PLIST="${SUPPORT}/${LABEL}.plist"
if [[ "$SUPPORT" != /* || "$SUPPORT" == *[[:space:]]* ]]; then
  echo "PERSISTENCE_SUPPORT must be a full path without spaces." >&2
  exit 1
fi
if [[ "$(id -u)" == 0 ]]; then
  echo "Run this as yourself, without sudo. It asks for administrator rights where it needs them." >&2
  exit 1
fi
