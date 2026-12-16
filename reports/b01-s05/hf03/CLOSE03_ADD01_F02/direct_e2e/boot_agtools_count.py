"""F02 harness: run real AGTools and log every /xlsx|docx|pdf request (path, file_ref, inline byte digest). No bytes logged."""
import base64, hashlib, json, os, sys, time
import uvicorn
from app.main import app as _app

LOG = os.environ["F02_AGTOOLS_LOG"]


def wrap(app):
    async def mw(scope, receive, send):
        if scope["type"] != "http" or "/api/v1/" not in scope["path"] or "manifest" in scope["path"]:
            return await app(scope, receive, send)
        chunks, more = [], True
        while more:
            msg = await receive(); chunks.append(msg.get("body", b"")); more = msg.get("more_body", False)
        raw = b"".join(chunks)
        row = {"t": time.time(), "method": scope["method"], "path": scope["path"]}
        try:
            body = json.loads(raw or b"{}"); params = body.get("params") if isinstance(body.get("params"), dict) else body
            row["file_ref"] = params.get("file_ref"); row["sheet"] = params.get("sheet")
            b64 = params.get("file_content_base64")
            if b64:
                data = base64.b64decode(b64); row["inline_sha256"] = hashlib.sha256(data).hexdigest(); row["inline_bytes"] = len(data)
        except Exception as exc:  # noqa: BLE001
            row["parse_error"] = str(exc)[:80]
        status = {}

        async def snd(m):
            if m["type"] == "http.response.start":
                status["s"] = m["status"]
            await send(m)
        sent = False

        async def rcv():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": raw, "more_body": False}
            return await receive()
        try:
            await app(scope, rcv, snd)
        finally:
            row["status"] = status.get("s")
            with open(LOG, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return mw


uvicorn.run(wrap(_app), host="127.0.0.1", port=int(sys.argv[1]), log_level="warning")
