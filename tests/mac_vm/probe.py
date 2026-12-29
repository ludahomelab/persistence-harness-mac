import base64, subprocess, sys, time
from pathlib import Path
for name, file in (("old", "tests/mac_vm/old_choose.py"), ("new", "macos/choose_folder.py")):
    one = subprocess.Popen([sys.executable, file, "A test"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(5); up = one.poll() is None
    subprocess.run(["screencapture", "-x", "/tmp/x.png"]); one.terminate(); said = one.communicate()[1]
    print("==", name, "up" if up else "ended", "expecting void" in said, "ValueError" in said, "Traceback" in said, "\n", said[-1500:], flush=True)
    subprocess.run(["sips", "-Z", "800", "-s", "format", "jpeg", "-s", "formatOptions", "35", "/tmp/x.png", "--out", "/tmp/x.jpg"], capture_output=True)
    text = base64.b64encode(Path("/tmp/x.jpg").read_bytes()).decode()
    print(f"PIC {name}.png")
    for n in range(0, len(text), 4000): print("B64 " + text[n:n + 4000])
    print("END", flush=True)
