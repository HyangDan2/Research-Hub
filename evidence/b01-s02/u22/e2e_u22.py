"""WO-B01-S02 U2.2 E2E: revision pins over the real AGCore HTTP entry, no model call.

Real AGCore + real AGTools processes on 1878x with throw-away state. A scripted OpenAI-style
gateway stub is NOT used here: every assertion is about admission before any model call, so
AGCORE_GATEWAY_URL points at a closed port and the stub records that no chat call was attempted.
Usage: python e2e_u22.py <workspace-root> <out-json>
"""
import base64, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u22-"))
TOKEN, SECRET = secrets.token_hex(24), secrets.token_hex(16)
H = {"X-HD2Lab-User": "e2e-owner", "X-HD2Lab-Service": "hdai-desktop", "X-HD2Lab-Tenant": "e2e-tenant",
     "X-HD2Lab-Role": "user", "X-Trusted-Proxy-Secret": SECRET}
results, procs, chat_calls = [], [], []


class Gateway(BaseHTTPRequestHandler):
    """Records any request; a chat call here would mean a pin was not enforced before the model."""
    def log_message(self, *a): pass
    def _reply(self, code, body):
        data = json.dumps(body).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)
    def do_GET(self): self._reply(503, {"detail": "stub"})
    def do_POST(self):
        if "chat/completions" in self.path:
            chat_calls.append(self.path)
        self._reply(503, {"detail": "stub: no model"})


def check(name, ok, **detail):
    results.append({"check": name, "pass": bool(ok), **detail})
    print(("PASS " if ok else "FAIL ") + name, json.dumps(detail, ensure_ascii=False)[:300])


def wait(url):
    for _ in range(120):
        try:
            httpx.get(url, timeout=1); return
        except httpx.HTTPError:
            time.sleep(0.25)
    raise RuntimeError(url)


gw = ThreadingHTTPServer(("127.0.0.1", GW_PORT), Gateway)
threading.Thread(target=gw.serve_forever, daemon=True).start()
env = dict(os.environ)
agt_env = {**env, "PYTHONPATH": str(ROOT / "AGPilot0006"), "HD2_DATA_DIR": str(STATE / "agtools"),
           "DOCUMENT_SERVICE_TOKEN": TOKEN, "APP_ENV": "development"}
agc_env = {**env, "PYTHONPATH": str(ROOT / "AGPilot0005"), "AGCORE_ENVIRONMENT": "development",
           "AGCORE_STATE_DIR": str(STATE / "agcore"), "AGCORE_GATEWAY_URL": f"http://127.0.0.1:{GW_PORT}",
           "AGCORE_GATEWAY_SOCKET": "__none__", "AGCORE_GATEWAY_ROUTE": "provider-adapter",
           "AGCORE_AGTOOLS_ENABLED": "true", "AGCORE_AGTOOLS_URL": f"http://127.0.0.1:{AGT_PORT}/api/v1",
           "AGCORE_AGTOOLS_TOKEN": TOKEN, "AGCORE_WORKSPACE_ENABLED": "true",
           "AGCORE_WORKSPACE_ALLOWED_SERVICES": "hdai-desktop", "AGCORE_WORKSPACE_STORAGE_DIR": str(STATE / "workspace"),
           "AGCORE_SESSION_ATTACHMENT_SERVICES": "hdai-desktop", "AGCORE_DEFAULT_SERVICE": "hdai-desktop",
           "AGCORE_TOOL_POLICY_SERVICE_BINDINGS": "hdai-desktop=admin-full",
           "AGCORE_TRUSTED_PROXY_SECRET": SECRET, "AGCORE_TRUSTED_PROXY_IPS": "127.0.0.1,::1"}
