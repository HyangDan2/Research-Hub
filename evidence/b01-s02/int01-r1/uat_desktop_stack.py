"""WO-B01-S02-INT01-R1 WP-02: isolated PO UAT Desktop candidate (HDAI). Makes no provider call by itself.

Runs the real Desktop supervisor from the assembled S02 candidate bundle (``AGPilot0017/dist/candidate-s02``,
Desktop b6fd650: AGCore fcf831e, AGTools 320cd1d, DTA d3838bb, Frontend 497facc; every component checked against
its git archive) on 1878x ports with a fresh state directory. The user's own HDAI.app (8767, 8780-8782) and its
state are never touched.

Route: Frontend (18780) -> AGCore (18782) -> usage meter (18768) -> DTA (18767) -> provider the PO assigns.
* Budget: AGCORE_DISPATCH_BUDGET_PATH ledger, measure-only (caps 10**12), rate 0/0, cost ceiling USD 0.00.
* HTTP 429: the meter writes <state>/HTTP429 and refuses every later chat call (no retry).
* The meter records only method / path / status / model / usage to <state>/usage.jsonl, never bodies or headers.
* Tool policy: hdai-desktop is bound to ``uat-no-web`` = ``admin-full`` minus ``web.search`` (the R-07 profile).
* Workspace embedder pinned to the Local Hash Embedder (as in U2.6).

Usage:  <bundle>/Contents/Resources/.venv/bin/python uat_desktop_stack.py <bundle-Resources> <state-dir>
Stop:   touch <state-dir>/STOP   (or SIGTERM)
"""
import json, os, signal, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RES = Path(sys.argv[1]).resolve(); STATE = Path(sys.argv[2]).resolve()
STATE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(RES))
import httpx  # noqa: E402
from hdai.supervisor import ComponentPaths, HDAISupervisor  # noqa: E402
import hdai.supervisor as _sup_mod  # noqa: E402

PORTS = {"ui": 18780, "agtools": 18781, "agcore": 18782, "dta": 18767, "meter": 18768}
DTA_URL = f"http://127.0.0.1:{PORTS['dta']}"
UNCAPPED = 10 ** 12
ledger = STATE / "ledger.json"
if ledger.exists():
    ledger.rename(STATE / f"ledger.superseded.{int(time.time())}.json")
ledger.write_text(json.dumps({
    "rate": {"input_per_mtok": 0.0, "output_per_mtok": 0.0, "currency": "USD",
             "basis": "PO: free development endpoint only; paid use not authorized"},
    "global": {"max_calls": UNCAPPED, "max_input_tokens": UNCAPPED, "max_output_tokens": UNCAPPED, "cost_ceiling": 0.0},
    "mode": "measure_only (PO UAT, WO-B01-S02-INT01-R1)", "reserved_output_tokens": 2048,
    "active_scenario": "UAT",
    "scenarios": {"UAT": {"max_calls": UNCAPPED, "max_input_tokens": UNCAPPED, "max_output_tokens": UNCAPPED}}}, indent=1))
for key in ("AGCORE_GATEWAY_URL", "AI_GATEWAY_SOCKET", "AGCORE_GATEWAY_SOCKET"):
    os.environ.pop(key, None)
os.environ["AGCORE_DISPATCH_BUDGET_PATH"] = str(ledger)
os.environ["AGCORE_WORKSPACE_EMBEDDING_PROVIDER"] = "local"

USAGE, STOP429 = STATE / "usage.jsonl", STATE / "HTTP429"
_lock = threading.Lock()


def _record(entry):
    with _lock, USAGE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


