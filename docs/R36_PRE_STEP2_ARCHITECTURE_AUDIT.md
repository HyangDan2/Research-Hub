# WO-R36-PRE — STEP 2 Interim Checkpoint & Mandatory Sole Architecture Audit Report

- **Work Order:** `WO-R36-PRE` — STEP 2 Interim Review & macOS Handoff
- **Current Status:** **`PARTIAL INTEGRATION`** *(Gate 2 PASS: HOLD — Awaiting PO Audit Approval before Remaining Step 2 Implementation)*
- **Governance:** `Main Merge: HOLD` | `Production Deployment: HOLD` | `STEP 3: HOLD`
- **Target Architecture:** `Single Entry → Omni Runtime → Agent Harness → Omni Contract → External Capability → Sole Delivery Gate`

---

## 1. Checkpoint Candidate Baseline (Pushed to `feat/r36-pre`)

| Repository | Branch | Candidate HEAD SHA | Status | Change Summary |
|---|---|---|---|---|
| **AGPilot0005** (AGCore) | `feat/r36-pre` | `579bd44ab2a48d7c94aa77d1a0ebfbb3a35b7244` | Pushed (`PARTIAL INTEGRATION`) | 11 files (`+750/-44`): GAP-01~04 interim wiring, Canvas bypass guard, macOS test path fix, 5 Step 2 unit tests |
| **AGPilot0006** (AGTools) | `feat/r36-pre` | `3102ef4f14d4c4b12bdf34c6b975fa41dea5d979` | Pushed (`PARTIAL INTEGRATION`) | 3 files (`+264/-19`): `r3_office.py` inline workspace bytes & PPTX b64 output, `tool_manifest.py` projection, 4 Step 2 unit tests |
| **AGPilot0010** (AI Gateway) | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | FROZEN (`0 lines`) | Untouched |
| **CDXPilot0007** (DTA) | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | FROZEN (`0 lines`) | Untouched |
| **AGPilot0011** (HD2AI) | `recovery/r34-desktop` | `e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7` | Untouched (`0 lines`) | Pending Single Run Contract alignment in Remaining Step 2 |
| **Research-Hub** | `feat/r36-pre` | *(this commit)* | Audit Report | Interim Checkpoint & Mandatory Architecture Audit |

---

## 2. Sole Architecture Compliance Matrix (AS-IS Audit Verdict)

