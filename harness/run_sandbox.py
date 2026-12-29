"""The AI's computer of this copy on a Mac: an account of its own there, in a sandbox (sandbox_world.py).

In place of run_machine.RunMachine, with the same questions, so that the program's list of runs, its
drafts and its checks stay one text. There is one difference behind all others: this computer lies in
the run's own folder. There is no machine with a disk for each run, so none has to be made, named or
measured."""

import contextlib
import tomllib
from pathlib import Path

from .run_machine import _WORLD, _written


class RunSandbox:
    root = None  # (there is no machine beside the runs)
    lost = False

    def __init__(self, settings: dict | None = None):
        self._more = dict(settings or {})
        if self._more.keys() & {"world", "lock_settings", "post_setup"}:
            raise ValueError("These settings are not the application's to give.")

    def problem(self) -> str:
        """Why no new run can get a computer on this Mac, or nothing. Only looks."""
        from .sandbox_world import account_problem

        return account_problem()

    def settings(self) -> dict:
        return self._more | {"world": "sandbox"}

    def template(self, plain: str) -> str:
        named = "".join(f"{key} = {_written(value)}\n" for key, value in self.settings().items())
        rest = "".join(x for x in plain.splitlines(keepends=True) if not _WORLD.match(x))
        kept = {key: value for key, value in tomllib.loads(plain).items() if key != "world"}
        if tomllib.loads(named + rest) != kept | self.settings():
            raise ValueError("The settings of the run and of its computer conflict.")
        return named + rest

    def named_by(self, profile: dict) -> bool:
        return profile.get("world") == "sandbox" and not any(key.startswith("vm_") for key in profile)

    def size_of(self, _life: Path, _publication, _record):
        from .machine_settings import MachineSettingsError

        raise MachineSettingsError("Its computer has as many processors and as much memory as this Mac.")

    @contextlib.contextmanager
    def disk_for(self, _life: Path, _key: str):
        yield
