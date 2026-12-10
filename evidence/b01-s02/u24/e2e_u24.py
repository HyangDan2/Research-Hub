"""WO-B01-S02 U2.4 E2E: canonical errors, evidence fields/locators and F01 over real processes, no model call.

Real AGCore + real AGTools on 1878x with throw-away state. The Gateway is a scripted stub that
speaks AGCore's Gateway contract (/internal/<route>/limits, /internal/<route>/chat/completions):
each turn returns the tool call or answer the driver queued, and every request is recorded so the
test can prove what the model was shown. No provider or model is reached.
Usage: python e2e_u24.py <workspace-root> <out-json>
"""
import io, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u24-"))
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
                                    "contract_revision": "u24-stub", "confirmed": True})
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
           "AGCORE_TRUSTED_PROXY_SECRET": SECRET, "AGCORE_MAX_REQUEST_BODY_BYTES": "262144",
           "AGCORE_EVIDENCE_ENRICHMENT_LIMIT": "2", "AGCORE_TRUSTED_PROXY_IPS": "127.0.0.1,::1"}
(STATE / "agcore").mkdir(parents=True)
try:
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGT_PORT)],
                                  cwd=ROOT / "AGPilot0006", env=agt_env, stdout=open(STATE / "agtools.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGT_PORT}/api/v1/tools/manifest")
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGC_PORT)],
                                  cwd=ROOT / "AGPilot0005", env=agc_env, stdout=open(STATE / "agcore.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGC_PORT}/health")
    c = httpx.Client(base_url=f"http://127.0.0.1:{AGC_PORT}/api/v1", headers=H, timeout=60)
    conv = "e2e-u24-conv"
    ws = c.post("/workspaces", json={"name": "u24-e2e"}).json(); wid = ws["workspace_id"]
    c.put(f"/conversations/{conv}/workspace", json={"workspace_id": wid}).raise_for_status()
    md = c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": "line one\nline two U24-PLAN\nline three"}).json()["file"]
    csv = c.put(f"/workspaces/{wid}/file", json={"path": "data.csv", "content": 'id,note\n1,"first\nstill first"\n2,second\n'}).json()["file"]
    fid, cid_ = md["file_id"], csv["file_id"]
    r = c.post(f"/conversations/{conv}/attachments", files={"file": ("brief.pdf", pdf("U24 marker BRIEF"), "application/pdf")})
    r.raise_for_status(); att = r.json()["document_id"]
    for _ in range(120):
        row = {i["attachment_id"]: i for i in c.get(f"/conversations/{conv}/attachments").json()["attachments"]}[att]
        if row["parse_status"] == "completed":
            break
        time.sleep(0.5)
    check("fixtures ready (md, csv, parsed pdf attachment)", row["readable"], md=fid, csv=cid_, att=att)

    def post(body, extra=None):
        return c.post("/agent/runs", json={"message": "x", "conversation_id": conv, "bind_workspace": True,
                                           "workspace_id": wid, "stream": False, **body}, **(extra or {}))

    def canonical(r, status, code, reason=None):
        d = r.json().get("detail")
        ok = (r.status_code == status and isinstance(d, dict) and set(d) == {"code", "message", "retryable", "context"}
              and d["code"] == code and (reason is None or d["context"].get("reason") == reason))
        return ok, {"status": r.status_code, "detail": d}

    def run(message, turns, refs=None, pins=None):
        with Script.lock:
            Script.turns[:] = turns; Script.requests.clear()
        body = {"message": message, "conversation_id": conv, "bind_workspace": True, "workspace_id": wid,
                "stream": False, "context_refs": refs or []}
        if pins:
            body["reference_pins"] = pins
        r = c.post("/agent/runs", json=body)
        assert r.status_code in (200, 202), r.text
        run_id = r.json()["run_id"]
        for _ in range(300):
            s = c.get(f"/agent/runs/{run_id}").json()
            if s["status"] in ("completed", "partial", "failed", "needs_input"):
                return s, list(Script.requests)
            time.sleep(0.1)
        raise RuntimeError("run timeout")

    def tool_payloads(reqs):
        out = []
        for m in reqs[-1]["messages"] if reqs else []:
            if m.get("role") == "tool":
                try:
                    out.append(json.loads(m.get("content") or "{}"))
                except ValueError:
                    out.append({"raw": m.get("content")})
        return out

    # §7.3 admission rows — canonical shape, no run started
    with Script.lock:
        Script.requests.clear()
    ok, d = canonical(post({"context_refs": ["wf_doesnotexist"]}), 404, "file_not_found"); check("unknown workspace file -> 404 file_not_found", ok, **d)
    ok, d = canonical(post({"context_refs": [f"wf_{i}" for i in range(40)]}), 400, "invalid_request", "too_many_references")
    check("too many references -> 400 invalid_request/too_many_references", ok, **d)
    ok, d = canonical(post({"context_refs": [fid], "reference_pins": [{"id": fid, "revision": 9}]}), 409, "revision_conflict")
    check("stale pin -> 409 revision_conflict", ok, **d)
    ok, d = canonical(post({"context_refs": [fid], "reference_pins": [{"id": "wf_other", "revision": 1}]}), 400, "invalid_request")
    check("pin without reference -> 400 invalid_request", ok, **d)
    r = c.post("/agent/runs", content=b'{"message":"' + b"x" * 300000 + b'"}', headers={"Content-Type": "application/json"})
    ok, d = canonical(r, 413, "file_too_large"); check("oversized body -> 413 file_too_large", ok and d["detail"]["context"] == {"max_bytes": 262144}, **d)
    r = c.post(f"/conversations/{conv}/attachments", files={"file": ("tool.exe", b"MZ\x90\x00" * 64, "application/octet-stream")})
    d = r.json().get("detail")
    check("unsupported upload -> canonical 415/400 (never a bare string)",
          r.status_code in (400, 415) and isinstance(d, dict) and d.get("code") in ("unsupported_media_type", "invalid_request"),
          status=r.status_code, detail=d)
    check("no admission failure reached the model", Script.requests == [], requests=len(Script.requests))

    # §8 evidence fields + locators (model-chosen reads)
    s, reqs = run("plan.md 읽어줘", [{"tool": "read_file", "args": {"workspace_id": wid, "file_id": fid}}, {"text": "읽음"}], refs=[fid])
    p = (tool_payloads(reqs) or [{}])[0]
    res = p.get("result", p)
    check("text read carries the common evidence fields",
          res.get("document_id") == fid and res.get("revision") == 1 and res.get("reader_status") == "ok"
          and res.get("truncated") is False and res.get("error_code") is None, payload=str(p)[:400])
    check("text read locator = lines 1-3", res.get("locator") == {"unit": "lines", "line_start": 1, "line_end": 3}, locator=res.get("locator"))
    s, reqs = run("data.csv 읽어줘", [{"tool": "read_file", "args": {"workspace_id": wid, "file_id": cid_}}, {"text": "읽음"}], refs=[cid_])
    p = (tool_payloads(reqs) or [{}])[0]; loc = p.get("result", p).get("locator") or {}
    # U2.6 PRE-GATE FIX-03: the column range is now produced (was a GAP)
    check("CSV locator counts logical rows (quoted newline) and gives the column range",
          loc.get("unit") == "rows" and (loc.get("row_start"), loc.get("row_end")) == (1, 3) and loc.get("line_end") == 4
          and (loc.get("col_start"), loc.get("col_end")) == (1, 2) and "gaps" not in loc, locator=loc)
    s, reqs = run("brief 읽어줘", [{"tool": "get_outline", "args": {"doc_id": att}}, {"text": "읽음"}])
    p = (tool_payloads(reqs) or [{}])[0]
    check("attachment document tool result carries the common fields",
          p.get("document_id") == att and p.get("revision") == 1 and p.get("reader_status") in ("ok", "partial")
          and p.get("error_code") is None, payload=str(p)[:400])
    check("model doc_id is kept (no overwrite)", any(att in json.dumps(t.get("arguments")) for t in s["traces"]),
          traces=[(t["tool_name"], t.get("arguments")) for t in s["traces"]])

    # §7.2 tool failure shape: detached attachment mid-run
    detach = lambda: c.patch(f"/conversations/{conv}/attachments/{att}", json={"lifecycle": "detached"}).raise_for_status()
    s, reqs = run("brief", [{"tool": "get_outline", "args": {"doc_id": att, "limit": 7}, "before": detach}, {"text": "끝"}])
    p = (tool_payloads(reqs) or [{}])[-1]
    check("tool failure = {code, retryable, context.reason, document_id}",
          p.get("code") == "stale_reference" and p.get("retryable") is False
          and (p.get("context") or {}).get("reason") == "attachment_detached" and (p.get("context") or {}).get("document_id") == att,
          payload=str(p)[:400])
    c.patch(f"/conversations/{conv}/attachments/{att}", json={"lifecycle": "active"}).raise_for_status()

    # §9 F01
    s, reqs = run("plan.md 내용이 뭐야?", [{"text": "어떤 파일인지 선택해 주세요"}])
    sys_text = "\n".join(m.get("content") or "" for q in reqs[:1] for m in q["messages"] if m.get("role") == "system")
    check("named but unselected file: no system read, hint only", s["traces"] == [] and len(reqs) == 1
          and fid in sys_text and "U24-PLAN" not in json.dumps(reqs, ensure_ascii=False), traces=s["traces"], requests=len(reqs))
    s, reqs = run("요약", [{"text": "읽지 않은 초안"}] * 3, refs=[fid])
    notes = [m.get("content") for q in reqs[1:] for m in q["messages"] if m.get("role") == "system" and "아직 읽지 않은" in (m.get("content") or "")]
    check("unread explicit ref: notes only, no system tool call, bounded by the limit",
          s["traces"] == [] and len(reqs) == 3 and len(notes) >= 1 and "enrich-" not in json.dumps(reqs),
          status=s["status"], requests=len(reqs), notes=len(notes))
    check("body never reached the model without a model read", "U24-PLAN" not in json.dumps(reqs, ensure_ascii=False))
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    gw.shutdown()
summary = {"unit": "U2.4", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "gateway": "scripted stub (no provider)", "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
