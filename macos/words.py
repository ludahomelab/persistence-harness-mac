"""The page's words, for a Mac.

The page itself (ui/static, app/static) stays one and the same file for Windows, Linux and the Mac, so
that a fix made in one is a fix in all. What it says of Windows, of the PC and of the icon beside the
clock is put right here, as it is handed out. Only the program's own words go through this: never a
message, a thought or a file. (After linux/words.py.)"""

import re

ICON = "icon in the menu bar"
# Whole sentences first. Each stands somewhere in the page now: tests/test_mac_words.py looks.
SENTENCES = (
    # the application's own settings
    ('["Start with Windows", "Opens the program when you sign in. A run is never started by itself."]',
     '["Open at login", "Opens the program when you sign in to this Mac. A run is never started by itself."]'),
    ('"Quit not confirmed. Check the icon beside the clock."', f'"Quit not confirmed. Look at the {ICON}."'),
    ("Puts back a part that is missing, tests an engine of your own again after it was updated, or adds its own computer. Your runs stay as they are.",
     "To put back a part that is missing, open “Install Persistence Harness” again, in the folder you installed from. Your runs stay as they are."),
    ('el("button", { id: "app-add", type: "button", class: now.repair?.length ? "primary" : "", text: "Open…", "aria-label": "Open Repair", '
     'onclick: () => addOrRepair((words, problem) => say(words, problem)) })',
     'el("span", { id: "app-add", class: "small muted", text: "with the installer" })'),
    ("This version does not look for new ones by itself. They are on the page of the project.",
     "This version does not look for new ones by itself. They are on its page at GitHub."),
    ("https://github.com/bricehoehn/persistence-harness/releases", "https://github.com/ludahomelab/persistence-harness-mac"),
    ("Stops the run with its computer, then closes the program. Closing the window does that too when nothing works. When something works, it asks.",
     f"Stops the run and all that its AI started, then closes the program with its {ICON}. Closing this page alone stops nothing."),
    # what works without the page
    ("“Stop the run” and “Emergency stop” at the program's icon beside the clock work without this page. Emergency stop is in the Start menu too.",
     f"Stop and Emergency stop in the menu of the {ICON} work without this page."),
    ("On the PC, “Stop the model” and “Emergency stop” in the program's folder work without this page.",
     f"On this Mac, Stop and Emergency stop in the menu of the {ICON} work without this page."),
    ("Stop and Emergency stop at the program's icon beside the clock work without this page.",
     f"Stop and Emergency stop in the menu of the {ICON} work without this page."),
    ('“${name === "Emergency stop" ? name : S.info?.help ? "Stop the run" : "Stop the model"}” ${S.info?.help ? "at the program\'s icon beside the clock" : "in the program\'s folder"} on the PC',
     f'“${{name === "Emergency stop" ? name : "Stop"}}” in the menu of the {ICON} on the Mac'),
    ("No answer from the PC. Use Emergency stop at the PC: right-click the icon beside the clock.",
     f"No answer from the Mac. Use Emergency stop at the Mac: it is in the menu of the {ICON}."),
    # models and keys
    (" The Strata app answers at http://127.0.0.1:47831/v1.", ""),
    ("For the Strata app and any other server that speaks the OpenAI chat form, on this PC, on another PC or online.",
     "For any server that speaks the OpenAI chat form, on this Mac, on another computer in your network or online."),
    ("Windows keeps it for your account on this PC.", "It is kept on this Mac in a file that only your account can read."),
    (" Another program of your Windows account could read it.", " Another program of your account could read it."),
    ("the settings of the browser or of Windows", "the settings of the browser or of this Mac"),
    ("Windows' own dialog does, at the PC only", "macOS's own dialog does, at the Mac only"),
    ("Choose the folder in the window that opens on this PC.", "Choose the folder in the window that opens on this Mac."),
    # connections to other AIs
    ("Update the program. If it runs from its source, close it, delete the folder .venv in it and run from-source\\get-python.cmd again.",
     "Open “Install Persistence Harness” again, in the folder you installed from."),
    # health, storage
    ("In PowerShell, in the project folder:", "In Terminal, in the program's folder:"),
    ('placeholder: "E:\\\\Backups"', 'placeholder: "/Volumes/Backups"'),
    ("that this Windows account may not open. That is so after a new installation of Windows.", "that this account may not open."),
    ("start PowerShell as administrator, run", "open Terminal, run"),
    # remote access
    ("Open Tailscale from its icon beside the clock and sign in. Then check again.", "Open Tailscale from its icon in the menu bar and sign in. Then check again."),
    ("Switch it on from its icon beside the clock. Then check again.", "Switch it on from its icon in the menu bar. Then check again."),
    ("Windows did not allow this for your account. Run this line in PowerShell as administrator, then check again.",
     "Tailscale did not allow this for your account. Run this line in Terminal, then check again."),
    ("Windows did not allow this for your account. Run this line in PowerShell as administrator, then switch off again.",
     "Tailscale did not allow this for your account. Run this line in Terminal, then switch off again."),
    ("the line for PowerShell", "the line for Terminal"),
    ("https://tailscale.com/download/windows", "https://tailscale.com/download/mac"),
    ("On this PC, use the program's window. If it is closed, click the program's icon beside the clock, or open it from the Start menu.",
     f"On this Mac, choose Open in the menu of the program's {ICON}, or open the program again."),
    ("Open it again from the program's window or icon.", f"Choose Open in the menu of the program's {ICON}."),
    # its computer: an account of its own on this Mac, not a machine with a size
    ("A computer inside this PC, sealed off, with a shell, a desktop and the web.",
     "An account of its own on this Mac, closed in, with a shell and the web, and a browser where macOS lets it run."),
    ('", with its computer" : ""}. Loading one', '", with its notes and messages, but without the files in its home folder" : ""}. Loading one'),
    # numbers of a run's own computer
    ("Windows and your other programs share them", "macOS and your other programs share them"),
    ("for Windows, your other programs and the model.", "for macOS, your other programs and the model."),
    ("Windows did not show its window to choose a folder.", "macOS did not show its window to choose a folder."),
    ("Another copy of this program starts with Windows.", "Another copy of this program opens at login."),
    ("in Windows' Task Manager", "in Activity Monitor"),
    ("version of Windows", "version of macOS"),
)
# Then the single words, in what is left.
WORDS = (
    (re.compile(r"\b([Aa])nother PC\b"), r"\1nother computer"),
    (re.compile(r"\bother PC\b"), "other computer"),
    (re.compile(r"\bicon beside the clock\b"), ICON),
    (re.compile(r"\bPC's\b"), "Mac's"),
    (re.compile(r"\bPC\b"), "Mac"),
)

