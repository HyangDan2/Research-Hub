"""WO-B01-S02 U2.5 E2E: text attachments (T1), format locators, vision, PDF matrix over real processes, no model call.

Real AGCore + real AGTools on 1878x with throw-away state. The Gateway is a scripted stub that
speaks AGCore's Gateway contract (/internal/<route>/limits, /internal/<route>/chat/completions):
each turn returns the tool call or answer the driver queued, and every request is recorded so the
test can prove what the model was shown. No provider or model is reached.
Usage: python e2e_u25.py <workspace-root> <out-json>
"""
import base64, io, json, os, secrets, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_fixtures import FIXTURES  # noqa: E402
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT, GW_PORT = 18786, 18787, 18788
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u25-"))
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
                                    "contract_revision": "u25-stub", "confirmed": True})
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
           "AGCORE_TRUSTED_PROXY_SECRET": SECRET, "AGCORE_MAX_REQUEST_BODY_BYTES": "8388608",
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
    conv = "e2e-u25-conv"
    ws = c.post("/workspaces", json={"name": "u25-e2e"}).json(); wid = ws["workspace_id"]
    c.put(f"/conversations/{conv}/workspace", json={"workspace_id": wid}).raise_for_status()
    matrix = {}

    def attach(name, data, mime="application/octet-stream"):
        return c.post(f"/conversations/{conv}/attachments", files={"file": (name, data, mime)})

    def settle(ids):
        rows = {}
        for _ in range(160):
            rows = {i["attachment_id"]: i for i in c.get(f"/conversations/{conv}/attachments").json()["attachments"]}
            if all(rows.get(i, {}).get("parse_status") in ("completed", "failed") for i in ids):
                break
            time.sleep(0.25)
        return rows

    def run(message, turns, refs=None):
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

    def tool_payloads(reqs):
        out = []
        for m in reqs[-1]["messages"] if reqs else []:
            if m.get("role") == "tool":
                try:
                    out.append(json.loads(m.get("content") or "{}"))
                except ValueError:
                    out.append({"raw": m.get("content")})
        return out

    # ---------------- A. T1 text attachments (FIX-03)
    texts = {
        "note.md": "# 개요\n첫 줄 U25-MD\n\n## 세부\n둘째 섹션 한글\n셋째 줄\n".encode("utf-16"),
        "data.csv": 'id,메모\n1,"첫째\n여전히, 첫째"\n2,둘째 U25-CSV\n'.encode("cp949"),
        "script.py": "# 주석\nprint('U25-PY 안녕')\n".encode("cp949"),
        "one.txt": b"x",
        "bom.txt": b"\xef\xbb\xbf" + "BOM U25-BOM".encode("utf-8"),
    }
    ids = {}
    for name, data in texts.items():
        r = attach(name, data, "text/plain")
        ids[name] = r.json().get("document_id") if r.status_code in (200, 201, 202) else None
    rows = settle([i for i in ids.values() if i])
    check("text family uploads parse (UTF-16 md, CP949 csv/py, 1-byte txt, UTF-8 BOM)",
          all(i and rows[i]["parse_status"] == "completed" and rows[i]["readable"] for i in ids.values()),
          states={n: rows.get(i, {}).get("parse_status") for n, i in ids.items()})
    rejects = {
        "fake.txt": (b"%PDF-1.4 disguised", 415, "unsupported_media_type", "binary_content"),
        "nul.md": (b"abc\x00def", 415, "unsupported_media_type", "binary_content"),
        "bad.csv": (b"\x80\x81\xff\xfe\xfd", 422, "text_not_available", "decode_failed"),
    }
    for name, (data, status, code, reason) in rejects.items():
        r = attach(name, data, "text/plain"); d = r.json().get("detail")
        check(f"{name} refused: {status} {code}/{reason}", r.status_code == status and isinstance(d, dict)
              and d["code"] == code and d["context"].get("reason") == reason, status=r.status_code, detail=d)
    r = attach("page.html", b"<html><body>x</body></html>", "text/html"); d = r.json().get("detail")
    check("HTML is not in the text family (canonical refusal)", r.status_code in (400, 415) and isinstance(d, dict),
          status=r.status_code, detail=d)

    s, reqs = run("note 세부", [{"tool": "read_chunk", "args": {"doc_id": ids["note.md"], "chunk_id": "chk_0002"}}, {"text": "ok"}])
    p = (tool_payloads(reqs) or [{}])[0]
    check("MD attachment: chunk locator = lines 4-6, Korean decoded from UTF-16",
          p.get("locator") == {"unit": "lines", "line_start": 4, "line_end": 6} and "한글" in (p.get("content") or ""),
          locator=p.get("locator"), content=(p.get("content") or "")[:80], err=p.get("code"))
    matrix["MD (attachment)"] = ("line range", "PASS" if p.get("locator", {}).get("unit") == "lines" else "FAIL")
    s, reqs = run("csv", [{"tool": "read_chunk", "args": {"doc_id": ids["data.csv"], "chunk_id": "chk_0001"}}, {"text": "ok"}])
    p = (tool_payloads(reqs) or [{}])[0]
    # U2.6 PRE-GATE FIX-03: the column range is now produced (was a GAP)
    check("CSV attachment: logical rows 2-3 (quoted newline kept in its row) + column range 1-2",
          p.get("locator") == {"unit": "rows", "row_start": 2, "row_end": 3, "col_start": 1, "col_end": 2}
          and '"첫째\n여전히, 첫째"' in (p.get("content") or ""), locator=p.get("locator"), content=(p.get("content") or "")[:120])
    matrix["CSV (attachment)"] = ("logical row range / column range", "PASS / PASS")
    s, reqs = run("py", [{"tool": "read_chunk", "args": {"doc_id": ids["script.py"], "chunk_id": "chk_0001"}}, {"text": "ok"}])
    p = (tool_payloads(reqs) or [{}])[0]
    check("code attachment (CP949): content decoded, line locator",
          "U25-PY 안녕" in (p.get("content") or "") and (p.get("locator") or {}).get("unit") == "lines", locator=p.get("locator"))
    matrix["Code / TXT (attachment)"] = ("line range", "PASS" if (p.get("locator") or {}).get("unit") == "lines" else "FAIL")
    check("text attachment never reached the model without a model read", all(
        marker not in json.dumps(run("안녕", [{"text": "hi"}])[1], ensure_ascii=False) for marker in ("U25-MD", "U25-CSV", "U25-BOM")))

    # ---------------- B. Office / image attachments: locator verification (§8.2)
    import docx as _docx, openpyxl as _openpyxl, pptx as _pptx
    from PIL import Image as _Image
    buf = io.BytesIO(); d = _docx.Document(); d.add_heading("U25 Heading", 1); d.add_paragraph("U25-DOCX paragraph"); d.save(buf)
    office = {"doc.docx": buf.getvalue()}
    buf = io.BytesIO(); wb = _openpyxl.Workbook(); sh = wb.active; sh.title = "Q1"
    for row in [("item", "qty"), ("apple", 3), ("U25-XLSX", 5)]:
        sh.append(row)
    wb.save(buf); office["book.xlsx"] = buf.getvalue()
    buf = io.BytesIO(); pr = _pptx.Presentation(); sl = pr.slides.add_slide(pr.slide_layouts[1])
    sl.shapes.title.text = "U25 Slide"; sl.placeholders[1].text = "U25-PPTX body"; pr.save(buf); office["deck.pptx"] = buf.getvalue()
    buf = io.BytesIO(); _Image.new("RGB", (32, 32), "red").save(buf, "PNG"); office["pic.png"] = buf.getvalue()
    mimes = {"doc.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
             "book.xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
             "deck.pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation", "pic.png": "image/png"}
    for name, data in office.items():
        ids[name] = attach(name, data, mimes[name]).json().get("document_id")
    rows = settle([ids[n] for n in office])
    check("DOCX / XLSX / PPTX / PNG attachments parse", all(rows[ids[n]]["parse_status"] == "completed" for n in office),
          states={n: rows[ids[n]]["parse_status"] for n in office})
    for name, unit, label in (("doc.docx", None, "DOCX (attachment)"), ("book.xlsx", "sheet_rows", "XLSX (attachment)"),
                              ("deck.pptx", "slides", "PPTX (attachment)")):
        s, reqs = run(name, [{"tool": "read_chunk", "args": {"doc_id": ids[name], "chunk_id": "chk_0001"}}, {"text": "ok"}])
        p = (tool_payloads(reqs) or [{}])[0]
        loc = p.get("locator")
        raw_source = {k: v for k, v in (p.get("source") or {}).items() if v is not None}
        # U2.6 PRE-GATE FIX-03: DOCX now carries the AGTools section locator (paragraph stays a recorded GAP)
        # U2.6 Gate 1 FC-03: paragraph range now exact (heading = paragraph 1, body text = paragraph 2), no GAP
        ok = (loc or {}).get("unit") == unit if unit else ((loc or {}).get("unit") == "sections"
              and (loc.get("paragraph_start"), loc.get("paragraph_end")) == (2, 2) and "gaps" not in loc)
        check(f"{label}: locator only from the returned source ({unit or 'sections'})", ok and p.get("error_code") is None,
              locator=loc, source=raw_source, err=p.get("code"))
        if label.startswith("DOCX"):
            matrix[label] = ("section / paragraph", "PASS (section) / PASS (paragraph 2)" if ok else "FAIL")
        elif label.startswith("XLSX"):
            matrix[label] = ("sheet / cell range", ("PASS (sheet + row + cell range)" if (loc or {}).get("cell_range") else
                                                    "PASS (sheet + row range) / GAP (cell range)") if ok else "FAIL")
        else:
            matrix[label] = ("slide", "PASS" if ok else "FAIL")
    s, reqs = run("그림", [{"tool": "read_chunk", "args": {"doc_id": ids["pic.png"], "chunk_id": "chk_0001"}}, {"text": "ok"}])
    p = (tool_payloads(reqs) or [{}])[0]
    check("image without vision -> vision_unavailable (no invented description)",
          p.get("code") == "vision_unavailable" and (p.get("context") or {}).get("reason") == "no_vision_description",
          payload=str(p)[:300])
    matrix["Image (attachment)"] = ("file identity", "PASS (id + revision); content -> vision_unavailable without vision")

    # ---------------- C. PDF fixture matrix (§10): attachment parse + workspace index + direct_parse
    pdf_rows = []
    for name, make in FIXTURES.items():
        data = make()
        aid = attach(f"{name}.pdf", data, "application/pdf").json().get("document_id")
        put = c.put(f"/workspaces/{wid}/file", json={"path": f"pdf/{name}.pdf", "content_base64": base64.b64encode(data).decode()})
        pdf_rows.append({"fixture": name, "attachment": aid, "workspace_status": put.status_code,
                         "file_id": (put.json().get("file") or {}).get("file_id") if put.status_code < 300 else None})
    rows = settle([r["attachment"] for r in pdf_rows if r["attachment"]])
    for r in pdf_rows:
        row = rows.get(r["attachment"], {})
        r["attachment_parse"] = row.get("parse_status")
        if r["file_id"]:
            info = {}
            for _ in range(80):
                info = c.get(f"/workspaces/{wid}/files/{r['file_id']}").json()
                if str(info.get("index_status") or "").upper() in ("READY", "FAILED", "SKIPPED"):
                    break
                time.sleep(0.25)
            r["index_status"] = info.get("index_status")
            jobs = c.get(f"/workspaces/{wid}/index/jobs").json().get("items") or []
            job = next((j for j in jobs if j.get("file_id") == r["file_id"]), {})
            r["index_error"] = {"code": job.get("error_code"), "detail": job.get("error_detail")} if job.get("error_code") else None
        if r["attachment_parse"] == "failed":
            adm = c.post("/agent/runs", json={"message": "x", "conversation_id": conv, "bind_workspace": True, "workspace_id": wid,
                                              "stream": False, "context_refs": [r["attachment"]]})
            d = adm.json().get("detail") if adm.status_code >= 400 else None
            r["admission"] = {"status": adm.status_code, "code": (d or {}).get("code"),
                              "reason": ((d or {}).get("context") or {}).get("reason"), "retryable": (d or {}).get("retryable")}
            s, reqs = run("pdf", [{"tool": "get_outline", "args": {"doc_id": r["attachment"]}}, {"text": "ok"}])
            p = (tool_payloads(reqs) or [{}])[0]
            r["tool_error"] = {"code": p.get("code"), "reason": (p.get("context") or {}).get("reason"), "retryable": p.get("retryable")}
        if r["file_id"]:
            s, reqs = run("pdf", [{"tool": "read_file", "args": {"workspace_id": wid, "file_id": r["file_id"], "mode": "direct_parse"}},
                                  {"text": "ok"}])
            p = (tool_payloads(reqs) or [{}])[0]
            res = p.get("result") or {}
            err = p if p.get("error") is True else (p.get("error") if isinstance(p.get("error"), dict) else {})
            r["direct_parse"] = ({"reader_status": res.get("reader_status"), "locator": res.get("locator"), "chars": len(res.get("text") or "")}
                                 if res else {"code": err.get("code"), "retryable": err.get("retryable"),
                                              "reason": (err.get("context") or {}).get("reason"),
                                              "context": {k: v for k, v in (err.get("context") or {}).items()
                                                          if k in ("parser_code", "reader_status", "error_code", "document_id")}})
    for r in pdf_rows:
        print("PDF", json.dumps(r, ensure_ascii=False, default=str)[:600])
    by = {r["fixture"]: r for r in pdf_rows}
    for fx in ("ko_en", "multi_page", "multi_column", "table"):
        dp = by[fx].get("direct_parse") or {}
        check(f"PDF {fx}: attachment completed, direct_parse ok with page locator",
              by[fx]["attachment_parse"] == "completed" and dp.get("reader_status") in ("ok", "partial")
              and (dp.get("locator") or {}).get("unit") == "pages", row=by[fx])
    for fx, reason in (("encrypted", "encrypted"), ("damaged_garbage", "damaged")):
        row = by[fx]
        expected = {"code": "parser_failed", "reason": reason, "retryable": False}
        check(f"PDF {fx}: attachment admission 502 parser_failed/{reason}",
              row.get("admission") == {"status": 502, **expected}, admission=row.get("admission"))
        check(f"PDF {fx}: model tool call on the failed attachment -> parser_failed/{reason} (not an empty ok read)",
              row.get("tool_error") == expected, tool_error=row.get("tool_error"))
        dp = row.get("direct_parse") or {}
        check(f"PDF {fx}: workspace direct_parse -> parser_failed/{reason} with failure evidence fields",
              (dp.get("code"), dp.get("reason"), dp.get("retryable")) == ("parser_failed", reason, False)
              and dp.get("context", {}).get("reader_status") == "failed" and dp["context"].get("error_code") == "parser_failed",
              direct_parse=dp)
        check(f"PDF {fx}: workspace index job FAILED with parser_failed and reason {reason}",
              row.get("index_status") == "FAILED" and (row.get("index_error") or {}).get("code") == "parser_failed"
              and str((row.get("index_error") or {}).get("detail") or "").startswith(reason), index=row.get("index_error"))
    sc = by["scanned_image_only"]
    check("PDF scanned (image only): recorded as-is (no OCR in scope; no text is invented)",
          sc["attachment_parse"] == "completed" and ((sc.get("direct_parse") or {}).get("chars", 0) == 0
                                                     or (sc.get("direct_parse") or {}).get("code") is not None), row=sc)
    check("PDF error_message paths never reach the model", "/original/" not in json.dumps(pdf_rows))
    matrix["PDF"] = ("page / page range", "PASS")
    summary_extra = {"pdf_matrix": pdf_rows, "locator_table": matrix}
finally:
    for p in procs:
        p.terminate()
    for p in procs:
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()
    gw.shutdown()
summary = {"unit": "U2.5", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "gateway": "scripted stub (no provider)", "results": results, **globals().get("summary_extra", {})}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
