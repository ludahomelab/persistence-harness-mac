"""Makes "Persistence Harness.app", the one icon to double-click.

    python -m macos.bundle          (by macos/install.sh)

It is a folder with a name, a picture and one small script, made on this Mac. So it needs no
signature of a developer, no App Store and no Apple account, and macOS does not stop it: only what
was loaded from the internet is held back. The program itself stays where it was installed from."""

import json
import os
import platform
import plistlib
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from . import notice

HERE = Path(__file__).resolve().parents[1]
NAME = "Persistence Harness"
ID = "local.persistence-harness.app"
VARIABLE = "PERSISTENCE_APPLICATIONS"  # (the checks put another folder here)
SIZES = (16, 32, 128, 256, 512)


def place() -> Path:
    """In Applications, where everybody looks. An account without administrator rights has its own."""
    named = os.environ.get(VARIABLE)
    if named:
        return Path(named) / f"{NAME}.app"
    shared, own = Path("/Applications"), Path.home() / "Applications"
    for folder in (shared, own):
        if _ours(folder / f"{NAME}.app"):
            return folder / f"{NAME}.app"
    return (shared if os.access(shared, os.W_OK) else own) / f"{NAME}.app"


def _ours(app: Path) -> bool:
    try:
        return plistlib.loads((app / "Contents" / "Info.plist").read_bytes()).get("CFBundleIdentifier") == ID
    except (OSError, ValueError, plistlib.InvalidFileException):
        return False


def script(python: Path, support: str) -> str:
    """What a double-click runs. It says so in a window when the program is not there any more."""
    named = f"export PERSISTENCE_SUPPORT={shlex.quote(support)}\n" if support else ""
    gone = (
        'display alert "Persistence Harness was moved" message "Its folder is not at the place it was '
        'installed from. Open “Install Persistence Harness” in that folder once more." as critical'
    )
    # An app that is a script is started as one for Intel on Apple silicon, where Rosetta is installed.
    native = "/usr/bin/arch -arm64 " if platform.machine() == "arm64" else ""
    return (
        "#!/bin/bash\n"
        f"cd {shlex.quote(str(HERE))} 2>/dev/null && [ -x {shlex.quote(str(python))} ] || "
        f"exec /usr/bin/osascript -e {shlex.quote(gone)}\n"
        "umask 077\n"
        f'{named}exec {native}{shlex.quote(str(python))} -B -m macos.menu "$@"\n'
    )


def information(version: str) -> dict:
    return {
        "CFBundleName": NAME,
        "CFBundleDisplayName": NAME,
        "CFBundleIdentifier": ID,
        "CFBundleExecutable": "open",
        "CFBundleIconFile": "icon",
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": version,
        "CFBundleVersion": version,
        "LSMinimumSystemVersion": "14.0",
        "LSArchitecturePriority": [platform.machine()],
        "LSUIElement": True,  # (it lives in the menu bar, not in the Dock)
        "NSHighResolutionCapable": True,
        # (macOS 15 and later ask the owner before a program may speak to a computer nearby)
        "NSLocalNetworkUsageDescription": "It speaks to the model that runs on another computer in your network. "
        "Without this, only a model on the internet can be reached.",
    }


def _picture(into: Path) -> None:
    """The page's own icon in the sizes macOS wants, by macOS's own tools."""
    source = HERE / "ui" / "static" / "icon-512.png"
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work) / "icon.iconset"
        folder.mkdir()
        for size in SIZES:
            for scale in (1, 2):
                if size * scale > 512:
                    continue
                name = f"icon_{size}x{size}{'@2x' if scale == 2 else ''}.png"
                command = ["/usr/bin/sips", "-z", str(size * scale), str(size * scale), str(source)]
                subprocess.run([*command, "--out", str(folder / name)], check=True, capture_output=True)
        subprocess.run(["/usr/bin/iconutil", "-c", "icns", str(folder), "-o", str(into)], check=True, capture_output=True)


def make(support: str = "") -> Path:
    """Whole, or as it was before."""
    app = place()
    app.parent.mkdir(parents=True, exist_ok=True)
    if app.exists() and not _ours(app):
        raise OSError(f"{app} is something else, so it was left alone. Move it away, then try again.")
    version = json.loads((HERE / "app" / "product.json").read_text("utf-8"))["version"]
    new = app.with_name(f".{NAME}.{os.getpid()}.app")
    shutil.rmtree(new, ignore_errors=True)
    inside = new / "Contents"
    for folder in (inside / "MacOS", inside / "Resources"):
        folder.mkdir(parents=True)
    (inside / "Info.plist").write_bytes(plistlib.dumps(information(version)))
    start = inside / "MacOS" / "open"
    start.write_text(script(HERE / ".venv" / "bin" / "python", support), "utf-8")
    try:
        _picture(inside / "Resources" / "icon.icns")
    except (OSError, subprocess.SubprocessError) as error:
        print(f"The app has no picture of its own ({error}). It works all the same.", file=sys.stderr)
    for path in (new, *new.rglob("*")):
        path.chmod(0o755 if path.is_dir() or path == start else 0o644)
    try:
        notice.make(new / notice.INSIDE, inside / "Resources" / "icon.icns")
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        shutil.rmtree(new / notice.INSIDE, ignore_errors=True)
        print(f"macOS's own notices will not be shown ({error}). The icon and the page say the same.", file=sys.stderr)
    if app.exists():
        shutil.rmtree(app)
    new.rename(app)
    subprocess.run(["/usr/bin/touch", str(app)], check=False)
    return app


def remove() -> None:
    app = place()
    if _ours(app):
        shutil.rmtree(app)


if __name__ == "__main__":
    if sys.argv[1:] == ["--remove"]:
        remove()
    else:
        print(make(os.environ.get("PERSISTENCE_SUPPORT", "")))
