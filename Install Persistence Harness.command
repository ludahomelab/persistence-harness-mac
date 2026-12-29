#!/bin/bash
# Double-click this to install Persistence Harness on this Mac, to repair it, or after a newer version was
# loaded. This window closes by itself when all went well.
cd "$(dirname "$0")" || exit 1
source macos/terminal.sh
if macos/install.sh; then
  close_this_window
else
  echo
  echo "That did not work. The lines above say why. This window stays open so that you can read them."
fi
