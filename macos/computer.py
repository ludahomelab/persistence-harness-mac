"""Processors, memory and disk of this Mac, for app/hardware.py. It only looks. The kernel is asked
by name, so nothing is started."""

import os
import re
import shutil
import struct
import subprocess

GB = 2**30
FIXED = 3


def _number(name: str) -> int | None:
    from harness.unix_runtime import sysctl_named

    raw = sysctl_named(name.encode())
    return struct.unpack("=Q", raw[:8].ljust(8, b"\0"))[0] if raw else None


def _words(name: str) -> str | None:
    from harness.unix_runtime import sysctl_named

    return sysctl_named(name.encode()).rstrip(b"\0").decode("utf-8", "replace").strip() or None


def processor() -> dict:
    return {
        "name": _words("machdep.cpu.brand_string"),
        "cores": _number("hw.physicalcpu"),
        "threads": _number("hw.logicalcpu") or os.cpu_count(),
    }


def free_bytes(said: str) -> int | None:
    """From vm_stat: what is free, and what macOS keeps only as long as nobody needs it."""
    page = re.search(r"page size of (\d+) bytes", said)
    counts = dict(re.findall(r"^Pages ([a-z ]+):\s+(\d+)\.", said, re.M))
    if not page or "free" not in counts:
        return None
    kept = ("free", "inactive", "speculative", "purgeable")
    return int(page[1]) * sum(int(counts.get(name, 0)) for name in kept)


def memory() -> dict:
    def gb(n):
        return None if n is None else round(n / GB, 1)

    total, free = _number("hw.memsize"), None
    try:
        done = subprocess.run(["/usr/bin/vm_stat"], capture_output=True, text=True, timeout=5, check=False)
        free = free_bytes(done.stdout)
    except (OSError, subprocess.SubprocessError):
        pass
    if None not in (free, total):
        free = min(free, total)
    return {"installed_gb": gb(total), "usable_gb": gb(total), "free_gb": gb(free)}


def drives() -> list[dict]:
    """The disk that holds the runs. On a Mac every volume of a disk shares its free space."""
    from harness.sandbox_paths import support

    here = support()
    use = shutil.disk_usage(here if here.exists() else "/")
    return [{"drive": "/", "fixed": True, "filesystem": "apfs",
             "total_gb": round(use.total / GB, 1), "free_gb": round(use.free / GB, 1)}]  # fmt: skip


def volume(_root: str) -> tuple[int, str]:
    return FIXED, "apfs"
