"""Where this copy's machine, its port and its programs are.

`place-pointer.txt`, in the folder above this one, names one text file (place.txt), and that file
says where everything is. This is the one reader for Python. The machine's scripts and the
emergency stop's fallback have their own (vm\\place.ps1), and `Start the model.cmd` reads the one
line it needs, so that no stop depends on another part. The three follow the same rules, checked
against the same examples (tests/place_cases.py):

    place-pointer.txt  one line of plain ASCII: a full path, or one that begins with
                       %LOCALAPPDATA%\\ or .\\ (the pointer's own folder)
    place.txt          name = value without spaces around the "=", UTF-8 without a byte order mark
    both               empty lines and lines that begin with # say nothing

Every name of NEEDED has its line. An empty value says that there is none. Anything else than
these rules, and the whole file counts as unread: a start is refused, and a stop goes on with what
the run's own settings and the list of processes show, and ends as NOT KNOWN."""

import os
import re
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

POINTER = "place-pointer.txt"
NEEDED = ("machine", "ssh port", "engine", "model", "embedding")
OPTIONAL = ("machine name", "vision", "lora", "runs", "backups")
LARGEST = 65536
LAST_PORT = 65535

MACHINE_NAME = "his-machine"


NEUTRAL_NAME = "computer"
_PART = r'[^\\/:*?"<>|\x00-\x1f]*[^\\/:*?"<>|\x00-\x1f. ]'
_PATH = re.compile(rf"[A-Za-z]:(?:\\{_PART})+")

_MACHINE = re.compile(r"[ -~]*")
_LOCAL = "%LOCALAPPDATA%\\"

# On a Mac this harness keeps its data outside the owner's home, so the AI's own account needs no way
# into that home, and without a space in the name, so a path in the AI's commands stays one word.
# Another folder, for a test, is named in PERSISTENCE_SUPPORT. (Here, and not in sandbox_paths.py,
# because the web filter reads this file by itself: vm/relay_wall.py.)
SUPPORT_VARIABLE = "PERSISTENCE_SUPPORT"
ON_A_MAC = Path("/Users/Shared/PersistenceHarness")


def on_a_mac() -> Path:
    return Path(os.environ.get(SUPPORT_VARIABLE) or ON_A_MAC)


NOWHERE = Path("C:\\<not known>") if sys.platform == "win32" else Path("/<not known>")


def _full_path(value: str) -> bool:
    """A Windows path on Windows. Elsewhere, one absolute POSIX path with no parent steps."""
    if sys.platform == "win32":
        return _PATH.fullmatch(value) is not None
    if not value.startswith("/") or "\x00" in value or value == "/":
        return False
    return ".." not in Path(value).parts


_as_before: ContextVar[int | None] = ContextVar("as_before", default=None)


def disk(info: os.stat_result) -> int:
    """The number of a file's disk, where it goes on meaning the same disk. macOS and Linux number their
    disks anew at each start, so there it says nothing about a file that was seen before one."""
    return info.st_dev if sys.platform == "win32" else _as_before.get() or 0


def made(info: os.stat_result) -> int | float | None:
    """When a file was made, where the system knows it."""
    now = None if _as_before.get() else getattr(info, "st_birthtime", None)
    return getattr(info, "st_birthtime_ns", None) or now


@contextmanager
def as_before(number: int):
    """What disk() and made() would have said when the number of a disk was still kept (run_selection._renew)."""
    token = _as_before.set(number)
    try:
        yield
    finally:
        _as_before.reset(token)


def numbers_before(path: Path) -> list[int]:
    """The numbers that the disk of `path` may have had: the one of now, and on a Mac the first ones that it gives."""
    if sys.platform == "win32":
        return []
    return [path.stat().st_dev, *(range(0x1000000, 0x1000080) if sys.platform == "darwin" else ())]


class PlaceError(Exception):
    """The place file could not be used."""


@dataclass(frozen=True)
class Place:
    machine: Path | None = None
    ssh_port: int | None = None
    machine_name: str = MACHINE_NAME
    engine: Path | None = None
    model: Path | None = None
    vision: Path | None = None
    lora: Path | None = None
    embedding: Path | None = None
    backups: Path | None = None
    folder: Path | None = None
    problem: str = ""


