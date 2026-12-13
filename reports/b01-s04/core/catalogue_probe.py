import inspect
import json

from app.runtime.context import ContextManager
from app.workflow.omni_tools import OmniToolRuntime
from app.workflow.registry import UnifiedToolRegistry, UnifiedToolSpec

registry = UnifiedToolRegistry()
input_schema = {"type": "object", "properties": {"needle": {"type": "string"}}, "required": ["needle"]}
for index in range(14):
    name = f"lookup_{index:02d}"
    registry.register(UnifiedToolSpec(name=name, namespace="inventory", capability=f"inventory.{name}",
                                     source="agtools", side_effect="read", description="Search inventory entries.",
                                     input_schema=input_schema))
registry.register(UnifiedToolSpec(name="status", namespace="system", capability="system.status"))
kwargs = {"progressive_discovery": True} if "progressive_discovery" in inspect.signature(OmniToolRuntime).parameters else {}
runtime = OmniToolRuntime(registry=registry, **kwargs)
definitions = runtime.definitions()
serialized = json.dumps(definitions, ensure_ascii=False)
print(json.dumps({"definition_count": len(definitions), "definition_bytes": len(serialized.encode()),
                  "schema_token_estimate": ContextManager().estimate_tokens(serialized)}))
