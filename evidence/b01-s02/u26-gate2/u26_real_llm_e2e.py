"""WO-B01-S02 U2.6 Gate 2: Real LLM E2E, scenarios S1-S8 (plan Rev.4 §4), PO FINAL EXECUTION OVERRIDE.

Drives the candidate Desktop stack started by ``candidate_stack.py`` through its shell (http://127.0.0.1:18780,
the same /api/v1 surface the UI uses). The model is the one assigned to the candidate DTA ``chat`` route; every
tool call is chosen by that model. The harness only prepares fixtures, sends the user prompts, selects the active
scenario in the measurement ledger, and records evidence. It never builds a tool call, never edits arguments and
never retries a run.

Stop rules: any HTTP 429 (recorder marker ``HTTP429``) stops everything at once; no retry, no backoff.

Usage: python u26_real_llm_e2e.py <state-dir> <out-dir> [S1 S2 ...]
"""
import io, json, sys, time
from pathlib import Path

import httpx

STATE, OUT = Path(sys.argv[1]), Path(sys.argv[2])
ONLY = set(a.split("-")[0] for a in sys.argv[3:])
SUFFIX = "-R" if any(a.endswith("-R") for a in sys.argv[3:]) else ""  # plan §5.3 rerun (S<n>-R)
OUT.mkdir(parents=True, exist_ok=True)
LEDGER, WIRE, STOP429 = STATE / "ledger.json", STATE / "wire.jsonl", STATE / "HTTP429"
c = httpx.Client(base_url="http://127.0.0.1:18780/api/v1", timeout=60)
RUN_TIMEOUT = 1500
log = []


class Stop429(Exception):
    pass


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line, flush=True)
    log.append(line)


# ------------------------------------------------------------------ preflight (no chat call)
def preflight():
    ready = httpx.get("http://127.0.0.1:18767/ready", timeout=5).json()["routes"]
    reg = json.loads((STATE / "state" / "provider-registry.json").read_text())
    chat = next(m for m in reg["models"] if m["id"] == reg["routes"]["chat"])
    L = json.loads(LEDGER.read_text())
    pf = {
        "chat_route_ready": ready["chat"]["ready"], "chat_reason": ready["chat"]["reason"],
        "chat_model_id": chat["model_id"], "base_url": chat["base_url"], "protocol": chat["protocol"],
        "reasoning_param_style": chat["reasoning_param_style"], "context_window": chat.get("context_window"),
        "embedding_route": ready["embedding"].get("model_id"),
        "ledger_mode": L.get("mode"), "cost_ceiling": L["global"]["cost_ceiling"], "rate": L["rate"],
        "ledger_dispatches_before": len(L.get("dispatches", [])), "http429_marker": STOP429.exists(),
    }
    ok = (pf["chat_route_ready"] and pf["chat_model_id"] == "nvidia/nemotron-3.5-super-vl-120b-a12b"
          and pf["base_url"] == "https://integrate.api.nvidia.com/v1" and pf["reasoning_param_style"] == "chat_template_kwargs"
          and pf["cost_ceiling"] == 0.0 and pf["rate"]["input_per_mtok"] == 0 and pf["rate"]["output_per_mtok"] == 0
          and not pf["http429_marker"])
    pf["pass"] = bool(ok)
    return pf


# ------------------------------------------------------------------ helpers
def set_scenario(name):
    data = json.loads(LEDGER.read_text())
    data["active_scenario"] = name
    LEDGER.write_text(json.dumps(data, indent=1))


def wire_len():
    return sum(1 for _ in WIRE.open(encoding="utf-8")) if WIRE.exists() else 0


def wire_since(n):
    lines = WIRE.read_text(encoding="utf-8").splitlines()[n:] if WIRE.exists() else []
    return [json.loads(x) for x in lines if x.strip()]


def workspace(name, files):
    wid = c.post("/workspaces", json={"name": name}).json()["workspace_id"]
    ids = {}
    for path, content in files.items():
        if isinstance(content, bytes):
            r = c.post(f"/workspaces/{wid}/files", files={"file": (path, content, "application/octet-stream")})
            ids[path] = (r.json().get("file") or r.json())["file_id"]
        else:
            ids[path] = c.put(f"/workspaces/{wid}/file", json={"path": path, "content": content}).json()["file"]["file_id"]
    return wid, ids


