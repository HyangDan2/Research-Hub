"""Fixed S04 offline comparison, run as a test inside the selected AGCore Git archive."""
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.main import app
from app.runtime.context import ContextManager
from app.schemas.gateway import FunctionCall, ModelReply, ModelUsage, ToolCall
from app.workflow.authorization import RuleEnforcer
from app.workflow.hooks import HookRegistry
from app.workflow.ledger import ExecutionLedger
from app.workflow.omni import OmniRuntimeBridge
from app.workflow.omni_tools import OmniToolError
from app.workflow.registry import UnifiedToolRegistry, UnifiedToolSpec
from test_r35_fix002_a2_http_gate import _ScriptedGatewayClient, _auth_headers, _install_gateway, _install_trusted_proxy, _wait_for_status


def response(*calls, text=""):
    return ModelReply(content=text, tool_calls=list(calls), finish_reason="tool_calls" if calls else "stop",
                      model_label="fixture", usage=ModelUsage(prompt_tokens=20, completion_tokens=5, total_tokens=25))


@pytest.mark.asyncio
async def test_fixed_eval(monkeypatch):
    _install_trusted_proxy(monkeypatch)
    headers = _auth_headers()
    context = ContextManager()
    report = {"mode": "scripted model replies with fixed synthetic usage", "provider_requests": 0, "cases": []}
    cases = [
        ("direct", "Say hello", [], "hello", 0),
        ("read", "Read known fixture", ["one"], "42", 1),
        ("retry", "Recover one fixture read", ["one", "two"], "42", 2),
    ]
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver") as client:
        for name, task, ids, answer, expected_attempts in cases:
            registry = UnifiedToolRegistry()
            seen = []
            async def read(key):
                seen.append(key)
                if name == "retry" and len(seen) == 1:
                    raise OmniToolError("tool_timeout", "scripted transient error", retryable=True)
                return {"value": 42}
            registry.register(UnifiedToolSpec(
                name="read", namespace="fixture", capability="fixture.read", permission="read", side_effect="read",
                input_schema={"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]},
            ), handler=read)
            service = SimpleNamespace(tool_policy=None, office_availability=lambda: {}, runtime=SimpleNamespace(
                registry=registry, mcp=None, skills=None, approvals=None, office=None, hooks=HookRegistry(),
                rules=RuleEnforcer({}), execution_ledger=ExecutionLedger(),
            ))
            bridge = OmniRuntimeBridge(service)
            monkeypatch.setattr("app.workflow.omni.get_omni_bridge", lambda create=False: bridge)
            gateway = _ScriptedGatewayClient([
                *(response(ToolCall(id=call_id, function=FunctionCall(name="fixture.read", arguments='{"key":"fact"}')))
                  for call_id in ids),
                response(text=answer),
            ])
            delivered_prompts = []
            execute = gateway.execute
            async def capture(**kwargs):
                schema = json.dumps([tool.model_dump(mode="json") for tool in (kwargs.get("tools") or [])], ensure_ascii=False)
                messages = context.estimate_messages_tokens(kwargs["messages"])
                delivered_prompts.append((messages, context.estimate_tokens(schema)))
                return await execute(**kwargs)
            gateway.execute = capture
            _install_gateway(monkeypatch, gateway)

            start = time.perf_counter()
            admitted = await client.post("/api/v1/agent/runs", headers=headers, json={"message": task})
            assert admitted.status_code == 202
            final = await _wait_for_status(client, admitted.json()["run_id"], headers, {"completed", "failed", "partial"})
            report["cases"].append({
                "case": name, "success": final["status"] == "completed" and final["answer"] == answer
                       and len(seen) == expected_attempts,
                "status": final["status"], "error_code": (final.get("error") or {}).get("code"),
                "model_dispatches": len(delivered_prompts),
                "tool_proposals": len(ids), "tool_handler_dispatches": len(seen),
                "unnecessary_tool_dispatches": max(0, len(seen) - expected_attempts),
                "recovery_success": (final["status"] == "completed" and len(seen) == 2) if name == "retry" else None,
                "fixture_input_tokens": 20 * len(delivered_prompts),
                "fixture_output_tokens": 5 * len(delivered_prompts),
                "estimated_message_tokens": sum(item[0] for item in delivered_prompts),
                "estimated_schema_tokens": sum(item[1] for item in delivered_prompts),
                "observed_harness_ms": round((time.perf_counter() - start) * 1000, 1),
            })
    Path(os.environ["S04_EVAL_OUT"]).write_text(json.dumps(report, indent=2) + "\n")
    assert len(report["cases"]) == len(cases)
