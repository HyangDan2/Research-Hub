"""WO-B01-INT02: permission / approval / rule outcomes for workspace tools, old vs new name.
Offline (no gateway, no model). Run from an AGCore checkout:
  PYTHONPATH=. HOME=$(mktemp -d) AGCORE_R3_LEDGER_BACKEND=memory AGCORE_LIBRARY_ENABLED=false \
  AGCORE_CANVAS_TOOLS_ENABLED=true AGCORE_WORKSPACE_ENABLED=true python rule_policy_compat.py
Old = pre-HF02 ``builtin.workspace_<op>`` (single rule candidate); new = ``workspace.<op>`` with
``_rule_names`` (qualified + capability). Tool policy follows OmniToolRuntime._policy_allows
(qualified name, then the builtin capability). Set COMPAT_POLICY_FILE to check a stored tool_policy.json."""
import json

from app.tools import policy as P
from app.workflow.authorization import RuleEnforcer
from app.workflow.omni import _SharedComponentHolder
from app.workflow.omni_tools import _rule_names

reg = _SharedComponentHolder().registry
import os

pol = json.load(open(os.environ["COMPAT_POLICY_FILE"])) if os.environ.get("COMPAT_POLICY_FILE") else P.DEFAULT_POLICY
store_cls = [getattr(P, n) for n in dir(P) if isinstance(getattr(P, n), type) and hasattr(getattr(P, n), "is_tool_allowed")][0]
store = store_cls.__new__(store_cls)
store.load = lambda: pol
services = sorted(set(pol.get("service_bindings", {})) | {"hd2ai-beta", "hdai-desktop", "public", "solver", "beta-qa"}) + [None]
for prof in pol.get("profiles", {}):  # exercise every profile
    pol.setdefault("service_bindings", {})[f"svc-{prof}"] = prof
    services.append(f"svc-{prof}")


def allows(qualified, capability, svc):
    ok, _ = store.is_tool_allowed(qualified, svc)
    if not ok and capability != qualified:
        ok, _ = store.is_tool_allowed(capability, svc)
    return ok


ws = [s for s in reg.list_specs() if s.capability.startswith("workspace_")]
policy_diffs = [
    (s.qualified_name, svc) for s in ws for svc in services
    if allows(f"builtin.{s.capability}", s.capability, svc) != allows(s.qualified_name, s.capability, svc)
]
rules = [{"tools.deny": ["workspace_delete_file"]}, {"tools.deny": ["workspace_*"]}, {"tools.deny": ["*delete_file"]},
         {"tools.allow": ["workspace_*"]}, {"tools.allow": ["workspace_read_file"]},
         {"tools.approval_required": ["workspace_create_file"]}, {"tools.approval_required": ["workspace_*"]}]


def outcome(enforcer, names):
    try:
        enforcer.check_tool(*names)
        ok = True
    except Exception:  # noqa: BLE001
        ok = False
    return ok, enforcer.needs_approval(*names)


rule_diffs = [
    (s.qualified_name, r) for s in ws for r in rules
    if outcome(RuleEnforcer(r), (f"builtin.{s.capability}",)) != outcome(RuleEnforcer(r), _rule_names(s.qualified_name, s))
]
print(json.dumps({"workspace_tools": len(ws), "profiles": sorted(pol["profiles"]), "services": len(services),
                  "policy_checks": len(ws) * len(services), "policy_diffs": policy_diffs,
                  "rule_checks": len(ws) * len(rules), "rule_diffs": rule_diffs}, default=str))
