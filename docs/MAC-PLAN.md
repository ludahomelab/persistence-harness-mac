# Mac version of Persistence Harness: plan for the Proxmox macOS VM

Written by Claude (Duet), not by the owner. This is the plan as it stands after what the owner wrote on
December 28, 2026, between 10:50 and 11:01 PM ET. If their own messages say something else, they win.

What the owner changed after the first version of this plan, in their words:

- "im using this script to setup the vm and it build a senoma vm work with that
  https://github.com/lucid-fabrics/osx-proxmox-next". So the target is **macOS Sonoma 14 on Intel**,
  not Tahoe. Everything has to install and run on Sonoma. Newer versions stay supported where that
  costs nothing.
  *(Added on December 29: the finished VM has macOS 15.8.5, Sequoia, on Intel,
  and the owner expects later ones to have it too. It is the main target now: read "Sonoma" below as that.)*
- "yes there will be no apple id or anything else cloud based enabled or supported". So nothing here
  may need an Apple ID, iCloud, the App Store or a developer account. A model in the cloud stays a
  choice of its own, and it is off until the owner sets one up.
- "also i authorize you to push and do merges yourself, work up until you need the actual vm and
  claude code". So Claude merges each pull request into main of this repository, in order, once its
  tests pass. Every other repository stays read-only.

What the owner changed before that, in their words: "the mac os vm will now be a proxmox vm
running on proxmox so it will have to start fresh anyway"; "you duet are going
to do most the work and hand off what needs to be handed off to a new claude
code running in the new mac vm once i set up claude code in it"; "you may begin
working on your part up until you need the claude code on the mac".

## GOAL
Build ludahomelab/persistence-harness-mac: Persistence Harness running inside a
macOS VM on the owner's Proxmox. The VM itself is the AI's machine, with no second
VM inside it. Proxmox is the outer wall and limits memory, processors and disk.
The model runs elsewhere, on their network or in the cloud.

## WHO DOES WHAT
- Duet leads: research, design, code, tests, docs and packaging, for every job
  below, as far as it can go without a Mac.
- The new Claude Code in the Mac VM does only what needs a real macOS: install,
  run, permission prompts, screen and input, isolation attempts, app icon and
  menu bar, and fixes found there.
- The owner sets up the macOS VM and Claude Code in it. Neither is ready yet.
- Work through Duet's part without stopping for approval. Choose the best
  option and record why in docs/DECISIONS.md. If one part is blocked, note it
  and go on with the others.
- Stop when only work that needs the Mac is left, and tell the owner it is ready
  for the handover. Don't use Claude Code before that.

## WHAT PROXMOX CHANGES (checked December 28, 2026)
- Proxmox PCs are x86, so this VM runs Intel macOS: Sonoma 14. macOS 26 Tahoe is
  the last version for Intel. macOS 27 runs only on Apple silicon.
- The earlier work ran on an Apple silicon VM in Parallels. Recheck everything
  that assumed arm64: Python and pinned packages, compiled helpers, Homebrew's
  folder (/usr/local on Intel, not /opt/homebrew), MLX or other Apple-silicon-
  only parts. Keep the code working on both arm64 and x86_64.
- By default such a VM has no Metal graphics and a basic display. Don't depend
  on graphics acceleration. Check screenshots, mouse and keyboard early.
- Claude Code supports macOS 13 or later on x64 with 4 GB or more memory.
- Apple's licence allows macOS VMs only on Apple computers that already run
  macOS. Installing macOS on Proxmox is the owner's decision and their step. Don't
  write install, bootloader or workaround instructions for it. Start the setup
  guide from a macOS VM that is already running.

## WHERE THINGS STAND (check each one again first)
- Windows: ludahomelab/persistence-harness, main 8384ff3, includes Link.
- Linux: ludahomelab/persistence-harness-linux, main c8e34f4, includes Link.
  docs/FROM-WINDOWS.md there lists five fixes that Windows and Mac still need:
  d250c2e, a756ea6, 2744b99, 9f8697b and the web filter gap 6a27e7d.
- Mac port: techy702/persistence-harness, branch macos-port, f58552c.
- Mac repo: main holds Windows 8384ff3 with history. Branch
  mac/job-1-merge-and-run holds unfinished work from the Parallels VM. There,
  install, start, gentle stop, start again and emergency stop worked with a
  made-up model. Its last full test had five failed checks. Two causes were
  fixed afterwards but not run again. There is no pull request.
- "Start fresh" is about the VM. Read that branch and reuse what still holds,
  on a new branch. Don't delete or rewrite the old one.

## RULES
- Push only to ludahomelab/persistence-harness-mac. Every other repo is
  read-only. Never push or open pull requests to bricehoehn's, kajjeb's or
  techy702's projects.
- One pull request per job, in order. Claude merges each into main once its tests
  pass, and names in it what only a real Mac VM can show. Nothing is pushed to main
  directly.
- If you can't push, keep working locally and save a zip after each stage.
- The owner's other computers aren't part of Duet's work.
  Never claim you tested on their Proxmox or on a Mac you didn't have.
- Use made-up data and a made-up model server. No purchases, paid APIs or keys.
  Use GitHub's Mac test machines only if they cost the owner nothing. macOS minutes
  on private repos count more, so check first and prefer Intel machines.
- Keep the existing tests that apply passing. If a Mac fix also applies to
  Windows or Linux, list it for the owner first.
- The AI inside the harness always has its own user without admin rights.

## SET UP
1. Keep the Windows repo as remote "windows" and the Linux repo as "linux",
   both read-only.
2. Merge techy702's macos-port with a normal merge commit to keep authorship,
   or build on the old Job 1 branch if it already did that properly.
