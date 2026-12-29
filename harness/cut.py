"""Ends a read that another thread waits in."""

import socket
import sys
from contextlib import suppress


def cut(sock: socket.socket) -> None:
    """Shut and close it. macOS forgets who waits for a socket when it is closed, so that thread could
    sleep on until its time is over: there it is only shut, and closed by the thread that reads it."""
    shut = False
    with suppress(OSError):
        socket.socket.shutdown(sock, socket.SHUT_RDWR)
        shut = True
    if not (shut and sys.platform == "darwin"):
        with suppress(OSError):
            sock.close()
