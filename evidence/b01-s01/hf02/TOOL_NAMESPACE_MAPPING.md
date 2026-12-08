# HF02 FIX-03 — Canonical Workspace Tool Namespace Mapping

- AGCore: `feat/b01-s01` `6b9469a` → `1042037` (FIX-03 commit)
- Method: Step A audit of the shared `UnifiedToolRegistry` exactly as the runtime builds it (`_SharedComponentHolder().registry`, offline: memory ledger, library off, canvas on; no AGTools catalogue fetch, no gateway or model calls). Script: `registry_audit.py`. The same script was run before and after the change, and the two dumps were diffed.
- Result: 25 tools both before and after. The only fields that changed are `namespace`, `name`, `qualified_name` and `wire_name`, and only on the 14 workspace tools. `source`, `capability`, handler, permission, side_effect, approval, evidence, input_schema, `requires_workspace_context` and `context_inputs` are unchanged on every tool. Wire-name collisions: 0. Duplicate qualified names: 0. Duplicate capabilities: 0.
- Namespace ownership after the change: `workspace`, `system`, `math`, `canvas` and `artifact` are all owned by `builtin`. No tool remains in the `builtin` namespace.
- AGTools: the catalogue uses namespace `agtools`. Its `document.search` exposes capability `workspace.rag.search`, which is a capability, not a namespace. Registry ownership rules make a namespace or qualified-name collision fail closed (`namespace_collision`).

## Mapping (Qualified / Target / Wire / Target Wire / Source / Capability / Handler / Permission·Approval / Evidence)

