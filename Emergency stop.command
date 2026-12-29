#!/bin/bash
# Double-click this to end every run on this Mac at once, also when nothing else answers any more.
cd "$(dirname "$0")" || exit 1
source macos/terminal.sh
if macos/emergency-stop.sh; then
  close_this_window
else
  echo
  echo "Not everything is known to be stopped. The lines above say what is left."
fi
