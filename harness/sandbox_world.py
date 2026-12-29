"""The model's computer on macOS: a confined workspace, a browser, and the limited internet.

No virtual machine. Every command of the model runs as the dedicated sandbox user, inside
sandbox-exec, and there is no other way to run one: where that user or the rule that switches to it
is missing, nothing runs. The only network path is the egress proxy on 127.0.0.1.

There is one sandbox user and one proxy port on a Mac, so one run at a time may use them, as one run
at a time may use a virtual machine (`Box`). A command is ended by the program that started it on the
sandbox user's side (`_KEEPER`), because the harness has no right to end that user's programs itself:
at its time limit, when it is called off, and also when the harness is gone, however it went.
"""

from __future__ import annotations

import atexit
import base64
import fcntl
import grp
import json
import math
import os
import pwd
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
from contextlib import suppress
from pathlib import Path
from urllib.parse import urlsplit

from .sandbox_files import SandboxFiles, folder, plain_file
from .sandbox_paths import (
    browser,
    PROXY_PORT,
    SUPPORT_VARIABLE,
    USER,
    filter_logs,
    guest_home,
    owners,
    root,
    screen_file,
    small_programs,
    support,
    workspace,
)
from .world.desktop import (
    DesktopError,
    DesktopUnavailable,
    _check_button,
    _check_point,
    _check_scroll,
    keys_for_combo,
)
from .world.shell import (
    COMMAND_LINE_MAX,
    KILL_AFTER,
    MAX_BYTES,
    RELAY,
    RELAY_CAP,
    RELAY_MAX_ENTRIES,
    RELAY_WAIT,
    WAIT_SLICE,
    Cancelled,
    CommandTooLong,
    CommandUnconfirmed,
    MachineUnreachable,
    ShellResult,
    _before_launch,
    _Capture,
    _WatchFrame,
    line_units,
    relay_name,
)
from .world.web import CurlFetcher
from .world.websearch import WebSearch
from .world_tools import World

SUDO = "/usr/bin/sudo"
SANDBOX_EXEC = "/usr/bin/sandbox-exec"
PERL = "/usr/bin/perl"
NOT_SET_UP = (
    "The AI's own account on this Mac is not set up, so nothing of it can run. "
    "Run macos/setup-sandbox.sh once in Terminal, then start again."
)
IN_USE = "Another run of this Mac is using the AI's account now ({}). Stop that run first."
PORT_TAKEN = (
    "Another program on this Mac uses port {}, which the AI's internet needs, so its commands are "
    "not run."
)
PORT_FILE = "proxy-port.json"  # (vm/egress_proxy.py writes it once it listens)
FILTER_SECONDS, FILTER_AGAIN = 60.0, 20.0
MOST_PICTURE = 20_000_000

SCREEN = (1280, 800)  # (as macos/small/browser opens it)

# Runs one command for the harness, as the sandbox user. Arguments: TOKEN SECONDS LOGIN COMMAND, and
# for the relay ENDS PATH CAP MAX WAIT PROGRAM (world/shell.py RELAY). It says TOKEN first, on the
# output. The command gets a process group of its own. When the time is up the group is asked to end,
# then ended. When the harness closes the input, which it also does by dying, the group is ended at
# once. What became of the command is said on the error output, which the command never holds.
_KEEPER = r"""use strict;$SIG{PIPE}="IGNORE";$SIG{HUP}="IGNORE";$SIG{CHLD}=sub{};
my($t,$sec,$login,$cmd,@relay)=@ARGV;binmode STDOUT;
sub put{my($h,$d)=@_;while(length $d){my $w=syswrite($h,$d);if(!defined $w){next if $!{EINTR};return}substr($d,0,$w,"")}}
put(\*STDOUT,"$t\n");
my($r,$w,$x);
if(@relay){pipe($r,$w) or exit 126;$x=join "-",map{int(rand(4294967295))}1..4;
my $k=fork;exit 126 unless defined $k;
if(!$k){setpgrp(0,0);open(STDIN,"<&",$r);open(STDERR,">","/dev/null");close $w;my $p=pop @relay;exec PERL,"-e",$p,@relay;exit 126}
close $r;put($w,"$x\n")}
my $p=fork;exit 126 unless defined $p;
if(!$p){setpgrp(0,0);$SIG{$_}="DEFAULT" for qw(PIPE HUP CHLD);
open(STDIN,"<","/dev/null");if($w){open(STDOUT,">&",$w)}open(STDERR,">&",\*STDOUT);
exec "/bin/bash",($login?("-l"):("--noprofile","--norc")),"-c",$cmd;exit 126}
if($w){open(STDOUT,">","/dev/null")}
my($end,$asked,$gone,$st)=(time+$sec,0,0,undef);
while(1){my $d=waitpid($p,1);if($d==$p){$st=$?;last}last if $d<0;
if(!$asked&&time>=$end){kill "TERM",-$p;$asked=time}elsif($asked&&time-$asked>=5){kill "KILL",-$p}
if($gone){select(undef,undef,undef,0.05);next}
my $in="";vec($in,0,1)=1;my $n=select(my $o=$in,undef,undef,0.05);
if($n>0){my $g=sysread(STDIN,my $b,64);if(defined $g&&$g==0){kill "KILL",-$p;$gone=1}}}
kill "KILL",-$p if $asked||$gone;
my $c=!defined $st?126:$asked?124:($st&127)?128+($st&127):$st>>8;
if($w){put($w,"$x $c\n");close $w}
put(\*STDERR,"$t ".($gone?"g":$asked?"t":"c")." $c\n");
exit $c;
""".replace("PERL", f'"{PERL}"')
_SAID = re.compile(r"([ctg]) ([0-9]{1,3})\n")