# What the harness writes in its log and its alerts names the Windows version's own files.
IN_THE_LOG = (
    (re.compile(r'"?Start the model\.cmd"?'), "Start on the page"),
    (re.compile(r'"?Stop the model\.cmd"?'), "Stop on the page"),
    (re.compile(r'"?Emergency stop\.cmd"?'), f"Emergency stop in the menu of the {ICON}"),
    (re.compile(r"\bvm\\start\.ps1(?: -Internet)?(?: -TunnelUser harness)?"), "Start on the page"),
    (re.compile(r"\b(?:vm\\)?stop\.ps1"), "Stop on the page"),
)


def of_the_log(text: str) -> str:
    for old, new in IN_THE_LOG:
        text = old.sub(new, text)
    return text


def of_the_page(text: str) -> str:
    """The words of one of the page's own files, or of an answer that says why something was refused."""
    for old, new in SENTENCES:
        if old in text:
            text = text.replace(old, new)
    for old, new in WORDS:
        text = old.sub(new, text)
    return text


def of_a_file(name: str, body: bytes) -> bytes:
    return of_the_page(body.decode("utf-8")).encode("utf-8") if name.endswith((".js", ".html")) else body


def of_an_answer(said):
    """What the program says when it refuses. Everything else in an answer is the run's own."""
    if not isinstance(said, dict):
        return said
    if type(said.get("error")) is str:
        said = said | {"error": of_the_page(of_the_log(said["error"]))}
    if type(said.get("plain")) is str and "done" in said:
        said = said | {"plain": of_the_page(of_the_log(said["plain"]))}
    if "missing" in said and "relays" in said:  # (the page of a connection to another AI, ui/peer.py)
        now = said["connection"]
        said = said | {"missing": of_the_page(said["missing"])}
        if now:
            said = said | {"connection": now | {"problem": of_the_page(now["problem"])}}
    if type(said.get("lines")) is list and "done" in said:  # (how a start or a stop goes)
        said = said | {"lines": [of_the_page(of_the_log(line)) if type(line) is str else line for line in said["lines"]]}
    return said
