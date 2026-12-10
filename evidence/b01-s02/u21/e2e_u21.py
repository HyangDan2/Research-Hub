"""WO-B01-S02 U2.1 E2E: real AGCore + real AGTools processes, no model call.

Starts both services on 1878x with throw-away state, then drives the attachment lifecycle over
HTTP and inspects AGTools storage directly to prove the physical delete.
Usage: python e2e_u21.py <workspace-root> <out-json>
"""
import io, json, os, secrets, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path

import httpx
import pymupdf as fitz

ROOT = Path(sys.argv[1]); OUT = Path(sys.argv[2])
PY = str(ROOT / ".venv/bin/python")
AGT_PORT, AGC_PORT = 18786, 18787
STATE = Path(tempfile.mkdtemp(prefix="b01s02-u21-"))
TOKEN = secrets.token_hex(24)
SECRET = secrets.token_hex(16)
H = {"X-HD2Lab-User": "e2e-owner", "X-HD2Lab-Service": "hdai-desktop", "X-HD2Lab-Tenant": "e2e-tenant",
     "X-HD2Lab-Role": "user", "X-Trusted-Proxy-Secret": SECRET}
results, procs = [], []


def check(name, ok, **detail):
    results.append({"check": name, "pass": bool(ok), **detail})
    print(("PASS " if ok else "FAIL ") + name, json.dumps(detail, ensure_ascii=False)[:300])


def wait(url, codes=(200, 401, 403, 404)):
    for _ in range(120):
        try:
            if httpx.get(url, timeout=1).status_code in codes:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"not up: {url}")


def pdf(text, pad=0):
    doc = fitz.open(); page = doc.new_page(); page.insert_text((50, 72), text)
    if pad:
        doc.embfile_add("pad.bin", os.urandom(pad))
    buf = io.BytesIO(); doc.save(buf); doc.close(); return buf.getvalue()


env = dict(os.environ)
agt_env = {**env, "PYTHONPATH": str(ROOT / "AGPilot0006"), "HD2_DATA_DIR": str(STATE / "agtools"),
           "DOCUMENT_SERVICE_TOKEN": TOKEN, "APP_ENV": "development"}
