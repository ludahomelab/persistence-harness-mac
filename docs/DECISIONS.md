# Decisions

Every choice that was made while building the Mac version, and why. Written by Claude. Nobody was
asked on the way; this is the place to disagree with one.

## The Mac it is made for

- **macOS 15 (Sequoia) on Intel, in a VM, is what it is made for.** The owner's first VM has 15.8.5, and they expect later ones to have it
  too. It was planned as Sonoma 14, so the installer takes 14 as well, and 26 and Apple silicon, because nothing had to be given up for them.
  **Sonoma was never tested.**
- **No Apple ID, iCloud, App Store or developer account.** The program is loaded from GitHub and python.org.
  Its app is a folder that the installer makes on the Mac itself, so macOS has nothing to check.
- **Should a VM have Sonoma: it gets few security repairs now.** Apple's list shows 14.8.10 on December 21, 2026, and nothing
  for Sonoma between September and mid December while 15 and 26 got theirs. So the VM should do
  nothing else, and stay behind Proxmox.
- **Apple's System Integrity Protection is off in the VM, and the AI's walls do not lean on it.** It keeps even root from changing
  macOS's own files, and everybody from [looking into its programs](https://developer.apple.com/library/archive/documentation/Security/Conceptual/System_Integrity_Protection_Guide/RuntimeProtections/RuntimeProtections.html).
  The AI's account is not root and has no way to become it. The account, the file rights, the sandbox and the filter do not need that protection.
  GitHub's Macs have it off as well, so every attempt to break out was made in just that state. Two were added for it: taking
  over a program that runs under the AI's account outside its sandbox, as some helpers of macOS do, and a program that signs Apple's
  private rights to itself. All 50 held on macOS 15 and 26 (Intel). What is weaker: a fault in macOS that makes somebody root would then open macOS itself as well. So the VM
  is the wall that counts in the end, and nothing of the owner's should be in it. With the protection on, nothing was tested.

- **macOS 15 asks once whether the app may speak to the owner's network.** It has to, because the model is there. No program can
  give itself that permission. So the app says in that window what it is for, and the page says where to allow it when a server nearby is not reached.
  Apple recognises a program by its signature, and the app has none of Apple's. So it may ask again after an update of Python or of the app.

## The wall around the AI

- **The VM is the AI's machine. There is no second VM in it.** Nested virtual machines on a Proxmox
  Mac would be slow and fragile.
- **An account of its own, and a sandbox around it.** `persistence-sandbox` has no password, no login, no
  administrator rights and none of the owner's groups. Every command runs in macOS's `sandbox-exec` with a
  list of what is allowed. Either of the two alone would hold most of it. `sandbox-exec` is marked as
  deprecated by Apple, still there in macOS 26, and used by Apple's own programs.
- **The same web filter as on Windows and Linux** (`vm/egress_proxy.py`), in place of the smaller one that
  the first Mac port had. The rules, the limits, the log and the wall around Link's relays are then
  one text, and a repair in one is a repair in all. What it asks of the system on a Mac is in
  `vm/macproc.py`. Where it cannot learn which network card leads out, commands run without internet.
- **The AI's commands reach one address on this Mac: the filter's port.** Not the page, not the model's
  server, not the home network, not Proxmox, not a relay.

## Python and its parts

- **Python 3.13 on Intel, 3.14 on Apple silicon.** `onnxruntime`, which searches the AI's archive, has no
  Intel build after 1.23.2, and that one is made for up to 3.13. 3.13.17 is the last with an installer
  from python.org. It is checked by its sum before it is opened.
- **No compiler and no Homebrew are needed.** Every part comes ready made (`--only-binary`). Homebrew
  calls Intel Macs and Sonoma "Tier 3", without support, and will drop Intel after September 2027.
- **Every part is there ready made for Sonoma on Intel.** PyPI was asked for exactly that on December 29, 2026, with the
  versions in use. The newest demand is numpy's: macOS 14.

## The AI's freedom inside the VM

- **No limit on time or size, unless the owner switches one on.** The first Mac port ended every program after 5
  minutes of processor time and every file at 1 GB. Both are now switches under "Settings" and off. The
  time a command may take is still the harness's own rule, as on Windows.
- **It installs what it likes, in its own home.** Python packages with `pip`, and other programs with `micromamba`
  (conda-forge), which is one file, needs no administrator and no compiler, and still makes programs for
  Intel. Homebrew in a private folder was looked at and left out: Homebrew itself calls that unsupported, it would
  build nearly everything on an Intel Mac from source, and its Intel support ends in September 2027.