def _lines(path: Path, what: str) -> list[str]:
    try:
        with path.open("rb") as file:
            raw = file.read(LARGEST + 1)
        text = raw.decode("utf-8")
    except (OSError, ValueError):
        raise PlaceError(f"{what} is missing or could not be read") from None
    if len(raw) > LARGEST:
        raise PlaceError(f"{what} is too large")
    lines = (line.removesuffix("\r") for line in text.split("\n"))
    return [line for line in lines if line and not line.startswith("#")]


def _pointed(folder: Path) -> Path:
    lines = _lines(folder / POINTER, POINTER)
    line = lines[0] if len(lines) == 1 else ""
    whole = line
    if line.startswith(_LOCAL) and sys.platform == "darwin":
        # (the Mac's one folder for this harness, in place of the program's own folder there)
        below = PureWindowsPath(line[len(_LOCAL) :]).parts[1:]
        whole = str(on_a_mac().joinpath(*below)) if below else ""
    elif line.startswith(_LOCAL):
        whole = os.environ.get("LOCALAPPDATA", "") + line[len(_LOCAL) - 1 :]
    elif line.startswith(".\\"):
        whole = str(folder) + line[1:] if sys.platform == "win32" else str(folder / line[2:])
    elif sys.platform != "win32" and line.startswith("./"):
        whole = str(folder / line[2:])
    if sys.platform == "win32":
        if not line.isascii() or not _PATH.fullmatch(whole):
            raise PlaceError(f"{POINTER} does not name one file")
    elif not _full_path(whole):
        raise PlaceError(f"{POINTER} does not name one file")
    return Path(whole)


def _checked(name: str, value: str) -> str:
    good = _full_path(value)
    if name == "ssh port":
        good = bool(re.fullmatch("[1-9][0-9]{0,4}", value)) and int(value) <= LAST_PORT
    elif name == "machine name":
        good = re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value) is not None
    elif name == "machine":
        good = good and _MACHINE.fullmatch(value) is not None
        good = good and not set("%,") & set(value)
    if value and not good:
        raise PlaceError(f'"{name}" in the place file could not be read')
    return value


def read(folder: Path) -> Place:
    """The place file of the copy in `folder`. PlaceError when it cannot be used."""
    values = {}
    file = _pointed(Path(folder))
    for line in _lines(file, "the place file"):
        name, equals, value = line.partition("=")
        if not equals or name not in NEEDED + OPTIONAL or name in values:
            raise PlaceError("the place file has a line that could not be read")
        values[name] = _checked(name, value)
    if any(name not in values for name in NEEDED):
        raise PlaceError("a line of the place file is missing")
    if bool(values["machine"]) != bool(values["ssh port"]):
        raise PlaceError("the place file names a machine without its port, or the reverse")

    def path(name: str) -> Path | None:
        return Path(values[name]) if values.get(name) else None

    return Place(
        machine=path("machine"),
        ssh_port=int(values["ssh port"]) if values["ssh port"] else None,
        machine_name=values.get("machine name") or MACHINE_NAME,
        engine=path("engine"),
        model=path("model"),
        vision=path("vision"),
        lora=path("lora"),
        embedding=path("embedding"),
        backups=path("backups"),
        folder=file.parent,
    )


def found(folder: Path) -> Place:
    """The place file, or what is wrong with it: reading it must never keep a stop from going on."""
    try:
        return read(folder)
    except PlaceError as error:
        return Place(problem=str(error))


HERE = found(Path(__file__).resolve().parents[1])

INSTALLED = (Path(__file__).resolve().parents[1] / "Host.exe").is_file()

_SCRIPTS_TAKE = (
    '. "$PSScriptRoot\\place.ps1"',
    "$Place = Read-Place (Split-Path $PSScriptRoot -Parent)",
    "$VmRoot = Get-PlacedMachine $Place",
)


def of_scripts(scripts: Path) -> Place:
    """The place the machine's scripts in `scripts` act on, by reading and never by running them.
    PlaceError unless their config.ps1 begins by taking it from the place file, once."""
    try:
        text = (scripts / "config.ps1").read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        raise PlaceError("the machine's scripts could not be read") from None
    code = [" ".join(line.split()) for line in text.splitlines()]
    code = [line for line in code if line and not line.startswith("#")]
    writes = re.findall(r"\$(place|vmroot)\s*[-+*/%]?=", text.casefold())
    if tuple(code[:3]) != _SCRIPTS_TAKE or writes != ["place", "vmroot"]:
        raise PlaceError("the machine's scripts do not take their folder from the place file")
    return read(scripts.parent)
