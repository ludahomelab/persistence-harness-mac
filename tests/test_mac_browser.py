"""The AI's browser on a Mac (macos/small/browser), with a real Chrome where there is one."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CHROMES = ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/tmp/chromium")
PAGE = (
    "data:text/html,<title>one</title><input id=a style=position:absolute;left:0;top:0;width:300px;height:40px>"
    '<button style=position:absolute;left:0;top:100px;width:300px;height:60px onclick="document.title=a.value">set</button>'
)


@unittest.skipUnless(any(map(os.path.isfile, CHROMES)), "no Chrome on this machine")
class Browser(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.addCleanup(self.go, "close", good=None)

    def go(self, *words, good=True):
        done = subprocess.run(
            [sys.executable, "-I", str(HERE / "macos/small/browser"), *words], capture_output=True, text=True, timeout=100,
            env={"HOME": str(self.home), "TMPDIR": str(self.home), "PATH": os.environ["PATH"]},
        )  # fmt: skip
        if good is not None:
            self.assertEqual(done.returncode == 0, good, done.stderr)
        return (done.stdout if good else done.stderr).strip()

    def title(self):
        return self.go("where").split("\n")[-1]

    def test_it_is_worked_like_a_screen(self):
        self.go("open", PAGE)
        self.assertEqual(self.title(), "one")
        self.go("click", "100", "20")
        self.go("type", "Hello? é")
        self.go("key", "ctrl,a")
        self.go("type64", "QnllIQ==")
        self.go("key", "shift,x")
        self.go("click", "100", "130")
        self.assertEqual(self.title(), "Bye!X")
        self.go("picture", str(self.home / "p.png"))
        self.assertEqual((self.home / "p.png").read_bytes()[:4], b"\x89PNG")
        self.go("type", "data:text/html,<title>two</title>")
        self.assertEqual(self.title(), "two")
        self.go("key", "alt,left")
        self.assertEqual(self.title(), "one")

    def test_what_it_cannot_do_is_said(self):
        self.assertIn("no 'dance'", self.go("dance", good=False))
        self.assertIn("more words", self.go("click", "5", good=False))
        self.assertIn("could not be opened", self.go("open", "http://127.0.0.1:9/", good=False))


if __name__ == "__main__":
    unittest.main()