- **A browser it can click in, and no desktop.** macOS gives a screen only to the account that is signed in, and
  letting the AI into the owner's screen would open the page and every program of the owner to it. Its
  own browser runs without a window, in its account and sandbox. The `desktop` tool takes pictures of it, clicks,
  types and scrolls.
- **The browser is `chrome-headless-shell`**, which Google makes for servers and tests. The Chrome that people use was tried
  first: it does not start in the sandbox, because it asks for a screen and for dozens of services of the account
  that is signed in. The installer loads the newest one from Google (100 MB) and replaces it at every repair or update.
  Its own inner sandbox is off, because macOS allows none within another. So a website that breaks out of the
  browser is where the AI's commands are, and no further.
- **One permission more in the sandbox, for the browser alone.** The parts of a Chrome find each other under a name that
  the first of them registers with macOS, `org.chromium.Chromium.MachPortRendezvousServer.` and a number. The sandbox lets that name through and
  no other. With it the browser opens pages, clicks and takes pictures on macOS 15 and 26 (Intel). It asks for about thirty things more
  (the window server, the clipboard, the place on earth, the graphics card), gets none of them, and works.
- **No screen where the browser does not run.** Whether it starts for an account that is not signed in depends on macOS.
  Outside the sandbox it did not on macOS 15: macOS's own window manager library ended it, and Firefox as well. Inside, it never
  reaches that library's service. macOS 14 is not known yet. So the installer tries the browser once as the AI would use it. Where it does
  not run, it is deleted again, and the AI has no `desktop` tool and is not told of a screen. Its shell, web search and pages as text do not need it.
- **`ps`, `pgrep`, `pkill`, `nohup` and `setsid` are small programs of the harness.** macOS's own `ps` and `nohup` are
  not allowed in a sandbox, and `setsid` does not exist there.
- **What did not get looser:** its account without rights, the sandbox, the filter, the harness, the archive,
  the stops and the page. `tests/mac_vm/walls.py` tries to get out in about fifty ways and says what became of each.

## The model

- **Anywhere: this Mac, a number in the home network, or https to any place.** The rules for addresses are
  those of the other versions (`harness/endpoint.py`, `harness/cloud.py`): without encryption nothing goes to a
  name, because a name could lead out of the network.
- **No address is assumed.** The first Mac port asked 127.0.0.1:8000. In a VM without a graphics card there is
  no model at that place.
- **The size of the context is the one the server names**, read from the same three fields as on the page, or
  the one the owner gives. The first Mac port knew one of the three and otherwise took the smallest size
  without a word.
- **A paid model goes through the cloud path**, with its prices and its daily limit. It is off until the owner
  adds one with a key.
- **The AI's own commands do not reach its model's server, wherever it stands.** At home it is behind the
  filter's walls. For one on the internet the filter is told its name (`--model-host`) and refuses the name and
  its addresses, as it does with Link's relays.

## The app

- **The icon is an app that the installer makes on this Mac.** A folder with a name, a picture and one line
  that starts the program. Made here, it needs no signature and no notarization. It is not in the Dock: it
  lives in the menu bar, as programs do that go on without a window.
- **macOS's notices come from a second, tiny app inside the first** (`macos/notice.py`). macOS shows a notice only for an app that its owner
  has allowed, and asks for that once. A notice sent by a script counts as Script Editor's, which macOS never asks for: nothing is seen, and nothing is said
  (found on macOS 15.8.5). The icon's own program counts as "Python". So macOS itself makes a small app out of a few lines at the installation, with
  the program's name and picture. The first notice comes when the app is first opened, so that macOS asks while the owner is there.
- **The page stays in the browser.** An own window would need a second kind of program to look after, and
  the page is made for browsers. The menu's "Open" and a second double-click bring the page that runs.
- **Quit stops the run, and says so before.** The run is the owner's, not the icon's: closing the page,
  signing out of the page or an end of the icon by force leaves it working. Only Stop, Quit and
  Emergency stop end one.
- **The background part is the one of Windows and Linux** (`app/host.py`), with what differs in `macos/`. The
  small page server that the first Mac port had of its own was taken away: two of them would have to be
  kept safe. With it went its scripts for remote access. Remote access is now the program's own page.
- **Runs can work under the page.** The first Mac port ran one at a time in a Terminal window. The runs, their
  settings, checkpoints and Trash are now the same as on Windows.
- **Who may speak to the page:** the ticket in its address, a cookie, and the account of the program
  that asks. macOS tells which account a connection on this Mac belongs to, so another account
  gets no answer. The AI's account cannot open a connection to the page at all.
