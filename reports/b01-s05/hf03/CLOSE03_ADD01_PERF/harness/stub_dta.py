"""CLOSE-02 E2E stub for the Desktop Provider Adapter (DTA): deterministic Mock LLM + stub embeddings.

OpenAI-compatible, no external provider. Every request is recorded (JSONL) so double embedding and the
model's view (tools offered, system notes) are provable by number. Behaviour switches live in
control.json (re-read per request): embed_delay, embed_mode (ok|429|timeout|drop), revision, dim, ids.

Mock LLM: the scenario tag [Exx] in the latest user message selects a fixed script; the step is the
number of tool results since that user message. Tool names are matched against the offered tools.
"""
import asyncio, hashlib, json, os, re, sys, time
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

HERE = Path(os.environ.get("STUB_DIR", "."))
CONTROL = HERE / "control.json"
EMBED_LOG = HERE / "embed_calls.jsonl"
LLM_LOG = HERE / "llm_calls.jsonl"
app = FastAPI()


def control():
    try:
        return json.loads(CONTROL.read_text())
    except Exception:
        return {}


def log(path, row):
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    return {"routes": {"chat": {"ready": True, "assigned": True}, "embedding": {"ready": True, "assigned": True}}}


@app.get("/internal/{route}/limits")
async def limits(route: str):
    return {"context_tokens": int(control().get("context_tokens", 131072)), "max_output_tokens": 4096, "model_label": "mock-llm-e2e", "reasoning_available": False}


@app.get("/internal/{route}/embedding-profile")
async def profile(route: str):
    c = control()
    dim = int(c.get("dim", 32))
    return {"available": True, "state": "granted", "profile_id": "stub-embedding", "model": "stub-embed:e2e",
            "dimensions": dim, "version": 3, "max_batch": 16, "semantic": True,
            "capability_source": "dta_embedding_route", "model_config_id": "stub-embedding",
            "model_revision": c.get("revision", "REVISION_UNKNOWN"), "normalization": "l2",
            "distance_metric": "cosine", "input_types": [], "dimension_source": "declared",
            "query_template": "Instruct: Given a query, retrieve relevant passages.\nQuery: {text}"}


def _vec(text, dim):
    # bag-of-character-bigrams hashed into dim buckets: deterministic, mildly semantic, never external
    v = [0.0] * dim
    t = re.sub(r"\s+", " ", text.lower())
    for i in range(len(t) - 1):
        h = int.from_bytes(hashlib.sha1(t[i:i + 2].encode()).digest()[:4], "big")
        v[h % dim] += 1.0
    n = sum(x * x for x in v) ** 0.5 or 1.0
    return [x / n for x in v]


@app.post("/internal/{route}/embeddings")
async def embeddings(route: str, request: Request):
    c = control()
    body = await request.json()
    texts = body.get("input") or []
    if isinstance(texts, str):
        texts = [texts]
    mode = c.get("embed_mode", "ok")
    log(EMBED_LOG, {"ts": time.time(), "route": route, "caller": request.headers.get("user-agent", ""),
                    "n": len(texts), "mode": mode, "hashes": [hashlib.sha256(t.encode()).hexdigest()[:16] for t in texts],
                    "input_type": body.get("input_type")})
    delay = float(c.get("embed_delay", 0))
    if delay:
        await asyncio.sleep(delay)
    if mode == "429":
        return JSONResponse({"error": {"code": "rate_limited"}}, status_code=429)
    if mode == "timeout":
        await asyncio.sleep(30)
    if mode == "drop":
        raise ConnectionResetError("drop")
    dim = int(c.get("dim", 32))
    return {"data": [{"index": i, "embedding": _vec(t, dim)} for i, t in enumerate(texts)], "dimension": dim}


# ----------------------------------------------------------------------------- Mock LLM

def _tool(offered, wanted):
    """Offered (encoded) tool name for a canonical name, or None."""
    for cand in (wanted, wanted.replace(".", "_"), wanted.replace(".", "__")):
        if cand in offered:
            return cand
    tail = wanted.split(".")[-1]
    for name in offered:
        if name.endswith(tail) and name.split("_")[0] == wanted.split(".")[0]:
            return name
    return None


