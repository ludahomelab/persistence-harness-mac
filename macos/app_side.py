"""What the page's program (app/) does differently on a Mac, in one place: things that exist only on
Windows are said not to be here, instead of failing half way. (After linux/app_side.py.)"""

import contextlib
import os
import subprocess
from http import HTTPStatus

NO_DICTATION = (
    "Dictation is not in the Mac version: its speech program is made for Windows. Use the "
    "dictation of your phone's or computer's own keyboard instead."
)
NO_ENGINE = (
    "The Mac version runs no model by itself. Start the model in its own program, here or on another "
    "computer, then add its address here as a server, or add a model from a cloud provider."
)
MODEL_ACTS = ("remove", "server", "choose")  # what of app/models.py makes sense here
NO_SETUP = "There is no setup to open again here. Open “Install Persistence Harness” once more to repair it"
OWN_PAGE = "https://github.com/ludahomelab/persistence-harness-mac"


class Dictation:
    """In place of app/dictation.py."""

    def __init__(self, _data=None):
        pass

    def answer(self, method: str, _path: str, _body=None, _asker=None) -> tuple:
        if method == "GET":  # (then the page shows no microphone and no page for it, ui/static/microphone.js)
            return HTTPStatus.NOT_FOUND, {"error": NO_DICTATION}
        return HTTPStatus.CONFLICT, {"error": NO_DICTATION}

    def working(self) -> list[str]:
        return []

    def loading(self) -> None:
        return None

    def stop(self) -> None:
        """Nothing is there to be ended."""


class Setup:
    """In place of app/setup.py: macos/install.sh has done all of it."""

    routes = frozenset({"/"})

    def __init__(self, *_given, **_more):
        pass

    def working(self) -> list[str]:
        return []

    def stop(self) -> None:
        """Nothing is there to be ended."""

    def answer(self, *_given) -> tuple:
        words = f"<!doctype html><title>Not installed whole</title><p>{NO_SETUP}."
        return HTTPStatus.SERVICE_UNAVAILABLE, words.encode(), "text/html; charset=utf-8"


def allowed(product: dict) -> dict:
    """Without the two ways to a cloud plan whose sign-in is made for Windows' own programs, and
    without the updates, which are Windows programs. The cloud by a key is not touched."""
    return product | {"chatgpt_plan": False, "claude_code": False, "update_address": "", "address": OWN_PAGE}


class Awake:
    """Keeps the Mac from going to sleep while a run works, by macOS's own caffeinate. It ends with
    this program in whatever way this one ends (-w). The screen may go off."""

    def __init__(self, command=("/usr/bin/caffeinate", "-i", "-w", str(os.getpid()))):
        self._command, self._process = list(command), None

    def keep(self, on: bool) -> None:
        if on and (self._process is None or self._process.poll() is not None):
            with contextlib.suppress(OSError):
                self._process = subprocess.Popen(
                    self._command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
        elif not on and self._process is not None:
            self._process.terminate()
            self._process.wait()
            self._process = None


def lacking() -> list[str]:
    """What the installer should have put here and is not there, in plain words."""
    from harness import place
    from app.setup_work import EMBEDDING_FOLDER
    from harness.sandbox_world import account_problem

    found = ["The AI's own account on this Mac"] if account_problem() else []
    home = place.HERE.embedding
    if home is None or not any((home / EMBEDDING_FOLDER / "snapshots").glob("*/*")):
        found.append("The part that searches the AI's memory")
    return found


def of_the_ai(works) -> list[str]:
    """What the AI's own account still runs here, and its way to the internet: in place of the machine
    that a run has on Windows. `works`: app.host.works."""
    from harness.stopfacts import Fact, from_check
    from harness.sandbox_world import check_programs, check_way_out

    programs, way = "the AI's programs", "the AI's way to the internet"
    return works(
        (programs, Fact(programs, *from_check(*check_programs(), "off", "NOT FROZEN", "running"))),
        (way, Fact(way, *from_check(*check_way_out(), "cut", "NOT CUT", "open"))),
    )
