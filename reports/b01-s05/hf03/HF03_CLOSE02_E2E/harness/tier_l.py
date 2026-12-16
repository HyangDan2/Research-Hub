"""CLOSE-02 E2E E01/E02 on WS-L (2,000 files, depth 6: md/txt 1,200, pdf 400, docx 200, xlsx 100, pptx 100), qa3 package
component trees via the harness. Usage: python tier_l.py <evidence_dir>"""
import glob, json, sqlite3, shutil, sys, time, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tier1 as T  # noqa: E402
from tier1 import Scenario, open_ws, wait_indexed  # noqa: E402
from stack import Stack, jsonl  # noqa: E402
import gen_corpus as G  # noqa: E402

E2E = Path(__file__).resolve().parent
ROOTS = E2E / "roots"
WSL = ROOTS / "WS-L"


def gen():
    if WSL.exists():
        return
    import openpyxl, pptx
    topics = ["출장비", "숙박비", "보안", "휴가", "교육", "장비", "회의", "채용", "고객", "품질"]

    def folder(i):
        return WSL.joinpath(*[f"d{(i >> k) % 3}" for k in range(6)])
    n = 0
    for i in range(1200):
        p = folder(n) / f"note_{i:04d}.{'md' if i % 2 else 'txt'}"; n += 1
        G.text(p, "\n\n".join(f"{topics[i % 10]} 문서 {i} 문단 {j}: 규정 {i}-{j} 설명" for j in range(4)))
    for i in range(400):
        p = folder(n) / f"policy_{i:04d}.pdf"; n += 1
        G.pdf(p, [f"정책 {i} 항목 {j}: {topics[(i + j) % 10]} 기준" for j in range(12)])
    for i in range(200):
        p = folder(n) / f"manual_{i:04d}.docx"; n += 1
        G.docx_file(p, [f"매뉴얼 {i} 절 {j}: {topics[(i + j) % 10]} 절차" for j in range(8)])
    for i in range(100):
        p = folder(n) / f"sheet_{i:04d}.xlsx"; n += 1
        p.parent.mkdir(parents=True, exist_ok=True)
        wb = openpyxl.Workbook(); ws = wb.active
        for r in range(20):
            ws.append([f"{topics[(i + r) % 10]}", r, f"비고 {i}-{r}"])
        wb.save(str(p))
    for i in range(100):
        p = folder(n) / f"deck_{i:04d}.pptx"; n += 1
        p.parent.mkdir(parents=True, exist_ok=True)
        prs = pptx.Presentation()
        for s in range(3):
            slide = prs.slides.add_slide(prs.slide_layouts[1])
            slide.shapes.title.text = f"발표 {i} 슬라이드 {s}"
            slide.placeholders[1].text = f"{topics[(i + s) % 10]} 요약"
        prs.save(str(p))


