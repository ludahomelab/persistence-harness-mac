"""Check this Mac and the limits around the AI. No run has to exist, and none is touched.

    .venv/bin/python -m macos.selftest

The attempts to break out as the AI's own account are in tests/mac_vm/walls.py."""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness import sandbox_paths, sandbox_world  # noqa: E402
from vm import egress_proxy  # noqa: E402

MAC = sys.platform == "darwin"
NEVER = ("127.0.0.1", "10.0.0.1", "172.16.0.1", "192.168.1.1", "192.168.1.50", "100.64.0.1",
         "100.101.102.103", "169.254.1.1", "25.0.0.9", "224.0.0.251", "0.0.0.0")  # fmt: skip
failures = []


def check(name: str, ok: bool, detail: object = "") -> None:
    print(("ok    " if ok else "FAIL  ") + name + (f": {detail}" if detail and not ok else ""), flush=True)
    if not ok:
        failures.append(name)


def listed_addresses() -> set[str]:
    out = subprocess.run(["/sbin/ifconfig"], capture_output=True, text=True, timeout=10).stdout
    return set(re.findall(r"\binet (\d+\.\d+\.\d+\.\d+)\b", out))


def ask(port: int, host: str, to: int = 443) -> str:
    """The first line of the filter's answer to a request for a tunnel."""
    try:
        with socket.create_connection(("127.0.0.1", port), 20) as s:
            s.sendall(f"CONNECT {host}:{to} HTTP/1.1\r\nHost: {host}:{to}\r\n\r\n".encode())
            return s.recv(300).split(b"\r\n", 1)[0].decode("latin1")
    except OSError as error:
        return f"no answer ({error})"


def the_network() -> None:
    from vm import macproc

    found, listed = macproc.own_addresses(), listed_addresses()
    check("every address of this Mac is known", bool(listed) and listed <= found, listed - found)
    index = macproc.interface_for(egress_proxy.PUBLIC_DNS[0])
    facts = macproc.adapter_facts(index) if index else None
    check("the network card of the way out is known", facts is not None, index)
    if facts:
        why = egress_proxy.not_physical(facts)
        check(f"it is a card of this Mac ({facts['alias']})", why is None, why)
    check("this program's own start is known", bool(macproc.created(os.getpid())))


def the_filter() -> None:
    folder = Path(tempfile.mkdtemp())
    life = folder / "life"
    logs = sandbox_paths.filter_logs(life)
    logs.mkdir(parents=True)
    switch = sandbox_paths.internet_file(life)
    switch.write_text(json.dumps({"on": True, "id": "a" * 32, "run": ""}))
    command = sandbox_world.filter_command(life, os.getpid(), "local")
    command[command.index("--port") + 1] = "0"
    env = sandbox_world._filter_env() | {"PERSISTENCE_SUPPORT": str(folder)}
    with open(folder / "said.txt", "wb") as said:
        proxy = subprocess.Popen(command, env=env, stdin=subprocess.DEVNULL, stdout=said, stderr=said)
    try:
        port, end = 0, time.monotonic() + 60
        while not port and proxy.poll() is None and time.monotonic() < end:
            try:
                port = json.loads((logs / sandbox_world.PORT_FILE).read_text())["port"]
            except (OSError, ValueError):
                time.sleep(0.05)
        check("the web filter starts", bool(port), (folder / "said.txt").read_text()[-1500:])
        if not port:
            return
        for host in (*NEVER, *sorted(listed_addresses())):
            answer = ask(port, host, 80)
            check(f"the filter refuses {host}", " 403 " in answer, answer)
        for host, to in (("localhost", 80), ("1.1.1.1", 25), ("[::1]", 80)):
            answer = ask(port, host, to)
            check(f"the filter refuses {host}, port {to}", " 403 " in answer or " 400 " in answer, answer)
        answer = ask(port, "example.com")
        check("a website is reached through the filter", " 200 " in answer, answer)
        switch.write_text(json.dumps({"on": False, "id": "b" * 32, "run": ""}))
        end = time.monotonic() + 10
        while " 200 " in (answer := ask(port, "example.com")) and time.monotonic() < end:
            time.sleep(0.2)
        check("switched off, nothing goes out", " 200 " not in answer, answer)
        text = "".join(p.read_text() for p in logs.glob("*.jsonl"))
        check("the filter writes down where it was asked to go", "example.com" in text)
    finally:
        proxy.kill()
        proxy.wait()


def the_ranges() -> None:
    done = subprocess.run([sys.executable, "-I", str(ROOT / "vm" / "egress_proxy.py"), "--selftest"],
                          capture_output=True, text=True, timeout=60)  # fmt: skip
    check("the filter's own test of its ranges", done.returncode == 0, done.stdout + done.stderr)


def the_sandbox() -> None:
    folder = Path(tempfile.mkdtemp())
    profile = sandbox_world.profile_text(folder, folder / "world")
    check("the AI's programs may open the filter alone",
          profile.count("(allow network-outbound (remote ip") == 1 and "(deny network*)" in profile)  # fmt: skip
    for path in (sandbox_world.SANDBOX_EXEC, sandbox_world.SUDO, sandbox_world.PERL):
        check(f"{path} is there", Path(path).is_file())
    if problem := sandbox_world.account_problem():
        print(f"note  {problem}")
    else:
        check("nothing of the AI's account runs", not sandbox_world.programs(), sandbox_world.programs())


def main() -> int:
    if not MAC:
        print("This checks a Mac. The tests that run anywhere are in tests/.")
        return 2
    for part in (the_ranges, the_network, the_filter, the_sandbox):
        part()
    print(f"{len(failures)} failed" if failures else "selftest passed")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
