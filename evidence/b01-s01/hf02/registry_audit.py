"""HF02 FIX-03 Step A: enumerate the shared UnifiedToolRegistry exactly as the runtime builds it.
Offline: no AGTools catalogue fetch, no gateway, no model calls. Usage: python registry_audit.py <agcore> <out.json>"""
import json, os, sys, tempfile
sys.path.insert(0, sys.argv[1])
tmp = tempfile.mkdtemp()
os.environ.update({"AGCORE_R3_LEDGER_BACKEND": "memory", "AGCORE_LIBRARY_ENABLED": "false",
                   "AGCORE_CANVAS_TOOLS_ENABLED": os.environ.get("AUDIT_CANVAS", "true"),
                   "HOME": tmp})
from app.workflow.omni import _SharedComponentHolder
from app.gateway.wire import to_wire_name
reg = _SharedComponentHolder().registry
rows = []
for spec in reg.list_specs():
    h = reg._handlers.get(spec.qualified_name)
    rows.append({
        "qualified_name": spec.qualified_name, "namespace": spec.namespace, "name": spec.name,
        "wire_name": to_wire_name(spec.qualified_name), "source": spec.source, "capability": spec.capability,
        "handler": getattr(h, "__qualname__", None) and f"{getattr(h, '__module__', '')}.{getattr(h, '__name__', '')}",
        "permission": spec.permission, "side_effect": spec.side_effect, "approval_required": spec.approval_required,
        "requires_workspace_context": spec.requires_workspace_context, "context_inputs": list(spec.context_inputs),
        "evidence": spec.evidence, "input_schema": spec.input_schema, "description": spec.description,
    })
json.dump({"namespaces": reg.namespaces(), "tools": rows}, open(sys.argv[2], "w"), ensure_ascii=False, indent=1, sort_keys=True)
wires = [r["wire_name"] for r in rows]
print(len(rows), "tools;", "namespaces:", reg.namespaces())
print("wire collisions:", sorted({w for w in wires if wires.count(w) > 1}))
for r in rows: print(f'{r["qualified_name"]:45} {r["wire_name"]:42} {r["source"]:8} cap={r["capability"]:32} {r["permission"]}/{r["side_effect"]} appr={r["approval_required"]} ev={"Y" if r["evidence"] else "-"} h={r["handler"]}')