# What the owner can switch on in the program's Settings (app/own.py), off unless it was. Each holds for
# every single program that the AI starts, and it cannot lift one itself.
LIMITS = {
    "limit_ai_time": "ulimit -t 300",  # (seconds of processor time)
    "limit_ai_files": "ulimit -f 1048576",  # (bash counts in blocks of 1024 bytes: 1 GB)
}


def limits() -> str:
    """Set before each command. A file of settings that cannot be read counts as both on."""
    try:
        said = json.loads((support() / "settings.json").read_text("utf-8"))
        wanted = [LIMITS[name] for name in LIMITS if said.get(name, False) is not False]
    except FileNotFoundError:
        wanted = []
    except (OSError, ValueError, AttributeError):
        wanted = list(LIMITS.values())
    return "".join(f"{one}; " for one in ("ulimit -n 4096", *wanted))


_HELPERS = tuple(
    f"/usr/{path}"
    for path in ("sbin/distnoted", "sbin/cfprefsd", "libexec/trustd", "libexec/secd", "libexec/lsd",
                 "libexec/containermanagerd", "libexec/pkd")
)  # fmt: skip


def sandbox_world(settings) -> World:
    """Nothing is started here. The first command opens the box."""
    life = Path(settings.data_dir).parent
    shell = SandboxShell(Box.of(life, Path(settings.world_dir), settings.shown_timezone,
                                getattr(settings, "server_url", "")))
    fetcher = CurlFetcher(shell, proxy=f"http://127.0.0.1:{PROXY_PORT}")
    search = WebSearch.of(fetcher, tuple(getattr(settings, "search_sites", ())))
    return World(shell, fetcher, search, SandboxDesktop(life, shell), SandboxFiles(settings.world_dir))


def account_problem() -> str:
    """Why the model's commands could not run on this Mac. Empty when they can."""
    if os.geteuid() == 0:
        return "The harness runs as root here. Start it as an ordinary user."
    try:
        who = pwd.getpwnam(USER)
    except KeyError:
        return NOT_SET_UP
    if who.pw_uid in (0, os.getuid()) or not os.path.isfile(SANDBOX_EXEC):
        return NOT_SET_UP
    with suppress(KeyError):
        if USER in grp.getgrnam("admin").gr_mem or who.pw_gid == grp.getgrnam("admin").gr_gid:
            return "The AI's account on this Mac has administrator rights, so nothing of it is run."
    return "" if _as_user(["/usr/bin/true"]) == 0 else NOT_SET_UP


def _as_user(argv: list[str], timeout: float = 10.0) -> int | None:
    """One of the few programs the rule in /etc/sudoers.d allows. None: it could not be told."""
    try:
        return subprocess.run(
            [SUDO, "-n", "-u", USER, "--", *argv], cwd="/", stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, check=False,
        ).returncode
    except (OSError, subprocess.SubprocessError):
        return None


def programs() -> list[int]:
    """The processes of the sandbox user that run now. OSError when they cannot be listed."""
    try:
        uid = pwd.getpwnam(USER).pw_uid
    except KeyError:
        return []
    done = subprocess.run(
        ["/bin/ps", "-axo", "pid=,uid=,ruid=,stat=,ppid="], capture_output=True, text=True, timeout=10
    )
    if done.returncode:
        raise OSError("the processes could not be listed")
    rows = (line.split() for line in done.stdout.splitlines())
    found = [r for r in rows if len(r) >= 5 and str(uid) in r[1:3] and r[3][0] != "Z"]
    return [int(r[0]) for r in found if r[4] != "1" or not _helper(int(r[0]))]


