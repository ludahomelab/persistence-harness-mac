"""This account's processes, in the form that harness/power.py reads on Windows.

Windows answers with ProcessId, Name, ExecutablePath and CommandLine. Here the kernel is asked
(KERN_PROCARGS2), not `ps`, whose answer cannot be split into its arguments again when a folder has
a space in its name. The harness runs as the owner, so the processes of others are left out.
(From linux/processes.py, 9882947 in ludahomelab/persistence-harness-linux.)"""

import os
import shlex
import struct

from harness.unix_runtime import _darwin_identity, sysctl

_PROC, _BY_USER = 14, 5
_ARGUMENTS = 49
_ROW = 648
_PID, _PARENT = 40, 560


def _all() -> dict[int, int]:
    """Every process of this account, with its parent. OSError when the kernel does not say."""
    raw = sysctl((1, _PROC, _BY_USER, os.getuid()))
    if not raw or len(raw) % _ROW:
        raise OSError("the processes could not be listed")
    return {
        struct.unpack_from("=i", raw, at + _PID)[0]: struct.unpack_from("=i", raw, at + _PARENT)[0]
        for at in range(0, len(raw), _ROW)
    }


def arguments(pid: int) -> list[str] | None:
    raw = sysctl((1, _ARGUMENTS, pid))
    if len(raw) < 5:
        return None
    count, rest = struct.unpack_from("=i", raw)[0], raw[4:]
    rest = rest[rest.find(b"\0") :].lstrip(b"\0")
    return [os.fsdecode(word) for word in rest.split(b"\0")[:count]]


def _of(pid: int) -> dict | None:
    who = _darwin_identity(pid)
    if who is None:
        return None
    words = arguments(pid)
    return {
        "ProcessId": pid,
        "Name": os.path.basename(who[1]),
        "ExecutablePath": who[1],
        "CommandLine": None if words is None else shlex.join(words),
    }


def rows(names=(), pid: int | None = None) -> list[dict]:
    """Those whose program file has one of these names, or the one with this number. A name that
    Windows' programs have (python.exe, pythonw.exe) stands for the same program here."""
    if pid is not None:
        found = _of(pid) if pid in _all() else None
        return [found] if found else []
    wanted = {name.removesuffix(".exe").removesuffix("w").lower() for name in names}
    found = (_of(number) for number in _all())
    return [
        row for row in found
        if row and (row["Name"].lower() in wanted
                    or ("python" in wanted and row["Name"].lower().startswith("python")))
    ]  # fmt: skip


def named(program: str, parents: bool = False) -> list:
    """The numbers of the processes with this program file's name; with `parents`, their parents' too."""
    above = _all()
    found = [row["ProcessId"] for row in rows([program])]
    return [(pid, above[pid]) for pid in found if pid in above] if parents else found
