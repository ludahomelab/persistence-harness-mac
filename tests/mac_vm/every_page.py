"""What the page can do with a run on this Mac, one after the other, with a made-up model: every part that is only
read, a message with a file, checkpoints and the way back to one, backups in a folder of the owner's and a run brought
back from there, downloads, a second run, the trash.

    python tests/mac_vm/every_page.py <data folder of an installed program that is closed>

After tests/mac_vm/app.py, which is about the app itself, and models_page.py."""

import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "mac_vm")]
if __name__ == "__main__" and sys.argv[1:]:  # (the harness reads it when it is imported, and this program makes a backup itself)
    os.environ["PERSISTENCE_SUPPORT"] = str(Path(sys.argv[1]).resolve())

import model_server  # noqa: E402

from harness.life_folder import life_settings  # noqa: E402
from harness.backup import Backups  # noqa: E402
from models_page import FAILED, check, until  # noqa: E402
from page import Page  # noqa: E402

READ = (
    "/api/access", "/api/access/history", "/api/alarms", "/api/alerts", "/api/app", "/api/app/backups", "/api/app/now", "/api/automation", "/api/automation/checks",
    "/api/backups", "/api/bookmarks", "/api/bookmarks/items", "/api/checkpoints", "/api/contexts", "/api/devices", "/api/diagnostics", "/api/diagnostics/runs",
    "/api/diagnostics/setups", "/api/health", "/api/hostlog", "/api/internet", "/api/items", "/api/journal", "/api/life", "/api/live", "/api/mail", "/api/models/list",
    "/api/notes", "/api/notices", "/api/peer", "/api/poll?after=0", "/api/prompts", "/api/remote", "/api/runs", "/api/statistics?days=7&zone=UTC",
    "/api/statistics/runs?days=7&zone=UTC", "/api/stats", "/api/storage", "/api/templates", "/api/timeline", "/api/training", "/api/training/lessons",
)  # fmt: skip


def shell(command: str) -> dict:
    return {"tool": "shell", "input": {"command": command, "timeout": 60}}