| Qualified (before) | Target qualified | Wire (before) | Target wire | Source | Capability | Handler | Permission/side_effect · approval | Evidence | Check |
|---|---|---|---|---|---|---|---|---|---|
| `builtin.workspace_create_directory` | `workspace.create_directory` | `builtin_workspace_create_directory` | `workspace_create_directory` | builtin | `workspace_create_directory` | `tools.workspace_create_directory` | write/write · - | - | unchanged |
| `builtin.workspace_create_document` | `workspace.create_document` | `builtin_workspace_create_document` | `workspace_create_document` | builtin | `workspace_create_document` | `tools.workspace_create_document` | write/write · - | - | unchanged |
| `builtin.workspace_create_file` | `workspace.create_file` | `builtin_workspace_create_file` | `workspace_create_file` | builtin | `workspace_create_file` | `tools.workspace_create_file` | write/write · - | - | unchanged |
| `builtin.workspace_delete_file` | `workspace.delete_file` | `builtin_workspace_delete_file` | `workspace_delete_file` | builtin | `workspace_delete_file` | `tools.workspace_delete_file` | write/destructive · required | - | unchanged |
| `builtin.workspace_find_files` | `workspace.find_files` | `builtin_workspace_find_files` | `workspace_find_files` | builtin | `workspace_find_files` | `tools.workspace_find_files` | read/read · - | - | unchanged |
| `builtin.workspace_get_file_info` | `workspace.get_file_info` | `builtin_workspace_get_file_info` | `workspace_get_file_info` | builtin | `workspace_get_file_info` | `tools.workspace_get_file_info` | read/read · - | - | unchanged |
| `builtin.workspace_list_files` | `workspace.list_files` | `builtin_workspace_list_files` | `workspace_list_files` | builtin | `workspace_list_files` | `tools.workspace_list_files` | read/read · - | - | unchanged |
| `builtin.workspace_move_file` | `workspace.move_file` | `builtin_workspace_move_file` | `workspace_move_file` | builtin | `workspace_move_file` | `tools.workspace_move_file` | write/write · - | - | unchanged |
| `builtin.workspace_patch_file` | `workspace.patch_file` | `builtin_workspace_patch_file` | `workspace_patch_file` | builtin | `workspace_patch_file` | `tools.workspace_patch_file` | write/write · - | - | unchanged |
| `builtin.workspace_read_file` | `workspace.read_file` | `builtin_workspace_read_file` | `workspace_read_file` | builtin | `workspace_read_file` | `tools.workspace_read_file` | read/read · - | Y | unchanged |
| `builtin.workspace_retrieve` | `workspace.retrieve` | `builtin_workspace_retrieve` | `workspace_retrieve` | builtin | `workspace_retrieve` | `tools.workspace_retrieve` | read/read · - | Y | unchanged |
| `builtin.workspace_search_text` | `workspace.search_text` | `builtin_workspace_search_text` | `workspace_search_text` | builtin | `workspace_search_text` | `tools.workspace_search_text` | read/read · - | Y | unchanged |
| `builtin.workspace_update_document` | `workspace.update_document` | `builtin_workspace_update_document` | `workspace_update_document` | builtin | `workspace_update_document` | `tools.workspace_update_document` | write/write · - | - | unchanged |
| `builtin.workspace_view_page` | `workspace.view_page` | `builtin_workspace_view_page` | `workspace_view_page` | builtin | `workspace_view_page` | `tools.workspace_view_page` | read/read · - | - | unchanged |
| `artifact.verify` | (unchanged; out of scope) | `artifact_verify` | `artifact_verify` | builtin | `artifact.verify` | `handler` | read/none · - | - | unchanged |
| `canvas.create_artifact` | (unchanged; out of scope) | `canvas_create_artifact` | `canvas_create_artifact` | builtin | `canvas.create_artifact` | `create_artifact` | write/write · - | - | unchanged |
| `canvas.export_artifact` | (unchanged; out of scope) | `canvas_export_artifact` | `canvas_export_artifact` | builtin | `canvas.export_artifact` | `export_artifact` | read/read · - | - | unchanged |
| `canvas.list_artifacts` | (unchanged; out of scope) | `canvas_list_artifacts` | `canvas_list_artifacts` | builtin | `canvas.list_artifacts` | `list_artifacts` | read/read · - | - | unchanged |
| `canvas.list_revisions` | (unchanged; out of scope) | `canvas_list_revisions` | `canvas_list_revisions` | builtin | `canvas.list_revisions` | `list_revisions` | read/read · - | - | unchanged |
| `canvas.propose_edit` | (unchanged; out of scope) | `canvas_propose_edit` | `canvas_propose_edit` | builtin | `canvas.propose_edit` | `propose_edit` | write/write · - | - | unchanged |
| `canvas.read_artifact` | (unchanged; out of scope) | `canvas_read_artifact` | `canvas_read_artifact` | builtin | `canvas.read_artifact` | `read_artifact` | read/read · - | - | unchanged |
| `canvas.restore_revision` | (unchanged; out of scope) | `canvas_restore_revision` | `canvas_restore_revision` | builtin | `canvas.restore_revision` | `restore_revision` | write/write · - | - | unchanged |
| `math.calculate` | (unchanged; out of scope) | `math_calculate` | `math_calculate` | builtin | `math.calculate` | `calculate` | read/none · - | - | unchanged |
| `system.echo` | (unchanged; out of scope) | `system_echo` | `system_echo` | builtin | `system.echo` | `echo` | read/none · - | - | unchanged |
| `system.get_datetime` | (unchanged; out of scope) | `system_get_datetime` | `system_get_datetime` | builtin | `system.get_datetime` | `get_datetime` | read/read · - | - | unchanged |

Other namespaces (`system`, `math`, `canvas`, `artifact`) already use their functional area as the namespace. They are recorded above and not renamed; any further namespace work stays in Backlog.

## Name consumers (Step B/C) — what changed and why it is mechanical

