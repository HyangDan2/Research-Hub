"""CLOSE-03 ADDENDUM 01 F02 — direct integration E2E of office.xlsx.analyze (Mock LLM issues a scripted tool call;
real AGCore candidate -> canonical manifest/registry -> schema-driven resolver -> real AGTools). Not a live provider result.
Usage: f02.py <run_dir>"""
import hashlib, io, json, os, re, sys, time, uuid, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import stack as S  # noqa: E402
S.PORTS.update({"stub": 18911, "agtools": 18912, "agcore": 18913})

RUN = Path(sys.argv[1]).resolve(); RUN.mkdir(parents=True, exist_ok=True)
ROOTS = RUN / "roots"; AGT_LOG = RUN / "agtools_calls.jsonl"
OUT = {"basis": "Mock LLM scripted tool call; real AGCore + real AGTools (deterministic) — not a live provider result",
       "agcore_src": os.environ.get("E2E_AGCORE_SRC"), "agtools_src": S.AGTOOLS, "cases": []}


def book(sheets, merged=None):
    import openpyxl
    wb = openpyxl.Workbook(); wb.remove(wb.active)
    for title, rows in sheets.items():
        ws = wb.create_sheet(title)
        for r in rows:
            ws.append(r)
        for rng in (merged or {}).get(title, []):
            ws.merge_cells(rng)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


def with_cached_formula(data, cell, value):
    """openpyxl writes formulas without cached values; add the cached <v> a spreadsheet app would have saved."""
    src = zipfile.ZipFile(io.BytesIO(data)); out = io.BytesIO(); dst = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
    for item in src.infolist():
        blob = src.read(item.filename)
        if item.filename == "xl/worksheets/sheet1.xml":
            blob = re.sub(rf'(<c r="{cell}"[^>]*>\s*<f>[^<]*</f>)\s*(<v\s*/>|<v></v>)?', rf"\g<1><v>{value}</v>", blob.decode()).encode()
        dst.writestr(item, blob)
    dst.close(); return out.getvalue()


def build():
    if ROOTS.exists():
        return
    f = ROOTS / "WS-F"; (f / "같은이름").mkdir(parents=True)
    (f / "매출 보고서.xlsx").write_bytes(book({"매출": [["월", "매출"]] + [[f"{m}월", 10 * m] for m in range(1, 7)],
                                              "비용": [["월", "비용"]] + [[f"{m}월", m] for m in range(1, 4)]}))
    (f / "같은이름" / "매출 보고서.xlsx").write_bytes(book({"매출": [["월", "매출"]] + [[f"{m}월", 1000 * m] for m in range(1, 7)]}))
    formula = book({"계산": [["값"], [1], [2], [3], ["=SUM(A2:A4)"]]})
    (f / "수식.xlsx").write_bytes(with_cached_formula(formula, "A5", 6))
    (f / "병합.xlsx").write_bytes(book({"병합": [["구분", None, "합계"], ["A", "x", 5], ["B", "y", 7]]}, merged={"병합": ["A1:B1"]}))
    (f / "대용량.xlsx").write_bytes(book({"큰표": [["번호", "값"]] + [[i, i % 100] for i in range(1, 20001)]}))
    (f / "목록.csv").write_text("월,매출\n1월,10\n2월,20\n", encoding="utf-8")
    b = ROOTS / "WS-B"; b.mkdir(parents=True)
    (b / "비밀.xlsx").write_bytes(book({"비밀": [["k", "v"], ["a", 999]]}))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def open_ws(st, name):
    s, r = st.ag("POST", "/api/v1/workspaces/open-folder", {"path": str(ROOTS / name), "name": name})
    assert s in (200, 201), (s, r)
    wid = r["workspace_id"]
    for _ in range(300):
        s, x = st.ag("GET", f"/api/v1/workspaces/{wid}/index/status")
        if isinstance(x, dict) and x.get("scan_state") == "ready" and x.get("files_total") and not x.get("pending") and not x.get("indexing"):
            break
        time.sleep(0.5)
    s, files = st.ag("GET", f"/api/v1/workspaces/{wid}/files?recursive=true")
    items = files.get("files", files.get("items", [])) if isinstance(files, dict) else files
    return wid, {(f.get("relative_path") or f.get("path") or "").strip("/"): f for f in items}


