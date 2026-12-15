# D-03 — UAT HF02 Verification & Engineering Closure (Rev.05 — CLOSE-04 Residual Risk Audit)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-04 — REV.00` (Residual Risk Audit & Conditional Correction)
- **Audit Baseline**: AGCore `a9a3216f5368d10124a0252f9bcf9381f469c97e` · FE `5ab538048ba6232f685a488d295db548572f9666` · Desktop `b7f57727ba5ad0634845c5def5371f4c9daa20f3` · Research-Hub `c930e5b` (branch `fix/b01-s05-agentic-uat-hf02`)
- **Candidate Decision**: **Case B** — F01·F02·F03 각각 QA4에서 재현된 실제 결함 → 최소 수정 후 단일 Prerelease `b01-s05-native-uat-hf02-qa5` (Target `AGPilot0017@482df4211dbd14fdbdaac6ef518bcb900fc11dfa`). QA1~QA4 및 기존 증적 불변.
- **Engineering Disposition**: **AUDIT FIXES COMPLETE / PACKAGE VERIFIED / macOS PRODUCT TESTED / WINDOWS GUI & LIVE PROVIDER PO UAT REQUIRED**
- **Independent QA**: **PENDING (Muse Diff Audit QA4 → QA5)** — 본 문서는 Claude **자기 감사(Self-audit)** 결과이며 독립 QA가 아님.
- **Main Merge / Production Deployment / S05 Final Acceptance**: **HOLD (Human PO Decision)**
- **External Provider Calls**: **0** (모든 재현·검증은 Scripted Gateway Fixture)

## 1. Finding Verdicts

| Finding | 판정 | 재현 증거 (QA4 `a9a3216` 코드에서 실행) |
|---|---|---|
| **F01** Evidence Restore Progress Guard | **CONFIRMED DEFECT** | (a) Compaction이 Provider Prompt에서 제거한 복원 Slice를 다시 요청하면 `already_in_context`로 거부되어 내용 복구 불가. (b) 같은 범위 반복 요청이 상한 없이 `already_in_context` 응답을 반복. (c) Offset/Limit을 조금씩 바꾼 하위 범위가 이미 Prompt에 있는 텍스트를 5회 재전송. (d) (a)~(c) 수정 시 경계된 `no_progress` 한 번이 이후 페이지 성공에도 Run 전체를 `tool_failed_unrecovered`로 실패시킴 (Delivery Gate) |
| **F02** Provider Contract & Discovery Guardrail | **CONFIRMED DEFECT** | (a) Direct 모드에서 시작한 Run의 ConstraintSpec에 `catalog.discover`가 없어, 25% 기준 자동 Fallback 후 Validator가 `permission_violation`으로 거부·Run 종료 (CLOSE-03 FIX-09 테스트는 `runtime.execute` 직접 호출이라 미검출). (b) Discovery로 적재된 Schema 누적 시 최종 요청이 입력 계약을 초과해 전송됨 (예산 9,000 tokens에서 9,336 → 17,837 tokens). (c) 계약 위반 시 정확한 진단 없이 `internal_error`. Usage 미반환 정산은 **ALREADY PROTECTED** (FIX-09 추정치에 Schema 포함, close03 테스트) |
| **F03** Activation Approval Integrity | **CONFIRMED DEFECT (P1)** | (a) **P1**: Draft 저장과 같은 Run에서 활성화 승인 대기 중 `references/injected.md` 추가 → 승인 → **사람이 보지 않은 파일이 포함된 채 활성화됨** (`active_with_unapproved_file=True`). 승인은 `SKILL.md` 해시만 묶었고 Card에도 SKILL.md만 표시. (b) 기존 Reference 파일 변경 경합은 Run Revision Pin이 우연히 차단했으나 일반 오류(`side_effect_outcome_unconfirmed`)로 끝나 새 승인 흐름 없음. (c) 기능 결함: Run 시작 전에 저장된 Draft(Skill·Workflow)는 Agent가 갱신·활성화할 수 없음 — 관리 파일 Readback이 Run Evidence Pin에 걸려 `side_effect_outcome_unconfirmed`. Workflow는 단일 파일이라 승인 해시가 전체 내용을 묶음(경합 측면 ALREADY PROTECTED), 단 (c)는 동일하게 해당 |

## 2. Root Cause & Minimum Change (AGCore `e2e011cb7fd7e0955b5f59be9146802ba27a1ef4`, 1 commit)

