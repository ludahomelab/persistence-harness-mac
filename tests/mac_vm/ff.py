"""Run as the AI's account: Firefox without a window, worked through WebDriver BiDi."""
import base64, json, os, socket, struct, subprocess, sys, time
PROG, WORK, PROXY = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
PORT = 47833
T0 = time.monotonic()
prof = os.path.join(WORK, "prof"); subprocess.run(["rm", "-rf", prof]); os.makedirs(prof)
prefs = {"browser.shell.checkDefaultBrowser": False, "datareporting.policy.dataSubmissionEnabled": False, "toolkit.telemetry.enabled": False, "app.update.enabled": False,
 "browser.startup.homepage_override.mstone": "ignore", "browser.sessionstore.resume_from_crash": False, "gfx.webrender.software": True, "gfx.canvas.accelerated": False, "layers.acceleration.disabled": True, "network.captive-portal-service.enabled": False, "network.connectivity-service.enabled": False, "remote.active-protocols": 1}
if PROXY: prefs |= {"network.proxy.type": 1, "network.proxy.http": "127.0.0.1", "network.proxy.http_port": int(PROXY), "network.proxy.ssl": "127.0.0.1", "network.proxy.ssl_port": int(PROXY)}
open(prof + "/user.js", "w").write("".join(f"user_pref({json.dumps(k)}, {json.dumps(v)});\n" for k, v in prefs.items()))
env = {**os.environ, "HOME": WORK, **({} if os.environ.get("NOFIX") else {"CFFIXED_USER_HOME": WORK}), "TMPDIR": WORK, "MOZ_HEADLESS": "1", "MOZ_CRASHREPORTER_DISABLE": "1", "MOZ_HEADLESS_WIDTH": "1280", "MOZ_HEADLESS_HEIGHT": "800", "MOZ_DISABLE_AUTO_SAFE_MODE": "1"}
for s in ("CONTENT", "GPU", "RDD", "SOCKET_PROCESS", "UTILITY", "GMP"): env[f"MOZ_DISABLE_{s}_SANDBOX"] = "1"
log = open(WORK + "/said.txt", "wb")
p = subprocess.Popen([PROG, "--headless", "--no-remote", "-profile", prof, "--remote-debugging-port", str(PORT), "about:blank"], env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
def fail(why):
    print("BAD", why, f"{time.monotonic()-T0:.1f}s", "alive" if p.poll() is None else f"exit {p.returncode}", open(WORK + "/said.txt", errors="replace").read()[-900:].replace("\n", " | ")); p.kill(); sys.exit(1)
s = None
while time.monotonic() - T0 < 80:
    try: s = socket.create_connection(("127.0.0.1", PORT), 2); break
    except OSError:
        if p.poll() is not None: fail("ended")
        time.sleep(.1)
if not s: fail("no door")
s.settimeout(30)
s.sendall(f"GET /session HTTP/1.1\r\nHost: 127.0.0.1:{PORT}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
buf = b""
while b"\r\n\r\n" not in buf: 
    d = s.recv(4096)
    if not d: fail("no answer " + repr(buf[:200]))
    buf += d
head, _, buf = buf.partition(b"\r\n\r\n")
if b"101" not in head[:20]: fail(head[:300].decode())
def need(n):
    global buf
    while len(buf) < n:
        d = s.recv(1 << 20)
        if not d: raise OSError("closed")
        buf += d
    r, buf = buf[:n], buf[n:]; return r
def frame():
    out = b""
    while True:
        a, b = need(2); n = b & 127
        if n == 126: n, = struct.unpack("!H", need(2))
        elif n == 127: n, = struct.unpack("!Q", need(8))
        d = need(n)
        if a & 15 in (0, 1, 2): out += d
        if a & 128 and a & 15 < 3: return json.loads(out)
num = 0
def ask(method, **params):
    global num; num += 1; d = json.dumps({"id": num, "method": method, "params": params}).encode(); m = os.urandom(4); n = len(d)
    s.sendall(bytes([129]) + (bytes([128 | n]) if n < 126 else bytes([254]) + struct.pack("!H", n)) + m + bytes(c ^ m[i % 4] for i, c in enumerate(d)))
    while True:
        r = frame()
        if r.get("id") == num:
            if r.get("type") == "error": raise OSError(f"{method}: {r.get('message')}")
            return r["result"]
try:
    new = ask("session.new", capabilities={}); print("version", new["capabilities"].get("browserVersion"), f"{time.monotonic()-T0:.1f}s")
    c = ask("browsingContext.getTree")["contexts"][0]["context"]
    ask("browsingContext.setViewport", context=c, viewport={"width": 1280, "height": 800})
    page = "data:text/html,<title>one</title><input id=a style=position:absolute;left:0;top:0;width:300px;height:40px><button style=position:absolute;left:0;top:100px;width:300px;height:60px onclick=\"document.title=a.value\">set</button><h1 style=margin-top:200px>Some words to see</h1>"
    ask("browsingContext.navigate", context=c, url=page, wait="complete")
    def click(x, y): ask("input.performActions", context=c, actions=[{"type": "pointer", "id": "m", "actions": [{"type": "pointerMove", "x": x, "y": y}, {"type": "pointerDown", "button": 0}, {"type": "pointerUp", "button": 0}]}])
    click(100, 20); ask("input.performActions", context=c, actions=[{"type": "key", "id": "k", "actions": [a for ch in "Bye" for a in ({"type": "keyDown", "value": ch}, {"type": "keyUp", "value": ch})]}])
    click(100, 130)
    title = ask("script.evaluate", expression="document.title", target={"context": c}, awaitPromise=False)["result"].get("value")
    t = time.monotonic(); png = base64.b64decode(ask("browsingContext.captureScreenshot", context=c)["data"]); open(WORK + "/x.png", "wb").write(png); shot = time.monotonic() - t
    ask("browsingContext.navigate", context=c, url="https://example.com/", wait="complete")
    web = ask("script.evaluate", expression="document.title", target={"context": c}, awaitPromise=False)["result"].get("value")
    print("GOOD" if title == "Bye" and web == "Example Domain" and len(png) > 3000 else "BAD", title, web, len(png), f"picture {shot:.1f}s, all {time.monotonic()-T0:.1f}s")
except Exception as e: fail(repr(e))
p.kill()
