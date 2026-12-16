"""CLOSE-02 E2E Tier 3 on the qa3 package component trees (harness + stub DTA). HTTP + DB level, not the GUI.
E14 40 MB PDF index; E15 switch A->B while A indexes; E16 a file rewritten while it is being indexed.
Usage: python tier3.py <evidence_dir> [E14 E15 E16]"""
import os, shutil, sqlite3, sys, time, traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tier1 as T  # noqa: E402
from tier1 import Scenario, run_chat, wait_run, open_ws, wait_indexed, file_id, TERMINAL  # noqa: E402
from stack import Stack, jsonl  # noqa: E402
import gen_corpus as G  # noqa: E402

E2E = Path(__file__).resolve().parent
ROOTS = E2E / "roots"
ONLY = T.ONLY


def want(sid):
    return not ONLY or sid in ONLY


def big_pdf(path, target=40 * 1024 * 1024):
    if path.exists() and path.stat().st_size >= target:
        return
    import fitz
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    for p in range(400):
        page = doc.new_page()
        page.insert_text((50, 60), "\n".join(f"대용량 정책 {p} 항목 {j}: 출장비 숙박비 기준 BIGMARK-{p}-{j}" for j in range(30)),
                         fontname="korea", fontsize=9)
    i = 0
    while True:
        doc.save(str(path))
        if path.stat().st_size >= target:
            break
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 1200, 1200), False)
        pix.set_samples(os.urandom(1200 * 1200 * 3)) if hasattr(pix, "set_samples") else None
        page = doc[i % 400]
        page.insert_image(fitz.Rect(300, 500, 560, 760), stream=pix.tobytes("png"))
        i += 1


def db(st):
    con = sqlite3.connect(str(st.dir / "agcore-state" / "workspace.db"))
    con.row_factory = sqlite3.Row
    return con


