"""The parts of the Mac version that can be tried by themselves. Those that need nothing of macOS run anywhere but
on Windows. All data here is made up."""

import asyncio
import os
import plistlib
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import suppress
from pathlib import Path
from unittest import mock

from harness.cut import cut

ROOT = Path(__file__).resolve().parents[1]
UNIX, MAC = sys.platform != "win32", sys.platform == "darwin"
if UNIX:
    sys.path.insert(1, str(ROOT / "vm"))
    import egress_proxy

    from harness import place, sandbox_paths, sandbox_world
    from macos import notice, packages


@unittest.skipUnless(UNIX, "not on Windows")
class Packages(unittest.TestCase):
    TEXT = "# a note\nonnxruntime==1.32.0\nwin32_setctime==1.2.1\nnumpy==2.5.5\n"

    def test_apple_silicon_has_the_same_as_windows(self):
        self.assertEqual(packages.wanted("arm64", self.TEXT), ["onnxruntime==1.32.0", "numpy==2.5.5", *packages.MORE])

    def test_intel_has_the_last_that_is_made_for_it(self):
        self.assertEqual(packages.wanted("x86_64", self.TEXT), ["onnxruntime==1.23.2", "numpy==2.5.5", *packages.MORE])

    def test_the_real_list_names_what_is_replaced(self):
        names = [line.partition("==")[0] for line in packages.LIST.read_text("utf-8").splitlines()]
        for name in (*packages.INTEL, *packages.NOT_HERE):
            self.assertIn(name, names)


