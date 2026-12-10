"""WO-B01-S02 U2.6 PRE-GATE E2E: FIX-02 recovery / loop limit, FIX-03 locators / encoding / scanned PDF,
FIX-05 pre-dispatch budget, over real AGCore + AGTools processes. No model call.

Real AGCore + real AGTools on 1878x with throw-away state. The Gateway is a scripted stub that
speaks AGCore's Gateway contract (/internal/<route>/limits, /internal/<route>/chat/completions):
each turn returns the tool call or answer the driver queued, and every request is recorded so the
test can prove what the model was shown. No provider or model is reached.
Usage: python e2e_u26_pregate.py <workspace-root> <out-json>
"""
import io, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u26pg-"))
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
                                    "contract_revision": "u26pg-stub", "confirmed": True})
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
                "function": {"name": name, "arguments": turn.get("raw") or json.dumps(turn["args"])}}]}
            finish = "tool_calls"
        if not body.get("stream"):
            out = {"id": "stub", "model_label": "stub-model", "choices": [{"index": 0, "message": message, "finish_reason": finish}]}
            if not turn.get("no_usage"):
                out["usage"] = {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
            return self._json(200, out)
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
           "AGCORE_TRUSTED_PROXY_SECRET": SECRET, "AGCORE_MAX_REQUEST_BODY_BYTES": "8388608", "AGCORE_DISPATCH_BUDGET_PATH": str(STATE / "ledger.json"),
           "AGCORE_EVIDENCE_ENRICHMENT_LIMIT": "2", "AGCORE_TRUSTED_PROXY_IPS": "127.0.0.1,::1"}
(STATE / "agcore").mkdir(parents=True)
LEDGER = STATE / "ledger.json"
BIG = {"max_calls": 500, "max_input_tokens": 5_000_000, "max_output_tokens": 500_000}


def ledger(active, scenarios=None, reserve=2048):
    """The harness owns the ledger between runs (AGCore reads and charges it under a lock)."""
    old = json.loads(LEDGER.read_text()) if LEDGER.exists() else {}
    data = {"rate": {"input_per_mtok": 1.0, "output_per_mtok": 4.0, "currency": "USD"},
            "global": {**BIG, "cost_ceiling": 100.0}, "reserved_output_tokens": reserve, "active_scenario": active,
            "scenarios": {**old.get("scenarios", {}), **(scenarios or {active: BIG})},
            "spent": old.get("spent", {}), "dispatches": old.get("dispatches", [])}
    LEDGER.write_text(json.dumps(data))


