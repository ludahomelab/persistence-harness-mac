"""The small model that finds things again in a run's own archive (about 1.3 GB, on the processor).

    python -m macos.search_model <folder>       (by macos/install.sh)

The same files from the same place as on Windows, each checked against the hash in app/parts.json.
What is there and right is not loaded again. A run never downloads it, and does not start without
it. (From linux/search_model.py, e90562d in ludahomelab/persistence-harness-linux.)"""

import sys
from pathlib import Path

from app import fetch
from app.setup_work import EMBEDDING_FOLDER


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("Give the folder for the search model.", file=sys.stderr)
        return 2
    parts = fetch.load_parts()
    version = parts["embed"]["version"]
    home = Path(argv[0]) / EMBEDDING_FOLDER / "snapshots" / version
    said, loaded = -1, False

    def tell(progress) -> None:
        nonlocal said, loaded
        if progress.stage != "download":
            return
        loaded = True
        whole, done = progress.total, progress.done
        if whole and whole > 100_000_000 and (now := done * 10 // whole) > said:
            said = now
            print(f"  {now * 10} %", flush=True)

    try:
        fetch.fetch_part("embed", home, parts, fetch.Hooks(progress=tell))
    except fetch.FetchError as error:
        print(error, file=sys.stderr)
        return 1
    if not loaded:
        print("  It is here already, and checked.")
    refs = home.parents[1] / "refs"
    refs.mkdir(exist_ok=True)
    (refs / "main").write_text(version, "ascii")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
