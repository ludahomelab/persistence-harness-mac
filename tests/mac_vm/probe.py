import os, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT)]
H = Path("/Users/Shared/ph-test/run"); H.mkdir(parents=True, exist_ok=True); os.chmod(H.parent, 0o711); os.chmod(H, 0o711)
os.environ["PERSISTENCE_SUPPORT"] = str(H)
from harness import sandbox_world as w
life = H / "life"; life.mkdir(mode=0o700)
box = w.Box(life, life / "sandbox" / "world"); box.open()
def go(c, n=150):
    done = w.SandboxShell(box).run(c, n, login=False); print("==", c, "| exit", done.exit_code, "\n", done.output[-1800:], flush=True)
go("which -a python3; python3 -VV; python3 -m pip --version; env | grep -i pip; python3 -m pip config list")
B = "export PIP_BREAK_SYSTEM_PACKAGES=1; "
go(B + "python3 -m pip install cowsay 2>&1")
go(B + "python3 -m pip download -v --no-deps -d /tmp/d cowsay 2>&1 | head -60")
go(B + "python3 -m pip install --use-deprecated=legacy-certs cowsay 2>&1; cowsay -t moo")
go("curl -sSm20 -o /dev/null -w '%{http_code}\\n' https://pypi.org/simple/cowsay/; python3 -c \"import urllib.request as u;print(u.urlopen('https://pypi.org/simple/cowsay/').status)\"")
box.close()