def _find(obj, key):
    if isinstance(obj, dict):
        if isinstance(obj.get(key), str):
            return obj[key]
        for v in obj.values():
            r = _find(v, key)
            if r:
                return r
    if isinstance(obj, list):
        for v in obj:
            r = _find(v, key)
            if r:
                return r
    return None


def _after_last_user(messages):
    idx = max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)
    return messages[idx] if idx >= 0 else {}, messages[idx + 1:]


def _text(m):
    c = m.get("content")
    if isinstance(c, list):
        return " ".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""


def script(tag, step, user, results, system, offered, c):
    """Return ("call", name, args) or ("say", text)."""
    last = results[-1] if results else {}
    if isinstance(last.get("result"), dict):  # AGCore wraps a tool's output: {"status", "tool", "result"}
        last = {**last["result"], "_envelope_status": last.get("status"), "_error": last.get("error")}
    ids = c.get("ids", {})
    if tag == "E06":
        if step == 0:
            return ("call", "workspace.retrieve", {"workspace_id": ids.get("ws"), "query": "워크스페이스 개요 주요 내용"})
        cov = last.get("index_coverage") or {}
        note = (f" (색인 진행 중: {cov.get('files_indexed')}/{cov.get('files_registered')}개 색인, 일부 결과만 반영)"
                if cov else "")
        names = sorted({r.get("file_name") for r in last.get("retrieved", []) if r.get("file_name")})[:5]
        return ("say", f"이 워크스페이스에는 {', '.join(names) or '아직 색인된 파일이 없'} 등이 있습니다.{note}")
    if tag == "E17":
        if "Workspace가 연결되어" in system:
            return ("say", "스킬은 Workspace를 연 대화에서 저장할 수 있습니다. 'Workspace 열기'로 Workspace를 연결한 뒤 다시 요청해 주세요. (아직 저장하지 않았습니다)")
        return ("call", "project.skill_draft_save", {"skill_id": "yay-greeting", "text": "x"})
    if tag == "E20":
        if "몇 자" in user:
            if step == 0:
                prev = c.get("ids", {}).get("e20_text", "")
                return ("call", "text.measure", {"text": prev})
            return ("say", f"공백 포함 {last.get('chars_with_spaces')}자, 공백 제외 {last.get('chars_without_spaces')}자입니다.")
        return ("say", c.get("ids", {}).get("e20_text", ""))
    if tag == "E21":
        if step == 0:
            return ("call", "text.measure", {"workspace_id": ids.get("ws"), "file_id": ids.get("wf")})
        return ("say", f"공백 포함 {last.get('chars_with_spaces')}자, 공백 제외 {last.get('chars_without_spaces')}자, {last.get('utf8_bytes')}바이트")
    if tag in ("E08", "E09", "E10"):
        if "파일 이름에 해당하는 파일이 여러 개입니다" in system and step == 0:
            cands = re.findall(r"([^\s,:]+\.(?:pdf|md|docx)) \(id=", system)
            return ("say", "어느 파일을 말씀하시는지 알려 주세요: " + ", ".join(cands))
        if step == 0:
            return ("call", "workspace.retrieve", {"workspace_id": ids.get("ws"), "query": "분기 실적 요약"})
        names = sorted({r.get("file_name") for r in last.get("retrieved", [])})
        return ("say", "요약: 분기 실적 내용입니다. 출처: " + ", ".join(n for n in names if n))
    if tag == "E11":
        if step == 0:
            doc = [n for n in offered if n.startswith("document")]
            if doc:
                return ("call", doc[0], {"doc_id": ids.get("wf")})
            return ("call", "workspace.read_file", {"workspace_id": ids.get("ws"), "file_id": ids.get("wf")})
        return ("say", "목차: " + str(last.get("outline") or last.get("headings") or "(파일 본문 기준)")[:200])
    if tag == "E12":
        if step == 0:
            return ("call", "document.get_outline", {"doc_id": ids.get("wf")})
        if step == 1:
            return ("call", "document.get_outline", {"doc_id": ids.get("att")})
        return ("say", "첨부 문서의 목차를 확인했습니다.")
    if tag == "E18":
        sid = ids.get("skill_id", "yay-greeting")
        if "/skill" in user:
            return ("say", "Yay" if ("스킬 지침" in user and "Yay" in user) else "[mock] skill instructions not in context")
        if step == 0:
            return ("call", "project.skill_draft_save", {"workspace_id": ids.get("ws"), "skill_id": sid,
                    "text": "---\nname: yay-greeting\nversion: 1.0.0\ndescription: 인사하면 Yay라고 답한다\n---\n사용자가 인사하면 'Yay'라고 답하세요.\n"})
        if step == 1:
            return ("call", "project.item_activate", {"workspace_id": ids.get("ws"), "kind": "skills", "item_id": sid, "enabled": True,
                                                       "expected_content_hash": _find(last, "content_hash")})
        return ("say", "스킬 초안을 저장하고 활성화했습니다.")
    if tag in ("E22", "E23"):
        if step == 0:
            return ("call", "workspace.create_file", {"workspace_id": ids.get("ws"), "path": f"out/{tag.lower()}-{ids.get('nonce', '0')}.md",
                    "content": f"{tag} 승인 테스트"})
        return ("say", "파일을 만들었습니다.")
    if tag == "E25":
        if step == 0:
            return ("call", "e2e.approval_probe", {"name": ids.get("nonce", "x")})
        return ("say", "프로브 실행 완료.")
    if tag == "P0CALL":  # CLOSE-03 Phase 0: one scripted tool call (ids.call = {name, args}), then echo the envelope
        call = ids.get("call") or {}
        if step == 0:
            return ("call", call.get("name"), call.get("args") or {})
        return ("say", "P0RESULT " + json.dumps(results[-1] if results else {}, ensure_ascii=False)[:1500])
    return ("say", "확인했습니다.")


