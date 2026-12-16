"""ADDENDUM 01 F02 — live model tool-use on the pi QA route (hd2ai-beta-qa). Records the tool the model chose, its call id,
arguments and result status. A read_file answer is NOT counted as an office.xlsx.analyze pass. Stops on 429. No tokens printed."""
import json, sys, time, uuid
sys.argv = [sys.argv[0], sys.argv[1], "/dev/null", "3"]
import importlib.util
spec = importlib.util.spec_from_file_location("live", "/tmp/close03_wpa_live.py"); live = importlib.util.module_from_spec(spec)
import os
os.environ.setdefault("C03_FOLDER", "close03b")
spec.loader.exec_module(live)
from pathlib import Path
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
wid = json.load(open("/tmp/close03_wpa_out2/summary.json"))["workspace"]
prompts = [("natural", "매출 보고서.xlsx를 스프레드시트 분석 기능으로 분석해서 지역별 매출 합계를 알려줘"),
           ("named_tool", "office.xlsx.analyze 도구로 '매출 보고서.xlsx' 파일의 '매출' 시트를 분석해서 매출 합계를 알려줘")]
rows = []
for rep in range(1, 4):
    for sid, msg in prompts:
        snap = live.run(wid, msg)
        traces = snap.get("traces") or []
        row = {"rep": rep, "scenario": sid, "status": snap.get("status") or snap.get("start_status"), "latency_s": snap.get("_latency_s"),
               "tools": [{"name": t.get("tool_name"), "call_id": t.get("tool_call_id") or t.get("call_id"), "args": t.get("arguments"),
                          "status": t.get("status"), "error_code": t.get("error_code")} for t in traces],
               "answer_head": (snap.get("answer") or "")[:300], "usage": snap.get("usage")}
        rows.append(row)
        (OUT / f"{sid}_rep{rep}.json").write_text(json.dumps(snap, ensure_ascii=False, indent=1, default=str))
        print(json.dumps({k: row[k] for k in ("rep", "scenario", "status", "latency_s")} | {"tools": [(t["name"], t["status"], t["error_code"]) for t in row["tools"]]}, ensure_ascii=False)[:500], flush=True)
        if live.limited({"s": row["status"], "a": snap.get("error"), "b": snap.get("start_body")}):
            print("STOPPED: rate limited"); break
(OUT / "summary.json").write_text(json.dumps({"workspace": wid, "runs": rows}, ensure_ascii=False, indent=1, default=str))
print("DONE")
