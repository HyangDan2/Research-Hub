# WO-R36-PRE-FINAL — Total Architecture Consolidation Closure Report

- **Date:** 2026-12-07
- **Branch:** `feat/r36-pre`
- **Governance Status:**
  - **Architecture Gate (16/16 = 0):** **PASS**
  - **WP-08 Qualification:** **HOLD**
  - **Main Merge:** **HOLD**
  - **Production Deployment:** **HOLD**

## 1. Candidate SHAs & Frozen Baselines

| Repository | Role | Branch | Candidate SHA | Diff Summary |
| :--- | :--- | :--- | :--- | :--- |
| `AGPilot0005` | AGCore | `feat/r36-pre` | `c34206e17b8902dcfaf7684a39588ee802d311f7` | 52 files, `+636 / -10,142` (12 legacy files deleted) |
| `AGPilot0006` | AGTools | `feat/r36-pre` | `d699b9e0e26f13a24e198cb659fb1018697a504d` | 5 files, `+59 / -219` (duplicated contracts & `/r3/office/capabilities` deleted) |
| `AGPilot0011` | HD2AI Frontend | `feat/r36-pre` | `e52486c223d254d465045dcbbee01fd7c1ff1a0d` | 10 files, `+251 / -2,250` (`workflowClient.ts`, `chatBridge.ts` deleted) |
| `AGPilot0010` | AI Gateway | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | **FROZEN (0 lines modified)** |
| `CDXPilot0007` | DTA | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | **FROZEN (0 lines modified)** |

## 2. Sole Execution Path Established

```text
Single Entry POST /api/v1/agent/runs
  → LangGraphR1Runtime (3-node compiled graph: START → propose → validate → execute → propose|END)
  → Autonomous Agent Harness (OmniRuntimeBridge + real LibraryRuntime)
  → OmniToolRuntime (Sole Execution Authority)
  → UnifiedToolRegistry (Sole Registry; zero legacy bridge, zero handler-less native specs)
  → Native / AGTools HTTP (single /api/v1/tools/manifest) / MCP
  → Normalized Result + Declarative Artifact Persistence
  → Sole Delivery Gate (verify_actual_delivery) / SSE
```

## 3. Physically Deleted Files & Legacy Systems

### AGPilot0005 (AGCore — 12 files physically deleted)
- `app/workflow/runtime.py` (`WorkflowRuntime`, `CURRENT_WORKFLOW_CONTEXT`, `WorkflowRunRequest`)
- `app/workflow/office_adapter.py` (`RuntimeOfficeAdapter`, `MockOfficeAdapter`, `OFFICE_CAPABILITIES`)
- `app/api/document_analysis.py`, `app/runtime/document_analysis.py` (`DocumentAnalysisManager`)
- `app/runtime/tasks/bootstrap.py` (`AnalysisServices`), `app/runtime/tasks/orchestrator.py` (`TaskOrchestrator`)
- `app/knowledge/r3_bridge.py` (`r3_office_router`)
- `app/workspace/agent.py` (`WorkspaceAgentAdapter`), `app/workspace/preview_app.py`
- `app/tools/registry.py` (`ToolRegistry`, `ToolRegistration`)
- `app/canvas/omni.py` (`OMNI_TOOL_MANIFEST`, `CANVAS_OMNI_TOOL_CONTRACTS`)
- `app/runtime/content_first.py` (Content-First hardcoded strategy & synthetic tool generation)

Additionally eliminated in-place:
- `app/api/workflow.py`: removed `WorkflowService`, `get_workflow_service`, `/plan`, `/runs/*` (retained only management `/tools`, `/skills`, `/mcp/servers` wired to `get_omni_bridge()`).
- `app/runtime/langgraph_r1.py`: stripped 931 lines of `_workflow_*`, `_doc_v1_*`, `_doc_v2_*`, `_entry` nodes; compiled graph is strictly `propose → validate → execute`.
- `app/workflow/omni.py`: replaced broken `app.library.service.attach_library` with real `LibraryRuntime(get_library_store(), skills=self.skills, hooks=self.hooks)`; registered native builtins (`system.echo`, `system.get_datetime`, `math.calculate`), workspace tools, optional canvas tools, and `artifact.verify` directly into `UnifiedToolRegistry`.
- `app/workflow/registry.py`: removed `bridge_legacy`, `_spec_from_registration`; moved `EvidenceContract` into `app/workflow/registry.py`.
- `app/tools/dynamic_discovery.py`: deleted `native_agcore_capability_specs` and `sync_native`.
- `app/tools/policy.py`: deleted `_register_http_tools`; unified sync through `DynamicCapabilityDiscovery`.
- `app/workflow/omni_tools.py`: removed `self.office`, `self.legacy_names`, and Office-only execution branch.
- `app/workflow/authorization.py`: deleted `STEP_PERMISSION_HINTS` and `STEP_SIDE_EFFECT_HINTS` (fail-closed on missing spec).
- `app/adapters/document.py`: deleted `CompositeDocumentAdapter` mock fallback.
- `app/runtime/recovery.py`: deleted `_REPLAY_SAFE_READS` hardcoded tool-name set.
- `app/verification/service.py`: deleted `agent_corrector` independent run creation + 600s polling loop.
- `app/workspace/api.py`, `app/api/workflows_library.py`, `app/api/canvas.py`, `app/schemas/agent.py`: deleted `POST /{workspace_id}/agent/turn`, `POST /{workflow_id}/runs`, `POST /generations`, `GET /tools/manifest`, and `execution_mode`.

