# D-01 — UAT HF02 Baseline & Root Cause Analysis (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Previous Candidates**: `b01-s05-native-uat-hf02-qa2` (PO UAT REJECT)
- **Target Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Working Branch**: `fix/b01-s05-agentic-uat-hf02`

## 1. Confirmed Root Causes (Phase 0 Trace)

| Area | Symptom (PO UAT) | Verified Root Cause | Fix Applied |
|---|---|---|---|
| **FIX-01 (Tauri v2 ACL)** | `Command <name> not allowed by ACL` on Native folder/file pickers | `src-tauri/build.rs` only called `tauri_build::build()` without `AppManifest::new().commands(...)` and `capabilities/default.json` only listed `"core:default"`. In Tauri v2 (`2.13.1`), remote loopback origins (`http://127.0.0.1:*`, `http://localhost:*`) require explicit per-command `allow-*` permissions. | Registered all 10 `HDAI_COMMANDS` in `build.rs` `AppManifest`, granted exact 10 `allow-hdai-*` permissions in `capabilities/default.json` (`windows: ["main"]`, loopback only), added `UCT07` drift guard, compiled on `windows-latest` (Run `49527088149`). |
| **FIX-02 (Workspace Parity)** | Common capability mismatch between Workspace & Non-workspace | Audited actual Provider-bound `OmniToolRuntime.definitions()` JSON (see §2 below): common tools (`math.calculate`, `system.*`, `document.*` session attachments) are identical; Workspace-only tools (`workspace.*`, `project.*`) are gated by `requires_workspace_context=True`. | Verified parity in `test_close02_workspace_capability_parity_and_constraint_diagnostics`; `project.*` tools now hide `workspace_id` via `context_inputs=("workspace_id",)`. |
| **FIX-03 (Constraint Diagnostics)** | Generic `"실행 제약 조건에 의해 중단되었습니다."` | `langgraph_r1.py:981` hardcoded generic text ignoring `last_fallback_reason`; `graph.py` refunded 100% of token reservation when `raw.usage is None`. | Mapped `last_fallback_reason` via `_constraint_termination_message()` to accurate Korean diagnostics; `graph.py` now charges conservative token estimate when usage is omitted. |
| **FIX-04 (Hello -> Yay Skill)** | Simple `Hello! -> Yay!` skill creation failed & hit termination | `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` exposed `workspace_id` in LLM schema without `context_inputs=("workspace_id",)`, forcing LLM to guess `workspace_id` -> validation/scope failure -> loop termination. | Added `context_inputs=("workspace_id",)` + `approval_required=True` to all 3 managed authoring specs so server-verified `workspace_id` is bound automatically and LLM cannot widen scope. |
| **FIX-05 (Enterprise Approval)** | Writes executed without explicit per-action approval; Approval Card buried in scrollback | `app/workflow/omni.py:447` and `app/runtime/runner.py:2107` set `side_effects_require_approval=False`; `workspace.*` write tools had `approval_required=is_destructive`; `AgentRunResponse` omitted `pending_approval` for refresh restore. | Set `side_effects_require_approval=True` globally, marked all write/destructive tools `approval_required=True`, added redacted structured preview payload + `AgentRunResponse.pending_approval`, pinned `AgentApprovalCard` above Composer with refresh/reconnect restore. |
| **FIX-06 (Premature Termination & Validator Recovery)** | Single bad tool-arg JSON or 2nd fallback terminated run; Adaptive budget too tight | `validator.py:357-389` terminated immediately on bad JSON args; `ag_policy.py::signature()` omitted tool arguments & execution condition so corrected args triggered `RETRY_LOOP_PREVENTED`; `max_fallback_depth=1`; `runner.py:1123` clamped product Adaptive runs to `min(8, max_steps)` calls / `32,000` tokens. | Added bounded `ActionType.RECOVER_TOOL_ARGS`, argument- & condition-aware `PolicyProposal.signature()`, `max_fallback_depth=3`, and separated product Adaptive budget (`max(max_steps, 16)` calls, `max(128_000, context_budget * 8)` tokens) from eval overrides. |

## 2. Provider-Bound Tool Catalogue Diff (Non-workspace vs Workspace)

Evaluated on identical `OmniToolRuntime.definitions()` (`service_id="hd2ai-beta"`, `caller_permission="write"`, same `UnifiedToolRegistry`):

| Tool | Non-workspace | Workspace | Difference Reason | Verdict |
|---|---|---|---|---|
| `math.calculate`, `system.delegate`, `system.echo`, `system.evidence_restore`, `system.get_datetime`, `system.task_plan_update` | YES | YES | Common runtime capabilities | PARITY PASS |
| `document.*` (Session Attachment readers via AGTools) | YES (when attached) | YES (when attached) | Session-scoped attachment contract | PARITY PASS |
| `workspace.*` (14 tools) | NO | YES (`workspace_id` bound via `context_inputs`) | `requires_workspace_context=True` | EXPECTED SCOPE |
| `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` | NO | YES (`workspace_id` bound via `context_inputs`) | `requires_workspace_context=True` | EXPECTED SCOPE |
