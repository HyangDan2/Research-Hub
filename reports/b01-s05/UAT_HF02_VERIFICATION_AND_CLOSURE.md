# D-03 — UAT HF02 Verification & Engineering Closure (Rev.04 — CLOSE-03)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-03 — REV.01 FINAL`
- **Candidate**: `b01-s05-native-uat-hf02-qa4` (Prerelease, Target `AGPilot0017@b7f57727ba5ad0634845c5def5371f4c9daa20f3`)
- **Engineering Disposition**: **ENGINEERING COMPLETE / PACKAGE VERIFIED / macOS PRODUCT TESTED / WINDOWS GUI & LIVE PROVIDER PO UAT REQUIRED**
- **Independent QA**: **PENDING (Muse Single Diff-focused Audit)**
- **Main Merge / Production Deployment**: **HOLD (Human PO Decision)**
- **External Provider Calls**: **0**

## 1. SHA Record (separated per WO §1.1)

| Component | QA3 Diff Baseline | Actual Working HEAD | Engineering Final | Final Package Pin |
|---|---|---|---|---|
| AGCore | `6a5369a0dc1b` | `1fdcae1649e6` | `a9a3216f5368d10124a0252f9bcf9381f469c97e` | `a9a3216f5368…` |
| Frontend | `8497c21c3863` | `8497c21c3863` | `5ab538048ba6232f685a488d295db548572f9666` | `5ab538048ba6…` |
| Desktop | `b75508d204fe` | `b75508d204fe` | `b7f57727ba5ad0634845c5def5371f4c9daa20f3` | `b7f57727ba5a…` (`HDAI.exe` = QA3 `9a9ed274…`) |
| AGTools / DTA / Gateway | `33561cd` / `ed8dfdc` / `31b9de9` | 동일 | 변경 없음 | 동일 |

AGCore CLOSE-03 커밋: `472c81a` FIX-07 · `f74e98d` FIX-08 · `332fd2d` FIX-09 · `43890a9` FIX-10 · `eec9778` FIX-11 · `2892fec` FIX-11 coverage · `43ece31` FIX-11 single-flight probe · `a9a3216` FIX-11 registered count.
FE CLOSE-03 커밋: `3f8f5c3` FIX-07 · `8e97835` FIX-09 · `98a6e6f` FIX-10 · `a8130f9` FIX-07 cursor · `5ab5380` FIX-11 UI.

## 2. Regression

| Suite | QA3 Baseline | Final | 판정 |
|---|---|---|---|
| AGCore 전체 `pytest` | 78 failed / 1,029 passed / 63 errors (사전 실패 141 ids) | 76 failed / 1,061 passed / 176 skipped / 63 errors | **신규 실패 0**, 사전 실패 2건 해소 (`test_watcher_and_opening_scan_do_not_race` 포함). 남은 실패는 모두 QA3 이전부터 존재 |
| AGCore CLOSE-03 (`test_b01_s05_uat_hf02_close03.py` 20 + `_fix11.py` 10) | — | **30/30 PASS** (JUnit SHA-256 `baf87591…de0e`), FIX-11 테스트 6회 반복 안정 | PASS |
| Workspace Suites | — | 전체 PASS (사전 실패 1건 해소) | PASS |
| FE `tsc -b` | clean | clean | PASS |
| FE Node Tests | QA3 worktree(`8497c21`) 결과와 파일별 동일 | 동일 + 신규 PASS: agent-client 10/1(기준 9/1), close03-authoring-isolation 2/0, close03-workspace-progress 4/0, r2-integration 18/3(기준 동일) | 신규 실패 0 |

사전 존재 실패(변경 없음): FE agent-client "deferred polling" 1건.

## 3. Final Product Gate (G01 ~ G15)

Evidence Level: SOURCE VERIFIED / UNIT TESTED / API·SSE INTEGRATION TESTED / ACTUAL PRODUCT TESTED / PACKAGE VERIFIED / LIVE PROVIDER VERIFIED / PO VERIFIED / NOT RUN / DEFERRED / BLOCKED. "Scripted model"은 실제 AgentRunner·Registry·ApprovalAuthority·Ledger를 쓰되 모델 응답만 고정한 통합 테스트이며 Live Provider PASS가 아니다.

