# The first real run

Written by Claude. For the owner, after the Claude Code in the VM has said that its work is done. Do the steps
in this order. "Proxmox" is Proxmox's own web page, and "the VM" is the macOS VM, on its screen under
**Console** there.

The first part makes the VM a place where nothing of yours is left to find. The AI is kept in an account of its
own, but that is a wall within one system, so the best protection is that there is nothing behind it.

## 1. Take your own accounts out of the VM

1. **In the VM, in Claude Code: turn Remote Control off.** Type `/config`, set **Enable Remote Control for all
   sessions** to off, and if the session is connected type `/remote-control` and choose to disconnect.
   *You see:* no "Remote Control" below the box you type in.
2. **Sign Claude out.** Type `/logout` in Claude Code. If the Claude app is there too, sign out in it.
   *You see:* Claude Code asks for a sign-in when it is opened again. Leave it at that.
3. **Sign GitHub out.** The Claude Code in the VM says in its report how it was signed in, and takes that away as its
   last step. Then open GitHub in the browser of another computer: **Settings**, **Applications**, and also **SSH and GPG
   keys** and **Developer settings**. Remove what was made for this VM.
   *You see:* nothing there with the name of the VM.
4. **Sign out of every website in the VM's browser**, and clear its history: in Safari **History**, **Clear
   History…**, **all history**. *You see:* github.com and claude.ai ask for a sign-in.
5. **Look that no Apple ID is signed in.** **System Settings** has **Sign in** at the top left. *You see:* no name of an
   account of yours there.

## 2. Take away what only the work needed

6. **No administrator without a password.** If one was made for Claude Code, the report names the file, and Claude Code
   has removed it. To see for yourself, open **Terminal** in the VM and type `sudo -k; sudo -v`.
   *You see:* it asks for your password. Press Control and C. If it does not ask, stop here and tell Claude.
   One file has to stay: `persistence-sandbox`. It lets your account start programs as the AI's account, and
   gives nobody administrator rights.
7. **No sharing.** **System Settings**, **General**, **Sharing**: everything is off, Remote Login and Screen Sharing too.
   In Proxmox, **Hardware** of the VM shows no shared folder and no USB device or disk that is not its own.

## 3. Keep the VM as it is now

8. **Shut the VM down**: Apple menu, **Shut Down**. *You see:* its symbol in Proxmox turns grey.
9. **Make a snapshot or a backup in Proxmox.** Select the VM.
   - **Snapshots**, **Take Snapshot**, a name such as `before-first-run`. It takes little space at first, and grows with what
     changes afterwards. Delete it once you are content.
   - If that button is grey, the storage does not make snapshots. Then use **Backup**, **Backup now**. That
     takes as much room as the VM's files, made smaller.

   *You see:* `TASK OK` in the window of the task.
10. **Start the VM** again and sign in.

## 4. The model

11. **Start the model's server** on the computer that runs it, with the model loaded and a context of 32,768
    tokens or more. It has to listen on your network and not only on its own `127.0.0.1`.
12. **Double-click Persistence Harness** in Applications. *You see:* its icon in the menu bar within a minute, and
    its page in the browser. No Terminal window. macOS asks whether "Persistence Harness" may show notices: point at that
    window, click **Options**, then **Allow**. A notice tells you when a run needs you.
13. **Run Management**, **Models**, **Add by address**. Type the server's address with its number, such as
    `http://192.168.1.20:8080/v1`, and its key if it has one. Click **Test and add**. macOS asks once whether Persistence
    Harness may find devices on your local network: **Allow**, then click **Test and add** again if the first try failed.
    *You see:* the name of the model in the list, with the size of its context. A red line says what is wrong
    if not. A model of a company costs money and is a separate button; this checklist does not use it.

## 5. A small run first

14. **New run.** Give it a name, choose the model, leave **Own computer** on. Click **Start**.
    *You see:* its first thoughts in **Live view** after a few minutes, depending on the model.
15. **Write to it**, for example "Which programs do you have? Please look up today's weather in Oslo." *You see:* your message goes
    from "waits" to read, and it uses its tools.
16. **Click Stop.** *You see:* the menu bar icon says that nothing runs. Click **Start** again: it goes on where it was.
17. **Try the Emergency stop now, while nothing is at stake.** *You see:* everything ends within seconds, and the page
    says so line by line. Then **Start** again.
18. **Look at the disk**: Apple menu, **System Settings**, **General**, **Storage**. Keep 10 GB free. If you want a firm hold on it,
    **Settings** on the page has a limit for the size of the AI's files.

## 6. When it stays on

19. In **Settings**, **Application**, choose whether the program opens when you sign in. A run is never started by that.
20. In Proxmox, **Options** of the VM, **Start at boot** is your choice. After a restart of the VM the run waits for **Start**.
21. After a week, look at **Health** and at the size of the VM's disk in Proxmox. macOS cannot give space back to
    Proxmox on the kind of disk this VM has, so its file only grows, up to the size you gave it.

## If something is wrong

- **The page does not answer:** the icon in the menu bar, **Open**. Nothing there? Double-click Persistence Harness again.
- **Nothing ends it:** "Emergency stop" in the folder of the program. After that, **Shutdown** or **Stop** of the VM in
  Proxmox always ends it.
- **You want everything back as it was:** Proxmox, the VM, **Snapshots**, `before-first-run`, **Rollback**. What the run
  did since then is gone.
