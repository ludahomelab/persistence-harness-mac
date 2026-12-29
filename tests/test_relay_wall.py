"""The wall between the AI's computer and the relays of the harness's connections to other AIs (vm/relay_wall.py). All data
here is made up. (tests/test_linux_relay.py, 6a27e7d in ludahomelab/persistence-harness-linux)"""

import asyncio
import ipaddress
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
HERE = sys.platform != "win32"
if HERE:
    sys.path.insert(1, str(ROOT / "vm"))
    import egress_proxy
    from relay_wall import RelayWall

    from harness import peer_store


@unittest.skipUnless(HERE, "not on Windows")
class TheWall(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.file = self.folder / peer_store.FILE
        self.now, self.asked = 1000.0, []
        self.names = {"relay.example.com": ["93.184.216.34"]}
        self.wall = RelayWall(self.file, self.look_up, clock=lambda: self.now)

    def look_up(self, name):
        self.asked.append(name)
        if name not in self.names:
            raise OSError("no answer")
        return self.names[name]

    def keep(self, url, state="open"):
        with peer_store.opened(self.folder, make=True) as db:
            db.execute(
                "INSERT INTO connections(id, run, made, state, inviter, name, relay, room, per_hour, per_day, gap)"
                " VALUES(?, 'r', 1, ?, 1, 'n', ?, 'room', 1, 1, 60)", (f"{url} {state}", state, url))

    def test_it_looks_where_the_harness_keeps_them(self):
        """In a copy of its own, with the filter's own bare way of being started."""
        copy = self.folder / "copy"
        for name in ("vm/relay_wall.py", "harness/place.py"):
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, copy / name)
        ask = [sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(copy / 'vm')!r}); import relay_wall; print(relay_wall.store())"]
        self.assertEqual(subprocess.run(ask, capture_output=True, text=True).stdout.strip(), "None")
        kept = self.folder / "data" / "place.txt"
        kept.parent.mkdir()
        kept.write_text("machine=\nssh port=\nengine=\nmodel=\nembedding=\n")
        (copy / "place-pointer.txt").write_text(f"{kept}\n")
        said = subprocess.run(ask, capture_output=True, text=True)
        self.assertEqual(said.stdout.strip(), str(kept.parent / peer_store.FOLDER / peer_store.FILE), said.stderr)

    def test_nobody_is_connected(self):
        self.wall.ready()
        self.assertEqual((self.wall.hosts, self.wall.problem, self.asked), (frozenset(), "", []))

    def test_a_relay_on_the_internet_is_shut_by_name_and_address_as_soon_as_it_is_known(self):
        self.wall.ready()
        self.keep("https://relay.example.com")
        self.wall.ready()
        for name in ("relay.example.com", "Relay.Example.COM", "relay.example.com."):
            self.assertTrue(self.wall.is_name(name), name)
        self.assertFalse(self.wall.is_name("example.com"))
        self.assertTrue(self.wall.is_address("93.184.216.34"))
        self.assertFalse(self.wall.is_address("93.184.216.35"))

    def test_one_given_as_a_number_and_one_whose_key_is_kept(self):
        self.keep("https://203.0.114.7:8443/relay")
        with peer_store.opened(self.folder, make=True) as db:
            db.execute("INSERT INTO relays VALUES('https://relay.example.com', x'00')")
        self.wall.ready()
        self.assertTrue(self.wall.is_address("203.0.114.7"))
        self.assertTrue(self.wall.is_name("relay.example.com"))
        self.assertEqual(self.asked, ["relay.example.com"])

    def test_it_is_open_again_after_the_end(self):
        self.keep("https://relay.example.com")
        self.wall.ready()
        with peer_store.opened(self.folder) as db:
            db.execute("UPDATE connections SET state='ended'")
        self.wall.ready()
        self.assertFalse(self.wall.is_name("relay.example.com") or self.wall.is_address("93.184.216.34"))

    def test_a_name_that_moves_is_followed_and_its_old_place_kept_shut_for_a_while(self):
        self.keep("https://relay.example.com")
        self.wall.ready()
        self.names["relay.example.com"] = ["93.184.216.99"]
        self.now += 61
        self.wall.ready()  # (a connection of the AI's never waits for a name that is known)
        self.assertFalse(self.wall.is_address("93.184.216.99"))
        self.wall.ready(again=True)
        self.assertTrue(self.wall.is_address("93.184.216.99") and self.wall.is_address("93.184.216.34"))
        self.now += 3601
        self.wall.ready(again=True)
        self.assertFalse(self.wall.is_address("93.184.216.34"))

    def test_without_an_answer_the_name_stays_shut_and_is_asked_again(self):
        self.names.clear()
        self.keep("https://relay.example.com")
        for _ in range(3):
            self.wall.ready()
        self.assertEqual(self.asked, ["relay.example.com"])
        self.assertTrue(self.wall.is_name("relay.example.com"))

    def test_a_store_that_cannot_be_read_shuts_everything(self):
        self.file.write_bytes(b"not a store" * 100)
        self.wall.ready()
        self.assertTrue(self.wall.problem)
        self.assertRaises(sqlite3.Error, lambda: sqlite3.connect(self.file).execute("SELECT 1 FROM sqlite_master"))
        with self.assertRaises(egress_proxy.Refused) as no:
            egress_proxy.Rule([], None, self.wall).check_name("example.org")
        self.assertEqual(no.exception.shown, egress_proxy.NO_CONNECTION)

    def test_the_filter_answers_no_and_does_not_say_what_it_is(self):
        self.keep("https://relay.example.com")
        self.wall.ready()
        uplink = SimpleNamespace(own=set(), public=set(), local=None, check_way_out=lambda: None, check_known=lambda: None)
        rule = egress_proxy.Rule([], uplink, self.wall)
        for ask in (lambda: rule.check_name("relay.example.com"), lambda: rule.check("93.184.216.34", 443)):
            with self.assertRaises(egress_proxy.Refused) as no:
                ask()
            self.assertIn("relay of the harness", str(no.exception))
            self.assertNotIn("harness", no.exception.shown)
        rule.check_name("example.org")
        self.assertTrue(ipaddress.ip_address("93.184.216.34").is_global)

    def test_a_request_through_the_filter(self):
        """The filter itself, asked as the AI's browser asks it."""
        self.keep("https://relay.example.com")
        refused = []

        class Log:
            folder, mark, write_carried = self.folder, {}, None
            full = staticmethod(lambda: "")
            note = write = staticmethod(lambda entry: None)

        uplink = SimpleNamespace(own=set(), public=set(), local=None, check_way_out=lambda: None, check_known=lambda: None)
        limiter = SimpleNamespace(clock=lambda: 0.0, check=lambda *a: None)
        proxy = egress_proxy.Proxy(egress_proxy.Rule([], uplink, self.wall), uplink, Log(), limiter,
                                   switch=SimpleNamespace(on=True, sending=None))
        proxy.refusals = SimpleNamespace(refused=lambda entry, category: refused.append(entry))
        told = []
        writer = SimpleNamespace(write=told.append, drain=lambda: asyncio.sleep(0))
        for host in ("relay.example.com", "93.184.216.34"):
            self.assertIsNone(asyncio.run(proxy.open({"kind": "connect", "host": host, "port": 443}, writer)))
        self.assertEqual([b"403" in answer for answer in told], [True, True])
        self.assertTrue(all("relay of the harness" in entry["reason"] for entry in refused))


if __name__ == "__main__":
    unittest.main()
