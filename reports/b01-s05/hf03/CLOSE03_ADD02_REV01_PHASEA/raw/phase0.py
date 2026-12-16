"""CLOSE-03 Phase 0 — QA3 baseline reproduction and instrumentation (Mock LLM / stub DTA; deterministic stack).
Real AGCore (candidate source) + real AGTools (worktree) + stub DTA. Rows of per-request metrics come from boot_phase0.
Usage: phase0.py <run_dir> [label]"""
import base64, io, json, os, statistics, sys, threading, time, urllib.request, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stack as S  # noqa: E402

RUN = Path(sys.argv[1]).resolve(); RUN.mkdir(parents=True, exist_ok=True)
LABEL = sys.argv[2] if len(sys.argv) > 2 else "qa3"
ROOTS = RUN / "roots"
LOG = RUN / "requests.jsonl"
RESULT = {"label": LABEL, "basis": "Mock LLM (stub DTA) / deterministic stack — not a live provider result"}


class Stack(S.Stack):
    def start_agcore(self, extra=None, tag="agcore"):
        orig = S.E2E
        S.E2E = HERE  # boot_phase0.py lives here and execs boot_agcore.py from the same folder
        try:
            src = (HERE / "boot_phase0.py")
            old = HERE / "boot_agcore.py"
            S_boot = S.E2E / "boot_agcore.py"
            # spawn boot_phase0 instead of boot_agcore
            state = self.dir / "agcore-state"
            env = dict(os.environ, PYTHONPATH=S.AGCORE, **S.NO_PROXY_ENV)
            env.update(_agcore_env(self, state))
            env.update(extra or {})
            env["PHASE0_LOG"] = str(LOG)
            p = self._spawn("agcore", [S.PY, "-W", "ignore", str(src), str(S.PORTS["agcore"])], S.AGCORE, env, log_name=tag)
            S.wait(f"http://127.0.0.1:{S.PORTS['agcore']}/api/v1/health", proc=p, timeout=120)
            for _ in range(40):
                self.ag("GET", "/api/v1/commands")
                s, snap = self.ag("GET", "/api/v1/config/tools/snapshot")
                if isinstance(snap, dict) and ((snap.get("providers") or {}).get("agtools") or {}).get("last_sync_ok"):
                    break
                time.sleep(0.5)
        finally:
            S.E2E = orig


def _agcore_env(st, state):
    P = S.PORTS
    return {
        "AGCORE_ENVIRONMENT": "development", "AGCORE_STATE_DIR": str(state),
        "AGCORE_GATEWAY_URL": f"http://127.0.0.1:{P['stub']}", "AGCORE_GATEWAY_SOCKET": "__no_provider_adapter_socket__",
        "AGCORE_GATEWAY_ROUTE": "provider-adapter", "AGCORE_GATEWAY_TOKEN": st.dta_token,
        "AGCORE_DEFAULT_SERVICE": S.SERVICE, "AGCORE_TOOL_POLICY_SERVICE_BINDINGS": f"{S.SERVICE}=admin-full",
        "AGCORE_AGTOOLS_ENABLED": "true", "AGCORE_AGTOOLS_URL": f"http://127.0.0.1:{P['agtools']}/api/v1",
        "AGCORE_AGTOOLS_TOKEN": st.token, "AGCORE_WORKSPACE_ENABLED": "true",
        "AGCORE_WORKSPACE_ALLOWED_SERVICES": S.SERVICE, "AGCORE_SESSION_ATTACHMENT_SERVICES": S.SERVICE,
        "AGCORE_WORKSPACE_STORAGE_ROOT": str(state / "workspace-storage"),
        "AGCORE_WORKSPACE_ALLOWED_ROOTS": f"e2e:{st.roots}:global:rw",
        "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_URL": f"http://127.0.0.1:{P['stub']}",
        "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_ROUTE": "provider-adapter",
        "AGCORE_WORKSPACE_EMBEDDING_GATEWAY_TOKEN": st.dta_token,
        "AGCORE_S05_ADAPTIVE_ENABLED": "1", "AGCORE_R3_LEDGER_BACKEND": "sqlite",
        "AGCORE_R3_LEDGER_PATH": str(st.dir / "workflow_ledger.db"), "AGCORE_ALLOW_MOCK_FALLBACK": "false",
        "E2E_PROBE_LOG": str(st.dir / "probe_calls.jsonl"),
    }


