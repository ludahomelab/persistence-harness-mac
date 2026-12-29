"""Whether the program opens when its owner signs in to this Mac: a small file of the owner's own in
~/Library/LaunchAgents, which macOS reads at login. It opens the app and starts no run. macOS shows it
under System Settings, General, Login Items, where it can be switched off too."""

import plistlib
from pathlib import Path

NAME = "local.persistence-harness.login.plist"
OTHER = "other"


def _file() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / NAME


def _wanted(app: Path) -> list[str]:
    return ["/usr/bin/open", "-g", "-a", str(app), "--args", "--hidden"]


def _app() -> Path:
    from .bundle import place

    return place()


def found(_name: str = "") -> bool | str:
    """Whether this copy opens at login; OTHER when the file is another copy's."""
    try:
        said = plistlib.loads(_file().read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return False
    return True if said.get("ProgramArguments") == _wanted(_app()) else OTHER


def change(_name: str, wanted: bool) -> None:
    now, file = found(), _file()
    if now in (OTHER, wanted):
        return
    if not wanted:
        file.unlink(missing_ok=True)
        return
    file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    file.write_bytes(plistlib.dumps({
        "Label": NAME.removesuffix(".plist"),
        "ProgramArguments": _wanted(_app()),
        "RunAtLoad": True,
        "LimitLoadToSessionType": "Aqua",
    }))  # fmt: skip
