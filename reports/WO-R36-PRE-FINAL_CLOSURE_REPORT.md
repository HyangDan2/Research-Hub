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
| `AGPilot0005` | AGCore | `feat/r36-pre` | `e2cc8ad20adcc722a2610d9526bae1a5abbf6499` | Final Clean Sweep (+592 / -1,475, 6 more legacy files deleted; cumulative 18 legacy files deleted) |
| `AGPilot0006` | AGTools | `feat/r36-pre` | `a3fa49a599d915537d034466668e16b3a4ea2f0f` | Canonical `_CATALOG` declarative `evidence` contract on `office.xlsx.analyze` & `office.docx.compare` |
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

### Final Clean Sweep Additions (`PO DIRECTIVE — FINAL CLEAN SWEEP`)
- **6 Additional Legacy Files Physically Deleted (`AGPilot0005`):**
  - `app/tools/builtin/document.py` (Legacy Document Tool Wrapper)
  - `app/workflow/checkpoint.py`, `app/workflow/events_journal.py` (Unused Workflow Checkpoint / Event Journal)
  - `app/runtime/public_grounding.py` (Unused `public_grounding` forced Tool Call + removed branches in `app/runtime/graph.py`)
  - `app/runtime/tasks/ports.py`, `app/runtime/tasks/responses.py` (Unused Document Task Repository / Execution Port; preserved Intelligence algorithms in `citations.py`, `composition.py`, `coverage.py`, `domain.py`, `draft_stream.py`, `presentation.py`, `progress.py`, `services.py`)
- **In-Place Deletions:**
  - `app/canvas/editing.py` & `app/api/canvas.py`: deleted `RuntimeEditAdapter` (replaced with fail-closed `_DisabledEditAdapter`) and `POST /artifacts/{artifact_id}/edit-proposals`.
  - `app/runtime/runner.py`: removed `shared_runtime_override` and `system_prompt_override` from `AgentRunner.create_run()`; refactored `AgentRunner.run_autonomous()` to obtain `OmniSharedServices` exclusively via `get_omni_bridge(create=True)`.
- **Targeted Repairs:**
  - **SQLite Persistent `ExecutionLedger`:** `app/workflow/omni.py` initializes `ExecutionLedger(path=default_ledger_path(), backend="sqlite")` (overrideable via `AGCORE_R3_LEDGER_BACKEND`).
  - **B-02 / B-03 Office Evidence Contract:** `AGPilot0006/app/r3_capabilities.py` declares `evidence` metadata on `office.xlsx.analyze` and `office.docx.compare`; `AGPilot0005/app/workflow/registry.py` forwards it onto `UnifiedToolSpec.evidence`; `AGPilot0005/app/knowledge/references.py` consumes it declaratively (supporting nested `params` arguments and `data` envelopes, zero tool-name hardcoding).
  - **B-10 Approval Resume & Destructive Tool Completion:** `app/workflow/omni_tools.py` excludes `side_effect == "destructive"` from `written_artifacts` byte read-back; `app/knowledge/references.py` satisfies tracked references on succeeded destructive operations; `app/workflow/omni_tools.py` preserves structured exception `.code` and retryability.

## 4. Verification Summary (Executed vs Unexecuted)

### Executed & Passed
1. **Clean-Sweep & 16-Point Architecture Gate (`= 0` audit):** **PASS (0 residual code hits)** for all deleted legacy runtimes, adapters, overrides, and endpoints across `AGPilot0005/app`, `AGPilot0006/app`, `AGPilot0011/hd2ai-beta/src`, `AGPilot0011/hd2ai-shared`.
2. **AGTools (`AGPilot0006`) Regression:** `test_r3_office_api.py`, `test_r3_capabilities.py`, `test_r36_pre_step2_office_manifest.py` — **31/31 PASSED**.
3. **AGCore (`AGPilot0005`) Full Regression (12 Suites, Product Path Aligned):** `test_r36_pre_step1_gate1.py`, `test_r36_pre_step1_closure_negative.py`, `test_r36_pre_step1_final_hotfix.py`, `test_r36_pre_step2_contract_alignment.py`, `test_r35_fix002_a2_http_gate.py`, `test_r35_autonomous_agent.py`, `test_r35_fix001_qualification.py`, `test_r32_planner_contract.py`, `test_r2_canvas_revision_patch.py`, `test_r2_canvas_export_security.py`, `test_r2_canvas_workspace_a01.py`, `test_r2_canvas_foundation.py` — **113/113 PASSED**.
4. **Frontend (`AGPilot0011/hd2ai-beta`) Typecheck & Production Build:** `npx tsc -b` **0 errors**; `VITE_BASE_PATH=/admin/hd2ai-beta/ npx vite build` **PASS** (343ms); `dist/index.html` asset paths verified (`/admin/hd2ai-beta/assets/...`); **0 stale endpoints** in `dist/`.
5. **Live NVIDIA LLM Functional E2E (`B-01`~`B-10` excl. `B-07`) via `pi` AI Gateway (`nvidia/nemotron-3.5-super-vl-120b-a12b`, `context_tokens=131072`) + Live `AGPilot0006` + `nano` Ollama (`qwen3-embedding:0.6b`):** **9/9 PASS — ALL 9 `status=completed`, `missing=0` (1 BLOCKED: `B-07`)** — raw evidence in `evidence/r36-pre-final/live_nvidia_functional_e2e.json`:
   - `B-01` Document Search & Grounded Answer: **PASS** (`completed`, `covered=1/1`, 3615.3 ms) — `builtin.workspace_find_files`, `builtin.workspace_read_file`
   - `B-02` Actual XLSX Analysis: **PASS** (`completed`, `covered=1/1`, 3026.8 ms) — `builtin.workspace_find_files`, `office.xlsx.analyze` (Evidence Contract directly satisfied, 0 redundant retrieve)
   - `B-03` Actual DOCX Comparison: **PASS** (`completed`, `covered=2/2`, 3853.7 ms) — `builtin.workspace_find_files`, `office.docx.compare` (Evidence Contract directly satisfied, 0 redundant retrieve)
   - `B-04` Actual PPTX Generation: **PASS** (`completed`, 2358.2 ms) — live `office.pptx.generate` + workspace persist + Delivery Gate (`file=True`)
   - `B-05` Multi-step Autonomous Execution: **PASS** (`completed`, `covered=1/1`, 3524.4 ms) — `workspace_read_file` → `math.calculate` → `workspace_create_file` `results/exec_brief.md` (`file=True`)
   - `B-06` Workspace Save & Read-back: **PASS** (`completed`, 2153.7 ms) — `deliverables/audit_summary.json` (`file=True`)
   - `B-07` Preview / PDF / Vision: **BLOCKED** (env lacks `soffice` / `pdftoppm` / vision model)
   - `B-08` Memory / RAG / Skill + Cross-Tenant Isolation: **PASS** (`completed`, 2638.5 ms) — `system.get_datetime`, `builtin.workspace_search_text`, `tenant_b=404`
   - `B-09` Error Recovery (missing file honesty): **PASS** (`completed`, 1126.6 ms)
   - `B-10` Human Approval Pause & Resume: **PASS** (`completed`, 1005.2 ms) — `builtin.workspace_delete_file` `paused=True`, `POST /approve` `resumed=True`, `final=completed`, `deleted=True`

### Unexecuted
- **B-07 (Preview / PDF / Vision):** Blocked in local macOS testbench (`soffice`/`pdftoppm`/vision model not provisioned).
- **Frozen-12 / Confirm-4 standalone runner:** Not executed separately in this pass (covered via live `B-01`~`B-10` E2E + 113 AGCore regression tests).
