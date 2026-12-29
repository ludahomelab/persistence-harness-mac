"""The page, used as a browser on this Mac uses it: for the tests. (From tests/linux_vm/page.py.)"""

import http.client
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ui.identity import bound_read  # noqa: E402


class Page:
    def __init__(self, data: Path):
        facts = json.loads((data / "host" / "host.json").read_text("utf-8"))
        self.port, self.key = int(facts["address"].rpartition(":")[2]), facts["key"]
        self.origin = facts["address"]
        self.cookie = self.token = self.run = ""

    def ask(self, method, path, body=None, headers=None, seconds=120):
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=seconds)
        try:
            line.request(method, path, body, headers or {})
            answer = line.getresponse()
            return answer.status, dict(answer.getheaders()), answer.read()
        finally:
            line.close()

    def native(self, method, path, body=None):
        """What only the icon asks."""
        words = None if body is None else json.dumps(body)
        status, _, said = self.ask(method, path, words, {"X-Host-Key": self.key, "Content-Type": "application/json"})
        return status, json.loads(said or b"null")

    def enter(self):
        _, said = self.native("POST", "/host/ticket", {})
        _, headers, _ = self.ask("GET", f"/host/enter?ticket={said['ticket']}")
        self.cookie = headers["Set-Cookie"].split(";")[0]
        return self.load()

    def _heads(self):
        return {"Cookie": self.cookie, "Sec-Fetch-Site": "same-origin"}

    def load(self):
        status, _, text = self.ask("GET", "/", None, self._heads())
        found = dict(re.findall(rb'<meta name="window-([a-z]+)" content="([^"]*)">', text))
        self.token, self.run = (found.get(name, b"").decode() for name in (b"token", b"run"))
        return status, text.decode()

    def get(self, path):
        if bound_read(path.partition("?")[0]):  # (as the page does it: the others take no more than they need)
            path += ("&" if "?" in path else "?") + f"run={self.run}"
        status, _, said = self.ask("GET", path, None, self._heads())
        try:
            return status, json.loads(said or b"null")
        except ValueError:
            return status, {"text": said.decode("utf-8", "replace")}

    def post(self, path, body=None, seconds=300):
        heads = self._heads() | {"Origin": self.origin, "X-Window-Token": self.token, "Content-Type": "application/json"}
        status, _, said = self.ask("POST", path, json.dumps({**(body or {}), "for_run": self.run}), heads, seconds)
        return status, json.loads(said or b"null")
