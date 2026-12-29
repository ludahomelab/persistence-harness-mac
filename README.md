# Persistence Harness for a Mac

A program that lets an AI model go on by itself, with a memory of what it does. You can
write to it, watch it and stop it. This version runs on macOS, and is made for a **macOS
virtual machine that does nothing else**. The AI gets an account of its own there, with a shell,
a browser and the internet. The model itself runs somewhere else: on another computer in
your network, or at a company if you want that.

![Live view: its thoughts, and a message that waits](app/docs/how-to/pictures/live-view.png)

(The pictures are from the Windows version. The page is the same.)

## What it needs

- **macOS 15 (Sequoia) on an Intel processor**, as a virtual machine under Proxmox. That is what it is made for and tested
  most. It also ran on macOS 26, and on Apple silicon. It installs on macOS 14 (Sonoma), where nobody has tried it.
  This page begins where macOS runs already.
- **8 GB of memory and 4 processors.** The program itself takes about 0.8 GB. The rest is for macOS, the
  browser and what the AI starts.
- **64 GB of disk.** The program takes about 2.5 GB of it, with the AI's own browser and the model that searches its archive.
- **A model** at an address: any server that speaks the OpenAI chat form, such as Strata, Basalt, LM Studio, oMLX or
  vLLM, with a context of 32,768 tokens or more. A cloud model works too. It costs money at its provider, and
  a daily limit is on from the start.
- **No Apple ID**, no iCloud, no App Store, no Homebrew.

## Keep the VM apart

The AI runs in an account without administrator rights, inside a sandbox of macOS, and its only
way out is a filter that lets it reach the public internet and nothing in your home. That is a wall
within one system. It is weaker than a machine of its own, so the VM is the second wall:

- **No shared folders and no shared clipboard** between the VM and other computers.
- No Apple ID, no mail, no passwords in the browser, no other work in it.
- Before the first real run, sign out of Claude and GitHub there. [The checklist](docs/CHECKLIST.md) goes
  through it step by step.

## Installing

1. In the VM, load this repository with `git clone`, or with GitHub Desktop. (A ZIP from the
   browser works as well, but macOS then stops each file that is double-clicked until you allow it
   under **System Settings**, **Privacy & Security**.)
2. Double-click **Install Persistence Harness**. A Terminal window shows what it does. It asks for your
   password at most twice: to install Python from python.org, and to make the AI's account.
3. The page opens in your browser, and an icon appears in the menu bar. Add a model under
   **Run Management**, **Models**, then make a run. For a model in your network macOS asks once whether the program may find
   devices there. It has to be allowed.

From then on it is **Persistence Harness** in Applications. Install again to repair it or after a newer
version was loaded. Runs and settings stay.

- **The icon in the menu bar** says whether a run works, and has Open, Stop, Quit and Emergency stop. Quit
  stops the run, and says so. Closing the page stops nothing.
- **Emergency stop** in this folder ends everything at once, also when nothing else answers.
- **Uninstall Persistence Harness** in this folder takes the app away. The runs stay in
  `/Users/Shared/PersistenceHarness`.

Answers to other questions are in [Help](app/docs/HOW-TO-MAC.md), which is also in the program.

## Safety, in plain words

- The model is an AI. It can be wrong.
- It acts on its own: it can open websites and send messages. That goes out through your internet
  connection, and you are responsible for it.
- It cannot open your files, the page, its model's server or your home network. That lowers the risk. It
  does not remove it.
- Stopping cannot undo what was already done.
- Your runs are kept on this Mac, unencrypted. With a model in your own network the program sends your messages
  and its thoughts to nobody else. With a cloud model, all that the model reads, thinks and does goes to its
  provider, who keeps it by its own rules.
- The program sends no usage statistics to anyone. See [privacy](app/docs/PRIVACY.md).

## What was tried

On GitHub's own Macs (macOS 15 and 26 on Intel, macOS 26 on Apple silicon), with a made-up model: the
installer, the app, whole runs, all stops, the Models page, and about fifty attempts to get out as the AI's
account. [The decisions](docs/DECISIONS.md) say how, and why it was built this way.

Not tried yet: macOS Sonoma, a VM under Proxmox, a Mac with System Integrity Protection on, a real model, a real phone. [The handover](docs/HANDOVER.md)
lists what is left to do there.

## What is not in it

Night mode, dictation, models that run on this Mac, and updates by itself. The Windows files are still in this
repository, so that later changes on Windows can be taken over. On a Mac nothing of them runs.

## Who made it

- **Brice Hoehn** ([bricehoehn](https://github.com/bricehoehn/persistence-harness)) made Persistence Harness, for
  Windows. Nearly all of this is that work.
- **techy702** ([macos-port](https://github.com/techy702/persistence-harness)) made the first Mac port: the AI's own
  account and the sandbox around it come from there.
- **kajjeb** wrote parts of the Windows version that are in here too: the guard against loops, the time between
  quick calls, and running from the source.
- **ludahomelab** put this version together, with the connection to an AI in another harness. The code for
  the Mac was written by Claude.

None of them answers for this version, except ludahomelab.

## Licence

Apache License 2.0, free of charge. Copyright 2026 Brice Hoehn. Parts made by others
keep their own licences: [third-party notices](app/docs/THIRD-PARTY.md).

## Help

Questions and faults of this Mac version: https://github.com/ludahomelab/persistence-harness-mac/issues
(public). Never put details of a security hole, or private data, into a public issue. Say only that
you found one, and ask for a private way.