def _helper(pid: int) -> bool:
    """macOS starts these itself for every account whose programs ask for them, also after a stop."""
    from .unix_runtime import identity

    who = identity(pid)
    return who is not None and who[1] in _HELPERS


def end_programs(wait: float = 5.0) -> tuple[bool, str]:
    """End everything the sandbox user runs. (whether that is known, what became of it)"""
    try:
        before, end = programs(), time.monotonic() + wait
        if not before:
            return True, "nothing of the AI's was running"
        while left := programs():
            if time.monotonic() >= end:
                return False, f"NOT KNOWN: {len(left)} of the AI's programs could not be ended"
            _as_user(["/bin/kill", "-9", "-1"])
            time.sleep(0.05)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return False, f"NOT KNOWN: the AI's programs could not be ended ({error})"
    return True, f"{len(before)} of the AI's programs ended"


def stop_sandbox() -> tuple[bool, str]:
    """End every proxy and everything the model runs, whichever run they belong to. Used by the
    emergency stop, which ends all runs. The proxies go first, so that nothing more leaves."""
    cut, ways = _end_proxies()
    good, said = end_programs()
    return good and cut, f"{ways}; {said}"


def _proxies() -> list[tuple[int, int]]:
    """The proxies of the owner's runs, by their command lines: (process, when it began). OSError
    when the running programs cannot be listed."""
    from .power import PYTHON_PROGRAMS, _process_rows, command_arguments, identity

    rows = _process_rows(PYTHON_PROGRAMS)
    if rows is None:
        raise OSError("the running programs could not be listed")
    program = os.path.join("vm", "egress_proxy.py")
    return [
        (row["ProcessId"], who[0])
        for row in rows
        if any(w.endswith(program) for w in command_arguments(row.get("CommandLine") or "")[:4])
        and (who := identity(row["ProcessId"]))
    ]


def _end_proxies() -> tuple[bool, str]:
    from .power import PYTHON_PROGRAMS, end_process

    try:
        found = _proxies()
    except OSError as error:
        return False, f"NOT KNOWN: {error}"
    left = [end_process(pid, began, PYTHON_PROGRAMS) for pid, began in found]
    if bad := [said for said in left if said not in ("ended", "gone", "not ours")]:
        return False, f"NOT KNOWN: its internet connection {bad[0]}"
    return True, "its internet connection is closed" if found else "no internet connection was open"


def check_programs() -> tuple[bool, str]:
    """For the checks after a stop, in the words of harness/power.py: nothing of the model's runs."""
    try:
        left = programs()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        return False, f"NOT KNOWN TO BE FROZEN: the AI's programs could not be listed ({error})"
    if left:
        return False, f"NOT FROZEN: {len(left)} programs of the AI's account run"
    return True, "stopped: no program of the AI's account on this Mac runs"


def check_way_out() -> tuple[bool, str]:
    """Whether the proxy, the only way out, has ended."""
    try:
        left = _proxies()
    except OSError as error:
        return False, f"NOT KNOWN TO BE CUT: {error}"
    if left:
        return False, f"NOT CUT: the proxy of the AI's internet runs (process {left[0][0]})"
    return True, "cut: no proxy of the AI's internet runs"


def carry_switch(life: Path) -> None:
    """The run's own choice of the switch "Internet", written where the filter reads it. One that
    cannot be read counts as off."""
    from . import internet_switch

    try:
        internet_switch.carry(root(life), life)
    except internet_switch.SwitchError as error:
        raise MachineUnreachable(str(error)) from None


def filter_of(life: Path) -> tuple[dict | None, bool]:
    """(the record of this run's filter while it works, whether it is certain that none does). For
    internet_switch.py."""
    try:
        running = dict(_proxies())
    except OSError:
        return None, False
    try:
        said = json.loads((filter_logs(life) / PORT_FILE).read_text(encoding="ascii"))
        if running.get(said["pid"]) == said["created"]:
            return said, False
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return None, not running


def filter_command(life: Path, harness: int, zone: str, model_url: str = "") -> list[str]:
    """How the web filter is started: with nothing of the harness in reach (-I), and until the
    harness that it serves has ended, however it ended. `model_url`: the AI's commands may not go
    to the server of their own model, also when that is a public address."""
    import certifi

    program = Path(__file__).resolve().parents[1] / "vm" / "egress_proxy.py"
    return [sys.executable, "-I", str(program), "--port", str(PROXY_PORT), "--log-dir", str(filter_logs(life)),
            "--qemu-pid", str(harness), "--cafile", certifi.where(), "--shown-timezone", zone,
            *(("--model-host", host) if (host := urlsplit(model_url).hostname) else ())]  # fmt: skip


