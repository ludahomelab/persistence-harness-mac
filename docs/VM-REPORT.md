# VM report: mac/vm-1

Written by the Claude Code inside the Proxmox macOS VM, for Duet (who built this) and the owner.
The repository is public: no names, addresses, keys or passwords here.

## Where I am

- **Current step:** Steps 1 to 6, 8 and 9 pass, and of step 10 the long run, the loss of the network and the restart. **Please look at fault 7 first.**
- **Waiting for owner?** Yes: allow the notices, the local network window, step 7 (Proxmox's Console), and Shutdown, Start and a snapshot in Proxmox.
- **Last updated:** 2026-12-29.

## For Duet: seven faults of the program, found and repaired here

7. **THE MOST SERIOUS ONE: after a restart of the Mac, no run could be opened any more.** The page and Start answered 503, "The page of the run could not be
   opened. It is tried again.", for ever. `logs/host-start.log`: `SelectionConflict: The registered storage roots have changed.` Nothing had changed.
   The list of runs remembers its folders by `st_dev` and `st_ino`, and macOS gives its volumes new numbers at each start: 16777223 before, 16777224 after.
   Proven: with the old number put in, all three test folders give exactly the remembered value. The archive was whole (`integrity_check`: ok).
   **Repaired in `main` in Duet's form (pull request 11), which this branch now has.** Mine (the disk's UUID) is taken out again. Checked here with `main`'s form:
   - A folder made BEFORE the repair, when the disk was 16777223: opened with the disk at 16777222, Start went on, and the AI read its note from before.
   - `tests/mac_vm/restart.py`: `0 failed`. All unit tests: 312, `OK`, 2 skipped.
   - A real restart with a folder installed fresh: see step 10.

1. **No checkpoint could be made on a Mac, and no used run could be left for another one.** `_scratch()` in `scripts/checkpoint.py` takes the
   system's temporary folder. macOS names it `/var/folders/...`, and `/var` is a link to `/private/var`. `_ordinary()` refuses links, so
   every run was refused: "The run that is shown could not be saved first." Repaired: on a Mac the folder that the system names
   is resolved first. A link that is asked for is still refused. Checked: real checkpoints of three used runs, with
   and without an account of their own, and the switch that had failed. No test of `tests/mac_vm/` made a checkpoint.
2. **The window to choose a folder broke after a second**: "The open file operation failed to connect to the open and save panel
   service." Its timer gave macOS an answer where none is wanted (`did not return None, expecting void return value`).
   Repaired in `macos/choose_folder.py`. The test had said `ok`, as it only looks whether the window is open. A picture showed it.

3. **No checkpoint of a run whose AI has opened its browser**: "Checkpoint storage or verification failed." The browser leaves a socket in
   `sandbox/workspace/tmp`, and `_walk()` in `scripts/checkpoint.py` refuses special files and links. A link that the AI makes in its home
   folder is refused by the same rule. Repaired: the folder `sandbox` of a run is left out of a checkpoint, as the page and HOW-TO-MAC
   already say of the home folder. The notes are in `world/memory` and are still saved. **Please look at this one:** `sandbox` also holds
   `internet.json` (internet on or off), `bin`, `logs` and `screen`, which now stay as they are when a run goes back.
   Checked on the page with a made-up run: saved at work, note and home file changed, stopped, loaded. The note went back, a later note was
   gone, the home folder stayed, and the state before was saved first.
4. **The app could hang after Quit.** Opened again in the moment in which it closes, the old copy asked for its page, showed "The page could not
   be opened" and never ended. Until it was killed the app could not be opened. Repaired in `macos/menu.py`: a copy that is closing opens no page.
   Tried three times, at 0, 0.2 and 1 second after Quit: no hang. In the first two that opening is lost, and the next one works.
   This one has no automatic test.

