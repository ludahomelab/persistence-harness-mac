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
text = (ROOT / "macos/small/browser").read_text().replace("PROGRAMS = (", f"PROGRAMS = (\n    {str(prog)!r},")
text = text.replace('"--password-store=basic",', '"--password-store=basic", "--disable-crash-reporter", "--disable-breakpad", *os.environ.get("MORE_FLAGS", "").split(),')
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
print("==== wide"); wide = [place_rule, "(allow mach*)(allow ipc*)(allow iokit*)(allow user-preference-read)(allow file-read*)(allow sysctl*)"]
for flags in ("", "--in-process-gpu", "--single-process"): tried(wide, flags, True)
rules, seen = [place_rule, "(allow file-map-executable)"], set()
for turn in range(9):
    print("==== turn", turn, len(rules)); good = tried(rules, "", True)
    if good: break
    time.sleep(2)
    log = subprocess.run(["sudo", "log", "show", "--last", "45s", "--style", "compact", "--predicate", 'eventMessage CONTAINS "deny(1)"'], capture_output=True, text=True).stdout
    new = 0
    for who, op, target in re.findall(r"Sandbox: ([^(]+)\(\d+\) deny\(1\) (\S+) ?(.*)", log):
        if "headless" not in who: continue
        key = (op, re.sub(r"\d+$", "N", target.strip()))
        if key in seen: continue
        seen.add(key); r = rule(op, target.strip()); print("  denied", op, target.strip()[:160], "->", bool(r))
        if r: rules.append(r); new += 1
    if not new: print("nothing new"); break
if good:
    for r in list(rules[1:]):
        less = [x for x in rules if x != r]
        if tried(less): rules = less
        if time.monotonic() > 900 + T0 if "T0" in globals() else False: break
    print("==== LEAST"); print("\n".join(rules)); tried(rules, "", True)