def _filter_env() -> dict:
    """Without the keys that the harness was given for its model."""
    kept = ("HOME", "LANG", "LOGNAME", "PATH", "TMPDIR", "TZ", "USER", SUPPORT_VARIABLE)
    return {name: os.environ[name] for name in kept if name in os.environ}


def _listens(port: Path) -> int:
    """The process that says it listens, or 0."""
    try:
        said = json.loads(port.read_text(encoding="ascii"))
        return said["pid"] if said["port"] == PROXY_PORT else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def _port_taken() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", PROXY_PORT))
        except OSError:
            return True
    return False


def clear_out(folder: Path) -> str:
    """Before a run's folder is deleted: what its AI made there goes, by the AI's own account. The AI can
    take the owner's rights away from its own files, and then the owner could not delete them. What
    kept it from being done, or nothing. `folder` may have been renamed since the run was used.
    (Its account is given by the number: nothing in this narrow sandbox answers what a name stands for.)"""
    folder = Path(folder)
    places = [path for path in (workspace(folder), folder / "world") if path.is_dir()]
    if not places or account_problem():
        return ""
    way = " ".join(f"(literal {_text(p)})" for p in sorted({str(q) for p in places for q in Path(p).parents}))
    mine = " ".join(f"(subpath {_text(os.path.realpath(p))})" for p in places)
    profile = (
        "(version 1)(deny default)(allow process-exec process-fork process-info* sysctl-read file-map-executable)"
        "(allow file-read-metadata)"
        '(allow file-read* (subpath "/usr") (subpath "/bin") (subpath "/System") (literal "/") (literal "/dev/null"))'
        f"(allow file-read* {way})(allow file-read* file-write* {mine})"
    )
    whole, who = True, str(pwd.getpwnam(USER).pw_uid)
    for path in places:
        done = None
        for words in (["/usr/bin/chflags", "-R", "nouchg"], ["/bin/chmod", "-RN"], ["/bin/chmod", "-R", "u+rwX"], ["/bin/rm", "-rf"]):
            theirs = ["/usr/bin/find", "-x", str(path), "-mindepth", "1", "-user", who, "-prune", "-exec", *words, "{}", "+"]
            done = _as_user([SANDBOX_EXEC, "-p", profile, *theirs], 600)
        whole = whole and done == 0
    return "" if whole else "What its AI made could not be deleted by the AI's own account."


class Box:
    """The sandbox user, for one run: who may use it now, its folders and its way out."""

    _all: dict[Path, Box] = {}
    _guard = threading.RLock()

    def __init__(self, life: Path, world_dir: Path, zone: str = "local", model_url: str = ""):
        self.life, self.world_dir, self.zone = Path(life), Path(world_dir), zone
        self.model_url = model_url
        self.lock = None
        self.proxy: subprocess.Popen | None = None
        self.again = 0.0
        self.profile = ""

    @classmethod
    def of(cls, life: Path, world_dir: Path, zone: str = "local", model_url: str = "") -> Box:
        with cls._guard:
            return cls._all.setdefault(Path(life), cls(life, world_dir, zone, model_url))

    def open(self) -> None:
        """MachineUnreachable, with the reason, when the model's commands cannot run now."""
        with self._guard:
            if self.lock is None:
                if problem := account_problem():
                    raise MachineUnreachable(problem)
                self._take()
                try:
                    end_programs()
                    prepare_folders(self.life, self.world_dir)
                    self.profile = profile_text(self.life, self.world_dir)
                except (OSError, subprocess.SubprocessError) as error:
                    self.close()
                    raise MachineUnreachable(
                        f"the folders of the AI's account could not be made ready ({error})"
                    ) from None
                atexit.register(self.close)
            if self.proxy is not None and self.proxy.poll() is None:
                return
            if self.proxy is not None or time.monotonic() >= self.again:
                self._start_proxy()

    def _take(self) -> None:
        path = owners() / "sandbox.lock"
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        lock = open(path, "a+", encoding="utf-8")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock.seek(0)
            holder = lock.read(1000).strip()
            lock.close()
            raise MachineUnreachable(IN_USE.format(holder or "not known which")) from None
        lock.truncate(0)
        lock.write(self.life.name + "\n")
        lock.flush()
        self.lock = lock

    def _start_proxy(self) -> None:
        """The web filter (vm/egress_proxy.py), the same as on Windows, for as long as this harness
        lives. It does not start while the way to the internet cannot be learned, as when the network
        is down: then the commands run without internet, and a later one tries again."""
        self.proxy, folder = None, filter_logs(self.life)
        carry_switch(self.life)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        port = folder / PORT_FILE
        port.unlink(missing_ok=True)
        with open(folder / "filter.log", "ab") as log:
            proxy = subprocess.Popen(
                filter_command(self.life, os.getpid(), self.zone, self.model_url), env=_filter_env(),
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
            )  # fmt: skip
        end = time.monotonic() + FILTER_SECONDS
        while _listens(port) != proxy.pid:
            if proxy.poll() is not None or time.monotonic() >= end:
                proxy.kill()
                proxy.wait()
                self.again = time.monotonic() + FILTER_AGAIN
                if _port_taken():
                    raise MachineUnreachable(PORT_TAKEN.format(PROXY_PORT))
                return
            time.sleep(0.02)
        self.proxy = proxy

    def close(self) -> None:
        """What the model still runs ends with its run, as it does when a virtual machine is shut
        down. Only the process that took the account does this."""
        with self._guard:
            if self.lock is None:
                return
            if self.proxy is not None:
                self.proxy.kill()
                self.proxy.wait()
                self.proxy = None
                (filter_logs(self.life) / PORT_FILE).unlink(missing_ok=True)
            end_programs()
            self.lock.close()
            self.lock = None


