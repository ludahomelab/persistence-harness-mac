"""The background host (python -m app.host): found or started, watched, started again, asked.

What Host.cs does on Windows, for the icon in the menu bar (macos/menu.py). The host never belongs to
the icon: it goes on when the icon's program ends, and so does a run. It talks through one private
file and a few requests. Nothing of AppKit is needed here, so it can be tested anywhere."""

import http.client
import json
import os
import re
import secrets
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path
from urllib.parse import quote, urlsplit

HERE = Path(__file__).resolve().parents[1]
STARTING, READY, SILENT, DOWN, OVER = "starting", "ready", "silent", "down", "over"
RESTARTS, WITHIN = 3, 600.0
CONNECT_SECONDS = 60.0
PAGE_KEYS = "APP_PAGE_KEYS"
NOT_KNOWN = "not known, the background part did not answer"


class NoAnswer(Exception):
    """Nothing, or nothing proper, came from it."""


def _alive(pid: int, created) -> bool:
    """Whether the program that had this number then is there now: numbers are given again."""
    from harness import power

    try:
        found = power.identity(pid)
    except (OSError, ValueError):
        return False
    return bool(found) and found[0] == created


class BackHost:
    def __init__(self, data: Path, command: list[str] | None = None, alive=_alive):
        self.data, self._alive = data, alive
        self.file, self.log = data / "host" / "host.json", data / "logs" / "host-start.log"
        self._command = command or [sys.executable, "-B", "-m", "app.host", "--data", str(data)]
        # The page's session and key. Only this memory has them: every host started here gets the
        # same, so an open tab goes on when one ended, and they are gone with this program.
        self._page_keys = f"{secrets.token_urlsafe(32)} {secrets.token_urlsafe(32)}"
        self.who: tuple[int, object] | None = None
        self.address = self.key = ""
        self.note = ""  # what the owner has to know after a quit
        self.started: subprocess.Popen | None = None
        self.ends, self._again = threading.Event(), threading.Event()
        self._starts: deque[float] = deque()

    # ---- finding and starting

    def find(self) -> bool:
        try:
            said = json.loads(self.file.read_text("utf-8"))
            address, pid, created = said["address"], said["pid"], said["created"]
            parts = urlsplit(address)
            good = (parts.scheme, parts.hostname, parts.path, parts.query) == ("http", "127.0.0.1", "", "")
            if said.get("ended") or not good or not parts.port or type(pid) is not int or type(said["key"]) is not str:
                return False
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return False
        if not self._alive(pid, created):
            return False
        self.who, self.address, self.key = (pid, created), address, said["key"]
        return True

    def there(self) -> bool:
        """(One that was started here and ended is not taken for alive until it is waited for.)"""
        ours = self.started is not None and self.who is not None and self.started.pid == self.who[0]
        if ours and self.started.poll() is not None:
            return False
        return self.who is not None and self._alive(*self.who)

    def ended_well(self) -> bool:
        """Whether the one that was here ended because it was asked to. It writes that down itself."""
        try:
            said = json.loads(self.file.read_text("utf-8"))
            return said.get("ended") is True and (said["pid"], said["created"]) == self.who
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return False

    def _start(self) -> bool:
        self.log.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            with open(os.open(self.log, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as log:
                try:
                    self.started = subprocess.Popen(
                        self._command, cwd=HERE, env={**os.environ, PAGE_KEYS: self._page_keys},
                        stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
                    )  # fmt: skip
                    return True
                except OSError as error:
                    log.write(f"The background part could not be started: {error}\n".encode())
        except OSError:
            pass  # (the disk is full)
        return False

    def connect(self, seconds: float = CONNECT_SECONDS) -> bool:
        """The one that is there, or one started now and waited for."""
        if self.find():
            return True
        if not self._start():
            return False
        until = time.monotonic() + seconds
        while time.monotonic() < until and not self.ends.is_set():
            if self.started.poll() is not None:
                # Perhaps another one, started at the same moment, has the folder and is getting ready.
                until = min(until, time.monotonic() + 3)
            if self.find():
                return True
            self.ends.wait(0.05)
        return False

    def end_if_started_here(self) -> None:
        if self.started is not None and self.started.poll() is None:
            self.started.terminate()

    def restart(self) -> None:
        """The owner's "Try again"."""
        self._again.set()

    # ---- watching

    def watch(self, say) -> None:
        """say(phase, state): on a thread of its own, until this ends."""
        threading.Thread(target=self._work, args=(say,), daemon=True, name="background host").start()

    def _work(self, say) -> None:
        while not self.ends.is_set():
            if not self.find():
                now = time.monotonic()
                while self._starts and now - self._starts[0] > WITHIN:
                    self._starts.popleft()
                if len(self._starts) > RESTARTS:
                    say(DOWN, None)
                    self._again.clear()
                    while not self._again.wait(0.5):
                        if self.ends.is_set():
                            return
                    self._starts.clear()
                    continue
                say(STARTING, None)
                if self._starts and self.ends.wait(1):
                    return
                self._starts.append(now)
                if not self.connect():
                    self.end_if_started_here()  # (it never got ready)
                    continue
            if self._follow(say):
                say(OVER, None)
                return

    def _follow(self, say) -> bool:
        """Until the host ends. True when it ended because it was asked to."""
        seen, failing = 0, None
        while not self.ends.is_set():
            asked = time.monotonic()
            try:
                said = self.ask("GET", f"/host/state?after={seen}", seconds=75)
                failing = None
                say(READY, said)
                if said["seq"] == seen and time.monotonic() - asked < 1:
                    self.ends.wait(1)
                seen = said["seq"]
            except NoAnswer:
                if not self.there():
                    self.ends.wait(0.2)
                    return self.ended_well()
                failing = failing or asked
                if time.monotonic() - failing > 5:
                    say(SILENT, None)
                self.ends.wait(0.5)
                self.find()  # perhaps a new one with a new key
                seen = 0
        return False

    # ---- asking

    def ask(self, method: str, path: str, body: dict | None = None, seconds: float = 8) -> dict:
        """One connection, one request, one answer. The key goes only to the host that is known to
        live, and an answer counts only from one that did."""
        if not self.address or not self.there():
            raise NoAnswer
        parts = urlsplit(self.address)
        line = http.client.HTTPConnection(parts.hostname, parts.port, timeout=seconds)
        try:
            line.connect()
            if not self.there():
                raise NoAnswer
            words = None if body is None else json.dumps(body).encode()
            heads = {"X-Host-Key": self.key, "Content-Type": "application/json", "Connection": "close"}
            line.request(method, path, words, heads)
            answer = line.getresponse()
            said = json.loads(answer.read(131072)) if answer.status == 200 else None
        except (OSError, ValueError, http.client.HTTPException) as error:
            raise NoAnswer from error
        finally:
            line.close()
        if not isinstance(said, dict):
            raise NoAnswer
        return said

    def entry(self) -> str | None:
        """An address that opens the page once, within a minute."""
        try:
            ticket = self.ask("POST", "/host/ticket", {})["ticket"]
        except (NoAnswer, KeyError):
            return None
        good = type(ticket) is str and re.fullmatch("[A-Za-z0-9_-]{20,100}", ticket)
        return f"{self.address}/host/enter?ticket={quote(ticket)}" if good else None

    def stop_run(self) -> bool:
        try:
            return self.ask("POST", "/host/stop-run", {}, 15).get("accepted") is True
        except NoAnswer:
            return False

    def quit(self, reason: str = "quit", idle: bool = False) -> str | None:
        """Stops the run with its AI's programs, then the host itself. None when all is gone, else
        what is left. `idle`: only when nothing works; then nothing is stopped."""
        self.note = ""
        try:
            self.ask("GET", "/host/state?after=0", seconds=10)  # (a hanging one is not waited for)
            said = self.ask("POST", "/host/quit", {"reason": reason, **({"idle": True} if idle else {})}, 300)
        except NoAnswer:
            return NOT_KNOWN
        self.note = said.get("note") or ""
        left = [str(one) for one in said.get("still") or []]
        if said.get("gone") is True and not left:
            return None
        return ", ".join(left) or "not known"