| Verification Area | Verdict | AS-IS Actual Execution Path | TO-BE Single Execution Path | Disposition |
|---|---|---|---|---|
| **Sole Entry** | **`BYPASS`** | Primary `POST /api/v1/agent/runs` (`app/api/agent.py:181`), PLUS active standalone agentic entrypoints: `POST /api/v1/workspaces/{id}/agent/turn` (`app/workspace/api.py:720`), `POST /api/v1/canvas/generations` (`app/api/canvas.py:674`), `POST /api/v1/canvas/artifacts/{id}/edit-proposals` (`app/api/canvas.py:582` → direct `gateway_client.execute()`), `POST /api/v1/demo/run` (`app/api/demo.py:179`). HD2AI (`AGPilot0011`) still references `410` `/workflows/runs` in `workflowClient.ts:10-19,528`. | Every agentic turn (Chat, Workspace Agent, Canvas Generation/Edit, HD2AI UI) enters solely via `POST /api/v1/agent/runs` (and `POST /api/v1/agent/runs/{id}/approve`). Pure CRUD/management APIs remain non-agentic. | **MERGE / REMOVE** |
| **Sole Runtime** | **`SOLE`** *(for `/agent/runs`)* / **`BYPASS`** *(for standalone surfaces)* | `/api/v1/agent/runs` runs `AgentRunner` → `langgraph_r1`. Standalone `WorkspaceAgent` (`app/workspace/agent.py`) and `RuntimeEditAdapter.propose_async()` (`app/canvas/editing.py:256`) bypass `AgentRunner`/LangGraph entirely. | Single `AgentRunner` + `langgraph_r1` runtime for all agentic executions. | **KEEP / MERGE** |
| **Sole Autonomous Harness** | **`SOLE`** *(for `/agent/runs`)* / **`BYPASS`** *(for Canvas/Workspace preview)* | `AgentRunner.create_run` (`app/runtime/runner.py:456-516`) enforces `build_harness_system_prompt()` + fail-closed `OmniToolRuntime(exclusive_definitions=True)`. Canvas/Workspace preview surfaces bypass the harness. | All agentic executions share `build_harness_system_prompt()` + `OmniToolRuntime`. | **KEEP / MERGE** |
| **Sole Execution Authority** | **`DUPLICATED`** | `OmniToolRuntime.execute()` (`app/workflow/omni_tools.py:771-777`) branches to `self.office.invoke()` (`RuntimeOfficeAdapter`) OR `self._call_mcp()` OR `self._call_registry()`. Furthermore, `dynamic_discovery.py:362-383` (`_persist_generated_binary`) directly writes to `WorkspaceManager.upload_file(..., overwrite=True)` inside the HTTP invoker, bypassing `OmniToolRuntime` approval/hooks/overwrite protection. | Single `OmniToolRuntime.execute()` authority enforcing Scope → Schema → Rules → Approval → Hooks → Ledger → Transport Adapter → Artifact Persistence & Normalization. Transport adapters hold zero execution/approval/persistence authority. | **MERGE / MINIMAL ADD** |
| **Sole Manifest** | **`DUPLICATED`** | `AGPilot0006` has **3 separate capability definition sources**: (1) `app/r3_capabilities.py::_CATALOG` (line 448, **48** capabilities including `office.*`, `web.*`, `document.*`, `docx.*`), (2) `app/api/v1/tool_manifest.py::DEFAULT_TOOLS` (line 19, **7** duplicated tools), (3) `app/api/v1/r3_office.py::PROVIDED` (line 50, **3** duplicated office tools). Checkpoint `3102ef4` merged `PROVIDED` into `tool_manifest.py`, leaving `_CATALOG` vs `DEFAULT_TOOLS` vs `PROVIDED` un-unified. | `app/r3_capabilities.py::_CATALOG` is the **sole canonical definition source** for AGTools. Both `/api/v1/tools/manifest` (`tool_manifest.py`) and `/api/v1/r3/office/capabilities` (`r3_office.py`) project read-only views from `_CATALOG` (zero duplicated schemas). | **MERGE / REMOVE** |
| **Sole Registry** | **`DUPLICATED`** *(transitional)* | `UnifiedToolRegistry` (`app/workflow/registry.py`) bridges legacy `ToolRegistry` (`app/tools/registry.py`), syncs AGTools manifests, and discovers MCP tools. Native tools (`workspace_*`, `canvas.*`, `document.*`, `artifact.verify`) still originate from `app/tools/registry.py` or standalone `register_artifact_verify()`. | `UnifiedToolRegistry` is the sole registry authority; native specs & `EvidenceContract` migrate cleanly before Step 3 deletes legacy `ToolRegistry`. | **KEEP / MINIMAL ADD** |
| **Omni Interface** | **`DUPLICATED`** | `OmniToolRuntime.execute()` has a dedicated `self.office` branch (`omni_tools.py:771-777`) duplicating `DynamicCapabilityDiscovery._default_http_invoker` (`dynamic_discovery.py:397-425`). Also `dynamic_discovery.py:305-309` hardcodes `("file_ref", "file_content_base64")`, `("base_ref", "base_content_base64")`, `("target_ref", "target_content_base64")`. | Unified Transport Adapter interface (`native` / `http` / `mcp`) driven strictly by declarative Manifest metadata (e.g. `x-workspace-ref` / `x-artifact-output`), with zero hardcoded capability-specific branches or parameter-name tables. | **MERGE / REMOVE** |
| **Omni Contract** | **`DUPLICATED` / `UNVERIFIED`** | Scope headers propagated in `dynamic_discovery.py:253-267`, `written_artifacts` normalized in `omni_tools.py:51-106`, but: (a) `artifact.verify` (`app/api/verification.py:114-118`) hard-depends on legacy `CURRENT_WORKFLOW_CONTEXT`; (b) `dynamic_discovery.py:372` writes with `overwrite=True` bypassing overwrite approval; (c) existing-file overwrite in `workspace_create_file` returns error instead of `ApprovalPause`. | Uniform Schema, Scope, Approval, Invocation, Result, Error, Artifact contract across Native, AGTools HTTP, MCP, and `artifact.verify` (via `ExecutionContext` / `current_execution_scope`). | **MERGE / MINIMAL ADD** |
| **Sole Delivery Gate** | **`SOLE`** *(needs Live Gate 2 verification)* | `verify_actual_delivery()` (`app/runtime/delivery_gate.py:290-470`) runs inside `AgentRunner._run_loop()`, performing real byte read-back, SHA-256, format floor, and `<delivery_contract>` check. Live NVIDIA E2E verification (`B-01`~`B-10`, `CT-E04`) not yet executed on Step 2 candidate. | Keep `verify_actual_delivery()` as Sole Delivery Gate; verify `B-01`~`B-10`, `CT-E01`, `CT-E04`, `§8 SSE` on real NVIDIA LLM (`pi` AI Gateway `hd2ai-beta` + `nano` Ollama `11435`). | **KEEP** |