agc_env = {**env, "PYTHONPATH": str(ROOT / "AGPilot0005"), "AGCORE_ENVIRONMENT": "development",
           "AGCORE_STATE_DIR": str(STATE / "agcore"), "AGCORE_GATEWAY_URL": "http://127.0.0.1:9",
           "AGCORE_GATEWAY_SOCKET": "__none__", "AGCORE_AGTOOLS_ENABLED": "true",
           "AGCORE_AGTOOLS_URL": f"http://127.0.0.1:{AGT_PORT}/api/v1", "AGCORE_AGTOOLS_TOKEN": TOKEN,
           "AGCORE_WORKSPACE_ENABLED": "true", "AGCORE_WORKSPACE_ALLOWED_SERVICES": "hdai-desktop",
           "AGCORE_WORKSPACE_STORAGE_DIR": str(STATE / "workspace"),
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
    conv = "e2e-u21-conv"
    r = c.put(f"/conversations/{conv}/workspace", json={"workspace_id": None})
    check("bind conversation", r.status_code == 200, status=r.status_code)

    small = c.post(f"/conversations/{conv}/attachments", files={"file": ("u21-small.pdf", pdf("U21 small marker ALPHA-731"), "application/pdf")})
    check("upload small PDF -> 202 registry row stored", small.status_code == 202 and small.json()["attachment"]["upload_state"] == "stored",
          status=small.status_code, attachment=small.json().get("attachment"))
    big_bytes = pdf("U21 big marker BRAVO-552", pad=3 * 1024 * 1024)
    big = c.post(f"/conversations/{conv}/attachments", files={"file": ("u21-big.pdf", big_bytes, "application/pdf")})
    check("upload 3 MiB PDF (> global 2 MiB JSON limit) accepted", big.status_code == 202, status=big.status_code, size=len(big_bytes))
    att, att_big = small.json()["document_id"], big.json().get("document_id")

    for _ in range(80):
        listing = {i["attachment_id"]: i for i in c.get(f"/conversations/{conv}/attachments").json()["attachments"]}
        if all(listing.get(a, {}).get("parse_status") == "completed" for a in (att, att_big)):
            break
        time.sleep(0.25)
    check("list refreshes parse_status to completed", all(listing[a]["parse_status"] == "completed" for a in (att, att_big)),
          statuses={a: listing[a]["parse_status"] for a in listing})
    t = c.get(f"/conversations/{conv}/attachments/{att}/text")
    check("read text while active", t.status_code == 200 and "ALPHA-731" in t.json().get("text", ""), status=t.status_code)

    d = c.patch(f"/conversations/{conv}/attachments/{att}", json={"lifecycle": "detached"})
    check("detach", d.status_code == 200 and d.json()["attachment"]["lifecycle"] == "detached")
    t = c.get(f"/conversations/{conv}/attachments/{att}/text")
    check("detached read refused (stale_reference 409)", t.status_code == 409 and t.json()["detail"]["code"] == "stale_reference",
          detail=t.json().get("detail"))
    run = c.post("/agent/runs", json={"message": "요약해줘", "conversation_id": conv, "bind_workspace": True,
                                       "source_refs": [{"id": att, "kind": "session_attachment"}]})
    check("run admission refuses detached attachment before any model call", run.status_code == 409
          and run.json()["detail"]["context"]["attachments"] == {att: "attachment_detached"}, status=run.status_code, detail=run.json().get("detail"))
    a = c.patch(f"/conversations/{conv}/attachments/{att}", json={"lifecycle": "active"})
    t = c.get(f"/conversations/{conv}/attachments/{att}/text")
    check("reactivate restores reads", a.status_code == 200 and t.status_code == 200)

    other = httpx.Client(base_url=c.base_url, headers={**H, "X-HD2Lab-User": "intruder"}, timeout=30)
    other.put(f"/conversations/{conv}/workspace", json={"workspace_id": None})
    od = other.delete(f"/conversations/{conv}/attachments/{att}")
    check("other owner cannot delete (404 file_not_found)", od.status_code == 404 and od.json()["detail"]["code"] == "file_not_found")

    raw = att.removeprefix("att-")
    doc_dir = STATE / "agtools" / "documents" / raw
    db = STATE / "agtools" / "metadata.sqlite3"
    def counts():
        with sqlite3.connect(db) as conn:
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
            return {t: conn.execute(f"SELECT COUNT(*) FROM {t} WHERE document_id=?", (raw,)).fetchone()[0]
                    for t in ("jobs", "document_chunks_fts", "document_chunks_fts_trigram", "document_chunk_vectors",
                              "semantic_documents", "semantic_vectors") if t in tables}
    before = counts()
    check("AGTools holds the document before delete", doc_dir.exists() and before.get("document_chunks_fts", 0) > 0, rows=before)
    x = c.delete(f"/conversations/{conv}/attachments/{att}")
    row = x.json().get("attachment", {})
    check("delete -> 200, physical_delete completed with verification",
          x.status_code == 200 and row.get("physical_delete") == "completed"
          and row.get("physical_delete_detail", {}).get("verification", {}).get("complete") is True, response=x.json())
    after = counts()
    with sqlite3.connect(db) as conn:
        tomb = conn.execute("SELECT status, filename, file_hash FROM documents WHERE document_id=?", (raw,)).fetchone()
    check("independent check: directory gone, every owned row 0, tombstone content-free",
          not doc_dir.exists() and all(v == 0 for v in after.values()) and tomb == ("deleted", "", ""), rows=after, tombstone=tomb)
    check("other attachment untouched", (STATE / "agtools" / "documents" / att_big.removeprefix("att-")).exists())
    t = c.get(f"/conversations/{conv}/attachments/{att}/text")
    check("deleted read refused", t.status_code == 409 and t.json()["detail"]["context"]["reason"] == "attachment_deleted")
    p = c.patch(f"/conversations/{conv}/attachments/{att}", json={"lifecycle": "active"})
    check("deleted cannot be reactivated", p.status_code == 409)
    x2 = c.delete(f"/conversations/{conv}/attachments/{att}")
    check("repeat delete idempotent", x2.status_code == 200 and x2.json()["attachment"]["physical_delete"] == "completed")
    direct = httpx.get(f"http://127.0.0.1:{AGT_PORT}/api/v1/documents/{raw}/text", headers={"Authorization": f"Bearer {TOKEN}",
                       "X-Tenant-Id": "any", "X-Owner-Id": "any", "X-Access-Scope": "admin"})
    check("AGTools refuses the tombstone even for admin scope", direct.status_code == 404)
    listing = c.get(f"/conversations/{conv}/attachments", params={"include_deleted": "true"}).json()["attachments"]
    check("tombstone kept for audit in include_deleted list", any(i["attachment_id"] == att and i["lifecycle"] == "deleted" for i in listing))
finally:
    for proc in procs:
        proc.terminate()
    for proc in procs:
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
summary = {"unit": "U2.1", "passed": sum(r["pass"] for r in results), "total": len(results), "llm_calls": 0,
           "ports": [AGT_PORT, AGC_PORT], "results": results}
OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"{summary['passed']}/{summary['total']} passed; state {STATE}")
sys.exit(0 if summary["passed"] == summary["total"] else 1)
