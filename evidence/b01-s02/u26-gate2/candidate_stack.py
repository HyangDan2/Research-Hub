"""WO-B01-S02 U2.6 Gate 2: isolated candidate Desktop stack. Makes no provider call by itself.

Starts the real Desktop supervisor (AGPilot0017 ``hdai.supervisor``) on 1878x ports with an isolated state
directory, the pinned DTA (CDXPilot0007 ``d3838bb`` exported with ``git archive``), AGCore / AGTools working
trees on ``feat/b01-s02`` and the Frontend build of ``497facc``. The user's running HDAI.app (8767, 8780-8782)
is not touched.

AGCore gets ``AGCORE_DISPATCH_BUDGET_PATH`` = <state>/ledger.json with the Gate 2 caps (plan Rev.4 §5.3),
rate 0 / 0 and cost ceiling USD 0.00. ``active_scenario`` starts as ``NONE`` (not a configured scenario), so the
budget guard refuses every dispatch until the scenario harness selects S1..S8.

PO FINAL EXECUTION OVERRIDE (2026-12-11): token/call caps are lifted; the ledger keeps measuring every dispatch.
It is configured with caps of 10**12 (no product source change), rate 0 / 0 and cost ceiling USD 0.00.
AGCore's workspace embedder is pinned to the Local Hash Embedder (AGCORE_WORKSPACE_EMBEDDING_PROVIDER=local).
An existing state dir is reused (its provider registry and route assignments survive; DTA credentials do not).

Usage: python candidate_stack.py <workspace-root> <state-dir>
Writes <state-dir>/stack.json and keeps running until <state-dir>/STOP exists or SIGTERM.
"""
import io, json, os, signal, subprocess, sys, tarfile, time
from pathlib import Path

ROOT = Path(sys.argv[1]); STATE = Path(sys.argv[2])
STATE.mkdir(parents=True, exist_ok=True)
DTA = STATE / "dta"
if not DTA.exists():
    DTA.mkdir()
    archive = subprocess.run(["git", "-C", str(ROOT / "CDXPilot0007"), "archive", "d3838bb"], check=True,
                             capture_output=True).stdout
    tarfile.open(fileobj=io.BytesIO(archive)).extractall(DTA, filter="data")
sys.path.insert(0, str(ROOT / "AGPilot0017"))
from hdai.supervisor import ComponentPaths, HDAISupervisor as Supervisor  # noqa: E402

PLAN = {  # plan Rev.4 §5.3: calls, input (estimated tokens), output (reserved tokens)
    "S1": (4, 52_000, 8_192), "S2": (6, 96_000, 12_288), "S3": (6, 96_000, 12_288), "S4": (6, 96_000, 12_288),
    "S5": (6, 96_000, 12_288), "S6": (5, 73_000, 10_240), "S7": (4, 52_000, 8_192), "S8": (4, 52_000, 8_192)}
scenarios = {}
UNCAPPED = 10 ** 12   # PO override: measurement only
for name, (calls, inp, out) in PLAN.items():
    caps = {"max_calls": UNCAPPED, "max_input_tokens": UNCAPPED, "max_output_tokens": UNCAPPED,
            "plan_rev4_caps_for_reference": {"calls": calls, "input": inp, "output": out}}
    scenarios[name] = caps
    scenarios[name + "-R"] = dict(caps)   # a rerun uses that scenario's caps; the global reserve bounds the total
    # U2.6-HF01 retest names (same measure-only caps): S<n>-HF01, its single rerun, and the controlled-fault case
    for suffix in ("-HF01", "-HF01-R", "-HF01-CF", "-HF01-CF-R"):
        scenarios[name + suffix] = dict(caps)
ledger = STATE / "ledger.json"
if ledger.exists():
    ledger.rename(STATE / f"ledger.superseded.{int(time.time())}.json")
ledger.write_text(json.dumps({
    "rate": {"input_per_mtok": 0.0, "output_per_mtok": 0.0, "currency": "USD",
             "basis": "PO: free development endpoint only; paid use not authorized"},
    "global": {"max_calls": UNCAPPED, "max_input_tokens": UNCAPPED, "max_output_tokens": UNCAPPED, "cost_ceiling": 0.0,
               "plan_rev4_caps_for_reference": {"calls": 53, "input": 805_000, "output": 108_544}},
    "mode": "measure_only (PO FINAL EXECUTION OVERRIDE)",
    "reserved_output_tokens": 2048, "active_scenario": "NONE", "scenarios": scenarios}, indent=1))