---

## 3. Mandatory Audit Findings (9 Required Checks)

### 3.1 AGTools Manifest Source Single-Origin Check (`r3_capabilities.py::_CATALOG` vs `DEFAULT_TOOLS` vs `PROVIDED`)
- **Verdict:** **`DUPLICATED`**
- **Files / Lines:**
  - `AGPilot0006/app/r3_capabilities.py:448` (`_CATALOG`: **48** capabilities including `office.xlsx.analyze`, `office.docx.compare`, `office.pptx.generate`, `web.search`, `web.fetch`, `document.*`, `docx.*`)
  - `AGPilot0006/app/api/v1/tool_manifest.py:19-149` (`DEFAULT_TOOLS`: **7** duplicated definitions)
  - `AGPilot0006/app/api/v1/r3_office.py:50-120` (`PROVIDED`: **3** duplicated definitions)
- **Finding:** Endpoint consolidation alone is insufficient. Three independent Python literals define overlapping tool schemas. `_CATALOG` must become the sole source; `tool_manifest.py` and `r3_office.py` must project from `_CATALOG` without duplicating schemas.

### 3.2 Duplicate External Invocation (`RuntimeOfficeAdapter` vs `DynamicCapabilityDiscovery._default_http_invoker`)
- **Verdict:** **`DUPLICATED`**
- **Files / Lines:**
  - `AGPilot0005/app/workflow/office_adapter.py:754` (`RuntimeOfficeAdapter`)
  - `AGPilot0005/app/workflow/omni_tools.py:771-777` (`if self.office is not None and name in ...`)
  - `AGPilot0005/app/tools/dynamic_discovery.py:397-425` (`_default_http_invoker`)
- **Finding:** Two separate HTTP invocation paths exist for AGTools Office capabilities. `omni_tools.py` checks `self.office` first and falls through to `_call_registry()` (`_default_http_invoker`). Both must be unified into one HTTP Transport Adapter driven by `UnifiedToolRegistry` manifest endpoints (preserving mock adapter injection for unit tests only via the same registry/transport interface).

### 3.3 Hardcoded Branches inside `DynamicCapabilityDiscovery`
- **Verdict:** **`BYPASS` / `DUPLICATED`**
- **Files / Lines:**
  - `AGPilot0005/app/tools/dynamic_discovery.py:301-395` (`_attach_workspace_ref_bytes`, `_persist_generated_binary`)
- **Finding:** Checkpoint `579bd44` hardcoded parameter pairs `("file_ref", "file_content_base64")`, `("base_ref", "base_content_base64")`, `("target_ref", "target_content_base64")` and called `manager.upload_file(..., overwrite=True)` directly inside `_default_http_invoker`.
- **Risk:**
  1. Violates domain-neutral manifest-driven design (hardcoded field names).
  2. Bypasses `OmniToolRuntime` `BEFORE_FILE_WRITE` / `AFTER_FILE_WRITE` hooks, `ExecutionLedger` atomicity, and overwrite approval protection (`overwrite=True`).

### 3.4 Workspace Binary Persistence Contract Compliance
- **Verdict:** **`BYPASS`**
- **Finding:** Binary outputs returned from AGTools (`content_base64`) are persisted inside `_default_http_invoker` with `overwrite=True` before `OmniToolRuntime` records `written_artifacts` or runs hooks.
- **Remediation:** Move binary artifact persistence into `OmniToolRuntime` post-invocation handling (triggered declaratively by artifact output envelope, never hardcoded tool names), checking existing-file overwrite policy (`overwrite=False` unless approved), firing `BEFORE_FILE_WRITE`/`AFTER_FILE_WRITE` hooks, and recording normalized `written_artifacts`.