3. Save this plan as docs/MAC-PLAN.md in the Job 1 pull request.

## LEARN FROM THE OTHER VERSIONS FIRST
- Windows: read the merged pull requests and commit messages since
  bricehoehn's 4dc1f2d. Follow the same style for code, tests and wording.
- Linux: read docs/FROM-WINDOWS.md, docs/DECISIONS.md and docs/REPORT.md. It
  already runs the app layer outside Windows: app/host.py, app/front.py,
  app/entry.py, app/models.py, app/own.py, app/remote.py, linux/app_side.py,
  linux/neighbours.py and linux/words.py.
- Reuse what fits and name the Linux commit it came from. Don't merge the Linux
  repo in. Its closed box (systemd-nspawn) can't run on macOS.
- Check whether its other fixes apply, such as ed5da87 and harness/power.py.
- Write docs/FROM-WINDOWS.md: every Windows change as "works as is", "needs a
  Mac version" or "not needed on a Mac", with a reason checked in the code.
- Don't delete the Windows files. Leaving them makes later merges easier.

## JOB 1: MERGE AND RUN
- Python 3.14, as on Windows, on Apple silicon. On Intel Python 3.13, because the
  program behind the archive's search has no newer build for Intel Macs
  (docs/DECISIONS.md). macos/install.sh took whatever python3 it found, and the
  pinned packages can't install on an old one such as 3.9.
- Make it install, start, stop and emergency-stop. Bring in the five fixes.
- Run macos/selftest.py and the existing tests that apply, including Link's
  tests/test_peer*.py. Link stays off.
- Fix what the merge broke, even where git saw no conflict.

## JOB 2: ANY MODEL, ANYWHERE
The harness must work with a model on another machine on their network or in the
cloud. A model inside this VM isn't a goal, because it has no usable graphics
card.
- Remove every local-only assumption in macos/, including the checks in
  macos/selftest.py. Reuse the address rules in harness/endpoint.py and
  harness/cloud.py: plain http to a private network number, https to anywhere.
- Don't assume the model is on the machine that hosts the VM. Test with a
  made-up server. The real address is asked for later, at the first real run.
- Cloud models use the existing cloud path (harness/cloud*.py), with its daily
  limit on from the start. Never connect a paid API as a plain server.
- macos/local_server.py only reads loaded_context_length. Read the same fields
  as SIZES in app/servers.py, and let the owner choose the size.
- Keep keys out of logs, the run's settings and the repo.
- If the model's server disappears for a while, wait and carry on.
- The harness must also reach a Link relay, on their network or over https.
- IMPORTANT: only the harness may reach these. The AI's own commands must stay
  blocked from their network, Proxmox, the model server and the relay, also an
  internet relay. Test this.

## JOB 3: FEEL LIKE A MAC APP
The Mac port opens ui/ directly and skips the app layer. This job and Job 4
need that layer, so study how Linux runs it first.
- One icon to double-click that starts the harness and opens its page. No
  Terminal window, and no hunting for the address in a log.
- Opening it again brings back the running page, not a second one.
- A menu bar icon that shows whether it is running, with Open, Stop and Quit.
  Say clearly whether Quit also stops the run.
- If a Terminal window is ever needed, it closes by itself when all went well
  and stays open only to show an error.
- A Mac folder picker wherever the page asks for a folder.
- Correct the page's Windows wording for the Mac. linux/words.py shows one way.
- Check that the second Tailscale account feature works.
- Leave out night mode.

## JOB 4: MODELS PAGE ON THE MAC
- Add, test, choose and remove models from the page, as on Windows, with no
  Terminal commands. Reuse the existing page and app/servers.py.
- Make Link's "Other AI" tab work too, without connecting a real run.

## JOB 5: MORE FREEDOM INSIDE THE VM
- Make the 5-minute CPU limit and the file-size limit settings, off by default.
- Let the AI install its own tools in its own folders (Python packages, and
  Homebrew in a private folder if that works; on Intel it doesn't, see
  docs/DECISIONS.md).
- Keep its separate user without admin rights. It must not be able to change
  the harness, its archive, the stops or the network block. The Mac handover
  has to try to break out as that user and report each attempt.

## HANDOVER TO CLAUDE CODE IN THE MAC VM
Prepare it before saying you're ready. One complete prompt the owner can use, with:
- the repo, branches and pull requests, what is done and what is untested
- the Mac-only work as numbered steps with expected results, riskiest first
- first checks: it really is the Proxmox VM, macOS version, x86_64, memory and
  disk, Git, GitHub sign-in and push
- the permissions the owner gave the earlier Mac threads: inside that VM it may run
  things as administrator, install tools and change macOS settings without
  asking. That ends at the VM. It never asks for a password in chat. It uses
  separate test runs and a made-up model server, and asks before a real run or
  a paid model.
the owner's Persistence Harness project still has a MAC section written for the
Parallels VM. If the new Claude Code runs through that project, include the full
replacement text of that section, for the owner to approve.

Tell the owner what the VM needs: macOS version, memory, processors, disk and
display. Storage is scarce for them, so give the smallest disk that works.

## FINISHING
- Merge the latest Windows main again and rerun the tests.
- Rewrite the README: what it is, what the VM needs, no shared folders or
  clipboard, credit to bricehoehn, techy702 and kajjeb. Keep the licence.
- docs/CHECKLIST.md: numbered steps for their first real run, with the expected
  results. Begin with signing Claude and GitHub out of the VM, turning off
  Remote Control, removing any passwordless administrator file, and taking a
  Proxmox snapshot or backup. Use the Proxmox web page wherever possible.
- Report in plain language: what works, what was fixed, what is untested and
  what the owner needs to do, with pull request links.