def build_roots():
    import openpyxl
    if ROOTS.exists():
        return
    for name, count in (("WS-L", 20), ("WS-S", 60), ("WS-B", 60)):
        add_notes(name, 0, count)
    wb = openpyxl.Workbook(); ws = wb.active; ws.title = "매출"
    ws.append(["월", "매출", "비용"])
    for m in range(1, 13):
        ws.append([f"{m}월", 100 * m, 40 * m])
    for name in ("WS-L", "WS-S"):
        wb.save(ROOTS / name / "매출 보고서.xlsx")
    (ROOTS / "WS-S" / "같은이름").mkdir(exist_ok=True)
    wb.save(ROOTS / "WS-S" / "같은이름" / "매출 보고서.xlsx")


def add_notes(name, start, stop):
    base = ROOTS / name
    for i in range(start, stop):
        d = base / f"dir{i % 30:02d}" / f"sub{(i // 30) % 5}"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"note_{i:04d}.md").write_text(f"# 노트 {i}\n{name} 문서 {i}의 내용입니다. 키워드 K{i % 97}.\n", encoding="utf-8")


def wait_ready(st, wid, limit=1800):
    x = {}
    for _ in range(limit):
        s, x = st.ag("GET", f"/api/v1/workspaces/{wid}/index/status")
        if isinstance(x, dict) and x.get("scan_state") == "ready" and x.get("files_total") and not x.get("pending") and not x.get("indexing"):
            break
        time.sleep(1)
    return x


def rows_since(n):
    lines = LOG.read_text().splitlines() if LOG.exists() else []
    return [json.loads(x) for x in lines[n:]], len(lines)


def mark():
    return rows_since(0)[1]


def summarize(values):
    v = sorted(x for x in values if x is not None)
    if not v:
        return None
    return {"n": len(v), "p50": round(statistics.median(v) * 1000, 1), "p95": round(v[min(len(v) - 1, int(len(v) * 0.95))] * 1000, 1),
            "max": round(v[-1] * 1000, 1)}


def open_ws(st, name):
    s, r = st.ag("POST", "/api/v1/workspaces/open-folder", {"path": str(ROOTS / name), "name": name})
    assert s in (200, 201), (s, r)
    wid = r["workspace_id"]
    for _ in range(900):
        s, x = st.ag("GET", f"/api/v1/workspaces/{wid}/index/status")
        if isinstance(x, dict) and x.get("scan_state") == "ready" and x.get("files_total") and not x.get("pending") and not x.get("indexing"):
            return wid, x
        time.sleep(1)
    return wid, x


def author(st, wid, n_skills, invalid=True):
    base = f"/api/v1/projects/{wid}/customizations"
    made = {"skills": [], "workflows": [], "rules": [], "errors": []}
    st.ag("POST", base + "/init", {})
    for i in range(n_skills):
        sid = f"ws-skill-{i:02d}"
        text = f"---\nname: {sid}\nversion: 1.0.0\ndescription: Workspace 스킬 {i} 설명\n---\n스킬 {i} 지침입니다.\n"
        s, r = st.ag("PUT", f"{base}/items/skills/{sid}", {"text": text, "draft": True})
        if s != 200:
            made["errors"].append({"put": sid, "status": s, "body": str(r)[:300]}); continue
        for ref in range(2):  # reference files make the skill a multi-file package
            st.ag("PUT", base + "/file", {"path": f".agcore/skills/{sid}/ref{ref}.md", "text": f"참고 {ref}"})
        s2, r2 = st.ag("GET", f"{base}/items/skills")
        h = (r or {}).get("content_hash") or next((it.get("content_hash") for it in (r2 or {}).get("items", []) if it.get("id") == sid), None)
        s3, r3 = st.ag("POST", f"{base}/items/skills/{sid}/activation", {"enabled": True, "expected_content_hash": h})
        (made["skills"] if s3 == 200 else made["errors"]).append(sid if s3 == 200 else {"activate": sid, "status": s3, "body": str(r3)[:300]})
    for i in range(3):
        wf = {"id": f"ws-flow-{i}", "name": f"WS flow {i}", "version": "1.0.0",
              "inputs": [{"name": "subject", "type": "string", "required": True}],
              "steps": [{"step_id": "lookup", "capability": "workspace.rag.search", "input_bindings": {"query": "$context.inputs.subject"}}]}
        s, r = st.ag("PUT", f"{base}/items/workflows/ws-flow-{i}", {"text": json.dumps(wf), "draft": True})
        if s == 200:
            s3, r3 = st.ag("POST", f"{base}/items/workflows/ws-flow-{i}/activation", {"enabled": True, "expected_content_hash": r.get("content_hash")})
            (made["workflows"] if s3 == 200 else made["errors"]).append(f"ws-flow-{i}" if s3 == 200 else {"activate": i, "status": s3, "body": str(r3)[:300]})
        else:
            made["errors"].append({"put_wf": i, "status": s, "body": str(r)[:300]})
    s, r = st.ag("PUT", f"{base}/items/rules/limits", {"text": json.dumps({"rules": [{"key": "limits.max_tool_calls", "value": 20}]})})
    made["rules"].append({"status": s})
    if invalid:
        s, r = st.ag("PUT", base + "/file", {"path": ".agcore/skills/broken-skill/SKILL.md", "text": "no front matter"})
        made["invalid_written"] = s
    return made


