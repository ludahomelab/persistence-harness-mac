# For the files that are double-clicked. Sourced, not run.
# The window that Terminal opens for them closes by itself when all went well. After a fault it stays, so
# that the words in it can be read. Another window of Terminal is never touched.
close_this_window() {
  local tty
  tty="$(tty)" || return 0
  [[ "${TERM_PROGRAM:-}" == Apple_Terminal ]] || return 0
  # (after this shell has ended: a window in which something still works asks before it closes)
  nohup /usr/bin/osascript - "$tty" >/dev/null 2>&1 <<'EOF' &
on run given
  delay 2
  tell application "Terminal"
    repeat with one in windows
      try
        if tty of selected tab of one is (item 1 of given) then
          close one saving no
          return
        end if
      end try
    end repeat
  end tell
end run
EOF
  disown
}
