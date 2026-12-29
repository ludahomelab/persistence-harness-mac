"""macOS's own notices, under the program's own name.

macOS shows a notice for the app that sends it, and asks its owner once whether that app may. A script that
osascript runs counts as Script Editor's, which was never asked for here: macOS then shows nothing and says
nothing. (Apple, Mac Automation Scripting Guide, "Displaying Notifications".) So the app holds a second, tiny one
that macOS makes itself out of a few lines (osacompile). It shows one notice and ends. A click on a notice opens
it once more, with nothing to say: then it opens the program."""

import plistlib
import shutil
import subprocess
from pathlib import Path

NAME = "Persistence Harness"
ID = "local.persistence-harness.notices"
INSIDE = Path("Contents") / "Helpers" / f"{NAME}.app"
TITLE, WORDS = "PERSISTENCE_NOTICE_TITLE", "PERSISTENCE_NOTICE_WORDS"
# (read by a shell: AppleScript's own way to them does not keep letters such as é)
SCRIPT = f"""on run
  set theWords to do shell script "printf %s \\"${WORDS}\\""
  if theWords is "" then
    do shell script "/usr/bin/open -b local.persistence-harness.app"
  else
    display notification theWords with title (do shell script "printf %s \\"${TITLE}\\"")
    delay 3
  end if
end run
"""


def make(app: Path, picture: Path | None = None) -> None:
    """The small app, whole, at a place where nothing is yet."""
    app.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["/usr/bin/osacompile", "-o", str(app), "-e", SCRIPT], check=True, capture_output=True)
    file = app / "Contents" / "Info.plist"
    facts = plistlib.loads(file.read_bytes())
    facts.pop("CFBundleIconName", None)
    facts |= {"CFBundleIdentifier": ID, "CFBundleName": NAME, "CFBundleDisplayName": NAME, "LSUIElement": True}
    file.write_bytes(plistlib.dumps(facts))
    if picture and picture.is_file():
        shutil.copyfile(picture, app / "Contents" / "Resources" / f"{Path(facts.get('CFBundleIconFile', 'applet')).stem}.icns")
    # (made on this Mac, so it needs no developer's name. It was changed after macOS had signed it.)
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(app)], check=True, capture_output=True)


def show(app: Path, title: str, words: str) -> subprocess.Popen | None:
    """Nothing waits for it. An app from before this has none: the page and the icon say it all the same."""
    if not app.is_dir():
        return None
    return subprocess.Popen(
        ["/usr/bin/open", "-n", "-g", str(app), "--env", f"{TITLE}={title[:100]}", "--env", f"{WORDS}={words[:300]}"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )  # fmt: skip
