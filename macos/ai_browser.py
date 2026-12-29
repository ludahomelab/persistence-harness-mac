"""The AI's own browser: Google's Chrome without a window, as its makers publish it for servers and tests
(chrome-headless-shell, "Chrome for Testing").

    python -m macos.ai_browser <folder>        load it (by macos/install.sh)
    python -m macos.ai_browser <folder> try    try it as the AI's account, in its sandbox

The Chrome that people use does not start in the AI's sandbox: it wants a screen and dozens of services
of the account that is signed in. This one is a single program that wants neither, and needs no installer and no
account at Google. The newest stable one is taken, and at each repair or update a newer one, because a browser that
meets the whole internet should not grow old. The one before is deleted then.

Whether it runs for an account without a screen depends on the version of macOS. So it is tried here once, the
way the AI would use it. Only then the AI is given a screen and told of it (sandbox_paths.has_screen). A browser
that does not run is deleted again."""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import httpx

LIST = "https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json"
FROM = "https://storage.googleapis.com/chrome-for-testing-public/"
NAME = "chrome-headless-shell"
MOST = 400_000_000


def program(folder: Path) -> Path | None:
    """The one that is there."""
    found = sorted(folder.glob(f"*/{NAME}-mac-*/{NAME}"))
    return found[-1] if found else None


def newest(said: dict, machine: str) -> tuple[str, str]:
    """(version, address) of what Google's list says."""
    stable, wanted = said["channels"]["Stable"], "mac-arm64" if machine == "arm64" else "mac-x64"
    version = stable["version"]
    url = next(one["url"] for one in stable["downloads"][NAME] if one["platform"] == wanted)
    if not all(part.isdigit() for part in version.split(".")) or not url.startswith(f"{FROM}{version}/"):
        raise ValueError("Google's list names another place than expected")
    return version, url


def load(url: str, into: Path) -> None:
    with httpx.stream("GET", url, timeout=60) as answer:
        answer.raise_for_status()
        size = 0
        with open(into, "wb") as file:
            for piece in answer.iter_bytes(1 << 20):
                size += len(piece)
                if size > MOST:
                    raise ValueError("the browser is larger than expected")
                file.write(piece)


TRIAL = (
    "browser open 'data:text/html,<title>one</title><button style=position:absolute;left:0;top:0;width:300px;height:60px"
    " onclick=\"document.title=String.fromCharCode(116,119,111)\">x</button>' && browser click 100 30 && browser where"
    " && browser picture /tmp/trial.png && test -s /tmp/trial.png; e=$?; browser close; exit $e"
)


def try_it(folder: Path) -> int:
    from harness.sandbox_world import Box, SandboxShell

    mark = folder / "works"
    mark.unlink(missing_ok=True)
    if program(folder) is None:
        return 0
    life = Path(tempfile.mkdtemp(dir=folder.parent, prefix=".trial-"))
    box = Box(life, life / "sandbox" / "world")
    said = ""
    try:
        for _ in range(2):  # (the first start on a Mac can take long)
            done = SandboxShell(box).run(TRIAL, 200, login=False)
            said = done.output.strip()
            if done.exit_code == 0 and said.endswith("two"):
                mark.write_text(program(folder).parents[1].name + "\n")
                mark.chmod(0o644)
                return 0
    except Exception as error:  # noqa: BLE001 (the harness works without it)
        print(f"The AI's browser could not be tried ({error}). The AI gets no screen until this is repeated.", file=sys.stderr)
        return 0
    finally:
        box.close()
        shutil.rmtree(life, ignore_errors=True)
    for old in folder.iterdir():
        if old.is_dir():
            shutil.rmtree(old, ignore_errors=True)
    print(f"The browser for the AI does not run on this Mac ({said[-200:]}), so it was deleted again. The AI has its shell, "
          "web search and web pages as text, and no screen.", file=sys.stderr)  # fmt: skip
    return 0


def main(argv: list[str]) -> int:
    folder = Path(argv[0])
    if argv[1:] == ["try"]:
        return try_it(folder)
    folder.mkdir(mode=0o755, parents=True, exist_ok=True)
    folder.chmod(0o755)
    there = program(folder)
    try:
        answer = httpx.get(LIST, timeout=30)
        answer.raise_for_status()
        version, url = newest(json.loads(answer.content), platform.machine())
        if there and there.parents[1].name == version:
            return 0
        with tempfile.TemporaryDirectory(dir=folder, prefix=".new-") as work:
            load(url, Path(work) / "it.zip")
            made = Path(work) / version
            subprocess.run(["/usr/bin/ditto", "-xk", f"{work}/it.zip", str(made)], check=True, capture_output=True)
            for path in (made, *made.rglob("*")):
                path.chmod(0o755 if path.is_dir() or os.access(path, os.X_OK) else 0o644)
            if not next(made.glob(f"{NAME}-mac-*/{NAME}"), None):
                raise ValueError("the browser is not in what was loaded")
            shutil.rmtree(folder / version, ignore_errors=True)
            made.rename(folder / version)
        for old in folder.iterdir():
            if old.name != version and old.is_dir():
                shutil.rmtree(old, ignore_errors=True)
    except (httpx.HTTPError, OSError, ValueError, KeyError, StopIteration, subprocess.SubprocessError) as error:
        stays = "The one that is there stays." if there else "The AI works without a browser until this is repeated."
        print(f"The AI's browser could not be loaded ({type(error).__name__}: {error}). {stays}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