### AGPilot0006 (AGTools)
- Physically deleted `SHARED_CAPABILITY_INTERFACE`, `CANONICAL_MANIFEST_TOOL_NAMES`, `R3_OFFICE_CAPABILITY_NAMES`, `project_r3_office_capabilities`, `_CATALOG["office.capabilities"]`, and `GET /api/v1/r3/office/capabilities` (returns `404`).
- `project_canonical_manifest_tools()` projects strictly from `_CATALOG` via declarative `manifest_exposed=True` (10 canonical tools on `GET /api/v1/tools/manifest`).

### AGPilot0011 (HD2AI Frontend)
- Physically deleted `hd2ai-shared/workflow/workflowClient.ts` and `hd2ai-beta/src/canvas/chatBridge.ts`.
- Deleted `runWorkspaceTurn` (`workspaceAgent.ts`), `workflowLibraryApi.run` (`customizations.ts`), `orchestratorAnalyses` (`runtimeProfile.ts`), Gateway Direct execution & auto-fallback (`provider.ts`), `execution_mode` & Analysis Job polling (`agentClient.ts`), and all independent workflow/workspace-preview/analysis-job/canvas-generation execution branches in `App.tsx`.

## 4. Verification Summary (Executed vs Unexecuted)

### Executed & Passed
1. **16-Point Architecture Gate (`= 0` audit):** **16/16 PASS (0 hits)** across `AGPilot0005/app`, `AGPilot0006/app`, `AGPilot0011/hd2ai-beta/src`, `AGPilot0011/hd2ai-shared`.
2. **AGTools (`AGPilot0006`) Regression:** `test_r3_office_api.py`, `test_r3_capabilities.py`, `test_r36_pre_step2_office_manifest.py` — **31/31 PASSED**.
3. **AGCore (`AGPilot0005`) R35/R36 Regression:** `test_r36_pre_step1_gate1.py`, `test_r36_pre_step1_closure_negative.py`, `test_r36_pre_step1_final_hotfix.py`, `test_r36_pre_step2_contract_alignment.py`, `test_r35_fix002_a2_http_gate.py` — **32/32 PASSED**.
4. **AGCore (`AGPilot0005`) Preserved Canvas Diff/Revision/Export/Security/Workspace:** **54/55 PASSED** (1 legacy assertion `test_existing_chat_surface_is_unchanged_by_canvas` expected hardcoded `document.*` builtins in AGCore, which now belong strictly to AGTools dynamic manifest).
5. **AGCore Boot & Sole Registry Integrity:** `app.main` imports cleanly; 18 native specs in `UnifiedToolRegistry` with `0` handler-less specs; `LibraryRuntime` attached.
6. **Live Product HTTP API E2E (`AGPilot0005` ↔ live `AGPilot0006` uvicorn):**
   - `GET /api/v1/tools/manifest` returned 10 canonical tools; `GET /api/v1/r3/office/capabilities` returned `404`.
   - `POST /api/v1/agent/runs` (SSE `stream=True`) → `OmniToolRuntime` → live `AGPilot0006` `POST /api/v1/r3/office/pptx/generate` → declarative PPTX persistence into workspace (`deliverables/`) → `Sole Delivery Gate` → SSE `run.completed` **PASS**.
7. **Frontend (`AGPilot0011/hd2ai-beta`) Typecheck & Production Build:** `npx tsc -b` **0 errors**; `VITE_BASE_PATH=/admin/hd2ai-beta/ npx vite build` **PASS** (343ms); `dist/index.html` asset paths verified (`/admin/hd2ai-beta/assets/...`); **0 stale endpoints** in `dist/`.

### Unexecuted (Environment / Tunnel Disconnected)
- **Live NVIDIA LLM Smoke 7/7, Product Intelligence 16/16, Functional E2E (`B-01`~`B-10` excl. `B-07`) via `pi` AI Gateway + `nano` Ollama:** Not executed in this run because the SSH ControlMaster socket (`~/.ssh/server-hq-check.sock`) and local tunnels (`127.0.0.1:11435`, `127.0.0.1:18210`) were closed during execution. Re-opening the ControlMaster socket enables immediate execution on the pushed `feat/r36-pre` candidate SHAs.
- **Legacy `test_r32_planner_contract.py` (4/10 failed):** Tests assert deleted `app.workflow.runtime.get_compiled_workflow_graph` and deleted `RuntimeOfficeAdapter` signature inspection.
