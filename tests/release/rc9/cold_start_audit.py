"""Cold-start and readiness audit: import the real app (no scheduler stubs),
hit /health and /ready, wait for startup threads, and record EVERY attempted
non-loopback network operation. Each attempt is refused at the audit hook
(inert sink), so nothing can leave the process even if the sandbox had network.
Run inside box.sh with proxy variables cleared so real hostnames are visible."""
import json, os, sys, threading, time, traceback

LOOPBACK = {"127.0.0.1", "::1", "localhost", "0.0.0.0", None, ""}
attempts = []
_lock = threading.Lock()

def _origin():
    frames = [f for f in traceback.extract_stack()[:-2]
              if "/pp_phase0_20261217/" in f.filename or "/protocol_pulse/" in f.filename]
    return [f"{f.filename.split('/stage/')[-1]}:{f.lineno}" for f in frames[-3:]]

def hook(event, args):
    host = port = None
    if event == "socket.getaddrinfo":
        host, port = args[0], args[1]
    elif event == "socket.connect":
        addr = args[1]
        if isinstance(addr, tuple) and addr:
            host, port = addr[0], (addr[1] if len(addr) > 1 else None)
        else:
            return  # AF_UNIX etc.
    else:
        return
    if isinstance(host, bytes):
        host = host.decode(errors="replace")
    if host in LOOPBACK or (isinstance(host, str) and host.startswith("127.")):
        return
    with _lock:
        attempts.append({"t": round(time.time() - T0, 2), "event": event, "host": host, "port": port,
                         "thread": threading.current_thread().name, "origin": _origin()})
    raise PermissionError(f"cold-start audit: outbound {host}:{port} refused")

for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    os.environ.pop(k, None)
T0 = time.time()
sys.addaudithook(hook)

import app as app_module  # real cold start
app = app_module.app
c = app.test_client()
health = c.get("/health", base_url="https://localhost")
ready = c.get("/ready", base_url="https://localhost")
wait = float(os.environ.get("PP_AUDIT_WAIT", "20"))
time.sleep(wait)  # let startup threads (batch classify @10s, daemons) run
summary = {}
for a in attempts:
    key = f"{a['host']}:{a['port']} <- {a['origin'][-1] if a['origin'] else a['thread']}"
    summary[key] = summary.get(key, 0) + 1
report = {"health": health.status_code, "ready": ready.status_code, "waited_s": wait,
          "outbound_attempts": len(attempts), "by_destination": summary,
          "first_attempts": attempts[:15]}
print("COLD_START_AUDIT " + json.dumps(report, indent=1, default=str))
sys.stdout.flush()
os._exit(0)
