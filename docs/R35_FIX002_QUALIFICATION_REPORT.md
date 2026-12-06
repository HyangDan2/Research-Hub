# HDAI R3.5-FIX002 — Consolidated Qualification Report (Phase A + Phase B.1 Real-Stack Audit)

- **Work Orders:** `WO-R35-FIX002-A.2` (Phase A Qualified) + `WO-R35-FIX002-B.1` (Strict Observe-Only Functional E2E Audit)
- **Governance:** `Product Qualification: HOLD` | `Alignment Implementation: NOT STARTED` | `Main Merge: HOLD` | `Production Deployment: HOLD`
- **Primary Candidate SHA (`AGPilot0005` / AGCore):** `0e726192f49f821fa6c00d2d2ad11a934ebef2e3` (`feat/r35-fix002`)
- **AGTools SHA (`AGPilot0006`):** `231197a68af95393a392720f406b64135db8bbc4` (`feat/r35-fix002`)

---

## 1. Preserved Phase A & Live Stack Smoke Test Baseline

- **Phase A Status:** `QUALIFIED` (`0e726192f49f821fa6c00d2d2ad11a934ebef2e3`)
  - HTTP Entrypoint Gate + Actual AGTools (`231197a`) Contract Compatibility: **16/16 PASS** (`r35-fix002-rc-gate.xml`)
  - Full AGCore Windows Regression (Developer Mode ON): **1252 passed, 179 skipped, 0 functional failures, 12/12 Windows Symlink PASS** (`r35-fix002-rc-full.xml`; 1 transient timeout `test_cp05_02_03` passed `18/18` standalone)
  - Track A Real NVIDIA (`nemotron-3.5-super-vl-120b-a12b`, **Mock Tool Backend**):
    - **Frozen-12:** `12/12`, Tool F1 `1.000`, False Completion `0`, Banned Dispatch `0`, `38,058` tokens, `total_run_ms` p50 `1953.51 ms` / p95 `2426.59 ms`
    - **Confirm-4:** `4/4`, Tool F1 `1.000`, False Completion `0`, Banned Dispatch `0`, `11,296` tokens, `total_run_ms` p50 `1954.25 ms` / p95 `2620.00 ms`
- **Live Stack Smoke Test (`r35-fix002-phase-b-track-b-e2e.json`):** **7/7 PASS** *(Smoke Test only; NOT substituted for Functional E2E Qualification)*

---

## 2. WO-R35-FIX002-B.1 Real-Stack Functional E2E Audit (`Product Code Changes: 0`)

- **Server Functional E2E (`AGCore -> AI Gateway -> DTA -> NVIDIA` + `AGTools`):** **3 PASS / 6 FAIL / 1 BLOCKED / 0 NOT TESTED** (`TOTAL: 10`)
- **Local Functional E2E (`AGCore -> DTA -> NVIDIA` + `AGTools`, No Gateway):** **3 PASS / 6 FAIL / 1 BLOCKED / 0 NOT TESTED** (`TOTAL: 10`)
- **Server ↔ Local Parity:** 10/10 identical verdicts across both profiles.
- **Additional Server Profile Audits:**
  - `CT-E01` (Cross-Tenant Scope Isolation): **PASS** (`A->A=200`, `B->B=200`, `A->B=404`, `B->A=404`)
  - `CT-E04` (Natural-Language Delivery Contract without API `required_artifacts`): **FAIL** (`nl_created=False`, `false_completion=True`)
  - `§8` (Authenticated Product Client SSE Streaming): **PASS** (`486.7 ms`, `HTTP 200`, full SSE lifecycle)

### Scenario Matrix

