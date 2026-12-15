# D-02 · WO-B01-S05-UAT-HF01 Design & Acceptance Contract

- Work Order: `WO-B01-S05-UAT-HF01 — REV.03 FINAL`
- Architecture Compliance: Sole Agent Entry, Sole `AgentRunner`, Sole LangGraph Runtime, `UnifiedToolRegistry`, `OmniToolRuntime`, `EvidenceTracker`, Sole Delivery Gate, Canonical Error Contract, Sole Frontend `HostAdapter`, One Engine / Multiple Hosts — **0 violations**.

---

## 1. Architecture Diff Summary

| Module | File | Responsibility |
| --- | --- | --- |
| Persistent Queue (WP-C/D) | `AGPilot0005/app/runtime/queue.py` | Additive single SQLite WAL table `session_message_queue` in existing `workspace.db`. Cap 5 pending/session; unique `(tenant, owner, service, session_id, client_request_id)` idempotency; `recover_on_restart()` pauses leftover `QUEUED` and marks unknown `SENDING` without auto-execution. |
| Queue & Clarification API | `AGPilot0005/app/api/agent.py`, `app/api/conversations.py` | `POST/GET/DELETE /api/v1/agent/sessions/{id}/queue`, `POST .../queue/resume`, `POST /api/v1/agent/runs/{id}/clarify`; workspace rebind cancels pending queue items fail-closed. |
| Canonical Termination (WP-E) | `AGPilot0005/app/runtime/runner.py`, `app/schemas/agent.py` | Additive `canonical_outcome` (`COMPLETED`/`PARTIAL`/`CANCELLED`/`INTERRUPTED`/`FAILED`) & `termination_reason` distinguishing user cancel from timeout/budget/429/expiry interruption. |
| Strict Projection (WP-F) | `AGPilot0005/app/runtime/projection.py` | Recursive allowlist/denylist stripping of forbidden internal keys (`verification_config`, `memory_config`, `system_prompt`, `proxy_secret`, `loopback_token`, `api_key`, etc.) on `AgentRunSession.emit()` without censoring prose or valid tool results. |
| Output Format Verifier (WP-G) | `AGPilot0005/app/runtime/output_format.py` | Activated ONLY on explicit `AgentRunRequest.output_format` (`json`, `markdown_table`, `csv`, `required_artifacts`). Max 1 no-tool (`tools=[]`) LLM correction turn within existing budget/deadline; persistent failure downgrades to `PARTIAL` (`output_format_mismatch`), never mutating LLM text. |
| Clarification Contract (WP-H) | `AGPilot0005/app/runtime/runner.py`, `AGPilot0011/.../AgentRunPanel.tsx` | Explicit `awaiting_clarification` pause with `clarification_id` bounded by run deadline; accepts only explicit `reply_to_clarification_id` replies; never consumes queued composer messages; never acts as Approval Token. |
| Rollback Guard (§4.2/§16.3) | `AGPilot0005/app/workflow/rollback_guard.py` | Fail-closed on missing ledger file, missing `workflow_step_ledger` table, missing columns, permission error, or corrupted SQLite DB; `execute_guarded_s04_rollback()` enforces guard before restoring S04 snapshot and atomically writes S04-strict `uncertain` fence rows. |

---

## 2. Migration & Rollback Contract (§16)

- **Additive-only**: `CREATE TABLE IF NOT EXISTS session_message_queue` adds one table without altering any S04 table or column; repeated boots are idempotent.
- **Restart Safety**: On backend/runtime restart, `SessionMessageQueue.recover_on_restart()` transitions `QUEUED -> PAUSED` and `SENDING (no run_id) -> ADMISSION_UNKNOWN`; zero unattended execution.
- **Rollback**: Execute `execute_guarded_s04_rollback(s05_state_dir, s04_snapshot_dir, rollback_target_dir, carry_forward_unknown=True)` (or CLI `python -m app.workflow.rollback_guard`). Unresolved S05 `UNKNOWN` effects are atomically merged as S04-strict `uncertain` fence rows into the restored S04 Native HF01 `workflow_ledger.db`, causing S04 Native HF01 (`1c851cd1`) to system-block re-execution (`duplicate_side_effect_blocked`, 0 side effects). S05 queue rows remain only in S05 backup and never auto-execute under S04.

---

## 3. Acceptance Matrix Mapping (INT-01 ~ INT-24)

| IDs | Domain | Acceptance Criterion | Verification Path |
| --- | --- | --- | --- |
| INT-01..03, 21 | Native & DTA | Tauri v2 Native Host + DTA Settings + Vision Route + Server Host | S04 Native `b5862d15`/`ed8dfdc8`/`33561cd8` preserved; Win x64 static provenance + macOS 58/58 + Server 6/6 |
| INT-04..06, 16..18, 22 | S04/S05 Preservation | Workspace ACL, Attachment, Concurrent Sessions, Picker, Learning, Child Hierarchy | AGCore 47/47 pytest + Frontend Desktop/Server Vite builds |
| INT-07..09, 11, 19 | Queue & Termination | Cap 5, Idempotency, Multi-tab, Cancel/Rebind, Restart Pause, Canonical Outcome | `tests/test_b01_s05_uat_hf01.py` |
| INT-10, 15 | Clarification | Explicit `reply_to_clarification_id`, expiry, scope, no queue misconsumption | `test_explicit_clarification_binding_expiry_and_scope` |
| INT-12, 13, 14 | Safety & Output | Deadline+Child, Strict Projection Allowlist, Output Format + 1-turn cap | `test_projection_allowlist_*`, `test_output_format_*`, `test_b01_s05_hardening.py` |
| INT-20, 23, 24 | Migration & Guard | Additive Migration, S04 Native HF01 (`1c851cd1`) UNKNOWN fence, Corrupt/Missing Ledger Fail-closed | Live S04 Native `1c851cd1` rehearsal + `test_rollback_guard_fails_closed_*` |
