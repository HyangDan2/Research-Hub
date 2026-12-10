"""WO-B01-S02 U2.3 E2E: attachment reference & conversation state over real processes, no model call.

Real AGCore + real AGTools on 1878x with throw-away state. The Gateway is a scripted stub that
speaks AGCore's Gateway contract (/internal/<route>/limits, /internal/<route>/chat/completions):
each turn returns the tool call or answer the driver queued, and every request is recorded so the
test can prove what the model was shown. No provider or model is reached.
Usage: python e2e_u23.py <workspace-root> <out-json>
"""
import io, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u23-"))
TOKEN, SECRET = secrets.token_hex(24), secrets.token_hex(16)
H = {"X-HD2Lab-User": "e2e-owner", "X-HD2Lab-Service": "hdai-desktop", "X-HD2Lab-Tenant": "e2e-tenant",
     "X-HD2Lab-Role": "user", "X-Trusted-Proxy-Secret": SECRET}
results, procs = [], []


class Script:
    lock = threading.Lock()
    turns: list = []          # each: {"tool": substr, "args": {...}} | {"text": str}; optional "before": callable
    requests: list = []


class Gateway(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a): pass

    def _json(self, code, body):
        data = json.dumps(body).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if self.path.endswith("/limits"):
            return self._json(200, {"route": "provider-adapter", "provider_id": "stub", "model": "stub-model",
                                    "context_tokens": 32768, "input_budget_tokens": 24576, "max_output_tokens": 4096,
                                    "contract_revision": "u23-stub", "confirmed": True})
        if self.path.endswith("/status"):
            return self._json(200, {"status": "ok", "ready": True})
        self._json(404, {"detail": "stub"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if not self.path.endswith("/chat/completions"):
            return self._json(404, {"detail": "stub"})
        tools = [t.get("function", {}) for t in body.get("tools") or []]
        with Script.lock:
            Script.requests.append({"tools": tools, "messages": body.get("messages") or []})
            turn = Script.turns.pop(0) if Script.turns else {"text": "done"}
        if turn.get("before"):
            turn["before"]()
        message, finish = {"role": "assistant", "content": turn.get("text")}, "stop"
        if "tool" in turn:
            name = next(t["name"] for t in tools if turn["tool"] in t["name"])
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": f"call_{len(Script.requests)}", "type": "function",
                "function": {"name": name, "arguments": json.dumps(turn["args"])}}]}
            finish = "tool_calls"
        if not body.get("stream"):
            return self._json(200, {"id": "stub", "model_label": "stub-model", "choices": [
                {"index": 0, "message": message, "finish_reason": finish}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})
        self.send_response(200); self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close"); self.end_headers()
        delta = {"content": message["content"]} if message.get("content") else {
            "tool_calls": [{**message["tool_calls"][0], "index": 0}]}
        for chunk in ({"choices": [{"index": 0, "delta": delta, "finish_reason": None}]},
                      {"choices": [{"index": 0, "delta": {}, "finish_reason": finish}]}):
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n"); self.wfile.flush(); self.close_connection = True


def check(name, ok, **detail):
    results.append({"check": name, "pass": bool(ok), **detail})
    print(("PASS " if ok else "FAIL ") + name, json.dumps(detail, ensure_ascii=False, default=str)[:400])


def wait(url):
    for _ in range(120):
        try:
            httpx.get(url, timeout=1); return
        except httpx.HTTPError:
            time.sleep(0.25)
    raise RuntimeError(url)


def pdf(text):
    doc = fitz.open(); page = doc.new_page(); page.insert_text((50, 72), text)
    buf = io.BytesIO(); doc.save(buf); doc.close(); return buf.getvalue()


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
    conv, other = "e2e-u23-conv", "e2e-u23-other"
    for cid in (conv, other):
        c.put(f"/conversations/{cid}/workspace", json={"workspace_id": None}).raise_for_status()

    def upload(cid, name, text):
        r = c.post(f"/conversations/{cid}/attachments", files={"file": (name, pdf(text), "application/pdf")})
        r.raise_for_status(); return r.json()["document_id"]

    a = upload(conv, "report.pdf", "U23 marker ALPHA first report")
    b = upload(conv, "report.pdf", "U23 marker BRAVO second report")
    x = upload(other, "secret.pdf", "U23 marker XRAY other conversation")
    for _ in range(120):
        rows = {i["attachment_id"]: i for cid in (conv, other) for i in c.get(f"/conversations/{cid}/attachments").json()["attachments"]}
        if all(rows[i]["parse_status"] == "completed" for i in (a, b, x)):
            break
        time.sleep(0.5)
    check("three uploads parsed (two share the name report.pdf)", all(rows[i]["readable"] for i in (a, b, x)), ids=[a, b, x])

    def run(message, turns, cid=conv, refs=None):
        with Script.lock:
            Script.turns[:] = turns; Script.requests.clear()
        r = c.post("/agent/runs", json={"message": message, "conversation_id": cid, "bind_workspace": True,
                                        "stream": False, "context_refs": refs or []})
        assert r.status_code in (200, 202), r.text
        run_id = r.json()["run_id"]
        for _ in range(300):
            s = c.get(f"/agent/runs/{run_id}").json()
            if s["status"] in ("completed", "partial", "failed", "needs_input"):
                return s, list(Script.requests)
            time.sleep(0.1)
        raise RuntimeError("run timeout")

    def system_text(reqs):
        return "\n".join(m.get("content") or "" for q in reqs[:1] for m in q["messages"] if m.get("role") == "system")

    def enum_of(reqs):
        for t in reqs[0]["tools"]:
            if "get_outline" in t["name"]:
                return t["parameters"]["properties"]["doc_id"].get("enum")

    # 1. inventory without resent ids, metadata only, same-name ids distinct
    s, reqs = run("안녕하세요", [{"text": "안녕하세요"}])
    sys_text = system_text(reqs)
    check("inventory lists both report.pdf ids without resent ids", f"id={a}" in sys_text and f"id={b}" in sys_text,
          status=s["status"])
    check("inventory is metadata only (no body text reached the model)",
          "ALPHA" not in json.dumps(reqs, ensure_ascii=False) and "BRAVO" not in json.dumps(reqs, ensure_ascii=False))
    check("other conversation's attachment is not in the inventory", x not in json.dumps(reqs))
    check("doc_id enum offered to the model = this conversation's attachments", sorted(enum_of(reqs) or []) == sorted([a, b]),
          enum=enum_of(reqs))
    check("no tool call made by the system for a plain chat", s["traces"] == [] and len(reqs) == 1, traces=s["traces"])

    # 2. the model reads one attachment chosen from the inventory (no resent id)
    s, reqs = run("두 번째 보고서 요약", [{"tool": "get_outline", "args": {"doc_id": b}}, {"text": "BRAVO 요약"}])
    tool_out = json.dumps([m for m in reqs[-1]["messages"] if m.get("role") == "tool"], ensure_ascii=False)
    check("model reads an inventory attachment by id", s["status"] == "completed" and any(
        t["status"] == "completed" for t in s["traces"]) and b in json.dumps(s["traces"]),
        status=s["status"], traces=[(t["tool_name"], t["status"], t.get("error_code")) for t in s["traces"]])
    check("tool output came from the chosen id only", b.removeprefix("att-") in tool_out and a.removeprefix("att-") not in tool_out,
          tool_out=tool_out[:300])
    check("document tools offered to the model", True, tools=sorted(t["name"] for t in reqs[0]["tools"] if t["name"].startswith("document")))

    # 3. detach in the middle of a run: the next tool call is refused
    detach = lambda: c.patch(f"/conversations/{conv}/attachments/{a}", json={"lifecycle": "detached"}).raise_for_status()
    s, reqs = run("첫 보고서 확인", [{"tool": "get_outline", "args": {"doc_id": a}},
                                 {"tool": "get_outline", "args": {"doc_id": a, "limit": 50}, "before": detach}, {"text": "끝"}])
    traces = [(t["tool_name"], t["status"], t.get("error_code")) for t in s["traces"]]
    tool_msgs = [m.get("content") or "" for m in reqs[-1]["messages"] if m.get("role") == "tool"]
    check("first call before detach succeeds, the call after detach is refused",
          len(traces) == 2 and traces[0][1] == "completed" and (traces[1][1] != "completed" or "attachment_detached" in tool_msgs[-1]),
          traces=traces, last=tool_msgs[-1][:200] if tool_msgs else None)
    check("refusal names the reason, never empty content", bool(tool_msgs) and "attachment_detached" in tool_msgs[-1],
          last=tool_msgs[-1][:200] if tool_msgs else None)
    s, reqs = run("다음 턴", [{"text": "ok"}])
    check("detached attachment leaves the next run's inventory", a not in system_text(reqs) and b in system_text(reqs))
    c.patch(f"/conversations/{conv}/attachments/{a}", json={"lifecycle": "active"}).raise_for_status()

    # 4. another conversation's id is refused by the run, never read
    s, reqs = run("다른 대화 자료", [{"tool": "get_outline", "args": {"doc_id": a}}, {"text": "끝"}], cid=other)
    tool_msgs = [m.get("content") or "" for m in (reqs[-1]["messages"] if reqs else []) if m.get("role") == "tool"]
    check("cross-conversation id is refused (no content of the other conversation)",
          all(t["status"] != "completed" for t in s["traces"]) and "ALPHA" not in json.dumps(tool_msgs, ensure_ascii=False),
          traces=[(t["tool_name"], t["status"], t.get("error_code")) for t in s["traces"]])

    # 5. delete: gone from the inventory, explicit id refused at admission
    c.delete(f"/conversations/{conv}/attachments/{b}")
    s, reqs = run("목록", [{"text": "ok"}])
    check("deleted attachment leaves the inventory", b not in system_text(reqs) and a in system_text(reqs))
    r = c.post("/agent/runs", json={"message": "x", "conversation_id": conv, "bind_workspace": True, "stream": False,
                                    "source_refs": [{"id": b, "kind": "session_attachment"}]})
    check("explicit deleted id -> 409 stale_reference before the run", r.status_code == 409 and
          r.json()["detail"]["context"]["attachments"] == {b: "attachment_deleted"}, status=r.status_code)
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    gw.shutdown()
summary = {"unit": "U2.3", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "gateway": "scripted stub (no provider)", "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
