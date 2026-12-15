# D-02 — UAT HF02 Design & Acceptance Contract (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Candidate**: `b01-s05-native-uat-hf02-qa3`

## 1. Tauri v2 IPC ACL & Drift Prevention Contract (FIX-01)

- `src-tauri/build.rs` registers exact 10 `HDAI_COMMANDS` via `tauri_build::try_build(Attributes::new().app_manifest(AppManifest::new().commands(HDAI_COMMANDS)))`.
- `src-tauri/capabilities/default.json` grants `"core:default"` + exact 10 hyphenated `allow-hdai-*` permissions strictly to `"windows": ["main"]` and loopback `"remote": { "urls": ["http://127.0.0.1:*", "http://localhost:*"] }`.
- `tests/test_upstream_compatibility.py::test_uct07_tauri_acl_commands_and_handler_in_sync` enforces 3-way equality across `build.rs`, `main.rs::generate_handler![]`, and `capabilities/default.json`.
- CLOSE-01 security preserved: 256-bit CSPRNG single-use TTL handles, session/workspace binding, symlink/file-swap guard, 1 MiB chunked binary IPC, zero Base64 attachment fallback, async UNC bounded probe.

## 2. Full Registry Tool Effect Audit Table (FIX-05 §8.3)

| Tool Name | Source | Effect Class | Write Scope | Approval Required | Classification Evidence |
|---|---|---|---|---|---|
| `math.calculate` | builtin | `none` | none | NO | Pure computation |
| `system.echo`, `system.get_datetime` | builtin | `none`/`read` | none | NO | Read-only utility |
| `system.evidence_restore`, `system.task_plan_update`, `system.delegate` | builtin | `none` | internal run state | NO | Internal execution state / read-only child delegation |
| `workspace.find_files`, `workspace.get_file_info`, `workspace.list_files`, `workspace.read_file`, `workspace.retrieve`, `workspace.search_text`, `workspace.view_page` | builtin | `read` | workspace read | NO | Read-only workspace inspection |
| `workspace.create_directory`, `workspace.create_file`, `workspace.patch_file`, `workspace.move_file`, `workspace.create_document`, `workspace.update_document` | builtin | `write` | workspace write | **YES** | User file/document mutation (`approval_required=True` + `side_effects_require_approval=True`) |
| `workspace.delete_file` | builtin | `destructive` | workspace write | **YES** | Irreversible user file deletion |
| `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` | builtin | `write` | workspace `.agcore` managed | **YES** | Managed authoring (`draft=True, active=False`, `context_inputs=("workspace_id",)`), separate activation approval |
| `agtools.*` (`document.*`, office/web) | agtools | per manifest (`read`/`write`/`external`) | per manifest | `True` if `side_effect in (write, external, destructive)` | `registry.py:572` + `omni_tools.py:650` |
| `mcp.*` | mcp | declared or fail-closed `external` | external | **YES** for all write/external/unverified annotations | `omni_tools.py:642-658` (`require_declared_mcp_effects=True`) |

## 3. Approval Payload, Composer UX & Lifecycle (FIX-05)

- **Additive-only DTO (`runner.py::_build_approval_preview_payload`)**: `approval_id`, `run_id`, `session_id`, `tool_name`, `capability`, `operation`, `target_path`, `workspace_id`, `args_hash`, `approval_binding_digest`, `contract_revision`, `expected_content_hash`, `target_file_id`, `target_revision`, `preview_summary`, `preview_diff` (redacted, never raw JSON), `expires_at`.
- **Refresh / Reconnect**: `GET /api/v1/agent/runs/{run_id}` returns `pending_approval` whenever `status == "awaiting_approval"`; Frontend `App.tsx` restores `AgentApprovalCard` pinned directly above the Composer bound to `activeSession.id`.
- **Intentional Policy Change Test Impact (§9)**:
  - `tests/test_b01_s04_control.py::test_paused_batch_only_executes_approved_remaining_calls`: `fixture.prepare` has `side_effect="write"`; under `side_effects_require_approval=True` it now pauses for approval before executing, and the 3rd write (`label="after"`) requires its own separate approval (confirming G12 Multiple Write Approval). Updated test harness to approve each write explicitly without any product bypass flag.

## 4. Validator Recovery & Adaptive Product Budget (FIX-06)

- Recoverable tool argument errors (`invalid_tool_arguments_json`, `invalid_tool_arguments_type`, `tool_arguments_must_be_object`) mint `ActionType.RECOVER_TOOL_ARGS` (bounded by `max_fallback_depth=3`) instead of immediate `TERMINATE`.
- `PolicyProposal.signature()` includes canonical SHA-256 of tool arguments and `CALL_MODEL` compaction/tool state so corrected retries are allowed while identical repeated failures still fail closed (`RETRY_LOOP_PREVENTED`).
- Product Adaptive `Budget` uses `model_calls = max(max_steps, 16)` and `tokens = max(128_000, context_budget * 8)` (eval overrides via `AGCORE_ADAPTIVE_MAX_MODEL_CALLS` / `AGCORE_ADAPTIVE_MAX_TOKENS`).
