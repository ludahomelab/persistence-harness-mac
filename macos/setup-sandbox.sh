#!/bin/bash
# One-time setup of the AI's own account on this Mac. Needs an administrator.
# The account has no password, no way to sign in, no administrator rights and no home folder. Its
# group is its own: a member of "staff" could look into the owner's home.
set -euo pipefail
source "$(dirname "$0")/common.sh"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "The AI's account is set up on macOS." >&2
  exit 1
fi

free_number() {
  local n
  for n in $(seq 480 499); do
    if ! dscl . -list /Users UniqueID | awk '{print $2}' | grep -qx "$n" &&
      ! dscl . -list /Groups PrimaryGroupID | awk '{print $2}' | grep -qx "$n"; then
      echo "$n"
      return 0
    fi
  done
  echo "No free number for the AI's account was found." >&2
  return 1
}

if ! id "$AI_USER" >/dev/null 2>&1; then
  NUMBER="$(free_number)"
  sudo dscl . -create "/Groups/$AI_USER" PrimaryGroupID "$NUMBER"
  sudo dscl . -create "/Groups/$AI_USER" Password "*"
  sudo dscl . -create "/Groups/$AI_USER" RealName "Persistence sandbox"
  sudo dscl . -create "/Users/$AI_USER" UniqueID "$NUMBER"
  sudo dscl . -create "/Users/$AI_USER" PrimaryGroupID "$NUMBER"
  sudo dscl . -create "/Users/$AI_USER" RealName "Persistence sandbox"
  sudo dscl . -create "/Users/$AI_USER" Password "*"
  sudo dscl . -create "/Users/$AI_USER" UserShell /usr/bin/false
  sudo dscl . -create "/Users/$AI_USER" NFSHomeDirectory /var/empty
  sudo dscl . -create "/Users/$AI_USER" IsHidden 1
fi

for GROUP in admin staff wheel; do
  if [[ "$(id -Gn "$AI_USER" | tr ' ' '\n' | grep -cx "$GROUP")" != 0 ]]; then
    echo "The account $AI_USER is in the group $GROUP, so it is not used. Remove it with" >&2
    echo "macos/teardown-sandbox.sh, then run this again." >&2
    exit 1
  fi
done

# The owner may start three programs as that account, and may do nothing else through this rule:
# the wrapper that confines the AI's commands, a check, and the end of everything it runs.
RULE="$(mktemp)"
trap 'rm -f "$RULE"' EXIT
cat > "$RULE" <<EOF
# Made by Persistence Harness (macos/setup-sandbox.sh). It gives nobody administrator rights.
$(id -un) ALL=($AI_USER) NOPASSWD: /usr/bin/sandbox-exec, /usr/bin/true, /bin/kill -9 -1
EOF
sudo /usr/sbin/visudo -cqf "$RULE"
sudo install -m 440 -o root -g wheel "$RULE" "/etc/sudoers.d/$AI_USER"

if ! sudo -n -u "$AI_USER" -- /usr/bin/true; then
  echo "The rule for the AI's account does not work. Nothing of the AI will run." >&2
  exit 1
fi
echo "The AI's account is ready."
