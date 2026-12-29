"""macOS's own window to choose a folder, for the page in a browser on this Mac: a browser never tells
a page where a folder lies. It only names a folder: nothing is opened or read here.

    python choose_folder.py <title>          shows it, and writes {"folder": path or null}

What app/folder_dialog.py starts on a Mac. It ends when the program that asked is gone."""

import json
import os
import sys


def show(title: str) -> str | None:
    from AppKit import (
        NSApplication,
        NSApplicationActivationPolicyAccessory,
        NSModalPanelRunLoopMode,
        NSModalResponseOK,
        NSOpenPanel,
        NSRunLoop,
        NSTimer,
    )

    app, asked_by = NSApplication.sharedApplication(), os.getppid()
    app.setActivationPolicy_(NSApplicationActivationPolicyAccessory)
    panel = NSOpenPanel.openPanel()
    panel.setCanChooseDirectories_(True)
    panel.setCanChooseFiles_(False)
    panel.setCanCreateDirectories_(True)
    panel.setMessage_(title)
    panel.setPrompt_("Choose")

    def look_after(_timer) -> None:  # (macOS wants no answer: with one, the window breaks after a second)
        if os.getppid() != asked_by:
            os._exit(3)

    look = NSTimer.timerWithTimeInterval_repeats_block_(1.0, True, look_after)
    NSRunLoop.currentRunLoop().addTimer_forMode_(look, NSModalPanelRunLoopMode)
    app.activateIgnoringOtherApps_(True)
    if panel.runModal() != NSModalResponseOK:
        return None
    return str(panel.URL().path())


if __name__ == "__main__":
    print(json.dumps({"folder": show(sys.argv[1])}), flush=True)