def main():
    gen()
    ev = T.EV
    st = Stack(E2E / "runs" / "L", ROOTS)
    st.control(revision="REVISION_UNKNOWN", embed_delay=0, embed_mode="ok", context_tokens=131072)
    st.start_stub(); st.start_agtools(); st.start_agcore()
    e1, e2 = Scenario("E01", "WS-L first open"), Scenario("E02", "WS-L first index: active first, 1 embedding per chunk")
    try:
        t0 = time.time()
        wl = open_ws(st, WSL, "WS-L")
        t_open = time.time() - t0
        first_list, scan_ready, lat = None, None, []
        while time.time() - t0 < 120:
            a = time.time()
            s, files = st.ag("GET", f"/api/v1/workspaces/{wl}/files")
            if first_list is None and s == 200 and (files.get("items") if isinstance(files, dict) else files):
                first_list = time.time() - t0
            b = time.time()
            s, stt = st.ag("GET", f"/api/v1/workspaces/{wl}/index/status?focus=true")
            lat.append(round((time.time() - b) * 1000))
            if scan_ready is None and stt.get("scan_state") == "ready" and (stt.get("files_total") or 0) >= 2000:
                scan_ready = time.time() - t0
            if first_list and scan_ready:
                break
            time.sleep(0.25)
        # E02: a second workspace opened while WS-L indexes is focused and finishes first
        small = ROOTS / "WS-S8-l"
        if not small.exists():
            shutil.copytree(ROOTS / "WS-S8", small)
        ws8 = open_ws(st, small, "WS-S8-l")
        t8 = time.time()
        st8 = wait_indexed(st, ws8, timeout=600)
        small_done = time.time() - t8
        l_mid = st.ag("GET", f"/api/v1/workspaces/{wl}/index/status")[1]
        lat_idx = []
        end = time.time() + 3600
        while time.time() < end:
            b = time.time()
            s, stt = st.ag("GET", f"/api/v1/workspaces/{wl}/index/status?focus=true")
            lat_idx.append(round((time.time() - b) * 1000))
            if stt.get("pending", 1) + stt.get("indexing", 1) == 0 and stt.get("scan_state") == "ready":
                break
            time.sleep(2)
        full = time.time() - t0
        calls = jsonl(st.dir / "embed_calls.jsonl")
        doc_hashes = [h for c in calls if c.get("input_type") != "query" for h in c["hashes"]]
        dup = len(doc_hashes) - len(set(doc_hashes))
        agt_sem = {}
        for db in [p for pat in ("*.db", "*.sqlite", "*.sqlite3") for p in glob.glob(str(st.dir / "agtools-data" / "**" / pat), recursive=True)]:
            try:
                con = sqlite3.connect(db)
                for tbl in ("semantic_documents", "semantic_vectors", "semantic_exclusions"):
                    try:
                        agt_sem[f"{Path(db).name}:{tbl}"] = con.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
                    except sqlite3.Error:
                        pass
            except sqlite3.Error:
                pass
        p95 = sorted(lat_idx)[int(0.95 * (len(lat_idx) - 1))] if lat_idx else None
        e1.data.update(open_s=round(t_open, 2), first_file_list_s=first_list and round(first_list, 2),
                       scan_ready_s=scan_ready and round(scan_ready, 2), status_latency_ms_during_scan=lat,
                       status_latency_ms_p95_during_index=p95, status_latency_ms_max_during_index=max(lat_idx) if lat_idx else None,
                       full_index_s=round(full, 1), final=stt)
        e1.check("file list <= 3 s", first_list is not None and first_list <= 3, first_list)
        e1.check("metadata scan <= 20 s", scan_ready is not None and scan_ready <= 20, scan_ready)
        e1.check("API stays responsive during indexing (status p95 <= 300 ms)", p95 is not None and p95 <= 300, p95)
        e1.data["note"] = "UI click latency is a GUI measure: UAT-DEFERRED; the status API latency stands in here"
        e2.data.update(small_ws_done_s=round(small_done, 1), ws_l_when_small_done=l_mid, embed_inputs=len(doc_hashes),
                       duplicate_chunk_embeddings=dup, agtools_semantic_rows=agt_sem, final_ws_l=stt)
        e2.check("the workspace in use finishes while WS-L is still indexing", (l_mid.get("pending", 0) + l_mid.get("indexing", 0)) > 0, l_mid)
        e2.check("each chunk embedded once (duplicate document embeddings = 0)", dup == 0, dup)
        e2.check("AGTools semantic path 0 rows (D1 parse-only)", bool(agt_sem) and all(v == 0 for k, v in agt_sem.items() if not k.endswith("semantic_exclusions")), agt_sem)
        e2.check("WS-L fully indexed, failed 0", stt.get("failed", 1) == 0 and stt.get("pending", 1) + stt.get("indexing", 1) == 0, {k: stt.get(k) for k in ("files_total", "ready", "partial", "failed", "keyword_only")})
        e1.save(); e2.save()
    except Exception:
        e1.save(error=traceback.format_exc()); e2.save(error=traceback.format_exc())
    finally:
        st.stop_all()


if __name__ == "__main__":
    main()
