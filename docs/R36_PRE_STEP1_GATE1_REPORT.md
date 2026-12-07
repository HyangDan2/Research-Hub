# WO-R36-PRE — STEP 1 Closure Review & Gate Revalidation Report

- **Work Order:** `WO-R36-PRE` — STEP 1 Closure Review (`Minimal Architecture Closure & Gate Revalidation`)
- **Gate Revalidation Verdict:** **PASS** (Server Profile / Local Profile Parity: **100%**)
- **Governance:** **STOP** — Awaiting PO Closure Verdict & Step 2 Approval (`Main Merge: HOLD`, `Production Deployment: HOLD`)
- **Closure Candidate SHA (`AGPilot0005` / AGCore):** `e8864ff404cfd8d9b4c211074a44be3b9fa56455` (`feat/r36-pre`)
- **Other Product Repos Modified:** **0** (`AGPilot0006`, `AGPilot0010`, `CDXPilot0007`, `AGPilot0011` untouched)
- **Raw Evidence:** `evidence/r36-pre-step1/gate1_results.json`

---

## 1. Closure Defects Found & Minimal Fixes Applied (`a0225c3` → `e8864ff`)

| # | Area | Defect Found in `a0225c3` | Minimal Closure Fix (`e8864ff`) |
|---|---|---|---|
| **1** | **Native Capability Contracts (§2)** | `UnifiedToolSpec` and `bridge_legacy()` dropped `allowed_services`, `requires_workspace_context`, and `context_inputs` (`workspace_id`, `conversation_id`). | Added `allowed_services`, `requires_workspace_context`, `context_inputs` to `UnifiedToolSpec` (`app/workflow/registry.py`), preserved in `_spec_from_registration()`, and enforced fail-closed in `OmniToolRuntime._policy_allows()`, `exposed_specs()`, and `execute()` BEFORE schema validation (`app/workflow/omni_tools.py`). LLM arguments can never override server-verified scope (`scope_mismatch`). |
| **2** | **Approval Policy Parity & Native Bridge (§3)** | (a) `side_effects_require_approval=False` weakened MCP `external` tools (`approval_required=False, side_effect="external"`). (b) Verified Omni Approval (`approved_calls`) was not bridged into native workspace handlers (`current_run_approvals`), causing double-rejection. | (a) `OmniToolRuntime.policy_for()` always requires approval for `side_effect == "destructive"` and for `source == "mcp"` with `side_effect in SIDE_EFFECT_STEPS`. (b) `OmniToolRuntime._call_registry()` temporarily binds `current_run_approvals` ONLY after `ApprovalAuthority.verify_user_approval()` succeeds (reset in `finally:`). |
| **3** | **Result Integrity (§3)** | Structured tool error dicts (`{"status": "error"|"approval_required", "error": {...}}`, `{"error": True}`, `{"ok": False}`) returned by handlers were recorded as `ExecutionLedger.succeed()` and `trace.status = "completed"`. Additionally, `execution_ledger or ExecutionLedger()` silently discarded empty `ExecutionLedger` instances (`__len__ == 0`). | Added `extract_tool_failure()` in `app/workflow/omni_tools.py`, raised `OmniToolError` + marked `execution_ledger.fail()` before `succeed()` / `written_artifacts`, added defense-in-depth check in `ToolDispatcher._execute_shared()` (`app/tools/dispatcher.py`), and fixed `execution_ledger if execution_ledger is not None else ExecutionLedger()`. |
| **4** | **Harness Initialization Integrity (§3)** | `AgentRunner.create_run()` swallowed exceptions from `get_omni_bridge` / `shared_services` and could run with `shared_runtime=None` while reporting `"harness": "autonomous"`. | Added `HarnessInitializationError` (`code="harness_initialization_failed"`). `app/api/agent.py` returns HTTP `503`, `AgentRunner.create_run()` raises fail-closed, and `AgentRunner._run_loop()` fails closed with 0 LLM calls if `shared_runtime` is missing or non-exclusive. |

---

## 2. Intelligence Preservation Evidence & Unconnected Items Report (§1)

### 2.1 Actively Preserved & Verified in Autonomous Harness
- **Knowledge & Evidence Intelligence (`app/knowledge/`):** `resolve_references`, `EvidenceTracker`, `SynthesisBudget`, bounded enrichment (`plan_enrichment`), `document_examples`, `conversation_state` reading continuity, `workspace_inventory` — actively executed on `POST /api/v1/agent/runs` (proven in `B-03b` live workspace grounded read).
- **Memory / RAG / Skill / Rules / Hooks / MCP (`app/library/`, `app/workflow/`):** Wired via `OmniRuntimeBridge.shared_services()` → `OmniToolRuntime`.
- **Autonomous Multi-step Execution & Recovery:** Proven `16/16` (`Frozen-12` + `Confirm-4`) on both Server and Local profiles via `POST /api/v1/agent/runs` (`0` false completions, `0` banned dispatches).

### 2.2 Unconnected Items (Explicitly NOT Marked PASS — Pending PO Decision)

