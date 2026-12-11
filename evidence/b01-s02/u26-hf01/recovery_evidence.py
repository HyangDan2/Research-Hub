"""U2.6-HF01 §7: judge each failed read of the retest with AGCore's own delivery-gate rule (DC-02:
``_read_recovered`` -> EvidenceTracker). Inputs are the recorded traces and the exact tool results the model
received (wire). Read only; run with AGCore on PYTHONPATH.  Usage: recovery_evidence.py <run-dir>"""
import json, sys
from pathlib import Path
from types import SimpleNamespace

from app.runtime.delivery_gate import _read_recovered
from app.runtime.state import ToolExecutionTrace

READS = {"document.search", "document.read_chunk", "document.get_outline", "workspace.read_file", "workspace.view_page",
         "workspace.list_files", "workspace.get_file_info", "workspace.search_text", "workspace.find_files"}


def spec(name):
    if name.startswith("workspace."):
        return SimpleNamespace(source="builtin", capability="workspace_" + name.split(".", 1)[1], side_effect="read",
                               is_read_only=name in READS, evidence=None)
    return SimpleNamespace(source="agtools", capability=name, side_effect="read", is_read_only=name in READS, evidence=None)


rt = SimpleNamespace(registry=SimpleNamespace(get=spec))
out = {}
for f in sorted(Path(sys.argv[1]).glob("S*-HF01*.json")):
    for i, t in enumerate(json.loads(f.read_text()).get("turns", [])):
        results = {}
        for w in t.get("wire") or []:
            for m in (w.get("request") or {}).get("messages", []):
                if m.get("role") == "tool":
                    results[m["tool_call_id"]] = m.get("content")
        traces = [ToolExecutionTrace(step=k, tool_name=x["tool_name"], tool_call_id=x["tool_call_id"], arguments=x["arguments"],
                                     status=x["status"], error_code=x.get("error_code"))
                  for k, x in enumerate((t.get("run") or {}).get("traces", []))]
        for k, tr in enumerate(traces):
            if tr.status != "failed":
                continue
            later = traces[k + 1:]
            ok = _read_recovered(tr, later, rt, results)
            by = next((s for s in later if s.status == "completed" and _read_recovered(tr, [s], rt, results)), None)
            out.setdefault(f"{f.stem}#T{i + 1}", []).append({
                "failed": tr.tool_name, "arguments": tr.arguments, "code": tr.error_code, "recovered_by_content_read": ok,
                "recovering_call": by and {"tool": by.tool_name, "arguments": by.arguments,
                                           "content_excerpt": (results.get(by.tool_call_id) or "")[:240]}})
print(json.dumps(out, indent=1, ensure_ascii=False))
(Path(sys.argv[1]) / "recovery_evidence.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
