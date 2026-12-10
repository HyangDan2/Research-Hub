"""HF02-R1 e2e (macOS host). Same 19 checks as HF02, readiness read from AGCore GET /api/v1/agent/status
(component-owned), plus 2 R1 checks. Run on the candidate patched per report §14.4.
Original: HF02 e2e (macOS host): real HDAI stack (isolated state, ports 1881x) + a loopback MOCK
OpenAI-compatible provider registered in DTA. No real provider is called."""
import json, os, re, subprocess, sys, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

app, rt, work = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); work.mkdir(parents=True, exist_ok=True)
UI, DTA, MOCK = 18810, 18817, 18899
REPLY = "HF02 모의 응답입니다 MOCK-REPLY-OK"
seen = []

class Mock(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        seen.append(("GET", self.path)); self._send(200, {"data": [{"id": "mock-model", "object": "model"}]})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        seen.append(("POST", self.path, bool(body.get("stream")), body.get("model")))
        msg = {"role": "assistant", "content": REPLY}
        if body.get("stream"):
            chunks = [{"id": "c1", "object": "chat.completion.chunk", "model": "mock-model", "choices": [{"index": 0, "delta": {"role": "assistant", "content": REPLY}, "finish_reason": None}]},
                      {"id": "c1", "object": "chat.completion.chunk", "model": "mock-model", "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                       "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}}]
            data = b"".join(b"data: " + json.dumps(c, ensure_ascii=False).encode() + b"\n\n" for c in chunks) + b"data: [DONE]\n\n"
            return self._send(200, data, "text/event-stream")
        self._send(200, {"id": "c1", "object": "chat.completion", "model": "mock-model", "choices": [{"index": 0, "message": msg, "finish_reason": "stop"}],
                         "usage": {"prompt_tokens": 5, "completion_tokens": 5, "total_tokens": 10}})

