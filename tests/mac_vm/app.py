"""The app as its owner uses it, on a real Mac: installed, opened by its icon, a model added on the page, a
run made, started, stopped, stopped at once, and the program quit from the menu bar. With a made-up
model at this Mac's own address in its network.

    python tests/mac_vm/app.py <empty test folder> <folder for pictures>

The folder is the program's data folder for this test (PERSISTENCE_SUPPORT). Not for a Mac on which the
program is really used: it opens and closes the app."""

import json
import os
import plistlib
import re
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "mac_vm")]

import model_server  # noqa: E402
from page import Page  # noqa: E402

from harness import sandbox_world  # noqa: E402

FAILED = []


def check(what: str, good, seen: object = "") -> bool:
    print(("ok      " if good else "FAILED  ") + what + ("" if good else f"\n        {str(seen)[-2500:]}"), flush=True)
    if not good:
        FAILED.append(what)
    return bool(good)


def until(find, seconds: float = 30, step: float = 0.25):
    end = time.monotonic() + seconds
    while True:
        try:
            if found := find():
                return found
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if time.monotonic() > end:
            return None
        time.sleep(step)


def tell(*command, seconds: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run([str(one) for one in command], cwd=ROOT, text=True, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds, errors="replace")  # fmt: skip


def main() -> int:
    data, pictures = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
    pictures.mkdir(parents=True, exist_ok=True)
    os.environ["PERSISTENCE_SUPPORT"] = str(data)
    menu = (sys.executable, "-m", "macos.menu")

    def picture(name: str) -> None:
        tell("/usr/sbin/screencapture", "-x", pictures / f"{name}.png", seconds=30)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("1.1.1.1", 53))
        here = s.getsockname()[0]
    server = model_server.serve(0, "0.0.0.0")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    mind, url = server.mind, f"http://{here}:{server.server_port}/v1"

    def steps(*new) -> None:
        with mind.lock:
            mind.steps, mind.at, mind.log = list(new), 0, []

    def shell(command: str) -> dict:
        return {"tool": "shell", "input": {"command": command}}

    def heard(word: str):
        return next((row["last"] for row in list(mind.log) if word in row["last"]), None)

    # ---- the installer and the icon -----------------------------------------------------------------
    done = tell(ROOT / "macos" / "install.sh", "--no-open")
    if not check("the installer", done.returncode == 0 and "Installed: " in done.stdout, done.stdout):
        return 1
    app = Path(done.stdout.split("Installed: ")[1].splitlines()[0])
    check("its app is there, with a picture", (app / "Contents" / "Resources" / "icon.icns").is_file(), app)
    check("once more changes nothing", tell(ROOT / "macos" / "install.sh", "--no-open").returncode == 0)

    began = time.monotonic()
    tell("/usr/bin/open", app)
    file = data / "host" / "host.json"
    # (a program that was closed leaves its file behind, marked as ended: that one has an old key)
    first = until(lambda: not (n := json.loads(file.read_text())).get("ended") and n, 90)
    if not check("a double-click starts the program", first, tell(*menu, "--state").stdout):
        print(tell("/bin/bash", "-c", f"tail -50 {data}/logs/*.log; log show --last 3m --predicate 'process == \"Python\"' --style compact | tail -30").stdout)
        return 1
    print(f"        after {time.monotonic() - began:.0f} s")
    page = Page(data)
    status, text = until(lambda: (n := page.enter())[0] == 200 and "window-run" in n[1] and n, 60) or page.enter()
    check("the page is there", status == 200 and page.token, text[:500])
    browser = until(lambda: tell("/usr/bin/pgrep", "-x", "Safari|Google Chrome|firefox").stdout.strip(), 40)
    check("a browser came up with it", browser)
    time.sleep(6)
    picture("1-first-page")
    check("the icon says how it stands", "no run is open" in tell(*menu, "--state").stdout.lower(), tell(*menu, "--state").stdout)

    icons = lambda: tell("/usr/bin/pgrep", "-f", "macos[.]menu").stdout.split()  # noqa: E731
    before = icons()
    tell("/usr/bin/open", app)
    time.sleep(4)
    tell("/usr/bin/open", "-n", app)  # (even when a new one is asked for)
    time.sleep(6)
    check("opened again it is the same program, not a second one",
          (json.loads(file.read_text())["pid"], icons()) == (first["pid"], before), (first["pid"], file.read_text()[:60], before, icons()))  # fmt: skip

    # ---- who may speak to it, and its words -----------------------------------------------------------
    front = tell("/usr/bin/sudo", "-n", "/usr/bin/curl", "-sm5", "-o", "/dev/null", "-w", "%{http_code}", f"http://127.0.0.1:{page.port}/")
    check("another account of this Mac gets no answer", front.stdout.endswith("000"), front.stdout)
    left = {name: re.findall(r".{0,40}(?:\bPC\b|PowerShell|beside the clock|Start menu).{0,40}", said) for name, said in
            {"page": text, **{n: page.ask("GET", f"/static/{n}", None, page._heads())[2].decode() for n in
                              ("settings.js", "power.js", "remote.js", "storage.js", "app.js", "models.js", "run.js", "whole.js")}}.items()}  # fmt: skip
    check("the page speaks of a Mac", not any(left.values()), {n: v for n, v in left.items() if v})
    for path in ("/api/app", "/api/remote", "/api/devices", "/api/notices", "/api/storage", "/api/app/backups", "/api/peer", "/api/runs"):
        status, said = page.get(path)
        check(f"the page's {path}", status == 200, (status, said))
    status, said = page.get("/api/app")
    check("nothing is missing after the installer", said.get("repair") == [], said)
    for wanted in (True, False):
        status, said = page.post("/api/app", {"start_with_windows": wanted})
        entry = Path.home() / "Library" / "LaunchAgents" / "local.persistence-harness.login.plist"
        check(f"open at login: {wanted}", status == 200 and said["start_with_windows"] is wanted and entry.exists() is wanted, said)
        if wanted:
            check("at login it opens hidden, and no run", plistlib.loads(entry.read_bytes())["ProgramArguments"][-1] == "--hidden")

    # ---- the window to choose a folder ------------------------------------------------------------------
    # (once by itself, for what macOS says about it: a window with a fault stands there as well)
    alone = subprocess.Popen([sys.executable, ROOT / "macos" / "choose_folder.py", "A test"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    time.sleep(4)
    stayed = alone.poll() is None
    alone.terminate()
    said = alone.communicate()[1]
    check("the window to choose a folder has no fault", stayed and not any(word in said for word in ("expecting void", "ValueError", "Traceback")), said[-1500:])
    answer = []
    asking = threading.Thread(target=lambda: answer.append(page.post("/api/models/choose")), daemon=True)
    asking.start()
    chooser = until(lambda: tell("/usr/bin/pgrep", "-f", "choose_folder[.]py").stdout.split(), 20)
    time.sleep(4)
    picture("2-choose-a-folder")
    check("the window to choose a folder is open", chooser and asking.is_alive(), answer)
    for one in chooser or ():
        tell("/bin/kill", one)
    asking.join(20)

    def saved(what: str) -> None:
        """As "Checkpoint" on the page does it, until it says how it ended."""
        status, began = page.post("/api/checkpoints", {"run_id": page.get("/api/checkpoints")[1].get("run_id"), "name": what})
        ended = until(lambda: "work" in (n := page.get("/api/checkpoints")[1]) and not n["work"] and n, 180) or {}
        good = status in (200, 201, 202) and (not began.get("work") or (ended.get("result") or {}).get("ok"))
        check(what, good and what in json.dumps(ended), (status, began, json.dumps(ended)[-1500:]))

    # ---- a model and a run, from the page -----------------------------------------------------------------
    before = [row["id"] for row in page.get("/api/models/list")[1]["models"]]  # (of an earlier test in this folder: its server is gone)
    status, said = page.post("/api/models/server", {"url": url, "key": "", "model": "", "context": None})
    done = until(lambda: (n := page.get("/api/models/list")[1]["server"])["state"] in ("done", "failed") and n, 180)
    check("a model server in the network is tested and taken into the list", done and done["state"] == "done", (status, said, done))
    status, listed = page.get("/api/models/list")
    check("the page says that no model runs here by itself", listed.get("no_engine"), listed)
    print("        models:", [row.get("name") for row in listed.get("models", listed.get("entries", []))])
    model = next((row for row in listed["models"] if row["id"] not in before), {})
    status, said = page.post("/api/runs/save", {"settings": {"name": "Made-up run", "own_computer": True, "model": {name: model.get(name) for name in ("id", "revision")}}})
    if not check("a run with an account of its own can be made", status == 200, (status, said)):
        return 1
    steps(shell("echo made-up-$((40+2)); id -un; echo kept > /memory/kept.txt"),
          shell(f"curl -sm9 -o /dev/null -w 'web %{{http_code}} ' https://example.com; curl -sm3 --noproxy '*' http://127.0.0.1:{page.port}/ || echo no page; "
                f"curl -sm9 {url}/models"), shell("sleep 200"))  # fmt: skip
    status, said = page.post("/api/runs/start", {"id": said["run"]["id"], "revision": said["revision"], "stop": None})
    check("it is started from the page", status in (200, 202), (status, said))
    one = until(lambda: heard("made-up-42"), 180)
    if not check("its AI works, as its own account", one and "persistence-sandbox" in one,
                 (one, page.get("/api/runs/start"), json.dumps(page.post("/api/power/start-progress"))[-1500:])):
        print(tell("/bin/bash", "-c", f"tail -40 {data}/logs/*.log {data}/storage/prepared/*/data/harness-log.txt {data}/storage/prepared/*/data/ALERT.txt").stdout)
    two = until(lambda: heard("web "), 60) or ""
    check("its AI reaches the web, and neither the page nor the model", "web 200 no page" in two and f"not allowed: {here}" in two, two)
    page.enter()
    state = until(lambda: "Made-up run" in (n := tell(*menu, "--state").stdout) and n, 30)
    check("the icon names the run at work", state and "not running" not in state, tell(*menu, "--state").stdout)
    awake = until(lambda: tell("/usr/bin/pgrep", "-lf", "caffeinate -i").stdout, 15)
    check("the Mac is kept awake for it", awake)
    picture("3-a-run-at-work")

    # ---- stops ------------------------------------------------------------------------------------------------
    quiet = lambda: not sandbox_world.programs() and not sandbox_world._proxies()  # noqa: E731
    done = tell(ROOT / "macos" / "stop.sh")
    check("Stop, as in the menu of the icon", done.returncode == 0 and quiet(), (done.stdout, sandbox_world.programs()))
    steps(shell("cat /memory/kept.txt; echo again-$((1+1))"), shell("sleep 200"))
    status, said = until(lambda: (n := page.post("/api/power/start"))[0] == 200 and n, 40, 2) or page.post("/api/power/start")
    again = until(lambda: heard("again-2"), 120)
    check("Start on the page, with its files", again and "kept" in again, (status, said, again))
    until(sandbox_world.programs)
    began = time.monotonic()
    status, said = page.post("/api/power/emergency")
    gone = until(quiet, 30)
    check("Emergency stop on the page", status == 200 and gone, (status, said, sandbox_world.programs()))
    print(f"        after {time.monotonic() - began:.1f} s")
    ended = until(lambda: (n := page.post("/api/power/emergency-progress")[1]).get("done") and n, 60)
    check("and it says that everything is stopped", ended and ended.get("ok"), json.dumps(ended)[-1200:])
    # (what its browser and it leave in its home folder must not stop a checkpoint)
    steps(shell("browser open https://example.com/ >/dev/null 2>&1; ln -s /usr/bin/true ~/a-link; echo after-$((2+3))"), shell("sleep 200"))
    until(lambda: page.post("/api/power/start")[0] == 200, 40, 2)
    check("Start after an emergency stop", until(lambda: heard("after-5"), 120), mind.log[-1:])
    saved("a checkpoint of the run at work")
    check("and it goes on working", until(lambda: page.get("/api/checkpoints")[0] == 200 and sandbox_world.programs(), 30))
    done = tell(ROOT / "macos" / "emergency-stop.sh")
    check("the emergency stop that is double-clicked", done.returncode == 0 and quiet(), done.stdout)

    # ---- what keeps a run safe --------------------------------------------------------------------------------------
    saved("a checkpoint of the stopped run")
    until(lambda: page.get("/api/backups")[1]["kept"], 30)
    status, said = page.post("/api/backups/verify")
    said = until(lambda: (n := page.get("/api/backups")[1]).get("checking_since") is None and n.get("check") and n, 180) or page.get("/api/backups")
    check("its newest backup is checked and good", type(said) is dict and said["check"]["outcome"] == "passed", (status, said))

    # ---- the background part, the icon and Quit -----------------------------------------------------------------
    steps(shell("echo later-$((3+3))"), shell("sleep 200"))
    until(lambda: page.post("/api/power/start")[0] == 200, 40, 2)
    until(lambda: heard("later-6"), 120)
    os.kill(first["pid"], 9)
    new = until(lambda: (n := json.loads(file.read_text()))["pid"] != first["pid"] and n, 90)
    check("a background part that is ended comes back by itself, at the same address",
          new and new["address"] == first["address"], (first["address"], new))  # fmt: skip
    check("the run went on meanwhile", sandbox_world.programs())
    check("an open page goes on", until(lambda: page.get("/api/app")[0] == 200, 60), page.get("/api/app"))
    picture("4-later")
    done = tell(*menu, "--quit")
    check("Quit stops the run and closes everything", done.returncode == 0 and "closed" in done.stdout and quiet(), done.stdout)
    check("nothing of it is left", until(lambda: not icons() and not tell("/usr/bin/pgrep", "-f", "app[.]host").stdout, 20), icons())
    tell("/usr/bin/open", app, "--args", "--hidden")
    check("hidden, as at login, it opens without a run", until(lambda: "Made-up run: " in tell(*menu, "--state").stdout, 60) and quiet(), tell(*menu, "--state").stdout)
    going = subprocess.Popen([*menu, "--quit"], cwd=ROOT, stdout=subprocess.DEVNULL)
    time.sleep(0.3)
    tell("/usr/bin/open", app)
    going.wait(90)
    time.sleep(5)
    tell("/usr/bin/open", app, "--args", "--hidden")
    check("opened in the moment in which it closes, it does not hang", until(lambda: "Made-up run: " in tell(*menu, "--state").stdout, 60), tell(*menu, "--state").stdout)
    check("uninstalling takes the app away and leaves the runs",
          tell(ROOT / "macos" / "uninstall.sh").returncode == 0 and not app.exists() and any((data / "storage" / "prepared").iterdir()))  # fmt: skip
    server.shutdown()
    secret = [p for p in data.rglob("*") if p.is_file() and p.suffix in (".log", ".txt") and b"/host/enter?ticket" in p.read_bytes()]
    check("no way into the page stands in a log", not secret, secret)
    print(f"{len(FAILED)} failed")
    return bool(FAILED)


if __name__ == "__main__":
    code = 1
    try:
        code = main()
    finally:
        subprocess.run([str(ROOT / "macos" / "emergency-stop.sh")], cwd=ROOT, stdout=subprocess.DEVNULL, check=False)
        subprocess.run([sys.executable, "-m", "macos.menu", "--quit"], cwd=ROOT, check=False)
    sys.exit(code)
