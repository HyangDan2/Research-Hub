"""CLOSE-03 WP-A live checks on the pi QA testbench (route hd2ai-beta-qa). Self-verification, not independent QA.
Run in the upstreams unit's network namespace as root:  nsenter -t <MainPID> -n python3 close03_wpa_live.py <out_dir> <xlsx> [reps]
Stops at the first sign of HTTP 429 / rate limiting. Never prints the service token."""
import json, os, pwd, shutil, sys, time, uuid, urllib.request, urllib.error
from pathlib import Path

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
XLSX = Path(sys.argv[2]); REPS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
DESC = json.load(open("/run/hd2ai-beta-qa-upstreams/upstreams.json"))
BASE = DESC["agcore_url"].rstrip("/")
HDR = {"X-Service-Token": DESC["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta", "Content-Type": "application/json"}
DATA = Path("/var/lib/hd2ai-beta-qa/upstreams-close03-wpa/agcore-data")
FOLDER = DATA / "folders" / "hd2ai-beta-qa" / "qa-admiral" / os.environ.get("C03_FOLDER", "close03")
API = "" if BASE.endswith("/api/v1") else "/api/v1"


def call(method, path, body=None, timeout=120):
    req = urllib.request.Request(BASE + API + path, method=method, headers=HDR,
                                 data=json.dumps(body).encode() if body is not None else None)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null"), time.time() - t
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw), time.time() - t
        except ValueError:
            return e.code, raw.decode(errors="replace"), time.time() - t


def limited(obj):
    text = json.dumps(obj, ensure_ascii=False, default=str).lower()
    return "429" in text or "rate_limit" in text or "rate limited" in text or "too many requests" in text


def corpus():
    (FOLDER / "같은이름").mkdir(parents=True, exist_ok=True)
    for i in range(int(os.environ.get("C03_NOTES", "40"))):
        (FOLDER / f"note_{i:02d}.md").write_text(f"# 노트 {i}\n프로젝트 코드 P-{i:03d}, 담당 {['김','이','박'][i % 3]}\n", encoding="utf-8")
    (FOLDER / "출장비_규정.md").write_text("# 출장비 규정\n국내 출장 숙박비 한도는 1박 85,000원, 일비 21,000원이다.\n", encoding="utf-8")
    shutil.copy(XLSX, FOLDER / "매출 보고서.xlsx")
    uid = pwd.getpwnam("hd2ai-beta-qa")
    for root, dirs, files in os.walk(FOLDER.parent.parent):
        for p in [root, *[os.path.join(root, f) for f in files]]:
            os.chown(p, uid.pw_uid, uid.pw_gid)


def author(wid):
    base = f"/projects/{wid}/customizations"
    made = {"skills": [], "errors": []}
    call("POST", base + "/init", {})
    for sid, desc in (("expense-check", "출장비 정산 규정 확인 절차"), ("sales-summary", "매출 엑셀 요약 보고 작성법"),
                      ("meeting-notes", "회의록 정리 양식")):
        text = f"---\nname: {sid}\nversion: 1.0.0\ndescription: {desc}\n---\n{desc}를 따른다.\n"
        s, r, _ = call("PUT", f"{base}/items/skills/{sid}", {"text": text, "draft": True})
        h = (r or {}).get("content_hash") if isinstance(r, dict) else None
        s3, r3, _ = call("POST", f"{base}/items/skills/{sid}/activation", {"enabled": True, "expected_content_hash": h})
        (made["skills"] if s3 == 200 else made["errors"]).append(sid if s3 == 200 else {"sid": sid, "put": s, "act": s3, "body": str(r3)[:200]})
    return made


def open_ws():
    s, r, _ = call("POST", "/workspaces/open-folder", {"path": str(FOLDER), "name": "CLOSE03"})
    if s not in (200, 201):
        raise SystemExit(f"open-folder {s} {str(r)[:300]}")
    wid = r["workspace_id"]
    for _ in range(240):
        s, st, _ = call("GET", f"/workspaces/{wid}/index/status?focus=true")
        if isinstance(st, dict) and st.get("scan_state") == "ready" and st.get("pending", 1) + st.get("indexing", 1) == 0:
            return wid
        time.sleep(0.5)
    raise SystemExit("index not ready")


def run(wid, message):
    cid = f"c03-{uuid.uuid4().hex[:8]}"
    t0 = time.time()
    s, r, _ = call("POST", "/agent/runs", {"message": message, "conversation_id": cid, "workspace_id": wid})
    if s not in (200, 201, 202):
        return {"start_status": s, "start_body": r}
    rid = r["run_id"]; snap = {}
    while time.time() - t0 < 900:
        s, snap, _ = call("GET", f"/agent/runs/{rid}?conversation_id={cid}")
        if isinstance(snap, dict) and snap.get("status") in ("completed", "partial", "failed", "cancelled", "needs_input", "awaiting_approval"):
            break
        time.sleep(1.5)
    snap["_latency_s"] = round(time.time() - t0, 1)
    return snap


def main():
    corpus()
    wid = open_ws()
    made = author(wid)
    summary = {"workspace": wid, "authored": made, "commands": [], "runs": [], "stopped_on_429": False}
    for _ in range(5):  # warm catalogue timing (no model call)
        s, r, dt = call("GET", f"/commands?workspace_id={wid}")
        names = sorted(c.get("name") or c.get("id") for c in (r.get("skills") or r.get("dynamic", {}).get("skills") or [])) if isinstance(r, dict) else []
        summary["commands"].append({"status": s, "s": round(dt, 3), "skills_seen": names[:20], "errors": (r or {}).get("dynamic", {}).get("errors") if isinstance(r, dict) else None})
    scenarios = [("SK_list", "스킬 뭐 있냐?"), ("WS_chat", "출장비 숙박비 한도가 얼마야?"),
                 ("XLSX", "매출 보고서.xlsx 분석해서 지역별 매출 합계 알려줘"), ("XLSX_bad", "없는파일.xlsx 분석해줘")]
    for rep in range(1, REPS + 1):
        for sid, msg in scenarios:
            snap = run(wid, msg)
            traces = snap.get("traces") or []
            row = {"rep": rep, "scenario": sid, "status": snap.get("status") or snap.get("start_status"), "latency_s": snap.get("_latency_s"),
                   "tools": [(t.get("tool_name"), t.get("status") or t.get("result_status"), str(t.get("error") or "")[:160]) for t in traces],
                   "answer_head": (snap.get("answer") or "")[:400], "error": snap.get("error") or snap.get("reason")}
            summary["runs"].append(row)
            (OUT / f"{sid}_rep{rep}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
            print(json.dumps({k: row[k] for k in ("rep", "scenario", "status", "latency_s", "tools")}, ensure_ascii=False)[:600], flush=True)
            if limited({"status": row["status"], "error": row["error"], "start": snap.get("start_body")}):
                summary["stopped_on_429"] = True
                (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
                print("STOPPED: rate limited", flush=True); return
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