| Finding | Root Cause | 변경 (기존 계약 재사용, 신규 엔진 없음) |
|---|---|---|
| F01 | `_guard_progress`가 "보유 여부"를 대화 메시지 기준으로 판단 — 실제 Provider Prompt(투영·Compaction·Overflow 이후)와 불일치. 하위/이동 범위 미판정, 보유 반복 상한 없음 | `graph.py`: 최종 `pruned_msgs`에서 텍스트가 실린 복원 호출을 `context_report.evidence_prompt.restore_calls_in_prompt`에 기록. `tool_evidence.py`: 그 기록으로 보유 판정, 포함(커버) 범위도 보유로 간주, 보유 반복은 `MAX_SAME_RANGE_RESTORES` 초과 시 `evidence_restore_no_progress` (기존 복구 사이클 내, retryable). `delivery_gate.py`: 그 거부가 이미 Prompt에 있거나 같은 Reference의 이후 페이지가 성공한 경우만 회복으로 인정 (부정 테스트 포함). Pagination 유지, 강제 Tool Call 없음 |
| F02 | 실행 권한 집합(ConstraintSpec)이 Run 시작 시 Direct 노출 기준으로 고정. 최종 요청 크기 검사가 Schema 적재 이후에 없음 | `omni_tools.py`: `tool_names()`가 자동 Fallback 가능 시 `catalog.discover`를 권한 집합에 포함 (노출·실행은 Discovery 활성 시에만). `graph.py`: 최종 요청(Prompt + 모델에 보이는 모든 Schema)을 확정 입력 계약과 비교 → 초과 시 메시지만 재압축(System·현재 사용자 메시지 보존), Tool은 제거하지 않음 → 불가 시 `provider_contract_unsatisfiable` (Schema 수·토큰·Prompt 토큰·계약 값을 명시, 미전송). Gateway 계약이 `max_tools`를 선언하면 동일 처리 (현재 선언 없음, 임의 한도 없음). `langgraph_r1.py`: 해당 코드를 `internal_error` 대신 그대로 보고. Direct 기본값·25% 기준·기록 사유 유지, 예산 증액 없음 |
| F03 | 활성화 승인이 `expected_content_hash`(SKILL.md)만 Binding. 관리 Authoring이 Run Evidence Pin을 그대로 적용받음 | `runner.py`: 승인 Card 생성 시 서버가 `checksum_files(활성화될 전체 파일)`을 `ApprovalPause.content_checksum`에 기록, Card에 모든 파일과 체크섬 표시, 승인 시 Runtime에 전달. `project.set_item_enabled(expected_active_checksum=…)`: Workspace Lock 아래 재계산·불일치 시 `activation_content_changed` (미적용). `managed_authoring.py`: Binding 없는 활성화는 Fail-closed(`activation_binding_missing`), 불일치 시 현재 체크섬과 함께 회복 가능한 거부 → Agent가 `configuration_checksum`으로 새 승인 요청 → 사람이 새 내용 승인. 관리 `.agcore` 제어 파일 읽기/쓰기는 Run Evidence Pin 대상 제외 (해시·체크섬 Binding이 대신 보장). `omni_tools.py`: Builtin이 `effect=not_applied`로 거부하면 실패로 기록(`unconfirmed` 아님). Learning Candidate 경계 우선 유지. 사용자 직접 저장·Manager 수동 활성화 강제 없음, 승인 우회 없음 |

변경 파일: `app/library/managed_authoring.py`, `app/library/project.py`, `app/runtime/delivery_gate.py`, `app/runtime/graph.py`, `app/runtime/langgraph_r1.py`, `app/runtime/runner.py`, `app/runtime/tool_evidence.py`, `app/workflow/omni_tools.py`, `app/workflow/registry.py` (+290/−29) · 신규 테스트 `tests/test_b01_s05_uat_hf02_close04.py` (13).
Freeze 대상(Native IPC/Rust, Non-blocking Admission, Approval Lifecycle, Authoring 구조, AgentRunner 흐름, UnifiedToolRegistry, Recovery Cycle, Gateway/AGTools/DTA/MCPilot) 구조 변경 없음 — Runner/OmniToolRuntime에는 결함 증거가 있는 지점에만 필드·분기 추가.

## 3. Before / After Tests

