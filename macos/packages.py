"""The packages for the Python of this Mac, from the one list of all versions (requirements.txt).

    python -m macos.packages <file to write>

Two things are different here. What is for Windows alone is left out. And the program behind the
search of the archive, onnxruntime, is made for Intel Macs no more: 1.23.2 is its last version there,
and it needs Python 3.13 (macos/python.sh puts that one on an Intel Mac)."""

import platform
import sys
from pathlib import Path

LIST = Path(__file__).resolve().parents[1] / "requirements.txt"
NOT_HERE = ("win32_setctime",)
INTEL = {"onnxruntime": "1.23.2"}
# The icon in the menu bar (macos/menu.py) speaks with macOS through these.
MORE = ("pyobjc-core==13.1", "pyobjc-framework-Cocoa==13.1")


def wanted(machine: str, text: str) -> list[str]:
    found = []
    for line in text.splitlines():
        name, _, version = line.strip().partition("==")
        if not version or name.startswith("#") or name in NOT_HERE:
            continue
        if machine == "x86_64":
            version = INTEL.get(name, version)
        found.append(f"{name}=={version}")
    return [*found, *MORE]


if __name__ == "__main__":
    Path(sys.argv[1]).write_text("\n".join(wanted(platform.machine(), LIST.read_text("utf-8"))) + "\n")
