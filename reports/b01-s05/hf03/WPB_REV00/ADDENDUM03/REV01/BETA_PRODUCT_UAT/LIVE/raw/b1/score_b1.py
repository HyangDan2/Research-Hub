import collections
import hashlib
import json
import re
import sys
from pathlib import Path

source = Path(sys.argv[1])
references = json.loads(source.read_text())["documents"]["전체_규정집.md"]
expected = {entry["code"]: entry["chapter"] for entry in references}
data = json.loads(Path(sys.argv[2]).read_text())
events = data["events"]
terminal = next((event for event in reversed(events) if event.get("terminal_status")), {})
features = terminal.get("next_state_features", {})
messages = [m for m in data["messages"] if m["role"] == "assistant" and m["content"]]
answer = messages[-1]["content"] if messages else ""
tokens = set(re.findall(r"(?<![A-Za-z0-9-])W-[A-Z0-9]{10}(?![A-Za-z0-9-])", answer))
usage = [entry for event in events if not event.get("terminal_status") for entry in
         event.get("next_state_features", {}).get("model_usage", ())]
if features.get("model_usage"):
    usage = features["model_usage"]
def sum_observed(key):
    observed = [record[key] for record in usage if isinstance(record.get(key), int)]
    return {"total": sum(observed) if observed else None, "observed_dispatches": len(observed)}
metrics = {
    "run_id": data["run_id"],
    "status": terminal.get("terminal_status"),
    "outcome": terminal.get("outcome"),
    "reason_code": features.get("reason_code"),
    "trace_elapsed_seconds": round(terminal["timestamp"] - events[0]["timestamp"], 3) if terminal else None,
    "stored_answer_sha256": hashlib.sha256(answer.encode()).hexdigest() if messages else None,
    "code_presence": {"present": len(tokens & expected.keys()), "required": len(expected),
                      "absent_chapters": sorted(expected[code] for code in expected.keys() - tokens),
                      "unexpected_codes": sorted(tokens - expected.keys())},
    "model_dispatches_with_usage_entries": len(usage),
    "usage": {key: sum_observed(key) for key in
              ("estimated_input_tokens", "provider_prompt_tokens", "provider_completion_tokens")},
    "finish_reasons": dict(collections.Counter(str(entry.get("finish_reason")) for entry in usage)),
    "document_coverage": features.get("document_coverage"),
    "compaction": features.get("compaction"),
    "context_compacted_observed": any(
        event.get("next_state_features", {}).get("context_compacted") is True for event in events
    ),
    "per_dispatch_usage": usage,
}
print(json.dumps(metrics, ensure_ascii=False, indent=2))
