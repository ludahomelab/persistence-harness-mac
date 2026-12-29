"""The Mac's app and the icon in the menu bar, without a screen: who may speak to the page's program, how the
background part is found, started and ended, the app's folder, and opening at login."""

import base64
import hashlib
import json
import os
import plistlib
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

UNIX, MAC = sys.platform != "win32", sys.platform == "darwin"
if UNIX:
    from macos import app_side, back_host, bundle, computer, login_item, neighbours, signing
    from macos.back_host import DOWN, OVER, READY, STARTING, BackHost, NoAnswer


def pieces(*connections) -> bytes:
    """The kernel's list in the form of xnu's xinpgen, xinpcb_n and xsocket_n."""
    raw = struct.pack("=IIQQ", 24, len(connections), 1, 1)
    for own, far, account, near, there in connections:
        one = bytearray(104)
        struct.pack_into("=II", one, 0, 104, 0x10)
        struct.pack_into("!HH", one, 16, far, own)
        one[44] = 1
        one[60:64], one[76:80] = socket.inet_aton(there), socket.inet_aton(near)
        two = bytearray(104)
        struct.pack_into("=II", two, 0, 100, 0x1)
        struct.pack_into("=I", two, 64, account)
        more = struct.pack("=II", 32, 0x2) + bytes(24)
        raw += bytes(one) + bytes(two) + more
    return raw + struct.pack("=IIQQ", 24, 0, 1, 1)


@unittest.skipUnless(UNIX, "not on Windows")
class WhoConnects(unittest.TestCase):
    HERE = "127.0.0.1"

    def test_the_account_of_the_other_end(self):
        raw = pieces((50000, 47610, 501, self.HERE, self.HERE), (47610, 50000, 7, self.HERE, self.HERE),
                     (50001, 47610, 480, self.HERE, self.HERE), (50002, 47610, 501, "10.0.0.2", "10.0.0.2"),
                     (47610, 0, 501, self.HERE, "0.0.0.0"))  # fmt: skip
        self.assertEqual(neighbours.accounts(raw), {(50000, 47610): 501, (47610, 50000): 7, (50001, 47610): 480})

    def test_what_is_not_known_counts_as_no(self):
        me = os.geteuid()
        self.assertTrue(neighbours.Neighbours(lambda: pieces((5, 6, me, self.HERE, self.HERE))).ours(5, 6))
        for raw in (b"", b"\x18", os.urandom(300), pieces((5, 6, me + 1, self.HERE, self.HERE))):
            self.assertFalse(neighbours.Neighbours(lambda raw=raw: raw).ours(5, 6))
            self.assertFalse(neighbours.Service(lambda raw=raw: raw).made(5, 7))

    @unittest.skipUnless(MAC, "asks this Mac's kernel")
    def test_this_macs_own_list(self):
        with socket.create_server((self.HERE, 0)) as listener, socket.create_connection(listener.getsockname()) as one:
            far = listener.accept()[0]
            port, to = one.getsockname()[1], listener.getsockname()[1]
            self.assertEqual(neighbours.account_of(port, to), os.geteuid())
            self.assertTrue(neighbours.Neighbours().ours(port, to))
            self.assertFalse(neighbours.Service().made(port, to))
            self.assertIsNone(neighbours.account_of(port, to + 1 if to < 65535 else to - 1))
            far.close()


HOST = '''
import json, os, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import TCPServer
from pathlib import Path
data = Path(sys.argv[1])
(data / "seen").open("a").write(os.environ.get("APP_PAGE_KEYS", "") + chr(10))
if (data / "broken").exists():
    sys.exit(2)
class Answers(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def say(self, said):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        body = json.dumps(said).encode()
        self.send_response(200 if self.headers.get("X-Host-Key") == "k" else 403)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        self.say({"seq": 1, "run": "One", "line": "working", "working": True})
    def do_POST(self):
        if self.path == "/host/quit":
            kept = json.loads(file.read_text()); kept["ended"] = True; file.write_text(json.dumps(kept))
            self.say({"gone": True, "still": [], "note": "a note"}); server.ends = True
        else:
            self.say({"ticket": "t" * 43, "accepted": True})
class Quick(HTTPServer):
    def server_bind(self):  # (HTTPServer's own asks for the name of the Mac, which can take many seconds)
        TCPServer.server_bind(self); self.server_name, self.server_port = self.server_address
server = Quick(("127.0.0.1", 0), Answers); server.ends = False
file = data / "host" / "host.json"
file.write_text(json.dumps({"pid": os.getpid(), "created": 1, "address": f"http://127.0.0.1:{server.server_port}", "key": "k"}))
while not server.ends:
    server.handle_request()
'''


def alive(pid, created) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return created == 1