def agt_rows():
    return [json.loads(l) for l in AGT_LOG.read_text().splitlines()] if AGT_LOG.exists() else []


def call(st, wid, label, args, expect):
    before = len([r for r in agt_rows() if r["path"].endswith("/xlsx/analyze")])
    st.control({"ids": {"ws": wid, "call": {"name": "office.xlsx.analyze", "args": args}}})
    s, run = st.ag("POST", "/api/v1/agent/runs", {"message": "[P0CALL] 분석", "workspace_id": wid,
                                                  "conversation_id": f"f02-{uuid.uuid4().hex[:6]}", "bind_workspace": True})
    rid = (run or {}).get("run_id"); snap = {}
    for _ in range(90):
        s2, snap = st.ag("GET", f"/api/v1/agent/runs/{rid}")
        if isinstance(snap, dict) and snap.get("status") in ("completed", "failed", "partial", "cancelled", "needs_input", "awaiting_approval"):
            break
        time.sleep(0.5)
    tr = next((t for t in (snap.get("traces") or []) if t.get("tool_name") == "office.xlsx.analyze"), {}) if isinstance(snap, dict) else {}
    upstream = [r for r in agt_rows() if r["path"].endswith("/xlsx/analyze")][before:]
    m = re.search(r"P0RESULT (\{.*\})", (snap.get("answer") or "") if isinstance(snap, dict) else "", re.S)
    envelope = None
    if m:
        try:
            envelope = json.loads(m.group(1))
        except ValueError:
            envelope = {"unparsed": m.group(1)[:400]}
    case = {"case": label, "args": args, "run_status": snap.get("status") if isinstance(snap, dict) else None,
            "tool_call_id": tr.get("tool_call_id") or tr.get("call_id") or tr.get("id"), "tool_status": tr.get("status"),
            "error_code": tr.get("error_code"), "error": str(tr.get("error_message") or "")[:240],
            "upstream_calls": len(upstream), "upstream": upstream, "envelope_data": (envelope or {}).get("data"),
            "envelope_ok": (envelope or {}).get("ok")}
    verdict = expect(case)
    case["pass"] = bool(verdict is True); case["check"] = verdict if verdict is not True else "ok"
    OUT["cases"].append(case)
    print(json.dumps({k: case[k] for k in ("case", "run_status", "tool_status", "error_code", "upstream_calls", "pass", "check")}, ensure_ascii=False), flush=True)