def main():
    st = Stack(E2E / "runs" / "T3", ROOTS)
    st.control(revision="REVISION_UNKNOWN", embed_delay=0, embed_mode="ok", context_tokens=131072)
    st.start_stub(); st.start_agtools(); st.start_agcore()
    try:
        if want("E14"):
            sc = Scenario("E14", "40 MB PDF: parse+chunk <= 120 s, progress, queries answered meanwhile; PARTIAL + reason over a limit")
            try:
                folder = ROOTS / "WS-BIG"
                big_pdf(folder / "big_policy.pdf")
                size = (folder / "big_policy.pdf").stat().st_size
                st.control(embed_delay=0.3)
                t0 = time.time()
                wb = open_ws(st, folder, "WS-BIG")
                samples, answers, done = [], [], None
                asked = False
                while time.time() - t0 < 900:
                    s, stt = st.ag("GET", f"/api/v1/workspaces/{wb}/index/status?focus=true")
                    samples.append({"t": round(time.time() - t0, 1), **{k: stt.get(k) for k in ("ready", "partial", "indexing", "pending", "failed", "chunks_total")},
                                    "active_vectors": (stt.get("embedder") or {}).get("active_vectors"),
                                    "missing_vectors": (stt.get("embedder") or {}).get("missing_vectors")})
                    if not asked and stt.get("indexing"):
                        st.ids(ws=wb)
                        a = time.time()
                        rid, _ = run_chat(st, "[E06] 이 워크스페이스에 뭐 있어?", wb)
                        r = wait_run(st, rid, TERMINAL, timeout=120)
                        answers.append({"status": r["status"], "latency_s": round(time.time() - a, 2)})
                        asked = True
                    if stt.get("pending", 1) + stt.get("indexing", 1) == 0 and stt.get("scan_state") == "ready":
                        done = time.time() - t0
                        break
                    time.sleep(1)
                con = db(st)
                job = [dict(r) for r in con.execute("SELECT state, error_code, error_detail, started_at, finished_at FROM workspace_index_job WHERE workspace_id=?", (wb,))]
                fl = [dict(r) for r in con.execute("SELECT * FROM workspace_file WHERE workspace_id=?", (wb,))]
                chunks_ready = next((x["t"] for x in samples if (x.get("chunks_total") or 0) > 0), None)
                prog = sorted({x["active_vectors"] for x in samples if x["active_vectors"] is not None})
                sc.data.update(pdf_bytes=size, samples=samples, answers=answers, done_s=done and round(done, 1), jobs=job,
                               file_rows=[{k: f.get(k) for k in ("name", "index_state", "state", "error_code", "revision", "size_bytes") if k in f} for f in fl],
                               chunks_first_seen_s=chunks_ready, vector_progress_values=prog[:50])
                sc.check("PDF is >= 40 MB", size >= 40 * 1024 * 1024, size)
                sc.check("parse + chunk <= 120 s (chunks visible)", chunks_ready is not None and chunks_ready <= 120, chunks_ready)
                sc.check("embedding progress is visible (active_vectors grows in steps)", len(prog) >= 3, prog[:10])
                sc.check("a query during indexing is answered", bool(answers) and answers[0]["status"] in ("completed", "partial"), answers)
                final = samples[-1] if samples else {}
                sc.check("ends READY, or PARTIAL/FAILED with a stated reason", done is not None and (final.get("ready") == 1 or any(j.get("error_code") for j in job)), {"final": final, "jobs": job})
                st.control(embed_delay=0)
                sc.save()
            except Exception:
                st.control(embed_delay=0)
                sc.save(error=traceback.format_exc())

        if want("E15"):
            sc = Scenario("E15", "switch A -> B while A indexes: B first, A pauses and resumes, duplicate jobs 0")
            try:
                a_dir, b_dir = ROOTS / "WS-A15", ROOTS / "WS-B15"
                for src, dst in ((ROOTS / "WS-L", a_dir), (ROOTS / "WS-S8", b_dir)):
                    if not dst.exists():
                        shutil.copytree(src, dst)
                st.control(embed_delay=0.2)
                wa = open_ws(st, a_dir, "WS-A15")
                time.sleep(4)
                s, a_before = st.ag("GET", f"/api/v1/workspaces/{wa}/index/status?focus=true")
                tb = time.time()
                wb = open_ws(st, b_dir, "WS-B15")
                b_done, a_at_b_done, a_samples = None, None, []
                while time.time() - tb < 600:
                    s, sb = st.ag("GET", f"/api/v1/workspaces/{wb}/index/status?focus=true")
                    s, sa = st.ag("GET", f"/api/v1/workspaces/{wa}/index/status")
                    a_samples.append({"t": round(time.time() - tb, 1), "a_ready": sa.get("ready"), "a_pending": sa.get("pending"), "a_indexing": sa.get("indexing"), "b_ready": sb.get("ready")})
                    if sb.get("scan_state") == "ready" and sb.get("files_total") and sb.get("pending", 1) + sb.get("indexing", 1) == 0:
                        b_done, a_at_b_done = time.time() - tb, sa
                        break
                    time.sleep(0.5)
                # back to A: it resumes and finishes
                ta = time.time()
                a_final = wait_indexed(st, wa, timeout=1800)
                a_resume_s = time.time() - ta
                con = db(st)
                dup = con.execute("""SELECT workspace_id, file_id, file_revision, COUNT(*) c FROM workspace_index_job
                                     WHERE workspace_id IN (?,?) AND state NOT IN ('cancelled','stale')
                                     GROUP BY workspace_id, file_id, file_revision HAVING c > 1""", (wa, wb)).fetchall()
                states = dict(con.execute("SELECT state, COUNT(*) FROM workspace_index_job WHERE workspace_id IN (?,?) GROUP BY state", (wa, wb)).fetchall())
                sc.data.update(a_before_switch=a_before, b_done_s=b_done and round(b_done, 1), a_at_b_done=a_at_b_done, samples=a_samples[::4],
                               a_resume_s=round(a_resume_s, 1), a_final=a_final, job_states=states, duplicate_jobs=[tuple(r) for r in dup])
                sc.check("B finishes while A is not finished (B first)", b_done is not None and a_at_b_done and (a_at_b_done.get("pending", 0) + a_at_b_done.get("indexing", 0)) > 0, a_at_b_done)
                sc.check("A resumes and completes after returning", a_final is not None and a_final.get("ready", 0) + a_final.get("partial", 0) == a_final.get("files_total") and a_final.get("failed") == 0,
                         a_final and {k: a_final.get(k) for k in ("files_total", "ready", "partial", "failed")})
                sc.check("duplicate (file, revision) jobs = 0", not dup, [tuple(r) for r in dup])
                st.control(embed_delay=0)
                sc.save()
            except Exception:
                st.control(embed_delay=0)
                sc.save(error=traceback.format_exc())

        if want("E16"):
            sc = Scenario("E16", "file rewritten during its indexing: stale revision cancelled, only the final revision has vectors")
            try:
                folder = ROOTS / "WS-E16"
                folder.mkdir(parents=True, exist_ok=True)
                target = folder / "live.md"
                G.text(target, "\n\n".join(f"초기 버전 REV0 문단 {j} " + "가" * 300 for j in range(60)))
                st.control(embed_delay=0.5)
                w16 = open_ws(st, folder, "WS-E16")
                writes = []
                for rev in range(1, 4):
                    for _ in range(60):
                        s, stt = st.ag("GET", f"/api/v1/workspaces/{w16}/index/status?focus=true")
                        if stt.get("indexing"):
                            break
                        time.sleep(0.25)
                    time.sleep(0.8)
                    G.text(target, "\n\n".join(f"수정 버전 REV{rev} 문단 {j} " + "나" * 300 for j in range(60)))
                    st.ag("POST", f"/api/v1/workspaces/{w16}/sync", {})
                    writes.append({"rev": rev, "t": time.time(), "indexing_when_written": stt.get("indexing")})
                st.control(embed_delay=0)
                final = wait_indexed(st, w16, timeout=600)
                con = db(st)
                fid = file_id(st, w16, "live.md")
                frow = dict(con.execute("SELECT * FROM workspace_file WHERE file_id=?", (fid,)).fetchone())
                jobs = [dict(r) for r in con.execute("SELECT file_revision, state, error_code FROM workspace_index_job WHERE file_id=? ORDER BY created_at", (fid,))]
                chunks = con.execute("SELECT COUNT(*), SUM(content LIKE '%REV3%'), SUM(content LIKE '%REV0%' OR content LIKE '%REV1%' OR content LIKE '%REV2%') FROM workspace_chunk WHERE file_id=?", (fid,)).fetchone()
                vec_old = con.execute("""SELECT COUNT(*) FROM workspace_chunk_vector v JOIN workspace_chunk c ON c.chunk_id=v.chunk_id
                                         WHERE c.file_id=? AND c.content NOT LIKE '%REV3%'""", (fid,)).fetchone()[0]
                orphan = con.execute("""SELECT COUNT(*) FROM workspace_chunk_vector v WHERE v.workspace_id=? AND v.chunk_id NOT IN
                                        (SELECT chunk_id FROM workspace_chunk)""", (w16,)).fetchone()[0]
                sc.data.update(writes=writes, final=final, file_revision=frow.get("revision"), jobs=jobs,
                               chunks={"total": chunks[0], "rev3": chunks[1], "older": chunks[2]}, vectors_on_old_text=vec_old, orphan_vectors=orphan)
                sc.check("at least one rewrite landed while the file was indexing", any(w["indexing_when_written"] for w in writes), writes)
                st_l = [(j["state"] or "").lower() for j in jobs]
                sc.check("a revision overtaken while indexing is cancelled with reason file_changed, the last job is ready",
                         any(x == "cancelled" and j["error_code"] == "file_changed" for x, j in zip(st_l, jobs)) and st_l[-1] == "ready"
                         and jobs[-1]["file_revision"] == frow.get("revision"), jobs)
                sc.check("only the final revision's chunks remain", chunks[0] > 0 and chunks[1] == chunks[0] and not chunks[2], sc.data["chunks"])
                sc.check("no vectors for older text, no orphan vectors", vec_old == 0 and orphan == 0, {"old": vec_old, "orphan": orphan})
                sc.save()
            except Exception:
                st.control(embed_delay=0)
                sc.save(error=traceback.format_exc())
    finally:
        st.stop_all()


if __name__ == "__main__":
    main()