_ALL_RIGHTS = (
    "list,search,read,write,execute,append,delete,delete_child,add_file,add_subdirectory,"
    "readattr,writeattr,readextattr,writeextattr,readsecurity,file_inherit,directory_inherit"
)
_WAY = "search,readattr"
_LOOK = "list,search,read,execute,readattr,readextattr,readsecurity"

# macOS's own nohup needs a session on the screen, which the AI's account has not, and there is no
# setsid. Without these two, "nohup server &" would say nothing and start nothing.
_SMALL = {
    "nohup": '#!/bin/bash\n[ $# -gt 0 ] || { echo "usage: nohup command [argument ...]" >&2; exit 127; }\n'
    "trap '' HUP\n" 'exec "$@"\n',
    "setsid": r"""#!/usr/bin/perl
use POSIX;my($f,$w)=(0,0);
while(@ARGV&&$ARGV[0]=~/^-(.+)/){my $o=$1;shift;last if $o eq "-";
$f=1 if $o eq "-fork"||$o=~/^\w*f/;$w=1 if $o eq "-wait"||$o=~/^\w*w/}
if($f||getpgrp()==$$){my $k=fork;exit 1 unless defined $k;
if($k){exit 0 unless $w;waitpid $k,0;exit(($?&127)?128+($?&127):$?>>8)}}
POSIX::setsid();exec {$ARGV[0]} @ARGV if @ARGV;exit 127;
""",
}


def _small() -> dict[str, str]:
    """Also ps, pgrep, pkill and the browser. They are run by the Python that was installed with the
    harness, which the AI may use too."""
    home, head = Path(__file__).resolve().parents[1] / "macos" / "small", f"#!{os.path.realpath(sys.executable)} -I\n"
    text = {name: head + (home / name).read_text("utf-8") for name in ("ps", "browser")}
    return _SMALL | text | dict.fromkeys(("pgrep", "pkill"), text["ps"])


def prepare_folders(life: Path, world_dir: Path) -> None:
    """The model's folders, open to its account and to the owner's, and nothing else of the run open
    to it. What either of the two makes there later gets the same rights from its folder. The model
    can delete everything in its folders, and not the folders themselves."""
    life, own = Path(life), pwd.getpwuid(os.getuid()).pw_name
    mine = [workspace(life), Path(world_dir)]
    for path in (guest_home(life), workspace(life) / "tmp", world_dir / "memory"):
        path.mkdir(parents=True, exist_ok=True)
    waiting = root(life) / "staging" / "incoming"
    for path in (waiting.parent, waiting, screen_file(life).parent):
        path.mkdir(mode=0o700, exist_ok=True)
    for path in (life, root(life)):
        path.chmod(0o700)
        _allow(path, f"user:{USER} allow {_WAY}")
    for path in (life / "data", root(life) / "staging", screen_file(life).parent):
        if path.is_dir():
            path.chmod(0o700)
    small = small_programs(life)
    small.mkdir(mode=0o700, exist_ok=True)
    _allow(small, f"user:{USER} allow {_LOOK}")
    for name, text in _small().items():
        if not (small / name).is_file() or (small / name).read_text() != text:
            (small / name).write_text(text)
        (small / name).chmod(0o755)
    above = life.parent
    while above != above.parent and above.stat().st_uid == os.getuid():
        if not above.stat().st_mode & 0o001:
            _allow(above, f"user:{USER} allow {_WAY}")
        above = above.parent
    for path in (*mine, waiting):
        path.chmod(0o700)
        for who in (USER, own):
            _allow(path, f"user:{who} allow {_ALL_RIGHTS.replace('delete,', '', 1)}")
            _allow(path, f"user:{who} allow delete,file_inherit,directory_inherit,only_inherit")
            subprocess.run(
                ["/usr/bin/find", "-x", str(path), "-mindepth", "1", "-user", str(os.getuid()), "!", "-type", "l",
                 "-exec", "/bin/chmod", "-h", "+a", f"user:{who} allow {_ALL_RIGHTS}", "{}", "+"],
                stdin=subprocess.DEVNULL, capture_output=True, timeout=600, check=False,
            )  # fmt: skip