def main():
    build()
    st = S.Stack(RUN / "stack", ROOTS)
    env_extra = {"F02_AGTOOLS_LOG": str(AGT_LOG)}
    try:
        st.start_stub()
        env = dict(os.environ, PYTHONPATH=S.AGTOOLS, HD2_DATA_DIR=str(st.dir / "agtools-data"), AGTOOLS_SERVICE_TOKEN=st.token,
                   DOCUMENT_SERVICE_TOKEN=st.token, **S.NO_PROXY_ENV, **env_extra)
        p = st._spawn("agtools", [S.PY, str(HERE / "boot_agtools_count.py"), str(S.PORTS["agtools"])], S.AGTOOLS, env)
        S.wait(f"http://127.0.0.1:{S.PORTS['agtools']}/api/v1/tools/manifest", codes=(200, 401, 403), proc=p)
        st.start_agcore()
        wf, ff = open_ws(st, "WS-F"); wb, fb = open_ws(st, "WS-B")
        OUT["fixtures"] = {k: {"file_id": v.get("file_id"), "revision": v.get("revision"), "sha256": sha(ROOTS / "WS-F" / k)}
                           for k, v in ff.items() if k.endswith((".xlsx", ".csv"))}
        H = {k: v["sha256"] for k, v in OUT["fixtures"].items()}
        top, nested = ff["매출 보고서.xlsx"], ff["같은이름/매출 보고서.xlsx"]

        def ok_stats(col, total, digest, sheet=None):
            def check(c):
                d = c.get("envelope_data") or {}; up = c["upstream"]
                if c["upstream_calls"] != 1: return f"upstream_calls={c['upstream_calls']}"
                if up[0].get("inline_sha256") != digest: return "resolved bytes differ from the fixture"
                if up[0].get("file_ref") != c.get("_fid", up[0].get("file_ref")): return "file_ref"
                if sheet and d.get("sheet") != sheet: return f"sheet {d.get('sheet')}"
                got = ((d.get("stats") or {}).get(col) or {}).get("sum")
                return True if got == total else f"sum {got} != {total}"
            return check

        def refused(code="file_resolution_failed"):
            return lambda c: True if (c["upstream_calls"] == 0 and c["error_code"] == code) else \
                f"upstream={c['upstream_calls']} code={c['error_code']}"

        call(st, wf, "path_top", {"file_ref": "매출 보고서.xlsx"}, ok_stats("매출", 210.0, H["매출 보고서.xlsx"], "매출"))
        call(st, wf, "file_id_top", {"file_ref": top["file_id"]}, ok_stats("매출", 210.0, H["매출 보고서.xlsx"]))
        call(st, wf, "path_nested_same_name", {"file_ref": "같은이름/매출 보고서.xlsx"}, ok_stats("매출", 21000.0, H["같은이름/매출 보고서.xlsx"]))
        call(st, wf, "file_id_nested", {"file_ref": nested["file_id"]}, ok_stats("매출", 21000.0, H["같은이름/매출 보고서.xlsx"]))
        call(st, wf, "sheet_selection", {"file_ref": "매출 보고서.xlsx", "sheet": "비용"}, ok_stats("비용", 6.0, H["매출 보고서.xlsx"], "비용"))
        call(st, wf, "windows_separator", {"file_ref": "같은이름\\매출 보고서.xlsx"}, lambda c: True if (
            (c["upstream_calls"] == 1 and (c["upstream"][0].get("inline_sha256") == H["같은이름/매출 보고서.xlsx"])) or
            (c["upstream_calls"] == 0 and c["error_code"] == "file_resolution_failed")) else f"upstream={c['upstream_calls']} code={c['error_code']}")
        call(st, wf, "formula_cached_value", {"file_ref": "수식.xlsx"}, ok_stats("값", 12.0, H["수식.xlsx"]))
        call(st, wf, "merged_cells", {"file_ref": "병합.xlsx"}, ok_stats("합계", 12.0, H["병합.xlsx"]))
        call(st, wf, "large_rows_20000", {"file_ref": "대용량.xlsx"}, ok_stats("값", float(sum(i % 100 for i in range(1, 20001))), H["대용량.xlsx"]))
        call(st, wf, "csv_to_xlsx_tool", {"file_ref": "목록.csv"}, lambda c: "recorded" )
        # negative: all must be refused before any upstream call
        call(st, wf, "bad_file_id", {"file_ref": "wf_doesnotexist01"}, refused())
        call(st, wf, "missing_path", {"file_ref": "없는파일.xlsx"}, refused())
        call(st, wf, "traversal", {"file_ref": "../WS-B/비밀.xlsx"}, refused())
        call(st, wf, "absolute_outside", {"file_ref": str(ROOTS / "WS-B" / "비밀.xlsx")}, refused())
        call(st, wf, "other_workspace_file_id", {"file_ref": fb["비밀.xlsx"]["file_id"]}, refused())
        call(st, wf, "empty_ref", {"file_ref": "   "}, refused())
        # changed revision: the resolver reads the pinned CURRENT revision, never stale bytes
        (ROOTS / "WS-F" / "매출 보고서.xlsx").write_bytes(book({"매출": [["월", "매출"], ["1월", 5]]}))
        st.ag("POST", f"/api/v1/workspaces/{wf}/sync", {}); time.sleep(1.5)
        new_hash = sha(ROOTS / "WS-F" / "매출 보고서.xlsx")
        call(st, wf, "changed_revision_by_id", {"file_ref": top["file_id"]}, ok_stats("매출", 5.0, new_hash))
        s, _ = st.ag("DELETE", f"/api/v1/workspaces/{wf}/files/{nested['file_id']}")
        OUT["delete_status"] = s
        call(st, wf, "deleted_file_id", {"file_ref": nested["file_id"]}, refused())
        OUT["not_run"] = {"session_attachment_ref": "not exercised in this harness (attachment resolver path covered by unit tests only)",
                          "agtools_document_id_ref": "no AGTools-owned xlsx document in this fixture; pass-through rule covered by unit test only"}
    finally:
        (RUN / "f02_result.json").write_text(json.dumps(OUT, ensure_ascii=False, indent=1, default=str))
        st.stop_all()
    print("PASS", sum(c["pass"] for c in OUT["cases"]), "/", len(OUT["cases"]))


if __name__ == "__main__":
    main()