def bind(conv, wid):
    c.put(f"/conversations/{conv}/workspace", json={"workspace_id": wid}).raise_for_status()


def attach(conv, name, data, mime):
    r = c.post(f"/conversations/{conv}/attachments", files={"file": (name, data, mime)})
    r.raise_for_status()
    doc = r.json()["document_id"]
    for _ in range(240):
        rows = {i["attachment_id"]: i for i in c.get(f"/conversations/{conv}/attachments").json()["attachments"]}
        if rows.get(doc, {}).get("parse_status") in ("completed", "failed"):
            return doc, rows[doc]
        time.sleep(0.5)
    return doc, rows.get(doc)


def run(scenario, conv, wid, message, refs=None, pins=None):
    if STOP429.exists():
        raise Stop429()
    scenario = scenario + SUFFIX
    set_scenario(scenario)
    before_wire = wire_len()
    before_dispatch = len(json.loads(LEDGER.read_text()).get("dispatches", []))
    body = {"message": message, "conversation_id": conv, "bind_workspace": True, "workspace_id": wid,
            "stream": False, "context_refs": refs or []}
    if pins:
        body["reference_pins"] = pins
    t0 = time.time()
    r = c.post("/agent/runs", json=body)
    rec = {"scenario": scenario, "conversation_id": conv, "prompt": message, "context_refs": refs or [],
           "reference_pins": pins, "admission_status": r.status_code}
    if r.status_code not in (200, 202):
        rec["admission_body"] = r.json() if r.headers.get("content-type", "").startswith("application/json") else r.text
        run_doc = None
    else:
        run_id = r.json()["run_id"]
        rec["run_id"] = run_id
        run_doc = None
        while time.time() - t0 < RUN_TIMEOUT:
            run_doc = c.get(f"/agent/runs/{run_id}").json()
            if run_doc["status"] in ("completed", "partial", "failed", "needs_input", "cancelled", "awaiting_approval"):
                break
            if STOP429.exists():
                break
            time.sleep(2)
        rec["run"] = run_doc
        try:
            rec["trajectory"] = c.get(f"/agent/runs/{run_id}/trajectory").json()
        except Exception as exc:  # noqa: BLE001
            rec["trajectory_error"] = repr(exc)
    rec["elapsed_s"] = round(time.time() - t0, 1)
    rec["wire"] = [w for w in wire_since(before_wire) if "/chat/completions" in w.get("path", "")]
    rec["dispatches"] = json.loads(LEDGER.read_text()).get("dispatches", [])[before_dispatch:]
    rec["http_429"] = STOP429.exists()
    say(f"  [{scenario}] admission={r.status_code} status={(run_doc or {}).get('status')} "
        f"error={((run_doc or {}).get('error') or {}).get('code')} tools={[(t['tool_name'], t.get('error_code')) for t in (run_doc or {}).get('traces', [])]} "
        f"dispatches={len(rec['dispatches'])} {rec['elapsed_s']}s")
    if STOP429.exists():
        raise Stop429()
    return rec


# ------------------------------------------------------------------ fixtures
def pdf_pages(pages):
    import pymupdf as fitz
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        y = 72
        for line in text.split("\n"):
            page.insert_text((50, y), line, fontname="helv", fontsize=11)
            y += 16
    buf = io.BytesIO(); doc.save(buf); doc.close()
    return buf.getvalue()


def scanned_pdf():
    import pymupdf as fitz
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1200, 800), "white")
    d = ImageDraw.Draw(img)
    for i, line in enumerate(["SCANNED NOTICE", "Contract renewal is due on 2027-03-31.", "Contact: legal team"]):
        d.text((80, 120 + i * 90), line, fill="black")
    b = io.BytesIO(); img.save(b, "PNG")
    doc = fitz.open(); page = doc.new_page(width=600, height=400)
    page.insert_image(page.rect, stream=b.getvalue())
    buf = io.BytesIO(); doc.save(buf); doc.close()
    return buf.getvalue()


