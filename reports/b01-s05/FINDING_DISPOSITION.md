# WO-B01-S05-ENG-CLOSE-01 · Finding Disposition (QA3 Updated)

Tracks all Engineering Closure findings (`F-S05-01..04`) and Muse Independent QA REV.01 findings (`F-QA-01..05`). All 9 findings are fixed on `feat/b01-s05-adaptive` (`AGPilot0005@6cd420cbc3d50519c888183eda0429d8f75e3fb0`, `AGPilot0017@179e63191edda8285c7593b6de60e10bbd8f3e8c`) and assembled into **`b01-s05-adaptive-rev01-qa3`**.

## 1. Engineering Closure Findings (Closed in QA2)

| ID | Sev | Component | Summary | Status |
| --- | --- | --- | --- | --- |
| **F-S05-04** | **P1** | AGCore `app/api/learning.py` | Map `WorkspaceFailure` to canonical 404/403 instead of HTTP 500 | **CLOSED (QA2)** |
| **F-S05-01** | **P2** | AGCore `app/runtime/runner.py` | Bound child wait by `parent.deadline.remaining_seconds()` and guard `resume_run()` | **CLOSED (QA2)** |
| **F-S05-02** | **P2** | AGCore `app/runtime/runner.py` | Prevent late `project_child()` from overwriting terminal child status | **CLOSED (QA2)** |
| **F-S05-03** | **P2** | AGCore `app/runtime/delegation.py` | Zero child allocation in `Budget.refund()` for idempotency | **CLOSED (QA2)** |

## 2. Muse Independent QA REV.01 Findings (Closed in QA3)

| ID | Sev | Component | Root Cause (Muse Audit) | Fix Implemented (QA3) | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- |
| **F-QA-01** | **P2** | AGCore `app/workflow/rollback_guard.py` | Restoring pre-migration S04 snapshot left S05 `UNKNOWN` effects only in backup; S04 runtime did not system-block re-execution. | Added fail-closed `app/workflow/rollback_guard.py` (`prepare_s04_rollback` + CLI): blocks rollback by default (exit 2) when unresolved S05 effects exist, and with `--carry-forward-unknown` atomically writes both the S05 audit row and an exact S04-strict `uncertain` fence row into the restored S04 `workflow_ledger.db`. | `test_rollback_guard_blocks_by_default_and_enforces_s04_unknown_fence` (PASS) + **direct execution against real packaged S04 HF02 binary (`b34bca01`)**: `duplicate_side_effect_blocked`, `called=[]` (0 re-executions). | **FIXED (QA3 — Pending Muse Re-verify)** |
| **F-QA-02** | **P2** | Research-Hub `run_provider_eval.py` | `preparation: []`, null CPU/memory metrics → `evaluate.py` always returned Reference Cost `N/A`; upload 429 bypassed `RateLimitHalt`; ledger snapshot existence-only check; `accuracy` null. | Implemented real harness CPU (`time.process_time`) & incremental peak memory (`tracemalloc` MiB-s) metering, cold (100%) vs warm (÷3 shared workspace) preparation metering, HTTP 429 halt on every endpoint (including file upload), strict ledger JSON schema/quota validation, deterministic task grading (`accuracy` & `success`), and `--self-test` loopback verification. | `/usr/bin/python3 run_provider_eval.py --self-test` + `evaluate.py` produced finite non-null `reference_cost_per_success` across all 8 cohort/condition groups (`missing_pairs=0`), `upload_429_halt=True`, `bad_ledger_exit=2`, **0 external calls**. | **FIXED (QA3 — Pending Muse Re-verify)** |
| **F-QA-03** | **P3** | AGCore `app/api/learning.py` | Cross-tenant `GET /learning/proposals` returned `200 []` while `GET /learning/experiences` returned canonical `404`. | Added `service.project.access(workspace_id, scope)` guard via `_err()` to `GET /learning/proposals`. | `test_learning_experiences_cross_tenant_returns_canonical_404_not_500` asserts both endpoints return canonical `404 workspace_not_found`. | **FIXED (QA3 — Pending Muse Re-verify)** |
| **F-QA-04** | **P3** | Research-Hub & Release `component-pins.json` | SSoT `component-pins.json` (1,788 B) and release asset (2,566 B) were not byte-identical. | Assembled QA3 directly from SSoT `component-pins.json` (1,947 B, SHA-256 `92677a68...`) for both Research-Hub and release/package assets. | Exact byte & SHA-256 equality verified (`92677a68b09846dc2aab489553b29748af26d535c9416a997dbbad4391c05ac5`). | **FIXED (QA3 — Pending Muse Re-verify)** |
| **F-QA-05** | **P3** | Research-Hub `run_provider_eval.py` | Undeclared `httpx` dependency broke standalone dry-run in clean Python VM. | Replaced `httpx` with Python stdlib `urllib.request` (zero third-party dependencies). | Verified `--dry-run`, `--self-test`, and fail-closed checks on bare system `/usr/bin/python3` (no venv, no `httpx`). | **FIXED (QA3 — Pending Muse Re-verify)** |

## Summary
- Open P0 / P1: **0 / 0**
- Open P2 (Engineering): **0** (all 5 P2s fixed; `F-QA-01` & `F-QA-02` ready for Muse targeted re-verification)
- Open P3 (Engineering): **0** (all 3 P3s fixed)
- AGCore Targeted Pytest: **35/35 PASS** (JUnit SHA-256 `4723bf2a0b198cb81d6ae011f364b0a3ac06f1fe777f297f4cb98c2cad7adc40`)
