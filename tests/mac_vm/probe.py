import os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def sh(c, n=60):
    try: return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=n).stdout
    except subprocess.TimeoutExpired as e: return "TIMEOUT " + (e.stdout or b"").decode(errors="replace")[-1500:]
U = "persistence-sandbox"; H = Path("/Users/Shared/ph-test/c"); H.mkdir(parents=True); os.chmod(H.parent, 0o755); os.chmod(H, 0o777); PY = os.path.realpath(sys.executable)
print(sh(f"""U=$(curl -s https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json | python3 -c "import json,sys;print([x['url'] for x in json.load(sys.stdin)['channels']['Stable']['downloads']['chrome-headless-shell'] if x['platform']=='mac-x64'][0])"); curl -s $U -o /tmp/h.zip; ditto -xk /tmp/h.zip {H}/z; chmod -R a+rX {H}/z; ls {H}/z/*"""))
P = next(p for p in H.rglob("chrome-headless-shell") if p.is_file())
def chrome(name, env="", flags=""):
    d = H / name.replace(" ", "-"); sh(f"sudo -u {U} mkdir -p {d}")
    t = time.monotonic(); out = sh(f"cd {d}; sudo -u {U} env HOME={d} TMPDIR={d} {env.replace('DIR', str(d))} {P} --headless --no-sandbox --disable-gpu {flags} --user-data-dir={d}/p --screenshot={d}/x.png 'data:text/html,<h1>Some words</h1>' 2>&1", 30)
    size = (d / "x.png").stat().st_size if (d / "x.png").exists() else 0
    print("GOOD" if size else "BAD ", f"{time.monotonic()-t:.1f}s", name, size, "" if size else out[-200:].replace("\n", " | "), flush=True)
def fire(name, env=""):
    d = H / name.replace(" ", "-"); sh(f"sudo -u {U} mkdir -p {d}; cp {ROOT}/tests/mac_vm/ff.py /tmp/ff.py; chmod a+r /tmp/ff.py")
    print(name, "::", sh(f"cd {d}; sudo -u {U} env {env} {PY} -I /tmp/ff.py /Applications/Firefox.app/Contents/MacOS/firefox {d}", 120).replace("\n", " | ")[-900:], flush=True); sh(f"sudo pkill -9 -u {U}")
chrome("plain"); chrome("fixed home", "CFFIXED_USER_HOME=DIR")
fire("ff fixed"); fire("ff fixed again")
home = H / "home"; sh(f"sudo -u {U} mkdir {home}; sudo dscl . -change /Users/{U} NFSHomeDirectory /var/empty {home}; dscacheutil -flushcache; sleep 1")
print(sh(f"dscl . -read /Users/{U} NFSHomeDirectory; sudo -u {U} {PY} -c 'import os;print(os.path.expanduser(\"~{U}\"))'"))
chrome("real home"); chrome("real home 2", "", "--in-process-gpu"); fire("ff real home", "NOFIX=1")
d = H / "l"; sh(f"sudo -u {U} mkdir {d}")
print(sh(f"""cd {d}; (sleep 25; sudo -u {U} env HOME={d} TMPDIR={d} {P} --headless --no-sandbox --disable-gpu --in-process-gpu --user-data-dir={d}/p --screenshot={d}/x.png about:blank >/dev/null 2>&1) &
sudo perl -e 'alarm 70; exec @ARGV' lldb -b -o 'process attach --name chrome-headless-shell --waitfor' -o 'process handle SIGILL -s true -p false' -o c -o 'bt 25' -o 'register read rip' -o 'disassemble -s $pc-60 -e $pc+4' -o kill -o quit 2>&1 | tail -60""", 100))
