"""Keeps the AI's computer away from the relays through which the harness speaks with AIs in other
harnesses (harness/peer_link.py). For the web filter (egress_proxy.py).

A relay at home is behind the filter's walls anyway. One on the internet is a public address like any
other, and without this the AI's computer could open it. Nothing there could be read or sent with that,
because it has no key. But the harness alone carries these messages, and so only the harness is to reach
the place they go through.

The store of the connections (peer.db) is where the relays stand, so nobody has to tell the filter: it
looks there, before each connection. (It takes less than a thousandth of a second. Whether the file has
changed cannot be told by its time and size: two changes in one moment look like one.) What it knows of
a relay is refused by its name and by every address that name has, whatever the port.

The same holds for the server of the run's own model, where the filter is told of it (--model-host): on the
internet it would be a public address like any other, too."""

from __future__ import annotations

import contextlib
import importlib.util
import ipaddress
import sqlite3
import sys
import threading
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from urllib.parse import urlsplit

AGAIN = 60.0
KEPT = 3600.0  # an address that the name had this lately is still refused
ASKS = (
    "SELECT url FROM relays",
    "SELECT relay FROM connections WHERE state != 'ended'",
)


def store() -> Path | None:
    """The file that harness/peer_store.py keeps, found as the harness itself finds it: through the place
    file (harness/place.py, by its path: the filter runs with nothing of the harness in reach). None: this
    copy has none, so the harness has no connections either."""
    root = Path(__file__).resolve().parents[1]
    said = importlib.util.spec_from_file_location("place_of_the_harness", root / "harness" / "place.py")
    place = importlib.util.module_from_spec(said)
    sys.modules[said.name] = place  # (its dataclass asks for that)
    said.loader.exec_module(place)
    return place.HERE.folder / "storage" / "peer" / "peer.db" if place.HERE.folder else None


def _plain(host: str) -> str:
    return host.rstrip(".").lower()


class RelayWall:
    """`lookup`(name) gives the addresses a name has now, or raises OSError."""

    def __init__(self, file: Path | None, lookup: Callable[[str], Iterable[str]],
                 clock: Callable[[], float] = time.monotonic, also: Iterable[str] = ()):
        self.file, self.lookup, self.clock = file, lookup, clock
        self.also = frozenset(_plain(host) for host in also if host)
        self.hosts: frozenset[str] = self.also
        self.problem = ""  # why it is not known which relays there are
        self._asked: dict[str, float] = {}
        self._had: dict[str, dict[str, float]] = {}
        self._lock = threading.Lock()

    def _look(self) -> None:
        if self.file is None or not self.file.is_file():  # never connected
            self.hosts, self.problem = self.also, ""
            return
        with contextlib.closing(
            sqlite3.connect(f"{self.file.as_uri()}?mode=ro", uri=True, timeout=2.0)
        ) as db:
            made = db.execute("SELECT 1 FROM sqlite_master WHERE name='relays'").fetchone()
            urls = [row[0] for ask in ASKS for row in db.execute(ask)] if made else []
        self.hosts = self.also | {_plain(host) for url in urls if (host := urlsplit(url).hostname)}
        self.problem = ""

    def ready(self, again: bool = False) -> None:
        """Before anything is let out: which relays there are now, and where each new one is. `again`:
        also where the known ones are, since a name can move. Call it off the event loop."""
        if self.file is None and not self.also:
            return
        with self._lock:
            try:
                self._look()
            except (OSError, sqlite3.Error, ValueError) as e:
                self.problem = f"the relays of the harness could not be read ({type(e).__name__})"
                return
            now = self.clock()
            for host in self.hosts:
                if not _is_address(host) and (host not in self._asked or
                                              again and now - self._asked[host] >= AGAIN):
                    self._asked[host] = now
                    with contextlib.suppress(Exception):  # (the name stays shut whatever became of it)
                        self._had.setdefault(host, {}).update(dict.fromkeys(self.lookup(host), now))
            for host in list(self._had):
                kept = {a: at for a, at in self._had[host].items()
                        if host in self.hosts and now - at < KEPT}
                self._had[host] = kept

    def is_name(self, host: str) -> bool:
        return _plain(host) in self.hosts

    def is_address(self, address: str) -> bool:
        return address in self.hosts or any(address in had for had in list(self._had.values()))


def _is_address(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True