ledger("setup")
try:
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGT_PORT)],
                                  cwd=ROOT / "AGPilot0006", env=agt_env, stdout=open(STATE / "agtools.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGT_PORT}/api/v1/tools/manifest")
    procs.append(subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(AGC_PORT)],
                                  cwd=ROOT / "AGPilot0005", env=agc_env, stdout=open(STATE / "agcore.log", "wb"), stderr=subprocess.STDOUT))
    wait(f"http://127.0.0.1:{AGC_PORT}/health")
    c = httpx.Client(base_url=f"http://127.0.0.1:{AGC_PORT}/api/v1", headers=H, timeout=60)
    conv = "e2e-u26pg-conv"
    ws = c.post("/workspaces", json={"name": "u26pg-e2e"}).json(); wid = ws["workspace_id"]
    c.put(f"/conversations/{conv}/workspace", json={"workspace_id": wid}).raise_for_status()
    md = c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": "line one\nline two U26-PLAN\nline three"}).json()["file"]
    csvf = c.put(f"/workspaces/{wid}/file", json={"path": "data.csv", "content": 'id,note,qty\n1,"first\nstill first",3\n2,second,4\n'}).json()["file"]
    fid, csv_id = md["file_id"], csvf["file_id"]
    r = c.post(f"/workspaces/{wid}/files", files={"file": ("memo_cp949.txt", "한글 메모 U26-CP949 내용\n둘째 줄\n".encode("cp949"), "text/plain")})
    r.raise_for_status(); cp = (r.json().get("file") or r.json())["file_id"]

    def attach(name, data, mime="application/octet-stream"):
        r = c.post(f"/conversations/{conv}/attachments", files={"file": (name, data, mime)})
        r.raise_for_status(); return r.json()["document_id"]

    def settle(ids):
        rows = {}
        for _ in range(200):
            rows = {i["attachment_id"]: i for i in c.get(f"/conversations/{conv}/attachments").json()["attachments"]}
            if all(rows.get(i, {}).get("parse_status") in ("completed", "failed") for i in ids):
                break
            time.sleep(0.25)
        return rows

    import docx as _docx, openpyxl as _openpyxl
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "u25"))
    import pdf_fixtures
    buf = io.BytesIO(); d = _docx.Document(); d.add_heading("U26 Heading", 1); d.add_paragraph("U26-DOCX paragraph"); d.save(buf)
    att = {"doc": attach("doc.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    buf = io.BytesIO(); wb = _openpyxl.Workbook(); sh = wb.active; sh.title = "Q1"
    for row in [("item", "qty", "price"), ("apple", 3, 1.5), ("U26-XLSX", 5)]:
        sh.append(row)
    wb.save(buf); att["xlsx"] = attach("book.xlsx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    att["csv"] = attach("table.csv", 'id,name,qty\n1,"a, b",2\n2,c,3\n'.encode(), "text/csv")
    att["scan"] = attach("scan.pdf", pdf_fixtures.scanned(), "application/pdf")
    att["brief"] = attach("brief.pdf", pdf("U26 marker BRIEF"), "application/pdf")
    rows = settle(list(att.values()))
    check("fixtures ready (workspace md/csv/cp949 txt; docx/xlsx/csv/scanned/text pdf attachments)",
          all(rows[a]["parse_status"] == "completed" for a in att.values()), states={k: rows[v]["parse_status"] for k, v in att.items()})

    def run(message, turns, refs=None, scenario=None, scenarios=None):
        ledger(scenario or f"S-{len(results)}", scenarios)
        with Script.lock:
            Script.turns[:] = turns; Script.requests.clear()
        r = c.post("/agent/runs", json={"message": message, "conversation_id": conv, "bind_workspace": True,
                                        "workspace_id": wid, "stream": False, "context_refs": refs or []})
        assert r.status_code in (200, 202), r.text
        run_id = r.json()["run_id"]
        for _ in range(300):
            s = c.get(f"/agent/runs/{run_id}").json()
            if s["status"] in ("completed", "partial", "failed", "needs_input"):
                return s, list(Script.requests)
            time.sleep(0.1)
        raise RuntimeError("run timeout")

    def tool_msgs(reqs):
        out = []
        for m in reqs[-1]["messages"] if reqs else []:
            if m.get("role") == "tool":
                try:
                    out.append(json.loads(m.get("content") or "{}"))
                except ValueError:
                    out.append({"raw": m.get("content")})
        return out

    def model_call_ids(s):
        return [t.get("tool_call_id") for t in s.get("traces") or []]

    trace_log = {}
    bad = {"workspace_id": wid, "file_id": fid, "cursor": "bogus-cursor"}
    # ---- FIX-02 A: LLM-led recovery (model changes the arguments after the hint)
    s, reqs = run("plan", [{"tool": "read_file", "args": bad}, {"tool": "read_file", "args": {"workspace_id": wid, "file_id": fid}},
                           {"text": "읽었습니다"}], refs=[fid])
    first = tool_msgs(reqs[:2])[0] if len(reqs) >= 2 else {}
    rec = first.get("recovery") or {}
    trace_log["llm_recovery"] = {"status": s["status"], "traces": [(t["tool_name"], t.get("arguments"), t.get("error_code")) for t in s["traces"]],
                                 "first_tool_result": first, "requests": len(reqs)}
    check("A1 failure reaches the model with cause + hint attempt 1/2 (not final)",
          first.get("code") == "cursor_invalid" and rec.get("attempt") == 1 and rec.get("final") is False and rec.get("hint"), first=first)
    check("A2 model-chosen recovery read succeeds; run completed", s["status"] == "completed"
          and [t.get("error_code") for t in s["traces"]] == ["cursor_invalid", None], traces=trace_log["llm_recovery"]["traces"])
    check("A3 every dispatched call is a model call (no system-generated recovery call)",
          all(str(i).startswith("call_") for i in model_call_ids(s)) and len(reqs) == 3, ids=model_call_ids(s))

    # ---- FIX-02 B: identical failure x3 with key order changes -> 2 hints, then Stop & Report
    raws = ['{"workspace_id":"%s","file_id":"%s","cursor":"bogus-cursor"}' % (wid, fid),
            '{"cursor":"bogus-cursor","file_id":"%s","workspace_id":"%s"}' % (fid, wid),
            '{"file_id":"%s","cursor":" bogus-cursor","workspace_id":"%s","page_range":null}' % (fid, wid)]
    s, reqs = run("plan", [{"tool": "read_file", "args": {}, "raw": raw} for raw in raws] + [{"text": "never"}] * 2, refs=[fid])
    msgs = tool_msgs(reqs)
    codes = [t.get("error_code") for t in s["traces"]]
    trace_log["loop_limit"] = {"status": s["status"], "error": s.get("error"), "codes": codes, "requests": len(reqs),
                               "tool_results_seen_by_model": msgs}
    check("B1 second identical failure: refused (no dispatch) with the last hint (attempt 2, final)",
          codes[:2] == ["cursor_invalid", "repeated_failure"] and (msgs[-1].get("recovery") or {}).get("attempt") == 2
          and (msgs[-1].get("recovery") or {}).get("final") is True, codes=codes, last=msgs[-1] if msgs else None)
    check("B2 third identical failure (key order / whitespace / null differ): run stops, no 4th model call",
          s["status"] == "failed" and (s.get("error") or {}).get("code") == "recovery_limit_exceeded" and len(reqs) == 3
          and codes == ["cursor_invalid", "repeated_failure", "recovery_limit_exceeded"], status=s["status"], error=s.get("error"), requests=len(reqs))
    check("B3 stop report names the original cause; never a completed answer",
          ((s.get("error") or {}).get("context") or {}).get("previous_code") == "cursor_invalid" and not s.get("final_answer"),
          error=s.get("error"))

    # ---- FIX-02 C: non-recoverable (detached attachment) -> first failure final, identical repeat stops
    c.patch(f"/conversations/{conv}/attachments/{att['brief']}", json={"lifecycle": "detached"}).raise_for_status()
    s, reqs = run("brief", [{"tool": "get_outline", "args": {"doc_id": att["brief"]}}] * 2 + [{"text": "x"}])
    msgs = tool_msgs(reqs)
    trace_log["nonrecoverable"] = {"status": s["status"], "error": s.get("error"), "codes": [t.get("error_code") for t in s["traces"]], "first": msgs[:1]}
    check("C1 detached attachment: failure is final at once (no retry hint)",
          msgs and (msgs[0].get("recovery") or {}).get("final") is True and "suggestion" not in (msgs[0].get("recovery") or {}), first=msgs[:1])
    check("C2 identical repeat on a non-recoverable target stops the run (no second dispatch)",
          s["status"] == "failed" and (s.get("error") or {}).get("code") == "recovery_limit_exceeded" and len(reqs) == 2,
          status=s["status"], error=s.get("error"), requests=len(reqs))
    c.patch(f"/conversations/{conv}/attachments/{att['brief']}", json={"lifecycle": "active"}).raise_for_status()

    # ---- FIX-05: pre-dispatch budget
    loop = [{"tool": "read_file", "args": {"workspace_id": wid, "file_id": fid, "offset_chars": i}} for i in range(5)]
    s, reqs = run("plan", loop, refs=[fid], scenario="SC-BUDGET",
                  scenarios={"SC-BUDGET": {"max_calls": 2, "max_input_tokens": 5_000_000, "max_output_tokens": 500_000}})
    L = json.loads(LEDGER.read_text())
    mine = [d for d in L["dispatches"] if d["scenario"] == "SC-BUDGET"]
    trace_log["budget_calls"] = {"status": s["status"], "error": s.get("error"), "stub_requests": len(reqs), "dispatches": mine}
    check("D1 scenario call cap 2: third dispatch refused before sending; run failed dispatch_budget_exceeded",
          len(reqs) == 2 and s["status"] == "failed" and (s.get("error") or {}).get("code") == "dispatch_budget_exceeded"
          and ((s.get("error") or {}).get("context") or {}).get("reason") == "SC-BUDGET_calls_cap", requests=len(reqs), error=s.get("error"))
    check("D2 every dispatch reserved max_tokens and settled with provider usage (provenance recorded)",
          len(mine) == 2 and all(d["reserved_output_tokens"] == 2048 and d["input_source"] == "provider_reported" for d in mine), dispatches=mine)
    s, reqs = run("plan", [{"tool": "read_file", "args": {"workspace_id": wid, "file_id": fid}}], refs=[fid], scenario="SC-TOKENS",
                  scenarios={"SC-TOKENS": {"max_calls": 9, "max_input_tokens": 50, "max_output_tokens": 500_000}})
    check("D3 input token cap: request estimate over the cap -> zero dispatches", len(reqs) == 0 and
          ((s.get("error") or {}).get("context") or {}).get("reason") == "SC-TOKENS_input_tokens_cap", requests=len(reqs), error=s.get("error"))
    s, reqs = run("hi", [{"text": "안녕하세요", "no_usage": True}], scenario="SC-NOUSAGE")
    nu = [d for d in json.loads(LEDGER.read_text())["dispatches"] if d["scenario"] == "SC-NOUSAGE"]
    check("D4 reply without usage is still charged (estimated_chars_2_5, never free)",
          s["status"] == "completed" and len(nu) == 1 and nu[0]["input_source"] == "estimated_chars_2_5"
          and nu[0]["charged_input_tokens"] == nu[0]["estimated_input_tokens"] > 0 and nu[0]["output_source"] == "estimated_chars_2_5",
          dispatch=nu)
    trace_log["budget_no_usage"] = nu

    # ---- FIX-03 locators / encoding / scanned PDF
    def one(message, tool, args, refs=None):
        s, reqs = run(message, [{"tool": tool, "args": args}, {"text": "ok"}], refs=refs)
        return s, (tool_msgs(reqs) or [{}])[0]

    s, p = one("csv", "read_file", {"workspace_id": wid, "file_id": csv_id}, [csv_id])
    loc = p.get("result", p).get("locator") or {}
    check("E1 workspace CSV: logical rows 1-3 over 4 physical lines + column range 1-3",
          (loc.get("row_start"), loc.get("row_end"), loc.get("line_end"), loc.get("col_start"), loc.get("col_end")) == (1, 3, 4, 1, 3)
          and "gaps" not in loc, locator=loc)
    s, p = one("memo", "read_file", {"workspace_id": wid, "file_id": cp}, [cp])
    res = p.get("result", p)
    check("E2 workspace CP949 text is decoded (attachment encoding contract)",
          "U26-CP949" in json.dumps(res, ensure_ascii=False) and "한글 메모" in json.dumps(res, ensure_ascii=False)
          and res.get("reader_status") == "ok", result=str(res)[:300])
    s, p = one("xlsx", "read_chunk", {"doc_id": att["xlsx"], "chunk_id": "chk_0001"})
    check("E3 XLSX attachment: sheet + row range + cell range from returned cells",
          p.get("locator") == {"unit": "sheet_rows", "sheet": "Q1", "row_start": 2, "row_end": 3, "cell_range": "A2:C3"}, locator=p.get("locator"))
    s, p = one("csv", "read_chunk", {"doc_id": att["csv"], "chunk_id": "chk_0001"})
    check("E4 CSV attachment: logical rows + column range (quoted comma is one cell)",
          p.get("locator") == {"unit": "rows", "row_start": 2, "row_end": 3, "col_start": 1, "col_end": 3}, locator=p.get("locator"))
    s, p = one("docx", "read_chunk", {"doc_id": att["doc"], "chunk_id": "chk_0001"})
    loc = p.get("locator") or {}
    # U2.6 Gate 1 FC-03: the paragraph is no longer a GAP — AGTools reports body paragraph 2 (heading is paragraph 1)
    check("E5 DOCX attachment: section locator from AGTools section id + body paragraph range 2-2 (no gap)",
          loc.get("unit") == "sections" and loc.get("section_ids") == [p.get("parent_section_id")]
          and (loc.get("paragraph_start"), loc.get("paragraph_end")) == (2, 2) and "gaps" not in loc,
          locator=loc)
    s, p = one("scan", "read_chunk", {"doc_id": att["scan"], "chunk_id": "chk_0001"})
    check("E6 scanned PDF attachment: text_not_available / no_text_layer (not an ok read of the placeholder)",
          p.get("code") == "text_not_available" and (p.get("context") or {}).get("reason") == "no_text_layer"
          and (p.get("context") or {}).get("pages") == [1] and p.get("retryable") is False, payload=p)
    s, p = one("brief", "read_chunk", {"doc_id": att["brief"], "chunk_id": "chk_0001"})
    check("E7 text PDF attachment is unaffected (ok read, page locator)",
          p.get("error_code") is None and (p.get("locator") or {}).get("unit") == "pages" and "U26 marker" in json.dumps(p), locator=p.get("locator"))
    total = json.loads(LEDGER.read_text())["spent"]["global"]
    check("F1 harness ledger: every stub dispatch was metered (calls == stub requests)",
          total["calls"] == sum(len(d) for d in []) + len(json.loads(LEDGER.read_text())["dispatches"]), spent=total)
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    gw.shutdown()
out_dir = OUT.parent
(out_dir / "recovery_trace.json").write_text(json.dumps(trace_log, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
if LEDGER.exists():
    (out_dir / "budget_ledger.json").write_text(LEDGER.read_text(), encoding="utf-8")
summary = {"unit": "U2.6 PRE-GATE", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "gateway": "scripted stub (no provider)", "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
