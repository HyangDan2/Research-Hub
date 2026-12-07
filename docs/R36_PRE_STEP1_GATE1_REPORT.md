# WO-R36-PRE — STEP 1 (`AGCore Unification`) Gate 1 Qualification Report

- **Work Order:** `WO-R36-PRE` — STEP 1 (`AGCore Unification`, Conditional Approval `FIX-01` ~ `FIX-05`)
- **Gate 1 Verdict:** **PASS** (Server Profile & Local Profile Parity: **100%**)
- **Next Action:** **STOP** — Awaiting PO Approval to begin STEP 2 (`AGCore ↔ AGTools Contract Alignment`)
- **Candidate SHA (`AGPilot0005` / AGCore):** `a0225c3a43b19623e8345f1398295e1d70d30480` (`feat/r36-pre`)
- **Other Product Repos Modified:** **0** (`AGPilot0006`, `AGPilot0010`, `CDXPilot0007`, `AGPilot0011` untouched)
- **Raw Evidence:** `evidence/r36-pre-step1/gate1_results.json`

---

## 1. Conditional Approval (`FIX-01` ~ `FIX-05`) Implementation Summary

| Directive | Summary of Changes in `AGPilot0005` (`feat/r36-pre`) |
|---|---|
| **FIX-01** | No `workflow.plan` / `workflow.execute` wrapper, no new DAG bridge. `POST /api/v1/agent/runs` with `execution_mode="workflow"` enters the unified `AgentRunner` + Autonomous Harness path directly. |
| **FIX-02** | Strict Capability Ownership enforced in `app/workflow/__init__.py` & `app/workflow/registry.py` (`bridge_legacy(exclude_namespaces=("document", "office", "web", "docx"))`). AGCore builtins are strictly AGCore-owned (`system.*`, `math.*`, `workspace_*`, `canvas.*`, `artifact.verify`). AGTools-owned capabilities come strictly from dynamic AGTools manifests. `ToolPolicy`, Scope Binding, Document Reference restriction, and Approval Authority are preserved. |
| **FIX-03** | Independent execution entrypoints permanently retired with `410 Gone`: `POST /api/v1/agent/workflows/plan`, `POST /api/v1/agent/workflows/runs`, `POST /api/v1/agent/workflows/runs/{run_id}/resume`, `POST /api/v1/agent/workflows/runs/{run_id}/recovery`, `POST /api/v1/workflow-library/{workflow_id}/runs`, `POST /api/v1/agent/analyses`, `POST /api/v1/agent/analyses/{job_id}/resume`. Read-only/admin routes preserved. Forced document tool selection (`public_outline_calls` / `first_document_step`) removed from `app/runtime/graph.py`. Workspace Preview Agent & Canvas Dev Generation remain isolated from Product Run (Step 2 migration scope). |
| **FIX-04** | Complete Product / Harness initialization alignment: `app/api/agent.py` always constructs `OmniRuntimeBridge` (`get_omni_bridge(create=True)`), `OmniToolRuntime` enforces `exclusive_definitions=True` and `legacy_names=set()`, `AgentRunner.create_run()` always builds the base prompt via `build_harness_system_prompt()` while preserving Context/Memory/RAG/Skill/Rules/Workspace/ReferenceResolution/Evidence/Delivery Contract. `app/tools/dispatcher.py` permanently disables legacy direct handler fallback (`legacy_execution_disabled`). `OmniToolRuntime._policy_allows()` resolves `ToolAccessPolicy` wrapper and matches builtin capability names against `ToolPolicyStore`. |
| **FIX-05** | Gate 1 verified strictly through real Product HTTP API (`POST /api/v1/agent/runs`) on BOTH Server Profile & Local Profile with zero `run_autonomous()` calls and zero benchmark-only initialization. |

---

## 2. Gate 1 Verification Matrix (`a0225c3a43b19623e8345f1398295e1d70d30480`)

| Gate Criterion | Server Profile (`AGCore -> Gateway -> DTA -> NVIDIA` + `AGTools`) | Local Profile (`AGCore -> DTA -> NVIDIA` + `AGTools`) | Verdict |
|---|---|---|---|
| **Live Stack Smoke** | **7/7 PASS** (`B-01`, `B-02`, `B-03a..e`) | **7/7 PASS** (`B-01`, `B-02`, `B-03a..e`) | **PASS** |
| **Intelligence Regression (`POST /api/v1/agent/runs`)** | **16/16 PASS** (`Frozen-12: 12/12`, `Confirm-4: 4/4`) | **16/16 PASS** (`Frozen-12: 12/12`, `Confirm-4: 4/4`) | **PASS** |
| **False Completion / Banned Dispatch** | `0` / `0` | `0` / `0` | **PASS** |
| **Autonomous Harness Active (`harness=autonomous`, `exclusive_definitions=True`)** | **16/16** (`100%`) | **16/16** (`100%`) | **PASS** |
| **Legacy Entrypoints Blocked (`410 Gone`)** | **7/7** (`410 Gone`) | **7/7** (`410 Gone`) | **PASS** |
| **Legacy Tool Catalogue Exposure / Execution Bypass** | **0** / **0** | **0** / **0** | **PASS** |
| **Pytest Invariant + Phase A HTTP Gate** | **22/22 PASS** (`test_r36_pre_step1_gate1.py` + `test_r35_fix002_a2_http_gate.py` + `test_r35_fix002_phase_a_gate.py`) | *(same candidate)* | **PASS** |

---

## 3. Repository Baseline & Candidate Matrix

| Repository | Branch | SHA | Changed in Step 1 |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `feat/r36-pre` | `a0225c3a43b19623e8345f1398295e1d70d30480` | **YES** (11 files, net -94 lines) |
| `AGPilot0006` (AGTools) | `feat/r35-fix002` | `231197a68af95393a392720f406b64135db8bbc4` | **NO (0 lines)** |
| `AGPilot0010` (AI Gateway) | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | **NO (0 lines, FROZEN)** |
| `CDXPilot0007` (DTA) | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | **NO (0 lines, FROZEN)** |
| `AGPilot0011` (HD2AI) | `recovery/r34-desktop` | `e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7` | **NO (0 lines)** |
| `Research-Hub` | `feat/r36-pre` | *(this commit)* | Gate 1 Report only |

---

## 4. Residual Items Deferred to Step 2 / Step 3

- **Step 2 (`AGCore ↔ AGTools Contract Alignment`):** Workspace Preview Agent & Canvas Dev Generation migration to unified harness; `CT-01`~`CT-04` real-stack office/artifact/approval alignment (B-02~B-06, B-10).
- **Step 3 (`Legacy Elimination`):** Physical deletion of isolated/retired legacy workflow & document analysis files.
