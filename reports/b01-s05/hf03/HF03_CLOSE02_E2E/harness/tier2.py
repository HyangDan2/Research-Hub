"""CLOSE-02 E2E Tier 2 on the qa3 candidate's packaged component trees (E2E_AGCORE_SRC / E2E_AGTOOLS_SRC),
launched by the same harness (stub DTA Mock LLM + stub embeddings). HTTP level, not the GUI.

Usage: python tier2.py <evidence_dir> [scenario ...]
"""
import json, shutil, sys, time, traceback, unicodedata, uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tier1 as T  # noqa: E402  (helpers; tier1 reads argv[1] as the evidence dir)
from tier1 import Scenario, run_chat, wait_run, snap, approve, events, llm, embed_total, open_ws, wait_indexed, file_id, TERMINAL, q  # noqa: E402
from stack import Stack, jsonl, http, PORTS  # noqa: E402

E2E = Path(__file__).resolve().parent
ROOTS = E2E / "roots"
EV = T.EV
ONLY = T.ONLY


def want(sid):
    return not ONLY or sid in ONLY


def graphemes(text):
    """Independent count (not AGCore's code): NFC, then join marks, ZWJ sequences, VS, skin tones, RI pairs."""
    s = unicodedata.normalize("NFC", text)
    n, prev, ri_open, after_zwj = 0, None, False, False
    for ch in s:
        cp = ord(ch)
        joins = (unicodedata.category(ch).startswith("M") or cp in (0x200D, 0xFE0E, 0xFE0F) or 0x1F3FB <= cp <= 0x1F3FF
                 or after_zwj or (0x1F1E6 <= cp <= 0x1F1FF and ri_open))
        if 0x1F1E6 <= cp <= 0x1F1FF:
            ri_open = not ri_open if not joins else False
        else:
            ri_open = False
        after_zwj = cp == 0x200D
        if not joins:
            n += 1
    return n


