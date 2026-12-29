"""Where the macOS sandbox of one life keeps its computer, its proxy and its screen."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from .place import ON_A_MAC as SHARED
from .place import SUPPORT_VARIABLE, on_a_mac

USER = "persistence-sandbox"
PROXY_PORT = 3128
MODEL_PORT_NOTE = "the model server is not reached from inside the sandbox"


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


def filter_logs(life: Path) -> Path:
    """What the web filter (vm/egress_proxy.py) writes down: each connection, and where it listens."""
    return root(life) / "logs" / "egress"


def support() -> Path:
    """The folder of this harness's data (place.py says why it is where it is on a Mac)."""
    if os.environ.get(SUPPORT_VARIABLE) or sys.platform == "darwin":
        return on_a_mac()
    return Path.home() / ".local" / "share" / "persistence-harness"


def browser() -> Path:
    """Where macos/ai_browser.py puts the AI's browser. The AI's account may read it and not change it."""
    return support() / "browser"


def has_screen() -> bool:
    """Whether the browser worked when the installer tried it here, in the AI's account and sandbox."""
    return (browser() / "works").is_file()


def owners() -> Path:
    """What only the owner's account may read: the key that seals the others. Never in the folder
    the sandbox user passes through."""
    named = os.environ.get(SUPPORT_VARIABLE, "")
    if named:
        return Path(named) / "owner"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Persistence Harness"
    return support()


__all__ = ["SHARED", "SUPPORT_VARIABLE"]
