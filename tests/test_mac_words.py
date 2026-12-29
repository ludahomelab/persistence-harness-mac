"""The page's words on a Mac (macos/words.py): each sentence that is put right still stands in the page, and
nothing of Windows is left in what the owner of a Mac reads."""

import re
import unittest
from pathlib import Path

from macos import words

ROOT = Path(__file__).resolve().parents[1]
PAGES = [p for folder in ("ui/static", "app/static") for p in (ROOT / folder).iterdir()
         if p.suffix in (".js", ".html") and p.stem != "setup"]  # fmt: skip
CODE = [p for folder in ("ui", "app", "harness") for p in (ROOT / folder).glob("*.py")]
# Not shown on a Mac: the ChatGPT plan, Strata, dictation, model files, night mode.
ELSEWHERE = {"chatgpt.js", "claudecode.js", "dictation.js", "night.js"}


class Words(unittest.TestCase):
    def test_every_sentence_still_stands_somewhere(self):
        every = "\n".join(p.read_text("utf-8") for p in (*PAGES, *CODE))
        every = re.sub(r'"\s*\n\s*f?"', "", every)
        said = every.replace("\\\\", "\\")  # (what a program says, as it says it)
        for old, new in words.SENTENCES:
            self.assertTrue(old in every or old in said, old)
            self.assertNotEqual(old, new)

    def test_nothing_of_windows_is_left(self):
        for page in PAGES:
            if page.name in ELSEWHERE:
                continue
            text = words.of_a_file(page.name, page.read_bytes()).decode("utf-8")
            # (the harness's own log lines are looked for by these names, and never shown)
            text = re.sub(r"\.replace\(/.*?/g?,", "", text)
            found = re.findall(r".{0,60}(?:\bPC\b|PowerShell|beside the clock|Start menu|\bWindows\b).{0,40}", text)
            found = [one for one in found if not one.lstrip().startswith("//") and "// " not in one]
            self.assertEqual(found, [], page.name)

    def test_an_answer_keeps_what_is_the_runs_own(self):
        said = {"error": "Close it on this PC.", "text": "My PC is slow."}
        self.assertEqual(words.of_an_answer(said), {"error": "Close it on this Mac.", "text": "My PC is slow."})
        self.assertEqual(words.of_an_answer([1]), [1])

    def test_only_scripts_and_pages_are_touched(self):
        self.assertEqual(words.of_a_file("icon-512.png", b"\x89PC"), b"\x89PC")


if __name__ == "__main__":
    unittest.main()