| Gate | Scenario | 달성 Evidence Level | 미달 / 이관 | 결과 |
|---|---|---|---|---|
| **G01** | 기존 Native IPC PASS 보존 | PACKAGE VERIFIED (`HDAI.exe` = QA3 `9a9ed274…`, `src-tauri` diff 0, ACL Markers 동일) · QA3 PO VERIFIED (관찰 범위) | Windows GUI on qa4 → PO | **PASS (Package)** / PO VERIFICATION REQUIRED |
| **G02** | SSE Approval Card 및 승인 후 파일 생성 | API·SSE INTEGRATION TESTED — 실제 AGCore SSE 바이트(run→pause→approve→replay→write→completed)를 FE `agentClient` 파서에 그대로 투입 (`test_fix07_actual_backend_sse_approval_roundtrip_and_fe_parser_contract`, FE `agcore-sse-contract` harness) | Live 모델 + Windows GUI → PO | **PASS (API/SSE)** / LIVE PROVIDER NOT RUN |
| **G03** | 거부·만료·재접속 이후 정상 사용 | API·SSE INTEGRATION TESTED (만료 승인 0 Write, 다른 사용자 차단, 중복 승인 409, 이른 재접속이 재개 이벤트 수신) · UNIT TESTED (FE 응답 유실 → 권위 상태 조회, 복원 Card 동일 Binding) | 새로고침 GUI → PO | **PASS (API/SSE)** / PO UAT |
| **G04** | Evidence Restore 반복 없는 대형 결과 | UNIT TESTED (다중 페이지 복원이 중간 Tool Call 후 유지, 동일 범위 `already_in_context`, 3회 초과 `no_progress`, 압박 시 오래된 원본부터 Offload + `next_offset` 유지, 잘못된 Receipt 구체 사유) | Live 대형 결과 → PO | **PASS (Unit)** / LIVE PROVIDER NOT RUN |
| **G05** | Direct Exposure / Discovery 공통 도구 실행 | API INTEGRATION TESTED (Workspace/Non-workspace 공통 Capability 동일, 차이는 `requires_workspace_context`뿐; 25% 초과 시 Discovery 전환 기록 후 실제 실행; 강제 Discovery 모드 유지; 8,000 고정 상한 제거) | 실제 Provider Catalogue → PO | **PASS (API)** / LIVE PROVIDER NOT RUN |
| **G06** | Non-workspace Attachment 읽기 및 Evidence | UNIT TESTED (Owner/Conversation/Hash 검증으로 Workspace Binding 없이 저장·복원, Workspace 권한 확대 없음) · QA3 macOS 58/58 Attachment 경로 보존 | Windows Native Attachment → PO | **PASS (Unit)** / PO UAT |
| **G07** | Skill Autonomous 작성 및 승인 후 저장 | API INTEGRATION TESTED (scripted model): 무효 초안 → Preflight 거부(승인 요청 없음, 효과 없음) → 수정 → 승인 → 저장 → Read-back 본문+Hash 검증 → Run Delivered | Live 모델 행동 → PO | **PASS (Scripted)** / LIVE PROVIDER NOT RUN |
| **G08** | 별도 승인 후 Agent 활성화 및 재사용 | API INTEGRATION TESTED (scripted model): `project.item_activate` 별도 승인, 오래된 Hash 거부, Learning Candidate 거부, 활성화 Read-back, **재시작 후** 새 Runtime에서 재사용 | Live → PO | **PASS (Scripted)** / LIVE PROVIDER NOT RUN |
| **G09** | Memory / Workflow Autonomous Authoring | API INTEGRATION TESTED (scripted model): Memory·Workflow 승인 저장, Secret 차단, Workspace 미연결 시 사유 안내 | Live → PO | **PASS (Scripted)** / LIVE PROVIDER NOT RUN |
| **G10** | 색인 중 채팅 및 Foreground 파일 작업 | **ACTUAL PRODUCT TESTED** (macOS 패키지, 실제 Supervisor·Shell Proxy·HTTP: 4,800 파일 Scan 중 Write 97/97 성공·누락 0, Shell Health p95 0.0032 s, Root Listing p95 0.0058 s; In-app Browser에서 실제 UI로 연결 → Composer 활성 유지, Explorer 즉시 표시) · API INTEGRATION TESTED (Scan이 Gate된 상태에서 Agent Run이 `workspace.read_file`로 미스캔 파일 읽기 성공) | Windows GUI·NTFS → PO | **PASS (macOS Product)** / PO UAT (Windows) |
| **G11** | Admission 및 Incremental Index 성능 | **ACTUAL PRODUCT TESTED** (macOS 패키지 HTTP Admission 0.0052~0.006 s, 4,800 파일, 3회) · Fixture 측정 (§4) | Windows·네트워크 드라이브 실측 → PO. Throughput 최적화 DEFERRED (PO 승인 필요) | **PASS (p95 < 1 s, macOS/Fixture 실측)** / Windows NOT RUN |
| **G12** | FIX-06 Recovery 보존 | UNIT TESTED (`test_b01_s05_uat_hf02.py` 13/13 PASS 포함 `test_fix06_recoverable_tool_arg_error_recovers_and_identical_repeat_stops`; Preflight 거부는 기존 Recovery 경로로 처리. 참고: `test_r2_canvas_correction.py`의 Canvas cfix 실패 10건은 QA3 이전부터 존재, 변경 없음) | Live → PO | **PASS (Unit)** |
| **G13** | HF01 PO PASS 보존 | ACTUAL PRODUCT TESTED (macOS 패키지 `smoke_b01.py` **58/58**, QA3와 동일 항목) · Server 패키지 AGCore 기동: health 200, 비인증 Run/Workspace 401, 정상 종료 (QA3 Server와 동일 결과) | Windows → PO | **PASS (macOS/Server)** / PO UAT |
| **G14** | Background Scan / Write Race 및 취소 안전성 | UNIT TESTED (Lock 비보유 Scan, Foreground Write 우선, Close 후 늦은 Commit 0, Workspace당 Scan 1개, 재시작 Reconciliation, Exclude 게이트, Single-flight Probe, Quota는 partial 표시) · ACTUAL PRODUCT TESTED (Scan 중 Close → `cancelled`, 종료 후 Commit 증가 0; Scan+Write 후 `files_total` = 4,800 + 97 정확) | — | **PASS** |
| **G15** | QA4 최종 패키지 신규 AGCore / FE 자산 정합성 | PACKAGE VERIFIED (`verify_pkgs.py` **ALL_OK**: 5개 아카이브 Component SHA = Pin, AGCore·AGTools 트리 = `git archive`, FE dist = `5ab5380` 빌드, FIX Marker 존재, Win `HDAI.exe` = QA3 Binary, Server Base Path `/admin/hd2ai-beta/`) | — | **PASS** |