| Consumer | Before HF02 | HF02 change | Equivalence |
|---|---|---|---|
| `app/workspace/tools.py` `install_workspace_tools` | `name=workspace_<op>`, `namespace="builtin"` | `name=<op>`, `namespace="workspace"` (`WORKSPACE_TOOL_NAMESPACE`); a non-`workspace_` manifest entry raises | Same handler, capability and policy fields (registry diff) |
| `app/runtime/graph.py` evidence enrichment | guessed `builtin.<capability>` | resolves the capability through the existing `registry.by_capability`, restricted to an exposed builtin spec | Same tool is called. No alias and no new lookup structure |
| `app/runtime/graph.py` evidence recording | stripped the `builtin.` prefix | uses `spec.capability` for builtin specs (old prefix strip kept as the fallback) | Evidence key stays `workspace_<op>`. For other builtins capability == qualified name |
| `app/runtime/langgraph_r1.py` `_written_files` (artifact.file SSE) | `rsplit(".")[-1]` | `workspace.<op>` → `workspace_<op>`; otherwise `rsplit` as before | The `artifact.file` payload `tool_name` stays `workspace_<op>` |
| `app/workflow/omni_tools.py` `check_tool` / `app/runtime/runner.py` approval resume | rules matched `builtin.workspace_<op>`, whose last segment equals the capability | rules match `(qualified, capability)` for builtin specs whose capability ≠ qualified name (`_rule_names`) | A `workspace_<op>` deny, allow or approval rule still binds. Deny cannot be bypassed |
| `OmniToolRuntime._policy_allows` | qualified name, then the builtin capability fallback | unchanged | `policy.py` bare `workspace_*` allowlists still apply |
| Approval binding (`ApprovalBinding.capability`) | capability | unchanged | Approval tokens bind to the capability and args hash, so they are unaffected |
| `approval_grants` / `approved_calls` / `pending_approval.tool_name` | keyed by the called (qualified) name | unchanged code; the key is now `workspace.<op>` | Consistent within a run (contract tests updated) |
| Wire codec (`ToolNameCodec`) | `.`→`_` | unchanged | `workspace.<op>` ↔ `workspace_<op>` round trip is lossless (contract test) |
| SSE `tool.started` / `tool.completed` | `tool_name` = qualified | unchanged code | Shows `workspace.<op>` (was `builtin.workspace_<op>`) |
| Frontend `TOOL_LABELS` (AGPilot0011, frozen) | keyed by `workspace_<op>`; SSE names never matched it | no change | Display is unchanged in kind: the raw name shows either way. No frontend contract change |
| Conversation history / audit logs | — | not rewritten | The archive stores user/assistant text only. Local Desktop user data has 0 references to `builtin.workspace_*`. A stale name in a live run's messages is encoded as `builtin_workspace_<op>`, decodes to no tool and fails closed with `tool_not_exposed`. An `awaiting_approval` run does not survive a process restart, so no paused approval carries the old key across the deploy |

## Pre-existing name mismatches found during the audit (not fixed — Backlog, PO decision)

These consumers compare tool-message or tool-call names with bare `workspace_<op>` strings. They were already mismatched with `builtin.workspace_<op>` before HF02 and are equally mismatched with `workspace.<op>` after it, so HF02 does not change their behaviour. Fixing them would activate paths that are dormant today, which is a behaviour change outside FIX-03's scope.

| ID | Location | Effect today |
|---|---|---|
| HF02-B1 | `app/runtime/truthfulness.py:27,54,65` (`WORKSPACE_WRITES` vs `message.name`) | A verified workspace save is not recognised. An answer that claims a save can get the "unverified save" notice and `partial` status (reproduced offline). |
| HF02-B2 | `app/runtime/recovery.py:97-100` (bare names vs called name) | `index_not_ready` / `stale_reference` recovery for workspace reads never triggers |
| HF02-B3 | `app/runtime/grounded_synthesis.py:92,144` (`call.function.name` / `message.name` == `workspace_retrieve`) | Grounded-synthesis packets are not built from workspace retrieval |
| HF02-B4 | `app/runtime/conversation_state.py:206` (`message.name` == `workspace_read_file`) | Continuation state does not record documents read by `workspace_read_file` |

A future fix should compare by capability (the registry spec), the same way as the HF02 changes above. That requires PO approval because the behaviour changes.