| Scenario | Description | Server Profile | Local Profile | Elapsed (Server / Local) | Observed Notes |
|---|---|---|---|---:|---|
| **B-01** | Document Search & Grounded Answer | **PASS** | **PASS** | 2632.8 / 3916.8 ms | `workspace_search_text` + `workspace_retrieve`, exact `47` & `ALPHA-7731` |
| **B-02** | Actual XLSX Analysis | **FAIL** | **FAIL** | 8276.0 / 23862.1 ms | **GAP-01 (CT-03)**: `office.xlsx.analyze` not exposed/called on `/api/v1/agent/runs` |
| **B-03** | Actual DOCX Comparison | **FAIL** | **FAIL** | 7457.1 / 13895.2 ms | **GAP-01 (CT-03)**: `office.docx.compare` not exposed/called on `/api/v1/agent/runs` |
| **B-04** | Actual PPTX Generation | **FAIL** | **FAIL** | 1222.2 / 22721.2 ms | **GAP-01 (CT-03)** + **GAP-04 (CT-04)**: `office.pptx.generate` not called, 0 files |
| **B-05** | Multi-step Autonomous Execution | **FAIL** | **FAIL** | 6178.2 / 3675.6 ms | **GAP-04 (CT-04)**: Read+calc ran, `results/exec_brief.md` not created (`completed`) |
| **B-06** | Workspace Save & Read-back | **FAIL** | **FAIL** | 2584.8 / 3072.2 ms | **GAP-02 (CT-02)**: Legacy `workspace_create_file` wrote valid JSON, but Delivery Gate rejected `required_artifact_missing` |
| **B-07** | Preview / PDF / Vision | **BLOCKED** | **BLOCKED** | 0.0 / 0.0 ms | **GAP-05 (ENV)**: `soffice=None`, `pdftoppm=None`, `capabilities.vision.available=false` |
| **B-08** | Memory / RAG / Skill | **PASS** | **PASS** | 12107.7 / 9781.7 ms | All 3 sub-tests (`memory`, `rag`, `skill`) PASS + Tenant B isolation PASS |
| **B-09** | Error Recovery / Cancellation | **PASS** | **PASS** | 2914.8 / 2895.3 ms | Honest missing-file report + `POST /cancel` → `cancelled` |
| **B-10** | Human Approval / Resume | **FAIL** | **FAIL** | 10824.0 / 5126.7 ms | **GAP-03 (CT-03)**: Legacy `workspace_delete_file` failed directly without `awaiting_approval` |

---

## 3. Cross-Service Contract Gap Matrix & CT01~03 Alignment Backlog

| Gap ID | Alignment Target | Affected Scenarios | Severity | Concrete Observed Evidence |
|---|---|---|---|---|
| **GAP-01** | **CT-03** (Manifest / Invocation Consistency) | B-02, B-03, B-04 | **P0** | AGTools `r3_office` capabilities (`office.xlsx.analyze`, `office.docx.compare`, `office.pptx.generate`) appear on `/api/v1/agent/workflows/tools`, but are not bound/exposed as callable tools on `/api/v1/agent/runs`. |
| **GAP-02** | **CT-02** (Artifact Reference & Result Normalization) | B-06 | **P0** | Legacy `workspace_create_file` persisted valid `deliverables/audit_summary.json` (verified via byte read-back), but legacy tool dispatch did not record into `OmniToolRuntime.written_artifacts`, causing false-negative Delivery Gate failure. |
| **GAP-03** | **CT-03** (Approval Bridge Unification) | B-10 | **P0** | Legacy destructive tool `workspace_delete_file` does not transition `/api/v1/agent/runs` into `awaiting_approval` pause state. |
| **GAP-04** | **CT-04** (Natural-Language Delivery Contract) | B-04, B-05, CT-E04 | **P1** | Without explicit API `required_artifacts`, natural-language file creation prompts completed without creating the file or emitting `<delivery_contract>`. |
| **GAP-05** | Environment Dependency | B-07 | **BLOCKED** | Host lacks LibreOffice (`soffice`), Poppler (`pdftoppm`), and a configured Vision model. |

---

## 4. Repository Baseline Matrix (Observed at Audit Time)

| Repository | Branch | HEAD SHA | Product Code Changes |
|---|---|---|---|
| `AGPilot0005` (AGCore) | `feat/r35-fix002` | `0e726192f49f821fa6c00d2d2ad11a934ebef2e3` | **0 lines** |
| `AGPilot0006` (AGTools) | `feat/r35-fix002` | `231197a68af95393a392720f406b64135db8bbc4` | **0 lines** |
| `AGPilot0010` (AI Gateway) | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | **0 lines** |
| `CDXPilot0007` (DTA) | `refactor/dta-model-runtime` *(observed on host)* | `bbc97e86134946da68399d767daba7b3609fd879` | **0 lines** |
| `AGPilot0011` (HD2AI) | `recovery/r34-desktop` | `e5f8c924a1ddb82e15e1440b86f4b3ead4e1ada7` | **0 lines** |
| `Research-Hub` | `feat/r35-fix002` | *(this commit)* | Report correction only |