**Live Provider**: 전 Gate NOT RUN (승인된 실 Provider 호출 없음). **PO VERIFIED**: qa4 기준 없음 (G01은 QA3 관찰 범위).

## 4. Performance (WO §7 — 실측 / Fixture 구분)

조건: macOS ARM64, 로컬 APFS SSD, `.md` 텍스트 490 B/파일, Embedding 없음(Metadata Scan), 네트워크 없음, Python 3.12.16, AGCore `a9a3216`. Admission p95는 20회 반복. 네트워크 드라이브·Windows NTFS/Defender 조건은 **미측정**.

| 측정 | QA3 Baseline (blocking) | QA4 Fixture | QA4 macOS Product (HTTP) |
|---|---|---|---|
| Admission 100 / 1,000 / 10,000 파일 | 0.23 / 2.38 / 24.58 s (Scan 완료까지 응답 없음) | p95 0.0078 s / p95 0.0098 s / 0.0039 s | 4,800 파일 0.0052 s |
| 첫 파일 표시 (10,000) | 24.58 s | 0.188 s | Explorer 즉시 (UI 확인) |
| Metadata Scan 처리량 | ~407 files/s (blocking) | 324~371 files/s (10,000: 29.8 s) | 4,800 파일 31.8 s (색인 병행) |
| Scan 중 미스캔 파일 직접 읽기 p95 | Scan 종료까지 대기 | 0.029 s | — |
| Scan 중 Foreground Write p95 | Scan 종료까지 대기 | 0.0096 s (200회, 누락 0) | 0.463 s (97회, 누락 0) |
| Scan 중 Lock 대기 p95 / max | Scan 전체 | 0.072 s / 0.108 s | — |
| 채팅·Session 응답성 (Shell Health p95) | Scan 종료까지 대기 | — | 0.0032 s |
| Warm Reopen Admission / Scan (10,000) | — | 0.0019 s / 0.64 s | — |
| Warm Resync (10,000, 변경 0) | 0.075 s | 0.49 s | — |
| Incremental Resync (1% 변경) | 0.45 s, 100 재처리 | 0.85 s, **변경 100개만 재처리** (9,900 unchanged) | — |
| 전체 재귀 Listing p95 (10,000, Scan 중) | — | 3.0 s | Root Listing 0.0058 s |

