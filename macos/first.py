"""What setup does on Windows before the page can open, without a first run: the storage folder, an
empty list of models, and the registry of runs with no run open.

    python -m macos.first       (by macos/install.sh)

The first model and the first run are then made on the page, like every later one. The registry
wants a first run at its making. It gets one that was never anything, which is taken away at once in
the same way as a run that the owner deletes. (After linux/first.py.)"""

import shutil
import sys
from pathlib import Path

from app import first_run
from app.host import REGISTRY
from harness import no_run
from harness.run_selection import RunSelection
from harness.sandbox_paths import support
from ui import managed
from vm.private import private_folder

SETTINGS = b'lock_settings = true\ndoor = "none"\n'


def make(data: Path) -> bool:
    """False: it is there already, and nothing was touched."""
    storage, first = private_folder(data) / "storage", data / first_run.FOLDER
    registry = storage / REGISTRY
    if registry.is_file() and registry.stat().st_size:
        return False
    private_folder(data / "host")
    private_folder(storage)
    registry.unlink(missing_ok=True)
    for name in managed._FOLDERS:
        private_folder(storage / name)
    catalog = storage / first_run.CATALOG
    if not catalog.is_file():
        first_run.write(catalog, first_run.list_text([]))
    for folder in (first, first / "data", first / "world"):
        folder.mkdir(exist_ok=True)
    (first / "life.toml").write_bytes(SETTINGS)
    runs = RunSelection.of_application(
        None, storage / "registry", initial=first, prepared=storage / "prepared",
        branches=storage / "branches", initialize_as="First run",
    )  # fmt: skip
    was = runs.current().run_id
    runs.no_run()
    with runs._connect() as db:
        db.execute("INSERT INTO choices VALUES (2, ?, ?, NULL)", (no_run.KEY, was))
    runs.begin_deletion(was, runs.metadata(was).revision, authorize=lambda: True)
    shutil.rmtree(first)
    runs.forget(was)
    return True


if __name__ == "__main__":
    print("The place for the runs is made." if make(support()) else "The place for the runs is there already.")
    sys.exit(0)
