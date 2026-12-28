"""Where the macOS sandbox of one life keeps its computer, its proxy and its screen."""

from __future__ import annotations

import os
import sys
from pathlib import Path

USER = "persistence-sandbox"
PROXY_PORT = 3128
MODEL_PORT_NOTE = "the model server is not reached from inside the sandbox"

SUPPORT_VARIABLE = "PERSISTENCE_SUPPORT"
SHARED = Path("/Users/Shared/PersistenceHarness")


def root(life: Path) -> Path:
    return Path(life) / "sandbox"


def workspace(life: Path) -> Path:
    return root(life) / "workspace"


def guest_home(life: Path) -> Path:
    """What the model is told is /home/sandbox."""
    return workspace(life) / "home"


def screen_file(life: Path) -> Path:
    """The last picture of the browser, as the page shows it. Outside what the model can change."""
    return root(life) / "screen" / "latest.png"


def small_programs(life: Path) -> Path:
    """What macOS lacks or what fails for an account without a login (harness/sandbox_world.py)."""
    return root(life) / "bin"


def internet_file(life: Path) -> Path:
    return root(life) / "internet.json"


def proxy_record(life: Path) -> Path:
    return root(life) / "run" / "proxy.pid"


def support() -> Path:
    """The folder of this harness's data. On a Mac it is outside the owner's home, so the sandbox
    user needs no way into that home, and it has no space in its name, so a path in the model's
    commands stays one word. Another folder, for a test, is named in PERSISTENCE_SUPPORT."""
    named = os.environ.get(SUPPORT_VARIABLE, "")
    if named:
        return Path(named)
    if sys.platform == "darwin":
        return SHARED
    return Path.home() / ".local" / "share" / "persistence-harness"


def owners() -> Path:
    """What only the owner's account may read: the key that seals the others. Never in the folder
    the sandbox user passes through."""
    named = os.environ.get(SUPPORT_VARIABLE, "")
    if named:
        return Path(named) / "owner"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Persistence Harness"
    return support()
