import os, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(ROOT)]
H = Path("/Users/Shared/ph-test/run"); H.mkdir(parents=True, exist_ok=True); os.chmod(H.parent, 0o711); os.chmod(H, 0o711)
os.environ["PERSISTENCE_SUPPORT"] = str(H)
def sh(c, n=60):
    try: return subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=n).stdout
    except subprocess.TimeoutExpired as e: return "TIMEOUT " + (e.stdout or b"").decode(errors="replace")[-1500:]
print(sh(f"cd {ROOT}; {sys.executable} -m macos.ai_browser {H}/browser", 100))
from harness import sandbox_world as w
from macos import ai_browser
life = H / "life"; life.mkdir(mode=0o700)
box = w.Box(life, life / "sandbox" / "world"); box.open(); first = box.profile
said_file = life / "sandbox/workspace/home/.browser/said.txt"
def go(name, more, seconds=60):
    box.profile = first + more
    t = time.time(); done = w.SandboxShell(box).run(ai_browser.TRIAL, seconds, login=False)
    good = done.exit_code == 0 and done.output.strip().endswith("two")
    print("GOOD" if good else "BAD ", f"{time.time()-t:.1f}s", name, "|", done.output.strip()[-300:].replace("\n", " / "), flush=True)
    if not good: print("    says:", sh(f"sudo tail -c 700 {said_file}").replace("\n", " / "))
    w.end_programs()
    log = sh(f"log show --style compact --last {int(time.time()-t)+2}s --predicate 'eventMessage CONTAINS \"deny(\"'", 90)
    found = sorted(set(re.findall(r"chrome\S*\(\d+\) deny\(\d\) (.*)", log)))
    print("    refused:", len(found), " ; ".join(re.sub(r"\d{3,}", "N", one) for one in found)[:3000], flush=True)
    return good, found
go("as it is", "")
RV = r'(allow mach-register mach-lookup (global-name-regex #"^(org\.chromium|com\.google)[A-Za-z.]*\.MachPortRendezvousServer\."))'
rules = [RV]; ok, found = go("its own name", RV)
for n in range(8):
    if ok: break
    new = []
    for one in found:
        kind, _, what = one.partition(" "); what = what.strip()
        if kind in ("mach-lookup", "mach-register") and re.fullmatch(r"[\w.\-]+", what): rule = f'(allow {kind} (global-name "{what}"))'
        elif kind.startswith("file-") and what.startswith("/"): rule = f'(allow {kind} (literal "{what}"))'
        elif kind.startswith(("network", "forbidden")): continue
        else: rule = f"(allow {kind})"
        if rule not in rules and rule not in new: new.append(rule)
    if not new: break
    rules += new; print("  +", *new, sep="\n    "); ok, found = go(f"round {n}", "\n".join(rules))
if not ok:
    go("all but the network", "\n(allow default)(deny network*)(allow network* (local unix-socket))(allow network-outbound (remote unix-socket))(allow network-outbound (remote ip \"localhost:3128\"))")
    go("all", "\n(allow default)")
box.close()
