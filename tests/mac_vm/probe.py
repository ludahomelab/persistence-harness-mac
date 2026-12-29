import plistlib, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from macos import notice
ROOT = Path(__file__).resolve().parents[2]

P = Path("/tmp/pictures"); P.mkdir(exist_ok=True)
sh = lambda c, t=60: subprocess.run(["/bin/bash", "-c", c], text=True, capture_output=True, timeout=t)
def pic(name): sh(f"screencapture -x {P}/{name}.png")

ALLOW = '''tell application "System Events"
  set out to ""
  tell process "NotificationCenter"
    repeat with w in windows
      set out to out & name of w & ": "
      repeat with e in (entire contents of w)
        try
          set out to out & (class of e as text) & "/" & (description of e as text) & "/" & (name of e as text) & "; "
        end try
      end repeat
    end repeat
  end tell
  return out
end tell'''
r = sh("launchctl print-disabled gui/501 | grep -i notif; pgrep -lf 'NotificationCenter|usernoted'; launchctl enable gui/501/com.apple.notificationcenterui.agent; launchctl enable gui/501/com.apple.notificationcenterui; launchctl load -w /System/Library/LaunchAgents/com.apple.notificationcenterui.plist; launchctl load -w /System/Library/LaunchAgents/com.apple.usernoted.plist; sleep 5; pgrep -lf 'NotificationCenter|usernoted'; ls /System/Library/LaunchAgents | grep -i notif")
print(r.stdout, r.stderr)
def show(name):
    sh(f"cd {P}; W=$(sips -g pixelWidth {name}.png | awk '/pixelWidth/{{print $2}}'); sips -c 420 620 --cropOffset 0 $((W-620)) {name}.png --out c.png; sips -s format jpeg -s formatOptions 45 c.png --out {name}.jpg")
    print(f"PIC {name}", sh(f"base64 -i {P}/{name}.jpg").stdout.replace("\n", ""))

import shutil, os
for q in ("Dismiss",): print(sh("""osascript -e 'tell application "System Events" to click at {1000,60}'""").stderr[:200])
# --- the app's own process under its own name
app = Path("/Applications/PH own.app"); inside = app / "Contents"; (inside / "MacOS").mkdir(parents=True)
venv = Path("/tmp/v/bin/python")
real = Path(sh(f"{venv} -c 'import sys; print(sys.base_prefix)'").stdout.strip()) / "Resources/Python.app/Contents/MacOS/Python"
print("REAL", real, real.exists(), sh(f"codesign -dv '{real}'").stderr)
shutil.copy2(real, inside / "MacOS" / "PH own")
(inside / "MacOS" / "open").write_text(f"""#!/bin/bash
cd {ROOT}
export __PYVENV_LAUNCHER__={venv}
exec "/Applications/PH own.app/Contents/MacOS/PH own" -B {ROOT}/tests/mac_vm/note_app.py
""")
(inside / "MacOS" / "open").chmod(0o755)
(inside / "Info.plist").write_bytes(plistlib.dumps({"CFBundleName": "PH own", "CFBundleDisplayName": "PH own", "CFBundleIdentifier": "local.probe.own", "CFBundleExecutable": "open", "CFBundlePackageType": "APPL", "CFBundleShortVersionString": "1", "CFBundleVersion": "1", "LSUIElement": True}))
print(sh(f"codesign -f -s - -i local.probe.own '{inside}/MacOS/PH own'; codesign -dv '{inside}/MacOS/PH own'").stderr)
began = time.strftime("%Y-%m-%d %H:%M:%S")
print(sh("open '/Applications/PH own.app'").stderr)
time.sleep(6); pic("own-1"); show("own-1")
print(sh("cat /tmp/note.out; ps -axo pid,command | grep 'PH own' | head -5").stdout)
for y in (110, 95): sh(f"""osascript -e 'tell application "System Events" to click at {{1000,{y}}}'""")
time.sleep(5); pic("own-2"); show("own-2")
print(sh("cat /tmp/note.out").stdout)
r = sh(f"log show --style compact --start '{began}' --predicate '(process == \"usernoted\" OR process == \"NotificationCenter\" OR process == \"PH own\") AND subsystem != \"com.apple.xpc\"' | grep -i 'probe\\|author\\|alert\\|valid url' | cut -c1-320 | head -40"); print(r.stdout)
# --- the small app of osacompile, at a real place
app = Path("/Applications/PH small.app"); notice.make(app)
f = app / "Contents/Info.plist"; d = plistlib.loads(f.read_bytes()) | {"CFBundleIdentifier": "local.probe.small", "CFBundleName": "PH small", "CFBundleDisplayName": "PH small"}
f.write_bytes(plistlib.dumps(d)); sh(f"codesign -f -s - '{app}'")
began = time.strftime("%Y-%m-%d %H:%M:%S")
notice.show(app, "Née small", "“Made-up run” needs you"); time.sleep(5); pic("small-1"); show("small-1")
notice.show(app, "Née small", "“Made-up run” needs you"); time.sleep(4); pic("small-2"); show("small-2")
r = sh(f"log show --style compact --start '{began}' --predicate '(process == \"usernoted\" OR process == \"NotificationCenter\" OR process == \"applet\")' | grep -i 'probe\\|author\\|valid url' | cut -c1-320 | head -40"); print(r.stdout)
