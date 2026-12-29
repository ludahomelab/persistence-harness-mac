"""The icon in the menu bar, and what a double-click on the app starts (macos/bundle.py).

    python -m macos.menu [--hidden | --stop | --quit | --emergency]

It starts the background host (app/host.py), opens the page in the browser, and shows whether a run
works. There is one of it: a second one hands its wish to the first and ends. It never owns a run:
only Stop, Quit and Emergency stop end one, and Quit says so before. What Tray.cs is on Windows."""

import argparse
import fcntl
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

from harness.sandbox_paths import support
from vm.private import private_folder

from . import bundle, notice
from .back_host import DOWN, NOT_KNOWN, OVER, READY, SILENT, STARTING, BackHost, NoAnswer

HERE = Path(__file__).resolve().parents[1]
NAME = "Persistence Harness"
WORDS = {STARTING: "starting", SILENT: "does not answer", DOWN: "not working", OVER: "closed"}
# SF Symbols, which are part of macOS itself.
PICTURES = {
    "working": "brain.head.profile",
    "idle": "moon.zzz",
    "attention": "exclamationmark.triangle",
}
ASK_SECONDS = 330


def line_of(phase: str, state: dict) -> str:
    """The first line of the menu: which run, and whether it works."""
    if phase != READY:
        words = WORDS[phase]
    else:
        words = state.get("line") or ("running" if state.get("working") else "stopped")
    run = state.get("run") or ""
    return f"{run}: {words}" if run else f"{words[:1].upper()}{words[1:]}"


def kind_of(phase: str, state: dict) -> str:
    if phase in (DOWN, SILENT) or state.get("attention"):
        return "attention"
    return "working" if phase == READY and state.get("working") else "idle"


# ---- one of it, and what the others tell it


def _socket() -> Path:
    return support() / "host" / "menu.sock"


def tell(wish: str) -> str | None:
    """What the open one answers. None: none is open."""
    with socket.socket(socket.AF_UNIX) as line:
        line.settimeout(ASK_SECONDS)
        try:
            line.connect(str(_socket()))
            line.sendall(wish.encode() + b"\n")
            return line.makefile("r", encoding="utf-8").readline().strip() or None
        except OSError:
            return None


def hear(answer) -> None:
    """Listens for the others, on a thread of its own. The folder is the owner's alone."""
    path = _socket()
    path.unlink(missing_ok=True)
    listener = socket.socket(socket.AF_UNIX)
    listener.bind(str(path))
    path.chmod(0o600)
    listener.listen(4)

    def one(line):
        with line:
            line.settimeout(ASK_SECONDS)
            try:
                wish = line.makefile("r", encoding="utf-8").readline().strip()
                line.sendall((answer(wish) or "").encode() + b"\n")
            except OSError:
                pass

    def work():
        while True:
            line, _ = listener.accept()
            threading.Thread(target=one, args=(line,), daemon=True).start()

    threading.Thread(target=work, daemon=True, name="the others").start()


def emergency() -> tuple[bool, str]:
    """Never asks the background host: this must work when nothing else does."""
    try:
        done = subprocess.run(
            [str(HERE / "macos" / "emergency-stop.sh")], cwd=HERE, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, errors="replace", timeout=300, check=False,
        )  # fmt: skip
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"The emergency stop could not be run ({error}). Shut this Mac down to end everything."
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    return done.returncode == 0, "\n".join(lines[-3:])


# ---- without the icon: for the scripts, when no icon is there


def alone(wish: str) -> int:
    if wish == "emergency":
        good, said = emergency()
        print(said)
        return 0 if good else 1
    host = BackHost(support())
    if not host.find():
        print("The program is not open.")
        return 0
    if wish == "stop":
        return _stopped(host)
    left = host.quit()
    print("Closed." if left is None else f"Still there: {left}")
    if host.note:
        print(host.note)
    return 0 if left is None else 1


def _stopped(host: BackHost) -> int:
    """Asks for the stop and waits until nothing works any more."""
    if not host.stop_run():
        print("Not every run could be asked to stop. macos/emergency-stop.sh ends everything at once.")
        return 1
    until = time.monotonic() + ASK_SECONDS
    while time.monotonic() < until:
        try:
            if not host.ask("GET", "/host/state?after=0", seconds=10).get("working"):
                print("Stopped. The program and its page are still open.")
                return 0
        except NoAnswer:
            break
        time.sleep(0.5)
    print("It is not known whether the run has stopped. macos/emergency-stop.sh ends everything at once.")
    return 1


# ---- the icon


