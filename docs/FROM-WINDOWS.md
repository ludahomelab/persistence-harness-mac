# From the Windows version to this one

What becomes of every change that the Windows version got since bricehoehn's `4dc1f2d`, checked in the
code. Written by Claude. The Windows version stands at `8384ff3`. The Mac port of techy702 (`f58552c`) was
merged with its author kept.

Three words: **as is** (the same file does it here), **Mac version** (something of the Mac's own does it),
**not needed**.

| Windows change | Here | Why, and where |
|---|---|---|
| `92f99ef` Run from source without the installer | Mac version | `macos/install.sh`. The Windows folder `from-source/` is not used. |
| `fa1f2a2`, `78e4c4c`, `3449486`, `8992266` Night mode | not needed | Left out by the owner's wish. It shares one graphics card with games. |
| `9cddefe` Notice of loops, time between quick calls, cleaner search | as is | `harness/actions.py`, `harness/waiting.py`, `app/new_run.toml`: nothing of Windows in them. |
| `da56bb8` Standard opening: resting is fine | as is | `app/new_run.toml` |
| `a27bcdb` Free graphics memory of AMD and Intel cards | not needed | No model runs in this VM. |
| `9f03cf8` Setup without the installer | not needed | The installer does all that setup does, `macos/app_side.py`. |
| `87f318e` Clone address in the docs | Mac version | Its own README. |
| `1e8e474`, `d5b1a52` QEMU under Windows' hypervisor, elevated starts | not needed | There is no QEMU here. The check of rights in `harness/startguard.py` is for Windows; `macos/start.py` refuses to run as root. |
| `fae2555`, `b412c91` NemoChonk | not needed | A Windows engine. |
| `7e728f9` Choose a folder in a window | Mac version | macOS's own window, `macos/choose_folder.py`. |
| `ae1e136` Details stay open; a model without its word table | as is, the second part not needed | `ui/static/`; the check is for model files on this machine. |
| `891b760`, `dfd3ec1`, `37c32fe`, `4f322c8`, `35ace6f` Window, taskbar button, icon beside the clock, no waiting windows, page in the browser | Mac version | One app to double-click and an icon in the menu bar: `macos/bundle.py`, `macos/menu.py`. |
| `bef2e2b` Newer llama.cpp for CUDA | not needed | No engine runs here. |
| `29a1dc8` Add the model that is loaded in Strata | not needed | It asks the Strata app on the same PC. Add its address instead. |
| `dd89832` A model server by address, key and name | as is | `app/servers.py`, `harness/endpoint.py`. It is the normal case here. The key lies in a sealed file. |
| `664f3ef` Context size that oMLX and vLLM report | as is, and also in the installer | `SIZES` in `app/servers.py`. |
| `f9fe67f`, `03c86ef` One other Tailscale account may ask to connect | as is, with a Mac's way to see who connects | `app/entry.py`, `macos/neighbours.py` |
| `fe0b51d`, `bd7127c`, `368701d`, `a2f3718`, `e3616c1`, `884dabe`, `611a67c` Training data and lessons | as is | `harness/details/training.py`, `ui/lessons.py`. At this Mac only, as at the PC on Windows. |
| `bd3a378`, `4b710df`, `cda1532` The connection to an AI in another harness (Link) | as is | `harness/peer*.py`. Off until the owner makes a connection. |
| `478e07b` (after `8384ff3`) A refused name, address or key says what to change. "harness" may stand beside another word in a name. | as is | `harness/peer_link.py`, `harness/peer_transport.py` |

## Taken over from the Linux version

| Linux commit | What it repairs |
|---|---|
| `d250c2e` | Link loses no texts after a backup of the whole PC or VM is put back |
| `a756ea6` | Link says what is known of a text when the connection ends right after it |
| `2744b99` | Both sides ending at once give their place at the relay back |
| `9f8697b` | A side that has something to send still hears that the other one ended |
| `6a27e7d` | The AI's commands cannot open a relay on the internet (`vm/relay_wall.py`) |

The app layer (`app/`, `ui/`) follows the places where the Linux version asks which system it is on
(`c8e34f4`), with the Mac's own answers in `macos/`.

## What Windows or Linux should take from here

| What was wrong | For whom | Repaired in |
|---|---|---|
| A connection that has to be cut hard was closed softly instead, because its two numbers were given in Windows' form. | Linux | `cut_off()` in `vm/egress_proxy.py` |
| The AI's commands could open its own model's server when that stands on the internet. Without the key nothing can be done there, but only the harness is meant to reach it. | Windows, Linux | `--model-host` in `vm/egress_proxy.py`, `also` in `vm/relay_wall.py`; each version still has to pass the address |
| A folder for backups could never be chosen, and the backups of a lost run were never found, because both looks asked for a path with a drive letter. | Linux | `harness/backup_places.py`, `harness/backup_return.py`, with `_full_path()` in `harness/place.py` |
| Deleting a run gave a file write permission where that failed. Off Windows this follows a link, and could change a file outside the run. | Linux | `_delete()` in `harness/run_removal.py` |
| The page's server asked for the computer's own name before it answered. Where nobody answers that, the start waits for many seconds. | Windows, Linux (rarely) | `server_bind()` in `app/front.py`, `ui/server.py` |
| Going back to a checkpoint opened the run's archive as a plain file. Off Windows, closing it takes away every lock that the same program holds on it. The run's next stop then deleted the archive's log under the page, which read old or mixed entries from then on ("database disk image is malformed"). The archive itself was whole. | Linux | `_files()` in `harness/checkpoint_load.py`, and a second guard in `ui/db.py` |
| After a restart of the computer the page could not open any run ("The registered storage roots have changed"): the program kept the number of the disk with each run, and macOS numbers its disks anew at each start. Linux does so too for some disks and file systems (more than one disk, Btrfs, ZFS). The runs stay whole. | Linux | `disk()` and `made()` in `harness/place.py`, used in `harness/run_library.py`, `harness/run_prepare.py`, `harness/backup.py`, `harness/world/runs.py`. Real runs that are there already need `_renew()` in `harness/run_selection.py` as well, or they are refused after the update |

The other way round: a read that waits for the model is now only shut and not closed when it is cut
(`harness/cut.py`). Only macOS needs that.