srv = ThreadingHTTPServer(("127.0.0.1", MOCK), Mock); threading.Thread(target=srv.serve_forever, daemon=True).start()
results = []
def check(name, ok, detail=None):
    results.append({"check": name, "pass": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name, "" if ok else json.dumps(detail, ensure_ascii=False)[:400]); return bool(ok)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
def req(method, url, body=None, headers=None):
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with op.open(r, timeout=30) as resp: return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
status = lambda: json.loads(req("GET", f"http://127.0.0.1:{UI}/api/v1/agent/status")[2])

env = {k: v for k, v in os.environ.items() if not k.startswith(("HDAI_", "PYTHON"))}
env.update(PYTHONPATH=str(app), PYTHONUTF8="1", HDAI_APP_DIR=str(app), HDAI_STRICT_COMPONENTS="1")
cli = [rt, "-P", "-m", "hdai.cli", "--state-dir", str(work / "상태 state")]
r = subprocess.run([*cli, "start", "--no-open", "--ui-port", str(UI), "--dta-port", str(DTA), "--agtools-port", "18811", "--agcore-port", "18812"],
                   cwd=str(app), env=env, capture_output=True, text=True, encoding="utf-8", timeout=240)
if not check("isolated stack start", r.returncode == 0, r.stderr[-600:]): sys.exit(1)
try:
    s = status()
    check("no chat model: AGCore status ready=false, reason model_not_assigned (DTA verdict)", s["ready"] is False and s["reason"] == "model_not_assigned" and s["checks"]["model"]["source"] == "adapter_ready", s)
    check("R1: shell readiness API removed (/api/v1/desktop/status -> AGCore 404)", req("GET", f"http://127.0.0.1:{UI}/api/v1/desktop/status")[0] == 404)
    check("legacy probe /api/v1/agent/runs/status is AGCore 404 (pre-HF02 path)", req("GET", f"http://127.0.0.1:{UI}/api/v1/agent/runs/status")[0] == 404)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(); ctx = b.new_context(locale="ko-KR", viewport={"width": 1366, "height": 860})
        ctx.route("**/*", lambda rt_: rt_.continue_() if (rt_.request.url.startswith(("http://127.0.0.1", "data:", "blob:"))) else rt_.abort())
        page = ctx.new_page(); errors = []; posts = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda q: posts.append(q.url) if q.method == "POST" and "/api/v1/agent/runs" in q.url else None)
        page.goto(f"http://127.0.0.1:{UI}/"); page.wait_for_selector('textarea[aria-label="에이전트 지시 입력"]', timeout=30000)
        label = lambda: page.locator(".connection-label").inner_text()
        page.wait_for_timeout(1500)
        check("UI (no model): label '준비 중'", label() == "준비 중", label())
        page.fill('textarea[aria-label="에이전트 지시 입력"]', "안녕")
        send = page.locator("button[type=submit], button[aria-label*='보내'], button[aria-label*='전송']").last
        check("UI (no model): send blocked (button disabled)", send.is_disabled(), send.evaluate("e => e.outerHTML")[:200])

        # PO action in the DTA console: register a model and assign the chat route (embedding/rerank stay unassigned)
        _, h, _ = req("GET", f"http://127.0.0.1:{DTA}/")
        nonce = re.search(r"nonce-([A-Za-z0-9_\-]+)", h.get("Content-Security-Policy", "")).group(1)
        hdr = {"x-adapter-session": nonce}
        code, _, body = req("POST", f"http://127.0.0.1:{DTA}/api/models", {"id": "mock-chat", "name": "Mock Chat (HF02)", "type": "local",
                            "base_url": f"http://127.0.0.1:{MOCK}/v1", "model_id": "mock-model", "capabilities": ["chat", "tool_calling"],
                            "context_window": 131072, "max_output_tokens": 4096}, hdr)
        check("DTA: mock model registered (loopback)", code == 201, body[:300].decode("utf-8", "replace"))
        code, _, body = req("PUT", f"http://127.0.0.1:{DTA}/api/routing/chat", {"model_id": "mock-chat"}, hdr)
        check("DTA: chat route assigned", code == 200, body[:300].decode("utf-8", "replace"))
        dready = json.loads(req("GET", f"http://127.0.0.1:{DTA}/ready")[2])
        check("DTA /ready: chat ready, embedding+reranking unassigned", dready["routes"]["chat"]["ready"] and not dready["routes"].get("embedding", {}).get("assigned") and not dready["routes"].get("reranking", {}).get("assigned"), dready["routes"])
        s = status(); check("AGCore status: ready=true, model_label from DTA /limits (spaced name -> upstream id)", s["ready"] is True and s["model_label"] == "mock-model" and s["checks"]["agent"]["ready"] is True, s)

        page.click('button[aria-label="연결 상태 확인"]'); page.wait_for_timeout(1500)
        check("UI after refresh: label '에이전트 게이트웨이 연결됨'", label() == "에이전트 게이트웨이 연결됨", label())
        check("UI after refresh: send enabled", not send.is_disabled())
        before = len(seen)
        send.click()
        try:
            page.wait_for_function("t => document.body.innerText.includes(t)", arg="MOCK-REPLY-OK", timeout=90000); rendered = True
        except Exception: rendered = False
        check("send: AGCore run created (POST /api/v1/agent/runs)", bool(posts), posts[:3])
        check("send: request reached the mock provider via AGCore -> DTA", len(seen) > before, seen[before:][:5])
        check("send: mock reply rendered in the chat", rendered, page.locator("main").inner_text()[-400:] if not rendered else None)
        page.screenshot(path=str(work / "hf02_r1_chat_ready_sent.png"))

        # Model disabled in DTA -> readiness turns false again -> UI blocks after refresh
        code, _, _ = req("PATCH", f"http://127.0.0.1:{DTA}/api/models/mock-chat", {"enabled": False}, hdr)
        s = status(); check("model disabled: AGCore status ready=false (route disabled or released by DTA)", code == 200 and s["ready"] is False and s["reason"] in ("model_disabled", "model_not_assigned"), s)
        page.click('button[aria-label="연결 상태 확인"]'); page.wait_for_timeout(1500)
        page.fill('textarea[aria-label="에이전트 지시 입력"]', "다시")
        check("UI after refresh: label '준비 중' and send blocked", label() == "준비 중" and send.is_disabled(), label())
        check("uncaught JS exceptions = 0", not errors, errors)
        b.close()
finally:
    r = subprocess.run([*cli, "stop"], cwd=str(app), env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
    check("isolated stack stop", r.returncode == 0, r.stdout[-300:])
    srv.shutdown()
check("R1: provider received the DTA-assigned upstream model (not the route id)", any(x[0] == "POST" and x[3] == "mock-model" for x in seen) and not any(x[0] == "POST" and x[3] == "provider-adapter" for x in seen), [x for x in seen if x[0] == "POST"][:5])
check("mock provider saw only loopback chat calls", all(x[1].startswith("/v1") for x in seen), seen[:5])
out = work / "hf02_r1_readiness_e2e.json"
out.write_text(json.dumps({"passed": sum(x["pass"] for x in results), "total": len(results), "mock_provider_requests": seen, "results": results}, ensure_ascii=False, indent=2))
print(f"{sum(x['pass'] for x in results)}/{len(results)} -> {out}")
