"""What vm/private.py asks of Windows, asked of a Mac: whose a folder is, and who may write there.

Here an account is a number. Root and the owner's own account are the ones that count. Every
account made in System Settings is in the group "staff", so what a group may write is refused.
(After linux/private.py.)"""

import os
import stat
from pathlib import Path

ROOT = "0"


def current_user() -> str:
    return str(os.geteuid())


def rights(path: Path) -> tuple[str, set[str]]:
    """(owner, every account or group that the folder's rights let write there)."""
    found = path.stat()
    writers = {str(found.st_uid)} if found.st_mode & stat.S_IWUSR else set()
    if found.st_mode & stat.S_IWGRP:
        writers.add(f"group {found.st_gid}")
    if found.st_mode & stat.S_IWOTH:
        writers.add("everyone")
    return str(found.st_uid), writers


def close(path: Path, _user: str) -> None:
    path.chmod(0o700 if path.is_dir() else 0o600)


def private_folder(path: Path | str, error: type[Exception]) -> Path:
    """The same promise as on Windows: a folder that no other account of this Mac can change.
    A new one is made closed, an empty one of ours is closed, one that holds something is only
    looked at."""
    path = Path(path).absolute()
    if path == Path("/"):
        raise error("Choose a folder, not the whole disk.")
    try:
        for missing in reversed([p for p in (path, *path.parents) if not os.path.lexists(p)]):
            missing.mkdir(mode=0o700)
        if path.is_symlink():
            raise error(f"{path} is a link to another place. Choose the folder itself.")
        if not path.is_dir():
            raise error(f"{path} is not a folder.")
        owner, writers = rights(path)
        trusted = {ROOT, current_user()}
        if owner == current_user() and next(path.iterdir(), None) is None:
            close(path, owner)
            owner, writers = rights(path)
    except OSError as problem:
        raise error(f"{path} cannot be used: {problem.strerror or problem}.") from None
    if owner not in trusted:
        raise error(f"{path} belongs to another account. Choose a new folder.")
    if writers - trusted:
        raise error(
            f"Other accounts of this Mac may change what is in {path}, so it is not used. "
            "Nothing there was changed. Choose a new or empty folder."
        )
    return path
