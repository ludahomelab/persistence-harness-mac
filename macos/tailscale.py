"""Tailscale's program on a Mac, for app/remote.py: where it is, and whether it is really Tailscale's.

Meant is the app from Tailscale's own website (the "Standalone" one). It needs no Apple ID, and its
part that carries the connections runs as root (macos/neighbours.py goes by that). The one from the
App Store needs an Apple ID and connects as the owner's own account, so it is not taken for it."""

import os
import plistlib
import subprocess
from pathlib import Path

APP = Path("/Applications/Tailscale.app")
WEBSITE_ID = "io.tailscale.ipn.macsys"
# Signed by Tailscale's own account at Apple, by the way Apple vouches for programs from a website.
SIGNED = '=anchor apple generic and certificate leaf[subject.OU] = "W5364U7YZB"'


def installed() -> Path | None:
    program = APP / "Contents" / "MacOS" / "Tailscale"
    return program if program.is_file() else None


def genuine(program: Path) -> bool:
    app = program.parents[2]
    try:
        about = plistlib.loads((app / "Contents" / "Info.plist").read_bytes())
        if about.get("CFBundleIdentifier") != WEBSITE_ID:
            return False
        done = subprocess.run(
            ["/usr/bin/codesign", "--verify", "--strict", "-R", SIGNED, str(app)],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=60, check=False,
        )  # fmt: skip
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.SubprocessError):
        return False
    return done.returncode == 0


def environment() -> dict[str, str]:
    """Its one program is the app and the command in one. This tells it which is meant."""
    return {**os.environ, "TAILSCALE_BE_CLI": "1"}


def line(*args: str) -> str:
    """What the owner would type in Terminal."""
    return " ".join([str(APP / "Contents" / "MacOS" / "Tailscale"), *args])