class Test:
    def __init__(self, page: Page, here: str, data: Path):
        self.page, self.data = page, data
        self.server = model_server.serve(0, "0.0.0.0", context=65536)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.mind, self.url = self.server.mind, f"http://{here}:{self.server.server_port}/v1"

    # ---- small things

    def heard(self, word: str, seconds: float = 120):
        return until(lambda: next((row["last"] for row in self.mind.log if word in row["last"]), None), seconds)

    def steps(self, *new: dict) -> None:
        with self.mind.lock:
            self.mind.steps, self.mind.at, self.mind.log = list(new), 0, []

    def rows(self) -> list[dict]:
        return self.page.get("/api/runs")[1]["runs"]

    def row(self, name: str) -> dict | None:
        return next((row for row in self.rows() if row["name"] == name), None)

    def folder_of(self, name: str) -> Path:
        return self.data / "storage" / "prepared" / f"run-{self.row(name)['id']}"

    def start(self, row: dict) -> tuple:
        """As the page does it: it asks which run is to be stopped first, and is told yes."""
        body = {"id": row["id"], "revision": row["revision"], "stop": None}
        status, said = self.page.post("/api/runs/start", body)
        if status == 409 and said.get("stops"):
            status, said = self.page.post("/api/runs/start", body | {"stop": said["stops"]["id"]})
        until(lambda: self.page.get("/api/runs/start")[1]["state"] != "working", 180)
        self.page.enter()
        return status, said, self.page.get("/api/runs/start")[1]

    def stop(self) -> None:
        done = subprocess.run([ROOT / "macos" / "stop.sh"], cwd=ROOT, text=True, capture_output=True)
        check("(it is stopped)", done.returncode == 0, done.stdout + done.stderr)

    def on(self, *steps: dict) -> None:
        self.steps(*steps)
        until(lambda: self.page.post("/api/power/start")[0] == 200, 60, 2)

    def work(self) -> dict:
        """What a checkpoint or the way back to one came to."""
        return until(lambda: "work" in (n := self.page.get("/api/checkpoints")[1]) and not n["work"] and n, 240) or {}

    # ---- the parts

    def made(self) -> bool:
        before = [row["id"] for row in self.page.get("/api/models/list")[1]["models"]]
        self.page.post("/api/models/server", {"url": self.url, "key": "", "model": "", "context": None})
        until(lambda: self.page.get("/api/models/list")[1]["server"]["state"] in ("done", "failed"), 180)
        model = next(row for row in self.page.get("/api/models/list")[1]["models"] if row["id"] not in before)
        given = {"name": "Every page", "own_computer": True, "model": {"id": model["id"], "revision": model["revision"]}}
        status, said = self.page.post("/api/runs/save", {"settings": given})
        return check("a run is made", status == 200, (status, said))

    def a_run(self) -> bool:
        if not self.made():
            return False
        self.steps(shell("echo first > /memory/state.txt; echo begun-$((40+2)); false"), shell("echo right-$((1+1)); true"), {"say": "That worked."})
        said = self.start(self.row("Every page"))
        return check("it works", self.heard("begun-42", 180) and self.heard("right-2"), said)

    def read(self, when: str) -> None:
        bad = {}
        for path in READ:
            status, said = self.page.get(path)
            if status != 200:
                bad[path] = status, said
        check(f"every part of the page answers, {when}", not bad, json.dumps(bad)[:1800])

    def a_message(self) -> None:
        batch, words = uuid.uuid4().hex, b"The lighthouse is blue.\n" * 40
        page = self.page
        status, said = page.post("/api/files/begin", {"batch": batch, "files": [{"path": "Notes of mine.txt", "size": len(words), "modified": int(time.time() * 1000)}]})
        if check("a file is taken", status == 200, (status, said)):
            status, said = page.post("/api/files/piece", {"batch": batch, "n": said["files"][0]["n"], "at": 0, "data": base64.b64encode(words).decode()})
            check("whole", status == 200 and said["have"] == len(words), (status, said))
        self.steps(shell("sleep 6"), shell("find ~ /memory /tmp -name 'Notes of mine*' -exec cat {} + | sort -u; echo looked-$((5+5))"))
        status, said = page.post("/api/send", {"text": "Please read my file.", "attachment": None, "pictures": [], "message_id": batch, "as_message": True, "files": batch})
        check("a message with a file is sent", status == 200 and said.get("sent"), (status, said))
        got = self.heard("looked-10", 180)
        check("the AI has the file, whole", got and "The lighthouse is blue." in got, (got, page.get("/api/mail")[1], [row["last"][-300:] for row in self.mind.log[-3:]]))

    def back_to_a_checkpoint(self) -> None:
        page = self.page
        listed = page.get("/api/checkpoints")[1]
        status, said = page.post("/api/checkpoints", {"run_id": listed.get("run_id"), "name": "Made up"})
        saved = self.work()
        one = next((c for c in saved.get("checkpoints", []) if c["name"] == "Made up"), None)
        if not check("a checkpoint is saved while it works", one, (status, said, json.dumps(saved)[-1500:])):
            return
        self.stop()
        self.on(shell("echo second > /memory/state.txt; echo changed-$((6+6))"))
        check("it goes on after it", self.heard("changed-12"), page.get("/api/runs/start"))
        self.stop()
        until(lambda: page.get("/api/checkpoints")[1].get("load_available"), 60)
        status, said = page.post("/api/checkpoints/load", {"run_id": listed["run_id"], "checkpoint_id": one["checkpoint_id"], "name": "Made up", "confirm": True})
        done = self.work()
        check("the run goes back to it", status in (200, 202) and (done.get("result") or {}).get("ok"), (status, said, json.dumps(done)[-1500:]))
        page.enter()
        self.on(shell("cat /memory/state.txt; echo looked-$((7+7))"))
        got = self.heard("looked-14")
        check("its memory is as it was", got and "first" in got and "second" not in got, (got, page.get("/api/runs/start")))

    def downloads(self) -> None:
        page = self.page
        for path in ("/api/private-export",):
            status, heads, body = page.ask("GET", f"{path}?run={page.run}", None, page._heads())
            check(f"a download: {path}", status == 200 and len(body) > 100, (status, heads, body[:300]))
        status, said = page.post("/api/training/make", {"first": None, "last": None, "every_model": True, "messages": True, "peer": True})
        made = until(lambda: (n := page.get("/api/training")[1]["made"])["state"] != "working" and n, 120)
        check("training data is counted and made", status == 200 and made and made["state"] not in ("failed", "working"), (status, said, made))

    def backups(self, folder: Path) -> None:
        page = self.page
        self.stop()
        folder.mkdir()
        status, said = page.post("/api/app/backups", {"folder": str(folder)})
        if said.get("ask"):
            status, said = page.post("/api/app/backups", {"folder": str(folder), "open": True})
        check("a folder of the owner's is taken for the backups of new runs", status == 200 and said["new_runs"] == str(folder) and not said["problems"], (status, said))
        mine = next((run for run in said["runs"] if run["name"] == "Every page"), {})
        status, said = page.post("/api/app/backups/run", {"run_id": mine.get("run_id")})
        check("and for this run", status == 200, (status, said))
        self.on(shell("echo backed-$((8+8))"))
        self.heard("backed-16")
        self.stop()
        # (the program makes the first one ten minutes after a start. This is the same step, now.)
        made = Backups(life_settings(self.folder_of("Every page"), reach=False)).check(force=True)
        check("a backup is made there", made and list(folder.rglob("life-*.db")), (made, page.get("/api/app/backups")))
        status, said = page.post("/api/backups/verify")
        said = until(lambda: (n := page.get("/api/backups")[1]).get("checking_since") is None and n.get("check") and n, 180) or page.get("/api/backups")
        check("it is checked and good", type(said) is dict and said["check"]["outcome"] == "passed", (status, said))

    def a_second_run(self) -> None:
        page, first = self.page, self.row("Every page")
        status, said = page.post("/api/runs/save", {"like": first["id"], "settings": {}})
        if not check("a copy of its settings is a new run", status == 200, (status, said)):
            return
        second = said["run"]["name"]  # (its number is another one once it was started)
        self.steps(shell("cat /memory/state.txt; echo second-$((9+9)); mkdir -p ~/a/b; echo x > ~/a/b/c; echo x > ~/d; chmod -N ~/a/b/c ~/a/b ~/a ~/d; "
                         "chmod 000 ~/a/b/c ~/a/b ~/a ~/d; chflags uchg ~/d"))
        said = self.start(self.row(second))
        got = self.heard("second-18", 180)
        check("it starts, with a memory of its own", got and "No such file" in got, (got, said))
        self.steps(shell("cat /memory/state.txt; echo again-$((2+9))"))
        said = self.start(self.row("Every page"))
        got = self.heard("again-11", 180)
        check("the first one goes on in its place, with its memory", got and "first" in got, (got, said))
        row = self.row(second)
        status, said = page.post("/api/runs/trash", {"id": row["id"], "revision": row["revision"]})
        trash = lambda: next((r for r in page.get("/api/runs")[1]["trash"] if r["name"] == second), None)  # noqa: E731
        row = until(trash, 60)
        check("the second one goes to the trash", status == 200 and row, (status, said))
        status, said = page.post("/api/runs/restore", {"id": row["id"], "revision": row["revision"]})
        row = until(lambda: self.row(second), 30)
        check("and comes back", status == 200 and row, (status, said))
        page.post("/api/runs/trash", {"id": row["id"], "revision": row["revision"]})
        row = until(trash, 60)
        status, said = page.post("/api/runs/delete", {"id": row["id"], "revision": row["revision"], "name": row["name"]})
        check("and is deleted for good", status in (200, 202) and until(lambda: not trash(), 120), (status, said, trash()))

    def lost_and_found(self) -> None:
        """The run is deleted for good. It is made again from its backup, which lies elsewhere."""
        page = self.page
        self.stop()
        row = self.row("Every page")
        page.post("/api/runs/trash", {"id": row["id"], "revision": row["revision"]})
        trash = lambda: next((r for r in page.get("/api/runs")[1]["trash"] if r["name"] == "Every page"), None)  # noqa: E731
        row = until(trash, 60)
        until(lambda: (page.get("/api/runs/start")[1] or {}).get("state") != "working", 60)
        page.enter()
        status, said = page.post("/api/runs/delete", {"id": row["id"], "revision": row["revision"], "name": row["name"]})
        check("the run that was open is deleted for good", status in (200, 202) and until(lambda: not trash(), 120), (status, said, trash()))
        lost = until(lambda: [run for run in page.get("/api/app/backups")[1]["lost"] if run["name"] == "Every page"], 60)
        if not check("a run that is lost is found in the backups", lost, page.get("/api/app/backups")):
            return
        status, said = page.post("/api/app/backups/return", {"key": lost[0]["key"]}, 900)
        check("it is made again", status == 200 and said.get("made"), (status, said))
        self.steps(shell("cat /memory/state.txt; echo found-$((3+9))"))
        said = self.start(self.row(said["made"]["name"]))
        got = self.heard("found-12", 180)
        check("it goes on, with its memory", got and "first" in got, (got, said))
        self.stop()