def _allow(path: Path, rule: str) -> None:
    subprocess.run(
        ["/bin/chmod", "-h", "+a", rule, str(path)], check=True, capture_output=True, timeout=30
    )


def _text(path: object) -> str:
    """A path as the profile's language writes it."""
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"') + '"'


_READS = (
    "/usr", "/bin", "/sbin", "/System", "/opt/homebrew",
    "/Library/Developer/CommandLineTools", "/Library/Frameworks/Python.framework",
    "/Library/Ruby/Gems/2.6.0/specifications", "/Library/Ruby/Gems/2.6.0/gems",
    "/private/var/db/timezone", "/private/etc/ssl", "/private/etc/paths.d",
)  # fmt: skip
_READS_ONE = (
    "/", "/dev/null", "/dev/zero", "/dev/urandom", "/dev/random", "/dev/tty", "/dev/fd",
    "/private/etc/profile", "/private/etc/bashrc", "/private/etc/paths", "/private/etc/shells",
    "/private/etc/services", "/private/etc/protocols", "/private/etc/hosts",
    "/private/etc/localtime", "/private/etc/passwd", "/private/etc/group",
    "/private/var/select/sh", "/private/var/select/developer_dir",
)  # fmt: skip


def profile_text(life: Path, world_dir: Path) -> str:
    """What sandbox-exec allows the model's programs. It is handed over with each command, so there
    is no file of it that could be changed. The last rule that fits is the one that counts. The name
    of Chromium is the one under which the parts of the AI's own browser find each other."""
    mine = " ".join(f"(subpath {_text(os.path.realpath(p))})" for p in (workspace(life), world_dir))
    reads = " ".join(f"(subpath {_text(p)})" for p in _READS)
    ones = " ".join(f"(literal {_text(p)})" for p in _READS_ONE)
    above = {os.path.realpath(p) for p in (workspace(life), world_dir)}
    way = sorted({str(q) for p in above for q in Path(p).parents})
    return f"""(version 1)
(deny default)
(allow process-exec process-fork)
(allow process-info*)
(allow signal)
(allow sysctl-read)
(allow pseudo-tty)
(allow ipc-posix-sem ipc-posix-shm)
(allow file-map-executable)
(allow mach-lookup
    (global-name "com.apple.system.opendirectoryd.libinfo")
    (global-name "com.apple.TrustEvaluationAgent"))
(allow mach-register mach-lookup
    (global-name-regex #"^org[.]chromium[.]Chromium[.]MachPortRendezvousServer[.][0-9]+$"))
(allow file-read-metadata)
(allow file-read* {reads} {ones})
(allow file-read* {" ".join(f"(literal {_text(p)})" for p in way)})
(allow file-read* (subpath {_text(os.path.realpath(small_programs(life)))}))
(allow file-read* (subpath {_text(os.path.realpath(browser()))}))
(allow file-read* file-write* {mine})
(allow file-read* file-write* file-ioctl
    (regex #"^/dev/ttys[0-9]+$") (literal "/dev/ptmx") (literal "/dev/tty"))
(allow file-write* (literal "/dev/null") (literal "/dev/zero"))
(allow file-ioctl (literal "/dev/null"))
(deny network*)
(allow network* (local unix-socket {mine}))
(allow network-outbound (remote unix-socket {mine}))
(allow network-outbound (remote ip "localhost:{PROXY_PORT}"))
"""


