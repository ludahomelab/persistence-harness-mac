# Finds the Python this harness is made for, 3.14, or puts it on this Mac. Sourced by install.sh.
# The python3 that comes with Apple's tools is 3.9, and the harness and its parts do not run on it.
PYTHON_VERSION=3.14.11
PYTHON_PKG="https://www.python.org/ftp/python/$PYTHON_VERSION/python-$PYTHON_VERSION-macos11.pkg"
PYTHON_SHA256=ce89b7aaf6567e80fb08ff2e99626c5779ebf40cba81bcae477060a4b7eefbf9
PYTHON_SIGNED_BY="Developer ID Installer: Python Software Foundation (BMM5U3QVKW)"

find_python() {
  local one
  for one in "${PERSISTENCE_PYTHON:-}" \
    /Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 \
    /opt/homebrew/bin/python3.14 /usr/local/bin/python3.14; do
    if [[ -n "$one" && -x "$one" ]] &&
      "$one" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 14))' 2>/dev/null; then
      printf '%s\n' "$one"
      return 0
    fi
  done
  return 1
}

install_python() {
  local folder signed
  folder="$(mktemp -d)"
  echo "Python 3.14 is not on this Mac yet. Loading it from python.org..."
  curl -fsSL --proto '=https' -o "$folder/python.pkg" "$PYTHON_PKG"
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
