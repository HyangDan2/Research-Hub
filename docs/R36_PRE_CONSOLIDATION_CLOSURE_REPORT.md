# WO-R36-PRE — Architecture Consolidation & Legacy Elimination Closure Report (STEP 2-A ~ STEP 3)

- **Work Order:** `WO-R36-PRE` — Architecture Consolidation & Legacy Elimination
- **Governance:** **STOP** (`WP-08 Qualification: HOLD`, `Main Merge: HOLD`, `Production Deployment: HOLD`)
- **Raw Evidence:** `evidence/r36-pre-step2-3/sole_e2e_trace.json`

---

## 1. Stage-by-Stage Candidate SHAs (All Pushed to `feat/r36-pre`)

| Stage | Repository | Branch | Candidate SHA | Summary |
|---|---|---|---|---|
| **Baseline** | `AGPilot0005` / `AGPilot0006` | `feat/r36-pre` | `579bd44` / `3102ef4` | Partial integration checkpoint |
| **STEP 2-A** | `AGPilot0005` | `feat/r36-pre` | `b42109066cb78d67da66bc072ea2d82ff3fe7ae0` | Single initialization (`OmniRuntimeBridge` zero `WorkflowService`/`WorkflowRuntime` dep), removed `_create_workflow_run` / `_workflow_run_response` / `durable_job` (`+462/-679`) |
| **STEP 2-B** | `AGPilot0006` | `feat/r36-pre` | `0a291ba515c4400de32b07ee1c3adef3b4e9fffa` | Sole Manifest from `r3_capabilities._CATALOG`; physically deleted `DEFAULT_TOOLS` & `PROVIDED` (`+252/-383`) |
| **STEP 2-B** | `AGPilot0005` | `feat/r36-pre` | `563b841d3f849e8d251b4e03a8a709780d58d8c9` | Sole `UnifiedToolRegistry` direct native registration (`bridge_legacy=False`) & single `/api/v1/tools/manifest` discovery |
| **STEP 2-C** | `AGPilot0005` | `feat/r36-pre` | `7999860b362fae5b17c96d10c297df5bf20737b9` | Declarative `x-workspace-ref` / `x-workspace-artifact`, stateless HTTP transport, `OmniToolRuntime` artifact persistence + overwrite `ApprovalPause`, `artifact.verify` decoupled from `CURRENT_WORKFLOW_CONTEXT` |
| **STEP 2-D** | `AGPilot0005` / `AGPilot0011` | `feat/r36-pre` | `73216666fd7e8acc4168ae5320dded919efcddcb` / `4c8f20bf19e5e332813ddb92551df3a3748ed686` | Workspace Preview Agent & Canvas Edit migrated to `AgentRunner`; `POST /api/v1/demo/run` & `_stream_chat_mode` deleted; Canvas 5 tests migrated to `OmniToolRuntime` (`110/110 PASS`); HD2AI `workflowProfile.ts` aligned to `/agent/runs` |
| **STEP 3** | `AGPilot0005` | `feat/r36-pre` | `800f723ec5355d88b4b3f5a5c1fcbeeb6bc9b03b` | Physically deleted `check_legacy_tool`, `_legacy_run_approved`, unused `_agent()` adapter hook |
| **FROZEN** | `AGPilot0010` / `CDXPilot0007` | `recovery/r34-desktop` / `refactor/dta-model-runtime` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` / `bbc97e86134946da68399d767daba7b3609fd879` | `0 lines` modified |

### Net LOC Diff (Baseline → Final)
- **`AGPilot0005` (`579bd44..800f723`):** `17 files changed, +749 insertions / -890 deletions` (**net `-141` LOC**)
- **`AGPilot0006` (`3102ef4..0a291ba`):** `4 files changed, +162 insertions / -293 deletions` (**net `-131` LOC**)
- **`AGPilot0011` (`e5f8c92..4c8f20b`):** `1 file changed, +8 insertions / -8 deletions`

---

## 2. Physically Deleted Symbols & Preserved Intelligence

### Physically Deleted
- **AGTools (`AGPilot0006`):** `tool_manifest.py::DEFAULT_TOOLS`, `tool_manifest.py::_office_manifest_tools`, `tool_manifest.py::_all_declared_tools`, `r3_office.py::PROVIDED`.
- **AGCore (`AGPilot0005`):** `agent.py::_create_workflow_run`, `agent.py::_workflow_run_response`, `agent.py::durable_job`, `agent.py` `wfrun_*`/`ana_*` lifecycle branches, `omni.py::workflow_capability`/`detect_workflow_intent`/`workflow_request`/`start_from_agent_request`/`WORKFLOW_INTENT_PATTERN`, `omni.py` `WorkflowService`/`WorkflowRuntime` imports, `omni_tools.py::check_legacy_tool`, `omni_tools.py::_legacy_run_approved`, `dynamic_discovery.py::_resolve_workspace_context` (fabricated `ExecutionScope`), `dynamic_discovery.py::_persist_generated_binary` (`overwrite=True`), hardcoded `file_ref`/`base_ref`/`target_ref` table, `demo.py::run_demo` (`POST /run`) & `_stream_chat_mode`, `workspace/api.py::_agent` (`WorkspaceAgentAdapter` bypass), `canvas/editing.py` direct `gateway_client.execute()` call, `api/verification.py` `CURRENT_WORKFLOW_CONTEXT` dependency.

### Preserved Intelligence & Domain Capabilities (Untouched)
- `app/workflow/planner.py` (Planner/DAG algorithms — Backlog)
- `app/workflow/skills.py`, `rules.py`, `hooks.py`, `safety.py`, `ledger.py`, `authorization.py`, `mcp.py`
- `app/workspace/*` CRUD/RAG/Indexing, `app/canvas/*` CRUD/Revision/Diff/Export, `app/verification/*`

---

## 3. Final Entry-to-Outside Call Graph (Verified)

```text
ALL Agentic Surfaces (Chat, Workspace Agent Turn, Canvas AI Edit, HD2AI UI)
  -> POST /api/v1/agent/runs (app/api/agent.py:create_agent_run)                 [Sole Entry]
  -> AgentRunner.create_run -> start_run -> langgraph_r1 (app/runtime/runner.py) [Sole Runtime]
  -> build_harness_system_prompt() (app/runtime/autonomous_harness.py)           [Sole Autonomous Harness]
  -> OmniRuntimeBridge (app/workflow/omni.py:_SharedComponentHolder)             [Single Init — 0 WorkflowService dep]
  -> OmniToolRuntime.execute() (app/workflow/omni_tools.py)                      [Sole Execution Authority]
       (Scope -> Schema -> Rules -> Approval -> Hooks -> Ledger -> Declarative Artifact Persistence)
  -> UnifiedToolRegistry (app/workflow/registry.py, bridge_legacy=False)         [Sole Registry]
       |-- Native Workspace/Artifact Tools (direct registration)
       |-- AGTools Canonical Manifest (GET /api/v1/tools/manifest -> _CATALOG)   [Sole Manifest]
       |     -> Stateless HTTP Transport (app/tools/dynamic_discovery.py)        [Single AGTools Invoker]
       |-- MCP Tools (app/workflow/mcp.py)
  -> verify_actual_delivery() (app/runtime/delivery_gate.py)                     [Sole Delivery Gate]
```

---

## 4. Sole Architecture Gate & Regression Matrix

| Gate Check | Acceptance | Observed | Verdict |
|---|---|---|---|
| **Independent Agentic Entry (`demo/run`, `workspace/agent/turn`, `canvas/edit` direct LLM)** | `0` | `0` | **PASS** |
| **WorkflowService / WorkflowRuntime Dependency in Harness Init** | `0` | `0` | **PASS** |
| **Duplicate Manifest Source (`DEFAULT_TOOLS`, `PROVIDED`)** | `0` | `0` (`_CATALOG` sole source) | **PASS** |
| **AGTools Manifest Discovery Endpoints** | `1` | `1` (`/api/v1/tools/manifest`) | **PASS** |
| **Transport Internal Workspace Write / `overwrite=True` / Fabricated Scope** | `0` | `0` | **PASS** |
| **Hard-coded Capability Parameter Routing** | `0` | `0` (`x-workspace-ref` / `x-workspace-artifact`) | **PASS** |
| **Deleted-Symbol References in `app/`** | `0` | `0` | **PASS** |
| **`AGPilot0005` Core + Step 1 + Step 2 Pytest** | `40/40 PASS` | **`40/40 PASS`** | **PASS** |
| **`AGPilot0005` Canvas Regression Pytest** | `110/110 PASS` | **`110/110 PASS`** | **PASS** |
| **`AGPilot0006` Office + Capabilities + Manifest Pytest** | `31/31 PASS` | **`31/31 PASS`** | **PASS** |
| **Live Cross-Service HTTP Sole-E2E Trace (`AGCore ↔ AGTools`)** | PASS | **`SOLE_E2E_TRACE_PASS`** (`10` tools, XLSX `50.0`, DOCX diff, PPTX `28388 B`, overwrite `ApprovalPause=true`, Delivery Gate `completed`) | **PASS** |

### Not Yet Executed (Distinct from Automated/Cross-Service Checks Above)
- **Live NVIDIA LLM Full Qualification (`pi` AI Gateway `hd2ai-beta` + `nano` Ollama `11435`):** Live Stack Smoke `7/7`, Intelligence Regression `16/16`, and `B-01`~`B-10` Server/Local Parity Functional E2E traces have **not** yet been run against the consolidated `800f723` / `0a291ba` candidate.
- **`GAP-05` (`B-07` Preview/PDF/Vision):** Maintained as separate parallel infrastructure task (`soffice`, `pdftoppm`, Vision model).

---

**GOVERNANCE STOP:** Step 2-A through Step 3 consolidation and all automated/cross-service verification gates are complete and pushed. Awaiting PO authorization to proceed with live NVIDIA LLM Full Qualification (`pi` AI Gateway `hd2ai-beta` + `nano` Ollama `11435`). `WP-08 Qualification`, `Main Merge`, and `Production Deployment` remain **HOLD**.