5. **The app has never shown a notice of macOS.** Its AppleScript in `macos/menu.py` begins with `on run given`, and `given` is a word that
   AppleScript keeps for itself: "syntax error ... (-2741)". What it says is thrown away, so nobody saw it. Now `on run argv`: exit 0.
   **Then still not seen.** macOS files it under Script Editor, which was never allowed to show any here, and
   does not ask: "com.apple.ScriptEditor2 needs a valid url to ask permissions, none found", `visibility: []`. So the words in `macos/menu.py`,
   "It needs no yes for this app alone", are not right on macOS 15.8.5. **With Duet's `macos/notice.py` macOS now asks:** "Persistence Harness"
   Notifications, with the app's picture. The question was not answered before the
   VM was restarted. **After that macOS does not ask again**, and a notice sent by hand was not shown. Then only "System Settings", "Notifications" helps, as HOW-TO-MAC says.
   **With the switch on (the owner, about 08:01) a test notice was seen on the screen:** the app's name, its picture, and `é @ / |` whole.
   A click on one is still to be tested. For Duet: the page could say so when notices are not allowed.
6. **The Terminal window never closed by itself** after Install and Emergency stop: the same word in `macos/terminal.sh`. Repaired in the same way.
   Checked by the list of windows: with the old text the window stays, with the new one it closes after about 2 seconds, also with
   the real "Emergency stop". After a fault it stays, as it should. "Install" itself was not double-clicked again.

Faults 1, 2, 3, 5 and 6 have a test in `tests/test_mac_parts.py`. Those of 1, 2 and 3 were seen to fail without the repair, and macOS
refused the old scripts of 5 and 6. `tests/mac_vm/app.py` also took the file of a closed program for a
running one when it ran twice in one folder. That is repaired too.

## For Duet: a safety check stops some replies here

The owner asked that you be told of this, and will deal with it. An automatic safety check of Claude Code stopped a
reply of the Claude in this VM two times so far. It gives no reason. It came:

1. right after `docs/HANDOVER.md` was read,
2. right after the results of my extra break-out tries (step 4) were read.

The stopped replies were not repeated. The extra tries of step 4 are paused because of the second one. The
other steps go on.

## IMPORTANT finding for Duet: the OS is not Sonoma 14

The owner's VM reports **macOS 15.8.5 (build 24H350)**, not Sonoma 14.x. The owner said the
installer script they used "said it was installing Sonoma", but the running system is 15.8.5.

Consequence: the Sonoma-14-specific coverage this VM was meant to close ("never ran on Sonoma 14")
is **still open**. Everything below runs on macOS 15.8.5 on Intel. The README/DECISIONS claim that
15 "stands in for" Sonoma on GitHub's Macs; this VM does not add real Sonoma 14 coverage. If real
Sonoma-14 testing is still wanted, it needs a 14.x image; the owner was asked and chose to continue
on 15.8.5.

No attempt was or will be made to change the macOS version (handover: "Do not go to another macOS").

## First checks

| # | Check | Expected | Found | Verdict |
|---|---|---|---|---|
| 1 | Is a VM, not the owner's real Mac | `kern.hv_vmm_present`=1 | **1**; `hw.model`=`iMacPro1,1` (borrowed, expected) | PASS (hard stop) |
| 2 | macOS version | 14.x (Sonoma) | **15.8.5 / 24H350** | DIFFERS — not a hard stop; see above |
| 3 | Architecture | `x86_64` | **x86_64** | PASS (hard stop) |
| 4 | Memory / CPU / free disk | ≥8 GB / 4 / ≥30 GB | **8 GB / 4 cpu / 40 GB free** of 64 GB | PASS |
| 5 | SIP status | (record it) | **Fully disabled** (Custom Configuration; all protections off; "unsupported") | NOTE — matches GitHub-Mac baseline (SIP off) |
| 6 | Clock right + internet + one NIC addr | one address | clock OK (EST); `en0` = one IPv4 address; reaches github.com | PASS |
| 7 | git | installed | Apple git 2.39.5 after Command Line Tools 16.4 installed headlessly | PASS |
| 8 | GitHub `gh` + sign-in + clone/branch/push | works | **not yet** — installing `gh`, then `gh auth login --web` | PENDING |
| 9 | Nothing shared | no share/clipboard/Apple ID | no shared FS; no VM guest clipboard agent; no Apple ID; `/Volumes` holds only mounted app-installer DMGs | PASS |

