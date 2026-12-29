"""The files of the macOS sandbox, as the harness itself reads and writes them.

The model's account can change everything in its own folders at any moment, also while the harness
looks at them. The harness has more rights than that account, so it must never be led out of those
folders by a link. Every folder on the way is therefore opened by itself, from the one before it,
and a link is never followed. What was opened is what is read, whatever happens to its name.
"""

from __future__ import annotations

import errno
import hashlib
import os
import re
import secrets
import shutil
import stat
from contextlib import contextmanager, suppress
from pathlib import Path, PurePosixPath

from .guest_files import GuestRefused, GuestUnavailable
from .sandbox_paths import guest_home, root, workspace
from .world.files import (
    MAX_READ_BYTES,
    FileInfo,
    FilesError,
    FilesUnavailable,
    FilesUnreadable,
    FolderFiles,
    _check_original,
    _decode,
    _FilePrefix,
)

_FOLDER = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
_FILE = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
_NEW = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
_LED_AWAY = (errno.ELOOP, errno.ENOTDIR, errno.EACCES, errno.EPERM, errno.ENAMETOOLONG)
BLOCK = 1024 * 1024


class LedAway(OSError):
    """There is something, and it is not an ordinary file or folder inside the model's folders."""


def _led(error: OSError) -> OSError:
    return LedAway(error.errno, error.strerror) if error.errno in _LED_AWAY else error


@contextmanager
def folder(top: Path, parts, make: bool = False):
    """A folder below `top`, held open. FileNotFoundError when it is not there."""
    try:
        here = os.open(top, _FOLDER)
    except OSError as error:
        raise _led(error) from None
    try:
        for part in parts:
            if part in ("", ".", "..") or "/" in part:
                raise LedAway(errno.EACCES, "not a name inside the folder")
            try:
                below = os.open(part, _FOLDER, dir_fd=here)
            except FileNotFoundError:
                if not make:
                    raise
                with suppress(FileExistsError):
                    os.mkdir(part, 0o700, dir_fd=here)
                try:
                    below = os.open(part, _FOLDER, dir_fd=here)
                except OSError as error:
                    raise _led(error) from None
            except OSError as error:
                raise _led(error) from None
            os.close(here)
            here = below
        yield here
    finally:
        os.close(here)


@contextmanager
def plain_file(top: Path, parts):
    """An ordinary file below `top`, open for reading."""
    if not parts:
        raise LedAway(errno.EISDIR, "a folder")
    with folder(top, parts[:-1]) as here:
        try:
            fd = os.open(parts[-1], _FILE, dir_fd=here)
        except OSError as error:
            raise _led(error) from None
    with os.fdopen(fd, "rb") as file:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise LedAway(errno.EINVAL, "not an ordinary file")
        yield file


def _same(before, after) -> bool:
    return (before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns)


