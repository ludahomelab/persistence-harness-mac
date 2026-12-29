#!/bin/bash
# Remove the AI's account and its rule. The runs stay.
set -euo pipefail
source "$(dirname "$0")/common.sh"
if id "$AI_USER" >/dev/null 2>&1; then
  sudo -n -u "$AI_USER" -- /bin/kill -9 -1 2>/dev/null || true
  sudo dscl . -delete "/Users/$AI_USER"
fi
if dscl . -read "/Groups/$AI_USER" >/dev/null 2>&1; then
  sudo dscl . -delete "/Groups/$AI_USER"
fi
sudo rm -f "/etc/sudoers.d/$AI_USER"
echo "The AI's account is gone."
