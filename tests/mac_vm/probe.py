import base64, os, subprocess, sys
from pathlib import Path
out = Path("/tmp/pictures"); out.mkdir(exist_ok=True)
subprocess.run([sys.executable, "tests/mac_vm/app.py", "/Users/Shared/ph-test/run", str(out)], check=False)
for one in sorted(out.rglob("*.png")):
    subprocess.run(["sips", "-Z", "1100", "-s", "format", "jpeg", "-s", "formatOptions", "45", str(one), "--out", "/tmp/x.jpg"], capture_output=True)
    print(f"PIC {one.name}", flush=True)
    text = base64.b64encode(Path("/tmp/x.jpg").read_bytes()).decode()
    for n in range(0, len(text), 4000): print("B64 " + text[n:n + 4000])
    print("END", flush=True)
