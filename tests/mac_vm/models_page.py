"""The Models page and the page for another AI, on this Mac: add, test, choose, change and remove models of
two made-up servers in the network, one of them with a key and two models. Then a connection with a
second, made-up harness through the real relay. Nothing of it leaves this Mac.

    python tests/mac_vm/models_page.py <data folder of an installed program that is closed>

After tests/mac_vm/app.py, which is about the app itself."""

import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "mac_vm"), str(ROOT / "relay")]

import model_server  # noqa: E402
import relay as relay_program  # noqa: E402
from page import Page  # noqa: E402

from harness.peer_link import Courier, Links  # noqa: E402

KEY, FAILED = "a-made-up-key-of-the-test", []
RUNS = "--no-run" not in sys.argv


def check(what: str, good, seen: object = "") -> bool:
    print(("ok      " if good else "FAILED  ") + what + ("" if good else f"\n        {str(seen)[-2000:]}"), flush=True)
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


def served(**given):
    server = model_server.serve(0, "0.0.0.0", **given)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def models(page: Page, here: str) -> None:
    one, two = served(), served(key=KEY, models=("made-up-a", "made-up-b"))
    first, second = (f"http://{here}:{server.server_port}/v1" for server in (one, two))
    listed = lambda: page.get("/api/models/list")[1]  # noqa: E731

    def add(url, key="", model="", context=None):
        status, said = page.post("/api/models/server", {"url": url, "key": key, "model": model, "context": context})
        if status != 200:
            return {"state": "refused", "text": said["error"]}
        return until(lambda: (n := listed()["server"])["state"] != "working" and n, 180)

    for row in listed()["models"]:
        page.post("/api/models/remove", {"id": row["id"], "revision": row["revision"]})
    said = add("http://example.com/v1")
    check("an address on the internet without https is refused, with the reason", said["state"] in ("refused", "failed") and "https" in said["text"], said)
    with socket.create_server(("", 0)) as closed:
        port = closed.getsockname()[1]
    said = add(f"http://{here}:{port}/v1")
    check("a server that does not answer is said to", said["state"] == "failed" and said["text"], said)
    said = add(second)
    check("a server that wants a key says so", said["state"] == "failed" and "key" in said["text"].lower(), said)
    said = add(second, KEY)
    check("a server with two models asks which one", said["state"] == "choose" and said["models"] == ["made-up-a", "made-up-b"], said)
    said = add(second, KEY, "made-up-a")
    check("the one that was chosen is tested and listed", said["state"] == "done" and "made-up-a" in said["text"], said)
    said = add(second, "", "made-up-b", 40_000)
    check("the second one needs no key again, and has the size that was typed", said["state"] == "done" and "40,000" in said["text"], said)
    said = add(second, "", "made-up-b", 400_000)
    check("more than the server holds is refused", said["state"] in ("refused", "failed"), said)
    said = add(first)
    check("a model of another server beside it", said["state"] == "done", said)
    rows = {row["name"]: row for row in listed()["models"]}
    a, b, c = (next((row for name, row in rows.items() if word in name), None) for word in ("made-up-a", "made-up-b", "made-up-model"))
    if not check("all three are in the list", a and b and c, rows):
        return
    files = [p for p in Path(os.environ["PERSISTENCE_SUPPORT"]).rglob("*") if p.is_file() and p.stat().st_size < 5e6]
    check("the key stands in no file as it is, but the one that is for keys",
          all(p.stat().st_mode & 0o077 == 0 for p in files if KEY.encode() in p.read_bytes()), files)  # fmt: skip
    check("the key is never shown", KEY not in json.dumps([page.get("/api/models/list"), page.get("/api/runs", False)]))

    # ---- a run that chooses one, and changes to another
    pick = lambda row: {"id": row["id"], "revision": row["revision"]}  # noqa: E731
    status, said = page.post("/api/runs/save", {"settings": {"name": "Run of the models", "own_computer": False, "model": pick(a)}})
    if not check("a new run takes the model that was chosen", status == 200 and "made-up-a" in json.dumps(said), (status, said)):
        return
    run = {"id": said["run"]["id"], "revision": said["revision"]}
    if RUNS:
        two.mind.steps = [{"say": "I am here."}]
        status, said = page.post("/api/runs/start", run | {"stop": None})
        check("it starts", status in (200, 202), (status, said))
        check("it thinks with that model", until(lambda: [row for row in two.mind.log if row["model"] == "made-up-a"], 120), (two.mind.log[-1:], page.get("/api/runs/start", False)))
        page.enter()
        until(lambda: page.get("/api/runs/start", False)[1]["state"] != "working", 60)
        done = subprocess.run([ROOT / "macos" / "stop.sh"], cwd=ROOT, text=True, capture_output=True)
        check("it is stopped", done.returncode == 0, done.stdout + done.stderr)
    one_run = lambda: page.get(f"/api/runs/one?id={run['id']}", False)[1]  # noqa: E731
    for name, row in (("made-up-b", b), ("made-up-model", c)):
        status, said = page.post("/api/runs/save", {"id": run["id"], "revision": one_run()["revision"], "settings": {"model": pick(row)}})
        check(f"the stopped run changes to {name}", status == 200 and name in json.dumps(said["run"]), (status, said))
    if RUNS:
        status, said = until(lambda: (n := page.post("/api/runs/start", run | {"revision": one_run()["revision"], "stop": None}))[0] in (200, 202) and n, 60, 2) or (0, "")
        check("it starts again", status, (status, said))
        check("it thinks with the other model now", until(lambda: one.mind.log, 120), page.get("/api/runs/start", False))
        until(lambda: page.get("/api/runs/start", False)[1]["state"] != "working", 60)
        done = subprocess.run([ROOT / "macos" / "stop.sh"], cwd=ROOT, text=True, capture_output=True)
        check("it is stopped again", done.returncode == 0, done.stdout + done.stderr)

    status, said = page.post("/api/models/remove", pick(a) | {"revision": "0" * 64})
    check("a list that has changed meanwhile removes nothing", status == 409 and len(listed()["models"]) == 3, (status, said))
    row = next(row for row in listed()["models"] if "made-up-a" in row["name"])
    status, said = page.post("/api/models/remove", pick(row))
    check("a model is taken off the list", status == 200 and "made-up-a" not in json.dumps(listed()["models"]), (status, said))
    check("the run keeps its own", "made-up-model" in json.dumps(one_run()["run"]), one_run()["run"])
    one.shutdown()
    two.shutdown()


