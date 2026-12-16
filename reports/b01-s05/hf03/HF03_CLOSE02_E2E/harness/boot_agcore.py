"""E2E-only AGCore launcher (harness, not product code).

* E2E_APPROVAL_TTL: approval TTL for E23 (WO 6.3 "테스트용 TTL 60초"); the product default stays 300 s.
* E2E_PROBE_TOOL=1: registers `e2e.approval_probe`, a read-declared tool (no pre-execution gate) that answers approval_required on its first
  call and then runs (E25 stand-in for an AGTools/MCP tool that asks for approval mid-execution). It is added
  to the in-process default policy only; no policy file or product default is changed.
Then runs uvicorn app.main:app exactly as the Desktop supervisor does.
"""
import os, sys, json, time
from pathlib import Path

ttl = os.environ.get("E2E_APPROVAL_TTL")
if ttl:
    from app.workflow import safety
    _orig = safety.ApprovalAuthority.__init__

    def _init(self, secret, *, default_ttl_seconds=300):
        _orig(self, secret, default_ttl_seconds=int(ttl))
    safety.ApprovalAuthority.__init__ = _init

if os.environ.get("E2E_PROBE_TOOL") == "1":
    from app.tools import policy
    from app.workflow import registry as reg_mod
    log = Path(os.environ["E2E_PROBE_LOG"])
    state = {"approved_calls": 0}

    def probe(name: str = "x"):
        calls = [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
        first = not any(c["name"] == name for c in calls)
        with open(log, "a") as f:
            f.write(json.dumps({"ts": time.time(), "name": name, "result": "approval_required" if first else "executed"}) + "\n")
        if first:
            return {"status": "approval_required", "error": {"code": "approval_required", "message": "needs approval"}}
        return {"ok": True, "executed": name}

    _orig_reg = reg_mod.register_native_builtins

    def register(registry):
        out = _orig_reg(registry)
        registry.register(reg_mod.UnifiedToolSpec(
            name="approval_probe", namespace="e2e", version="1.0.0", description="E2E probe: asks for approval once.",
            input_schema={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
            output_schema={"type": "object"}, capability="e2e.approval_probe", permission="read",
            side_effect="read", approval_required=False, source="builtin"), handler=probe, supersede=True)
        return out
    reg_mod.register_native_builtins = register
    policy.BUILTIN_TOOLS.append("e2e.approval_probe")
    policy.DEFAULT_POLICY["profiles"]["admin-full"]["tools"].append("e2e.approval_probe")

import uvicorn
uvicorn.run("app.main:app", host="127.0.0.1", port=int(sys.argv[1]), log_level="info")