| Suite | QA4 `a9a3216` | QA5 `e2e011c` |
|---|---|---|
| CLOSE-04 (`test_b01_s05_uat_hf02_close04.py`, 13) | **12 FAIL / 1 PASS** (PASS = `test_f02_normal_provider_keeps_direct_exposure`, 보존 확인용) | **13/13 PASS** (JUnit SHA-256 `324fb677c3b82b88b2ac46343e2400424d422271b653e70107790f836c49be94`) |
| CLOSE-03 (20 + `_fix11` 10) | 30/30 | **30/30 PASS** |
| HF02 (`test_b01_s05_uat_hf02.py`) | 13/13 | **13/13 PASS** |
| AGCore 전체 `pytest` | 76 F / 1,061 P / 176 S / 63 E | 76 F / 1,073 P / 176 S / 63 E — **QA3 기준 141 ids 대비 신규 실패 0** (중간 1건 `test_fix10_learning_candidate…` 회귀를 발견해 Learning 경계 순서 복원 후 0). 기존 실패 테스트 삭제·조건 완화 없음 |
| FE | 변경 없음 | 변경 없음 (`5ab5380`) |

## 4. Packages (`b01-s05-native-uat-hf02-qa5`, 1회 빌드)

| Package | SHA-256 | Bytes | Status |
|---|---|---|---|
| `HDAI-B0.1-win-x64.zip` | `da9f5710f13532ab86b466de2dd4159d65ce3bbc865017e90bffff36caa205e7` | 184,681,305 | `PACKAGE VERIFIED` / `HDAI.exe` = QA3 `9a9ed274…` (src-tauri diff 0) / `WINDOWS GUI PO UAT REQUIRED` |
| `HDAI-B0.1-macos-arm64.zip` | `31b975c203d9e8f33551a4150b22153a6de0a3ad3f32eee2410012cef688d68d` | 191,955,968 | `PACKAGE VERIFIED` / `ACTUAL PRODUCT TESTED` (smoke 58/58, FIX-11 product E2E 13/13) |
| `HDAI-B0.1-linux-x64.zip` | `ad4b2060b90c492526510d0d32e4b35ba17daeda4969c11e2ac0bf138522767d` | 226,111,832 | `PACKAGE VERIFIED` / `BLOCKED` (no host) |
| `HDAI-B0.1-linux-arm64.zip` | `5b8d5392b1f8a49b228a113a46a51aaf16ad2c084852699642f7b43ec584d9fb` | 214,911,994 | `PACKAGE VERIFIED` / `BLOCKED` (no host) |
| `HD2AI-Server-B01-S05-NATIVE-UAT-HF02-QA5.tar.gz` | `cc5bf4110ea17308539e3a8276a7f172355e4653acce90304291b349ccc7ee78` | 10,541,990 | `PACKAGE VERIFIED` / AGCore startup (health 200, 미인증 401, 정상 종료) |

- `verify_pkgs` **ALL_OK** (Component SHA = Pins, AGCore/AGTools Tree = `git archive`, FE dist = `5ab5380`, CLOSE-04 코드 포함 확인). `component-pins.json` SHA-256 `d2649adc77d04b23082c76263d5bf7d66a2bbcdb1056425a9cef623947fb258b` — SSoT = Release = Server tar 내부 동일. 다운로드 재검증 OK.

## 5. Residual Risks & Not Verified

- **미검증 (환경 제약)**: Windows GUI 실기, Live Provider — PO UAT Checklist (qa5) G12~G14로 이관. Fixture PASS를 실기 PASS로 확대하지 않음.
- F02: Provider가 Tool 수 한도를 계약으로 선언하지 않음 → 선언되면 적용되나 현재는 입력 토큰 계약만 강제. 토큰은 추정치(Tokenizer)이므로 실제 Provider 계산과 소폭 차이 가능.
- F02: Discovery로 Schema를 계속 적재하는 Run은 이제 계약 초과 대신 `provider_contract_unsatisfiable`로 명시 종료 — 실 Provider에서 빈도는 미측정.
- F03: 다른 Run/사용자가 승인 대기 중 파일을 바꾸면 활성화가 거부되고 재승인이 필요 (의도된 동작). 승인 Card 미리보기는 파일이 많으면 길어짐 (Redaction 동일 적용).
- 관리 `.agcore` 제어 파일은 Run Evidence Pin에서 제외됨 — 해당 파일 변경은 해시/체크섬 Binding으로만 보호 (Evidence 인용 대상 아님).
- Deferred (미착수): F04, F05, OS Event Watcher, Scan Cursor Resume, 신규 RAG/Runtime.

## 6. Final Statement

최종 UAT 후보는 **`b01-s05-native-uat-hf02-qa5`** (Desktop `482df421`, AGCore `e2e011cb`, FE `5ab53804`). 본 결과는 Claude 자기 감사이며 독립 QA 완료가 아님. Main Merge / Production Deployment / S05 Final Acceptance는 Human PO 승인 전까지 **HOLD**.

---

## 이전 개정 기록 (Rev.04 — CLOSE-03, `qa4`)

## D-03 — UAT HF02 Verification & Engineering Closure (Rev.04 — CLOSE-03)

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