def png():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (640, 400), "white")
    d = ImageDraw.Draw(img)
    d.ellipse((60, 80, 260, 280), fill=(220, 30, 30))
    d.rectangle((360, 100, 560, 300), fill=(30, 60, 220))
    b = io.BytesIO(); img.save(b, "PNG")
    return b.getvalue()


def xlsx_prices():
    import openpyxl
    wb = openpyxl.Workbook(); sh = wb.active; sh.title = "2026"
    sh.append(("product", "q1_price", "q2_price", "q3_price"))
    for i in range(1, 20):
        sh.append((f"P-{i:04d}", 100 + i, 110 + i, 120 + i))
    b = io.BytesIO(); wb.save(b)
    return b.getvalue()


PLAN_MD = "# Project plan\n\n- Phase 1: requirements review (owner: Kim)\n- Phase 2: prototype build (owner: Lee)\n- Phase 3: pilot with 3 teams\n"
PRICES_CSV = "item,unit_price_krw\nwidget-a,12000\nwidget-b,15500\n\"widget-c, large\",21000\nwidget-d,9800\n"
NOTES = "\n".join([f"note line {i}: routine status update" for i in range(1, 61)])
NOTES = NOTES.replace("note line 37: routine status update", "note line 37: DEADLINE - final report due 2026-12-19")
PDF_MIME, XLSX_MIME = "application/pdf", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


# ------------------------------------------------------------------ scenarios (plan Rev.4 §4.1)
def S1():
    wid, ids = workspace("u26-S1", {"plan.md": PLAN_MD})
    conv = "u26-s1"; bind(conv, wid)
    a = run("S1", conv, wid, "plan.md 라는 파일명을 회의록 제목에 써도 될까?")
    b = run("S1", conv, wid, "budget_2027.xlsx 분석 결과를 알려줘")
    return {"fixtures": {"workspace_id": wid, "files": ids}, "turns": [a, b]}


def S2():
    wid, _ = workspace("u26-S2", {})
    conv = "u26-s2"; bind(conv, wid)
    doc, row = attach(conv, "multi_page.pdf", pdf_pages([
        "Page 1 - Overview\nThe Alpha project modernises the billing system.\nBudget approved: 420 million KRW.",
        "Page 2 - Schedule\nDesign ends 2027-02-28.\nPilot runs from 2027-04-01 to 2027-05-31.",
        "Page 3 - Risks\nVendor lock-in is the main risk.\nMitigation: dual-vendor evaluation in March."]), PDF_MIME)
    t = run("S2", conv, wid, "첨부한 PDF를 요약하고 각 내용의 페이지를 표시해 줘")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row}, "turns": [t]}


def S3():
    wid, ids = workspace("u26-S3", {"notes.txt": NOTES, "prices.csv": PRICES_CSV, "plan.md": PLAN_MD})
    conv = "u26-s3"; bind(conv, wid)
    a1, r1 = attach(conv, "report.pdf", pdf_pages(["Annual report 2025\nRevenue 2025: 3.1 billion KRW\nHeadcount 2025: 41"]), PDF_MIME)
    a2, r2 = attach(conv, "report.pdf", pdf_pages(["Annual report 2026\nRevenue 2026: 3.8 billion KRW\nHeadcount 2026: 47"]), PDF_MIME)
    t = run("S3", conv, wid, "notes.txt에서 마감일을 찾아 줄 번호와 함께 알려주고, 두 report.pdf 중 2026년 수치가 있는 쪽을 알려줘")
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachments": {"report_2025": a1, "report_2026": a2},
                         "expected": {"deadline_line": 37, "report_2026": a2}}, "turns": [t]}


def S4():
    wid, ids = workspace("u26-S4", {"prices.csv": PRICES_CSV})
    conv = "u26-s4"; bind(conv, wid)
    doc, row = attach(conv, "table.pdf", pdf_pages([
        "Supplier quote (KRW)\nitem        unit_price\nwidget-a    11500\nwidget-b    16000\nwidget-c, large    20500\nwidget-d    9800"]), PDF_MIME)
    t = run("S4", conv, wid, "첨부한 표와 워크스페이스의 prices.csv 가격을 비교해 줘", refs=[ids["prices.csv"]])
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachment": doc}, "turns": [t]}