@unittest.skipUnless(UNIX, "not on Windows")
class TheBackgroundPart(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        (self.data / "host").mkdir()
        (self.data / "host.py").write_text(HOST)
        self.host = self.another()

    def another(self):
        host = BackHost(self.data, [sys.executable, "-I", str(self.data / "host.py"), str(self.data)], alive)
        self.addCleanup(host.end_if_started_here)
        self.addCleanup(host.ends.set)
        return host

    def follow(self, host):
        seen = []
        host.watch(lambda phase, state: seen.append((phase, state)))
        return seen

    def until(self, true, seconds=15):
        end = time.monotonic() + seconds
        while not true():
            self.assertLess(time.monotonic(), end, "it did not come to that")
            time.sleep(0.02)

    def test_it_is_started_followed_and_ended(self):
        seen = self.follow(self.host)
        self.until(lambda: READY in [phase for phase, _ in seen])
        self.assertEqual([phase for phase, _ in seen][:2], [STARTING, READY])
        self.assertTrue(self.host.entry().endswith("/host/enter?ticket=" + "t" * 43))
        self.assertTrue(self.host.stop_run())
        self.assertIsNone(self.host.quit())
        self.assertEqual(self.host.note, "a note")
        self.until(lambda: seen[-1][0] == OVER)

    def test_a_second_icon_finds_the_same_one(self):
        self.assertTrue(self.host.connect())
        other = self.another()
        self.assertTrue(other.connect())
        self.assertEqual((other.who, other.started), (self.host.who, None))
        seen = self.follow(other)
        self.until(lambda: seen and seen[-1][0] == READY)
        self.host.quit()  # (it ended well, though this icon did not start it)
        self.host.started.wait(10)
        self.until(lambda: seen[-1][0] == OVER)

    def test_one_that_was_killed_is_started_again_with_the_same_page_keys(self):
        seen = self.follow(self.host)
        self.until(lambda: seen and seen[-1][0] == READY)
        first = self.host.who
        os.kill(first[0], 9)
        self.until(lambda: self.host.who != first and seen[-1][0] == READY)
        keys = (self.data / "seen").read_text().splitlines()
        self.assertEqual((len(keys), len(set(keys))), (2, 1))
        self.assertRegex(keys[0], "^[A-Za-z0-9_-]{43} [A-Za-z0-9_-]{43}$")

    def test_after_some_tries_it_says_so_and_tries_again_when_asked(self):
        (self.data / "broken").touch()
        with mock.patch.object(back_host, "RESTARTS", 0):
            seen = self.follow(self.host)
            self.until(lambda: seen and seen[-1][0] == DOWN)
            (self.data / "broken").unlink()
            self.host.restart()
            self.until(lambda: seen[-1][0] == READY)

    def test_an_address_elsewhere_is_not_believed(self):
        good = {"pid": os.getpid(), "created": 1, "address": "http://127.0.0.1:9", "key": "k"}
        for change in ({}, {"address": "http://192.168.1.2:9"}, {"address": "https://127.0.0.1:9"}, {"created": 2}, {"key": 7},
                       {"address": "http://127.0.0.1:9/x"}, {"ended": True}, {"pid": "7"}):  # fmt: skip
            (self.data / "host" / "host.json").write_text(json.dumps(good | change))
            self.assertEqual(self.host.find(), not change, change)

    def test_the_key_goes_to_nobody_once_it_has_ended(self):
        heard = []

        class Listens(BaseHTTPRequestHandler):
            def do_GET(self):
                heard.append(self.headers.get("X-Host-Key"))

        server = HTTPServer(("127.0.0.1", 0), Listens)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.host.who, self.host.key = (os.getpid(), 2), "k"
        self.host.address = f"http://127.0.0.1:{server.server_port}"
        with self.assertRaises(NoAnswer):
            self.host.ask("GET", "/host/state")
        self.assertEqual(heard, [])


@unittest.skipUnless(UNIX, "not on Windows")
class Signatures(unittest.TestCase):
    """For notices on the owner's phone. (On Linux by its own openssl, which reads the same words.)"""

    def test_a_key_that_begins_with_zeros(self):
        """macOS's openssl writes such a number shorter. The page's notices then said that nothing could be saved."""
        point = bytes(range(64))
        for size in (32, 31, 30):
            inside = b"\x02\x01\x01\x04" + bytes([size]) + b"\x07" * size + b"\xa0\x0a\x06\x08\x2a\x86\x48\xce\x3d\x03\x01\x07" + b"\xa1\x44\x03\x42\x00\x04" + point
            self.assertEqual(signing.kept(b"\x30" + bytes([len(inside)]) + inside), signing.HEAD + point + (b"\x07" * size).rjust(32, b"\0"))
        with self.assertRaises(OSError):
            signing.kept(b"something else")

    @unittest.skipUnless(sys.platform == "darwin", "macOS's own openssl")
    def test_many_keys(self):
        for _ in range(600):
            self.assertEqual(len(signing.new()), 104)

    def test_what_it_signs_is_good(self):
        key, other, digest = signing.new(), signing.new(), hashlib.sha256(b"made up").digest()
        made = signing.sign(key, digest)
        self.assertEqual((key[:8], len(key), len(made)), (signing.HEAD, 104, 64))
        for signer, good in ((key, True), (other, False)):
            with tempfile.TemporaryDirectory() as folder:
                whole = b"".join(b"\x02" + bytes([len(n)]) + n for n in (self.number(made[:32]), self.number(made[32:])))
                public = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200") + b"\x04" + signer[8:72]
                Path(folder, "s").write_bytes(b"\x30" + bytes([len(whole)]) + whole)
                Path(folder, "k").write_text("-----BEGIN PUBLIC KEY-----\n" + base64.encodebytes(public).decode() + "-----END PUBLIC KEY-----\n")
                done = subprocess.run([signing.OPENSSL, "pkeyutl", "-verify", "-pubin", "-inkey", f"{folder}/k", "-sigfile", f"{folder}/s"],
                                      input=digest, capture_output=True)  # fmt: skip
                self.assertEqual(b"Success" in done.stdout, good, done)

    def number(self, raw):
        short = raw.lstrip(b"\0")
        return b"\0" + short if short[0] & 128 else short


@unittest.skipUnless(UNIX, "not on Windows")
class HowItIsStarted(unittest.TestCase):
    def test_never_as_a_program_for_intel_on_apple_silicon(self):
        for machine, native in (("arm64", True), ("x86_64", False)):
            with mock.patch.object(bundle.platform, "machine", return_value=machine):
                self.assertEqual("/usr/bin/arch -arm64" in bundle.script(Path("/p"), ""), native)
                self.assertEqual(bundle.information("1")["LSArchitecturePriority"], [machine])


@unittest.skipUnless(UNIX, "not on Windows")
class TheApp(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for one in (mock.patch.dict(os.environ, {bundle.VARIABLE: str(self.folder)}),
                    mock.patch.object(login_item, "_file", lambda: self.folder / "LaunchAgents" / login_item.NAME)):  # fmt: skip
            one.start()
            self.addCleanup(one.stop)

    def test_it_is_made_whole_and_taken_away(self):
        with mock.patch.object(bundle, "_picture"):
            app = bundle.make("/Users/Shared/x y")
            app = bundle.make("/Users/Shared/x y")
        about = plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
        self.assertTrue(about["LSUIElement"])
        self.assertIn("another computer in your network", about["NSLocalNetworkUsageDescription"])
        start = app / "Contents" / "MacOS" / about["CFBundleExecutable"]
        self.assertTrue(os.access(start, os.X_OK))
        self.assertIn("export PERSISTENCE_SUPPORT='/Users/Shared/x y'", start.read_text())
        self.assertEqual([p.name for p in self.folder.iterdir()], [app.name])
        bundle.remove()
        self.assertFalse(app.exists())

    def test_a_mac_that_makes_no_app_for_notices_has_the_program_all_the_same(self):
        with mock.patch.object(bundle, "_picture"), mock.patch.object(bundle.notice, "make", side_effect=OSError("no")):
            app = bundle.make()
        self.assertFalse((app / bundle.notice.INSIDE).exists())
        self.assertIsNone(bundle.notice.show(app / bundle.notice.INSIDE, "a", "b"))

    def test_something_else_of_that_name_is_left_alone(self):
        (self.folder / f"{bundle.NAME}.app").mkdir()
        with self.assertRaises(OSError):
            bundle.make()
        bundle.remove()
        self.assertTrue((self.folder / f"{bundle.NAME}.app").is_dir())

    def test_open_at_login(self):
        self.assertIs(login_item.found(), False)
        login_item.change("", True)
        self.assertIs(login_item.found(), True)
        with mock.patch.object(login_item, "_app", lambda: Path("/elsewhere.app")):
            self.assertEqual(login_item.found(), login_item.OTHER)
            login_item.change("", False)
        self.assertIs(login_item.found(), True)
        login_item.change("", False)
        self.assertIs(login_item.found(), False)

    def test_the_mac_is_kept_awake_only_while_asked(self):
        awake = app_side.Awake([sys.executable, "-c", "import time; time.sleep(60)"])
        awake.keep(True)
        first = awake._process
        awake.keep(True)
        self.assertIs(awake._process, first)
        awake.keep(False)
        self.assertIsNotNone(first.poll())

    def test_free_memory(self):
        said = "Mach Virtual Memory Statistics: (page size of 4096 bytes)\nPages free:   100.\nPages active:  7.\nPages inactive:  50.\n"
        self.assertEqual(computer.free_bytes(said), 150 * 4096)
        self.assertIsNone(computer.free_bytes("nothing"))


if __name__ == "__main__":
    unittest.main()
