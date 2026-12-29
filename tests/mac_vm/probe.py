import faulthandler, os, sys, threading, time, unittest, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT), str(ROOT / "tests" / "mac_vm")]
from ui import lessons
old = lessons.Lessons.interrupt if hasattr(lessons, "Lessons") else None
cls = next(c for c in vars(lessons).values() if isinstance(c, type) and "interrupt" in vars(c))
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
r = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(["test_training_lessons.OnThePage.test_stopped_and_gone_on_with", "test_training_lessons.OnThePage.test_a_start_ends_it_first"]))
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
key = signing.new(); print(len(key), len(signing.sign(key, bytes(32))))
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
