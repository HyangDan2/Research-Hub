"""HF02 QA-09 product smoke (no LLM / provider / model-check calls) against the candidate HDAI.app.
Usage: python desktop_smoke.py <ui_base_url> <out.json>"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE, OUT = sys.argv[1].rstrip("/"), Path(sys.argv[2])
results = []


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw[:1] in (b"{", b"[") else raw[:200].decode(errors="replace"))
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        try:
            return exc.code, json.loads(raw)
        except ValueError:
            return exc.code, raw[:200].decode(errors="replace")


def check(name, ok, detail=None):
    results.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})


status, health = call("GET", "/health")
check("shell health: shell/agcore/agtools/dta ok", status == 200 and all(health.get(k) == "ok" for k in ("shell", "agcore", "agtools", "dta")), health)
status, index = call("GET", "/")
check("frontend index served", status == 200 and "<" in str(index), status)
status, session = call("GET", "/auth/session")
check("desktop session authenticated (hdai-desktop)", status == 200 and session.get("authenticated") and session.get("service") == "hdai-desktop", {k: session.get(k) for k in ("authenticated", "service")})

status, roots = call("GET", "/api/v1/workspaces/allowed-roots")
root = Path(roots["items"][0]["display_path"])
check("allowed root is under the smoke state dir", status == 200 and "/smoke/state/" in str(root), str(root).split("/smoke/")[-1])

# R-02: display-name trim + rejection
status, ws = call("POST", "/api/v1/workspaces", {"name": " Project A "})
check("R-02 create trims display name", status == 201 and ws.get("name") == "Project A", ws.get("name"))
status, bad = call("POST", "/api/v1/workspaces", {"name": "   "})
check("R-02 whitespace-only name rejected", status >= 400, status)
status, bad = call("POST", "/api/v1/workspaces", {"name": "bad\x07name"})
check("R-02 control-char name rejected", status >= 400, status)
status, bad = call("POST", "/api/v1/workspaces/new", {"name": "Trailing. "})
check("R-02 filesystem name keeps trailing dot/space rejection", status >= 400, status)

# Folder workspace (binding to a real directory) + file round trip
import time
folder = root / f"smoke-proj-{int(time.time())}"
(folder / "docs").mkdir(parents=True, exist_ok=True)
(folder / "docs" / "alpha.md").write_text("alpha\n")
status, opened = call("POST", "/api/v1/workspaces/open-folder", {"path": str(folder)})
wid = opened.get("workspace_id") if isinstance(opened, dict) else None
check("open-folder binds a workspace", status == 201 and bool(wid), status)
status, access = call("GET", f"/api/v1/workspaces/{wid}/access")
check("workspace access readable", status == 200, status)
status, files = call("GET", f"/api/v1/workspaces/{wid}/files?recursive=true")
names = sorted(item.get("relative_path") or item.get("path") or item.get("name") for item in (files.get("items") or []))
check("file listing sees source file", status == 200 and any("alpha.md" in str(n) for n in names), names)
status, created = call("PUT", f"/api/v1/workspaces/{wid}/file", {"path": "notes/smoke.md", "content": "hf02 smoke\n"})
check("file write through workspace (PUT /file)", status in (200, 201) and (folder / "notes" / "smoke.md").read_text() == "hf02 smoke\n", status)
status, conv = call("POST", f"/api/v1/workspaces/{wid}/conversation-references", {"conversation_id": "conv-hf02-smoke"})
check("conversation binding recorded", status == 201, status if status == 201 else conv)
status, convs = call("GET", f"/api/v1/workspaces/{wid}/conversation-references")
check("conversation binding listed", status == 200 and "conv-hf02-smoke" in json.dumps(convs), status)

# R-01: source deletion refused even with opt-in + confirm; normal disconnect preserves originals
status, refused = call("POST", f"/api/v1/workspaces/{wid}/disconnect", {"delete_source_files": True, "confirm": True})
check("R-01 source delete refused (SOURCE_DELETE_NOT_PERMITTED)", status >= 400 and "source_delete_not_permitted" in json.dumps(refused).lower(), {"status": status, "body": refused})
check("R-01 originals intact after refusal", (folder / "docs" / "alpha.md").exists() and (folder / "notes" / "smoke.md").exists())
status, disc = call("POST", f"/api/v1/workspaces/{wid}/disconnect", {})
check("normal disconnect", status == 200 and disc.get("source_files_deleted", 0) == 0, disc)
check("originals preserved after disconnect", (folder / "docs" / "alpha.md").read_text() == "alpha\n" and (folder / "notes" / "smoke.md").exists())
status, gone = call("GET", f"/api/v1/workspaces/{wid}")
check("disconnected workspace no longer resolvable", status in (404, 410), status)

status, agents = call("GET", "/api/v1/agent/agents")
check("agent catalogue reachable (no run started)", status == 200, status)

OUT.write_text(json.dumps({"base": "candidate ui (alternate ports)", "results": results}, indent=1, ensure_ascii=False))
failed = [r for r in results if r["result"] != "PASS"]
print(f"{len(results) - len(failed)}/{len(results)} PASS")
for r in failed:
    print("FAIL", r["check"], r["detail"])
