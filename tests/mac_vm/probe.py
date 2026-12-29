import plistlib, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from macos import notice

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
for name, keys in (("element", {"LSUIElement": True}), ("background", {"LSUIElement": None, "LSBackgroundOnly": True}), ("plain", {"LSUIElement": None})):
    app = Path("/tmp/n") / name / f"PH {name}.app"
    notice.make(app)
    f = app / "Contents/Info.plist"; d = plistlib.loads(f.read_bytes())
    if name == "element": print(d, sh(f"ls -lR '{app}'; file '{app}/Contents/MacOS/'*").stdout)
    d |= {"CFBundleIdentifier": f"local.probe.{name}", "CFBundleName": f"PH {name}", "CFBundleDisplayName": f"PH {name}"} | keys
    f.write_bytes(plistlib.dumps({k: v for k, v in d.items() if v is not None}))
    print(sh(f"codesign -f -s - '{app}'; codesign -dv '{app}'").stderr)
    began = time.strftime("%Y-%m-%d %H:%M:%S")
    for n in (1, 2):
        notice.show(app, f"Née {name} {n}", f"“Made-up run” needs you — {n}")
        time.sleep(2.5); pic(f"{name}-{n}"); show(f"{name}-{n}")
        r = sh(f"osascript -e '{ALLOW}'"); print(name, n, "WINDOWS", r.stdout[:1500], r.stderr[:300])
        time.sleep(4)
    r = sh(f"log show --style compact --start '{began}' --predicate '(process == \"usernoted\" OR process == \"NotificationCenter\") AND eventMessage CONTAINS \"local.probe.{name}\"' | cut -c1-300 | head -30"); print(r.stdout)
