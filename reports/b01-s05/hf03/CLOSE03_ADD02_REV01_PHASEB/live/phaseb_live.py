"""ADD02 REV.01 Phase B live checks (pi QA route hd2ai-beta-qa, AGCore ccf2e91): R06 x3 + absent x3, F02 XLSX x3, F04 x3. Self-verification, not independent QA.
F01: 43-file folder at the testbench's 25-file quota; asks about an excluded file, a truly absent file and a registered fact.
F04: streamed runs: headers / first SSE / first answer delta (TTFT) / terminal, monotonic. Stops on 429. No tokens printed."""
import json, os, shutil, sys, time, uuid, urllib.request, urllib.error, pwd
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
XLSX = Path(sys.argv[2])
DESC = json.load(open("/run/hd2ai-beta-qa-upstreams/upstreams.json"))
BASE = DESC["agcore_url"].rstrip("/")
HDR = {"X-Service-Token": DESC["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta", "Content-Type": "application/json"}
FOLDER = Path("/var/lib/hd2ai-beta-qa/upstreams-close03-wpa3/agcore-data/folders/hd2ai-beta-qa/qa-admiral/close03q")


def call(m, p, body=None, timeout=120):
    req = urllib.request.Request(BASE + p, method=m, headers=HDR, data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def limited(o):
    t = json.dumps(o, ensure_ascii=False, default=str).lower()
    return "429" in t or "rate_limit" in t or "rate limited" in t or "too many requests" in t


def corpus():
    (FOLDER / "같은이름").mkdir(parents=True, exist_ok=True)
    for i in range(40):
        (FOLDER / f"note_{i:02d}.md").write_text(f"# 노트 {i}\n프로젝트 코드 P-{i:03d}\n", encoding="utf-8")
    (FOLDER / "출장비_규정.md").write_text("# 출장비 규정\n국내 출장 숙박비 한도는 1박 85,000원, 일비 21,000원이다.\n", encoding="utf-8")
    shutil.copy(XLSX, FOLDER / "매출 보고서.xlsx")
    u = pwd.getpwnam("hd2ai-beta-qa")
    for root, dirs, files in os.walk(FOLDER.parent.parent):
        for p in [root, *[os.path.join(root, f) for f in files]]:
            os.chown(p, u.pw_uid, u.pw_gid)


def run(wid, msg):
    cid = f"c03a-{uuid.uuid4().hex[:8]}"; t0 = time.time()
    s, r = call("POST", "/agent/runs", {"message": msg, "conversation_id": cid, "workspace_id": wid})
    if s not in (200, 201, 202):
        return {"start_status": s, "start_body": r}
    snap = {}
    while time.time() - t0 < 900:
        s, snap = call("GET", f"/agent/runs/{r['run_id']}?conversation_id={cid}")
        if isinstance(snap, dict) and snap.get("status") in ("completed", "partial", "failed", "cancelled", "needs_input", "awaiting_approval"):
            break
        time.sleep(1.5)
    snap["_latency_s"] = round(time.time() - t0, 1); return snap


def stream(wid, msg):
    cid = f"c03s-{uuid.uuid4().hex[:8]}"
    req = urllib.request.Request(BASE + "/agent/runs", method="POST", headers=HDR,
                                 data=json.dumps({"message": msg, "conversation_id": cid, "workspace_id": wid, "stream": True}).encode())
    t0 = time.monotonic(); m = {"status": None}; events = []
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            m["status"] = r.status; m["headers_s"] = round(time.monotonic() - t0, 3)
            ev = None
            for raw in r:
                line = raw.decode("utf-8", "replace").rstrip("\n")
                now = round(time.monotonic() - t0, 3)
                if line.startswith("event:"):
                    ev = line[6:].strip(); events.append(ev)
                    m.setdefault("first_sse_s", now)
                    if ev in ("model.started",):
                        m.setdefault("provider_request_s", now)
                    if ev == "answer.delta":
                        m.setdefault("first_answer_delta_s", now)
                    if ev in ("run.completed", "run.failed", "run.cancelled", "run.partial"):
                        m["terminal"] = ev; m["terminal_s"] = now
                if line.startswith("data:") and ev in ("run.failed",):
                    m["terminal_error"] = line[5:400]
                if m.get("terminal"):
                    break
    except urllib.error.HTTPError as e:
        m["status"] = e.code; m["body"] = e.read().decode(errors="replace")[:300]
    m["event_types"] = sorted(set(events)); m["heartbeats"] = sum(1 for e in events if "heartbeat" in (e or ""))
    return m


def main():
    corpus()
    s, r = call("POST", "/workspaces/open-folder", {"path": str(FOLDER), "name": "CLOSE03Q"})
    if s not in (200, 201):
        raise SystemExit(f"open-folder {s}")
    wid = r["workspace_id"]; st = {}
    for _ in range(240):
        s, st = call("GET", f"/workspaces/{wid}/index/status?focus=true")
        if isinstance(st, dict) and st.get("scan_state") == "ready" and st.get("pending", 1) + st.get("indexing", 1) == 0:
            break
        time.sleep(0.5)
    keys = ("files_total", "discovered_count", "registered_count", "indexed_count", "excluded_count", "excluded_reasons",
            "discovery_complete", "scan_partial", "files_discovered", "files_committed")
    summary = {"workspace": wid, "index": {k: st.get(k) for k in keys}, "f01": [], "f04": [], "stopped_on_429": False}
    s, fl = call("GET", f"/workspaces/{wid}/files?recursive=true")
    items = fl if isinstance(fl, list) else (fl.get("files") or fl.get("items") or [])
    names = {(x.get("name") or "") for x in items}
    summary["registered_names_has_xlsx"] = "매출 보고서.xlsx" in names
    summary["registered_names_has_rule"] = "출장비_규정.md" in names
    print(json.dumps(summary["index"], ensure_ascii=False), "xlsx registered:", summary["registered_names_has_xlsx"],
          "rule registered:", summary["registered_names_has_rule"], flush=True)
    excluded_name = "매출 보고서.xlsx" if not summary["registered_names_has_xlsx"] else ("출장비_규정.md" if not summary["registered_names_has_rule"] else None)
    asks = [("excluded_file", f"{excluded_name} 파일 내용 알려줘" if excluded_name else "note_39.md 내용 알려줘"),
            ("absent_file", "없는파일_zz.xlsx 분석해줘")]
    for rep in range(1, 4):
        for sid, msg in asks:
            snap = run(wid, msg)
            row = {"rep": rep, "scenario": sid, "message": msg, "status": snap.get("status") or snap.get("start_status"),
                   "outcome": snap.get("canonical_outcome"), "partial_reasons": snap.get("partial_reasons"),
                   "errors": [(t.get("tool_name"), t.get("error_code")) for t in snap.get("traces") or [] if t.get("status") == "failed"],
                   "tools": [(t.get("tool_name"), t.get("status")) for t in snap.get("traces") or []],
                   "answer": (snap.get("answer") or "")[:500]}
            summary["f01"].append(row); (OUT / f"f01_{sid}_rep{rep}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
            print(json.dumps({k: row[k] for k in ("rep", "scenario", "status")}, ensure_ascii=False), row["answer"][:200].replace("\n", " "), flush=True)
            if limited({"a": row["status"], "b": snap.get("error"), "c": snap.get("start_body")}):
                summary["stopped_on_429"] = True; break
        if summary["stopped_on_429"]:
            break
    if not summary["stopped_on_429"]:
        for rep in range(1, 4):
            m = stream(wid, "안녕하세요. 한 문장으로 인사해 주세요.")
            summary["f04"].append(m); print("F04", json.dumps(m, ensure_ascii=False)[:400], flush=True)
            if limited(m):
                summary["stopped_on_429"] = True; break
    if not summary["stopped_on_429"]:
        # F02: a registered XLSX in a second, under-quota folder; the tool the model chose is recorded as is
        xf = FOLDER.parent / "close03x"; xf.mkdir(parents=True, exist_ok=True)
        shutil.copy(XLSX, xf / "매출 보고서.xlsx")
        for i in range(3):
            (xf / f"memo_{i}.md").write_text(f"# 메모 {i}\n", encoding="utf-8")
        u = pwd.getpwnam("hd2ai-beta-qa")
        for root, dirs, files in os.walk(xf):
            for p in [root, *[os.path.join(root, f) for f in files]]:
                os.chown(p, u.pw_uid, u.pw_gid)
        s2, r2 = call("POST", "/workspaces/open-folder", {"path": str(xf), "name": "CLOSE03X"})
        xw = r2["workspace_id"]
        for _ in range(240):
            s2, st2 = call("GET", f"/workspaces/{xw}/index/status?focus=true")
            if isinstance(st2, dict) and st2.get("scan_state") == "ready" and st2.get("pending", 1) + st2.get("indexing", 1) == 0:
                break
            time.sleep(0.5)
        summary["f02"] = []
        for rep in range(1, 4):
            snap = run(xw, "매출 보고서.xlsx 를 분석해서 시트별 매출 합계를 알려줘")
            row = {"rep": rep, "status": snap.get("status"), "outcome": snap.get("canonical_outcome"),
                   "tools": [(t.get("tool_name"), t.get("status"), t.get("error_code")) for t in snap.get("traces") or []],
                   "answer": (snap.get("answer") or "")[:400]}
            summary["f02"].append(row); (OUT / f"f02_xlsx_rep{rep}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
            print("F02", json.dumps({k: row[k] for k in ("rep", "status", "tools")}, ensure_ascii=False)[:300], row["answer"][:160].replace("\n", " "), flush=True)
            if limited({"a": row["status"], "b": snap.get("error")}):
                summary["stopped_on_429"] = True; break
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str)); print("DONE")


if __name__ == "__main__":
    main()
