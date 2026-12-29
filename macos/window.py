"""Open the page on one run, with checkpoints, and keep its address for start.sh and Tailscale.

    python -m macos.window"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import checkpoint  # noqa: E402
from harness.sandbox_paths import support  # noqa: E402
from ui import __main__ as window  # noqa: E402


def _keep(name: str, text: str) -> None:
    """For the owner's account alone, from its first moment."""
    path = support() / name
    path.unlink(missing_ok=True)
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write(text + "\n")


def main() -> int:
    life = Path(os.environ.get("PERSISTENCE_LIFE") or support() / "life")
    port = os.environ.get("PERSISTENCE_PORT") or "8770"
    checkpoints = support() / "checkpoints"
    checkpoints.mkdir(mode=0o700, parents=True, exist_ok=True)

    def capture(*said, **how) -> None:
        # The page prints its address, which holds its key. It goes into a file of the owner's and
        # not into the log.
        for text in map(str, said):
            address = next((word for word in text.split() if "t=" in word), "")
            if address:
                _keep("window.token", address.split("t=", 1)[1])
                _keep("page.txt", address)
                text = text.replace(address, "(the address is in page.txt)")
            print(text, **how)

    window.print = capture
    return window.main(
        ["--life", str(life), "--port", port, "--owner-checkpoints", str(checkpoints)],
        checkpoint_backend=checkpoint,
    )


if __name__ == "__main__":
    os.umask(0o077)
    sys.exit(main())
