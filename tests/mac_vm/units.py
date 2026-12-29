"""The tests of tests/ that apply to the Mac version, with the program's own Python.

    .venv/bin/python tests/mac_vm/units.py

Left out are those for parts that this version does not have (docs/FROM-WINDOWS.md): the crash
detection of QEMU, the start of engines on this machine, Windows' folder dialog, and night mode."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
APPLY = (
    "test_mac_parts",
    "test_relay_wall",
    "test_mac_app",
    "test_mac_words",
    "test_other_account",
    "test_mac_browser",
    "test_mac_models",
    "test_mac_cloud",
    "test_from_source_window",
    "test_peer_link",
    "test_peer_off",
    "test_peer_owner",
    "test_peer_page",
    "test_peer_relay",
    "test_peer_runs",
    "test_peer_training",
    "test_server_address",
    "test_training_data",
    "test_training_lessons",
)

if __name__ == "__main__":
    sys.path[:1] = [str(HERE.parent), str(HERE)]
    names = sys.argv[1:] or APPLY
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in names)
    sys.exit(not unittest.TextTestRunner(verbosity=1, warnings="ignore").run(suite).wasSuccessful())
