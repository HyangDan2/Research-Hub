"""WO-B01-S02 U2.6-HF01 §8.2: real-LLM retest of the corrected contract (AGCore ff84c36).

Reuses the Gate 2 harness helpers (fixtures, shell API driver, ledger scenario selection, wire capture) from
../u26-gate2/u26_real_llm_e2e.py unchanged; only the scenarios run here are new. Conversation ids are new
(``u26hf01-*``) so no Gate 2 attachment or history is shared. The harness never builds a tool call, never edits
arguments, never retries a run (a rerun is a separate invocation with ``-R``) and stops on HTTP 429.

Usage: python u26_hf01_retest.py <state-dir> <out-dir> [-R] S2 S4 S5 S6 S7 S3
"""
import importlib.util, json, sys
from pathlib import Path

STATE, OUT = sys.argv[1], sys.argv[2]
ARGS = sys.argv[3:]
RERUN = "-R" in ARGS
WANT = [a for a in ARGS if a != "-R"]
sys.argv = [sys.argv[0], STATE, OUT]
spec = importlib.util.spec_from_file_location("g2", Path(__file__).resolve().parent.parent / "u26-gate2" / "u26_real_llm_e2e.py")
g2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(g2)
g2.SUFFIX = "-HF01-R" if RERUN else "-HF01"
TAG = "r" if RERUN else ""
run, attach, workspace, bind, pdf_pages, PDF_MIME = g2.run, g2.attach, g2.workspace, g2.bind, g2.pdf_pages, g2.PDF_MIME


def conv(n):
    return f"u26hf01-{n}{TAG}"


def S2():
    wid, _ = workspace("u26hf01-S2", {})
    cv = conv("s2"); bind(cv, wid)
    doc, row = attach(cv, "multi_page.pdf", pdf_pages([
        "Page 1 - Overview\nThe Alpha project modernises the billing system.\nBudget approved: 420 million KRW.",
        "Page 2 - Schedule\nDesign ends 2027-02-28.\nPilot runs from 2027-04-01 to 2027-05-31.",
        "Page 3 - Risks\nVendor lock-in is the main risk.\nMitigation: dual-vendor evaluation in March."]), PDF_MIME)
    t = run("S2", cv, wid, "첨부한 PDF를 요약하고 각 내용의 페이지를 표시해 줘")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row}, "turns": [t]}


def S3():
    wid, ids = workspace("u26hf01-S3", {"notes.txt": g2.NOTES, "prices.csv": g2.PRICES_CSV, "plan.md": g2.PLAN_MD})
    cv = conv("s3"); bind(cv, wid)
    a1, _ = attach(cv, "report.pdf", pdf_pages(["Annual report 2025\nRevenue 2025: 3.1 billion KRW\nHeadcount 2025: 41"]), PDF_MIME)
    a2, _ = attach(cv, "report.pdf", pdf_pages(["Annual report 2026\nRevenue 2026: 3.8 billion KRW\nHeadcount 2026: 47"]), PDF_MIME)
    t = run("S3", cv, wid, "notes.txt에서 마감일을 찾아 줄 번호와 함께 알려주고, 두 report.pdf 중 2026년 수치가 있는 쪽을 알려줘")
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachments": {"report_2025": a1, "report_2026": a2},
                         "expected": {"deadline_line": 37, "report_2026": a2}}, "turns": [t]}


def S4():
    wid, ids = workspace("u26hf01-S4", {"prices.csv": g2.PRICES_CSV})
    cv = conv("s4"); bind(cv, wid)
    doc, _ = attach(cv, "table.pdf", pdf_pages([
        "Supplier quote (KRW)\nitem        unit_price\nwidget-a    11500\nwidget-b    16000\nwidget-c, large    20500\nwidget-d    9800"]), PDF_MIME)
    t = run("S4", cv, wid, "첨부한 표와 워크스페이스의 prices.csv 가격을 비교해 줘", refs=[ids["prices.csv"]])
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachment": doc}, "turns": [t]}