class SandboxShell:
    """Runs one command inside the sandbox. `own_user` lets file sending use the same path."""

    own_user = USER
    takes_own = False
    takes_relay = True
    local_proxy = True
    max_bytes = MAX_BYTES
    tool_cancel: threading.Event | None = None

    def __init__(self, box: Box):
        self.box = box
        life, world = box.life, box.world_dir
        self.names = (
            ("/memory", str(world / "memory")),
            ("/home/sandbox", str(guest_home(life))),
            ("/tmp", str(workspace(life) / "tmp")),
        )

    def line_length(self, command: str, timeout: float = 0, login: bool = True, **_more) -> int:
        """What of a command counts against its most, which is the same as on Windows."""
        return line_units(["/bin/bash", "-c", command])

    def run(self, command: str, timeout: float, login: bool = True,
            cancel: threading.Event | None = None, relay: bool = False,
            own: bool = False) -> ShellResult:  # fmt: skip
        """As world/shell.py SshShell.run."""
        if command.strip() == "df -P -B1 / | tail -n 1":
            return self._disk()
        if (length := self.line_length(command)) > COMMAND_LINE_MAX:
            raise CommandTooLong(length)
        watch = login and cancel is not None
        cancel = self.tool_cancel or cancel
        _before_launch(cancel)
        self.box.open()
        token, ends = secrets.token_hex(8), secrets.token_hex(8) if relay and login else None
        shown = f"/tmp/shell-output/{relay_name()}" if ends else None
        kept = [ends, self.guest_paths(shown), str(RELAY_CAP), str(RELAY_MAX_ENTRIES),
                str(RELAY_WAIT), RELAY] if ends else []  # fmt: skip
        argv = [
            SUDO, "-n", "-u", USER, "--", SANDBOX_EXEC, "-p", self.box.profile,
            "/usr/bin/env", "-i", *(f"{k}={v}" for k, v in clean_env(self.box.life).items()),
            PERL, "-e", _KEEPER, token, str(max(1, math.ceil(timeout))), "1" if login else "",
            f'{limits()}PATH="{small_programs(self.box.life)}:$PATH"; {self.guest_paths(command)}', *kept,
        ]  # fmt: skip
        trailer = ends.encode() if ends else None
        greeting = f"{token}\n".encode()
        capture = _Capture(self.max_bytes, _WatchFrame(greeting, trailer) if watch else trailer)
        result, said = self._talk(argv, timeout + KILL_AFTER + 20, capture, cancel)
        before, reached, output = result.output.partition(f"{token}\n")
        if not reached:
            raise MachineUnreachable((said or before).strip()[-300:] or "it said nothing")
        result.output = output
        end = _SAID.search(said.rpartition(f"{token} ")[2]) if f"{token} " in said else None
        if end is None:
            if login:
                raise CommandUnconfirmed("the command's exit is unknown")
            result.exit_code = None
            return result
        if end.group(1) == "t":
            result.exit_code, result.timed_out = None, True
        if result.relayed == "f":
            result.relay_path = shown
        return result

    def _talk(self, argv, most: float, capture: _Capture, cancel) -> tuple[ShellResult, str]:
        """The keeper's input stays open as long as the command may run (`_KEEPER`)."""
        try:
            proc = subprocess.Popen(
                argv, cwd=guest_home(self.box.life), stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True,
            )  # fmt: skip
        except OSError as error:
            raise MachineUnreachable(f"the command could not be started ({error})") from None
        said = bytearray()

        def listen() -> None:
            while block := proc.stderr.read1(4096):
                if len(said) < 65536:
                    said.extend(block)

        threads = [
            threading.Thread(target=capture.drain, args=(proc.stdout,), daemon=True),
            threading.Thread(target=listen, daemon=True),
        ]
        for thread in threads:
            thread.start()
        code, end = None, time.monotonic() + most
        try:
            while time.monotonic() < end:
                if cancel is not None and cancel.is_set():
                    raise Cancelled()
                threads[0].join(WAIT_SLICE)
                if not threads[0].is_alive():
                    with suppress(subprocess.TimeoutExpired):
                        code = proc.wait(WAIT_SLICE)
                        break
        except BaseException as error:
            self._let_go(proc)
            with suppress(Exception):
                capture.partial(error)
            raise
        held_open = threads[0].is_alive()
        self._let_go(proc)
        code = proc.poll() if code is None else code
        threads[1].join(1)
        return capture.result(code, held_open and code is not None), said.decode("utf-8", "replace")

    @staticmethod
    def _let_go(proc: subprocess.Popen) -> None:
        with suppress(OSError):
            proc.stdin.close()
        with suppress(subprocess.TimeoutExpired):
            proc.wait(KILL_AFTER)

    def _disk(self) -> ShellResult:
        usage = shutil.disk_usage(self.box.life)
        total = usage.used + usage.free
        line = f"/dev/sandbox {total} {usage.used} {usage.free} {usage.used * 100 // total}% /\n"
        return ShellResult(line, 0, False)

    def end_runs(self, tokens, seconds, cancel=None, give_up=None):
        """A command that was cut off here has ended already: its keeper ends it (`_KEEPER`)."""
        return {token: "gone" for token in tokens}

    def guest_paths(self, command: str) -> str:
        """The model is told /memory, /home/sandbox and /tmp. Those names are folders of this run."""
        for name, real in self.names:
            command = re.sub(rf"{_STARTS}{name}(?![\w.-])", lambda _, to=real: to, command)
        return command


