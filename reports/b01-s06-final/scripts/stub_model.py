"""Scripted OpenAI-compatible model (Mock): the user message carries the tool steps as [[S06 <json>]]."""
import json, re, time, uuid
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
app = FastAPI(); LOG = open(__file__.replace("stub_model.py", "stub.log"), "a")
def text(m):
    c = m.get("content")
    return c if isinstance(c, str) else "".join(p.get("text", "") for p in c or [] if isinstance(p, dict))
@app.get("/v1/models")
def models(): return {"object": "list", "data": [{"id": "s06-scripted", "object": "model"}]}
@app.post("/v1/chat/completions")
async def chat(req: Request):
    b = await req.json(); ms = b["messages"]; steps = []; at = -1; final = None
    for i, m in enumerate(ms):
        if m["role"] == "user":
            t = text(m); k = t.find("[[S06 ")
            if k >= 0: steps = json.JSONDecoder().raw_decode(t[k + 6:])[0]; at = i
            k = t.find("[[FINAL ")
            if k >= 0: final = json.JSONDecoder().raw_decode(t[k + 8:])[0]
    ids = [c["id"] for m in ms[at + 1:] if m["role"] == "assistant" for c in m.get("tool_calls") or []]
    done = sum(1 for m in ms[at + 1:] if m["role"] == "assistant" and m.get("tool_calls"))
    names = [t["function"]["name"] for t in b.get("tools") or []]
    if names: open(__file__.replace("stub_model.py", "schemas.json"), "w").write(json.dumps(b["tools"], ensure_ascii=False))
    calls = None; content = final or "요청한 작업을 마쳤습니다."
    if done < len(steps) and names:
        batch = steps[done] if isinstance(steps[done][0], list) else [steps[done]]; new = [f"call_{uuid.uuid4().hex[:12]}" for _ in batch]
        calls = []
        for i, (tool, args) in enumerate(batch):
            raw = re.sub(r"\$ID(\d+)", lambda m: (ids + new)[int(m.group(1))], json.dumps(args, ensure_ascii=False))
            name = next((n for n in names if n.replace(".", "_") == tool.replace(".", "_")), None)
            if name: calls.append({"id": new[i], "type": "function", "function": {"name": name, "arguments": raw}})
            else: LOG.write(json.dumps({"not_offered": tool}) + "\n")
        calls = calls or None
    if names: open(__file__.replace("stub_model.py", "last_messages.json"), "w").write(json.dumps(ms, ensure_ascii=False))
    LOG.write(json.dumps({"sys": len(text(ms[0])), "results": [text(m)[:6000] for m in ms[at + 1:] if m["role"] == "tool"], "roles": [m["role"] for m in ms][-6:], "n": len(steps), "done": done, "tools": names, "call": calls, "last": text(ms[-1])[:300]}, ensure_ascii=False) + "\n"); LOG.flush()
    base = {"id": "chatcmpl-" + uuid.uuid4().hex, "created": int(time.time()), "model": "s06-scripted"}
    usage = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}; fin = "tool_calls" if calls else ("length" if any("[[FIN length]]" in text(m) for m in ms if m["role"]=="user") else "stop")
    msg = {"role": "assistant", "content": None if calls else content, **({"tool_calls": calls} if calls else {})}
    if not b.get("stream"):
        return JSONResponse({**base, "object": "chat.completion", "choices": [{"index": 0, "message": msg, "finish_reason": fin}], "usage": usage})
    d = dict(msg)
    if calls: d["tool_calls"] = [{"index": i, **c} for i, c in enumerate(calls)]
    def gen():
        for ch in ({"index": 0, "delta": d, "finish_reason": None}, {"index": 0, "delta": {}, "finish_reason": fin}):
            yield "data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [ch]}) + "\n\n"
        yield "data: " + json.dumps({**base, "object": "chat.completion.chunk", "choices": [], "usage": usage}) + "\n\ndata: [DONE]\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
