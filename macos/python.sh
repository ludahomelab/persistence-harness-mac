# Finds the Python this harness is made for, or puts it on this Mac. Sourced by install.sh.
# The python3 that comes with Apple's tools is 3.9, and the harness and its parts do not run on it.
# On Apple silicon it is 3.14, as on Windows. On Intel it is 3.13, because one part (onnxruntime) is
# made for Intel Macs only up to there. 3.13.17 is the last 3.13 that python.org makes an installer for.
if [[ "$(uname -m)" == arm64 ]]; then
  PYTHON_LINE=3.14
  PYTHON_VERSION=3.14.11
  PYTHON_SHA256=ce89b7aaf6567e80fb08ff2e99626c5779ebf40cba81bcae477060a4b7eefbf9
else
  PYTHON_LINE=3.13
  PYTHON_VERSION=3.13.17
  PYTHON_SHA256=3053592af66128269efab37fe7851a4894920b27c442aeec99ce4d34d17c07e3
fi
PYTHON_PKG="https://www.python.org/ftp/python/$PYTHON_VERSION/python-$PYTHON_VERSION-macos11.pkg"
PYTHON_SIGNED_BY="Developer ID Installer: Python Software Foundation (BMM5U3QVKW)"

right_python() {
  [[ -n "$1" && -x "$1" ]] &&
    "$1" -c 'import platform, sys
sys.exit("%d.%d" % sys.version_info[:2] != sys.argv[1] or platform.machine() != sys.argv[2])' \
      "$PYTHON_LINE" "$(uname -m)" 2>/dev/null
}

find_python() {
  local one
  for one in "${PERSISTENCE_PYTHON:-}" \
    "/Library/Frameworks/Python.framework/Versions/$PYTHON_LINE/bin/python$PYTHON_LINE" \
    "/opt/homebrew/bin/python$PYTHON_LINE" "/usr/local/bin/python$PYTHON_LINE"; do
    if right_python "$one"; then
      printf '%s\n' "$one"
      return 0
    fi
  done
  return 1
}

install_python() {
  local folder signed
  folder="$(mktemp -d)"
  echo "Python $PYTHON_LINE is not on this Mac yet. Loading it from python.org..."
  curl -fsSL --proto '=https' --retry 3 -o "$folder/python.pkg" "$PYTHON_PKG"
  if [[ "$(shasum -a 256 "$folder/python.pkg" | cut -d' ' -f1)" != "$PYTHON_SHA256" ]]; then
    rm -rf "$folder"
    echo "The Python that was loaded is not the expected file. Nothing was installed." >&2
    return 1
  fi
  signed="$(pkgutil --check-signature "$folder/python.pkg")"
  if [[ "$signed" != *"$PYTHON_SIGNED_BY"* ]]; then
    rm -rf "$folder"
    echo "The Python that was loaded is not signed by python.org. Nothing was installed." >&2
    return 1
  fi
  echo "Installing Python $PYTHON_VERSION. This needs an administrator."
  sudo installer -pkg "$folder/python.pkg" -target /
  rm -rf "$folder"
}