### 3.5 Entry-to-Outside AS-IS vs TO-BE Call Graph
```text
[AS-IS — Multiple Bypass & Duplicated Paths]
1. POST /api/v1/agent/runs (app/api/agent.py:181)
   -> AgentRunner.create_run / _run_loop (app/runtime/runner.py:456)
   -> langgraph_r1 (app/runtime/langgraph_r1.py)
   -> OmniToolRuntime.execute (app/workflow/omni_tools.py:688)
      |-- [BRANCH A - DUPLICATED] self.office.invoke() -> RuntimeOfficeAdapter (office_adapter.py:754) -> AGTools
      |-- [BRANCH B] _call_mcp() -> MCP Server
      |-- [BRANCH C] _call_registry() -> UnifiedToolRegistry.execute()
            |-- Native builtin.* -> app/workspace/tools.py (install_workspace_tools)
            |-- AGTools HTTP -> _default_http_invoker (dynamic_discovery.py:397) [direct upload_file overwrite=True] -> AGTools
   -> verify_actual_delivery (app/runtime/delivery_gate.py:290)

2. [BYPASS] POST /api/v1/workspaces/{id}/agent/turn (app/workspace/api.py:720) -> WorkspaceAgent.run()
3. [BYPASS] POST /api/v1/canvas/generations (app/api/canvas.py:674) -> GenerationService.stream()
4. [BYPASS] POST /api/v1/canvas/artifacts/{id}/edit-proposals (app/api/canvas.py:582) -> RuntimeEditAdapter.propose_async() -> gateway_client.execute()
5. [BYPASS] POST /api/v1/demo/run (app/api/demo.py:179) -> standalone demo runner
6. [BROKEN CONTRACT] artifact.verify (app/api/verification.py:114) -> requires legacy CURRENT_WORKFLOW_CONTEXT
7. [STALE UI CONTRACT] AGPilot0011 workflowClient.ts:10-19,528 -> calls 410 /workflows/runs

[TO-BE — Sole E2E Execution Path]
ALL Agentic Surfaces (Chat, Workspace Agent, Canvas Gen/Edit, HD2AI UI)
  -> POST /api/v1/agent/runs (+ POST /api/v1/agent/runs/{id}/approve)   [Sole Entry]
  -> AgentRunner + langgraph_r1                                        [Sole Runtime]
  -> build_harness_system_prompt()                                     [Sole Autonomous Harness]
  -> OmniToolRuntime.execute()                                         [Sole Execution Authority]
       (Scope -> Schema -> Rules -> Approval -> Hooks -> Ledger -> Artifact Persistence)
  -> UnifiedToolRegistry (Native + AGTools _CATALOG + MCP)             [Sole Registry & Sole Manifest]
  -> Stateless Transport Adapters (Native / HTTP / MCP)                [Omni Interface & Omni Contract]
  -> verify_actual_delivery()                                          [Sole Delivery Gate]
```

### 3.6 Approval Policy Scope & Protection Level
- **Verdict:** **`UNVERIFIED` / Partial Gap**
- **Files / Lines:** `app/workspace/tools.py:1726-1738`, `app/workflow/registry.py:345-378`, `app/workflow/omni.py:454-457`, `app/workflow/omni_tools.py:420-450`.
- **Current Protection:**
  - `workspace_delete_file` (`side_effect="destructive"`, `approval_required=True`) → pauses with `ApprovalPause` (`awaiting_approval`), resumes only with cryptographically verified `ApprovalAuthority` token bound to exact `args_hash` + target path.
  - MCP side effects (`spec.source == "mcp"` and `side_effect in SIDE_EFFECT_STEPS`) → always require approval (`omni_tools.py:436`).
  - Rule-forced approvals (`rules.needs_approval`) → always require approval (`omni_tools.py:440`).
  - New file creation (`workspace_create_file`, `office.pptx.generate`) → `approval_required=False` (runs without pause when target does not exist).
- **Remaining Gap:** Overwriting an *existing* workspace file currently raises `WorkspaceFailure(APPROVAL_REQUIRED)` which turns into a failed tool call instead of transitioning to `ApprovalPause` (`awaiting_approval`), and `_persist_generated_binary` bypasses overwrite check with `overwrite=True`.

### 3.7 Native Evidence Contract Consumption & Step 3 Legacy Registry Deletion Impact
- **Verdict:** **`SOLE` (with Step 3 migration dependency)**
- **Files / Lines:** `app/workflow/registry.py:351-378`, `app/runtime/runner.py:620,1100`, `app/runtime/graph.py:595-605`.
- **Finding:** `UnifiedToolSpec.evidence` preserves `EvidenceContract` and `EvidenceTracker` consumes normalized `builtin.*` tool results cleanly. However, `UnifiedToolRegistry` currently receives native tools via `bridge_legacy()` from `app/tools/registry.py`. Before Step 3 physically deletes legacy `ToolRegistry`, native tool definitions (including `evidence`, `context_inputs`, `requires_workspace_context`) must be registered directly into `UnifiedToolRegistry`.