def run(hidden: bool) -> int:
    import objc
    from AppKit import (
        NSAlert,
        NSAlertFirstButtonReturn,
        NSApplication,
        NSApplicationActivationPolicyAccessory,
        NSImage,
        NSMenu,
        NSMenuItem,
        NSStatusBar,
        NSVariableStatusItemLength,
        NSWorkspace,
    )
    from Foundation import NSURL, NSObject
    from PyObjCTools import AppHelper

    host = BackHost(support())
    later = AppHelper.callAfter

    class Icon(NSObject):
        def applicationDidFinishLaunching_(self, _note):
            self.phase, self.state = STARTING, {}
            self.wants_page, self.leaving, self.told = not hidden, False, 0
            self.shown = ""
            self.item = NSStatusBar.systemStatusBar().statusItemWithLength_(NSVariableStatusItemLength)
            menu = NSMenu.alloc().initWithTitle_(NAME)
            menu.setAutoenablesItems_(False)
            self.line = self._add(menu, "Starting", None)
            self.line.setEnabled_(False)
            menu.addItem_(NSMenuItem.separatorItem())
            self.open_item = self._add(menu, "Open", "open:")
            self.stop_item = self._add(menu, "Stop", "stop:")
            self._add(menu, f"Quit {NAME}", "quit:")
            menu.addItem_(NSMenuItem.separatorItem())
            self._add(menu, "Emergency stop…", "emergency:")
            self.item.setMenu_(menu)
            self._show()
            hear(self._wish)
            host.watch(lambda phase, state: later(self._changed, phase, state))

        @objc.python_method
        def _add(self, menu, words, act):
            item = menu.addItemWithTitle_action_keyEquivalent_(words, act, "")
            item.setTarget_(self)
            return item

        # -- what is shown

        @objc.python_method
        def _show(self):
            line = "Stopping the run and closing" if self.leaving else line_of(self.phase, self.state)
            self.line.setTitle_(line[:80])
            self.stop_item.setEnabled_(self.phase == READY and bool(self.state.get("working")) and not self.leaving)
            self.open_item.setEnabled_(not self.leaving)
            self.item.button().setToolTip_(f"{NAME}: {line[:120]}")
            kind = kind_of(self.phase, self.state)
            if kind != self.shown:
                self.shown = kind
                picture = NSImage.imageWithSystemSymbolName_accessibilityDescription_(PICTURES[kind], f"{NAME}, {kind}")
                if picture is None:
                    self.item.button().setTitle_({"working": "PH ▶", "idle": "PH", "attention": "PH !"}[kind])
                else:
                    picture.setTemplate_(True)
                    self.item.button().setImage_(picture)

        @objc.python_method
        def _changed(self, phase, state):
            if phase == OVER:
                return self._end()
            turned, self.phase = phase != self.phase, phase
            if state is not None:
                self.state = state
            self._show()
            if self.leaving:
                return
            if phase == READY:
                if self.wants_page:
                    self._page()
                    self._first_notice()
                news = state.get("notice") or {}
                if news and news.get("id") != self.told:
                    self.told = news["id"]
                    self._notify(news.get("title", NAME), news.get("text", ""))
            elif phase == DOWN and turned:
                again = self._ask(
                    f"{NAME} needs attention",
                    f"Its background part could not be started. A run that is working goes on. What it said is in {host.log}",
                    "Try again", "Close",
                )  # fmt: skip
                if again == 0:
                    host.restart()

        @objc.python_method
        def _notify(self, title, words):
            """macOS's own notice (macos/notice.py). Nothing waits for it."""
            notice.show(bundle.place() / notice.INSIDE, title, words)

        @objc.python_method
        def _first_notice(self):
            """macOS asks its owner once whether this app may show any. So one is shown while its owner is there."""
            asked = support() / "host" / "notices-asked"
            if not asked.exists():
                asked.touch(0o600)
                self._notify(NAME, "A notice like this one tells you when a run needs you.")

        @objc.python_method
        def _ask(self, title, words, *choices) -> int:
            alert = NSAlert.alloc().init()
            alert.setMessageText_(title)
            alert.setInformativeText_(words)
            for choice in choices:
                alert.addButtonWithTitle_(choice)
            NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
            return alert.runModal() - NSAlertFirstButtonReturn

        # -- what its owner asks for

        @objc.python_method
        def _page(self):
            """The ready page comes to the front; one that is still starting opens as soon as it can."""
            if self.leaving:  # (its page is gone: a window about that would keep this copy from ending)
                return None
            self.wants_page = self.phase != READY
            if self.phase in (DOWN, SILENT):
                self.wants_page = True
                return host.restart()
            if self.wants_page:
                return None

            def ask():
                address = host.entry()
                later(self._opened, address)

            threading.Thread(target=ask, daemon=True).start()

        @objc.python_method
        def _opened(self, address):
            # (not by a command, whose words other accounts of this Mac could read)
            if address is None or not NSWorkspace.sharedWorkspace().openURL_(NSURL.URLWithString_(address)):
                self._ask("The page could not be opened", "The background part or the browser did not answer. Try Open again.", "OK")

        def open_(self, _sender):
            self._page()

        def applicationShouldHandleReopen_hasVisibleWindows_(self, _app, _windows):
            self._page()
            return False

        def stop_(self, _sender):
            def ask():
                if not host.stop_run():
                    later(self._ask, "Not every run could be asked to stop",
                          "Look on the page what still works, or use the emergency stop.", "OK")  # fmt: skip

            threading.Thread(target=ask, daemon=True).start()

        def quit_(self, _sender):
            if self.leaving:
                return
            if self.phase != READY:
                if self._ask("Close the program?",
                             "Its background part does not answer now, so it is not known whether a run works. Closing ends "
                             "only this icon. A run that is working would go on.", "Close the icon", "Cancel") == 0:  # fmt: skip
                    host.end_if_started_here()
                    self._end()
                return
            if self.state.get("working"):
                run = f"“{self.state['run']}”" if self.state.get("run") else "The run"
                if self._ask("A run is working",
                             f"Quit stops the run. {run} is stopped properly first, with everything its AI has started. This can "
                             "take a few minutes. To let it go on, choose Cancel: the page can be closed, and the run goes on "
                             "with this icon.", "Stop the run and quit", "Cancel") != 0:  # fmt: skip
                    return
            self._leave()

        @objc.python_method
        def _leave(self, answered=None):
            self.leaving = True
            self._show()

            def work():
                left = host.quit()
                if answered is not None:
                    answered.append(left)
                later(self._left, left, answered is None)

            threading.Thread(target=work, daemon=True).start()

        @objc.python_method
        def _left(self, left, ask):
            if left is None:
                if host.note and ask:
                    self._ask("Closed, with one thing left", host.note, "OK")
                return self._end()
            self.leaving = False
            self._show()
            if ask:
                words = "The background part did not answer." if left == NOT_KNOWN else f"Still there: {left}."
                if self._ask("Not everything could be stopped", f"{words}\n\nThe program stays open. The emergency stop ends "
                             "everything at once.", "OK", "Emergency stop") == 1:  # fmt: skip
                    self._emergency()

        def emergency_(self, _sender):
            if self._ask("Emergency stop?", "Every run on this Mac is ended at once, without saving first. To end one properly, "
                         "use Stop.", "Emergency stop", "Cancel") == 0:  # fmt: skip
                self._emergency()

        @objc.python_method
        def _emergency(self):
            def work():
                good, said = emergency()
                later(self._ask, "Everything is stopped" if good else "Not everything is known to be stopped", said, "OK")

            threading.Thread(target=work, daemon=True).start()

        # -- what the others tell

        @objc.python_method
        def _wish(self, wish):
            """On a thread of its own. The scripts and a second opening come through here."""
            if wish == "open":
                later(self._page)
                return "opened"
            if wish == "state":
                return line_of(self.phase, self.state)
            if wish == "quit":
                answered = []
                later(self._leave, answered)
                until = time.monotonic() + ASK_SECONDS - 10
                while not answered and time.monotonic() < until:
                    time.sleep(0.1)
                return "closed" if answered == [None] else f"still there: {(answered or [NOT_KNOWN])[0]}"
            return "not understood"

        @objc.python_method
        def _end(self):
            host.ends.set()
            _socket().unlink(missing_ok=True)
            NSStatusBar.systemStatusBar().removeStatusItem_(self.item)
            # (a moment for the answer to whoever asked for the end)
            AppHelper.callLater(0.3, AppHelper.stopEventLoop)

    app = NSApplication.sharedApplication()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    icon = Icon.alloc().init()
    app.setDelegate_(icon)
    AppHelper.runEventLoop(installInterrupt=False)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m macos.menu", allow_abbrev=False)
    what = parser.add_mutually_exclusive_group()
    for name in ("hidden", "stop", "quit", "emergency", "state"):
        what.add_argument(f"--{name}", action="store_true")
    given, _ = parser.parse_known_args(argv)  # (macOS adds words of its own when it opens an app)
    if os.geteuid() == 0:
        print("This was started as root. Start it as yourself, without sudo.", file=sys.stderr)
        return 1
    private_folder(support() / "host")
    wish = next((name for name in ("stop", "quit", "emergency", "state") if getattr(given, name)), "")
    if wish:
        said = tell(wish) if wish in ("quit", "state") else None
        if said is None:
            return alone(wish) if wish != "state" else 1
        print(said)
        return 0 if said == "closed" or wish == "state" else 1
    with (support() / "host" / "menu.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            for _ in range(50):  # (the other one may be just opening)
                if given.hidden or tell("open"):
                    return 0
                time.sleep(0.1)
            return 1
        return run(given.hidden)


if __name__ == "__main__":
    sys.exit(main())