def main() -> int:
    data = Path(sys.argv[1]).resolve()
    os.environ["PERSISTENCE_SUPPORT"] = str(data)
    menu = [sys.executable, "-m", "macos.menu"]
    subprocess.Popen([*menu, "--hidden"], cwd=ROOT, stdin=subprocess.DEVNULL, start_new_session=True)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("1.1.1.1", 53))
        here = s.getsockname()[0]
    page = until(lambda: (p := Page(data)).enter()[0] == 200 and p, 90)
    if not check("the program is open", page):
        return 1
    test = Test(page, here, data)
    keep = data.parent / f"backups-{uuid.uuid4().hex[:6]}"
    try:
        if test.a_run():
            for part in (lambda: test.read("while it works"), test.a_message, test.back_to_a_checkpoint, test.downloads, lambda: test.backups(keep),
                         lambda: test.read("while it is stopped"), test.a_second_run, test.lost_and_found):  # fmt: skip
                try:
                    part()
                except Exception as error:  # noqa: BLE001 (the other parts are tried all the same)
                    check(f"{getattr(part, '__name__', 'a part')} goes to its end", False, repr(error))
                    subprocess.run([ROOT / "macos" / "stop.sh"], cwd=ROOT, capture_output=True)
    finally:
        subprocess.run([*menu, "--quit"], cwd=ROOT, check=False)
        test.server.shutdown()
        shutil.rmtree(keep, ignore_errors=True)
    print(f"{len(FAILED)} failed")
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
