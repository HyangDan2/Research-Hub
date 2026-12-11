"""WO-B01-S02 U2.6-HF01 §10: per-turn evidence extracted from the retest records (read only; no network).

For each run: offered tool names (R-07: web_search must be absent), model tool calls from the wire, the
runtime traces, original-vs-dispatched argument comparison (structural, by tool_call_id), tool-call origin
(every trace must be a call the model proposed), canonical errors + recovery blocks the model actually received
(the tool messages of the next model request), content reads, final answer, tokens and dispatches.

Usage: python analyze_hf01.py <run-dir>   -> <run-dir>/analysis.json and a text summary on stdout
"""
import json, sys
from pathlib import Path

RUN = Path(sys.argv[1])
CONTENT_TOOLS = {"document.read_chunk", "document.search", "workspace.read_file", "workspace.search_text",
                 "workspace.retrieve", "office.xlsx.analyze", "workspace.view_page"}


def norm(name):
    return name.replace("_", ".", 1) if "." not in name else name


def analyse_turn(t):
    run = t.get("run") or {}
    wire = t.get("wire") or []
    offered, proposed, tool_msgs, usage = set(), {}, {}, {"input": 0, "output": 0}
    for w in wire:
        req, resp = w.get("request") or {}, w.get("response") or {}
        offered |= {x["function"]["name"] for x in req.get("tools", [])}
        for m in req.get("messages", []):
            if m.get("role") == "tool" and m.get("tool_call_id"):
                tool_msgs[m["tool_call_id"]] = m.get("content")
        for ch in resp.get("choices", []) if isinstance(resp, dict) else []:
            for tc in (ch.get("message") or {}).get("tool_calls") or []:
                try:
                    args = json.loads(tc["function"]["arguments"] or "{}")
                except ValueError:
                    args = {"__unparseable__": tc["function"]["arguments"]}
                proposed[tc["id"]] = {"name": tc["function"]["name"], "arguments": args}
        u = resp.get("usage") if isinstance(resp, dict) else None
        if u:
            usage["input"] += u.get("prompt_tokens", 0); usage["output"] += u.get("completion_tokens", 0)
    calls = []
    for tr in run.get("traces", []):
        cid = tr.get("tool_call_id")
        p = proposed.get(cid)
        rec = {"tool": tr["tool_name"], "tool_call_id": cid, "status": tr["status"], "error_code": tr.get("error_code"),
               "dispatched_arguments": tr.get("arguments"), "model_arguments": p and p["arguments"],
               "origin": "model" if p else "NOT_FROM_MODEL",
               "arguments_identical": bool(p) and p["arguments"] == tr.get("arguments"),
               "name_identical": bool(p) and norm(p["name"]) == tr["tool_name"]}
        msg = tool_msgs.get(cid)
        if msg is not None:
            try:
                body = json.loads(msg)
            except ValueError:
                body = None
            if isinstance(body, dict) and tr["status"] == "failed":
                rec["error_to_model"] = {k: body.get(k) for k in ("code", "message", "retryable", "context", "recovery")
                                         if k in body}
            elif tr["status"] == "completed":
                rec["result_excerpt"] = msg[:300]
        calls.append(rec)
    return {
        "scenario": t.get("scenario"), "run_id": t.get("run_id"), "status": run.get("status"),
        "error": (run.get("error") or {}).get("code"), "prompt": t.get("prompt"),
        "web_search_offered": "web_search" in offered, "offered_tools": sorted(offered),
        "model_calls": len(proposed), "traces": len(calls),
        "system_generated_calls": sum(1 for c in calls if c["origin"] != "model"),
        "argument_mutations": sum(1 for c in calls if c["origin"] == "model" and not c["arguments_identical"]),
        "calls": calls, "final_answer": run.get("answer"), "partial_reasons": run.get("partial_reasons"),
        "evidence_coverage": run.get("evidence_coverage"), "sources": run.get("sources"),
        "tokens_provider_reported": usage, "model_requests": len(wire), "ledger_dispatches": len(t.get("dispatches") or []),
        "http_429": t.get("http_429"), "elapsed_s": t.get("elapsed_s")}


out = {}
for f in sorted(RUN.glob("S*.json")):
    data = json.loads(f.read_text())
    out[f.stem] = {"fixtures": data.get("fixtures"), "turns": [analyse_turn(t) for t in data.get("turns", [])],
                   **({k: data[k] for k in ("harness_error", "stopped_by_http_429") if k in data})}
(RUN / "analysis.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
tot = {"model_requests": 0, "input": 0, "output": 0, "system_generated_calls": 0, "argument_mutations": 0}
for name, s in out.items():
    for t in s["turns"]:
        tot["model_requests"] += t["model_requests"]; tot["input"] += t["tokens_provider_reported"]["input"]
        tot["output"] += t["tokens_provider_reported"]["output"]
        tot["system_generated_calls"] += t["system_generated_calls"]; tot["argument_mutations"] += t["argument_mutations"]
        print(f"{t['scenario']}: {t['status']} err={t['error']} web_search_offered={t['web_search_offered']} "
              f"sys_calls={t['system_generated_calls']} mutations={t['argument_mutations']} reqs={t['model_requests']}")
        for c in t["calls"]:
            e = c.get("error_to_model") or {}
            print(f"   {c['tool']} {json.dumps(c['dispatched_arguments'], ensure_ascii=False)} -> {c['status']} {c['error_code'] or ''} "
                  f"{(e.get('context') or {}).get('reason', '')} hint={json.dumps((e.get('recovery') or {}).get('suggestion'), ensure_ascii=False)}")
        print("   ANSWER:", (t["final_answer"] or "").replace("\n", " ")[:400])
print("TOTAL", tot)