판정: 로컬 정상 폴더 연결 **p95 < 1 s 목표는 실측(Fixture 20회 + 제품 HTTP)으로 충족**. Background Resync·Incremental은 Baseline보다 느리지만(Batch Commit 비용) 사용자를 차단하지 않음. 10,000 파일 **전체 재귀 Listing**은 Scan 중 3.0 s로 느림 (UI Explorer는 폴더 단위 Listing을 사용하여 영향 없음, 제품에서 0.0058 s). Throughput 개선은 WO §7.2 Deferrable 항목으로 남기며 **PO 서면 승인 필요**.

## 5. Packages (Final, rebuilt once on final pins)

| Package | SHA-256 | Bytes | Status |
|---|---|---|---|
| `HDAI-B0.1-win-x64.zip` | `ecbc5513d74df4d087f43215f5b0244313a4ae8c6de6448a804cf7037e6da1eb` | 184,663,375 | PACKAGE VERIFIED · `HDAI.exe` = QA3 Binary · Windows GUI PO UAT REQUIRED |
| `HDAI-B0.1-macos-arm64.zip` | `e3943006de894cf3b3c6c63391061055f252ff00d1970c06c63932186ef554e5` | 191,938,069 | PACKAGE VERIFIED · ACTUAL PRODUCT TESTED (smoke 58/58, FIX-11 E2E 13/13, UI) |
| `HDAI-B0.1-linux-x64.zip` | `255933c152847f2e0ea4090914d6dcbb597fa2ac96d2964dbde9d0884be553c1` | 226,093,837 | PACKAGE VERIFIED · Runtime BLOCKED (Host 없음) |
| `HDAI-B0.1-linux-arm64.zip` | `737c7f65c0ff09cedc8edca03a8183410c113e2bff457cb7d8dafd0ea71eb328` | 214,894,049 | PACKAGE VERIFIED · Runtime BLOCKED (Host 없음) |
| `HD2AI-Server-B01-S05-NATIVE-UAT-HF02-QA4.tar.gz` | `708347de534ba0abf574c0fde4ee8d4fc8db0a4844dba0283d397a661eb551a7` | 10,534,912 | PACKAGE VERIFIED · AGCore 기동 health/auth 확인 |
| `component-pins.json` | `639d2eaec53e20479600d5e874e617c4dd5b0e760fdfd76129e5ae8b7b50efe6` | 3,906 | SSoT = Release = Server tar 내부 동일 |

Server tar는 QA3 방식 재현: AGCore `git archive a9a3216`, AGTools·Gateway는 QA3와 동일 트리, FE는 `5ab5380`를 `VITE_BASE_PATH=/admin/hd2ai-beta/`로 빌드.

## 6. Deferred vs Environment Constraint

| 항목 | 분류 | 비고 |
|---|---|---|
| Windows GUI (G01·G02·G03·G06·G10·G13) | 환경 제약 | macOS Host; PO UAT Checklist로 이관 |
| Live Provider (G02·G04·G05·G07~G09·G12) | 환경 제약 / 승인 범위 | 실 Provider 호출 0; PO 폐쇄망 UAT |
| Windows NTFS / 네트워크 드라이브 성능 | 환경 제약 | PO UAT에서 체감·수치 확인 |
| Linux 패키지 Runtime | 환경 제약 | Package Verified만 |
| OS Event Watcher / Scan Cursor Resume / Throughput 최적화 | **DEFERRED — PO 서면 승인 필요** | 필수 Gate 영향 없음 |