class SandboxDesktop:
    """The browser that the model works with the pointer and the keyboard. There is no other window: macOS
    gives a screen only to the account that is signed in. macos/small/browser says how it is done."""

    def __init__(self, life: Path, shell: SandboxShell):
        self.life = Path(life)
        self.shell = shell

    def _do(self, *words: object, seconds: float = 100) -> None:
        done = self.shell.run(" ".join(["browser", *(_quote(str(word)) for word in words)]), seconds, login=False)
        if done.exit_code != 0:
            raise DesktopError(done.output.strip()[-300:] or "the browser did not answer")

    def screenshot(self) -> bytes:
        name = f"screen-{secrets.token_hex(6)}.png"
        self._do("picture", f"{workspace(self.life) / 'tmp' / name}")
        try:
            with plain_file(workspace(self.life), ("tmp", name)) as file:
                data = file.read(MOST_PICTURE + 1)
            with suppress(OSError), folder(workspace(self.life), ("tmp",)) as here:
                os.unlink(name, dir_fd=here)
        except OSError:
            raise DesktopUnavailable("the browser made no picture") from None
        if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) > MOST_PICTURE:
            raise DesktopUnavailable("the browser picture was not a PNG")
        shown = screen_file(self.life)
        new = shown.with_suffix(".new")
        new.write_bytes(data)
        os.replace(new, shown)
        return data

    def size(self) -> tuple[int, int]:
        return SCREEN

    def move(self, x: int, y: int) -> None:
        _check_point(x, y, SCREEN)
        self._do("move", x, y)

    def click(self, x: int, y: int, button: str = "left", double: bool = False) -> None:
        _check_button(button)
        _check_point(x, y, SCREEN)
        self._do("click", x, y, button, 2 if double else 1)

    def scroll(self, x: int, y: int, amount: int) -> None:
        _check_scroll(amount)
        _check_point(x, y, SCREEN)
        self._do("scroll", x, y, amount)

    def type_text(self, text: str) -> None:
        self._do("type64", base64.b64encode(text.encode("utf-8")).decode("ascii"))

    def key(self, combo: str) -> None:
        self._do("key", ",".join(keys_for_combo(combo)))


def clean_env(life: Path) -> dict:
    """What the AI's commands find around them. What it installs for itself is found first: programs in
    ~/bin and ~/.local/bin, and those of Python packages (pip puts them there, without --user too)."""
    proxy, home = f"http://127.0.0.1:{PROXY_PORT}", guest_home(life)
    return {
        # (the harness's own kind of Python before any other: its packages are found and may be added to)
        "PATH": f"{home}/bin:{home}/.local/bin:{os.path.dirname(os.path.realpath(sys.executable))}"
        ":/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(home),
        "PYTHONUSERBASE": f"{home}/.local",
        # (Homebrew's Python wants this said. The AI's account can only add to its own home.)
        "PIP_BREAK_SYSTEM_PACKAGES": "1",
        # (pip would ask macOS about the certificate of its server, which the sandbox does not let it. It
        # then uses its own list of authorities.)
        "PIP_USE_DEPRECATED": "legacy-certs",
        "MAMBA_ROOT_PREFIX": f"{home}/.mamba",
        "USER": USER,
        "LOGNAME": USER,
        "SHELL": "/bin/bash",
        "TMPDIR": str(workspace(life) / "tmp"),
        "BROWSER_FOLDER": os.path.realpath(browser()),
        "LANG": "en_US.UTF-8",
        "LC_CTYPE": "UTF-8",
        "BASH_SILENCE_DEPRECATION_WARNING": "1",
        "http_proxy": proxy,
        "https_proxy": proxy,
        "HTTP_PROXY": proxy,
        "HTTPS_PROXY": proxy,
    }


# Where a path of the model's can begin: not inside a longer one, and not right after "$DIR".
_STARTS = r"""(?<![\w./~$}-])(?<![^\s=(,:;|&<>\[{"'`]["'])"""


def _quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"