class SandboxFiles(FolderFiles):
    """The notes and the journal copies: `/memory/x` is `root/memory/x`."""

    @staticmethod
    def _parts(path: str) -> tuple[str, ...]:
        return PurePosixPath(path).relative_to("/").parts

    def read(self, path: str) -> str | None:
        try:
            with plain_file(self.root, self._parts(path)) as file:
                before = os.fstat(file.fileno())
                data = file.read(MAX_READ_BYTES)
                after = os.fstat(file.fileno())
        except FileNotFoundError:
            return None
        except LedAway as error:
            raise FilesUnreadable(f"{path} is not an ordinary, readable file") from error
        except OSError as error:
            raise FilesUnavailable(f"{path} could not be read: {error}") from error
        if not _same(before, after) or len(data) != min(before.st_size, MAX_READ_BYTES):
            raise FilesUnavailable(f"{path} changed during the read")
        if before.st_size > MAX_READ_BYTES:
            prefix = _FilePrefix(_decode(data))
            prefix.size = before.st_size
            return prefix
        return _decode(data)

    def write(self, path: str, text: str, *, original: str | None = None) -> None:
        parts = self._parts(path)
        new = f".{secrets.token_hex(12)}.tmp"
        try:
            with folder(self.root, parts[:-1], make=True) as here:
                fd = os.open(new, _NEW, 0o600, dir_fd=here)
                try:
                    with os.fdopen(fd, "wb") as file:
                        file.write(text.encode("utf-8"))
                        file.flush()
                        os.fsync(file.fileno())
                    if original is not None:
                        _check_original(self, path, original)
                    os.replace(new, parts[-1], src_dir_fd=here, dst_dir_fd=here)
                except BaseException:
                    with suppress(OSError):
                        os.unlink(new, dir_fd=here)
                    raise
        except OSError as error:
            raise FilesError(f"{path}: {error}") from error

    def listing(self, directory: str, suffix: str = "") -> list[FileInfo]:
        out = []
        try:
            with folder(self.root, self._parts(directory)) as here:
                for name in os.listdir(here):
                    if not name.endswith(suffix):
                        continue
                    with suppress(FileNotFoundError):
                        found = os.stat(name, dir_fd=here, follow_symlinks=False)
                        if stat.S_ISREG(found.st_mode):
                            out.append(FileInfo(name, found.st_mtime, found.st_size))
        except FileNotFoundError:
            return []
        except LedAway as error:
            raise FilesUnreadable(f"{directory} could not be listed") from error
        except OSError as error:
            raise FilesUnavailable(f"{directory} could not be listed: {error}") from error
        return sorted(out, key=lambda f: f.name)

    def swap_empty_folder(self, old: str, new: str) -> None:
        was = self._parts(old)
        try:
            with suppress(OSError):
                with folder(self.root, was[:-1]) as here:
                    os.rmdir(was[-1], dir_fd=here)
            with folder(self.root, self._parts(new), make=True):
                pass
        except OSError as error:
            raise FilesError(f"{new}: {error}") from error


def numbered(name: str, count: int) -> str:
    """The name, or a numbered one of it, as guest_files.py makes them: a-1.txt."""
    if not count:
        return name
    stem, dot, ending = name.rpartition(".") if "." in name[1:] else (name, "", "")
    return f"{stem}-{count}{dot}{ending}"


