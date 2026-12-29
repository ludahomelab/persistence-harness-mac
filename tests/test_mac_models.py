"""A model server anywhere, for a run on a Mac: what is asked, what is believed, and that the AI's own
commands do not get there. All servers here are made up."""

import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
UNIX = sys.platform != "win32"
if UNIX:
    sys.path.insert(1, str(ROOT / "vm"))
    import egress_proxy
    from relay_wall import RelayWall

    from harness import sandbox_world
    from macos import local_server
KEY = "a-made-up-key"


class Answers(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.heard.append((self.path, self.headers.get("Authorization")))
        code, head, body = self.server.says
        self.send_response(code)
        for name, value in head.items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_args):
        """Quiet."""


@unittest.skipUnless(UNIX, "not on Windows")
class Servers(unittest.TestCase):
    def serve(self, code=200, body=b"", **head):
        server = HTTPServer(("127.0.0.1", 0), Answers)
        server.says, server.heard = (code, head, body), []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server, f"http://127.0.0.1:{server.server_port}/v1"

    def test_the_size_is_read_as_the_page_reads_it(self):
        for name in ("loaded_context_length", "context_length", "max_model_len"):
            self.assertEqual(local_server.context_of({"id": "m", name: 70_000}, ""), 70_000)
        self.assertEqual(local_server.context_of({"context_length": 70_000}, "40000"), 40_000)
        self.assertEqual(local_server.context_of({"context_length": 10_000_000}, ""), local_server.MOST_CONTEXT)

    def test_a_size_that_is_not_named_is_asked_for(self):
        for row, asked in (({"id": "m"}, ""), ({"context_length": True}, ""), ({"context_length": 9}, ""), ({}, "many")):
            with self.assertRaises(SystemExit):
                local_server.context_of(row, asked)

    def test_the_key_goes_to_the_server_alone(self):
        other, there = self.serve()
        server, url = self.serve(302, Location=there + "/models")
        with self.assertRaises(SystemExit) as why:
            local_server.models(url, KEY)
        self.assertEqual((server.heard, other.heard), ([("/v1/models", f"Bearer {KEY}")], []))
        self.assertNotIn(KEY, str(why.exception))

    def test_a_proxy_of_the_environment_is_not_used(self):
        server, url = self.serve(200, json.dumps({"data": [{"id": "m"}]}).encode())
        with mock.patch.dict("os.environ", {"http_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9"}):
            self.assertEqual(local_server.models(url, KEY), [{"id": "m"}])
        self.assertEqual(len(server.heard), 1)

    def test_a_mac_says_that_macos_may_have_asked(self):
        from app import servers

        for system, url, said in (("darwin", "http://192.168.1.20:8080/v1", True), ("darwin", "http://127.0.0.1:8080/v1", False),
                                  ("darwin", "https://models.example.com/v1", False), ("linux", "http://192.168.1.20:8080/v1", False)):  # fmt: skip
            with mock.patch("sys.platform", system):
                self.assertEqual(servers.nearby(url), said, (system, url))

    def test_where_a_server_may_be(self):
        for url in ("http://192.168.1.20:8080/v1", "http://10.0.0.7:1234/v1", "https://models.example.com/v1"):
            self.assertTrue(local_server.origin(url))
        for url in ("http://models.example.com/v1", "http://8.8.8.8:80/v1", "ftp://10.0.0.7/v1"):
            with self.assertRaises(SystemExit):
                local_server.models(url, "")


@unittest.skipUnless(UNIX, "not on Windows")
class NotForTheAI(unittest.TestCase):
    """The server of its own model, also where it stands on the internet."""

    def test_the_filter_is_told_of_it_without_the_rest_of_the_address(self):
        ask = sandbox_world.filter_command(Path("/x/life"), 42, "UTC", "https://models.example.com:8443/v1")
        self.assertEqual(ask[-2:], ["--model-host", "models.example.com"])
        self.assertNotIn("--model-host", sandbox_world.filter_command(Path("/x/life"), 42, "UTC"))

    def test_the_run_gives_its_address(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(sandbox_world.Box, "_all", {}):
            life = Path(folder)
            s = SimpleNamespace(data_dir=life / "data", world_dir=life / "world", shown_timezone="UTC", search_sites=(),
                                server_url="https://models.example.com/v1")  # fmt: skip
            self.assertEqual(sandbox_world.sandbox_world(s).shell.box.model_url, s.server_url)

    def test_its_name_and_its_addresses_are_refused(self):
        wall = RelayWall(None, lambda _name: ["93.184.216.34"], also=["Models.example.com."])
        wall.ready()
        uplink = SimpleNamespace(own=set(), public=set(), local=None, check_way_out=lambda: None, check_known=lambda: None)
        rule = egress_proxy.Rule([], uplink, wall)
        for refused in (lambda: rule.check_name("models.example.com"), lambda: rule.check("93.184.216.34", 443)):
            with self.assertRaises(egress_proxy.Refused) as no:
                refused()
            self.assertNotIn("model", no.exception.shown.replace("models.example.com", ""))
        rule.check_name("example.org")
        with mock.patch.object(egress_proxy, "source_for", lambda _ip: None):
            self.assertEqual(rule.check("1.1.1.1", 443), "1.1.1.1")

    def test_a_server_in_the_home_network_is_refused_like_everything_there(self):
        uplink = SimpleNamespace(own=set(), public=set(), local=None, check_way_out=lambda: None, check_known=lambda: None)
        rule = egress_proxy.Rule([], uplink, RelayWall(None, lambda _name: []))
        for address in ("192.168.1.20", "10.0.0.7", "172.16.0.9", "100.100.1.1", "127.0.0.1"):
            with self.assertRaises(egress_proxy.Refused):
                rule.check(address, 8080)


if __name__ == "__main__":
    unittest.main()