def session():
    st = Stack(E2E / "runs" / "T2", ROOTS)
    st.control(revision="REVISION_UNKNOWN", embed_delay=0, embed_mode="ok", context_tokens=131072)
    st.start_stub(); st.start_agtools(); st.start_agcore()
    try:
        for name in ("WS-S", "WS-S8"):
            dst = ROOTS / f"{name}-t2"
            if not dst.exists():
                shutil.copytree(ROOTS / name, dst)
        ws_s = open_ws(st, ROOTS / "WS-S-t2", "WS-S-t2")
        ws_s8 = open_ws(st, ROOTS / "WS-S8-t2", "WS-S8-t2")
        wait_indexed(st, ws_s); wait_indexed(st, ws_s8)

        if want("E10"):
            sc = Scenario("E10", "same name in two folders: a path picks one, a bare name asks")
            try:
                st.ids(ws=ws_s)
                t = time.time()
                rid, _ = run_chat(st, "[E10] 2025/A_보고서.pdf 요약해줘", ws_s)
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E10", t)
                notes = [n for r in rows for n in r["system_notes"] if "지목한 파일" in n]
                cited = set(x.strip() for x in (s.get("answer") or "").split("출처:")[-1].split(","))
                sc.data.update(run_id=rid, answer=s.get("answer"), llm=rows)
                sc.check("path names exactly 2025/A_보고서.pdf", bool(notes) and "2025/A_보고서.pdf" in notes[0], notes)
                sc.check("retrieval cites only that file", cited == {"A_보고서.pdf"} and "MARK-A-2025" in (rows[-1].get("last_tool_result") or ""), cited)
                sc.check("no other A_보고서 copy in the tool result", "MARK-A-2024" not in (rows[-1].get("last_tool_result") or "") and "MARK-A-MAIN" not in (rows[-1].get("last_tool_result") or ""))
                t = time.time()
                rid, _ = run_chat(st, "[E10] A_보고서.pdf 요약해줘", ws_s)
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E10", t)
                sc.check("bare name with 3 copies -> asks, reads nothing", "어느 파일" in (s.get("answer") or "") and not s.get("traces"), s.get("answer"))
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E17"):
            sc = Scenario("E17", "general chat (no Workspace): make a skill -> guidance, no false success (D3)")
            try:
                t = time.time()
                rid, _ = run_chat(st, "[E17] 인사하면 Yay라고 답하는 스킬 만들어줘")
                s = wait_run(st, rid, TERMINAL)
                rows = llm(st, "E17", t)
                offered = rows[0]["offered"] if rows else []
                sc.data.update(run_id=rid, answer=s.get("answer"), offered=offered, llm=rows, traces=s.get("traces"))
                sc.check("authoring tools not offered without a Workspace", not [n for n in offered if n.startswith("project_skill") or n.startswith("project_workflow")], offered)
                sc.check("Workspace-required note given to the model", any("Workspace가 연결되어" in n for r in rows for n in r["system_notes"]))
                sc.check("no save executed, answer does not claim success", not s.get("traces") and "저장했습니다" not in (s.get("answer") or ""), s.get("answer"))
                sc.data["UAT-DEFERRED"] = "'Workspace 열기' button in the GUI (FE unit test covers it); natural-language understanding"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E20"):
            sc = Scenario("E20", '"N자 글" then "몇 자야?" x5: reported number = text.measure, error 0')
            try:
                texts = {"한글": "가나다라마바사 아자차카타파하. " * 30, "한영": "Hello 세계, AI 에이전트 test입니다. " * 25,
                         "이모지": "좋아요 👍🏽 가족 👨‍👩‍👧 국기 🇰🇷 끝. " * 20, "NFD": unicodedata.normalize("NFD", "한글 자모 분해 문장. " * 40),
                         "혼합": "줄1 Line\n줄2 😀 é\n" * 30}
                results = []
                for label, text in texts.items():
                    st.ids(e20_text=text)
                    cid = f"e2e-e20-{uuid.uuid4().hex[:6]}"
                    t = time.time()
                    body = {"message": "[E20] 몇 자야?", "conversation_id": cid,
                            "history": [{"role": "user", "content": "[E20] 한글로 1000자 글 써줘"}, {"role": "assistant", "content": text}]}
                    code, r = st.ag("POST", "/api/v1/agent/runs", body)
                    T.RUN_CID[r["run_id"]] = cid
                    s = wait_run(st, r["run_id"], TERMINAL)
                    ans = s.get("answer") or ""
                    import re
                    nums = [int(x) for x in re.findall(r"(\d+)자", ans)]
                    with_sp = graphemes(text)
                    without = graphemes("".join(ch for ch in unicodedata.normalize("NFC", text) if not ch.isspace()))
                    rows = llm(st, "E20", t)
                    measured = [r for r in rows if r.get("tool") and "measure" in r["tool"]]
                    results.append({"variant": label, "reported": nums, "independent": [with_sp, without], "answer": ans,
                                    "measure_called": bool(measured)})
                    sc.check(f"{label}: text.measure called", bool(measured))
                    sc.check(f"{label}: reported == independent (with/without spaces)", nums[:2] == [with_sp, without], {"reported": nums, "independent": [with_sp, without]})
                sc.data["results"] = results
                sc.data["UAT-DEFERRED"] = "1000-char writing accuracy 900-1050 (AD-6); the Mock LLM does not write"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E21"):
            sc = Scenario("E21", "Workspace file length: NFC file, NFD file, docx")
            try:
                folder = ROOTS / "WS-S-t2" / "e21"
                folder.mkdir(exist_ok=True)
                body = "한글 문장과 English words, 이모지 👍🏽 포함.\n" * 50
                (folder / "nfc.md").write_text(unicodedata.normalize("NFC", body), encoding="utf-8")
                (folder / "nfd.md").write_text(unicodedata.normalize("NFD", body), encoding="utf-8")
                st.ag("POST", f"/api/v1/workspaces/{ws_s}/sync", {})
                wait_indexed(st, ws_s)
                out = []
                for name in ("nfc.md", "nfd.md"):
                    wf = file_id(st, ws_s, name)
                    st.ids(ws=ws_s, wf=wf)
                    t = time.time()
                    rid, _ = run_chat(st, f"[E21] {name} 몇 글자야?", ws_s)
                    s = wait_run(st, rid, TERMINAL)
                    import re
                    ans = s.get("answer") or ""
                    nums = [int(x) for x in re.findall(r"(\d+)자", ans)]
                    raw = (folder / name).read_text(encoding="utf-8")
                    ind = [graphemes(raw), graphemes("".join(c for c in unicodedata.normalize("NFC", raw) if not c.isspace()))]
                    out.append({"file": name, "reported": nums, "independent": ind, "answer": ans, "file_utf8_bytes": len(raw.encode())})
                    sc.check(f"{name}: reported == independent NFC count", nums[:2] == ind, {"reported": nums, "independent": ind})
                    sc.check(f"{name}: bytes not reported as characters", (nums[:1] or [0])[0] != len(raw.encode()))
                sc.data["results"] = out
                sc.data["NOT RUN"] = "15MB docx variant (no 15MB docx in WS-S; Tier 3 corpus)"
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E19"):
            sc = Scenario("E19", "qa1-era custom admin-full policy: no silent re-add, warning shown")
            try:
                pol_path = st.dir / "agcore-state" / "policy-e19.json"
                code, cat = st.ag("GET", "/api/v1/commands")
                sc.data["default_notices"] = (cat or {}).get("policy_notices")
                st.stop("agcore")
                legacy = {"schema": 1, "migration_version": 1, "providers": {}, "profiles": {
                    "admin-full": {"id": "admin-full", "custom": True, "tools": ["document.search", "web.search", "math.calculate"]}},
                    "service_bindings": {"hd2ai-beta": "admin-full"}}
                pol_path.write_text(json.dumps(legacy))
                st.start_agcore(extra={"AGCORE_TOOL_POLICY_FILE": str(pol_path)}, tag="agcore-e19")
                code, cat = st.ag("GET", "/api/v1/commands")
                stored = json.loads(pol_path.read_text())
                notices = (cat or {}).get("policy_notices") or []
                sc.data.update(notices=notices, stored_tools=stored["profiles"]["admin-full"]["tools"], migration_version=stored.get("migration_version"))
                sc.check("custom profile not extended (no silent re-add)", set(stored["profiles"]["admin-full"]["tools"]) == {"document.search", "web.search", "math.calculate"}, stored["profiles"]["admin-full"]["tools"])
                sc.check("managed_tools_missing notice in /commands", any(n.get("code") == "managed_tools_missing" for n in notices), notices)
                sc.data["UAT-DEFERRED"] = "console warning + add button in the GUI"
                st.stop("agcore")
                st.start_agcore(tag="agcore-after-e19")
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E24"):
            sc = Scenario("E24", "approval waiting: other conversation & back / deny / steer / restart")
            try:
                st.ids(ws=ws_s, nonce=uuid.uuid4().hex[:6])
                rid, _ = run_chat(st, "[E22] 승인 테스트 파일 만들어줘", ws_s)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                rid_o, _ = run_chat(st, "[E09] 다른 대화", ws_s)
                wait_run(st, rid_o, TERMINAL)
                back = snap(st, rid)
                sc.check("back from another conversation: card still there", back["status"] == "awaiting_approval" and back.get("pending_approval", {}).get("approval_id") == s["pending_approval"]["approval_id"])
                code, resp = st.ag("POST", f"/api/v1/agent/runs/{rid}/approve{q(rid)}", {"decision": "deny", "expected_approval_id": s["pending_approval"]["approval_id"]})
                s = wait_run(st, rid, TERMINAL)
                sc.check("deny -> cancelled (not failed)", s["status"] == "cancelled", s["status"])
                st.ids(nonce=uuid.uuid4().hex[:6])
                rid, _ = run_chat(st, "[E22] 승인 테스트 파일 만들어줘", ws_s)
                s = wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                code, resp = st.ag("POST", f"/api/v1/agent/runs/{rid}/steer{q(rid)}", {"instruction": "파일 이름을 바꿔 줘"})
                sc.data["steer"] = {"status": code, "body": resp}
                sc.check("steer invalidates the pending approval", code in (200, 202) and (resp or {}).get("approval_invalidated") is True, resp)
                st.ag("POST", f"/api/v1/agent/runs/{rid}/cancel{q(rid)}", {})
                st.ids(nonce=uuid.uuid4().hex[:6])
                rid, _ = run_chat(st, "[E22] 승인 테스트 파일 만들어줘", ws_s)
                wait_run(st, rid, {"awaiting_approval"} | TERMINAL)
                st.stop("agcore"); st.start_agcore(tag="agcore-e24-restart")
                code, ren = st.ag("POST", f"/api/v1/agent/runs/{rid}/approval/renew{q(rid)}", {})
                sc.data["after_restart_renew"] = {"status": code, "body": ren}
                sc.check("restart: explicit not-resumable reason (not failed)", code == 410 and (ren or {}).get("reason") == "approval_expired_not_resumable" and (ren or {}).get("status") == "needs_input", ren)
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())

        if want("E07"):
            sc = Scenario("E07", "embedding timeout / 429 / connection drop during indexing: keyword degrade")
            try:
                dst = ROOTS / "WS-S8-e07"
                if not dst.exists():
                    shutil.copytree(ROOTS / "WS-S8", dst)
                st.control(embed_mode="ok", embed_delay=1)
                ws7 = open_ws(st, dst, "WS-S8-e07")
                time.sleep(3)
                out = []
                for mode in ("timeout", "429", "drop"):
                    st.control(embed_mode=mode, embed_delay=0)
                    st.ids(ws=ws7)
                    t = time.time()
                    rid, _ = run_chat(st, "[E06] 이 워크스페이스에 뭐 있어?", ws7)
                    s = wait_run(st, rid, TERMINAL, timeout=90)
                    code, srch = st.ag("GET", f"/api/v1/workspaces/{ws7}/search?q=%EB%B6%84%EA%B8%B0%20%EC%8B%A4%EC%A0%81&mode=hybrid", timeout=60)
                    out.append({"mode": mode, "run_status": s["status"], "latency_s": round(time.time() - t, 2),
                                "search": {k: (srch or {}).get(k) for k in ("mode_effective", "degraded", "degradation_reason", "total_matches")}})
                    sc.check(f"{mode}: turn answered", s["status"] in ("completed", "partial"), s["status"])
                    sc.check(f"{mode}: search degrades to keyword with a reason", (srch or {}).get("mode_effective") == "keyword" and (srch or {}).get("degradation_reason"), out[-1]["search"])
                st.control(embed_mode="ok", embed_delay=0)
                logs = "".join(p.read_text(errors="replace") for p in st.dir.glob("agcore*.log"))
                sc.data.update(results=out, database_locked=logs.count("database is locked"))
                sc.check("'database is locked' = 0", logs.count("database is locked") == 0, logs.count("database is locked"))
                sc.save()
            except Exception:
                st.control(embed_mode="ok", embed_delay=0)
                sc.save(error=traceback.format_exc())

        if want("E05"):
            sc = Scenario("E05", "after restart (revision unknown), reindex button -> active, missing 0")
            try:
                st.stop("agcore"); st.start_agcore(tag="agcore-e05")
                stt = st.ag("GET", f"/api/v1/workspaces/{ws_s8}/index/status?focus=true")[1]
                sc.check("reindex_required before", (stt.get("embedder") or {}).get("index_state") == "reindex_required", stt.get("embedder"))
                code, r = st.ag("POST", f"/api/v1/workspaces/{ws_s8}/index/reindex", {})
                sc.data["reindex"] = {"status": code, "body": r}
                seen_progress, final = False, None
                for _ in range(240):
                    stt = st.ag("GET", f"/api/v1/workspaces/{ws_s8}/index/status?focus=true")[1]
                    if stt.get("pending", 0) + stt.get("indexing", 0) > 0 or (stt.get("embedder") or {}).get("index_state") == "building":
                        seen_progress = True
                    emb = stt.get("embedder") or {}
                    if emb.get("index_state") == "active" and emb.get("missing_vectors") == 0 and stt.get("pending", 0) + stt.get("indexing", 0) == 0:
                        final = stt
                        break
                    time.sleep(0.5)
                sc.data["final"] = final or stt
                sc.check("reindex accepted", code in (200, 202), r)
                sc.check("progress observed", seen_progress)
                sc.check("index_state active, missing_vectors 0", final is not None, (stt.get("embedder") or {}))
                sc.save()
            except Exception:
                sc.save(error=traceback.format_exc())
    finally:
        st.stop_all()


if __name__ == "__main__":
    session()