@unittest.skipUnless(UNIX, "not on Windows")
class SmallPrograms(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        for name, text in sandbox_world._SMALL.items():
            (self.folder / name).write_text(text)
            (self.folder / name).chmod(0o755)

    def run_one(self, *words):
        began = time.monotonic()
        code = subprocess.run([str(self.folder / words[0]), *words[1:]], stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=20).returncode
        return code, time.monotonic() - began

    def test_setsid_goes_on_at_once_with_f(self):
        for flag in ("-f", "--fork"):
            code, seconds = self.run_one("setsid", flag, "sleep", "3")
            self.assertEqual(code, 0)
            self.assertLess(seconds, 2)

    def test_setsid_waits_with_w_and_gives_the_code(self):
        self.assertEqual(self.run_one("setsid", "-w", "sh", "-c", "exit 5")[0], 5)
        self.assertEqual(self.run_one("setsid", "-fw", "sh", "-c", "exit 4")[0], 4)

    def test_nohup_gives_the_code(self):
        self.assertEqual(self.run_one("nohup", "sh", "-c", "exit 3")[0], 3)
        self.assertEqual(self.run_one("nohup")[0], 127)


@unittest.skipUnless(UNIX, "not on Windows")
class Filter(unittest.TestCase):
    def test_it_is_the_one_of_windows_and_is_given_no_key(self):
        command = sandbox_world.filter_command(Path("/x/life"), 42, "UTC")
        self.assertEqual(command[1:3], ["-I", str(ROOT / "vm" / "egress_proxy.py")])
        self.assertEqual(command[command.index("--qemu-pid") + 1], "42")
        with mock.patch.dict(os.environ, {"HARNESS_MODEL_API_KEY": "k", "ANOTHER_KEY": "k"}):
            self.assertNotIn("k", sandbox_world._filter_env().values())

    def test_its_switch_is_where_it_looks(self):
        life = Path("/x/life")
        logs = sandbox_paths.filter_logs(life)
        self.assertEqual(logs.parent.parent / egress_proxy.SWITCH_FILE, sandbox_paths.internet_file(life))

    def test_a_connection_that_is_cut_off_ends_hard(self):
        """What was not delivered yet is thrown away, and the other side is told so. On a Mac now and then
        it is not told: macOS believes a reset only when it fits what has arrived, and else asks back at most
        so often. It never takes it for an ordinary end, and that is what counts."""

        async def go():
            ended, begun = asyncio.get_running_loop().create_future(), asyncio.Event()

            async def other(reader, _writer):
                begun.set()
                try:
                    await asyncio.sleep(0.2)
                    while await reader.read(65536):
                        pass
                    ended.set_result("an ordinary end")
                except ConnectionResetError:
                    ended.set_result("reset")

            server = await asyncio.start_server(other, "127.0.0.1", 0)
            _reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
            await begun.wait()  # (macOS takes back a connection that ends before it was let in)
            writer.write(b"x" * 300_000)
            egress_proxy.cut_off(writer)
            try:
                return await asyncio.wait_for(ended, 5)
            except TimeoutError:
                return "nothing more"

        self.assertIn(asyncio.run(go()), ("reset", "nothing more") if MAC else ("reset",))

    @unittest.skipUnless(MAC, "asks macOS")
    def test_what_the_other_side_has_confirmed(self):
        async def go():
            async def other(_reader, _writer):
                await asyncio.sleep(60)

            server = await asyncio.start_server(other, "127.0.0.1", 0, limit=1024)
            _reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
            writer.write(b"x" * 100)
            for _ in range(100):
                if egress_proxy.confirmed(writer, 100) == 100:
                    break
                await asyncio.sleep(0.02)
            self.assertEqual(egress_proxy.confirmed(writer, 100), 100)
            writer.write(b"x" * 20_000_000)
            await asyncio.sleep(0.3)
            self.assertLess(egress_proxy.confirmed(writer, 20_000_100), 20_000_100)

        asyncio.run(go())

    @unittest.skipUnless(MAC, "asks macOS")
    def test_a_process_is_followed_to_its_end(self):
        import macproc

        child = subprocess.Popen(["/bin/sleep", "0.5"])
        held = macproc.open_process(child.pid)
        self.assertTrue(held.alive())
        child.wait()
        self.assertFalse(held.alive())

    @unittest.skipUnless(MAC, "asks macOS")
    def test_the_cards_of_this_mac(self):
        import macproc

        loop = macproc.adapter_facts(socket.if_nametoindex("lo0"))
        self.assertTrue(egress_proxy.not_physical(loop))
        self.assertIn("127.0.0.1", macproc.own_addresses())
        self.assertEqual(macproc.interface_for("127.0.0.1"), socket.if_nametoindex("lo0"))


@unittest.skipUnless(UNIX, "not on Windows")
class Places(unittest.TestCase):
    def test_the_filter_can_read_the_place_file_by_itself(self):
        """It is loaded by its path, with no package around it (vm/relay_wall.py)."""
        text = (ROOT / "harness" / "place.py").read_text("utf-8")
        self.assertFalse(re.findall(r"^from \.|^import harness|^from harness", text, re.M))

    def test_the_folder_for_a_test(self):
        with mock.patch.dict(os.environ, {place.SUPPORT_VARIABLE: "/x/y"}):
            self.assertEqual(sandbox_paths.support(), Path("/x/y"))
            self.assertEqual(sandbox_paths.owners(), Path("/x/y/owner"))


class WhatTheAIIsTold(unittest.TestCase):
    def test_a_screen_is_only_spoken_of_where_there_is_one(self):
        """The browser may not run on a Mac. Then the AI has no tool for a screen, and does not hear of one."""
        for name in ("description_2.md", "description_3.md"):
            lines = (ROOT / "descriptions" / name).read_text("utf-8").splitlines()
            for screen in (True, False):
                there = {"vm": True, "sandbox": True, "linux_vm": False, "screen": screen, "no_screen": not screen, "sandbox_screen": screen}
                told = " ".join(line for line in lines if (tag := re.match(r"\[(\w+)\] ", line)) and there.get(tag[1]))
                self.assertEqual("{t_desktop}" in told, screen, name)


@unittest.skipUnless(UNIX, "not on Windows")
class TheSearchModel(unittest.TestCase):
    def test_the_installer_says_whether_it_was_loaded_or_was_there(self):
        import contextlib
        import io

        from app import fetch
        from macos import search_model

        for stages, words in ((("check", "done"), "  It is here already, and checked.\n"), (("download", "check", "done"), "  0 %\n  10 %\n")):
            def part(_id, home, _parts, hooks, stages=stages):
                home.mkdir(parents=True)
                for stage in stages:
                    for done in (1, 200_000_000):
                        hooks.progress(fetch.Progress("embed", "model", done, 1_300_000_000, stage))

            with tempfile.TemporaryDirectory() as folder, mock.patch.object(fetch, "fetch_part", part), \
                 contextlib.redirect_stdout(io.StringIO()) as said:  # fmt: skip
                self.assertEqual(search_model.main([folder]), 0)
            self.assertEqual(said.getvalue(), words)


class ACutRead(unittest.TestCase):
    """A thread that waits for a server has to end at once when the reply is cut, each time. On macOS
    it did not always, when the socket was closed right after it was shut."""

    def test_the_thread_that_reads_ends(self):
        for number in range(300):
            ours, theirs = socket.socketpair() if number % 2 else self.pair()
            ours.settimeout(20)
            ended = threading.Event()

            def read(one=ours, done=ended):
                with suppress(OSError):
                    one.recv(10)
                done.set()

            threading.Thread(target=read, daemon=True).start()
            if number % 3:
                time.sleep(0.002)
            cut(ours)
            self.assertTrue(ended.wait(5), f"the {number}. one still waits")
            ours.close()
            theirs.close()

    def pair(self):
        with socket.create_server(("127.0.0.1", 0)) as door:
            ours = socket.create_connection(door.getsockname())
            return ours, door.accept()[0]


@unittest.skipUnless(UNIX, "not on Windows")
class PathsOfTheModel(unittest.TestCase):
    def test_its_names_lead_to_its_folders_and_others_do_not(self):
        shell = sandbox_world.SandboxShell(sandbox_world.Box(Path("/r"), Path("/r/world")))
        for given, meant in {
            "cat /memory/a": "cat /r/world/memory/a",
            "ls /tmp": "ls /r/sandbox/workspace/tmp",
            "ls /private/tmp": "ls /private/tmp",
            "cat /tmpfile $HOME/tmp": "cat /tmpfile $HOME/tmp",
            "echo a>/home/sandbox/x": "echo a>/r/sandbox/workspace/home/x",
        }.items():
            self.assertEqual(shell.guest_paths(given), meant)


@unittest.skipUnless(MAC, "macOS's own temporary folder")
class CheckpointOnAMac(unittest.TestCase):
    """macOS names its temporary folder through /var, a link. A checkpoint refuses links, and so refused every run."""

    def test_the_temporary_folder_of_macos_is_taken(self):
        from scripts import checkpoint

        with tempfile.TemporaryDirectory(dir="/var/tmp") as folder, mock.patch.object(tempfile, "tempdir", folder):
            self.assertEqual(checkpoint._scratch("/Users/Shared/made-up/life", None), Path(folder).resolve())

    def test_the_home_folder_of_the_ai_is_left_out(self):
        """Its links and the socket of its browser stopped every checkpoint, and going back removed its newer files."""
        from scripts import checkpoint

        with tempfile.TemporaryDirectory(dir="/private/tmp") as folder:
            life = Path(folder)
            home = life / "sandbox" / "workspace" / "home"
            home.mkdir(parents=True)
            (life / "life.toml").write_text("")
            (home / "a file").write_text("made by the AI")
            (home / "a link").symlink_to("/usr/bin/true")
            with socket.socket(socket.AF_UNIX) as door:
                door.bind(str(life / "sandbox" / "s"))
                files, left_out = checkpoint._walk(life)
        self.assertEqual(files, ["life.toml"])
        self.assertEqual([one["path"] for one in left_out], ["sandbox/"])

    def test_a_link_that_is_asked_for_is_refused_as_before(self):
        from scripts import checkpoint

        with self.assertRaises(checkpoint.CheckpointError):
            checkpoint._scratch("/Users/Shared/made-up/life", Path("/tmp"))


@unittest.skipUnless(UNIX, "not on Windows")
class FilesForTheAI(unittest.TestCase):
    def test_a_message_with_a_file_is_told_as_on_windows(self):
        """With a list in place of names, the page could show no messages and no runs any more."""
        import hashlib

        from harness.sandbox_files import SandboxGuest

        with tempfile.TemporaryDirectory() as folder:
            guest = SandboxGuest(Path(folder))
            guest.put("a", [(0, 0, 3, [b"abc"])], 3)
            one = {"n": 0, "path": "a file.txt", "sha256": hashlib.sha256(b"abc").hexdigest()}
            self.assertEqual(guest.check("a", [one], 3), ([], {}))


@unittest.skipUnless(UNIX, "not on Windows")
class BackupsElsewhere(unittest.TestCase):
    def test_the_settings_of_a_run_with_an_account_of_its_own_go_with_them(self):
        """A name was missing here, so no backup was ever made in a folder that the owner had chosen."""
        from types import SimpleNamespace

        from harness import backup, backup_places, internet_switch

        with tempfile.TemporaryDirectory() as folder:
            run, elsewhere = Path(folder) / "run", Path(folder) / "elsewhere"
            internet = internet_switch.choice_file(run)
            internet.parent.mkdir(parents=True)
            elsewhere.mkdir()
            (run / "life.toml").write_text('world = "sandbox"\n')
            internet.write_text('{"on": false, "id": "' + "0" * 32 + '", "changes": []}')
            backup.keep_settings(SimpleNamespace(data_dir=run / "data", world="sandbox"), backup_places.Placed(elsewhere, "A run"))
            kept = {p.name for p in (elsewhere / backup.SETTINGS_FOLDER).iterdir()}
            self.assertLessEqual({"life.toml", internet_switch.RECORD}, kept)


@unittest.skipUnless(UNIX, "Windows keeps an open file")
class ThePagesConnections(unittest.TestCase):
    WRITER = (
        "import sqlite3, sys\n"
        "db = sqlite3.connect(sys.argv[1])\n"
        "db.execute('PRAGMA journal_mode=WAL')\n"
        "db.execute('CREATE TABLE IF NOT EXISTS t(x TEXT)')\n"
        "db.executemany('INSERT INTO t VALUES (?)', [('x' * 500,)] * int(sys.argv[2]))\n"
        "db.commit()\n"
        "db.close()\n"
    )

    def write(self, file, rows):
        subprocess.run([sys.executable, "-c", self.WRITER, str(file), str(rows)], check=True)

    def test_a_log_that_was_deleted_under_them(self):
        """Opening the archive as a plain file took their locks away, and the run's stop then deleted its log."""
        from ui.db import ReadOnlyDb

        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "life.db"
            self.write(file, 50)
            page = ReadOnlyDb(file)
            self.addCleanup(page.close)
            self.assertEqual(page.value("SELECT COUNT(*) FROM t"), 50)
            file.read_bytes()
            for more, whole in ((300, 350), (2000, 2350)):
                self.write(file, more)
                self.assertEqual(page.value("SELECT COUNT(*) FROM t"), whole)

    def test_going_back_opens_no_database_as_a_file(self):
        from harness import checkpoint_load

        with tempfile.TemporaryDirectory() as folder:
            life, stage = Path(folder) / "life", Path(folder) / "stage"
            for place, words in ((life, b"now"), (stage, b"then")):
                (place / "data").mkdir(parents=True)
                (place / "data" / "life.db").write_bytes(words)
            read = []

            class Backend:
                DATABASES = {Path("data/life.db")}
                _walk = staticmethod(lambda _life: (["data/life.db"], []))
                _sha = staticmethod(lambda path: read.append(path) or "a digest")

            one = checkpoint_load.Loading(life, Backend, lambda _rel: False)
            one._replace = lambda *_: None
            one._files(stage, {"data/life.db": "a digest"})
            self.assertEqual(read, [stage / "data" / "life.db"])


@unittest.skipUnless(MAC and not sandbox_world.account_problem(), "needs the AI's account on a Mac")
class DeletingARun(unittest.TestCase):
    def test_what_the_ai_shut_goes_too(self):
        """No used run could be deleted for good: macOS's find did not know the account by its name in there."""
        from harness import run_removal

        with tempfile.TemporaryDirectory(dir="/Users/Shared") as folder:
            Path(folder).chmod(0o711)
            life = Path(folder) / "life"
            world = life / "world"
            world.mkdir(parents=True)
            sandbox_world.prepare_folders(life, world)
            home = sandbox_paths.guest_home(life)
            made = (
                f"cd '{home}' && mkdir -p a/b && echo x > a/b/c && echo x > d && ln -s /usr/bin/true e && echo x > '{world}/memory/f' "
                "&& chmod -N a/b/c a/b a d; chmod 000 a/b/c a/b a d; chflags uchg d"
            )
            done = sandbox_world._as_user([sandbox_world.SANDBOX_EXEC, "-p", "(version 1)(allow default)", "/bin/bash", "-c", made])
            self.assertEqual(done, 0)
            self.assertEqual(sandbox_world.clear_out(life), "")
            run_removal._delete_run(life)
            self.assertFalse(life.exists())


@unittest.skipUnless(MAC, "macOS's own AppleScript")
class AppleScripts(unittest.TestCase):
    def test_macos_understands_each_of_them(self):
        """What they say of a fault is thrown away, so a word that macOS keeps for itself was never seen."""
        shell = (ROOT / "macos" / "terminal.sh").read_text(encoding="utf-8")
        scripts = {
            "notice": notice.SCRIPT,
            "window": re.search(r"^on run .*?^end run$", shell, re.M | re.S)[0],
        }
        for name, script in scripts.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                done = subprocess.run(
                    ["/usr/bin/osacompile", "-o", f"{folder}/a.scpt", "-e", script],
                    capture_output=True, text=True, check=False,
                )  # fmt: skip
                self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_small_app_for_notices_has_a_name_of_its_own(self):
        """As Script Editor's, macOS showed none and asked nobody."""
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / "one" / "A test.app"
            notice.make(app)
            about = plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
            self.assertEqual((about["CFBundleIdentifier"], about["CFBundleName"]), (notice.ID, notice.NAME))
            self.assertTrue(os.access(app / "Contents" / "MacOS" / about["CFBundleExecutable"], os.X_OK))
            done = subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(app)], capture_output=True, text=True, check=False)
            self.assertEqual(done.returncode, 0, done.stderr)


