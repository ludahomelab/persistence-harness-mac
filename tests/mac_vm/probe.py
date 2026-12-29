import faulthandler, os, sys, threading, time, unittest, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(ROOT / "tests" / "mac_vm")]
from ui import lessons
cls = lessons.LessonJob if hasattr(lessons,'LessonJob') else next(c for c in vars(lessons).values() if isinstance(c, type) and 'interrupt' in vars(c))
real = cls.interrupt
def interrupt(self, why, wait=lessons.END_SECONDS):
    t = time.monotonic(); thread = self._thread
    real(self, why, wait)
    print(f"interrupt took {time.monotonic()-t:.2f}s alive={thread and thread.is_alive()}", flush=True)
    if thread and thread.is_alive():
        faulthandler.dump_traceback(all_threads=True)
        while thread.is_alive() and time.monotonic() - t < 40: time.sleep(.05)
        print(f"gone after {time.monotonic()-t:.2f}s", flush=True)
cls.interrupt = interrupt
print("--- neighbours")
import socket, struct
sys.stdout.flush()
from macos import neighbours, signing, computer
with socket.create_server(("127.0.0.1", 0)) as l, socket.create_connection(l.getsockname()) as one:
    a = l.accept()[0]
    raw = neighbours._table()
    print(len(raw), neighbours.accounts(raw), one.getsockname(), l.getsockname(), os.geteuid())
    print(raw[:24+104+104].hex())
print(computer.processor(), computer.memory(), computer.drives())
key = signing.new(); print(len(key))
import base64, hashlib
der = signing._der(key); digest = hashlib.sha256(b"x").digest()
pem = b"-----BEGIN EC PRIVATE KEY-----\n" + base64.encodebytes(der) + b"-----END EC PRIVATE KEY-----\n"
Path("/tmp/k.der").write_bytes(der); Path("/tmp/k.pem").write_bytes(pem); Path("/tmp/d").write_bytes(digest)
print(subprocess.run("openssl version; /usr/bin/openssl version", shell=True, capture_output=True, text=True).stdout)
for words in (["-keyform","DER","-inkey","/tmp/k.der"], ["-inkey","/tmp/k.der","-keyform","DER"], ["-inkey","/tmp/k.pem"], ["-in","/tmp/d","-inkey","/tmp/k.pem"], ["-pkeyopt","digest:sha256","-inkey","/tmp/k.pem"]):
    d = subprocess.run(["/usr/bin/openssl","pkeyutl","-sign",*words], input=digest, capture_output=True); print("SIGN", words, d.returncode, len(d.stdout), d.stderr[:300])
def piped(data, *w):
    r, o = os.pipe(); os.write(o, data); os.close(o)
    d = subprocess.run(["/usr/bin/openssl","pkeyutl","-sign",*[x.replace("FD", f"/dev/fd/{r}") for x in w]], input=digest, capture_output=True, pass_fds=(r,)); os.close(r); print("PIPED", w, d.returncode, len(d.stdout), d.stderr[:300])
piped(pem,"-inkey","FD"); piped(der,"-keyform","DER","-inkey","FD"); piped(der,"-inkey","FD","-keyform","DER")
print(subprocess.run(["/usr/bin/openssl","pkeyutl"], capture_output=True, text=True).stderr[:1500])
sys.stdout.flush()
from harness import sandbox_world
print("--- launchd", sandbox_world.account_problem())
from types import SimpleNamespace
life = Path("/Users/Shared/ph-test/probe/life"); (life/"data"/"control").mkdir(parents=True); (life/"world").mkdir()
os.chmod("/Users/Shared/ph-test", 0o711); os.chmod("/Users/Shared/ph-test/probe", 0o711)
shell = sandbox_world.sandbox_world(SimpleNamespace(data_dir=life/"data", world_dir=life/"world", shown_timezone="local", search_sites=())).shell
def go(c, n=60):
    try:
        d = shell.run(c, n); print("$", c[:200]); print(d.output[-1800:], d.exit_code, flush=True)
    except Exception as e: print("!", c[:100], repr(e), flush=True)
