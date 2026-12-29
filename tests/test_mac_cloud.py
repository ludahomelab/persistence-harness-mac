"""A cloud model over https, with its key and its daily limit, on a Mac or Linux: a made-up provider on this machine, with a made-up
key and a certificate made for the test. Nothing goes to the internet and nothing costs money."""

import importlib.util
import ssl
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
OPENSSL = Path("/usr/bin/openssl")
KEY = "made-up-key-0123456789"


def model_server():
    spec = importlib.util.spec_from_file_location("made_up_model_server", HERE / "mac_vm" / "model_server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Listed:
    """The list of models that the page has (app/models.py)."""

    def __init__(self):
        self.entries = []

    def _entries(self):
        return self.entries

    def _fresh(self):
        pass


@unittest.skipUnless(sys.platform != "win32" and OPENSSL.exists(), "not on Windows, and with openssl")
class Cloud(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        folder = Path(cls.temp.name)
        subprocess.run([OPENSSL, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=made-up",
                        "-addext", "subjectAltName=IP:127.0.0.1", "-keyout", folder / "key", "-out", folder / "cert"],
                       check=True, capture_output=True)  # fmt: skip
        cls.server = model_server().serve(0, key=KEY)
        mine = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        mine.load_cert_chain(folder / "cert", folder / "key")
        cls.server.socket = mine.wrap_socket(cls.server.socket, server_side=True)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.certificate = folder / "cert"
        cls.url = f"https://127.0.0.1:{cls.server.server_address[1]}/v1"

    def setUp(self):
        from app import cloud_models
        from harness import cloud

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.keys = self.data / "Cloud"
        (self.data / "storage").mkdir()
        home = mock.patch.object(cloud, "home", lambda: self.keys)
        home.start()
        self.addCleanup(home.stop)
        self.trust = ssl.create_default_context(cafile=self.certificate)
        self.listed = Listed()
        self.cloud, self.app = cloud, cloud_models
        self.page = self.made(self.trust)

    def made(self, tls):
        out = self.app.Outside(folder=lambda: self.keys, tls=tls, list_text=lambda _entries: "")
        return self.app.CloudModels(self.data, lambda: None, self.listed, out)

    def ask(self, act, page=None, **body):
        return (page or self.page).answer("POST", f"/api/cloud/{act}", body)

    def added(self, tokens: int):
        status, said = self.ask("list", provider=self.app.OWN, url=self.url, key=KEY)
        self.assertEqual((status, [one["id"] for one in said["models"]]), (200, ["made-up-model"]))
        chosen = {"ask": said["ask"], "model": "made-up-model", "context": 32768, "limits": {"tokens": tokens}, "pictures": True}
        status, said = self.ask("test", **chosen)
        self.assertEqual((status, said["good"]), (200, True), said)
        self.assertEqual(self.ask("add", **chosen)[0], 200)
        return self.page.known()[0]

    def test_a_certificate_that_nobody_vouches_for_is_refused(self):
        status, said = self.ask("list", self.made(None), provider=self.app.OWN, url=self.url, key=KEY)
        self.assertEqual((status, said["models"]), (200, []))
        self.assertIn("No answer", said["said"])

    def test_plain_http_to_the_internet_is_refused(self):
        for url in ("http://example.com/v1", "http://203.0.113.9/v1"):
            self.assertEqual(self.ask("list", provider=self.app.OWN, url=url, key=KEY)[0], 409)

    def test_the_key_is_kept_for_this_account_alone_and_never_told(self):
        connection = self.added(1_000_000)
        self.assertEqual(self.cloud.key_of(connection), KEY)
        for file in self.keys.rglob("*"):
            if file.suffix == ".key":
                self.assertEqual(stat.S_IMODE(file.stat().st_mode) & 0o077, 0, file.name)
            elif file.is_file():
                self.assertNotIn(KEY.encode(), file.read_bytes(), file.name)
        self.assertNotIn(KEY, str(self.page.providers()))

    def test_the_daily_limit_holds_a_run_back_before_it_asks(self):
        from harness import cloud_money
        from harness.cloud_failures import NeedsOwner
        from harness.config import Settings

        connection = self.added(40_000)
        folder = self.data / "life"
        money = cloud_money.Money(self.keys)
        client = self.app.cloud_client.CloudModel(
            Settings(folder, folder, **self.cloud.profile(connection)), connection, money,
            key=lambda: KEY, tls=ssl.create_default_context(cafile=self.certificate))  # fmt: skip
        question = self.page._question("What do you say? " + "word " * 1500)
        with client.http:
            replies = 0
            with self.assertRaises(NeedsOwner) as why:
                for _ in range(50):
                    asked = len(self.server.mind.log)
                    client.create(model="made-up-model", **question, max_tokens=4096)
                    replies += 1
        self.assertGreaterEqual(replies, 1, why.exception)
        self.assertEqual(len(self.server.mind.log), asked)
        self.assertIn("daily limit", str(why.exception))
        self.assertLessEqual(money.today(connection)["tokens"], 40_000)
        self.assertFalse(money.may_go_on(connection, why.exception.facts))
        money.set_limits(connection, cloud_money.Limits(5.0, 1_000_000))
        self.assertTrue(money.may_go_on(connection, why.exception.facts))


if __name__ == "__main__":
    unittest.main()
