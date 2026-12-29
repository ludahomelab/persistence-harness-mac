"""The runs after a restart of this Mac, without one. macOS numbers its disks anew at each start. Here the runs lie
on a small disk image, which gets another number when a second one is connected before it.

    python tests/mac_vm/restart.py <data folder of an installed program that is closed>

The runs that are there are put aside for this, and back at the end."""

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests" / "mac_vm")]
if __name__ == "__main__" and sys.argv[1:]:
    os.environ["PERSISTENCE_SUPPORT"] = str(Path(sys.argv[1]).resolve())

from every_page import Test  # noqa: E402
from models_page import FAILED, check, until  # noqa: E402
from page import Page  # noqa: E402

MENU = [sys.executable, "-m", "macos.menu"]


def disk(*words) -> str:
    done = subprocess.run(["/usr/bin/hdiutil", *map(str, words)], text=True, capture_output=True, timeout=120)
    if done.returncode:
        raise OSError(f"hdiutil {words[0]}: {done.stderr.strip()}")
    return done.stdout or "done"


def opened(data: Path):
    subprocess.Popen([*MENU, "--hidden"], cwd=ROOT, stdin=subprocess.DEVNULL, start_new_session=True)
    return until(lambda: (p := Page(data)).enter()[0] == 200 and p, 90)


def closed() -> None:
    subprocess.run([*MENU, "--quit"], cwd=ROOT, check=False)


def tried(data: Path, storage: Path, small: Path) -> None:
    def connect(name: str, *at) -> None:
        disk("attach", small / f"{name}.sparseimage", "-owners", "on", "-nobrowse", *at)

    for name in ("runs", "other"):
        disk("create", "-size", "2g", "-type", "SPARSE", "-fs", "APFS", "-volname", f"ph-{name}", small / name)
    connect("runs", "-mountpoint", storage)
    was = storage.stat().st_dev
    subprocess.run([sys.executable, "-m", "macos.first"], cwd=ROOT, check=True)
    page = opened(data)
    if not check("the program is open", page):
        return
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("1.1.1.1", 53))
        test = Test(page, s.getsockname()[0], data)

    def starts(what: str) -> bool:
        """Opened and started by the page. (What the AI can do there is another matter: its account may not reach a disk image.)"""
        *_, said = test.start(test.row("Every page"))
        return check(what, said["state"] == "done" and not said["problem"], said)

    try:
        if not test.made() or not starts("it starts"):
            return
        test.stop()
        closed()
        until(lambda: disk("detach", storage), 60, 2)
        connect("other", "-mountpoint", small / "other")
        connect("runs", "-mountpoint", storage)
        if not check("the disk has another number now", storage.stat().st_dev != was, was):
            return
        test.page = opened(data)
        log = data / "logs" / "host-start.log"
        if not check("the run's page opens after it", test.page, log.read_text("utf-8", "replace")[-1500:] if log.exists() else ""):
            return
        check("with the run", test.row("Every page"), test.rows())
        test.on()
        life = test.folder_of("Every page") / "data" / "live.json"
        check("which starts again", until(lambda: life.stat().st_mtime > time.time() - 5, 60), (life.parent / "harness-log.txt").read_text("utf-8")[-1500:])
        test.stop()
    finally:
        test.server.shutdown()


def main() -> int:
    data = Path(sys.argv[1]).resolve()
    storage, aside = data / "storage", data / "storage-aside"
    small = Path(tempfile.mkdtemp(prefix="ph-disks-"))
    if storage.exists():
        storage.rename(aside)
    storage.mkdir(0o700)
    (small / "other").mkdir()
    try:
        tried(data, storage, small)
    finally:
        closed()
        for place in (storage, small / "other"):
            if place.is_mount():
                until(lambda: disk("detach", place), 30, 2)
            if place.is_mount():
                disk("detach", "-force", place)
        storage.rmdir()
        if aside.exists():
            aside.rename(storage)
        shutil.rmtree(small, ignore_errors=True)
    print(f"{len(FAILED)} failed")
    return bool(FAILED)


if __name__ == "__main__":
    sys.exit(main())
