import json, os, re, subprocess, sys, time
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT)]
from harness import sandbox_world
def sh(c, n=60):
    try: return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=n).stdout
    except subprocess.TimeoutExpired as e: return "TIMEOUT " + (e.stdout or b"").decode(errors="replace")[-1500:]
FF = "/Applications/Firefox.app"; PROG = FF + "/Contents/MacOS/firefox"; PY = os.path.realpath(sys.executable)
life = Path("/Users/Shared/ph-test/probe/life"); (life/"data"/"control").mkdir(parents=True); (life/"world").mkdir()
os.chmod("/Users/Shared/ph-test", 0o711); os.chmod("/Users/Shared/ph-test/probe", 0o711)
shell = sandbox_world.sandbox_world(SimpleNamespace(data_dir=life/"data", world_dir=life/"world", shown_timezone="local", search_sites=())).shell
shell.run("mkdir -p ~/w", 30); base = shell.box.profile; home = str(life/"sandbox/workspace/home")
(life/"sandbox/bin/ff.py").write_text((ROOT/"tests/mac_vm/ff.py").read_text())
script = life/"sandbox/bin/ff.py"; os.chmod(script, 0o755)
kill = lambda: sh("sudo pkill -9 -u persistence-sandbox")
print("=== Firefox as the AI's account, no sandbox"); 
print(sh(f"cp {ROOT}/tests/mac_vm/ff.py /tmp/ff.py; chmod a+r /tmp/ff.py; cd /tmp; sudo -u persistence-sandbox mkdir -p {home}/n; sudo -u persistence-sandbox {PY} -I /tmp/ff.py {PROG} {home}/n", 70), flush=True); kill()
DOOR = "".join(f'(allow {a} ({w} ip "localhost:47833"))' for a, w in (("network-bind", "local"), ("network-inbound", "local"), ("network-outbound", "remote")))
def tried(profile, say=False):
    shell.box.profile = profile
    try: out = shell.run(f"{PY} -I {script} {PROG} ~/w {sandbox_world.PROXY_PORT}", 60).output
    except Exception as e: out = repr(e)
    kill(); good = "GOOD" in out
    if say or not good: print("   ", out[-700:].replace("\n", " | "), flush=True)
    return good
net = base[base.index("(deny network*)"):] + DOOR
app = f'(allow file-read* (subpath "{FF}"))'
own = os.path.dirname(os.path.realpath(sh("sudo -u persistence-sandbox getconf DARWIN_USER_CACHE_DIR").strip().rstrip("/") or "/x/y"))
print("own", own); W = f'(allow file-write* (subpath {json.dumps(own)}))'
print("=== allow default"); a = tried("(version 1)(allow default)", True)
print("=== allow default, our network"); b = tried("(version 1)(allow default)" + net, True)
CLASSES = [app, DOOR, "(allow mach*)", "(allow ipc*)", "(allow iokit*)", "(allow user-preference*)", "(allow file-read*)", "(allow sysctl*)", W, "(allow file-issue-extension)", "(allow system*)", "(allow process*)", "(allow hid-control)"]
CLASSES = [c for c in CLASSES if subprocess.run(["sandbox-exec", "-p", "(version 1)(allow default)" + c, "/usr/bin/true"], capture_output=True).returncode == 0]
print("=== all classes", len(CLASSES)); good = tried(base + "".join(CLASSES), True)
print("=== only the app and the door"); least = tried(base + app + DOOR, True)
def rule(op, target):
    q = json.dumps(target); num = re.search(r"\d+$", target); esc = re.escape(target[:num.start()]) if num else ""
    name = f'(global-name-regex #"^{esc}[0-9]+$")' if num else f"(global-name {q})"
    if op in ("mach-lookup", "mach-register"): return f"(allow {op} {name})"
    if op.startswith("file-read"): return f"(allow file-read* (literal {q}))"
    if op.startswith("iokit-open"): return f"(allow iokit-open (iokit-user-client-class {q}))"
    if op == "user-preference-read": return f"(allow user-preference-read (preference-domain {q}))"
    if op.startswith("ipc-posix-shm"): return f"(allow ipc-posix-shm* (ipc-posix-name {q}))"
def denied():
    time.sleep(1.5); got = {}
    log = sh("sudo log show --last 25s --style compact --predicate 'eventMessage CONTAINS \"deny(1)\"'")
    for who, op, target in re.findall(r"Sandbox: ([^(]+)\(\d+\) deny\(1\) (\S+) ?(.*)", log):
        if re.search("firefox|plugin|MediaPlugin|gpu", who, re.I): got[(op, re.sub(r"\d+$", "N", target.strip()))] = target.strip()
    return got
T0 = time.monotonic()
if good:
    rules = list(CLASSES)
    for c in CLASSES[2:]:
        less = [x for x in rules if x != c]
        if least or tried(base + "".join(less)): rules = less; print("not needed:", c, flush=True); continue
        extra = []
        for turn in range(5):
            n = len(extra)
            for (op, _), target in denied().items():
                r = rule(op, target)
                if r and r not in extra + less and c.split()[1].rstrip("*)").split("-")[0] in r: extra.append(r)
            if tried(base + "".join(less + extra)): break
            if len(extra) == n: extra = None; break
        else: extra = None
        if extra is None: print("needed whole:", c, flush=True); continue
        for r in list(extra):
            if time.monotonic() - T0 > 600: break
            fewer = [x for x in extra if x != r]
            if tried(base + "".join(less + fewer)): extra = fewer
        print("instead of", c, *extra, sep="\n   ", flush=True); rules = less + extra
        if time.monotonic() - T0 > 700: print("out of time"); break
    print("==== LEAST"); print("\n".join(rules)); tried(base + "".join(rules), True)
print("=== Chrome's fault"); H = "/Users/Shared/ph-test/c"
print(sh(f"""mkdir -p {H}; chmod 777 {H}; U=$(curl -s https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json | python3 -c "import json,sys;print([x['url'] for x in json.load(sys.stdin)['channels']['Stable']['downloads']['chrome-headless-shell'] if x['platform']=='mac-x64'][0])"); curl -s $U -o /tmp/h.zip; ditto -xk /tmp/h.zip {H}/z; chmod -R a+rX {H}/z; P=$(ls {H}/z/*/chrome-headless-shell); cd {H}
(sleep 6; sudo -u persistence-sandbox env HOME={H} TMPDIR={H} $P --headless --no-sandbox --disable-gpu --in-process-gpu --user-data-dir={H}/p --screenshot={H}/x.png about:blank >/dev/null 2>&1) &
sudo perl -e 'alarm 60; exec @ARGV' lldb -b -o 'process attach --name chrome-headless-shell --waitfor' -o 'process handle SIGILL -s true -p false' -o c -o 'bt 25' -o 'register read rip' -o 'disassemble -s $pc-60 -e $pc+4' -o kill -o quit 2>&1 | tail -70""", 120))
