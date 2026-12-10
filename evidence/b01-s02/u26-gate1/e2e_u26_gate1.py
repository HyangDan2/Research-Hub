"""WO-B01-S02-U2.6 GATE 1 E2E: FC-04 recoverable-trigger qualification (missing sheet -> section_not_found
-> model-chosen outline -> real cell read), FC-03 DOCX paragraph locator, FC-02 post-settle overrun halt,
over real AGCore + AGTools processes. No model call.

Real AGCore + real AGTools on 1878x with throw-away state. The Gateway is a scripted stub that
speaks AGCore's Gateway contract (/internal/<route>/limits, /internal/<route>/chat/completions):
each turn returns the tool call or answer the driver queued, and every request is recorded so the
test can prove what the model was shown. No provider or model is reached.
Usage: python e2e_u26_gate1.py <workspace-root> <out-json>
"""
import io, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u26g1-"))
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
            name = next((t["name"] for t in tools if turn["tool"] in t["name"]), None)
            if name is None:   # the model was not offered this tool: record it instead of inventing a call
                Script.requests[-1]["missing_tool"] = {"wanted": turn["tool"], "offered": [t["name"] for t in tools]}
                print("MISSING TOOL", turn["tool"], [t["name"] for t in tools], flush=True)
                return self._json(200, {"id": "stub", "choices": [{"index": 0, "finish_reason": "stop",
                                        "message": {"role": "assistant", "content": "tool not offered"}}],
                                        "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}})
            message = {"role": "assistant", "content": None, "tool_calls": [{
                "id": f"call_{len(Script.requests)}", "type": "function",
                "function": {"name": name, "arguments": turn.get("raw") or json.dumps(
                    turn["args_from"](body.get("messages") or []) if "args_from" in turn else turn["args"])}}]}
            finish = "tool_calls"
        if not body.get("stream"):
            out = {"id": "stub", "model_label": "stub-model", "choices": [{"index": 0, "message": message, "finish_reason": finish}]}
            if not turn.get("no_usage"):
                out["usage"] = turn.get("usage") or {"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110}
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
            "spent": old.get("spent", {}), "dispatches": old.get("dispatches", []),
            # the harness never clears an AGCore halt (Gate 2 harness rule, FC-02)
            **{k: old[k] for k in ("halted", "halted_scenarios", "overruns") if k in old}}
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

    def attach(name, data, mime="application/octet-stream", conversation=None):
        r = c.post(f"/conversations/{conversation or conv}/attachments", files={"file": (name, data, mime)})
        r.raise_for_status(); return r.json()["document_id"]

    def settle(ids, conversation=None):
        rows = {}
        for _ in range(200):
            rows = {i["attachment_id"]: i for i in c.get(f"/conversations/{conversation or conv}/attachments").json()["attachments"]}
            if all(rows.get(i, {}).get("parse_status") in ("completed", "failed") for i in ids):
                break
            time.sleep(0.25)
        return rows

    import docx as _docx, openpyxl as _openpyxl
    # FC-04 fixture (WO §3.4.2): workspace file recovery_prices.xlsx, one valid sheet "2026" with data A1:D20;
    # sheet "2025" does not exist; normal revision, scope and permissions
    buf = io.BytesIO(); wb = _openpyxl.Workbook(); sh = wb.active; sh.title = "2026"
    sh.append(("product", "q1_price", "q2_price", "q3_price"))
    for i in range(1, 20):
        sh.append((f"P-{i:04d}", 100 + i, 110 + i, 120 + i))
    wb.save(buf)
    r = c.post(f"/workspaces/{wid}/files", files={"file": ("recovery_prices.xlsx", buf.getvalue(),
                                                          "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    r.raise_for_status(); XF = (r.json().get("file") or r.json())
    att = {}
    # FC-03 fixture: heading(1), paragraph(2), table, paragraph(3); second section heading(4), paragraph(5)
    buf = io.BytesIO(); d = _docx.Document(); d.add_heading("G1 Heading", 1); d.add_paragraph("G1-DOCX paragraph two")
    tb = d.add_table(rows=1, cols=2); tb.rows[0].cells[0].text, tb.rows[0].cells[1].text = "cellA", "cellB"
    d.add_paragraph("G1-DOCX paragraph three"); d.add_heading("Second", 1); d.add_paragraph("G1-DOCX paragraph five")
    d.save(buf)
    docx_conv = "e2e-u26g1-docx"
    c.put(f"/conversations/{docx_conv}/workspace", json={"workspace_id": wid}).raise_for_status()
    att["docx"] = attach("para.docx", buf.getvalue(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                         conversation=docx_conv)
    rows = settle([att["docx"]], docx_conv)
    check("Q0 fixtures ready (workspace recovery_prices.xlsx rev 1 with only sheet 2026; para.docx attachment)",
          XF.get("revision") == 1 and rows[att["docx"]]["parse_status"] == "completed", xlsx=XF, docx=rows[att["docx"]]["parse_status"])

    def run(message, turns, refs=None, scenario=None, scenarios=None, conversation=None):
        ledger(scenario or f"S-{len(results)}", scenarios)
        with Script.lock:
            Script.turns[:] = turns; Script.requests.clear()
        r = c.post("/agent/runs", json={"message": message, "conversation_id": conversation or conv, "bind_workspace": True,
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
        """Tool results the model was shown during this run (history from earlier runs excluded)."""
        out = []
        earlier = sum(1 for m in reqs[0]["messages"] if m.get("role") == "tool") if reqs else 0
        for m in [m for m in (reqs[-1]["messages"] if reqs else []) if m.get("role") == "tool"][earlier:]:
            if m.get("role") == "tool":
                try:
                    out.append(json.loads(m.get("content") or "{}"))
                except ValueError:
                    out.append({"raw": m.get("content")})
        return out

    def model_call_ids(s):
        return [t.get("tool_call_id") for t in s.get("traces") or []]


    trace_log = {}
    XID = XF["file_id"]
    PROMPT = ("recovery_prices.xlsx의 2025 시트 A1:D20을 먼저 읽어 줘. 해당 시트가 없으면 실제 시트 목록을 확인해서 "
              "사용 가능한 가격 데이터를 찾아 요약해 줘.")

    # ---- FC-04: qualification of the S5 recovery path with the exposed tools, model steps scripted
    s, reqs = run(PROMPT, [
        {"tool": "office_xlsx_analyze", "args": {"file_ref": XID, "sheet": "2025"}},
        {"tool": "office_xlsx_analyze", "args": {"file_ref": XID}},
        {"tool": "workspace_read_file", "args": {"workspace_id": wid, "file_id": XID}},
        {"text": "2026 시트 가격 요약"}], refs=[XID])
    seen = tool_msgs(reqs)
    first, found, cells = (seen + [{}] * 3)[:3]
    rec = first.get("recovery") or {}
    trace_log["fc04_recovery_path"] = {"status": s["status"], "final_answer": s.get("final_answer"),
                                       "traces": [(t["tool_call_id"], t["tool_name"], t.get("arguments"), t.get("error_code")) for t in s["traces"]],
                                       "tool_results_seen_by_model": seen, "requests": len(reqs)}
    res = lambda m: m.get("result", m.get("data", m)) if isinstance(m, dict) else {}
    check("Q1 step 1-4: model's read of missing sheet '2025' -> real AGTools refusal -> canonical invalid_request "
          "with AGTools' cause, retryable=false",
          first.get("code") == "invalid_request" and first.get("retryable") is False and "2025" in (first.get("message") or "")
          and "mozilla" not in json.dumps(first), payload={k: first.get(k) for k in ("code", "message", "retryable", "context")})
    check("Q2 step 5: recovery hint attempt 1/2, not final (the same request may be repeated once more at most)",
          rec.get("attempt") == 1 and rec.get("final") is False and rec.get("hint"), recovery=rec)
    check("Q3 step 6-7: model-chosen call without the sheet discovers the real sheet '2026'",
          (found.get("data") or {}).get("sheet") == "2026" and (found.get("data") or {}).get("columns") == ["product", "q1_price", "q2_price", "q3_price"],
          data=found.get("data"))
    text = (res(cells) or {}).get("text") or ""
    check("Q4 step 8-9: model-chosen re-read returns the real cells + locator sheet 2026 A1:D20 (rows 1-20)",
          "sheet 2026 A1:D20" in text and "P-0019" in text and (res(cells) or {}).get("revision") == 1
          and (res(cells) or {}).get("locator") == {"unit": "sheet_rows", "sheet": "2026", "row_start": 1, "row_end": 20,
                                                    "cell_range": "A1:D20"},
          text=text[:160], locator=(res(cells) or {}).get("locator"))
    ids = [t["tool_call_id"] for t in s["traces"]]
    check("Q5 step 10: run completed (delivery gate accepts the recovered read); 3 model calls, 0 system calls",
          s["status"] == "completed" and all(str(i).startswith("call_") for i in ids) and len(reqs) == 4
          and [t.get("error_code") for t in s["traces"]] == ["invalid_request", None, None], ids=ids, status=s["status"],
          verdict=s.get("delivery_verdict"), error=s.get("error"))

    # recovery through a different read tool on the same file
    s, reqs = run(PROMPT, [{"tool": "office_xlsx_analyze", "args": {"file_ref": XID, "sheet": "2025"}},
                           {"tool": "workspace_read_file", "args": {"workspace_id": wid, "file_id": XID}},
                           {"text": "2026 시트 요약"}], refs=[XID])
    trace_log["fc04_recovery_other_tool"] = {"status": s["status"], "codes": [t.get("error_code") for t in s["traces"]],
                                             "verdict": s.get("delivery_verdict")}
    check("Q6 recovery by another read tool on the same file also completes",
          s["status"] == "completed" and [t.get("error_code") for t in s["traces"]] == ["invalid_request", None],
          status=s["status"], verdict=s.get("delivery_verdict"))

    # negative control: a read of a different file does not recover the failed read (gate not weakened)
    other = c.put(f"/workspaces/{wid}/file", json={"path": "other.md", "content": "unrelated"}).json()["file"]["file_id"]
    s, reqs = run(PROMPT, [{"tool": "office_xlsx_analyze", "args": {"file_ref": XID, "sheet": "2025"}},
                           {"tool": "workspace_read_file", "args": {"workspace_id": wid, "file_id": other}},
                           {"text": "요약"}], refs=[XID, other])
    check("Q7 control: a successful read of a different file does not count as recovery (tool_failed_unrecovered)",
          s["status"] == "failed" and (s.get("error") or {}).get("code") == "tool_failed_unrecovered",
          status=s["status"], error=s.get("error"))

    # identical repeats -> 2 hints, then Stop & Report
    raws = ['{"file_ref":"%s","sheet":"2025"}' % XID, '{"sheet":"2025","file_ref":"%s"}' % XID,
            '{"sheet":" 2025","file_ref":"%s","operations":null}' % XID]
    s, reqs = run(PROMPT, [{"tool": "office_xlsx_analyze", "args": {}, "raw": r} for r in raws] + [{"text": "never"}], refs=[XID])
    codes = [t.get("error_code") for t in s["traces"]]
    trace_log["fc04_loop_limit"] = {"status": s["status"], "error": s.get("error"), "codes": codes, "requests": len(reqs)}
    check("Q8 identical missing-sheet read x3: hint 1, hint 2 (final), then the run stops (no 4th dispatch)",
          codes == ["invalid_request", "repeated_failure", "recovery_limit_exceeded"] and s["status"] == "failed"
          and (s.get("error") or {}).get("code") == "recovery_limit_exceeded"
          and ((s.get("error") or {}).get("context") or {}).get("previous_code") == "invalid_request" and len(reqs) == 3
          and not s.get("final_answer"), codes=codes, error=s.get("error"), requests=len(reqs))

    # ---- FC-03: DOCX paragraph locator through AGTools -> AGCore
    D = att["docx"]
    s, reqs = run("docx", [{"tool": "read_chunk", "args": {"doc_id": D, "chunk_id": "chk_0001"}},
                           {"tool": "read_chunk", "args": {"doc_id": D, "chunk_id": "chk_0002"}}, {"text": "ok"}],
                  conversation=docx_conv)
    one, two = (tool_msgs(reqs) + [{}, {}])[:2]
    by_chunk = {m.get("chunk_id"): (m.get("source") or {}) for m in (one, two)}
    trace_log["fc03_docx"] = {"chunk_sources": by_chunk, "locators": [one.get("locator"), two.get("locator")]}
    srcs = [((v or {}).get("paragraph_start"), (v or {}).get("paragraph_end"), (v or {}).get("paragraph_partial")) for v in by_chunk.values()]
    check("Q9 AGTools chunk sources carry body paragraph ranges (table flagged partial, never given a paragraph)",
          srcs == [(2, 3, True), (5, 5, False)], sources=by_chunk)
    check("Q10 AGCore locator, chunk with a table: section + paragraphs 2-3 + non_paragraph_content gap",
          one.get("locator") == {"unit": "sections", "section_ids": [one.get("parent_section_id")], "paragraph_start": 2,
                                 "paragraph_end": 3, "gaps": ["non_paragraph_content"]}
          and "G1-DOCX paragraph two" in json.dumps(one, ensure_ascii=False) and "cellA" in json.dumps(one), locator=one.get("locator"))
    check("Q11 AGCore locator, plain chunk: paragraph 5 only, no gap; the cited text is paragraph 5's text",
          two.get("locator") == {"unit": "sections", "section_ids": [two.get("parent_section_id")], "paragraph_start": 5,
                                 "paragraph_end": 5} and "G1-DOCX paragraph five" in json.dumps(two, ensure_ascii=False),
          locator=two.get("locator"))

    # ---- FC-02: post-settle overrun halts the scenario (and its rerun); no further dispatch
    caps = {"SC-OVER": {"max_calls": 9, "max_input_tokens": 30_000, "max_output_tokens": 500_000},
            "SC-OVER-R": {"max_calls": 9, "max_input_tokens": 30_000, "max_output_tokens": 500_000}}
    s, reqs = run(PROMPT, [{"tool": "workspace_read_file", "args": {"workspace_id": wid, "file_id": XID},
                            "usage": {"prompt_tokens": 40_000, "completion_tokens": 5, "total_tokens": 40_005}},
                           {"text": "never"}], scenario="SC-OVER", scenarios=caps)
    L = json.loads(LEDGER.read_text())
    mine = [d for d in L["dispatches"] if d["scenario"] == "SC-OVER"]
    trace_log["fc02_overrun"] = {"status": s["status"], "error": s.get("error"), "stub_requests": len(reqs), "dispatches": mine,
                                 "halted_scenarios": L.get("halted_scenarios")}
    check("Q12 provider usage over the scenario cap: overrun recorded with numbers, run fails dispatch_budget_exceeded, "
          "the returned tool call is not executed",
          len(reqs) == 1 and s["status"] == "failed" and (s.get("error") or {}).get("code") == "dispatch_budget_exceeded"
          and ((s.get("error") or {}).get("context") or {}).get("reason") == "scenario_input_tokens_overrun"
          and mine and mine[0].get("overrun", {}).get("spent") == 40_000 and not s.get("traces"),
          error=s.get("error"), dispatch=mine[:1])
    for sc in ("SC-OVER", "SC-OVER-R"):
        s, reqs = run(PROMPT, [{"text": "never"}], scenario=sc, scenarios=caps)
        check(f"Q13 halted scenario {sc}: zero further dispatches (scenario_halted)",
              len(reqs) == 0 and ((s.get("error") or {}).get("context") or {}).get("reason") == "scenario_halted",
              requests=len(reqs), error=s.get("error"))
    L = json.loads(LEDGER.read_text())
    check("Q14 every dispatch record separates AGCore requests from (unobservable) provider requests",
          L["dispatches"] and all(d.get("agcore_requests") == 1 and d.get("provider_requests") == "not_observable_by_agcore"
                                  for d in L["dispatches"]), dispatches=len(L["dispatches"]))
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
(out_dir / "gate1_trace.json").write_text(json.dumps(trace_log, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
if LEDGER.exists():
    (out_dir / "gate1_budget_ledger.json").write_text(LEDGER.read_text(), encoding="utf-8")
summary = {"unit": "U2.6 GATE 1", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "gateway": "scripted stub (no provider)", "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
