"""What vm/winproc.py and the few Windows calls of egress_proxy.py do, on a Mac.

The same names with the same meaning, so that egress_proxy.py stays one text for Windows, Linux and
the Mac. Only the standard library: the filter runs with nothing of the harness in reach (python -I).
(After vm/linuxproc.py, 6a27e7d in ludahomelab/persistence-harness-linux.)"""

from __future__ import annotations

import ctypes
import os
import re
import select
import socket
import struct

_LIBC = ctypes.CDLL(None, use_errno=True)
_TCP_CONNECTION_INFO = 0x106  # netinet/tcp.h
_SOCKET_BYTES = 32  # tcpi_snd_sbbytes: what the kernel still holds, with what is under way
_IFT_ETHER, _IFT_PPP, _IFT_LOOP, _IFT_TUNNEL = 6, 23, 24, 131
_RTM_VERSION, _RTM_GET, _RTA_DST, _RT_HEADER = 5, 4, 1, 92


def created(pid: int) -> int | None:
    """When a process began, in microseconds, as harness/unix_runtime.py gives it (kinfo_proc)."""
    name = (ctypes.c_int * 4)(1, 14, 1, int(pid))
    room, size = ctypes.create_string_buffer(1024), ctypes.c_size_t(1024)
    if _LIBC.sysctl(name, 4, room, ctypes.byref(size), None, 0) or size.value < 16:
        return None
    seconds, micro = struct.unpack_from("=qi", room.raw)
    return seconds * 1_000_000 + micro if seconds > 0 else None


class _Kernel:
    """The one call of Windows' kernel32 that egress_proxy.py makes itself."""

    @staticmethod
    def GetCurrentProcess() -> int:
        return os.getpid()


k32 = _Kernel()


def kill_job() -> int:
    """For the tunnel into a virtual machine, which this version does not have."""
    return os.getpid()


class Process:
    """A process that this program did not start, held by the kernel's own word of its end: a number
    that is used again can never be taken for it."""

    def __init__(self, pid: int):
        self.pid = self.handle = pid
        self._ended = False
        self._queue = select.kqueue()
        watch = select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD, select.KQ_NOTE_EXIT)
        self._queue.control([watch], 0)

    def alive(self) -> bool:
        if not self._ended:
            self._ended = bool(self._queue.control([], 1, 0))
        return not self._ended


def open_process(pid: int) -> Process:
    return Process(pid)


def confirmed(sock: socket.socket, given: int) -> int | None:
    """How many of the `given` bytes the far side has confirmed: all that the kernel does not hold any
    more. None: the connection is over."""
    try:
        info = sock.getsockopt(socket.IPPROTO_TCP, _TCP_CONNECTION_INFO, 256)
    except (OSError, ValueError):
        return None
    if len(info) < _SOCKET_BYTES + 4 or not info[0]:
        return None
    return given - struct.unpack_from("=I", info, _SOCKET_BYTES)[0]


class _Address(ctypes.Structure):
    pass


_Address._fields_ = [
    ("next", ctypes.POINTER(_Address)), ("name", ctypes.c_char_p), ("flags", ctypes.c_uint),
    ("addr", ctypes.c_void_p), ("mask", ctypes.c_void_p), ("to", ctypes.c_void_p),
    ("data", ctypes.c_void_p),
]  # fmt: skip


def _addresses() -> list[tuple[str, bytes]]:
    """(card, its address as the kernel keeps it) for every address of every card."""
    head, found = ctypes.POINTER(_Address)(), []
    if _LIBC.getifaddrs(ctypes.byref(head)):
        raise OSError(ctypes.get_errno(), "the network cards could not be listed")
    try:
        at = head
        while at:
            if where := at.contents.addr:
                size = max(16, ctypes.string_at(where, 1)[0])
                found.append((at.contents.name.decode(), ctypes.string_at(where, size)))
            at = at.contents.next
    finally:
        _LIBC.freeifaddrs(head)
    return found


def own_addresses() -> set[str]:
    """Every IPv4 address of this Mac, on every card."""
    try:
        return {socket.inet_ntoa(raw[4:8]) for _name, raw in _addresses() if raw[1] == socket.AF_INET}
    except OSError:
        return set()


def interface_for(ip: str) -> int | None:
    """The card the kernel would send through to reach ip, asked of the kernel itself (route(4))."""
    to = struct.pack("=BBH4s8x", 16, socket.AF_INET, 0, socket.inet_aton(ip))
    ask = struct.pack("=HBBHxxiiiii", _RT_HEADER + len(to), _RTM_VERSION, _RTM_GET, 0, 0, _RTA_DST,
                      os.getpid(), 1, 0)  # fmt: skip
    try:
        with socket.socket(socket.AF_ROUTE, socket.SOCK_RAW, 0) as s:
            s.settimeout(2)
            s.send(ask.ljust(_RT_HEADER, b"\0") + to)
            for _ in range(50):  # (the kernel tells every listener of every change here, too)
                said = s.recv(2048)
                _size, _version, kind, index, _flags, _addrs, pid, seq, problem = struct.unpack_from(
                    "=HBBHxxiiiii", said)  # fmt: skip
                if kind == _RTM_GET and (pid, seq) == (os.getpid(), 1):
                    return index if index and not problem else None
    except (OSError, struct.error):
        pass
    return None


def adapter_facts(index: int) -> dict | None:
    """The same words as on Windows. A card of this machine is called en and a number and is Ethernet to the
    kernel, also the card that Proxmox gives a VM. A VPN's (utun, ppp, feth) and a bridge are not."""
    try:
        name = socket.if_indextoname(index)
        link = next(raw for card, raw in _addresses() if card == name and raw[1] == socket.AF_LINK)
        kind, letters, long = link[4], link[5], link[6]
        address = link[8 + letters : 8 + letters + long].hex(":")
    except (OSError, StopIteration, IndexError):
        return None
    card = kind == _IFT_ETHER and re.fullmatch("en[0-9]+", name) is not None
    known = kind in (_IFT_ETHER, _IFT_PPP, _IFT_LOOP)
    return {"guid": f"{name}-{address}", "alias": name, "description": name,
            "type": kind if known else _IFT_TUNNEL, "tunnel": 0, "hardware": card, "connector": card}  # fmt: skip


SSH = "/usr/bin/ssh"
