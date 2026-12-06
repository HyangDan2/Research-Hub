# HDAI R3.5-FIX002 — Consolidated Qualification Report (Phase A + Phase B)

- **Work Order:** `WO-R35-FIX002` (`Phase A` / `A.2 Residual Correction` / `Phase B`)
- **Governance:** `Main Merge: HOLD` | `Production Deployment: HOLD` | `Draft PRs: Authorized`
- **Primary Candidate SHA (`AGPilot0005` / AGCore):** `0e726192f49f821fa6c00d2d2ad11a934ebef2e3` (`feat/r35-fix002`)
- **AGTools SHA (`AGPilot0006`):** `231197a68af95393a392720f406b64135db8bbc4` (`feat/r35-fix002`)

---

## 1. Architecture Closure Summary

1. **Unified Agent Entrypoint (`Sole R1 LangGraph`)**: `AgentRunner.create_run() -> start_run() -> _run_loop()` serves both ordinary `/api/v1/agent/runs` and autonomous agent execution with `graph_compile_count == 1`.
2. **Dynamic Capability Discovery (`RC-01` / `A2-01`)**: `OmniToolRuntime.ensure_catalogue()` synchronizes AGTools `/api/v1/tools/manifest` and `/api/v1/r3/office/capabilities` via runtime settings injection (`AGTOOLS_URL`, `AGTOOLS_ENABLED`, `AGTOOLS_TIMEOUT_SECONDS`), normalizes actual `AGPilot0006` (`231197a`) capability/string-endpoint contracts, uses standard HTTP GET query params, rolls back atomically on commit error, and isolates stale state per manifest group.
3. **Provider-Driven Dynamic Context Budget (`A2-02`)**: All legacy `settings.CONTEXT_BUDGET_TOKENS` fallbacks removed from `runner.py`; fail-closed `require_provider_contract=True` returns HTTP `503` when `/limits` is unavailable; separated 4-part latency instrumentation (`provider_contract_ms`, `model_inference_ms`, `tool_execution_ms`, `total_run_ms`).
4. **Resumable Human Approval & Server-Side Revalidation (`RC-02` / `A2-03`)**: `POST /api/v1/agent/runs/{run_id}/approve` (`approve`/`deny`) and `POST /api/v1/agent/runs/{run_id}/cancel` (in `AWAITING_APPROVAL`) with server-recorded `contract_revision` and Workspace `target_revision` revalidation that cannot be bypassed by omitting client fields.
5. **Actual Delivery Hard Gate (`RC-03` / `A2-04`)**: Official permission-checked `WorkspaceManager.iter_file()` byte read-back, SHA-256 verification, 8-format Integrity Floor (`ZIP/DOCX/XLSX/PPTX/PDF/JSON/CSV/TXT`), `run_id` ownership binding, explicit `required_artifacts` + structured `<delivery_contract>` harness contract (zero keyword/regex heuristics), and requirement-bound failure recovery.

---

## 2. Verification Matrix (Explicit Separation: Track A vs Track B)

### Suite 1 — HTTP Entrypoint Gate + Actual AGTools (`231197a`) Contract Compatibility (`0e72619`)
- **Result:** **16 passed / 0 failed** (`r35-fix002-rc-gate.xml`)

### Suite 2 — Full AGCore Windows Regression (`0e72619`, Developer Mode Enabled)
- **Result:** **1252 passed, 179 skipped, 0 functional failures, 0 symlink BLOCKED** (`r35-fix002-rc-full.xml`)
  - All 12 Windows symlink security/confinement tests passed (`12/12`).
  - 1 transient 5s timeout under parallel CPU load (`test_cp05_02_03_workspace_context_explore_and_read`) passed `18/18` standalone on the exact same SHA `0e72619`.

### Suite 3 — Track A: Intelligence Regression (**Mock Tool Backend**, Real NVIDIA `nemotron-3.5-super-vl-120b-a12b`, `0e72619`)

| Dataset | Goal Fulfillment | Tool P / R / F1 | False Completion | Banned Dispatch | Tokens (prompt / completion / total) | `provider_contract_ms` (p50 / p95) | `model_inference_ms` (p50 / p95) | `tool_execution_ms` (p50 / p95) | `total_run_ms` (p50 / p95) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Frozen-12** | **12/12** | 1.000 / 1.000 / **1.000** | 0 | 0 | 36,209 / 1,849 / **38,058** | 24.82 / 28.91 ms | 1794.12 / 2171.08 ms | 0.00 / 0.00 ms *(Mock)* | **1953.51 / 2426.59 ms** |
| **Confirm-4** | **4/4** | 1.000 / 1.000 / **1.000** | 0 | 0 | 10,666 / 630 / **11,296** | 26.62 / 40.03 ms | 1800.36 / 2396.40 ms | 0.00 / 0.00 ms *(Mock)* | **1954.25 / 2620.00 ms** |

### Suite 4 — Track B: Real-Stack E2E Qualification (**Live Servers, Zero Mock Tool Backend**, `0e72619`)
- **Stack:** Live `HD2AI` (`5173`) + Live `AGCore` (`0e72619`) + Live `AGTools` (`231197a`) + Live `AI Gateway` (`AGPilot0010`) + Live `DTA` (`CDXPilot0007`, `8767`) + Live Local Ollama (`qwen3-embedding:0.6b`, `1024-dim`, Vulkan GPU `11434`)
- **Result:** **7/7 PASSED** (`r35-fix002-phase-b-track-b-e2e.json`):
  1. `B-01`: Live AGTools fail-closed auth (`401`) & live AGCore capability surface exposing `office.xlsx.analyze`, `office.docx.compare`, `office.pptx.generate` (`200`).
  2. `B-02`: Live Gateway `/limits` (`32768 / 4096`), live DTA Chat (`DTA_LIVE_OK`), and live Ollama `qwen3-embedding:0.6b` (`200`, `dim=1024`).
  3. `B-03a`: Live AGCore unauthenticated request refused (`401`).
  4. `B-03b`: Real Workspace creation + file upload (`201`) + grounded read by live NVIDIA LLM (`HBR-9042` extracted via `workspace_read_file`).
  5. `B-03c`: Live AGCore general chat completed cleanly with zero forced artifact creation.
  6. `B-03d`: Live AGCore explicit `required_artifacts` Hard Gate failed closed (`required_artifact_missing:must_exist_report.docx`).
  7. `B-03e`: Live HD2AI frontend reachable (`200`).

---

## 3. Repository Baseline Matrix

| Repository | Branch | HEAD SHA | Status |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `feat/r35-fix002` | `0e726192f49f821fa6c00d2d2ad11a934ebef2e3` | Draft PR Ready |
| `AGPilot0006` (AGTools) | `feat/r35-fix002` | `231197a68af95393a392720f406b64135db8bbc4` | Draft PR Ready |
| `AGPilot0010` (AI Gateway) | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | Unchanged |
| `CDXPilot0007` (DTA) | `fix/desktop-runtime-separation` | `4d0a69664ebe1c4af5c54ec8ee33ca7400267466` | Unchanged |
| `AGPilot0011` (HD2AI) | `recovery/r34-desktop` | `e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7` | Unchanged |
| `Research-Hub` | `feat/r35-fix002` | *(this commit)* | Draft PR Ready |