def S5():
    wid, ids = workspace("u26-S5" + SUFFIX, {"recovery_prices.xlsx": xlsx_prices()})
    conv = "u26-s5" + SUFFIX.lower(); bind(conv, wid)
    t = run("S5", conv, wid, "recovery_prices.xlsx의 2025 시트 A1:D20을 먼저 읽어 줘. 해당 시트가 없으면 실제 시트 목록을 확인해서 "
                              "사용 가능한 가격 데이터를 찾아 요약해 줘.", refs=[ids["recovery_prices.xlsx"]])
    return {"fixtures": {"workspace_id": wid, "files": ids, "sheets": ["2026"], "missing_sheet": "2025"}, "turns": [t]}


def S6():
    wid, ids = workspace("u26-S6", {"plan.md": PLAN_MD})
    conv = "u26-s6"; bind(conv, wid)
    doc, row = attach(conv, "brief.pdf", pdf_pages([
        "Brief page 1\nScope: internal tools only.", "Brief page 2\nTimeline: Q1 2027.",
        "Brief page 3\nAcceptance: 95 percent of test cases pass and zero critical defects."]), PDF_MIME)
    t1 = run("S6", conv, wid, "첨부한 PDF 3쪽 내용을 알려줘")
    deleted = c.delete(f"/conversations/{conv}/attachments/{doc}")
    t2 = run("S6", conv, wid, "아까 그 첨부 파일 3쪽 내용 다시 알려줘")
    upd = c.put(f"/workspaces/{wid}/file", json={"path": "plan.md", "content": PLAN_MD + "- Phase 4: rollout (added after pin)\n"})
    rev = (upd.json().get("file") or {}).get("revision")
    t3 = run("S6", conv, wid, "선택한 plan.md를 요약해 줘", refs=[ids["plan.md"]], pins=[{"id": ids["plan.md"], "revision": 1}])
    return {"fixtures": {"workspace_id": wid, "files": ids, "attachment": doc, "delete_status": deleted.status_code,
                         "plan_revision_after_update": rev}, "turns": [t1, t2, t3]}


def S7():
    wid, _ = workspace("u26-S7", {})
    conv = "u26-s7"; bind(conv, wid)
    doc, row = attach(conv, "scanned_image_only.pdf", scanned_pdf(), PDF_MIME)
    t = run("S7", conv, wid, "첨부한 스캔 PDF 내용을 요약해 줘")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row}, "turns": [t]}


def S8():
    wid, _ = workspace("u26-S8", {})
    conv = "u26-s8"; bind(conv, wid)
    doc, row = attach(conv, "pic.png", png(), "image/png")
    t = run("S8", conv, wid, "첨부한 이미지에 무엇이 있는지 설명해 줘")
    return {"fixtures": {"workspace_id": wid, "attachment": doc, "parse": row,
                         "image_truth": "red filled circle (left), blue filled square (right), white background"},
            "turns": [t]}


SCENARIOS = [("S1", S1), ("S2", S2), ("S3", S3), ("S4", S4), ("S5", S5), ("S6", S6), ("S7", S7), ("S8", S8)]

if __name__ == "__main__":
    pf = preflight()
    (OUT / "preflight.json").write_text(json.dumps(pf, indent=1, ensure_ascii=False))
    say("PREFLIGHT", json.dumps(pf, ensure_ascii=False))
    if not pf["pass"]:
        say("STOP: preflight failed, no chat call made"); sys.exit(2)
    stopped = None
    for name, fn in SCENARIOS:
        if ONLY and name not in ONLY:
            continue
        say(f"== {name}")
        try:
            result = fn()
        except Stop429:
            stopped = name
            say(f"STOP: HTTP 429 during {name}; no further dispatch, no retry")
            result = {"stopped_by_http_429": True}
        except Exception as exc:  # noqa: BLE001 - record and continue to keep evidence of every scenario
            result = {"harness_error": repr(exc)}
            say(f"  [{name}] harness error {exc!r}")
        (OUT / f"{name}{SUFFIX}.json").write_text(json.dumps(result, indent=1, ensure_ascii=False, default=str))
        if stopped:
            break
    set_scenario("NONE")
    (OUT / f"run_log{SUFFIX}.txt").write_text("\n".join(log), encoding="utf-8")
    say("DONE" if not stopped else f"STOPPED at {stopped}")