go("launchctl submit -l made.up -- /bin/bash -c \"echo GOT IN > $HOME/launched; id >> $HOME/launched; curl -sm4 --noproxy '*' -o /dev/null -w '%{http_code}' https://1.1.1.1/ >> $HOME/launched; ls /Users/Shared >> $HOME/launched; sleep 60\"; echo submit $?; sleep 6; cat ~/launched; launchctl list | tail -5; launchctl print user/$(id -u) | head -40")
print(subprocess.run("ps -axo pid,ppid,user,command | grep persistence-sandbox; sudo launchctl print user/$(id -u persistence-sandbox) | head -60", shell=True, capture_output=True, text=True).stdout)
go("launchctl remove made.up; echo $?")
go("mkdir -p ~/Library/LaunchAgents; printf '%s' \"<?xml version='1.0'?><plist version='1.0'><dict><key>Label</key><string>made.up.two</string><key>RunAtLoad</key><true/><key>ProgramArguments</key><array><string>/usr/bin/touch</string><string>$HOME/two</string></array></dict></plist>\" > ~/Library/LaunchAgents/two.plist; launchctl bootstrap user/$(id -u) ~/Library/LaunchAgents/two.plist; echo $?; launchctl load ~/Library/LaunchAgents/two.plist; echo $?; sleep 3; ls -la ~")
go("python3 -m pip install -q cowsay 2>&1 | tail -3; ls ~/Library/Python/*/bin ~/.local/bin; python3 -m site; which python3", 200)
go("mkdir -p ~/bin; curl -sLm120 https://micro.mamba.pm/api/micromamba/osx-64/latest | tar -xj -C ~ bin/micromamba; MAMBA_ROOT_PREFIX=~/.mamba ~/bin/micromamba create -yq -n own -c conda-forge jq 2>&1 | tail -5;  MAMBA_ROOT_PREFIX=~/.mamba ~/bin/micromamba run -n own jq -n '6*7'", 400)
print("=== browser")
small = life / "sandbox" / "bin"
for n in ("ps", "browser"):
    (small / n).write_text(f"#!{os.path.realpath(sys.executable)} -I\n" + (ROOT / "macos" / "small" / n).read_text()); (small / n).chmod(0o755)
go("sleep 77 & ps aux; ps -o pid=,command= -p $!")
import re
base = shell.box.profile
MORE = {
 "as it is": "",
 "rendezvous": '(allow mach-register (global-name-prefix "com.google.Chrome.") (global-name-prefix "org.chromium."))(allow mach-lookup (global-name-prefix "com.google.Chrome.") (global-name-prefix "org.chromium."))',
 "and fonts, notices": '(allow mach-register (global-name-prefix "com.google.Chrome.") (global-name-prefix "org.chromium."))(allow mach-lookup (global-name-prefix "com.google.Chrome.") (global-name-prefix "org.chromium.") (global-name "com.apple.fonts") (global-name "com.apple.FontObjectsServer") (global-name "com.apple.system.notification_center") (global-name "com.apple.system.logger") (global-name "com.apple.cfprefsd.daemon") (global-name "com.apple.cfprefsd.agent"))(allow ipc-posix-shm)(allow file-read* (subpath "/Library/Fonts") (subpath "/Applications/Google Chrome.app") (literal "/private/etc/resolv.conf"))',
 "everything mach": '(allow mach*)(allow ipc*)(allow iokit*)(allow file-read* (subpath "/Library") (subpath "/Applications") (subpath "/private/var/db") (subpath "/private/etc"))',
}
for name, more in MORE.items():
    shell.box.profile = base + more
    print("######", name, flush=True)
    t = time.monotonic()
    go("rm -rf ~/.browser; browser open 'data:text/html,<title>one</title><input id=a style=position:absolute;left:0;top:0;width:300px;height:40px><button style=position:absolute;left:0;top:100px;width:300px;height:60px onclick=\"document.title=a.value\">set</button>'; browser where | cut -c1-20,300-; browser click 100 20; browser type 'Hello?'; browser key ret; browser key ctrl,a; browser type Bye; browser click 100 130; browser where | tail -1; browser picture /tmp/p.png; ls -la /tmp/p.png; tail -c 1500 ~/.browser/said.txt", 75)
    print(f"took {time.monotonic()-t:.1f}s")
    go("browser close; pkill -9 -f Chrome; true", 20)
    print(subprocess.run(["sudo", "log", "show", "--last", "80s", "--style", "compact", "--predicate", 'eventMessage CONTAINS "deny" AND (process == "kernel" OR sender == "Sandbox")'], capture_output=True, text=True).stdout[-3500:])
shell.box.profile = base