| Unconnected Feature | Code Location | Reason Unconnected | Current Product Impact | Minimal Connection Scope |
|---|---|---|---|---|
| **Workflow Planner / DAG Engine** | `AGPilot0005/app/workflow/planner.py` (`Planner.aplan`), `app/workflow/dag.py` (`DAGExecutor`), `app/workflow/runtime.py` (`WorkflowRuntime`) | Independent endpoints (`/workflows/{plan,runs,resume,recovery}`, `/workflow-library/{id}/runs`) retired (`410 Gone`); FIX-01 prohibits wrapper runtimes/nested `WorkflowRuntime`. | Ad-hoc multi-step goals work autonomously via Harness (`16/16`), but declarative Workflow Library YAML definitions cannot be executed as guided plans. | If required by PO, inject a read-only workflow definition guidance block into `AgentRunner.create_run()` (similar to `/skill <name>`) with zero nested runtime. |
| **Durable Long-Document Analysis Engine** | `AGPilot0005/app/document_analysis/service.py` (`DocumentAnalysisService`), `app/document_analysis/planner.py` | Independent `/agent/analyses` endpoints retired (`410 Gone`) and `use_analysis` routing removed from `agent.py`. | Standard document search/section/chunk reads work via Harness + `EvidenceTracker`, but multi-hour / 1000-chunk durable map-reduce analysis jobs are unreachable. | Either keep out of R3.6-Pre or expose document-level aggregation strictly as AGTools capabilities in Step 2 (no second AGCore runtime). |

---

## 3. Native Capability Contract Preservation Matrix (§2)

| `ToolRegistration` Contract | Preserved in `UnifiedToolSpec` | Enforced in `OmniToolRuntime` | Verified By |
|---|---|---|---|
| `allowed_services` | **YES** (`Tuple[str, ...]`) | **YES** (`_policy_allows()`) | `test_neg_04` (4a) |
| `requires_workspace_context` | **YES** (`bool`) | **YES** (`exposed_specs()` + `execute()` → `workspace_context_required`) | `test_neg_04` (4b) |
| `context_inputs` (`workspace_id`, `conversation_id`) | **YES** (`Tuple[str, ...]`) | **YES** (`execute()` blocks LLM override with `scope_mismatch`, injects server-verified binding) | `test_neg_04` (4c, 4d) |
| `evidence` (`EvidenceContract`) | **YES** (via `builtin.` normalization in `graph.py`) | **YES** (`EvidenceTracker.record_tool_result()`) | `B-03b` Live Smoke (Server & Local) |

---

## 4. Gate Revalidation Matrix (`e8864ff404cfd8d9b4c211074a44be3b9fa56455`)

| Verification Item | Server Profile | Local Profile | Acceptance | Verdict |
|---|---|---|---|---|
| **Live Stack Smoke** | **7/7 PASS** | **7/7 PASS** | 7/7 PASS | **PASS** |
| **Intelligence Regression (`POST /api/v1/agent/runs`)** | **16/16 PASS** (`12/12` + `4/4`) | **16/16 PASS** (`12/12` + `4/4`) | 16/16 PASS | **PASS** |
| **Existing Pytest Regression** | **22/22 PASS** | *(same candidate)* | 22/22 PASS | **PASS** |
| **Mandatory Negative Tests (4 Areas)** | **8/8 PASS** (`test_r36_pre_step1_closure_negative.py`) | *(same candidate)* | 4/4 Areas PASS | **PASS** |
| **Legacy Entrypoints Blocked (`410 Gone`)** | **7/7 `410`** | **7/7 `410`** | 0 bypass | **PASS** |
| **Legacy Catalogue Exposure / Execution Bypass** | **0 / 0** | **0 / 0** | 0 / 0 | **PASS** |
| **False Completion / Banned Dispatch** | **0 / 0** | **0 / 0** | 0 / 0 | **PASS** |
| **Runtime / Prompt / Catalogue Verification** | `OmniToolRuntime`, `prompt_is_autonomous_harness=True`, `exclusive_definitions=True`, `legacy_names_count=0` (`16/16`) | Same (`16/16`) | Verified beyond string label | **PASS** |

### Server Profile Topology Confirmation (§4)
- **Observed Testbench Topology (matches Frozen B.1 Baseline):** On this Windows testbench host, AI Gateway (`127.0.0.1:2129`, `policy.json` route `portable` → `custom/byokchat`) is configured with `base_url: "http://127.0.0.1:8767/v1"` (DTA BYOK proxy holding the in-memory NVIDIA credential → `https://integrate.api.nvidia.com/v1`, `nvidia/nemotron-3.5-super-vl-120b-a12b`).
- **Distinction:** Server Profile (`AGCore 2151 → AI Gateway 2129 → DTA 8767 → NVIDIA` + `AGTools 2150`) exercises the full AI Gateway `/internal/portable/limits` and inference routing path; Local Profile (`AGCore 2152 → DTA 8767 → NVIDIA` + `AGTools 2150`, `route="provider-adapter"`) bypasses AI Gateway completely. In production server deployments, AI Gateway routes directly to cloud/vLLM providers without DTA.