## 7. Final Engineering Statement

FIX-07~11 Mandatory Cut-line을 구현하고 단위·API/SSE·macOS 제품 수준으로 검증했다. 미해소 P0/P1 결함은 Engineering 범위에서 0건이다. 미검증 필수 항목은 Windows GUI와 Live Provider로 한정되며 PO UAT Checklist에 이관했다. 본 판정은 Muse 감사·PO 승인·Main Merge·Production 승인과 동일하지 않다.

---

## 이전 개정 기록 (Rev.03 — CLOSE-02 + FIX-06, `qa3`)

## D-03 — UAT HF02 Verification & Engineering Closure (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Assembly SHA**: `b75508d204fe3e5a74e52330b1632c3cfcaac773`
- **Disposition**: **WINDOWS BINARY BUILT / PACKAGE VERIFIED / WINDOWS GUI & LIVE PROVIDER PO UAT REQUIRED**
- **Independent QA**: **PENDING (Muse Diff-Focused Audit)**
- **Main Merge / Production Deployment**: **HOLD (Human PO Decision)**

### 1. Windows Native Build & Binary Provenance (FIX-01)

- **Workflow**: `s04-native-windows.yml` (unmodified, Run `49527088149` on `windows-latest`)
- **Source SHA**: `77fbf82414fded205e73b2f5fb25df0d539fcd8e` (`AGPilot0017 @ fix/b01-s05-agentic-uat-hf02`)
- **Compiled Binary**: `HDAI.exe` (`8,398,848` bytes, SHA-256 `9a9ed274c5b6083ad669e90ac31643f28f7c50d37a13ef5c50375dc68888a693`)
- **CI Tests on Windows**: Rust **9/9 PASS** + Python Bootstrap Contract & UCT (incl. `UCT07` ACL drift guard) **19/19 PASS**
- **Embedded Markers Verified Inside Packaged `HDAI-B0.1-win-x64.zip`**: `allow-hdai-pick-folder`, `allow-hdai-pick-files`, `allow-hdai-read-staged-file-chunk`, `hdai_pick_folder`, `hdai_pick_files`, `hdai_read_staged_file_chunk`, `hdai_release_staged_file`, `http://localhost:*`, `http://127.0.0.1:*`.
- **Honest Boundary**: Engineering host is macOS ARM64 with no live Windows WebView2 GUI; therefore FIX-01 is **`WINDOWS BINARY BUILT` / `PACKAGE VERIFIED` / `IPC RUNTIME NOT VERIFIED` / `PO VERIFICATION REQUIRED`** (NOT declared live-GUI closed until PO runs `HDAI.exe` on Windows).

### 2. Actual Product Acceptance Gate Matrix (G01 ~ G14)

