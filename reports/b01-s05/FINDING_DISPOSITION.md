# WO-B01-S05-ENG-CLOSE-01 · Finding Disposition

All findings identified during WP-01 Incoming Engineering Review and WP-03 Migration & Rollback Rehearsal against baseline `b01-s05-adaptive-rev01-qa1` (`AGPilot0005@dfd0c211`) have been fixed on `feat/b01-s05-adaptive` (`AGPilot0005@744f18aded569061a12fb8fb986eefe3799dad89`) and verified in candidate `b01-s05-adaptive-rev01-qa2`.

| ID | Severity | Component / File | Discovery Source | Root Cause | Fix Implemented | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **F-S05-04** | **P1** | AGCore `app/api/learning.py` | WP-03 live multi-tenant rehearsal | `ProjectCustomizations.access()` raises `WorkspaceFailure(WORKSPACE_NOT_FOUND)` when a cross-tenant caller queries `/api/v1/learning/experiences` or `/learning/proposals*`, but `_err()` only handled `(LearningError, ProjectError)`, producing an unhandled **HTTP 500** instead of canonical `404`. | Mapped `WorkspaceFailure` in `_err()` to its canonical `HTTPException(status_code=exc.status_code, detail=exc.error.model_dump(mode="json"))` and caught `(LearningError, WorkspaceFailure)` in `GET /learning/proposals`. | `test_learning_experiences_cross_tenant_returns_canonical_404_not_500` + WP-03 live rehearsal (`cross_tenant_blocked: [404, 404, 404]`). | **CLOSED (FIXED)** |
| **F-S05-01** | **P2** | AGCore `app/runtime/runner.py` | WP-01 code audit | `_run_delegated_child()` awaited `child.terminal.wait()` without bounding by `parent.deadline.remaining_seconds()`, and `resume_run()` did not reject resuming a child whose parent was already terminal or past deadline. | Bounded `child.terminal.wait()` with `asyncio.wait_for(..., timeout=parent.deadline.remaining_seconds())` (triggering immediate child cancellation in `finally:`) and added parent terminal/deadline guard in `resume_run()`. | `test_parent_deadline_cancels_waiting_child_and_blocks_child_resume` (PASS). | **CLOSED (FIXED)** |
| **F-S05-02** | **P2** | AGCore `app/runtime/runner.py` | WP-01 code audit | `AgentRunSession.project_child()` overwrote `parent.children[run_id]["status"]` unconditionally, allowing a late out-of-order status update to overwrite a terminal child status (`completed`/`partial`/`failed`/`cancelled`). | Added terminal-state immutability guard at entry of `project_child()`. | `test_project_child_does_not_overwrite_terminal_status` (PASS). | **CLOSED (FIXED)** |
| **F-S05-03** | **P2** | AGCore `app/runtime/delegation.py` | WP-01 code audit | `Budget.refund(allocation)` credited unused child budget back to the root pool without zeroing `allocation`, making refund non-idempotent and leaving residual counters on the child allocation object. | Zeroed `allocation.model_calls`, `allocation.tool_calls`, and `allocation.tokens` inside `Budget.refund()`. | `test_budget_refund_is_idempotent_and_zeroes_child_allocation` (PASS). | **CLOSED (FIXED)** |

## Summary
- Open P0: **0**
- Open P1: **0** (1 found, 1 fixed and verified)
- Open P2: **0** (3 found, 3 fixed and verified)
- Frontend new regressions: **0** (inherited 49-test S04 failset unchanged)
- Architecture Contract violations: **0**
