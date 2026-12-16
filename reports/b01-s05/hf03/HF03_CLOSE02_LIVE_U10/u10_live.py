"""CLOSE-02 live U10 measurement on the pi QA testbench (qa3, Gateway route hd2ai-beta-qa, product defaults).
Run inside the upstreams unit's network namespace as root:  nsenter -t <MainPID> -n python3 u10_live.py <out_dir> [reps]
Stops at the first sign of HTTP 429 / rate limiting. Self-verification, not independent QA."""
import json, os, pwd, sys, time, uuid, urllib.request, urllib.error
from pathlib import Path

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
REPS = int(sys.argv[2]) if len(sys.argv) > 2 else 3
DESC = json.load(open("/run/hd2ai-beta-qa-upstreams/upstreams.json"))
BASE = DESC["agcore_url"]
HDR = {"X-Service-Token": DESC["agcore_token"], "X-HD2Lab-Service": "hd2ai-beta", "Content-Type": "application/json"}
DATA = Path("/var/lib/hd2ai-beta-qa/upstreams-close02/agcore-data")
FOLDER = DATA / "folders" / "hd2ai-beta-qa" / "qa-admiral" / "u10"
READ_TOOLS = ("read_file", "read_chunk", "read_section", "retrieve", "get_outline", "search")


def call(method, path, body=None, timeout=60):
    req = urllib.request.Request(BASE + path, method=method, headers=HDR,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def corpus():
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / "출장비_규정.md").write_text("# 출장비 규정\n\n" + "\n\n".join(
        f"## 제{i}조\n국내 출장 숙박비 한도는 1박 {80000 + i * 5000}원, 일비 {20000 + i * 1000}원이다. 해외 출장은 별표 {i}에 따른다."
        for i in range(1, 25)), encoding="utf-8")
    (FOLDER / "긴_매뉴얼.md").write_text("# 장비 운영 매뉴얼\n\n" + "\n\n".join(
        f"## {i}장 장비 점검 절차 {i}\n" + (f"점검 항목 {i}-{j}: 전원, 냉각, 로그 확인 후 기록한다. 이상 시 담당자에게 보고한다. " * 6)
        for i in range(1, 61) for j in range(1, 2)), encoding="utf-8")
    for m in ("01", "02"):
        (FOLDER / f"회의록_2025-{m}.md").write_text(f"# 2025-{m} 회의록\n\n- 안건: 예산 {m}\n- 결정: 출장비 기준 유지\n", encoding="utf-8")
    uid = pwd.getpwnam("hd2ai-beta-qa")
    for p in [FOLDER.parent.parent, FOLDER.parent, FOLDER, *FOLDER.iterdir()]:
        os.chown(p, uid.pw_uid, uid.pw_gid)


def open_ws():
    s, r = call("POST", "/workspaces/open-folder", {"path": str(FOLDER), "name": "U10"})
    if s not in (200, 201):
        raise SystemExit(f"open-folder {s} {r}")
    wid = r["workspace_id"]
    for _ in range(240):
        s, st = call("GET", f"/workspaces/{wid}/index/status?focus=true")
        if isinstance(st, dict) and st.get("scan_state") == "ready" and st.get("files_total") and st.get("pending", 1) + st.get("indexing", 1) == 0:
            return wid, st
        time.sleep(0.5)
    raise SystemExit(f"index not ready {st}")


def rate_limited(obj):
    text = json.dumps(obj, ensure_ascii=False).lower()
    return "429" in text or "rate_limit" in text or "rate limited" in text or "too many requests" in text


def run(wid, message, cid=None, history=None):
    body = {"message": message, "conversation_id": cid or f"u10-{uuid.uuid4().hex[:8]}", "workspace_id": wid}
    if history:
        body["history"] = history
    t0 = time.time()
    s, r = call("POST", "/agent/runs", body)
    if s not in (200, 201, 202):
        return {"start_status": s, "start_body": r, "conversation_id": body["conversation_id"]}
    rid = r["run_id"]
    snap = {}
    while time.time() - t0 < 900:
        s, snap = call("GET", f"/agent/runs/{rid}?conversation_id={body['conversation_id']}")
        if isinstance(snap, dict) and snap.get("status") in ("completed", "partial", "failed", "cancelled", "needs_input", "awaiting_approval"):
            break
        time.sleep(1.5)
    snap["_latency_s"] = round(time.time() - t0, 1)
    snap["_conversation_id"] = body["conversation_id"]
    return snap


def classify(traces):
    seen_ok, reads, dups = {}, 0, []
    for t in traces or []:
        name = t.get("tool_name") or t.get("name") or ""
        if not any(k in name for k in READ_TOOLS):
            continue
        reads += 1
        args = t.get("arguments") or t.get("args") or {}
        key = name + json.dumps(args, sort_keys=True, ensure_ascii=False)
        ok = (t.get("status") or t.get("result_status") or "ok") in ("ok", "success", "completed", "succeeded")
        if key in seen_ok:
            dups.append({"tool": name, "args": args, "first_step": seen_ok[key], "step": t.get("step")})
        if ok:
            seen_ok.setdefault(key, t.get("step"))
    return reads, dups


def main():
    corpus()
    wid, st = open_ws()
    summary = {"workspace": wid, "index": {k: st.get(k) for k in ("files_total", "ready", "chunks_total")}, "runs": [], "stopped_on_429": False}
    scenarios = [("S1_single", "출장비_규정.md 요약해줘", None),
                 ("S2_long", "긴_매뉴얼.md 전체 내용을 요약해줘", None),
                 ("S3_followup", "그 파일에서 숙박비 한도만 다시 알려줘", "S1_single"),
                 ("S4_generic", "회의록 요약해줘", None)]
    last = {}
    for rep in range(1, REPS + 1):
        for sid, msg, follow in scenarios:
            hist, cid = None, None
            if follow and follow in last:
                prev = last[follow]
                cid = prev.get("_conversation_id")
                hist = [{"role": "user", "content": "출장비_규정.md 요약해줘"}, {"role": "assistant", "content": prev.get("answer") or ""}]
            snap = run(wid, msg, cid, hist)
            last[sid] = snap
            traces = snap.get("traces") or []
            reads, dups = classify(traces)
            row = {"rep": rep, "scenario": sid, "status": snap.get("status") or snap.get("start_status"), "latency_s": snap.get("_latency_s"),
                   "read_calls": reads, "duplicate_reads": len(dups), "duplicates": dups,
                   "tools": [(t.get("step"), t.get("tool_name"), t.get("arguments")) for t in traces],
                   "answer_head": (snap.get("answer") or "")[:300], "usage": snap.get("usage"), "error": snap.get("error") or snap.get("reason")}
            summary["runs"].append(row)
            (OUT / f"{sid}_rep{rep}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
            print(json.dumps({k: row[k] for k in ("rep", "scenario", "status", "latency_s", "read_calls", "duplicate_reads", "error")}, ensure_ascii=False), flush=True)
            if rate_limited({"status": row["status"], "error": row["error"], "start": snap.get("start_body")}):
                summary["stopped_on_429"] = True
                (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
                print("STOPPED: rate limited", flush=True)
                return
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1, default=str))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