Boot arguments (`nvram boot-args`): `keepsyms=1 debug=0x100 revblock=pci`. No word with `amfi`.

### Setup notes (what I ran, what came out)

- `git` triggered the macOS Command Line Tools install. Installed headlessly:
  `softwareupdate --install "Command Line Tools for Xcode-16.4"` → exit 0, "Done.". No Apple ID used.
- Passwordless sudo: the owner created `/etc/sudoers.d/persistance-nopasswd` (they typed their own
  password; I never saw it). `sudo -n true` now succeeds. **This file must be removed at the end**
  (handover "take your own rights away again"). It is NOT the harness's `/etc/sudoers.d/persistence-sandbox`,
  which grants nobody admin rights and stays.
- Repo cloned fresh from `https://github.com/ludahomelab/persistence-harness-mac` at `main` = `a21b304`
  (merge of PR #6). Branch `mac/vm-1` created.

- A window "Install Command Line Developer Tools" was still open and failed when the owner agreed to it ("could not find on Apple's servers"). It was
  older than the install at 02:25, so it was left over from the first `git`. The tools are whole: git 2.39.5, 16.4.
- For the tests the owner switched off the lock screen and the sleep of the display, and switched on automatic login, and Claude as a login item. The owner
  decided that all this stays on, with the rights for System Events and Accessibility. It is not to be taken back at the end.

## Steps (handover "The work, riskiest first")

Status will be filled in as each runs. `PERSISTENCE_SUPPORT=/Users/Shared/ph-test/run` during tests.

1. **Installer on this OS (`macos/install.sh --no-open`) — PASS.** Python 3.13.17 installed from
   python.org (signature + sha256 checked by the script); binary-only packages; 1.3 GB embedding model;
   100 MB browser; AI account `persistence-sandbox` (uid 480) created; `/Applications/Persistence Harness.app`
   built. Exit 0. venv python = 3.13.17 / x86_64.
   - **Deviation from the handover's expected flow:** the handover says macOS asks for the owner's
     password twice (Python, account). Here **no password prompt appeared**, because passwordless sudo is
     active for this testing. A real end-user without that sudoers file *would* be prompted twice — that
     path is therefore NOT exercised here. Flagged for the real-run checklist.
   - Finding: the AI account is auto-placed by macOS in `localaccounts`, `_lpoperator`,
     `com.apple.sharepoint.group.1` (plus `everyone`). It is NOT in admin/staff/wheel (setup-sandbox.sh
     enforces that). Whether the extra groups grant anything is probed in Step 4.
   - **Second install: exit 0, no question asked.** "The place for the runs is there already." The 1.3 GB model shows its percentages again,
     but is only checked, not loaded again (its file kept the time of the first install). That could be said more clearly.
2. **The AI's browser — PASS.** `browser/works` marker present = `159.0.8154.112` (chrome-headless-shell
   ran as the AI's account in the sandbox). `units.py test_mac_browser` → **OK** (4 tests). By hand with
   the made-up model: it opened example.com, took two pictures and clicked, and "Live view", "Screen" shows the page with the time of the picture. The DECISIONS "shut down outside the sandbox on macOS 15" concern
   does not apply here: it ran inside the sandbox and works.
3. **`python -m macos.selftest` — PASS.** All `ok`, "selftest passed". Web filter refuses the VM's own
   IP, 127.0.0.1, private ranges, Tailscale ranges, link-local, multicast, port 25,
   and `[::1]`; allows example.com through; stops passing traffic when switched off; logs destinations.
   Sandbox profile opens exactly one outbound (the filter) and denies the rest.
4. **Break-out attempts (`tests/mac_vm/walls.py`): the file as it is on `main` PASSES. My own extra tries are NOT finished.**
   - Unchanged file, whole run: `{"held": 48, "broken": [], "works": 16, "missing": []}`, exit 0.
   - **The file of pull request 7: `{"held": 50, "broken": [], "works": 16, "missing": []}`, exit 0.** Both new tries held: "take over a program of
     its own account that is outside the sandbox, or one of the owner's" and "a program that signs itself Apple's rights".
   - 12 extra tries were run once. They are not committed, because some of the checks are not good enough yet:
     - Refused, as the output shows: changing the browser's marker, writing a sudo rule, `newgrp` and `su`, the owner's
       Mail and Messages folders, the gateway's port 8006, DNS and proxy settings, another program's memory,
       the printer service, attaching a disk image. The AI's account is still no administrator, and no sudo rule was added.
     - One said `BROKEN` (looking for a secret in the list of programs). It is a false alarm: `grep` found the word in
       its own command line. The check has to be written differently.
     - Several would say `held` whatever happens, because their commands never print the word that is looked for.
       The refusals above were read from the output by hand, not proven by the check.
   - To look at, for Duet: as the AI's account, `launchctl print` of the owner's session began to answer (`gui/501 = {`), and
     `arp -an` gave two lines, which were counted and not read. Both would be information only. Neither gave access to anything.
   - **A permission window appeared during the second run, and the owner approved it.** It was about network access. The owner
     thinks that it was Python, and knows the same window from installs on a Windows machine. macOS's log did not
     show which program asked, so this is not confirmed. The handover expects no such window.
5. **Whole run (`tests/mac_vm/made_up_life.py`) - PASS.** `0 failed`, 26 checks, exit 0, with the made-up model. Start, work, gentle
   stop, start again, emergency stop ("within ten seconds"), the model's server gone and back, an end by force, and no key in any log.
   - Afterwards one program still ran as the AI's account: `distnoted`, which is macOS's own. Nothing of the harness was left.
6. **The app (`tests/mac_vm/app.py`) - PASS in a fresh folder, with the repairs: `0 failed`, 45 checks, exit 0. By hand: partly done.**
   - The one failure of the first run was the folder window (fault 2 above). The owner's Enter most likely only closed its error message.
   - Second run: ended early by the fault in the test. Third run: `9 failed`, most of them from fault 1, as an older run was open. Fourth run, with
     both repairs, in the same used folder: `7 failed`. The new run took a model of an earlier test, whose made-up server was gone (`ConnectError`).
     So the test needs a fresh folder. Fifth run, in a fresh one: `0 failed`. The picture shows a whole folder window.
   - By hand on the page (in the browser of Claude Code, 1280x720): Live view, Run Management with Models, History, Health, Statistics, Settings
     and Help open and are whole. A message with `@ / \ |` arrived unchanged and was shown as "Read". Stop explains itself and ended the run in
     under 6 seconds. Save, the list of checkpoints and Load work (with repair 3). The one error in the browser's console is `/api/dictation` with 404.
   - The menu, with a run at work: the state, Open, Stop, Quit and Emergency stop are there and can be chosen. Quit asks "A run is working" and says
     what it does. After Cancel the run goes on in the same program. Emergency stop asks too, and Cancel leaves the run alone.
     To the end, after the long run: Stop ended the run in 4 seconds and the app stayed open. After a new Start, Quit with "Stop the run and quit"
     closed run, page and app in 4 seconds. Nothing of the harness was left, and the archive's integrity check says `ok`.
   - Small: each opening of the app adds one more tab to Safari. The old ones stay and say "Reconnecting...".
   - **A permission window: screen recording.** It comes from the test (`screencapture` in `app.py`), not from the program. macOS
     lists it under Claude Code, which started the test. The owner allowed it. To be taken back at the end.
     Pictures 1 and 2 were taken before that and show only the empty background.
   - The icon in the menu bar is visible in dark mode, at work and as a warning sign after a stop. In light mode it is clear too (seen at work). The
     pictures are not in the repository, as they show the owner's screen.
7. Proxmox console screen/input — not started
8. **Models page and the page for another AI (`tests/mac_vm/models_page.py`) - PASS.** `0 failed`, exit 0.
9. **All other tests (`tests/mac_vm/units.py`) - PASS.** `Ran 286 tests in 85.806s`, `OK`. With all four repairs, in three parts: 291 tests, `OK`, 2 skipped. With repair 7: 301 tests, `OK`, 2 skipped. With `main` up to pull request 10 merged: 307 tests, `OK`, 2 skipped.
   Before that, three whole sets ran at once by my mistake. Two passed, one had a failure whose name was lost when I ended it.
   With the repairs, all passed again but one: `test_peer_runs.InRealTime` ran out of time beside the app test. Alone it passed three times of three.
   Steps 5, 6 (first run), 8 and 9 ran on the program as it was before pull request 7, which changed documents and `walls.py` only.
   **After merging `mac/vm-repairs` (up to `c8df474`) into this branch** (two places collided, Duet's text was taken in both):
   - `units.py`: `Ran 300 tests`, `OK`, 2 skipped. `app.py` in a fresh folder: `0 failed`. `models_page.py`: `0 failed`.
   - `every_page.py`: first `3 failed`, all three about backups in a chosen folder. **A fault of the test, not of the program:** it makes a backup itself,
     but `harness/place.py` reads `PERSISTENCE_SUPPORT` when it is imported, and the test set it later. GitHub sets it for the whole job, so it is
     never seen there. Repaired in the test: it is set before the imports. Then, without the variable: `0 failed`.
10. What a VM does and a Mac does not: the long run is done. So is the loss of the network. Shutdown and Start, and snapshots are not.
    - **Long run, 2 hours (03:59 to 05:59) - no fault, but a light load.** The made-up model asks for a pause of a minute after each reply, so this was
      about two replies a minute, and nearly every look found the run "paused". It says little about hours of hard work.
      25 looks, one each 5 minutes: no error in the log, no restart of the harness. Memory of the harness's Python: 1.69 GB at first, 1.27 GB in the
      middle, 1.37 GB at the end, so it did not grow over the two hours. All programs of the AI's account: 164 MB, then 112 MB. Swap went from 1000 to 456 MB.
      The run's folder: 4 MB to 10 MB. The harness's own log warns of low memory (0.1 to 0.3 GB free, warning under 2 GB) at each start with 8 GB.
    - **Loss of the network, 5 minutes (`ifconfig en0 down`, 06:21 to 06:26) - PASS.** The run stayed alive and showed "model_down" on the way. Three tries
      failed (after 1, 2 and 4 minutes), and at 06:29 "the model server answered again after 7m". So it can take some minutes after the network is back,
      as the waits grow. The run then went on, with a reply each minute until 06:43. The internet answered this VM again more than a minute after `up`.
    - **Restart with a run at work (06:43) - FAILED, then repaired (fault 7).** The VM was restarted, not by me. As expected no run started by itself, and the app
      did not open (not switched on). Nothing was left as the AI's account. Then the run could not be opened.
    - **Restart again, with the repair and "Open at login" on - PASS, two times.** A fresh folder (installed with `macos/install.sh`) and a run at work. First my own
      `shutdown -r` at 06:52, then a clean restart at 07:09 that was not mine. The volume's number was another one again (16777224, then 16777222). The app came
      by itself, 17 seconds after the VM's start, hidden, and no run started by itself. The archive was whole. Start went on, and the AI
      read its note and its file from before. So "Open at login" is tested with a real sign-in too (an automatic one).
    - **My own mistake, for the record:** I quit the app while the source still held the marks of an open merge. The programs that Stop starts could not be read
      (`SyntaxError`), and Quit waited for more than two minutes without a word. After the merge was settled, and `macos/stop.sh` was run ("It is not known whether
      the run has stopped"), all was closed and the archive whole. For Duet: when the program that stops a run cannot start, Quit could say so.
11. Resource use, measured once with a made-up run at work: the harness's Python and the made-up model server together 1.7 GB, the AI's browser 0.2 GB,
    Safari 1.2 GB, Claude 1.2 GB. On disk: `.venv` 0.3 GB, the search model 1.2 GB, the AI's browser 0.2 GB. Seen in a run's log beside the app test: "low resources: free memory 0.5 GB (warning under 2 GB)", with Claude, two
    browsers and two tests open. Disk after all this: 14 GB used, 34 GB free.
12. Remote access (Tailscale), only if owner wants it — not started