class Meter(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if self.command == "POST" else b""
        entry = {"at": time.time(), "method": self.command, "path": self.path}
        chat = "/chat/completions" in self.path or "/embeddings" in self.path
        if STOP429.exists() and chat:
            entry.update(status=503, blocked="stopped_after_http_429")
            _record(entry)
            data = json.dumps({"detail": {"code": "uat_stopped_after_http_429"}}).encode()
            self.send_response(503); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
            return
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        tail = b""
        with httpx.Client(timeout=httpx.Timeout(600.0, connect=10.0)) as client:
            with client.stream(self.command, DTA_URL + self.path, headers=headers, content=body) as up:
                self.send_response(up.status_code)
                for k, v in up.headers.items():
                    if k.lower() not in ("content-length", "transfer-encoding", "connection", "content-encoding"):
                        self.send_header(k, v)
                self.send_header("Connection", "close"); self.end_headers()
                for chunk in up.iter_raw():
                    tail = (tail + chunk)[-65536:]
                    try:
                        self.wfile.write(chunk); self.wfile.flush()
                    except OSError:
                        break
                entry["status"] = up.status_code
        if chat:
            text = tail.decode("utf-8", "replace")
            try:
                payload = json.loads(text)
                entry["model"] = payload.get("model")
                entry["usage"] = payload.get("usage")
            except ValueError:
                entry["streamed"] = True
            if entry["status"] == 429 or '"upstream_status": 429' in text or '"upstream_status":429' in text:
                STOP429.write_text(json.dumps({"at": time.time(), "path": self.path}))
                entry["http_429"] = True
            _record(entry)
        self.close_connection = True

    do_GET = do_POST = _forward


meter = ThreadingHTTPServer(("127.0.0.1", PORTS["meter"]), Meter)
threading.Thread(target=meter.serve_forever, daemon=True).start()

_real_popen = _sup_mod.subprocess.Popen


def _popen(cmd, *a, **kw):
    env = kw.get("env")
    if env and env.get("AGCORE_GATEWAY_URL") == DTA_URL:  # only AGCore's model endpoint goes through the meter
        env = dict(env); env["AGCORE_GATEWAY_URL"] = f"http://127.0.0.1:{PORTS['meter']}"; kw["env"] = env
    return _real_popen(cmd, *a, **kw)


_sup_mod.subprocess.Popen = _popen


def apply_no_web_profile(timeout=60.0):
    """R-07 (test environment only): bind hdai-desktop to admin-full minus web.search. AGCore reloads on mtime."""
    path = STATE / "state" / "agcore-state" / "tool_policy.json"
    end = time.time() + timeout
    while not path.exists() and time.time() < end:
        time.sleep(0.5)
    if not path.exists():
        raise SystemExit(f"tool policy not created: {path}")
    policy = json.loads(path.read_text(encoding="utf-8"))
    base = policy["profiles"]["admin-full"]
    profile = dict(base, id="uat-no-web", name="PO UAT: admin-full without web.search (R-07)",
                   tools=[t for t in base["tools"] if t != "web.search"])
    policy["profiles"]["uat-no-web"] = profile
    bindings = policy.setdefault("service_bindings", {})
    before = bindings.get("hdai-desktop")
    bindings["hdai-desktop"] = "uat-no-web"
    tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(policy, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    return {"binding_before": before, "binding_after": "uat-no-web", "tool_count": len(profile["tools"]),
            "web_search_present": "web.search" in profile["tools"]}


comp = ComponentPaths(root=RES, agcore=RES / "components" / "agcore", agtools=RES / "components" / "agtools",
                      dta=RES / "components" / "dta", frontend=RES / "components" / "frontend",
                      python_bin=RES / ".venv" / "bin" / "python")
sup = HDAISupervisor(state_dir=STATE / "state", components=comp, ui_port=PORTS["ui"], agtools_port=PORTS["agtools"],
                     agcore_port=PORTS["agcore"], dta_port=PORTS["dta"])
stopping = False


def _stop(*_):
    global stopping
    stopping = True


signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)
try:
    info = sup.start()
    policy = apply_no_web_profile()
    prov = json.loads((RES / "assembly-provenance.json").read_text(encoding="utf-8"))
    (STATE / "stack.json").write_text(json.dumps({
        "started_at": time.time(), "state_dir": str(STATE), "bundle": str(RES), "ledger": str(ledger),
        "ports": PORTS, "ui": f"http://127.0.0.1:{PORTS['ui']}", "dta_console": DTA_URL,
        "components": {k: v.get("sha") for k, v in prov["components"].items()}, "tool_policy": policy,
        "pids": {k: p.pid for k, p in sup.procs.items()}, "supervisor_info": info}, indent=1, default=str))
    print("UAT STACK READY", json.dumps({"ui": f"http://127.0.0.1:{PORTS['ui']}", "dta_console": DTA_URL}), flush=True)
    while not stopping and not (STATE / "STOP").exists():
        dead = [k for k, p in sup.procs.items() if p.poll() is not None]
        if dead:
            print("PROCESS EXITED", dead, flush=True)
            break
        time.sleep(2)
finally:
    sup.stop_owned()
    meter.shutdown()
    print("UAT STACK STOPPED", flush=True)
