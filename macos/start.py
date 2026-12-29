"""Start a run: what `Start the model.cmd` does on Windows, in the same order.

    python -m macos.start --life <folder> [--window-generation <counts>]

First of all it reads the stop counts itself, before any other part of the harness runs. A stop that
is made after that is never undone by this start (harness/power.py).
(From linux/start.py, 9882947 in ludahomelab/persistence-harness-linux.)"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

from harness import place, startwindow

HERE = Path(__file__).resolve().parents[1]
MOVED, ALL_STOPPED = "moved", "all-stopped"


def say(words: str) -> None:
    print(words, flush=True)


def _count(path: Path) -> str:
    """As it stands there. "0": no stop was ever made. "": it cannot be read."""
    try:
        return path.read_text("ascii").splitlines()[0].strip()
    except FileNotFoundError:
        return "0"
    except (OSError, ValueError, IndexError):
        return ""


def counts(life: Path) -> str | None:
    """The whole token of the stops until now, or None with the reason said."""
    own, here = _count(life / "data" / "control" / "stop-generation"), place.HERE
    if here.problem or here.folder is None:
        say(f"The place file could not be read ({here.problem}), so the run was not started.")
        return None
    copy = _count(here.folder / "stop-generation") or "unreadable"
    env = {**os.environ, "HARNESS_COPY_COUNT_READ": copy}
    ask = [sys.executable, "-m", "harness.power", "--life", str(life), "generation"]
    done = subprocess.run(
        ask, cwd=HERE, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False
    )
    began = done.stdout.strip()
    if not began or done.returncode:
        say("The stop count of this run could not be read, so it was not started.")
        return None
    if began in (MOVED, ALL_STOPPED) or began.partition("+")[0] != own:
        say("A stop was made as this start began, so the run was not started.")
        return None
    return began


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m macos.start", allow_abbrev=False)
    parser.add_argument("--life", type=Path, required=True)
    parser.add_argument("--window-generation", default="")
    given = parser.parse_args(argv)
    if os.geteuid() == 0:
        say("This was started as root. Start it as yourself, without sudo.")
        return 1
    if not given.life.is_absolute():
        say("The run's folder needs its full path.")
        return 1
    if (began := counts(given.life)) is None:
        return 1
    if given.window_generation and given.window_generation != began:
        say("A stop count changed after Start was requested, so the run was not started.")
        return 1
    if subprocess.call([sys.executable, "-m", "harness.startguard", "--life", str(given.life)], cwd=HERE):
        return 1
    return startwindow.main(["--life", str(given.life), "run", "--began-generation", began,
                             "--machine-folder-read", ""])  # fmt: skip


if __name__ == "__main__":
    os.umask(0o077)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