class SandboxGuest:
    """The owner's files into the workspace, and the files the model sends back.

    On Windows a program inside the virtual machine does this. Here the harness does it. What is on
    its way waits in a folder the model's account cannot enter (sandbox_world.py makes it).
    """

    def __init__(self, life: Path, home: str = "/home/sandbox"):
        self.life = Path(life)
        self.home = home.rstrip("/")
        self.waiting = root(life) / "staging" / "incoming"
        self.places = (
            (self.home, workspace(life), ("home",)),
            ("/memory", self.life / "world", ("memory",)),
            ("/tmp", workspace(life), ("tmp",)),
            (str(workspace(life)), workspace(life), ()),
            (str(self.life / "world" / "memory"), self.life / "world", ("memory",)),
        )

    def begin(self, key: str, keep, stop=None):
        self.clear(keep)
        here = self._stage(key)
        here.mkdir(parents=True, exist_ok=True)
        have = {
            int(piece.stem): piece.stat().st_size
            for piece in here.glob("*.part")
            if piece.stem.isdigit()
        }
        return shutil.disk_usage(self.waiting).free, have, set()

    def put(self, key: str, pieces, size: int, stop=None) -> None:
        here = self._stage(key)
        here.mkdir(parents=True, exist_ok=True)
        try:
            for number, at, length, blocks in pieces:
                path, written = here / f"{number}.part", 0
                with path.open("r+b" if path.exists() else "wb") as out:
                    out.truncate(at)
                    out.seek(at)
                    for block in blocks:
                        out.write(block)
                        written += len(block)
                if written != length:
                    raise GuestUnavailable("a piece did not come whole")
        except OSError as error:
            if error.errno == errno.ENOSPC:
                raise GuestRefused("full") from None
            raise

    def check(self, key: str, files: list[dict], size: int, stop=None):
        here, bad = self._stage(key), []
        for one in files:
            try:
                with (here / f"{one['n']}.part").open("rb") as file:
                    if hashlib.file_digest(file, "sha256").hexdigest() != one.get("sha256"):
                        bad.append(one["n"])
            except FileNotFoundError:
                bad.append(one["n"])
        if not bad:
            for one in files:
                named = here / "whole" / one["path"]
                if ".." in named.parts:
                    raise GuestRefused("place")
                named.parent.mkdir(parents=True, exist_ok=True)
                os.replace(here / f"{one['n']}.part", named)
        return bad, []

    def plan(self, key: str, into: str, names: list[str], stop=None) -> list[str]:
        top, parts = self._place(into)
        with self._refusing(), folder(top, parts, make=True) as here:
            taken, found = {name.casefold() for name in os.listdir(here)}, []
        for name in names:
            count = 0
            while numbered(name, count).casefold() in taken:
                count += 1
            found.append(numbered(name, count))
            taken.add(found[-1].casefold())
        return found

    def land(self, key: str, into: str, moves, stop=None) -> bool:
        staged = self._stage(key) / "whole"
        top, parts = self._place(into)
        with self._refusing(), folder(top, parts, make=True) as here:
            there = {name.casefold() for name in os.listdir(here)}
            left = []
            for source, name in moves:
                if "/" in name or name in ("", ".", ".."):
                    raise GuestRefused("place")
                waits, landed = os.path.lexists(staged / source), name.casefold() in there
                if waits and landed:
                    return False
                if not waits and not landed:
                    raise GuestRefused("lost")
                if waits:
                    left.append((source, name))
            for source, name in left:
                os.rename(staged / source, name, dst_dir_fd=here)
        return True

    def clear(self, keep) -> None:
        if self.waiting.is_dir():
            for one in self.waiting.iterdir():
                if one.name not in set(keep):
                    shutil.rmtree(one, ignore_errors=True)

    def drop(self, key: str) -> None:
        shutil.rmtree(self._stage(key), ignore_errors=True)

    def fetch(self, path: str, file, most: int) -> tuple[int, str]:
        top, parts = self._place(path)
        digest, count = hashlib.sha256(), 0
        with self._refusing(), plain_file(top, parts) as source:
            before = os.fstat(source.fileno())
            if before.st_size > most:
                raise GuestRefused("large", before.st_size)
            while block := source.read(BLOCK):
                count += len(block)
                if count > most:
                    raise GuestRefused("large", count)
                digest.update(block)
                file.write(block)
            if not _same(before, os.fstat(source.fileno())) or count != before.st_size:
                raise GuestRefused("changed")
        file.flush()
        os.fsync(file.fileno())
        return count, digest.hexdigest()

    def beside(self, path: str, most: int) -> list[str]:
        top, parts = self._place(path)
        names = []
        try:
            with self._refusing(), folder(top, parts) as here:
                for name in sorted(os.listdir(here)):
                    if stat.S_ISREG(os.stat(name, dir_fd=here, follow_symlinks=False).st_mode):
                        names.append(name)
        except GuestRefused:
            return []
        return names[: most + 1]

    def forget(self, path: str) -> None:
        """A folder the harness made for one sending. Only what is below the model's own places."""
        top, parts = self._place(path)
        if parts and parts not in (("home",), ("memory",), ("tmp",)):
            with suppress(OSError), folder(top, parts[:-1]) as here:
                shutil.rmtree(parts[-1], ignore_errors=True, dir_fd=here)

    @contextmanager
    def _refusing(self):
        try:
            yield
        except FileNotFoundError:
            raise GuestRefused("missing") from None
        except LedAway as error:
            denied = error.errno in (errno.EACCES, errno.EPERM)
            raise GuestRefused("denied" if denied else "kind") from None

    def _stage(self, key: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9._-]+", key or "") or key in (".", ".."):
            raise GuestRefused("place")
        return self.waiting / key

    def _place(self, path: str) -> tuple[Path, tuple[str, ...]]:
        """Which of the model's folders a path is in, and the way there."""
        raw = PurePosixPath(path)
        if ".." in raw.parts:
            raise GuestRefused("place")
        if not raw.is_absolute():
            raw = PurePosixPath(self.home) / raw
        for name, top, first in self.places:
            if raw == PurePosixPath(name) or PurePosixPath(name) in raw.parents:
                return top, (*first, *raw.relative_to(name).parts)
        raise GuestRefused("place")


def guest_of(settings) -> SandboxGuest:
    return SandboxGuest(Path(settings.data_dir).parent)


__all__ = ["SandboxFiles", "SandboxGuest", "guest_home", "guest_of"]
