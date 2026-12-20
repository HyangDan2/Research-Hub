"""Reduce live QA REST, captured SSE and read-only trajectory evidence."""
import csv
import json
import sys
from pathlib import Path
from statistics import median

raw, out, truth_path = map(Path, sys.argv[1:])
truth = json.loads(truth_path.read_text())["documents"]
events = json.loads((raw / "read-only-export.json").read_text())
rows = []
turns = []
for cohort in ("run-B1B2", "run-RESUME", "run-H"):
    for item in json.loads((raw / cohort / "summary.json").read_text())["runs"]:
        test, rep, rid = item["group"], item["label"], item["run_id"]
        snap = json.loads((raw / cohort / f"{test}_{rep}.json").read_text())
        summary = events["runtime"][rid]["trajectory"]
        outcome = next((entry for entry in reversed(summary) if entry["event_type"] == "OutcomeEvent"), {})
        calls = snap.get("model_usage") or []
        coverage = item["document_coverage"]
        target = {"B1": "전체_규정집.md", "B2": "분기_운영_백서.md"}.get(test)
        missing_covered = None
        if target and len(coverage or []) == 1:
            missing_covered = [fact["chapter"] for fact in truth[target] if fact["code"] not in item["codes_found"]
                               and any(start <= fact["range"][0] and end >= fact["range"][1]
                                       for start, end in coverage[0]["ranges"])]
        rows.append({
            "cohort": cohort, "test": test, "repeat": rep, "id": rid, "status": item["status"],
            "sse_status": ((item.get("terminal_sse") or {}).get("data") or {}).get("status"),
            "trajectory_status": outcome.get("terminal_status"),
            "trajectory_outcome": outcome.get("outcome"),
            "latency_s": item["latency_s"], "codes_found": len(item["codes_found"]),
            "codes_expected": len(item["codes_expected"]),
            "coverage_ratio": [entry.get("ratio") for entry in coverage or []],
            "missing_chapters_in_covered_ranges": missing_covered,
            "estimated_input": item["estimated_input_tokens"],
            "provider_input_complete": item["provider_prompt_tokens"],
            "provider_input_reported_subtotal": item["provider_prompt_tokens_reported_subtotal"],
            "provider_output_reported_subtotal": item["provider_output_tokens_reported_subtotal"],
            "reported_input_calls": sum(call.get("provider_prompt_tokens") is not None for call in calls),
            "calls": len(calls), "duplicate_queries_or_reads": item["duplicate_reads"],
            "finish_reasons": [call.get("finish_reason") for call in calls],
            "http_statuses": [call.get("http_status") for call in calls if call.get("http_status") is not None],
            "partial_reasons": list((item["partial_reasons"] or {}).keys()),
            "error_code": (snap.get("error") or {}).get("code"),
            "model": snap.get("model_label"),
        })
        for call in calls:
            turns.append([cohort, test, rep, rid, *[call.get(key) for key in (
                "step", "dispatch", "purpose", "estimated_input_tokens", "provider_prompt_tokens",
                "provider_completion_tokens", "duration_ms", "finish_reason", "http_status")]])

with (out / "TURN_USAGE.csv").open("w", newline="") as target_csv:
    writer = csv.writer(target_csv, lineterminator="\n")
    writer.writerow(["cohort", "test", "repeat", "run_id", "step", "dispatch", "purpose",
                     "estimated_input_tokens", "provider_prompt_tokens", "provider_completion_tokens",
                     "duration_ms", "finish_reason", "http_status"])
    writer.writerows(turns)

qualified = [row for row in rows if row["cohort"] != "run-H"]
drift_admissions = events["dispatch"]
with (out / "LIVE_METRICS.json").open("w") as f:
    json.dump({
        "runs": rows, "qualified_summary": {
            "runs": len(qualified),
            "latency_s_min": min(row["latency_s"] for row in qualified),
            "latency_s_median": median(row["latency_s"] for row in qualified),
            "latency_s_max": max(row["latency_s"] for row in qualified),
            "estimated_input": sum(row["estimated_input"] for row in qualified),
            "provider_input_reported_subtotal": sum(row["provider_input_reported_subtotal"] or 0 for row in qualified),
            "provider_output_reported_subtotal": sum(row["provider_output_reported_subtotal"] or 0 for row in qualified),
            "calls": sum(row["calls"] for row in qualified),
            "provider_input_reported_calls": sum(row["reported_input_calls"] for row in qualified),
            "rest_sse_trajectory_status_matches": sum(row["status"] == row["sse_status"] == row["trajectory_status"] for row in qualified),
            "duplicate_queries_or_reads": sum(row["duplicate_queries_or_reads"] for row in qualified),
            "http_429_observed": sum(row["http_statuses"].count(429) for row in qualified),
            "bridge_dispatch_rows_retained": sum(row["started"] < 1797734907 for row in drift_admissions),
        },
        "excluded_cohort": {
            "reason": "Pi route drift to v4; different bridge variant and upstream account",
            "dispatch_rows": len(drift_admissions),
            "min_observed_start_gap_s": min(b["started"] - a["started"] for a, b in zip(drift_admissions, drift_admissions[1:])),
        },
    }, f, indent=2, ensure_ascii=False)
