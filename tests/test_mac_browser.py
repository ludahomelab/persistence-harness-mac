"""The AI's browser on a Mac (macos/small/browser), with a real Chrome where there is one."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
LOADED = Path(os.environ.get("AI_BROWSER_FOR_TESTS", "/Users/Shared/PersistenceHarness/browser"))
if not LOADED.is_dir() and "PERSISTENCE_SUPPORT" in os.environ:
    LOADED = Path(os.environ["PERSISTENCE_SUPPORT"]) / "browser"
BROWSERS = LOADED.glob("*/chrome-headless-shell-*/chrome-headless-shell")
PAGE = (
    "data:text/html,<title>one</title><input id=a style=position:absolute;left:0;top:0;width:300px;height:40px>"
    '<button style=position:absolute;left:0;top:100px;width:300px;height:60px onclick="document.title=a.value">set</button>'
)


@unittest.skipUnless(any(BROWSERS), "the AI's browser is not here")
class Browser(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.addCleanup(self.go, "close", good=None)

    def go(self, *words, good=True):
        done = subprocess.run(
            [sys.executable, "-I", str(HERE / "macos/small/browser"), *words], capture_output=True, text=True, timeout=100,
            env={"HOME": str(self.home), "TMPDIR": str(self.home), "PATH": os.environ["PATH"], "BROWSER_FOLDER": str(LOADED)},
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


@unittest.skipIf(sys.platform == "win32", "not on Windows")
class WhetherItRuns(unittest.TestCase):
    def tried(self, *ends):
        """try_it with a sandbox that is not there: each trial ends in one of these ways."""
        sys.path[:0] = [str(HERE)]
        from harness import sandbox_world
        from macos import ai_browser

        folder = Path(tempfile.mkdtemp()).resolve() / "browser"
        self.addCleanup(shutil.rmtree, folder.parent)
        there = folder / "1.2.3.4" / f"{ai_browser.NAME}-mac-x64" / ai_browser.NAME
        there.parent.mkdir(parents=True)
        there.touch()
        (folder / "works").touch()
        runs = mock.Mock(side_effect=[SimpleNamespace(output=o, exit_code=e) if o != "off" else OSError("off") for o, e in ends])
        with mock.patch.object(sandbox_world, "Box"), mock.patch.object(sandbox_world, "SandboxShell") as shell, \
             contextlib.redirect_stderr(io.StringIO()) as said:  # fmt: skip
            shell.return_value.run = runs
            self.assertEqual(ai_browser.main([str(folder), "try"]), 0)
        self.assertEqual([one.name for one in folder.parent.iterdir()], ["browser"])
        return sorted(one.name for one in folder.iterdir()), said.getvalue()

    def test_the_ai_gets_a_screen_only_where_it_ran(self):
        self.assertEqual(self.tried(("about:blank\ntwo\n", 0)), (["1.2.3.4", "works"], ""))
        self.assertEqual(self.tried(("the browser has ended", 1), ("x\ntwo", 0))[0], ["1.2.3.4", "works"])
        there, said = self.tried(("a", 1), ("the browser has ended", 1))
        self.assertEqual(there, [])
        self.assertIn("(the browser has ended), so it was deleted again", said)
        there, said = self.tried(("off", 1))
        self.assertEqual(there, ["1.2.3.4"])
        self.assertIn("could not be tried (off)", said)


class WhereItComesFrom(unittest.TestCase):
    def test_only_the_newest_stable_one_and_only_from_google(self):
        sys.path[:0] = [str(HERE)]
        from macos import ai_browser

        def said(version="159.0.1.2", place=ai_browser.FROM):
            files = [{"platform": one, "url": f"{place}{version}/{one}/x-{one}.zip"} for one in ("linux64", "mac-arm64", "mac-x64")]
            return {"channels": {"Stable": {"version": version, "downloads": {ai_browser.NAME: files}}}}

        self.assertEqual(ai_browser.newest(said(), "x86_64"), ("159.0.1.2", f"{ai_browser.FROM}159.0.1.2/mac-x64/x-mac-x64.zip"))
        self.assertIn("mac-arm64", ai_browser.newest(said(), "arm64")[1])
        for wrong in (said(place="https://example.com/"), said("../../x")):
            with self.assertRaises(ValueError):
                ai_browser.newest(wrong, "x86_64")


if __name__ == "__main__":
    unittest.main()