- **Keys lie in a file that only the owner's account can open**, not in the keychain: a program without a
  developer's signature would make macOS ask for the password again after every change of Python.
- **Windows' own picture for a device's key is not there.** On Windows that key can be kept in the
  security chip. Here it is a file too.
- **Tailscale is the package from Tailscale's own site.** The one from the App Store needs an Apple ID, and
  runs as the owner's account, where another program could stand in for it. The program checks who made it
  before it believes it.
- **What stays out:** night mode, dictation (its engine is made for Windows), engines on this machine
  (the Mac runs no model), updates by itself, and "PC mode".
- **A checkpoint holds the mind, the notes (`/memory`) and the messages, not the AI's home folder.** On Windows it
  holds the whole disk of the machine. Copying the home at every checkpoint would take much space on a
  small VM. A snapshot of the VM in Proxmox holds everything.
- **A run is known by its folder, not by the number of its disk** (`disk()` in `harness/place.py`). macOS numbers its disks anew at
  each start. The first restart of the owner's VM changed 16777223 to 16777224, and the page then opened no run any more. Now a file is
  known by its own number and the time when it was made, which stay. Runs from before this repair come
  along at the first start after it (`_renew()` in `harness/run_selection.py`): the program tries the numbers that macOS gives first, and
  a run is taken over only if nothing but that number is new. The disk's own lasting name (its UUID) would have done as well, but
  some disks have none.

## How it is tested

- **On GitHub's own Macs**, free for a public repository: `macos-15-intel`, `macos-26-intel` and `macos-26`.
  The first is what the owner's VM has, macOS 15 on Intel. GitHub has no Sonoma any more. These are virtual machines too.
  What they cannot show stays on the list for the real VM: Proxmox's screen and network
  card, and macOS's questions for permission. System Integrity Protection is off on them, as in the VM.
- **With a made-up model.** No real model, key or paid service was used.

## The Mac version of bricehoehn

On December 28, 2026, while this one was nearly done, bricehoehn put a Mac app into the original project (version 1.2.2,
`7c9fdb8`, eight commits after `4dc1f2d`; `MACOS.md` and `macos/` there). It was read, not merged.

- **It does not replace this one.** It is built for Apple silicon only: its Python, its parts and its virtual machine are
  arm64. Its AI works in a Debian Linux VM under QEMU with Apple's hypervisor, which a macOS VM on an Intel Proxmox cannot
  run. Here the macOS VM itself is the AI's machine.
- **What both found, each for itself:** a hard end of a connection needs its two numbers in another form off Windows
  (`cut_off()`), and a gentle stop has to wait a moment for the program that watches over the run. The second repair is nearly the
  same text there and here.
- **Nothing of its code was taken.** The window and the menu (`main.swift`, `Onboarding.swift`, `LocalUpdates.swift`) are in
  Swift, and need Apple's compiler on the owner's Mac or a signed download. The menu here is Python and needs neither. Its
  `macproc.py` looks after QEMU and needs one more package (`psutil`) for what the kernel is asked directly here. Its tests
  are for its own package.
- **A thought worth having later:** its page stands in a window of its own instead of the browser.
- **The two `macos/` folders have no file name in common**, so they can lie in one folder. The clash is elsewhere: both put
  "on a Mac, do this" into the same places of `app/front.py`, `app/setup.py`, `harness/owner.py`, `harness/place.py`, `harness/power.py`,
  `vm/egress_proxy.py`, `ui/life.py`, `ui/managed.py` and `scripts/emergency_runner.py`. When it comes in here, those places have
  to ask which of the two kinds a Mac is: one with a sandbox (`world = "sandbox"`) or one with QEMU. Nine files clash for
  this reason, and four more (`app/setup_work.py`, `app/machine.py`, `vm/build/install.py`, `vm/start.ps1`) clash with
  the ludahomelab Windows version already.
- **It should come in through the Windows version**, like every other change: first merged there, then here.
- **One repair in it is for Windows:** `df765f8` and `98e7a7f`. Repair no longer counts runs in Trash and no longer loads a
  model that was removed. A Mac has no setup and no models of its own, so it was not taken alone.

Both are under the Apache License 2.0, and bricehoehn is named as the maker in the README.

## Working in this repository

- **The Windows and Linux files stay**, also those that a Mac never runs. A later change on Windows can
  then be merged without conflicts.
- **What another version already repaired was taken as its own commit** (`git cherry-pick -x`), with its
  author.