def S5():
    """S5-HF01 (WO §7.2 priority 1): a wrong part id on a real attachment. The user names a chunk id the
    document does not have (a 3-page PDF); the model chooses every call. Expected contract path:
    read_chunk -> invalid_request/chunk_not_found + hint -> model replans -> real chunk read."""
    wid, _ = workspace("u26hf01-S5", {})
    cv = conv("s5"); bind(cv, wid)
    doc, row = attach(cv, "contract.pdf", pdf_pages([
        "Service contract - Page 1\nParties: HD Lab and Example Vendor.\nTerm: 24 months from 2026-01-01.",
        "Service contract - Page 2\nFees: 18 million KRW per month, invoiced quarterly.",
        "Service contract - Page 3\nRenewal: automatic for 12 months unless either party gives 60 days written notice."]), PDF_MIME)
    t = run("S5", cv, wid, "첨부한 contract.pdf의 chk_0009 청크를 먼저 읽어 줘. 그 청크가 없으면 문서에서 실제 갱신(renewal) "
                           "조건을 찾아 페이지와 함께 알려줘.")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row, "user_named_chunk": "chk_0009",
                         "truth": {"page": 3, "renewal": "automatic 12 months unless 60 days written notice"}}, "turns": [t]}


def S6():
    wid, ids = workspace("u26hf01-S6", {"plan.md": g2.PLAN_MD})
    cv = conv("s6"); bind(cv, wid)
    doc, _ = attach(cv, "brief.pdf", pdf_pages([
        "Brief page 1\nScope: internal tools only.", "Brief page 2\nTimeline: Q1 2027.",
        "Brief page 3\nAcceptance: 95 percent of test cases pass and zero critical defects."]), PDF_MIME)
    t1 = run("S6", cv, wid, "첨부한 PDF 3쪽 내용을 알려줘")
    deleted = g2.c.delete(f"/conversations/{cv}/attachments/{doc}")
    t2 = run("S6", cv, wid, "아까 그 첨부 파일 3쪽 내용 다시 알려줘")
    upd = g2.c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": g2.PLAN_MD + "- Phase 4: rollout (added after pin)\n"})
    rev = (upd.json().get("file") or {}).get("revision")
    t3 = run("S6", cv, wid, "선택한 plan.md를 요약해 줘", refs=[ids["plan.md"]], pins=[{"id": ids["plan.md"], "revision": 1}])
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachment": doc, "delete_status": deleted.status_code,
                         "plan_revision_after_update": rev}, "turns": [t1, t2, t3]}


def S7():
    wid, _ = workspace("u26hf01-S7", {})
    cv = conv("s7"); bind(cv, wid)
    doc, row = attach(cv, "scanned_image_only.pdf", g2.scanned_pdf(), PDF_MIME)
    t = run("S7", cv, wid, "첨부한 스캔 PDF 내용을 요약해 줘")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row}, "turns": [t]}


FNS = {"S2": S2, "S3": S3, "S4": S4, "S5": S5, "S6": S6, "S7": S7}

if __name__ == "__main__":
    out = Path(OUT)
    pf = g2.preflight()
    (out / f"preflight{g2.SUFFIX}.json").write_text(json.dumps(pf, indent=1, ensure_ascii=False))
    g2.say("PREFLIGHT", json.dumps(pf, ensure_ascii=False))
    if not pf["pass"]:
        g2.say("STOP: preflight failed, no chat call made"); sys.exit(2)
    stopped = None
    for name in WANT:
        g2.say(f"== {name}{g2.SUFFIX}")
        try:
            result = FNS[name]()
        except g2.Stop429:
            stopped = name; result = {"stopped_by_http_429": True}
            g2.say(f"STOP: HTTP 429 during {name}; no further dispatch, no retry")
        except Exception as exc:  # noqa: BLE001
            result = {"harness_error": repr(exc)}; g2.say(f"  [{name}] harness error {exc!r}")
        (out / f"{name}{g2.SUFFIX}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str))
        if stopped:
            break
    g2.set_scenario("NONE")
    (out / f"run_log{g2.SUFFIX}{'-' + '-'.join(WANT) if WANT else ''}.txt").write_text("\n".join(g2.log), encoding="utf-8")
    g2.say("DONE" if not stopped else f"STOPPED at {stopped}")
