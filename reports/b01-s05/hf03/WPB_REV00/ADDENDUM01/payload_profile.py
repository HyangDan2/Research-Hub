"""Offline A/B capture at the real AIGatewayClient HTTP serialization boundary."""
import asyncio
import csv
import hashlib
import json
import os
import statistics
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx

from app.core import runtime_config
from app.gateway.client import AIGatewayClient
from app.runtime.graph import model_node
from app.runtime.state import AgentState
from app.runtime.tool_evidence import document_receipt
from app.schemas.gateway import FunctionCall, GatewayMessage, ToolCall
from app.workspace.tools import TOOL_MANIFEST


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def absolute_bytes(body):
    """Byte spans on one JSON encoding, attributed to nonoverlapping fields."""
    buckets = dict.fromkeys(("system_prompt", "tool_schema", "workspace_context", "conversation_history",
                             "raw_tool_result", "compacted_summary", "user_goal", "envelope"), 0)
    user_indices = [i for i, item in enumerate(body["messages"]) if item["role"] == "user"]
    for i, item in enumerate(body["messages"]):
        role = item["role"]
        content = item.get("content") or ""
        if content.startswith("[Workspace inventory]"):
            category = "workspace_context"
        elif role == "tool":
            value = json.loads(content) if content.startswith("{") else {}
            category = "compacted_summary" if "original_evidence" in value else "raw_tool_result"
        elif role == "system":
            category = "system_prompt"
        elif role == "user" and i == user_indices[-1]:
            goal, sep, checkpoint = content.partition("\n\n[")
            buckets["user_goal"] += len(encode({**item, "content": goal}))
            buckets["compacted_summary"] += len(encode(sep + checkpoint)) - 2
            continue
        else:
            category = "conversation_history"
        buckets[category] += len(encode(item))
    buckets["tool_schema"] = len(encode(body["tools"])) if "tools" in body else 0
    buckets["envelope"] = len(encode(body)) - sum(buckets.values())
    return buckets


async def measure(source, mode, repetitions, raw):
    active = runtime_config.compute_recommended_budget(262144, 16384)
    contract = runtime_config.GatewayContractSnapshot(context_tokens=262144, max_output_tokens=16384)
    gateway = AIGatewayClient(base_url="https://offline.invalid", route="offline-profile", require_real=True)
    gateway.token = None
    specs = [item for item in TOOL_MANIFEST["tools"] if item.get("purpose") == "inspect"]
    definitions = [{"function": {"name": "workspace." + item["name"].removeprefix("workspace_"),
                                  "description": item["description"], "parameters": item["input_schema"]}}
                   for item in specs]
    recorded = []

    def capture(request):
        body = json.loads(request.content)
        assert request.content == encode(body)
        recorded.append((body, len(request.content)))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Injected fixture reply"}, "finish_reason": "stop"}]})

    async def route(*args):
        return active, True

    transport = httpx.MockTransport(capture)
    digest = hashlib.sha256(source.encode()).hexdigest()
    goal = "Summarize the complete synthetic source with the exact facts and units."
    messages = [
        GatewayMessage(role="system", content="Preserve source references and verified facts."),
        GatewayMessage(role="system", content="[Workspace inventory] Document doc, revision 7"),
        GatewayMessage(role="user", content="Earlier request"),
        GatewayMessage(role="assistant", content="Earlier answer"),
        GatewayMessage(role="user", content=goal),
    ]
    state = AgentState(run_id=f"fixture-{mode}", request_message=goal, messages=messages, custom_client=gateway,
                       shared_runtime=SimpleNamespace(definitions=lambda: definitions))
    rows = []
    cumulative = 0
    previous_body = None
    with patch.object(gateway, "_get_transport", return_value=transport), \
         patch.object(runtime_config, "get_effective_route_budget", route), \
         patch.object(runtime_config, "gateway_contract_for", return_value=contract):
        for index in range(repetitions):
            left, right = len(source) * index // repetitions, len(source) * (index + 1) // repetitions
            call_id = f"page-{index}"
            value = {"file_id": "doc", "revision": 7, "content_hash": digest, "text": source[left:right],
                     "range": {"unit": "chars", "start": left, "end": right}, "total": {"chars": len(source)},
                     "next_cursor": f"cursor-{right}", "next_offset_chars": right, "coverage_scope": "all"}
            payload = json.dumps(value, ensure_ascii=False)
            state.document_coverage.record("workspace.read_file", payload)
            state.messages.extend([
                GatewayMessage(role="assistant", tool_calls=[ToolCall(id=call_id, function=FunctionCall(
                    name="workspace.read_file", arguments=json.dumps({"file_id": "doc", "offset_chars": left})))]),
                GatewayMessage(role="tool", tool_call_id=call_id, name="workspace.read_file", content=payload),
            ])
            if mode == "receipts":
                state.durable_evidence.append({
                    "reference": f"receipt-{index}", "revision": 1, "size_bytes": len(payload.encode()),
                    "tool": "workspace.read_file", "tool_call_id": call_id,
                    "sha256": hashlib.sha256(payload.encode()).hexdigest(),
                    "document": document_receipt("workspace.read_file", payload),
                })
            start = time.perf_counter()
            await model_node(state)
            elapsed = (time.perf_counter() - start) * 1000
            body, size = recorded[-1]
            wire = encode(body)
            prefix = next((pos for pos, (a, b) in enumerate(zip(previous_body or b"", wire)) if a != b),
                          min(len(previous_body or b""), len(wire)))
            previous_body = wire
            assert sum(absolute_bytes(body).values()) == size
            assert goal in next(message["content"] for message in reversed(body["messages"]) if message["role"] == "user")
            input_tokens = (size + 2) // 3
            cumulative += input_tokens
            rows.append({"mode": mode, "turn": index + 1, **{f"{k}_bytes": v for k, v in absolute_bytes(body).items()},
                         "total_input_bytes": size, "input_token_estimate": input_tokens,
                         "cumulative_input_token_estimate": cumulative, "provider_prompt_tokens": None,
                         "wire_prefix_match_bytes": prefix,
                         "projection_and_compaction_ms": state.context_report["compaction"][-1]["elapsed_ms"],
                         "model_node_ms": round(elapsed, 3)})
            raw.append({"mode": mode, "turn": index + 1, "status": "offline_mock", "payload": body,
                        "compaction": state.context_report["compaction"][-1]})
    return rows


async def main(out, source_path):
    source = source_path.read_text()
    raw = []
    rows = []
    for mode in ("raw_history", "receipts"):
        rows.extend(await measure(source, mode, 11, raw))
    with (out / "TOKEN_BREAKDOWN.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    # Keep exact captures compressed. Contains only generated corpus content and mock replies.
    import gzip
    with gzip.GzipFile(filename=out / "raw" / "serialized_payloads.json.gz", mode="wb", mtime=0) as handle:
        handle.write(encode(raw))
    for mode in ("raw_history", "receipts"):
        group = [row for row in rows if row["mode"] == mode]
        print(mode, group[-1]["cumulative_input_token_estimate"],
              round(statistics.median(row["projection_and_compaction_ms"] for row in group), 3))


if __name__ == "__main__":
    # Fixture state must be isolated even though the transport performs no network I/O.
    if not os.environ.get("AGCORE_STATE_DIR"):
        raise SystemExit("Set AGCORE_STATE_DIR to a temporary directory.")
    asyncio.run(main(Path(sys.argv[1]), Path(sys.argv[2])))