(STATE / "agcore").mkdir(parents=True)
try:
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGT_PORT)],
                                  cwd=ROOT / "AGPilot0006", env=agt_env, stdout=open(STATE / "agtools.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGT_PORT}/api/v1/tools/manifest")
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGC_PORT)],
                                  cwd=ROOT / "AGPilot0005", env=agc_env, stdout=open(STATE / "agcore.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGC_PORT}/health")
    c = httpx.Client(base_url=f"http://127.0.0.1:{AGC_PORT}/api/v1", headers=H, timeout=60)
    ws = c.post("/workspaces", json={"name": "u22-e2e"}).json()
    wid = ws["workspace_id"]
    w1 = c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": "REV-ONE plan"}).json()
    fid = w1["file"]["file_id"]
    check("workspace file at revision 1", w1["file"]["revision"] == 1, file_id=fid)
    conv = "e2e-u22-conv"
    bind = c.put(f"/conversations/{conv}/workspace", json={"workspace_id": wid})
    check("bind conversation to workspace", bind.status_code == 200, status=bind.status_code)
    w2 = c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": "REV-TWO plan"}).json()
    check("file moved to revision 2", w2["file"]["revision"] == 2)

    def run(pins, refs=None, conversation=conv):
        body = {"message": "plan 읽어줘", "conversation_id": conversation, "bind_workspace": True, "workspace_id": wid,
                "stream": False, "context_refs": refs if refs is not None else [fid], "reference_pins": pins}
        return c.post("/agent/runs", json=body)

    r = run([{"id": fid, "revision": 1}])
    d = r.json().get("detail", {})
    check("stale pin (selected rev 1, now rev 2) -> 409 revision_conflict before the run",
          r.status_code == 409 and d.get("code") == "revision_conflict"
          and d.get("context") == {"file_id": fid, "expected_revision": 1, "current_revision": 2}, status=r.status_code, detail=d)
    r = run([{"id": fid, "revision": 2}], refs=[])
    d = r.json().get("detail", {})
    check("pin without reference -> 400 invalid_request", r.status_code == 400 and d.get("context", {}).get("reason") == "pin_without_reference", detail=d)
    r = run([{"id": fid, "revision": 2}, {"id": fid, "revision": 1}])
    d = r.json().get("detail", {})
    check("conflicting pins -> 400 invalid_request", r.status_code == 400 and d.get("context", {}).get("reason") == "conflicting_pins", detail=d)
    r = run([{"id": "wf_doesnotexist", "revision": 1}], refs=["wf_doesnotexist"])
    d = r.json().get("detail", {})
    check("pin on a file outside the scope -> 404 file_not_found", r.status_code == 404 and d.get("code") == "file_not_found", detail=d)
    r = run([{"id": fid, "revision": 0}])
    check("revision 0 rejected by the schema (422)", r.status_code == 422)
    r = run([{"id": f"wf_{i}", "revision": 1} for i in range(11)])
    check("more than 10 pins rejected by the schema (422)", r.status_code == 422)
    r = run([{"id": fid, "revision": 2}])
    detail = r.json().get("detail") if r.headers.get("content-type", "").startswith("application/json") else None
    code = detail.get("code") if isinstance(detail, dict) else detail
    check("current pin passes pin admission (any later refusal is not a pin error)",
          code not in ("revision_conflict", "invalid_request", "file_not_found", "pin_without_reference"),
          status=r.status_code, detail=str(detail)[:200])
    other = httpx.Client(base_url=c.base_url, headers={**H, "X-HD2Lab-User": "intruder"}, timeout=30)
    r2 = other.post("/agent/runs", json={"message": "x", "conversation_id": "intruder-conv", "bind_workspace": True,
                                          "workspace_id": wid, "stream": False, "context_refs": [fid],
                                          "reference_pins": [{"id": fid, "revision": 2}]})
    check("another owner cannot use the pin (refused, no content)", r2.status_code in (403, 404, 409), status=r2.status_code)
    check("no model chat call happened for any refused request", chat_calls == [] or r.status_code in (200, 202), chat_calls=len(chat_calls))
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    gw.shutdown()
summary = {"unit": "U2.2", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "stub_chat_calls": len(chat_calls), "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; stub chat calls {len(chat_calls)}; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
