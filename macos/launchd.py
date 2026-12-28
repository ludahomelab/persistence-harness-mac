"""The job that launchd runs for the page and the run, so that neither needs a Terminal window.

    python -m macos.launchd <plist> <label> <this folder> <data folder> <run> <port>

It is loaded by macos/start.sh and never at login."""

import plistlib
import sys
from pathlib import Path

from harness.sandbox_paths import SHARED, SUPPORT_VARIABLE


def job(label: str, code: str, support: str, life: str, port: str) -> dict:
    env = {"PERSISTENCE_LIFE": life, "PERSISTENCE_PORT": port}
    if support != str(SHARED):
        env[SUPPORT_VARIABLE] = support
    return {
        "Label": label,
        "WorkingDirectory": code,
        "ProgramArguments": [f"{code}/macos/run.sh"],
        "EnvironmentVariables": env,
        "RunAtLoad": True,
        "ProcessType": "Interactive",
        "AbandonProcessGroup": True,
        "StandardOutPath": f"{support}/logs/launchd.out",
        "StandardErrorPath": f"{support}/logs/launchd.err",
    }


def main(argv: list[str]) -> int:
    plist, *rest = argv
    Path(plist).write_bytes(plistlib.dumps(job(*rest)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
