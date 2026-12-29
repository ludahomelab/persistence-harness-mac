#!/bin/bash
# Double-click this to take the app away. The runs, the settings and the AI's own account stay.
cd "$(dirname "$0")" || exit 1
source macos/terminal.sh
if macos/uninstall.sh; then
  echo
  read -r -p "Press Return to close this window." _
  close_this_window
else
  echo
  echo "It was not removed. The lines above say why."
fi