for key in ("AGCORE_GATEWAY_URL", "AI_GATEWAY_SOCKET", "AGCORE_GATEWAY_SOCKET"):
    os.environ.pop(key, None)
os.environ["AGCORE_DISPATCH_BUDGET_PATH"] = str(ledger)
os.environ["AGCORE_WORKSPACE_EMBEDDING_PROVIDER"] = "local"
# ---- wire recorder (test bench only): AGCore -> recorder :18768 -> DTA :18767, bytes forwarded unchanged.
# Records every request/response body to <state>/wire.jsonl (auth headers never recorded). On an upstream
# HTTP 429 it writes <state>/HTTP429 and forwards nothing more (PO override: stop at the first 429, no retry).
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import httpx

WIRE, STOP429 = STATE / "wire.jsonl", STATE / "HTTP429"
DTA_URL, REC_PORT = "http://127.0.0.1:18767", 18768
_wire_lock = threading.Lock()


def _record(entry):
    with _wire_lock, WIRE.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


class Recorder(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if self.command == "POST" else b""
        entry = {"at": time.time(), "method": self.command, "path": self.path}
        try:
            entry["request"] = json.loads(body) if body else None
        except ValueError:
            entry["request_raw"] = body.decode("utf-8", "replace")
        if STOP429.exists() and "/chat/completions" in self.path:
            entry.update(status=503, blocked="stopped_after_http_429")
            _record(entry)
            data = json.dumps({"detail": {"code": "u26_stopped_after_http_429"}}).encode()
            self.send_response(503); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
            return
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        with httpx.Client(timeout=httpx.Timeout(600.0, connect=10.0)) as client:
            with client.stream(self.command, DTA_URL + self.path, headers=headers, content=body) as up:
                self.send_response(up.status_code)
                for k, v in up.headers.items():
                    if k.lower() not in ("content-length", "transfer-encoding", "connection", "content-encoding"):
                        self.send_header(k, v)
                self.send_header("Connection", "close"); self.end_headers()
                chunks = []
                for chunk in up.iter_raw():
                    chunks.append(chunk)
                    try:
                        self.wfile.write(chunk); self.wfile.flush()
                    except OSError:
                        break
                entry["status"] = up.status_code
                text = b"".join(chunks).decode("utf-8", "replace")
                try:
                    entry["response"] = json.loads(text)
                except ValueError:
                    entry["response_raw"] = text
        if entry.get("status") == 429 or '"upstream_status": 429' in json.dumps(entry.get("response") or entry.get("response_raw") or ""):
            STOP429.write_text(json.dumps({"at": time.time(), "path": self.path}))
            entry["http_429"] = True
        _record(entry)
        self.close_connection = True

    do_GET = do_POST = _forward


recorder = ThreadingHTTPServer(("127.0.0.1", REC_PORT), Recorder)
threading.Thread(target=recorder.serve_forever, daemon=True).start()

# ---- tool proxy (test bench only, U2.6-HF01 §7.3): AGCore -> proxy :18769 -> AGTools :18781, bytes unchanged.
# Logs method / path / status / time to <state>/tools.jsonl (never headers or bodies). It injects nothing unless
# <state>/FAULT.json is present: then the FIRST request matching its single predeclared condition gets that
# condition's response, and the same target keeps getting it (an identical retry never succeeds and the target
# never becomes valid); every other request passes through. Trigger and disarm times go to <state>/faults.jsonl.
import re as _re

TOOLS_LOG, FAULT, FAULT_LOG = STATE / "tools.jsonl", STATE / "FAULT.json", STATE / "faults.jsonl"
AGT_URL, AGT_PROXY_PORT = "http://127.0.0.1:18781", 18769
_fault_state = {"target": None, "armed_id": None}


def _tool_log(path, entry):
    with _wire_lock, path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


class ToolProxy(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _fault(self):
        if not FAULT.exists():
            if _fault_state["armed_id"] is not None:
                _tool_log(FAULT_LOG, {"at": time.time(), "event": "disarmed", "fault": _fault_state["armed_id"]})
                _fault_state.update(target=None, armed_id=None)
            return None
        spec = json.loads(FAULT.read_text())
        if _fault_state["armed_id"] != spec["id"]:
            _fault_state.update(target=None, armed_id=spec["id"])
            _tool_log(FAULT_LOG, {"at": time.time(), "event": "armed", "fault": spec})
        key = f"{self.command} {self.path.split('?')[0]}"
        if _fault_state["target"] is None and self.command == spec["method"] and _re.search(spec["path_regex"], key):
            _fault_state["target"] = key
            _tool_log(FAULT_LOG, {"at": time.time(), "event": "triggered", "fault": spec["id"], "target": key})
        if _fault_state["target"] == key:
            _tool_log(FAULT_LOG, {"at": time.time(), "event": "served", "fault": spec["id"], "target": key})
            return spec
        return None

    def _forward(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)) if self.command in ("POST", "PUT", "PATCH") else b""
        spec = self._fault()
        if spec is not None:
            data = json.dumps(spec["response"]).encode()
            self.send_response(int(spec["status"])); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data))); self.send_header("Connection", "close")
            self.end_headers(); self.wfile.write(data)
            _tool_log(TOOLS_LOG, {"at": time.time(), "method": self.command, "path": self.path, "status": int(spec["status"]),
                                  "injected": spec["id"]})
            self.close_connection = True
            return
        headers = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length", "connection")}
        with httpx.Client(timeout=httpx.Timeout(600.0, connect=10.0)) as client:
            up = client.request(self.command, AGT_URL + self.path, headers=headers, content=body)
        self.send_response(up.status_code)
        for k, v in up.headers.items():
            if k.lower() not in ("content-length", "transfer-encoding", "connection", "content-encoding"):
                self.send_header(k, v)
        self.send_header("Content-Length", str(len(up.content))); self.send_header("Connection", "close")
        self.end_headers(); self.wfile.write(up.content)
        _tool_log(TOOLS_LOG, {"at": time.time(), "method": self.command, "path": self.path, "status": up.status_code})
        self.close_connection = True

    do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = _forward


