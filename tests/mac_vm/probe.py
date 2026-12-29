import subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from macos import bundle, notice
P = Path("/tmp/pictures"); P.mkdir(exist_ok=True)
sh = lambda c, t=60: subprocess.run(["/bin/bash", "-c", c], text=True, capture_output=True, timeout=t)
def show(name):
    sh(f"screencapture -x {P}/{name}.png; cd {P}; W=$(sips -g pixelWidth {name}.png | awk '/pixelWidth/{{print $2}}'); sips -c 420 620 --cropOffset 0 $((W-620)) {name}.png --out c.png; sips -s format jpeg -s formatOptions 45 c.png --out {name}.jpg")
    print(f"PIC {name}", sh(f"base64 -i {P}/{name}.jpg").stdout.replace("\n", ""))
def mouse(x, y, click):
    js = f'''ObjC.import("CoreGraphics"); ObjC.import("Foundation");
function go(t){{ $.CGEventPost(0, $.CGEventCreateMouseEvent(null, t, {{x:{x}, y:{y}}}, 0)); $.NSThread.sleepForTimeInterval(0.15); }}
go(5); go(5); if ({"true" if click else "false"}) {{ go(1); go(2); }}'''
    r = subprocess.run(["osascript", "-l", "JavaScript", "-e", js], text=True, capture_output=True); print("mouse", x, y, r.stderr[:200])
sh("launchctl enable gui/501/com.apple.notificationcenterui.agent; launchctl load -w /System/Library/LaunchAgents/com.apple.notificationcenterui.plist; sleep 6")
print(sh("system_profiler SPDisplaysDataType | grep -i resol; sips -g pixelWidth /tmp/x.png; screencapture -x /tmp/x.png; sips -g pixelWidth /tmp/x.png").stdout)
app = bundle.make("/Users/Shared/x"); small = app / notice.INSIDE; print(app, small.is_dir(), sh(f"codesign --verify --strict -v '{small}'").stderr)
W = int(sh("sips -g pixelWidth /tmp/x.png | awk '/pixelWidth/{print $2}'").stdout or 0); off = W - 620
began = time.strftime("%Y-%m-%d %H:%M:%S")
notice.show(small, "Persistence Harness", "A notice like this one tells you when a run needs you."); time.sleep(5); show("a-asked")
mouse(off + 430, 80, False); time.sleep(1.5); show("b-hover")
mouse(off + 555, 95, True); time.sleep(1.5); show("c-options")
mouse(off + 540, 125, True); time.sleep(2); show("d-allow")
time.sleep(3); show("e-after")
notice.show(small, "Née “Made-up run”", "It needs you: é ü — 'quotes' \"double\" $HOME `x`"); time.sleep(4); show("f-second")
r = sh(f"log show --style compact --start '{began}' --predicate '(process == \"usernoted\" OR process == \"NotificationCenter\")' | grep 'persistence-harness' | grep -i 'visib\\|author\\|url\\|permission\\|Deny' | cut -c1-300 | head -40"); print(r.stdout)
