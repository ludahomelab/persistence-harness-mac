"""Which volume a folder lies on, in a form that is still true after a restart.

Runs and their storage are known again by the volume and the number of their folder. macOS hands out the numbers
of its volumes (st_dev) anew at each start, in the order in which the disks answer. One other number, and every
run of the owner was refused as "changed". A volume's UUID stays."""

import ctypes
import os
import sys
import uuid

_INFO, _UUID = 0x80000000, 0x00040000  # (sys/attr.h: ATTR_VOL_INFO, ATTR_VOL_UUID)
_NOFOLLOW = 1


class _Wanted(ctypes.Structure):
    _fields_ = [("count", ctypes.c_ushort), ("reserved", ctypes.c_ushort)] + [
        (name, ctypes.c_uint32) for name in ("common", "volume", "folder", "file", "fork")
    ]


def _uuid(path) -> str | None:
    wanted, answer = _Wanted(5, 0, 0, _INFO | _UUID, 0, 0, 0), ctypes.create_string_buffer(64)
    call = ctypes.CDLL(None).getattrlist
    if call(os.fsencode(path), ctypes.byref(wanted), answer, ctypes.c_size_t(64), ctypes.c_ulong(_NOFOLLOW)):
        return None
    found = answer.raw[4:20]
    return str(uuid.UUID(bytes=found)) if any(found) and int.from_bytes(answer.raw[:4], sys.byteorder) >= 20 else None


def of(path, info: os.stat_result) -> int | str:
    """`info` is the path's own. A volume that has no UUID (some USB sticks, network drives) keeps its number."""
    return (sys.platform == "darwin" and _uuid(path)) or info.st_dev