### 3.8 Artifact Verification Legacy Workflow Context Dependency
- **Verdict:** **`BYPASS` / Broken on Sole Entry**
- **Files / Lines:** `app/api/verification.py:114-126`, `app/verification/service.py:123-125`.
- **Finding:** `artifact.verify` raises `PermissionError("artifact.verify requires a workflow execution context")` whenever `CURRENT_WORKFLOW_CONTEXT.get()` is `None`, making it unusable on `POST /api/v1/agent/runs`. Must read `current_execution_scope` / `ExecutionContext` instead.

### 3.9 Failed Canvas Regression Tests (5 Failures Observed)
- **Files / Lines:**
  - `tests/test_r2_canvas_ai.py:479, 534, 593` (3 failures)
  - `tests/test_r2_canvas_omni_c18.py:572, 659` (2 failures)
- **Root Cause:** All 5 tests directly invoke `dispatcher.execute_tool_call(...)`, which Step 1 permanently disabled with `legacy_execution_disabled`. None of the 5 failures were caused by Step 2 edits (105/110 Canvas tests passed).
- **Remediation:** Without weakening assertions or deleting tests, migrate those 5 test invocations to execute through `OmniToolRuntime.execute()` (the sole execution authority) while keeping dedicated negative tests asserting `ToolDispatcher` direct execution remains permanently blocked.

---

## 4. Minimal Remediation Plan (For PO Approval Before Remaining Step 2 Execution)

1. **AGTools Sole Manifest (`AGPilot0006`):**
   - Make `app/r3_capabilities.py::_CATALOG` the sole canonical capability source (add declarative workspace-ref / artifact-output metadata on relevant entries).
   - Replace hardcoded `DEFAULT_TOOLS` (`tool_manifest.py`) and `PROVIDED` (`r3_office.py`) with thin read-only projections from `_CATALOG`.
2. **AGCore Unified Transport & Artifact Persistence (`AGPilot0005`):**
   - Remove hardcoded `file_ref`/`base_ref`/`target_ref` table and direct `upload_file(overwrite=True)` from `dynamic_discovery.py`.
   - Drive workspace ref resolution from declarative manifest metadata, and handle binary artifact persistence inside `OmniToolRuntime.execute()` with full Scope / Overwrite Approval / Hooks / Ledger / `written_artifacts` contract compliance.
   - Collapse duplicate `self.office.invoke()` vs `_default_http_invoker` into one Transport Adapter path.
3. **Sole Entry & Legacy Dependency Cleanup (`AGPilot0005`, `AGPilot0011`):**
   - Route Workspace Preview Agent (`app/workspace/api.py:720`), Canvas Dev Generation (`app/api/canvas.py:674`), and Canvas Edit Proposal (`app/api/canvas.py:582`) through the common `AgentRunner` / `POST /api/v1/agent/runs` path (or explicitly deprecate/410 non-production demo/preview bypasses per PO direction).
   - Decouple `artifact.verify` (`app/api/verification.py:114`) and `app/verification/service.py:123` from `CURRENT_WORKFLOW_CONTEXT` / `peek_workflow_service()`.
   - Align `AGPilot0011` (`hd2ai-shared/agentClient.ts`, `workflowClient.ts`) to Single Run Contract (`POST /api/v1/agent/runs` + `/approve` + `awaiting_approval` SSE).
   - Migrate the 5 failed R2 Canvas tests from legacy `dispatcher.execute_tool_call` to `OmniToolRuntime.execute()`.
4. **Gate 2 Real-Stack E2E (`pi` AI Gateway `hd2ai-beta` + `nano` Ollama `11435`):**
   - Execute full Functional Gate (`B-01`~`B-10` excl. `B-07`, `CT-E01`, `CT-E04`, `§8 SSE`) + Architecture Gate (`0` bypass/duplicate invariants) with E2E traces and raw evidence.

---

**GOVERNANCE STOP:** Awaiting PO review and approval of this Architecture Audit Report & Minimal Remediation Plan before starting Remaining Step 2 implementation.
