import json, os, re, subprocess, sys, time, urllib.request, zipfile, io
from pathlib import Path
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]
from harness import sandbox_world
from PIL import Image
sh = lambda c: print(subprocess.run(c, shell=True, capture_output=True, text=True, errors="replace").stdout[-3000:], flush=True)
arch = "mac-arm64" if os.uname().machine == "arm64" else "mac-x64"
chan = json.load(urllib.request.urlopen("https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json"))["channels"]["Stable"]
url = next(d["url"] for d in chan["downloads"]["chrome-headless-shell"] if d["platform"] == arch)
print(chan["version"], url)
data = subprocess.run(["curl", "-sf", url], capture_output=True).stdout; print("bytes", len(data))
place = Path("/Users/Shared/ph-test/shell"); place.mkdir(parents=True, exist_ok=True)
subprocess.run(["ditto", "-xk", "-", str(place)], input=data) if False else (Path("/tmp/hs.zip").write_bytes(data), subprocess.run(["ditto", "-xk", "/tmp/hs.zip", str(place)]))
prog = next(place.rglob("chrome-headless-shell")); prog = prog if prog.is_file() else next(p for p in place.rglob("chrome-headless-shell") if p.is_file())
sh(f"du -sh {place}; ls -la {prog.parent}; codesign -dvv {prog} 2>&1; vtool -show-build {prog} | head; otool -L {prog}")
sh(f"chmod -R a+rX /Users/Shared/ph-test/shell; chmod 711 /Users/Shared/ph-test")
life = Path("/Users/Shared/ph-test/probe/life"); (life/"data"/"control").mkdir(parents=True); (life/"world").mkdir()
os.chmod("/Users/Shared/ph-test/probe", 0o711)
shell = sandbox_world.sandbox_world(SimpleNamespace(data_dir=life/"data", world_dir=life/"world", shown_timezone="local", search_sites=())).shell
shell.run("true", 30)
base = shell.box.profile
small = life / "sandbox" / "bin"
text = (ROOT / "macos/small/browser").read_text().replace("program = found[-1] if found else None", f"program = {str(prog)!r}")
text = text.replace('"--password-store=basic",', '"--password-store=basic", *os.environ.get("MORE_FLAGS", "").split(),')
(small / "browser").write_text(f"#!{os.path.realpath(sys.executable)} -I\n" + text); (small / "browser").chmod(0o755)
PAGE = "data:text/html,<title>one</title><input id=a style=position:absolute;left:0;top:0;width:300px;height:40px><button style=position:absolute;left:0;top:100px;width:300px;height:60px onclick=\"document.title=a.value\">set</button><h1 style=margin-top:200px>Some words to see</h1>"
def tried(rules, flags="", say=False):
    shell.box.profile = base + "\n".join(rules)
    t = time.monotonic()
    try:
        d = shell.run(f"export MORE_FLAGS='{flags}'; rm -rf ~/.browser /tmp/p.png; browser open '{PAGE}' && browser click 100 20 && browser type Bye && browser click 100 130 && browser where | tail -1 && browser picture /tmp/p.png; browser open https://example.com/ && browser where; browser close; tail -c 900 ~/.browser/said.txt", 40)
        out = d.output
    except Exception as e: out = repr(e)
    pic = life / "sandbox/workspace/tmp/p.png"; dark = 0
    subprocess.run(["sudo", "chmod", "a+r", str(pic)], capture_output=True)
    try:
        im = Image.open(pic).convert("L"); dark = sum(im.crop((0, 200, 600, 300)).histogram()[:100])
    except Exception as e: dark = -1
    good = "Bye" in out and "Example Domain" in out and dark > 200
    subprocess.run(["sudo", "pkill", "-9", "-u", "persistence-sandbox"], capture_output=True)
    if say or not good: print("GOOD" if good else "BAD", f"{time.monotonic()-t:.1f}s dark={dark}", flags, out[-700:].replace("\n", " | "), flush=True)
    return good
def rule(op, target):
    q = json.dumps(target); num = re.search(r"\.\d+$", target)
    name = f'(global-name-regex #"^{re.escape(target[:num.start()])}\\.[0-9]+$")' if num else f"(global-name {q})"
    if op in ("mach-lookup", "mach-register"): return f"(allow {op} {name})"
    if op.startswith("file-read") : return f"(allow file-read* (literal {q}))"
    if op.startswith("iokit-open"): return f"(allow iokit-open (iokit-user-client-class {q}))"
    if op == "user-preference-read": return f"(allow user-preference-read (preference-domain {q}))"
    if op.startswith("ipc-posix-shm"): return f"(allow ipc-posix-shm* (ipc-posix-name {q}))"
    if op.startswith("sysctl"): return f"(allow {op.split()[0]} (sysctl-name {q}))"
    return None
