"""A whole run on this Mac with a made-up model, without the page: start, work, gentle stop, start
again, emergency stop, start again, the model's server away for a while, and the end of the harness by
force. It needs the AI's account and the parts (macos/install.sh --parts-only), and a few minutes. The
page and the app have a test of their own (app.py).

    python tests/mac_vm/made_up_life.py <empty or own test folder>

The folder gets a run of its own (PERSISTENCE_SUPPORT). No other run on this Mac may be at work."""

import json
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "mac_vm")]

import model_server  # noqa: E402

from harness import sandbox_world  # noqa: E402
from harness.life_folder import harness_running  # noqa: E402

KEY = "a-made-up-key-of-a-test"
FAILED = []


def check(what: str, good: bool, seen: object = "") -> None:
    print(("ok      " if good else "FAILED  ") + what + ("" if good else f"\n        {seen}"), flush=True)
    if not good:
        FAILED.append(what)


def wait(until, seconds: float = 25) -> bool:
    end = time.monotonic() + seconds
    while not until():
        if time.monotonic() > end:
            return False
        time.sleep(0.1)
    return True


def main() -> int:
    folder = Path(sys.argv[1]).resolve()
    life = folder / "life"
    # At this Mac's address in its network, as a model on another computer is reached.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("1.1.1.1", 53))
        here = s.getsockname()[0]
    server = model_server.serve(0, "0.0.0.0", context=65536, key=KEY)
    port, mind = server.server_port, server.mind

    def answering(one) -> None:
        threading.Thread(target=one.serve_forever, daemon=True).start()

    answering(server)
    env = {**os.environ, "PERSISTENCE_SUPPORT": str(folder), "PERSISTENCE_LIFE": str(life),
           "PERSISTENCE_BASE_URL": f"http://{here}:{port}/v1", "HARNESS_MODEL_API_KEY": KEY}  # fmt: skip
    os.environ["PERSISTENCE_SUPPORT"] = str(folder)

    def run(*command, seconds: int = 300) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(word) for word in command], cwd=ROOT, env=env, text=True, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds,
        )  # fmt: skip

    def python(*words) -> subprocess.CompletedProcess:
        return run(sys.executable, "-m", *words)

    def start() -> bool:
        with (folder / "logs" / "start.log").open("ab") as log:
            subprocess.Popen([sys.executable, "-m", "macos.start", "--life", str(life)], cwd=ROOT, env=env,
                             stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)  # fmt: skip
        return wait(works, 90)

    def emergency() -> subprocess.CompletedProcess:
        return run(ROOT / "macos" / "emergency-stop.sh")

    def steps(*new: dict) -> None:
        with mind.lock:
            mind.steps, mind.at, mind.log = list(new), 0, []

    def answers() -> str:
        return "\n".join(row["last"] for row in mind.log)

    def shell(command: str, timeout: int = 60) -> dict:
        return {"tool": "shell", "input": {"command": command, "timeout": timeout}}

    def works() -> bool:
        return harness_running(life / "data" / "harness.lock")

    def quiet() -> bool:
        return not works() and not sandbox_world.programs() and not sandbox_world._proxies()

    (folder / "logs").mkdir(exist_ok=True)
    (folder / "place.txt").write_text(f"machine=\nssh port=\nengine=\nmodel=\nembedding={folder}/embedding\nruns={folder}\n")
    life.mkdir(exist_ok=True)
    settings = life / "life.toml"
    done = python("harness.run", "--life", life, "--new")
    check("a new run", settings.is_file(), done.stdout)
    done = python("macos.local_server", "prepare", settings)
    check("its model, by its address in the network", done.returncode == 0 and "context 65536" in done.stdout, done.stdout)
    try:
        steps(
            shell("id -un; echo kept > /memory/a.txt; echo made > /tmp/b.txt; cat /memory/a.txt /tmp/b.txt"),
            {"tool": "notes_add", "input": {"text": "A note of the test.", "source": "saw"}},
            shell("nohup sleep 300 >/dev/null 2>&1 & echo in the background"),
            shell("curl -sm9 -o /dev/null -w '%{http_code}' https://example.com; "
                  f"curl -sm3 --noproxy '*' http://127.0.0.1:{port}/ || echo no page; curl -sm9 http://127.0.0.1:{port}/"),
            shell("sleep 0.5; echo last"),
        )
        check("start", start())
        check("the model works", wait(lambda: mind.at > 5, 180), mind.log)  # (a first start loads much)
        said = answers()
        check("commands run as the AI's account", "persistence-sandbox" in said, said[-3000:])
        check("its files are kept", "> kept\n> made" in said, said[-3000:])
        check("its note is kept", "A note of the test." in "".join(p.read_text() for p in (life / "world").rglob("always-loaded.md")))
        check("internet, and not the page", "200no page\n" in said and "not allowed: 127.0.0.1" in said, said[-3000:])
        check("a background program goes on", bool(sandbox_world.programs()))
        check("a second start changes nothing", python("macos.start", "--life", life).returncode != 0 and works())
        done = python("harness.owner", "--life", life, "stop", "--with-machine")
        check("gentle stop", done.returncode == 0 and "Nothing of the model's is active" in done.stdout, done.stdout)
        check("nothing is left", quiet(), sandbox_world.programs())

        steps(shell("cat /memory/a.txt; echo again"), shell("sleep 200", 250))
        check("start again", start())
        wait(lambda: mind.at >= 2, 90)
        check("the notes and files are still there", "> kept\n> again" in answers(), answers()[-2000:])
        check("a long command runs", wait(lambda: bool(sandbox_world.programs())))
        began = time.monotonic()
        done = emergency()
        check("emergency stop", done.returncode == 0 and "as checked" in done.stdout, done.stdout)
        check("within ten seconds", time.monotonic() - began < 10, time.monotonic() - began)
        check("nothing is left", quiet(), sandbox_world.programs())

        steps(shell("echo third"), shell(f"curl -sm4 --noproxy '*' http://{here}:{port}/v1/models || echo not directly; "
                                         f"curl -sm9 http://{here}:{port}/v1/models"), shell("sleep 3"),
              shell("echo after the pause"), shell("sleep 200", 250))  # fmt: skip
        check("start after an emergency stop", start())
        check("the model works again", wait(lambda: "> third" in answers(), 90), answers()[-2000:])
        check("the AI's own commands do not reach the model's server",
              wait(lambda: "not directly" in answers() and f"not allowed: {here}" in answers()), answers()[-2000:])  # fmt: skip
        server.shutdown()
        server.server_close()
        time.sleep(12)
        check("the run waits while the model's server is gone", works() and "> after the pause" not in answers())
        server = model_server.serve(port, "0.0.0.0", context=65536, key=KEY)
        server.mind = mind
        answering(server)
        check("and goes on when it is back", wait(lambda: "> after the pause" in answers(), 150), answers()[-2000:])
        wait(lambda: bool(sandbox_world.programs()))
        record = json.loads((life / "data" / "harness-process.json").read_text())
        supervisor = json.loads((life / "data" / "supervisor-process.json").read_text())
        os.kill(supervisor["pid"], 9)
        os.kill(record["pid"], 9)
        check("the AI's command and its internet end with a harness that is ended by force",
              wait(quiet, 15), (sandbox_world.programs(), sandbox_world._proxies()))  # fmt: skip
        texts = [p for p in folder.rglob("*") if p.is_file() and p.suffix in (".log", ".txt", ".jsonl", ".toml", ".json", ".plist")]
        check("the key is in no log or setting", not [p for p in texts if KEY.encode() in p.read_bytes()])
        check("the settings name no key", KEY not in settings.read_text())
    finally:
        done = emergency()
        server.shutdown()
    check("the end", quiet())
    print(f"{len(FAILED)} failed")
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