| Gate | Scenario | Evidence Level | Result |
|---|---|---|---|
| **G01** | Native Folder 연결 (`hdai_pick_folder` ACL) | `WINDOWS BINARY BUILT` + `PACKAGE VERIFIED` (`allow-hdai-pick-folder` in EXE) | `PO VERIFICATION REQUIRED` (Windows GUI) |
| **G02** | Native File Attachment (1 MiB chunked, zero Base64) | `WINDOWS BINARY BUILT` (Rust 9/9 PASS) + `PACKAGE VERIFIED` | `PO VERIFICATION REQUIRED` (Windows GUI) |
| **G03** | Workspace Write + Approval Card | `SOURCE / UNIT TEST` (AGCore 60/60) + `PACKAGE VERIFIED` (Frontend Build) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G04** | Non-workspace Session Attachment Read | `ACTUAL PACKAGE TEST` (macOS 58/58) + `SOURCE / UNIT TEST` | `PASS (Fixture/macOS)` / `PO UAT REQUIRED (Windows)` |
| **G05** | Tool Parity (Provider-bound Catalogue Diff) | `SOURCE / UNIT TEST` (`test_close02_workspace_capability_parity...`) | `PASS` |
| **G06** | Constraint Failure Diagnostics & FIX-06 Recovery | `SOURCE / UNIT TEST` (AGCore 60/60: malformed JSON -> `RECOVER_TOOL_ARGS` -> approval -> save; identical repeat -> `retry_loop_prevented`) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G07** | `Hello! -> Yay!` Draft Authoring (Approval + Read-back) | `SOURCE / UNIT TEST` (`test_close02_hello_yay_skill_authoring_e2e...`) | `PASS (Fixture)` / `LIVE PROVIDER NOT VERIFIED` |
| **G08** | Skill Separate Activation (Content-Hash Bound) | `SOURCE / UNIT TEST` (stale hash blocked, exact hash activates) | `PASS (Fixture)` / `PO UAT REQUIRED (Live)` |
| **G09** | Skill Reuse After Restart | `SOURCE / UNIT TEST` (fresh `ProjectCustomizations` reload PASS) | `PASS (Fixture)` / `LIVE PROVIDER NOT VERIFIED` |
| **G10** | Approval Refresh / Reconnect Restore | `SOURCE / UNIT TEST` (`GET /runs/{id}.pending_approval`) + Frontend Build | `PASS (API/Build)` / `PO UAT REQUIRED (GUI)` |
| **G11** | Approval Reject / Expire | `SOURCE / UNIT TEST` (0 files written, thread continues) | `PASS (Fixture)` |
| **G12** | Multiple Write Approval | `SOURCE / UNIT TEST` (`test_b01_s04_control.py` 3-write batch) | `PASS (Fixture)` |
| **G13** | Memory / Workflow Managed Save | `SOURCE / UNIT TEST` (AGCore 60/60, `approval_required=True`, `context_inputs`) | `PASS (Fixture)` |
| **G14** | HF01 Preservation | `ACTUAL RUNTIME TESTED` (macOS 58/58, Server 6/6, AGCore 60/60) | `PASS` |

### 3. Package Manifest & Raw Evidence

| Package | SHA-256 | Bytes | Status |
|---|---|---|---|
| `HDAI-B0.1-win-x64.zip` | `a38753e8964d06f071332ba77cc34ca5a63074d7ce02a99b45a14e122633a18e` | 181,787,263 | `WINDOWS BINARY BUILT` / `PACKAGE VERIFIED` / `PO VERIFICATION REQUIRED` |
| `HDAI-B0.1-macos-arm64.zip` | `3c1a191119132212a612a4f3f710897c597179e7aabb4513005cd0057426c25f` | 188,999,071 | `PACKAGE VERIFIED` / `ACTUAL RUNTIME TESTED` (58/58 PASS, `11ce5d56...`) |
| `HDAI-B0.1-linux-x64.zip` | `2ded0e8e3cbffa33c08288967ce0db0f49e12cf3646a3af1b326a419ffe05767` | 223,155,909 | `PACKAGE VERIFIED` / `BLOCKED` |
| `HDAI-B0.1-linux-arm64.zip` | `0d9e714b0b35c17b64ee3c70a6ed9ae338d6690e4bd4048f6863aa28e4c4f74f` | 211,954,761 | `PACKAGE VERIFIED` / `BLOCKED` |
| `HD2AI-Server-B01-S05-NATIVE-UAT-HF02.tar.gz` | `40d5a8e6eabd8b022d701000d1134d09b6d0cfb910c0a8e7a68550e89c68238f` | 10,459,412 | `PACKAGE VERIFIED` / `ACTUAL RUNTIME TESTED` (6/6 PASS, `6eb545ea...`) |

- **AGCore JUnit XML**: `cdacf9b019bbdc90402d777235e8bab0f23acb8ffe5b987170c7fd0d8e041730` (**60/60 PASS**, 0 failures)
- **SSoT/Release/Archive `component-pins.json`**: `8dcb46a4c2deaa525fa57d7d83b3b7ad8ff0a099aa11c81155cc742a4907e02b` (byte-identical)
- **External Provider Calls**: `0` (`LIVE PROVIDER VERIFIED: NOT VERIFIED`)
