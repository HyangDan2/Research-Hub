"""CLOSE-02 E2E Tier 1 on the candidate source (AGCore 2aa8f5f+, AGTools fix/b01-s05-agentic-uat-hf03),
stub DTA (Mock LLM + stub embeddings), WS-S corpus. HTTP level, not the packaged GUI.

Usage: python tier1.py <evidence_dir> [scenario ...]   (default: all Tier 1 scenarios)
Each scenario writes <evidence_dir>/<ID>.json as soon as it finishes.
"""
import json, shutil, sys, time, traceback, uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stack import Stack, jsonl, http, PORTS, HEADERS  # noqa: E402

E2E = Path(__file__).resolve().parent
ROOTS = E2E / "roots"
EV = Path(sys.argv[1])
EV.mkdir(parents=True, exist_ok=True)
ONLY = set(sys.argv[2:])
TERMINAL = {"completed", "partial", "failed", "cancelled", "needs_input"}
RUN_CID = {}


def q(rid):
    return f"?conversation_id={RUN_CID[rid]}" if rid in RUN_CID else ""


class Scenario:
    def __init__(self, sid, title):
        self.sid, self.title, self.checks, self.data, self.t0 = sid, title, [], {}, time.time()

    def check(self, name, ok, detail=None):
        self.checks.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": sorted(detail) if isinstance(detail, set) else detail})
        print(f"  {'PASS' if ok else 'FAIL'} {self.sid} {name}" + ("" if ok else f" :: {str(detail)[:300]}"), flush=True)
        return ok

    def save(self, error=None, verdict=None):
        fails = [c for c in self.checks if c["result"] == "FAIL"]
        v = verdict or ("ERROR" if error else ("FAIL" if fails else "PASS"))
        out = {"id": self.sid, "title": self.title, "verdict": v, "duration_s": round(time.time() - self.t0, 1),
               "environment": "candidate source over HTTP (AGCore+AGTools), stub DTA Mock LLM + stub embeddings; not the packaged GUI",
               "checks": self.checks, "data": self.data, "error": error}
        (EV / f"{self.sid}.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=lambda o: sorted(o) if isinstance(o, set) else str(o)))
        print(f"== {self.sid} {v}", flush=True)
        return v


def run_chat(st, msg, ws=None, cid=None, refs=None):
    body = {"message": msg, "conversation_id": cid or f"e2e-{uuid.uuid4().hex[:8]}"}
    if ws:
        body["workspace_id"] = ws
    if refs:
        body["context_refs"] = refs
    s, r = st.ag("POST", "/api/v1/agent/runs", body)
    if s not in (200, 201, 202):
        raise RuntimeError(f"run start {s} {r}")
    RUN_CID[r["run_id"]] = body["conversation_id"]
    return r["run_id"], body["conversation_id"]


def snap(st, rid):
    return st.ag("GET", f"/api/v1/agent/runs/{rid}{q(rid)}")[1]


def wait_run(st, rid, statuses, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        s = snap(st, rid)
        if isinstance(s, dict) and s.get("status") in statuses:
            return s
        time.sleep(0.3)
    raise TimeoutError(f"{rid} not in {statuses}: {s.get('status') if isinstance(s, dict) else s}")


def approve(st, rid, pa):
    return st.ag("POST", f"/api/v1/agent/runs/{rid}/approve{q(rid)}", {
        "decision": "approve", "tool_name": pa["tool_name"], "expected_approval_id": pa["approval_id"],
        "expected_args_hash": pa["args_hash"]})


def events(st, rid):
    s, raw = http("GET", f"http://127.0.0.1:{PORTS['agcore']}/api/v1/agent/runs/{rid}/events{q(rid)}", timeout=5)
    names = []
    if isinstance(raw, str):
        names = [l[7:].strip() for l in raw.splitlines() if l.startswith("event: ")]
    return names


def llm(st, tag, since=0.0):
    return [r for r in jsonl(st.dir / "llm_calls.jsonl") if r["tag"] == tag and r["ts"] >= since]


def embed_total(st, since=0.0):
    return sum(r["n"] for r in jsonl(st.dir / "embed_calls.jsonl") if r["ts"] >= since)


def parse_posts(st):
    log = (st.dir / "agtools.log").read_text(errors="replace") if (st.dir / "agtools.log").exists() else ""
    return sum(1 for l in log.splitlines() if '"POST /api/v1/documents' in l)


def tool_results(s):
    return [t for t in (s.get("traces") or [])]


def open_ws(st, folder, name):
    s, ws = st.ag("POST", "/api/v1/workspaces/open-folder", {"path": str(folder), "name": name})
    if s not in (200, 201):
        raise RuntimeError(f"open {s} {ws}")
    return ws["workspace_id"]


def wait_indexed(st, wid, timeout=240):
    end = time.time() + timeout
    while time.time() < end:
        s, stt = st.ag("GET", f"/api/v1/workspaces/{wid}/index/status?focus=true")
        if isinstance(stt, dict) and stt.get("scan_state") == "ready" and stt.get("files_total") and \
                stt.get("pending", 1) + stt.get("indexing", 1) == 0:
            return stt
        time.sleep(1)
    raise TimeoutError(f"index {wid}")


def file_id(st, wid, name):
    s, files = st.ag("GET", f"/api/v1/workspaces/{wid}/files?recursive=true")
    items = files.get("items", files) if isinstance(files, dict) else files
    for f in items or []:
        if f.get("name") == name or (f.get("path") or "").lstrip("/") == name:
            return f["file_id"]
    raise KeyError(name)


def want(sid):
    return not ONLY or sid in ONLY


# ============================================================================ session A (revision unknown)
def session_a():
    st = Stack(E2E / "runs" / "A", ROOTS)
    st.control(revision="REVISION_UNKNOWN", embed_delay=0, embed_mode="ok")
    st.start_stub(); st.start_agtools(); st.start_agcore()
    try:
        ws_s = open_ws(st, ROOTS / "WS-S", "WS-S")
        ws_s8 = open_ws(st, ROOTS / "WS-S8", "WS-S8")
        st_s, st_s8 = wait_indexed(st, ws_s), wait_indexed(st, ws_s8)
        base = {"ws_s": ws_s, "ws_s8": ws_s8, "status_ws_s": st_s, "status_ws_s8": st_s8}
        (EV / "setup_A.json").write_text(json.dumps(base, ensure_ascii=False, indent=2))

        if want("E08"):
            sc = Scenario("E08", '"A 보고서 요약해줘" with only A_보고서.pdf matching (WS-S8)')
            try:
                st.ids(ws=ws_s8)
                t = time.time()
                rid, _ = run_chat(st, "[E08] A 보고서 요약해줘", ws_s8)
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E08", t)
                retrieve = [r for r in rows if r["action"] == "call"]
                notes = [n for r in rows for n in r["system_notes"] if "지목한 파일" in n]
                sc.data.update(run_id=rid, status=s["status"], answer=s.get("answer"), llm=rows)
                sc.check("run completed", s["status"] in ("completed", "partial"), s["status"])
                sc.check("named-file scope note injected for A_보고서.pdf", bool(notes) and "A_보고서.pdf" in notes[0], notes)
                sc.check("model's retrieve call had no file_ids (scope applied server-side)",
                         bool(retrieve) and not (retrieve[0]["args"] or {}).get("file_ids"), retrieve[:1])
                cited = set(x.strip() for x in (s.get("answer") or "").split("출처:")[-1].split(","))
                sc.check("cited files == {A_보고서.pdf}", cited == {"A_보고서.pdf"}, cited)
                sc.data["UAT-DEFERRED"] = "summary quality (AD-1.1)"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E09"):
            sc = Scenario("E09", '"A 보고서" with several candidates (WS-S): ask, never widen')
            try:
                st.ids(ws=ws_s)
                t = time.time()
                rid, _ = run_chat(st, "[E09] A 보고서 요약해줘", ws_s)
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E09", t)
                sc.data.update(run_id=rid, status=s["status"], answer=s.get("answer"), llm=rows)
                sc.check("candidates note injected (several files)", any("여러 개입니다" in n for r in rows for n in r["system_notes"]))
                sc.check("no tool call / no file read", all(r["action"] == "say" for r in rows) and not s.get("traces"), rows)
                sc.check("answer asks which file", "어느 파일" in (s.get("answer") or ""), s.get("answer"))
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E11"):
            sc = Scenario("E11", "Workspace run without attachment: '목차 보여줘'")
            try:
                wf = file_id(st, ws_s, "A_보고서_부록.pdf")
                st.ids(ws=ws_s, wf=wf)
                t = time.time()
                rid, _ = run_chat(st, "[E11] A_보고서_부록 목차 보여줘", ws_s)
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E11", t)
                offered = rows[0]["offered"] if rows else []
                failed = [tr for tr in s.get("traces") or [] if tr.get("status") == "failed"]
                sc.data.update(run_id=rid, status=s["status"], offered=offered, traces=s.get("traces"), llm=rows)
                sc.check("document.* tools not offered", not [n for n in offered if n.startswith("document")], offered)
                sc.check("workspace read used, no failure", not failed and any(r.get("tool", "").startswith("workspace") for r in rows if r["action"] == "call"), failed)
                sc.check("run completed", s["status"] in ("completed", "partial"), s["status"])
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E12"):
            sc = Scenario("E12", "attachment + Workspace: document.* by attachment id only")
            try:
                cid = f"e2e-e12-{uuid.uuid4().hex[:6]}"
                code0, bound = st.ag("PUT", f"/api/v1/conversations/{cid}/workspace", {"workspace_id": ws_s})
                sc.data["bind"] = {"status": code0, "body": bound}
                import urllib.request
                boundary = "----e2e" + uuid.uuid4().hex
                data = (ROOTS / "WS-S" / "docx" / "manual_0.docx").read_bytes()
                body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"manual_0.docx\"\r\n"
                        "Content-Type: application/vnd.openxmlformats-officedocument.wordprocessingml.document\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
                s, up = http("POST", f"http://127.0.0.1:{PORTS['agcore']}/api/v1/conversations/{cid}/attachments", body,
                             headers={"Content-Type": f"multipart/form-data; boundary={boundary}"}, raw=True)
                sc.data["upload"] = {"status": s, "body": up}
                att = (up or {}).get("document_id") or (up or {}).get("attachment_id") or (up or {}).get("id")
                if not att:
                    raise RuntimeError(f"upload failed {s} {up}")
                for _ in range(60):
                    s2, info = st.ag("GET", f"/api/v1/conversations/{cid}/attachments")
                    items = info.get("items", info) if isinstance(info, dict) else info
                    row = next((i for i in items or [] if att in json.dumps(i)), None) if isinstance(items, list) else None
                    if row is None and isinstance(info, dict):
                        row = next((i for i in info.get("attachments", []) if att in json.dumps(i)), None)
                    if row and (row.get("readable") or str(row.get("parse_status")).lower() in ("ready", "parsed", "completed", "succeeded")):
                        break
                    time.sleep(1)
                sc.data["attachment_row"] = row
                wf = file_id(st, ws_s, "A_보고서.pdf")
                st.ids(ws=ws_s, wf=wf, att=att)
                t = time.time()
                rid, _ = run_chat(st, "[E12] 첨부 문서 목차 보여줘", ws_s, cid=cid, refs=[att])
                s = wait_run(st, rid, TERMINAL, timeout=90)
                rows = llm(st, "E12", t)
                tr = s.get("traces") or []
                sc.data.update(run_id=rid, status=s["status"], traces=tr, llm=rows)
                first = tr[0] if tr else {}
                seen = next((r.get("last_tool_result") or "" for r in rows if r["step"] == 1), "")   # what the model received
                sc.check("wf_ id on document.* -> reference_type_mismatch (failed trace, nothing read)",
                         "reference_type_mismatch" in seen and first.get("status") == "failed", seen[:400])
                sc.check("suggests workspace_read_file / workspace.read_file", "workspace_read_file" in seen or "workspace.read_file" in seen, seen[:600])
                second = tr[1] if len(tr) > 1 else {}
                sc.check("document.* with the attachment id succeeds", second.get("status") in ("completed", "succeeded", "ok", "success"), second)
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E18"):
            sc = Scenario("E18", "Workspace chat: skill draft -> approve -> activate -> approve -> /skills -> /skill")
            try:
                st.ids(ws=ws_s, skill_id="yay-greeting")
                t = time.time()
                rid, cid = run_chat(st, "[E18] 인사하면 Yay라고 답하는 스킬 만들어줘", ws_s)
                cards = []
                for _ in range(2):
                    s = wait_run(st, rid, TERMINAL | {"awaiting_approval"})
                    if s["status"] != "awaiting_approval":
                        break
                    pa = s["pending_approval"]
                    cards.append(pa["tool_name"])
                    code, resp = approve(st, rid, pa)
                    sc.check(f"approve {pa['tool_name']} accepted", code == 200, resp)
                    time.sleep(0.5)
                s = wait_run(st, rid, TERMINAL)
                sc.data.update(run_id=rid, status=s["status"], cards=cards, traces=s.get("traces"))
                sc.check("approval cards: skill_draft_save then item_activate",
                         cards == ["project.skill_draft_save", "project.item_activate"], cards)
                sc.check("run completed", s["status"] in ("completed", "partial"), s["status"])
                code, cat = st.ag("GET", f"/api/v1/commands?workspace_id={ws_s}")
                skills = [k.get("name") or k.get("id") for k in ((cat or {}).get("dynamic") or {}).get("skills", [])]
                sc.data["catalogue_skills"] = skills
                sc.check("/skills lists yay-greeting immediately", "yay-greeting" in skills, skills)
                rid2, _ = run_chat(st, "/skill yay-greeting [E18] 안녕하세요", ws_s, cid=cid)
                s2 = wait_run(st, rid2, TERMINAL)
                sc.data.update(skill_run=rid2, skill_answer=s2.get("answer"))
                sc.check("/skill yay-greeting runs with the skill's instructions (answer 'Yay')", (s2.get("answer") or "").strip().startswith("Yay"), s2.get("answer"))
                sc.data["UAT-DEFERRED"] = "natural-language understanding of the request (AD-1.1)"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E22"):
            sc = Scenario("E22", "approval card left 60 s, then approved (TTL 300 s)")
            try:
                nonce = uuid.uuid4().hex[:6]
                st.ids(ws=ws_s, nonce=nonce)
                rid, _ = run_chat(st, "[E22] 승인 테스트 파일 만들어줘", ws_s)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                sc.check("paused for approval", s["status"] == "awaiting_approval", s["status"])
                waiting = [t for t in s.get("traces") or [] if t.get("status") == "awaiting_approval"]
                sc.check("tool step is 'awaiting_approval' (not failed)", bool(waiting) and not [t for t in s.get("traces") or [] if t.get("status") == "failed"], s.get("traces"))
                time.sleep(60)
                s = snap(st, rid)
                sc.check("still awaiting after 60 s, no failure", s["status"] == "awaiting_approval" and not [t for t in s.get("traces") or [] if t.get("status") == "failed"], s["status"])
                sc.check("no recovery hint while waiting", not s.get("recovery") and "recovery" not in json.dumps(s.get("traces"), ensure_ascii=False), s.get("recovery"))
                code, resp = approve(st, rid, s["pending_approval"])
                sc.check("approve accepted", code == 200, resp)
                s = wait_run(st, rid, TERMINAL)
                path = ROOTS / "WS-S" / "out" / f"e22-{nonce}.md"
                sc.data.update(run_id=rid, status=s["status"], traces=s.get("traces"), approval_decisions=s.get("approval_decisions"))
                sc.check("completed after approval", s["status"] in ("completed", "partial"), s["status"])
                sc.check("file written exactly once", path.exists() and len(s.get("approval_decisions") or []) == 1, str(path))
                sc.check("no run.failed event", "run.failed" not in events(st, rid))
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E25"):
            sc = Scenario("E25", "a tool answers approval_required mid-execution (harness probe tool)")
            try:
                nonce = uuid.uuid4().hex[:6]
                st.ids(ws=ws_s, nonce=nonce)
                rid, _ = run_chat(st, "[E25] 프로브 실행", ws_s)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                sc.data["paused"] = {"status": s["status"], "traces": s.get("traces")}
                sc.check("paused for approval", s["status"] == "awaiting_approval", s["status"])
                sc.check("no failed trace while waiting", not [t for t in s.get("traces") or [] if t.get("status") == "failed"], s.get("traces"))
                cards = []
                for _ in range(3):
                    if s["status"] != "awaiting_approval":
                        break
                    cards.append({"approval_id": s["pending_approval"]["approval_id"], "traces": s.get("traces")})
                    code, resp = approve(st, rid, s["pending_approval"])
                    sc.check(f"approve #{len(cards)} accepted", code == 200, resp)
                    time.sleep(1.0)
                    s = wait_run(st, rid, TERMINAL | {"awaiting_approval"})
                    if s["status"] == "awaiting_approval" and s["pending_approval"]["approval_id"] == cards[-1]["approval_id"]:
                        time.sleep(2); s = snap(st, rid)
                sc.data["cards"] = cards
                sc.check("a single approval card", len(cards) == 1, len(cards))
                calls = [c for c in jsonl(st.dir / "probe_calls.jsonl") if c["name"] == nonce]
                sc.data.update(run_id=rid, status=s["status"], probe_calls=calls, traces=s.get("traces"))
                sc.check("executed exactly once after approval", [c["result"] for c in calls].count("executed") == 1, calls)
                sc.check("completed", s["status"] in ("completed", "partial"), s["status"])
                sc.data["note"] = "probe tool registered by the E2E launcher (boot_agcore.py), stands in for AGTools/MCP"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        # ---------------------------------------------------------------- E03 (unknown revision) + E04
        if want("E03") or want("E04"):
            sc = Scenario("E03u", "restart, reopen unchanged WS-S (revision unknown)")
            try:
                pre = wait_indexed(st, ws_s)
                parse0 = parse_posts(st)
                st.stop("agcore")
                mark = time.time()
                st.start_agcore(tag="agcore-r1")
                t0 = time.time()
                stt = wait_indexed(st, ws_s, timeout=60)
                scan_s = time.time() - t0
                time.sleep(15)
                stt = st.ag("GET", f"/api/v1/workspaces/{ws_s}/index/status?focus=true")[1]
                emb = stt.get("embedder") or {}
                code, search = st.ag("GET", f"/api/v1/workspaces/{ws_s}/search?q=%EC%B6%9C%EC%9E%A5%EB%B9%84%20%EC%A0%95%EC%82%B0&mode=hybrid")
                sc.data.update(before=pre, after=stt, scan_seconds=round(scan_s, 2), search=search)
                sc.check("re-embedding after restart = 0 (stub calls)", embed_total(st, mark) == 0, embed_total(st, mark))
                sc.check("re-parse after restart = 0 (AGTools uploads)", parse_posts(st) == parse0, parse_posts(st) - parse0)
                sc.check("reindex_required stated (reason revision_unknown_restart)", emb.get("index_state") == "reindex_required", emb)
                sc.check("keyword search works", code == 200 and (search or {}).get("total_matches", 0) > 0,
                         {k: (search or {}).get(k) for k in ("mode_effective", "total_matches", "degradation_reason", "semantic_coverage")})
                sc.check("scan ready <= 10 s", scan_s <= 10, scan_s)
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

            sc = Scenario("E04", "after restart, add 5 new files (revision unknown)")
            try:
                before = st.ag("GET", f"/api/v1/workspaces/{ws_s}/index/status")[1]
                mark = time.time()
                new_dir = ROOTS / "WS-S" / "e04"
                new_dir.mkdir(exist_ok=True)
                for i in range(5):
                    (new_dir / f"new_{i}.md").write_text(f"신규 문서 {i}: 원격 근무 신청은 3일 전까지 한다. 코드 E04-{i}.", encoding="utf-8")
                st.ag("POST", f"/api/v1/workspaces/{ws_s}/sync", {})
                stt = wait_indexed(st, ws_s, timeout=120)
                emb = stt.get("embedder") or {}
                calls = embed_total(st, mark)
                code, search = st.ag("GET", f"/api/v1/workspaces/{ws_s}/search?q=%EC%9B%90%EA%B2%A9%20%EA%B7%BC%EB%AC%B4%20%EC%8B%A0%EC%B2%AD&mode=hybrid&top_k=20")
                vec = sorted({r["file_name"] for r in (search or {}).get("results", []) if "vector" in (r.get("matched_by") or [])})
                sc.data.update(before=before, after=stt, embed_inputs=calls, search=search)
                sc.check("5 new files READY", stt.get("files_total", 0) - before.get("files_total", 0) == 5 and stt.get("failed", 0) == 0, stt)
                sc.check("new files embedded (active_vectors grew by their chunks)", (emb.get("active_vectors") or 0) >= 5, emb)
                sc.check("old vectors still wait (missing_vectors = pre-restart chunks)", emb.get("missing_vectors") == (before.get("embedder") or {}).get("missing_vectors"), emb)
                sc.check("AD-4: search returns K2 vector hits for the new files", set(vec) >= {f"new_{i}.md" for i in range(5)}, vec)
                cov = (search or {}).get("semantic_coverage") or {}
                sc.check("AD-4: response says semantic search covers some files", cov.get("state") == "partial" and "재색인 필요" in (cov.get("message") or ""), cov)
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        # ---------------------------------------------------------------- E23 (TTL 60 s)
        if want("E23"):
            sc = Scenario("E23", "approval left past TTL (60 s test TTL): needs_input, renew, approve")
            try:
                st.stop("agcore")
                st.start_agcore(extra={"E2E_APPROVAL_TTL": "60"}, tag="agcore-ttl60")
                nonce = uuid.uuid4().hex[:6]
                st.ids(ws=ws_s, nonce=nonce)
                rid, cid = run_chat(st, "[E23] 승인 만료 테스트 파일 만들어줘", ws_s)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                first = (s.get("pending_approval") or {}).get("approval_id")
                s = wait_run(st, rid, {"needs_input"} | (TERMINAL - {"needs_input"}), timeout=90)
                ev = events(st, rid)
                sc.data.update(expired=s, events_after_expiry=ev)
                sc.check("expired into needs_input (approval_expired)", s["status"] == "needs_input" and s.get("termination_reason") == "approval_expired", s.get("termination_reason"))
                sc.check("no run.failed, error null", "run.failed" not in ev and s.get("error") is None, ev)
                sc.check("no failed trace", not [t for t in s.get("traces") or [] if t.get("status") == "failed"], s.get("traces"))
                agc = (st.dir / "agcore-ttl60.log").read_text(errors="replace")
                sc.check("no ON_ERROR hook dispatch logged", "on_error" not in agc.lower(), None)
                code, ren = st.ag("POST", f"/api/v1/agent/runs/{rid}/approval/renew{q(rid)}", {})
                sc.check("renew -> new card", code == 200 and (ren.get("pending_approval") or {}).get("approval_id") not in (None, first), ren)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                code, resp = approve(st, rid, s["pending_approval"])
                sc.check("approve new card accepted", code == 200, resp)
                s = wait_run(st, rid, TERMINAL - {"needs_input"})
                sc.data.update(final=s)
                sc.check("completed", s["status"] in ("completed", "partial"), s["status"])
                sc.check("written once", (ROOTS / "WS-S" / "out" / f"e23-{nonce}.md").exists() and len(s.get("approval_decisions") or []) == 1)
                sc.data["archive_note"] = "conversation archive status mapping covered by unit tests (archive_status_for); the HTTP run here has no FE sync"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        # ---------------------------------------------------------------- E06 (questions during indexing)
        if want("E06"):
            sc = Scenario("E06", "10 questions while indexing (~30%), stub embedding delay 2 s")
            try:
                dst = ROOTS / "WS-S6"
                if not dst.exists():
                    shutil.copytree(ROOTS / "WS-S", dst, ignore=shutil.ignore_patterns("out", "e04"))
                st.control(embed_delay=2)
                ws6 = open_ws(st, dst, "WS-S6")
                st.ids(ws=ws6)
                frac = 0
                for _ in range(300):
                    stt = st.ag("GET", f"/api/v1/workspaces/{ws6}/index/status?focus=true")[1]
                    tot = stt.get("files_total") or 0
                    frac = (stt.get("ready", 0) + stt.get("partial", 0)) / tot if tot else 0
                    if tot and frac >= 0.3:
                        break
                    time.sleep(0.5)
                sc.data["start_progress"] = {"fraction": round(frac, 3), "status": stt}
                lat, answers, errors = [], [], 0
                for i in range(10):
                    t = time.time()
                    try:
                        rid, _ = run_chat(st, "[E06] 이 워크스페이스에 뭐 있어?", ws6)
                        s = wait_run(st, rid, TERMINAL, timeout=60)
                        answers.append({"run": rid, "status": s["status"], "answer": s.get("answer")})
                        if s["status"] not in ("completed", "partial"):
                            errors += 1
                    except Exception as exc:
                        errors += 1
                        answers.append({"error": repr(exc)})
                    lat.append(time.time() - t)
                lat_sorted = sorted(lat)
                p95 = lat_sorted[min(len(lat_sorted) - 1, int(round(0.95 * len(lat_sorted) + 0.5)) - 1)]
                sc.data.update(latencies_s=[round(x, 2) for x in lat], p95_s=round(p95, 2), answers=answers)
                sc.check("10/10 answered, turn errors 0", errors == 0 and len(answers) == 10, errors)
                sc.check("p95 <= 8 s (stub delay 2 s)", p95 <= 8, round(p95, 2))
                sc.check("answers state progress / partial results", sum("색인 진행 중" in (a.get("answer") or "") for a in answers) >= 1,
                         [a.get("answer") for a in answers][:3])
                st.control(embed_delay=0)
                sc.save()
            except Exception:
                st.control(embed_delay=0)
                sc.save(error=traceback.format_exc())
    finally:
        st.stop_all()


# ============================================================================ session B (fixed revision)
def session_b():
    st = Stack(E2E / "runs" / "B", ROOTS)
    st.control(revision="sha256:e2e0fixed0revision", embed_delay=0, embed_mode="ok")
    st.start_stub(); st.start_agtools(); st.start_agcore()
    sc = Scenario("E03f", "restart, reopen unchanged WS-S8 (revision fixed)")
    try:
        dst = ROOTS / "WS-S8b"
        if not dst.exists():
            shutil.copytree(ROOTS / "WS-S8", dst)
        ws = open_ws(st, dst, "WS-S8b")
        pre = wait_indexed(st, ws)
        parse0 = parse_posts(st)
        st.stop("agcore")
        mark = time.time()
        st.start_agcore(tag="agcore-r1")
        t0 = time.time()
        stt = wait_indexed(st, ws, timeout=60)
        scan_s = time.time() - t0
        time.sleep(10)
        stt = st.ag("GET", f"/api/v1/workspaces/{ws}/index/status?focus=true")[1]
        emb = stt.get("embedder") or {}
        reembedded = embed_total(st, mark)          # measured before the search (a search embeds its query once)
        q_mark = time.time()
        code, search = st.ag("GET", f"/api/v1/workspaces/{ws}/search?q=%EC%B6%9C%EC%9E%A5%EB%B9%84%20%EC%A0%95%EC%82%B0&mode=hybrid")
        sc.data.update(before=pre, after=stt, scan_seconds=round(scan_s, 2), search_mode=(search or {}).get("mode_effective"),
                       query_embedding_inputs=embed_total(st, q_mark))
        sc.check("re-embedding = 0", reembedded == 0, reembedded)
        sc.check("re-parse = 0", parse_posts(st) == parse0)
        sc.check("index_state active, missing_vectors 0", emb.get("index_state") == "active" and emb.get("missing_vectors") == 0, emb)
        sc.check("hybrid search uses vectors", (search or {}).get("mode_effective") == "hybrid", search)
        sc.check("scan ready <= 10 s", scan_s <= 10, scan_s)
        sc.save()
    except Exception:
        sc.save(error=traceback.format_exc())
    finally:
        st.stop_all()


if __name__ == "__main__":
    if not ONLY or ONLY & {"E03", "E04", "E06", "E08", "E09", "E11", "E12", "E18", "E22", "E23", "E25"}:
        session_a()
    if not ONLY or "E03" in ONLY or "E03f" in ONLY:
        session_b()