@app.post("/internal/{route}/chat/completions")
async def chat(route: str, request: Request):
    body = await request.json()
    c = control()
    messages = body.get("messages") or []
    offered = [t.get("function", {}).get("name") for t in (body.get("tools") or [])]
    user, after = _after_last_user(messages)
    utext = _text(user)
    m = re.search(r"\[(E\d\d|P0CALL)\]", utext)
    tag = m.group(1) if m else ""
    results = []
    for msg in after:
        if msg.get("role") == "tool":
            try:
                results.append(json.loads(_text(msg)))
            except ValueError:
                results.append({"raw": _text(msg)[:500]})
    system = "\n".join(_text(x) for x in messages if x.get("role") == "system")
    step = len(results)
    action = script(tag, step, utext, results, system, offered, c)
    call_name = None
    if action[0] == "call":
        call_name = _tool(offered, action[1])
        if call_name is None:
            action = ("say", f"[mock] 도구 {action[1]}가 제공되지 않았습니다.")
    log(LLM_LOG, {"ts": time.time(), "tag": tag, "step": step, "offered": offered, "action": action[0],
                  "tool": call_name, "args": action[2] if action[0] == "call" else None,
                  "say": action[1] if action[0] == "say" else None,
                  "system_notes": [s[:300] for s in system.split("\n") if any(k in s for k in ("지목한 파일", "여러 개입니다", "text.measure", "Workspace가 연결되어"))],
                  "stream": bool(body.get("stream")),
                  "last_tool_result": json.dumps(results[-1], ensure_ascii=False)[:2500] if results else None})
    if action[0] == "call":
        delta = {"tool_calls": [{"index": 0, "id": f"call_{tag}_{step}_{int(time.time()*1000)%100000}", "type": "function",
                                 "function": {"name": call_name, "arguments": json.dumps(action[2], ensure_ascii=False)}}]}
        finish = "tool_calls"
    else:
        delta = {"content": action[1]}
        finish = "stop"
    if not body.get("stream"):
        msg = {"role": "assistant", "content": delta.get("content")}
        if "tool_calls" in delta:
            msg["tool_calls"] = [{k: v for k, v in tc.items() if k != "index"} for tc in delta["tool_calls"]]
        return {"choices": [{"index": 0, "message": msg, "finish_reason": finish}], "model_label": "mock-llm-e2e"}

    async def gen():
        yield "data: " + json.dumps({"choices": [{"index": 0, "delta": delta}]}, ensure_ascii=False) + "\n\n"
        yield "data: " + json.dumps({"choices": [{"index": 0, "delta": {}, "finish_reason": finish}],
                                     "gateway_complete": True, "model_label": "mock-llm-e2e"}) + "\n\n"
        yield "data: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
