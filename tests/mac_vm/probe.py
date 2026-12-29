import json, os, subprocess, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def sh(c, n=60):
    try: d = subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=n); return d.stdout
    except subprocess.TimeoutExpired as e: return "TIMEOUT " + (e.stdout or b"").decode(errors="replace")[-1500:]
get = lambda n: json.load(urllib.request.urlopen(f"https://googlechromelabs.github.io/chrome-for-testing/{n}.json"))
T = Path("/Users/Shared/ph-test/t"); T.mkdir(parents=True, exist_ok=True); os.chmod("/Users/Shared/ph-test", 0o755); os.chmod(T, 0o777)
stones = get("latest-versions-per-milestone-with-downloads")["milestones"]
newest = max(map(int, stones))
want = [str(n) for n in (120, 126, 132, 138, 144, 148, 152, 155, 157, 158, newest) if str(n) in stones]
def load(m):
    url = next(d["url"] for d in stones[m]["downloads"]["chrome-headless-shell"] if d["platform"] == "mac-x64")
    sh(f"curl -sf {url} -o /tmp/{m}.zip && ditto -xk /tmp/{m}.zip {T}/v{m} && chmod -R a+rX {T}/v{m}", 200)
    return m
with ThreadPoolExecutor(4) as pool: list(pool.map(load, want))
S = lambda m: next(p for p in (T / f"v{m}").rglob("chrome-headless-shell") if p.is_file())
count = 0
def one(name, prog, flags, url="data:text/html,<title>x</title><h1>Some words</h1>", user="persistence-sandbox"):
    d = T / ("d-" + name.replace(" ", "_").replace("/", "_")[:60]); sh(f"rm -rf {d}; mkdir {d}; chmod 777 {d}")
    t = time.monotonic()
    out = sh(f"cd {d}; sudo -n -u {user} env HOME={d} TMPDIR={d} '{prog}' --no-sandbox --user-data-dir={d}/p {flags} --screenshot={d}/x.png '{url}' 2>&1", 25)
    size = (d / "x.png").stat().st_size if (d / "x.png").exists() else 0
    print(f"{'GOOD' if size else 'BAD '} {time.monotonic()-t:5.1f}s {size:6d} {name} :: {'' if size else out.strip()[-160:]!r}", flush=True)
    return out
print("--- versions, as the AI's account"); 
for m in want: one(f"v{m}", S(m), "--headless --disable-gpu")
print("--- newest, as the owner"); one("owner", S(newest), "--headless --disable-gpu", user="runner")
print("--- flags")
for f in ("", "--headless", "--headless --disable-gpu --screen-info={1280x800}", "--headless --disable-gpu --screen-info={0,0,1280x800}", "--headless --disable-gpu --in-process-gpu", "--headless --disable-gpu --disable-gpu-compositing",
          "--headless --disable-gpu --disable-gpu-vsync --disable-frame-rate-limit", "--headless --disable-gpu --disable-software-rasterizer", "--headless --use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader",
          "--headless --disable-gpu --force-device-scale-factor=1", "--headless --disable-gpu --disable-features=CADisplayLink,CADisplayLinkInBrowser,ScreenCaptureKitMac,CVDisplayLinkBeginFrameSource", "--headless --disable-gpu --disable-extensions --disable-background-networking --disable-component-update --disable-sync --no-first-run",
          "--headless --disable-gpu --use-mock-keychain --password-store=basic", "--headless --disable-gpu --disable-crash-reporter --disable-breakpad --disable-crashpad-for-testing"):
    one("f " + f, S(newest), f)
out = one("log", S(newest), "--headless --disable-gpu --enable-logging=stderr --v=1"); print(out[-3500:])
print("--- lldb"); d = T / "lldb"; sh(f"mkdir -p {d}; chmod 777 {d}")
print(sh(f"cd {d}; sudo -u persistence-sandbox env HOME={d} TMPDIR={d} true; sudo env HOME={d} TMPDIR={d} lldb -b -o 'process launch -- --headless --no-sandbox --disable-gpu --user-data-dir={d}/p --screenshot={d}/x.png about:blank' -o 'bt' -o 'disassemble -s $pc-40 -e $pc+8' -o 'quit' {S(newest)} 2>&1 | tail -70", 120))
print("--- Firefox")
for f in ("--headless",):
    d = T / "ff"; sh(f"mkdir -p {d}/p; chmod -R 777 {d}"); t = time.monotonic()
    print(sh(f"cd {d}; sudo -u persistence-sandbox env HOME={d} TMPDIR={d} MOZ_HEADLESS=1 /Applications/Firefox.app/Contents/MacOS/firefox --headless --no-remote --profile {d}/p --screenshot {d}/x.png --window-size=1280,800 https://example.com/ 2>&1 | tail -15; ls -la {d}; defaults read /Applications/Firefox.app/Contents/Info CFBundleShortVersionString; du -sh /Applications/Firefox.app", 60), f"{time.monotonic()-t:.1f}s")
print("--- WebKit by pyobjc? ", sh("ls /Applications; ls /Applications/Safari.app/Contents/MacOS"))
