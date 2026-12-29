#!/bin/bash
# EMERGENCY STOP: end every run on this Mac at once, with the AI's programs and its internet.
# First the harness's own emergency stop, which also marks the runs so that nothing starts again by
# itself. If that does not finish, or not everything is known to have ended, the second part here
# ends the same programs without needing anything of the harness. Running it twice is safe.
set -uo pipefail
source "$(dirname "$0")/common.sh"
cd "$ROOT" || exit 1

first_part() {
  [[ -x "$PYTHON" ]] || return 1
  "$PYTHON" -m harness.power ${PERSISTENCE_LIFE:+--life "$PERSISTENCE_LIFE"} emergency &
  local stop=$! waited=0
  while kill -0 "$stop" 2>/dev/null; do
    if ((waited >= 1200)); then
      kill -9 "$stop" 2>/dev/null
      echo "The harness's own emergency stop did not finish in 2 minutes."
      return 1
    fi
    sleep 0.1
    waited=$((waited + 1))
  done
  wait "$stop"
}

mine() {
  pgrep -u "$(id -u)" -f -- "$1"
}

ends="egress_proxy\.py --port|-m harness\.(run|supervise|startwindow)( |$)|-m macos\.start( |$)"

if first_part; then
  echo "EMERGENCY STOP: done."
  exit 0
fi
echo "Not everything is known to have ended. Ending the programs directly..."
for _ in 1 2 3 4 5; do
  mine "$ends" | xargs kill -9 2>/dev/null
  sudo -n -u "$AI_USER" -- /bin/kill -9 -1 2>/dev/null
  sleep 0.3
done
LEFT="$(mine "$ends"; pgrep -u "$AI_USER" 2>/dev/null)"
if [[ -n "$LEFT" ]]; then
  echo "NOT STOPPED: these programs still run: $(echo $LEFT). Shut this Mac down to end them." >&2
  exit 1
fi
echo "EMERGENCY STOP: the runs and the AI's programs have ended. A model server of your own goes on."
exit 0