@unittest.skipUnless(MAC, "macOS's own window")
class FolderWindow(unittest.TestCase):
    def test_its_timer_gives_macos_no_answer(self):
        """With one, AppKit shows "The open file operation failed" after a second."""
        import AppKit

        from macos import choose_folder

        given = []
        timer = mock.Mock()
        timer.timerWithTimeInterval_repeats_block_ = lambda _seconds, _again, block: given.append(block)
        with mock.patch.multiple(AppKit, NSApplication=mock.Mock(), NSOpenPanel=mock.Mock(), NSRunLoop=mock.Mock(), NSTimer=timer):
            choose_folder.show("made up")
        self.assertIsNone(given[0](None))


@unittest.skipUnless(UNIX, "not on Windows")
class AfterARestart(unittest.TestCase):
    """macOS gives a disk another number at each start. The program took its own runs for those of another disk then."""

    def test_the_same_file_is_known_again(self):
        from harness import backup, run_library, run_prepare
        from harness.world import runs

        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder).resolve()
            file, look = home / "a", (Path.lstat, Path.stat)
            file.write_text("made up")

            def seen():
                return (run_library._identity(file), run_library._identity(home, directory=True), run_prepare._directory(home), backup._stamp(file), runs.Ledger(home)._identity())  # fmt: skip

            class Later:
                def __init__(self, info):
                    self.info = info

                def __getattr__(self, name):
                    return getattr(self.info, name) + (name == "st_dev")

            before = seen()
            with mock.patch.object(Path, "lstat", lambda path: Later(look[0](path))), mock.patch.object(Path, "stat", lambda path, **how: Later(look[1](path, **how))):  # fmt: skip
                self.assertEqual(seen(), before)
            file.rename(home / "b")
            file.write_text("made up")
            self.assertNotEqual(run_library._identity(file), before[0])

    def runs_from_before(self, data, number):
        """A place for runs with two runs, as it was made when the number of the disk was still kept."""
        from harness import run_selection
        from macos import first

        def runs():
            storage = data / "storage"
            return run_selection.RunSelection.of_application(None, storage / "registry", initial=data / "first-run", prepared=storage / "prepared", branches=storage / "branches")  # fmt: skip

        with place.as_before(number):
            first.make(data)
            with runs()._connect() as db:
                for key in ("a" * 32, "b" * 32):
                    run = data / "storage" / "prepared" / f"run-{key}"
                    for folder in (run, run / "data", run / "world"):
                        folder.mkdir()
                    (run / "life.toml").write_bytes(first.SETTINGS)
                    db.execute("INSERT INTO runs (run_key,name,kind,signature) VALUES (?,'Made up','prepared',?)", (key, run_selection._inspect(run, stopped=False)[0]))  # fmt: skip
        return runs

    def test_runs_from_before_this_repair_come_along(self):
        from harness.run_selection import SelectionError

        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder).resolve()
            runs = self.runs_from_before(data, 0x1000007 if MAC else data.stat().st_dev)
            (data / "storage" / "prepared" / f"run-{'b' * 32}" / "life.toml").write_bytes(b"# another\nlock_settings = true\n")
            for _ in range(2):  # (the second time as every later start)
                service = runs()
                with service._connect() as db:
                    service._resolve(db, "a" * 32, "a" * 32, stopped=False)
                    with self.assertRaises(SelectionError):
                        service._resolve(db, "b" * 32, "a" * 32, stopped=False)

    def test_another_folder_is_still_refused(self):
        from harness.run_selection import SelectionConflict

        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder).resolve()
            runs = self.runs_from_before(data, 5)  # (a number that no disk of this computer has)
            with self.assertRaises(SelectionConflict):
                runs()

    def test_no_other_place_keeps_the_number_of_a_disk(self):
        known = {"harness/place.py": 2, "harness/backup_places.py": 2, "harness/ownerview.py": 1}  # (the last two compare at one moment only)
        found = {}
        for part in ("app", "harness", "ui", "macos"):
            for path in (ROOT / part).rglob("*.py"):
                if count := path.read_text("utf-8").count(".st_dev"):
                    found[path.relative_to(ROOT).as_posix()] = count
        self.assertEqual(found, known)


if __name__ == "__main__":
    unittest.main()
