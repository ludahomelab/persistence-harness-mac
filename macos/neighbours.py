"""Who is at the other end of a connection inside this Mac. The kernel says so, not the caller.

net.inet.tcp.pcblist_n is the list that netstat shows. It names the account that made each socket.
Its form (xnu, bsd/netinet/in_pcb.h and bsd/sys/socketvar.h, xinpcb_n and xsocket_n) is not promised by
Apple, so what does not look as expected counts as "not known", and not known counts as no. The
Mac's own check (macos/selftest.py) asks it about connections of its own."""

import os
import socket
import struct
from collections.abc import Iterator

LIST = b"net.inet.tcp.pcblist_n"
_CONNECTION, _SOCKET = 0x10, 0x1
_IPV4 = 0x1


def _table() -> bytes:
    from harness.unix_runtime import sysctl_named

    return sysctl_named(LIST)


def _pieces(raw: bytes) -> Iterator[tuple[int, bytes]]:
    """(kind, piece): each begins with its length and its kind, and the next at a multiple of 8."""
    if len(raw) < 24:
        return
    at = struct.unpack_from("=I", raw)[0]
    at = (at + 7) & ~7
    while at + 8 <= len(raw):
        size, kind = struct.unpack_from("=II", raw, at)
        if size <= 24 or at + size > len(raw):  # (the end is one more head, 24 bytes long)
            return
        yield kind, raw[at : at + size]
        at += (size + 7) & ~7


def accounts(raw: bytes) -> dict[tuple[int, int], int]:
    """{(the socket's own port, the other end's port): account} for connections within 127.0.0.1."""
    found, ports = {}, None
    here = socket.inet_aton("127.0.0.1")
    for kind, piece in _pieces(raw):
        if kind == _CONNECTION:
            ports = None
            if len(piece) >= 80 and piece[44] & _IPV4 and piece[60:64] == piece[76:80] == here:
                far, own = struct.unpack_from("!HH", piece, 16)
                ports = own, far
        elif kind == _SOCKET and ports is not None and len(piece) >= 68:
            if ports[1]:
                found[ports] = struct.unpack_from("=I", piece, 64)[0]
            ports = None
    return found


def account_of(port: int, to: int, table=_table) -> int | None:
    """The account that holds the connection from this port to that one here, or None."""
    try:
        return accounts(table()).get((port, to))
    except OSError:
        return None


class Neighbours:
    """Whether a connection was made by a program of this very account. Not known counts as no: so
    another account of this Mac, the AI's above all, gets no word out of the page's program."""

    def __init__(self, table=_table):
        self._table = table

    def ours(self, port: int, to: int) -> bool:
        return account_of(port, to, self._table) == os.geteuid()


class Service:
    """Whether a connection was made by Tailscale's service. In Tailscale's own app from its website
    that part is a system extension and runs as root. Which of root's programs it was, an ordinary
    account is not told; whoever is root on this Mac owns it all."""

    def __init__(self, table=_table):
        self._table = table

    def made(self, port: int, to: int) -> bool:
        return account_of(port, to, self._table) == 0