place_rule = f'(allow file-read* (subpath "{place}"))'
T0 = time.monotonic()
import resource
sh("for a in 0; do sudo -u persistence-sandbox getconf DARWIN_USER_CACHE_DIR; sudo -u persistence-sandbox getconf DARWIN_USER_TEMP_DIR; done")
own = subprocess.run(["sudo", "-u", "persistence-sandbox", "getconf", "DARWIN_USER_CACHE_DIR"], capture_output=True, text=True).stdout.strip().rstrip("/")
own = str(Path(os.path.realpath(own)).parent) if own else "/nonexistent"
print("own folders", own)
home = life / "sandbox/workspace/home"
print("==== without any sandbox, as the AI's account, one picture")
sh(f"cd /tmp; for f in '' '--in-process-gpu'; do sudo -u persistence-sandbox env HOME={home} {prog} --no-sandbox --disable-gpu $f --user-data-dir={home}/.b1 --screenshot=/Users/Shared/ph-test/probe/life/sandbox/workspace/tmp/x.png 'data:text/html,<h1>x</h1>' 2>&1 | tail -12; ls -la /Users/Shared/ph-test/probe/life/sandbox/workspace/tmp/; done; sudo rm -f /Users/Shared/ph-test/probe/life/sandbox/workspace/tmp/x.png")
netrules = base[base.index("(deny network*)"):]
def whole(text, name, flags=""):
    shell.box.profile = text
    global base
    keep, base = base, text
    try: print("==", name); return tried([], flags, True)
    finally: base = keep
mine = " ".join(re.findall(r'\(subpath "[^"]*workspace[^"]*"\)|\(subpath "[^"]*world"\)', base))
W = f'(allow file-write* (subpath {json.dumps(own)}))'
ok = {}
ok["default"] = whole("(version 1)(allow default)", "allow default")
ok["net"] = whole("(version 1)(allow default)" + netrules, "allow default, our network")
ok["write"] = whole("(version 1)(allow default)(deny file-write*)(allow file-write* " + mine + ')(allow file-write* (literal "/dev/null"))' + netrules, "and only our writes")
ok["write+own"] = whole("(version 1)(allow default)(deny file-write*)(allow file-write* " + mine + ')(allow file-write* (literal "/dev/null"))' + W + netrules, "and its own cache folders")
CLASSES = [place_rule, "(allow mach*)", "(allow ipc*)", "(allow iokit*)", "(allow user-preference*)", "(allow file-read*)", "(allow sysctl*)", W, "(allow hid-control)", "(allow file-issue-extension)", "(allow system*)", "(allow process*)", "(allow distributed-notification-post)", "(allow appleevent-send)", "(allow lsopen)"]
usable = []
for c in CLASSES:
    d = subprocess.run(["sandbox-exec", "-p", "(version 1)(allow default)" + c, "/usr/bin/true"], capture_output=True, text=True)
    if d.returncode: print("not a rule here:", c, d.stderr[:100])
    else: usable.append(c)
CLASSES = usable
print("==== all classes"); good = tried(CLASSES, "", True)
def denied():
    time.sleep(1.5)
    log = subprocess.run(["sudo", "log", "show", "--last", "20s", "--style", "compact", "--predicate", 'eventMessage CONTAINS "deny(1)"'], capture_output=True, text=True).stdout
    got = {}
    for who, op, target in re.findall(r"Sandbox: ([^(]+)\(\d+\) deny\(1\) (\S+) ?(.*)", log):
        if "headless" in who: got[(op, re.sub(r"\d+$", "N", target.strip()))] = target.strip()
    return got
if good:
    rules = list(CLASSES)
    for c in CLASSES[1:]:
        less = [x for x in rules if x != c]
        if tried(less): rules = less; print("not needed:", c, flush=True); continue
        extra = []
        for turn in range(4):
            before = len(extra)
            for (op, _), target in denied().items():
                r = rule(op, target)
                if r and r not in extra and r not in less and c.split()[1].rstrip("*)").split("-")[0] in r: extra.append(r)
            if tried(less + extra): break
            if len(extra) == before: extra = None; break
        else: extra = None
        if extra is None: print("needed whole:", c, flush=True); continue
        for r in list(extra):
            if time.monotonic() - T0 > 800: break
            fewer = [x for x in extra if x != r]
            if tried(less + fewer): extra = fewer
        print("instead of", c, extra, flush=True); rules = less + extra
        if time.monotonic() - T0 > 900: print("out of time"); break
    print("==== LEAST"); print("\n".join(rules)); tried(rules, "", True)