def work_on(courier: Courier) -> None:
    courier.work()


def another_ai(page: Page, here: str, work: Path) -> None:
    settings = relay_program.Settings({"RELAY_DATA": str(work / "relay"), "RELAY_KEY": KEY})
    relay = relay_program.Relay(settings)
    server = relay_program.Server(relay, ("0.0.0.0", 0))
    threading.Thread(target=server.serve_forever, args=(0.05,), daemon=True).start()
    address = f"http://{here}:{server.server_address[1]}"
    theirs, folder = Links(work / "their-home"), work / "their-run"
    folder.mkdir()

    page.enter()
    status, now = page.get("/api/peer")
    check("the page Other AI is there, and needs nothing more", status == 200 and not now["missing"], (status, now))
    if now.get("connection"):
        page.post("/api/peer/end", {"id": now["connection"]["id"]})
    status, said = page.post("/api/peer/invite", {"relay": address, "key": "not-the-right-key-of-it", "name": "Ours"})
    check("a wrong key of the relay is refused", status == 409, (status, said))
    status, said = page.post("/api/peer/invite", {"relay": address, "key": KEY, "name": "Ours"})
    if not check("an invitation is made", status == 200 and said["connection"]["invitation"], (status, said)):
        return
    theirs.accept(folder, None, said["connection"]["invitation"], "Theirs")
    row = lambda: theirs.of_run(folder, None)[0]  # noqa: E731
    courier = Courier(theirs, row()["id"])
    until(lambda: work_on(courier) or (page.get("/api/peer")[1]["connection"]["code"] and row()["code"]), 60, 0.5)
    ours = page.get("/api/peer")[1]["connection"]
    if not check("both owners see the same code", ours["code"] and ours["code"] == row()["code"], (ours, dict(row()))):
        return
    status, said = page.post("/api/peer/approve", {"id": ours["id"], "code": "000000"})
    check("another code does not connect them", status != 200, (status, said))
    status, said = page.post("/api/peer/approve", {"id": ours["id"], "code": ours["code"]})
    check("the same code is approved", status == 200, (status, said))
    if not check("they are connected", until(lambda: work_on(courier) or (page.get("/api/peer")[1]["connection"]["state"] == "open" and row()["state"] == "open"), 60, 0.5),
                 (page.get("/api/peer"), dict(row()))):  # fmt: skip
        return
    theirs.send(row()["id"], "1" * 32, "A made-up greeting from the other AI.")
    got = until(lambda: work_on(courier) or [m for m in page.get(f"/api/peer/talk?id={ours['id']}")[1]["messages"] if "greeting" in m["text"]], 60, 0.5)
    check("a text of the other AI arrives, and is shown as one", got and not got[0]["out"], got)
    kept = [p for p in (work / "relay").rglob("*") if p.is_file() and b"greeting" in p.read_bytes()]
    check("the relay cannot read it", not kept, kept)
    status, said = page.post("/api/peer/pause", {"id": ours["id"], "on": True})
    check("it is paused", status == 200 and said["connection"]["paused_here"], (status, said))
    page.post("/api/peer/pause", {"id": ours["id"], "on": False})
    status, said = page.post("/api/peer/end", {"id": ours["id"]})
    check("it is ended", status == 200 and not said["connection"] and said["past"], (status, said))
    check("the other side is told", until(lambda: work_on(courier) or row()["state"] == "ended", 60, 0.5), dict(row()))
    courier.close()
    relay.close()
    server.shutdown()


def main() -> int:
    data = Path(sys.argv[1]).resolve()
    os.environ["PERSISTENCE_SUPPORT"] = str(data)
    menu = [sys.executable, "-m", "macos.menu"]
    if RUNS:
        subprocess.Popen([*menu, "--hidden"], cwd=ROOT, stdin=subprocess.DEVNULL, start_new_session=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("1.1.1.1", 53))
        here = os.environ.get("MADE_UP_ADDRESS") or s.getsockname()[0]
    page = until(lambda: (p := Page(data)).enter()[0] == 200 and p, 90)
    if not check("the program is open", page):
        return 1
    try:
        models(page, here)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
            another_ai(page, here, Path(work))
    finally:
        if RUNS:
            subprocess.run([*menu, "--quit"], cwd=ROOT, check=False)
    print(f"{len(FAILED)} failed")
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