tool_proxy = ThreadingHTTPServer(("127.0.0.1", AGT_PROXY_PORT), ToolProxy)
threading.Thread(target=tool_proxy.serve_forever, daemon=True).start()

import hdai.supervisor as _sup_mod  # noqa: E402
_real_popen = _sup_mod.subprocess.Popen


def _popen(cmd, *a, **kw):
    env = kw.get("env")
    if env and env.get("AGCORE_GATEWAY_URL") == DTA_URL:   # only AGCore's model endpoint is redirected
        env = dict(env); env["AGCORE_GATEWAY_URL"] = f"http://127.0.0.1:{REC_PORT}"
        if env.get("AGCORE_AGTOOLS_URL", "").startswith(AGT_URL + "/"):   # U2.6-HF01: AGCore's AGTools calls only
            env["AGCORE_AGTOOLS_URL"] = env["AGCORE_AGTOOLS_URL"].replace(AGT_URL, f"http://127.0.0.1:{AGT_PROXY_PORT}", 1)
        kw["env"] = env
    return _real_popen(cmd, *a, **kw)


_sup_mod.subprocess.Popen = _popen

comp = ComponentPaths(root=ROOT / "AGPilot0017", agcore=ROOT / "AGPilot0005", agtools=ROOT / "AGPilot0006", dta=DTA,
                      frontend=ROOT / "AGPilot0011" / "hd2ai-beta" / "dist", python_bin=ROOT / ".venv" / "bin" / "python")
sup = Supervisor(state_dir=STATE / "state", components=comp, ui_port=18780, agtools_port=18781, agcore_port=18782,
                 dta_port=18767)
stopping = False


def _stop(*_):
    global stopping
    stopping = True


signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)
try:
    info = sup.start()
    heads = {r: subprocess.run(["git", "-C", str(ROOT / r), "rev-parse", "--short", "HEAD"], capture_output=True,
                               text=True).stdout.strip() for r in ("AGPilot0005", "AGPilot0006", "AGPilot0011", "AGPilot0017")}
    (STATE / "stack.json").write_text(json.dumps({
        "started_at": time.time(), "state_dir": str(STATE), "ledger": str(ledger),
        "ports": {"ui": 18780, "agtools": 18781, "agcore": 18782, "dta": 18767},
        "dta_console": "http://127.0.0.1:18767", "wire_recorder": "http://127.0.0.1:18768", "tool_proxy": "http://127.0.0.1:18769", "dta_sha": "d3838bb", "heads": heads,
        "pids": {k: p.pid for k, p in sup.procs.items()}, "supervisor_info": info}, indent=1, default=str))
    print("STACK READY", json.dumps({"pids": {k: p.pid for k, p in sup.procs.items()}}), flush=True)
    while not stopping and not (STATE / "STOP").exists():
        dead = [k for k, p in sup.procs.items() if p.poll() is not None]
        if dead:
            print("PROCESS EXITED", dead, flush=True)
            break
        time.sleep(2)
finally:
    sup.stop_owned()
    print("STACK STOPPED", flush=True)
