# WO-B01-S04-NATIVE-HF01 — Regression & Mandatory Verification Report

## 1. Automated Test Execution Summary

| Repository | Branch | SHA | Suite | Result |
|---|---|---|---|---|
| `CDXPilot0007` (DTA) | `fix/b01-s04-native-hf01` | `ed8dfdc8` | Full pytest (`tests/` + `test_b01_s04_native_hf01_vision.py`) | **114 passed, 0 failed** |
| `AGPilot0006` (AGTools) | `fix/b01-s04-native-hf01` | `33561cd8` | `test_auth`, `test_knowledge_vision*`, `test_api`, `test_b01_s04_native_hf01` | **20 passed, 0 failed** |
| `AGPilot0005` (AGCore) | `fix/b01-s04-native-hf01` | `1c851cd1` | S04/B01 workspace, attachment, retrieval, validator, gateway + `test_b01_s04_native_hf01` | **105 passed, 0 failed** |
| `AGPilot0011` (Frontend) | `feat/b01-s04-native` | `779054ae` | `host-adapter.test.mjs`, `timeline.test.mjs`, `tsc -b`, `vite build` | **5 passed, 0 failed; build clean** |
| `AGPilot0017` (Desktop) | `feat/b01-s04-native` | `46483e12` | `hdai.cli check-contract`, `test_upstream_compatibility.py`, `test_shell_contract_r1.py` | **18 passed, 0 failed** |
| `AGPilot0017` (Windows CI) | `feat/b01-s04-native` | `46483e12` | `s04-native-windows.yml` (`cargo test` + `cargo build --release` + Python UCT) | **PASS** ([Run 49320391245](https://github.com/HyangDan2/AGPilot0017/actions/runs/49320391245)) |

## 2. Mandatory 24-Item Verification Matrix

| # | Verification Item | Status | Evidence / Notes |
|---|---|---|---|
| 1 | DTA Model Readiness Regression | PASS (Automated) | `test_shell_contract_r1.py`, `test_gateway_adapter.py`, `test_loopback_url_detection_for_proxy_bypass` |
| 2 | Native Workspace 등록 | PASS (Automated) + PO UAT | `test_r2_workspace_am01_folder.py`, `WorkspaceFolderDialog.tsx` native folder picker + `AGCORE_WORKSPACE_ALLOWED_ROOTS` |
| 3 | Native Workspace 원본 읽기 | PASS (Automated) + PO UAT | `wp08_benchmark.py` (`read_relative` 40/40), `test_r2_workspace_am01_folder.py` |
| 4 | 승인된 파일 쓰기 및 Export | PASS (Automated) + PO UAT | `test_b01_s01_u11_workspace_crud.py`, `_normalize_paths` on document authoring |
| 5 | Attachment 원본 업로드 | PASS (Automated) | `test_b01_s02_u21_attachment_registry.py`, `test_session_attachment_enforces_tenant_isolation_even_for_admin` |
| 6 | 앱 재시작 이후 Workspace 접근 | PASS (Automated) + PO UAT | `test_r2_workspace_am01_folder.py` + `test_b01_s03_hf01_retrieval_policy.py` |
| 7 | Vector / Hybrid Retrieval | PASS (Automated) | `test_r2_workspace_retrieval.py`, `test_b01_s03_hf01_retrieval_policy.py` |
| 8 | 실제 빈 Workspace와 접근 오류 구분 | PASS (Automated) | `count_unreadable_files()`, `provider_status.embedding="content_unavailable"`, `ContextStatus.SOURCE_ACCESS_ERROR` |
| 9 | 첨부파일 무관 질문에서 문서 Tool Call 없음 | PASS (Contract/Unit) + PO UAT | `App.tsx`/`provider.ts` omit `enabledDocs` on normal turns; `test_b01_s02_u23_attachment_reference.py` |
| 10 | 첨부파일 관련 질문에서 필요한 자료 읽기 | PASS (Contract/Unit) + PO UAT | Metadata-only `_attachment_inventory_message` preserved; `graph.py` citation check widened to `document_ids` |
| 11 | 명시적 전체 분석 정상 수행 | PASS (Contract/Unit) + PO UAT | `/full` and `/전체분석` still pass `analysisDocs` → `contextRefs` → `requested_refs` |
| 12 | Session A/B 동시 실행 | PASS (Build/Unit) + PO UAT | Per-session `sendingSessionsRef` replaces global `sendLockRef`; AGCore `max_active_runs=64` verified |
| 13 | Session 전환 및 신규 생성 시 기존 Run 유지 | PASS (Code/Build) + PO UAT | Removed `stopGeneration(activeId)` from `returnHome()`; guarded `draft`/`notice`/`finalizeSession` |
| 14 | Session 간 권한 및 데이터 격리 | PASS (Automated) | `test_session_attachment_enforces_tenant_isolation_even_for_admin` + `dynamic_discovery.py` JSON-body guard |
| 15 | Native DTA Settings Window | CI Build + PO UAT (Windows WebView2) | `async fn hdai_open_model_settings`, `unminimize()`, `hdai:model-settings-closed`, `capabilities/default.json` |
| 16 | Vision 독립 Routing 및 실제 전달 | PASS (Automated) + PO UAT (Closed-net Vision model) | `test_b01_s04_native_hf01_vision.py` (4/4), `test_dynamic_dta_vision_probe_ready_and_unassigned` (2/2) |
| 17 | Safe Response 전환 시 Reasoning 혼입 없음 | PASS (Automated) + PO UAT | `test_think_tag_stream_splitter_prevents_reasoning_leakage`, `SAFE_RESPOND` `effective_effort="off"` + dangling `tool_calls` closed |
| 18 | Timeout 및 Budget Exhaustion 정상 종료 | PASS (Automated) | `test_validator_winds_down_call_tools_to_safe_respond_before_timeout`, `test_validator_allows_bounded_safe_respond_on_step_budget_with_evidence` |
| 19 | Compact Tool Timeline | PASS (Automated) + PO UAT | `timeline.test.mjs` (3/3), `ToolTimelineAccordion` + transparent CSS |
| 20 | Workspace Indexing 구간별 측정 | PASS (Measured) | 8-stage BEFORE vs AFTER benchmark recorded in `01_UAT_FINDING_MATRIX_AND_ROOT_CAUSE.md` |
| 21 | Web / Native HostAdapter Regression | PASS (Automated) | `host-adapter.test.mjs` GR-03 static guard + contract tests (2/2) |
| 22 | Runtime Bootstrap Compatibility | PASS (Automated) | `hdai.cli check-contract` PASS (`contract_version: 1.0`) |
| 23 | Upstream Pin Replacement | PASS (Automated) | `test_upstream_compatibility.py` (13/13) + `assemble_b01.sh` exact 40-char SHA export |
| 24 | Windows Native Portable 재조립 | PASS | `HDAI-B0.1-win-x64.zip` (`184,363,343` bytes, `HDAI.exe` 8.09 MB bundled, SHA256 `7d62c8204c11594a5f301eb384a5d8a8b8f5426faf1c37724899148ad61cadfa`) |

> **macOS ARM64 Native Binary Status**: `cargo`/`rustc` is not installed on the current Mac mini host; macOS ARM64 Tauri native binary (`hdai-desktop`) was NOT rebuilt in this pass and is explicitly marked **UNVERIFIED / NOT REBUILT** (Windows x64 `HDAI.exe` is built & tested via GitHub Actions `s04-native-windows.yml`).