def switch(st, wid):
    """What the FE sends when a Workspace conversation becomes active (App.tsx refreshWorkspaceDetails + catalogue)."""
    out, threads = {}, []

    def go(key, method, path, body=None):
        t = time.monotonic(); s, r = st.ag(method, path, body); out[key] = (s, time.monotonic() - t, r)
    for args in (("context", "POST", f"/api/v1/workspaces/{wid}/chat/context", {}),
                 ("files", "GET", f"/api/v1/workspaces/{wid}/files?recursive=true"),
                 ("commands", "GET", f"/api/v1/commands?workspace_id={wid}")):
        th = threading.Thread(target=go, args=args); th.start(); threads.append(th)
    for th in threads:
        th.join()
    return out


def stream_first_event(wid, message, cid=None, timeout=120):
    body = {"message": message, "workspace_id": wid, "conversation_id": cid or f"p0-{uuid.uuid4().hex[:8]}",
            "bind_workspace": True, "stream": True}
    req = urllib.request.Request(f"http://127.0.0.1:{S.PORTS['agcore']}/api/v1/agent/runs", data=json.dumps(body).encode(),
                                 method="POST", headers={**S.HEADERS, "Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    t0 = time.monotonic(); first = None; events = []
    try:
        with opener.open(req, timeout=timeout) as r:
            headers_s = time.monotonic() - t0
            for line in r:
                line = line.decode("utf-8", "replace").strip()
                if line.startswith("event:") or line.startswith("data:"):
                    if first is None:
                        first = time.monotonic() - t0
                    events.append(line[:300])
                if len(events) > 400:
                    break
            status = r.status
    except urllib.error.HTTPError as e:
        return {"status": e.code, "body": e.read()[:500].decode("utf-8", "replace"), "total_s": time.monotonic() - t0}
    return {"status": status, "headers_s": headers_s, "first_event_s": first, "total_s": time.monotonic() - t0,
            "event_types": sorted({e.split(":", 1)[1].strip() for e in events if e.startswith("event:")}),
            "last_events": events[-6:]}


def start_proc_sampler(st):
    """F05: AGCore RSS (KiB) and cumulative CPU seconds, sampled every second with ps (no product change)."""
    import subprocess
    pid = st.procs["agcore"].pid
    samples = RESULT.setdefault("proc_samples", [])
    stop = threading.Event()

    def cpu_seconds(text):
        parts = text.replace("-", ":").split(":")
        total = 0.0
        for part in parts:
            total = total * 60 + float(part)
        return total

    def loop():
        while not stop.is_set():
            try:
                out = subprocess.run(["ps", "-o", "rss=,time=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.split()
                if len(out) >= 2:
                    samples.append({"t": round(time.monotonic(), 2), "rss_kib": int(out[0]), "cpu_s": round(cpu_seconds(out[1]), 2),
                                    "phase": RESULT.get("_phase")})
            except Exception:  # noqa: BLE001
                pass
            stop.wait(1.0)
    threading.Thread(target=loop, daemon=True).start()
    return stop


def summarize_proc():
    by = {}
    for s in RESULT.get("proc_samples", []):
        by.setdefault(s["phase"] or "setup", []).append(s)
    out = {}
    for phase, rows in by.items():
        out[phase] = {"samples": len(rows), "rss_peak_mib": round(max(r["rss_kib"] for r in rows) / 1024, 1),
                      "rss_end_mib": round(rows[-1]["rss_kib"] / 1024, 1),
                      "cpu_s": round(rows[-1]["cpu_s"] - rows[0]["cpu_s"], 2)}
    RESULT["proc_summary"] = out


def main():
    build_roots()
    st = Stack(RUN / "stack", ROOTS)
    try:
        st.start_stub(); st.start_agtools(); st.start_agcore()
        sampler = start_proc_sampler(st)
        n = mark()
        wl, xl = open_ws(st, "WS-L"); ws_, xs = open_ws(st, "WS-S"); wb, xb = open_ws(st, "WS-B")
        RESULT["workspaces"] = {"WS-L": {"id": wl, "files": xl.get("files_total")}, "WS-S": {"id": ws_, "files": xs.get("files_total")},
                                "WS-B": {"id": wb, "files": xb.get("files_total")}}
        SECTIONS = set((os.environ.get("PHASE0_SECTIONS") or "switch,u02,u04,u05").split(","))
        RESULT["sections"] = sorted(SECTIONS)
        RESULT["authoring"] = {"WS-L": author(st, wl, 6), "WS-S": author(st, ws_, 2, invalid=False)}
        add_notes("WS-L", 20, 3000)  # the large Workspace grows after its control plane was authored
        t = time.monotonic(); s, r = st.ag("POST", f"/api/v1/workspaces/{wl}/sync", {})
        xl = wait_ready(st, wl)
        RESULT["WS-L_sync"] = {"status": s, "ready_s": round(time.monotonic() - t, 1), "files": xl.get("files_total")}
        RESULT["workspaces"]["WS-L"]["files"] = xl.get("files_total")
        # --- U01/U03: cold then warm A->B->A switches (20 cycles)
        n = mark()
        RESULT["_phase"] = "switch"
        if "switch" in SECTIONS:
            first = switch(st, wl)
            RESULT["cold_first_switch_WS-L"] = {k: {"status": v[0], "ms": round(v[1] * 1000, 1)} for k, v in first.items()}
            n = mark()
            RESULT["cycles"] = int(os.environ.get("PHASE0_CYCLES", "20"))
            for _ in range(RESULT["cycles"]):
                switch(st, ws_); switch(st, wl)
            rows, _ = rows_since(n)
            per = {}
            for r in rows:
                key = r["path"].split("/")[-1] if "/workspaces/" in r["path"] else r["path"].split("/api/v1/")[-1]
                wsid = "WS-L" if wl in r["path"] + r["query"] else "WS-S" if ws_ in r["path"] + r["query"] else "?"
                per.setdefault(f"{key}@{wsid}", []).append(r)
            RESULT["warm_switch"] = {k: {"latency": summarize([r.get("total_s") for r in v]),
                                         "recursive_calls_per_request": summarize([r.get("recursive_calls", 0) / 1000 for r in v]),
                                         "recursive_list_s": summarize([r.get("recursive_s", 0) for r in v]),
                                         "loop_lag": summarize([r.get("loop_lag_max_s") for r in v])} for k, v in sorted(per.items())}
        RESULT["_phase"] = "u02"
        if "u02" in SECTIONS:
            # --- U02: catalogue vs authored snapshot
            s, cat = st.ag("GET", f"/api/v1/commands?workspace_id={wl}")
            dyn = cat.get("dynamic", {}) if isinstance(cat, dict) else {}
            RESULT["U02_catalogue"] = {"skills": sorted((x["name"], x.get("scope")) for x in dyn.get("skills", [])),
                                       "workflows": sorted((x["id"], x.get("source"), x.get("valid")) for x in dyn.get("workflows", [])),
                                       "conflicts": dyn.get("skill_conflicts"), "errors": dyn.get("errors"),
                                       "authored": RESULT["authoring"]["WS-L"]}
            # fault injection: make one active skill unreadable on disk, then list again
            victim = ROOTS / "WS-L" / ".agcore" / "skills" / "ws-skill-00" / "SKILL.md"
            if victim.exists():
                mode = victim.stat().st_mode; victim.chmod(0)
                st.ag("POST", f"/api/v1/workspaces/{wl}/sync", {})
                time.sleep(2)
                s, cat2 = st.ag("GET", f"/api/v1/commands?workspace_id={wl}")
                d2 = cat2.get("dynamic", {}) if isinstance(cat2, dict) else {}
                RESULT["U02_fault_unreadable_skill"] = {"status": s, "skills": sorted(x["name"] for x in d2.get("skills", [])),
                                                        "errors": d2.get("errors"), "catalogue_status": cat2.get("catalogue_status") if isinstance(cat2, dict) else None}
                victim.chmod(mode)
        RESULT["_phase"] = "u04"
        if "u04" in SECTIONS:
            # --- U04: first SSE latency, idle and under indexing load
            U4N = int(os.environ.get("PHASE0_U04_N", "5")); n = mark()
            S_ids = lambda **kw: st.control({"ids": kw})
            S_ids(ws=wl)
            RESULT["U04_idle"] = [stream_first_event(wl, "안녕하세요") for _ in range(U4N)]
            st.ag("POST", f"/api/v1/workspaces/{wl}/index/reindex", {})
            RESULT["U04_under_reindex"] = [stream_first_event(wl, "안녕하세요") for _ in range(U4N)]
            rows, _ = rows_since(n)
            RESULT["U04_server_rows"] = [{k: r.get(k) for k in ("status", "start_s", "first_sse_s", "total_s", "recursive_calls", "recursive_s", "loop_lag_max_s", "stages")}
                                         for r in rows if r["path"].endswith("/agent/runs")]
            if int(os.environ.get("PHASE0_QUIESCE_S", "0")):
                RESULT["_phase"] = "quiesce"  # REV.01 A0: RSS after the load stops (reindex/runs settle)
                time.sleep(int(os.environ["PHASE0_QUIESCE_S"]))
        RESULT["_phase"] = "u05"
        if "u05" in SECTIONS:
            # --- U05: office.xlsx.analyze references (scripted tool call, real AGTools)
            s, files = st.ag("GET", f"/api/v1/workspaces/{ws_}/files?recursive=true")
            items = files.get("files", files.get("items", [])) if isinstance(files, dict) else files
            xl_ids = [f for f in items or [] if str(f.get("name", "")).endswith(".xlsx")]
            RESULT["U05_xlsx_files"] = [{"file_id": f.get("file_id"), "path": f.get("relative_path") or f.get("path")} for f in xl_ids]
            variants = []
            top = next((f for f in xl_ids if "/" not in (f.get("relative_path") or f.get("path") or "").strip("/")), xl_ids[0] if xl_ids else {})
            for label, args in (("flat_path", {"file_ref": "매출 보고서.xlsx"}), ("flat_file_id", {"file_ref": top.get("file_id")}),
                                ("params_path", {"params": {"file_ref": "매출 보고서.xlsx"}}),
                                ("params_file_id", {"params": {"file_ref": top.get("file_id")}}),
                                ("nested_path", {"file_ref": "같은이름/매출 보고서.xlsx"}),
                                ("bad_id", {"file_ref": "wf_doesnotexist"}), ("traversal", {"file_ref": "../WS-L/매출 보고서.xlsx"})):
                st.control({"ids": {"ws": ws_, "call": {"name": "office.xlsx.analyze", "args": args}}})
                s, run = st.ag("POST", "/api/v1/agent/runs", {"message": "[P0CALL] 매출 분석", "workspace_id": ws_,
                                                              "conversation_id": f"p0-u05-{uuid.uuid4().hex[:6]}", "bind_workspace": True})
                rid = (run or {}).get("run_id")
                snap = {}
                for _ in range(60):
                    s2, snap = st.ag("GET", f"/api/v1/agent/runs/{rid}")
                    if isinstance(snap, dict) and snap.get("status") in ("completed", "failed", "partial", "cancelled", "needs_input", "awaiting_approval"):
                        break
                    time.sleep(1)
                tr = (snap.get("traces") or [{}])[0] if isinstance(snap, dict) else {}
                variants.append({"variant": label, "start": s, "status": snap.get("status") if isinstance(snap, dict) else None,
                                 "tool_status": tr.get("status"), "error_code": tr.get("error_code"), "error": str(tr.get("error_message") or "")[:300],
                                 "answer": (snap.get("answer") or "")[:600] if isinstance(snap, dict) else ""})
            RESULT["U05_variants"] = variants
    finally:
        try:
            summarize_proc()
        except Exception:  # noqa: BLE001
            pass
        (RUN / "phase0_result.json").write_text(json.dumps(RESULT, ensure_ascii=False, indent=1, default=str))
        st.stop_all()
    print(json.dumps({k: RESULT[k] for k in RESULT if k not in ("warm_switch",)}, ensure_ascii=False, default=str)[:3000])


if __name__ == "__main__":
    main()
