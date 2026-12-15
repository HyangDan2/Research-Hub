# D-01 — UAT HF02 Baseline & Root Cause Analysis (Rev.04 — CLOSE-03)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-03 — REV.01 FINAL` (Autonomous Product Stabilization)
- **Engineer**: Claude (assignment transferred from Antigravity) · **Independent QA**: Muse
- **Baseline Candidate**: `b01-s05-native-uat-hf02-qa3` (PO UAT: UAT-02/04/05/06/07 NG, UAT-03 개선 필요)
- **Target Candidate**: `b01-s05-native-uat-hf02-qa4`
- **Working Branch**: `fix/b01-s05-agentic-uat-hf02` (모든 저장소)
- **Main Merge / Production**: **HOLD (Human PO Decision)**

## 1. Git Starting Point (QA3 Diff Baseline vs Actual Working HEAD vs Final)

착수 시 원격 HEAD를 독립 Clone(`/Volumes/Storage/CLDWS`)에서 재확인했다. 정책 커밋 `b5e3616`(Autonomous Execution & Explicit Approval), `1fdcae1`(Non-blocking Workspace & Indexing)은 작업 브랜치에 보존되었고, 그 위에서 연속 작업했다. 착수 시 미승인 추가 변경은 없었다.

| Component | QA3 Diff Baseline | Actual Working HEAD (착수) | Engineering Final SHA | Package Pin |
|---|---|---|---|---|
| AGCore `AGPilot0005` | `6a5369a0dc1b83c89c8227448253ac1d7c583bdb` | `1fdcae1649e69505c13ee7efe3438f4c4ea7ef65` | `a9a3216f5368d10124a0252f9bcf9381f469c97e` | 동일 |
| Frontend `AGPilot0011` | `8497c21c3863d2b1a46df56d7d272038c1292488` | 동일 | `5ab538048ba6232f685a488d295db548572f9666` | 동일 |
| Desktop `AGPilot0017` | `b75508d204fe3e5a74e52330b1632c3cfcaac773` | 동일 / FREEZE | `b7f57727ba5ad0634845c5def5371f4c9daa20f3` (Pin 갱신만, `src-tauri` diff 0) | 동일 |
| AGTools `AGPilot0006` | `33561cd897ad87b6172cea2a35cbdd754cc6103c` | 동일 | 변경 없음 | 동일 |
| DTA `CDXPilot0007` | `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` | 동일 / FREEZE | 변경 없음 | 동일 |
| Gateway `AGPilot0010` | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` | 동일 / FREEZE | 변경 없음 | 동일 |
| Research-Hub | `686fc47c779b69b88ecf24d7a1d3c7e0ab3ef514` | 동일 | 본 개정 커밋 | — |

## 2. PO UAT Findings → Verified Root Cause

"Trace 확인"은 실제 실행(Backend 바이트·Run 상태·측정)으로 재현한 원인, "정적 감사"는 코드 감사로 발견한 구조적 결함이다.

| ID | PO Finding | 판정 | 확인 방법 | Verified Root Cause | Fix |
|---|---|---|---|---|---|
| UAT-01 | Native IPC ACL | PO PASS | — | 변경 없음 (QA3 Binary 재사용, `src-tauri` diff 0) | 보존 |
| UAT-04 | 서버 승인 요청 확인 실패 | NG | **Trace 확인** — 실제 AGCore SSE 바이트를 FE `agentClient` 파서에 투입 | `SSEEvent.to_sse()`가 JSON `event_id`만 쓰고 SSE `id:` 필드를 쓰지 않음 → FE `lastEventId` 없음 → `run.awaiting_approval`에서 "서버에서 보낸 승인 요청을 확인할 수 없습니다" 후 연결 종료. 추가로 `RunEventBus`가 승인 재개 시 Pause Marker를 지우지 않아, 이른 Last-Event-ID 재접속이 재개 이벤트를 기다리지 않고 빈 스트림으로 종료됨 (정적 감사 → 테스트 재현). | FIX-07 |
| UAT-02 | `system.evidence_restore` 반복 호출 | NG | **정적 감사 + 단위 재현** | `tool_evidence.project()`가 복원된 Evidence를 "최신 Tool Call이 아니면" 즉시 Receipt로 재치환 → 다음 호출에서 복원 내용 소실. `graph.py`가 Durable Evidence가 있으면 매 모델 호출마다 Restore 안내를 삽입 → 동일 범위 재요청 순환. 잘못된 Receipt는 원인 불명 오류로 무한 재시도 가능. `_dependencies()`가 Workspace Binding을 요구하여 Non-workspace 첨부 Evidence 복원 불가. | FIX-08 |
| UAT-03 | Non-workspace 초기 Tool 7개 노출 | 개선 필요 | **Trace 확인** — Provider-bound `definitions()` 비교 | 제품 런타임이 `progressive_discovery=True`로 시작 → 최초 호출에 System/Discovery 도구만 노출, AGTools/MCP Schema는 탐색 후 로드. Adaptive 활성화 시 제품 Context를 8,000 Token으로 고정 → Provider 계약보다 작은 상한. Provider Usage 미반환 시 출력만 정산. | FIX-09 |
| UAT-05 | Skill Draft 작성 및 저장 실패 | NG | **Trace 확인** — 잘못된 초안(id 패턴·Frontmatter 위반)으로 Run 재현 | 검증이 승인 **이후** Effect 단계에서만 수행 → 무효 초안이 승인을 소비하고 `KeyError: 'content_hash'` → `side_effect_outcome_unconfirmed`로 종료. 수정 재시도(다른 id 포함)는 Delivery Gate가 `tool_failed_unrecovered`로 판정. 저장 확인이 파일 존재만 확인(본문/Hash Read-back 아님). | FIX-10 |
| UAT-06 | Autonomous Authoring의 Manual 조작 의존 | NG | **정적 감사** | Agent가 쓸 수 있는 활성화 도구가 없어 사용자가 Skill Manager에서 직접 활성화해야 함 (`ProjectCustomizations.set_item_enabled`는 Manager UI 전용). Manager의 "초안만 제시" 요청이 일반 채팅 턴으로 실행되어 같은 대화의 후속 Autonomous 요청에 지침이 누출됨. | FIX-10 |
| UAT-07 | Workspace 연결 및 색인 중 프리징 | NG | **Trace 확인** — 실측 | `open_folder`가 전체 재귀 Scan + 전체 Content Hash를 **동기**로 수행하고, 그동안 Workspace Mutation Lock을 보유. 실측(로컬 APFS, 490 B `.md`): 100개 0.23 s, 1,000개 2.38 s, 10,000개 **24.58 s** 동안 응답 없음, 같은 Workspace의 읽기/쓰기 대기. 미스캔 파일 직접 읽기는 전체 Listing을 순회(10,000개 3.5 s). 동일 경로 Root Probe 중복 시 `root_probe_in_progress`로 Foreground Write가 거부됨 (제품 E2E에서 발견, §3). | FIX-11 |

## 3. Phase E에서 추가 발견·교정한 결함

| 발견 경로 | 결함 | 교정 |
|---|---|---|
| macOS 패키지 제품 E2E (5,000 파일 Scan 중 Foreground Write 100회) | 7/100 Write가 `invalid_path: A network/filesystem probe is already running for this path.`로 거부. Root Probe 중복 제거가 "거부" 방식이라 Background Scan과 Foreground Write가 같은 Root를 동시에 Probe하면 사용자 작업이 실패. QA3 Baseline에서 실패하던 `test_watcher_and_opening_scan_do_not_race`와 동일 원인. | `43ece31` Single-flight: 동일 경로 Probe는 진행 중 Future를 공유 (결과·Timeout 동일, 행 걸린 네트워크 경로는 여전히 Worker 1개만 사용). Async 대기자는 `shield`로 공유 Probe를 취소하지 않음. |
| 제품 E2E 판정 검토 | `files_committed`가 Quota 초과·Hash 실패로 건너뛴 파일까지 "등록됨"으로 계산 → 불완전한 Scan이 완료처럼 보일 수 있음. | `a9a3216` 실제 등록된 파일만 계산, Quota 초과는 `scan_partial`로 표시. |

## 4. Honest Boundary

- 실 Provider 호출: **0건** (승인 범위 외 호출 없음). Live Provider 행동(실제 모델이 도구를 고르고 승인 후 완료하는지)은 **NOT RUN → PO UAT**.
- Windows GUI 실행: Engineering Host가 macOS ARM64 → **PO VERIFICATION REQUIRED**.
- 성능 수치는 Fixture/로컬 측정이며 저장장치·파일 조건을 D-03 §4에 명시.

---

## 이전 개정 기록 (Rev.03 — CLOSE-02 + FIX-06, `qa3`)

## D-01 — UAT HF02 Baseline & Root Cause Analysis (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Previous Candidates**: `b01-s05-native-uat-hf02-qa2` (PO UAT REJECT)
- **Target Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Working Branch**: `fix/b01-s05-agentic-uat-hf02`

### 1. Confirmed Root Causes (Phase 0 Trace)

| Area | Symptom (PO UAT) | Verified Root Cause | Fix Applied |
|---|---|---|---|
| **FIX-01 (Tauri v2 ACL)** | `Command <name> not allowed by ACL` on Native folder/file pickers | `src-tauri/build.rs` only called `tauri_build::build()` without `AppManifest::new().commands(...)` and `capabilities/default.json` only listed `"core:default"`. In Tauri v2 (`2.13.1`), remote loopback origins (`http://127.0.0.1:*`, `http://localhost:*`) require explicit per-command `allow-*` permissions. | Registered all 10 `HDAI_COMMANDS` in `build.rs` `AppManifest`, granted exact 10 `allow-hdai-*` permissions in `capabilities/default.json` (`windows: ["main"]`, loopback only), added `UCT07` drift guard, compiled on `windows-latest` (Run `49527088149`). |
| **FIX-02 (Workspace Parity)** | Common capability mismatch between Workspace & Non-workspace | Audited actual Provider-bound `OmniToolRuntime.definitions()` JSON (see §2 below): common tools (`math.calculate`, `system.*`, `document.*` session attachments) are identical; Workspace-only tools (`workspace.*`, `project.*`) are gated by `requires_workspace_context=True`. | Verified parity in `test_close02_workspace_capability_parity_and_constraint_diagnostics`; `project.*` tools now hide `workspace_id` via `context_inputs=("workspace_id",)`. |
| **FIX-03 (Constraint Diagnostics)** | Generic `"실행 제약 조건에 의해 중단되었습니다."` | `langgraph_r1.py:981` hardcoded generic text ignoring `last_fallback_reason`; `graph.py` refunded 100% of token reservation when `raw.usage is None`. | Mapped `last_fallback_reason` via `_constraint_termination_message()` to accurate Korean diagnostics; `graph.py` now charges conservative token estimate when usage is omitted. |
| **FIX-04 (Hello -> Yay Skill)** | Simple `Hello! -> Yay!` skill creation failed & hit termination | `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` exposed `workspace_id` in LLM schema without `context_inputs=("workspace_id",)`, forcing LLM to guess `workspace_id` -> validation/scope failure -> loop termination. | Added `context_inputs=("workspace_id",)` + `approval_required=True` to all 3 managed authoring specs so server-verified `workspace_id` is bound automatically and LLM cannot widen scope. |
| **FIX-05 (Enterprise Approval)** | Writes executed without explicit per-action approval; Approval Card buried in scrollback | `app/workflow/omni.py:447` and `app/runtime/runner.py:2107` set `side_effects_require_approval=False`; `workspace.*` write tools had `approval_required=is_destructive`; `AgentRunResponse` omitted `pending_approval` for refresh restore. | Set `side_effects_require_approval=True` globally, marked all write/destructive tools `approval_required=True`, added redacted structured preview payload + `AgentRunResponse.pending_approval`, pinned `AgentApprovalCard` above Composer with refresh/reconnect restore. |
| **FIX-06 (Premature Termination & Validator Recovery)** | Single bad tool-arg JSON or 2nd fallback terminated run; Adaptive budget too tight | `validator.py:357-389` terminated immediately on bad JSON args; `ag_policy.py::signature()` omitted tool arguments & execution condition so corrected args triggered `RETRY_LOOP_PREVENTED`; `max_fallback_depth=1`; `runner.py:1123` clamped product Adaptive runs to `min(8, max_steps)` calls / `32,000` tokens. | Added bounded `ActionType.RECOVER_TOOL_ARGS`, argument- & condition-aware `PolicyProposal.signature()`, `max_fallback_depth=3`, and separated product Adaptive budget (`max(max_steps, 16)` calls, `max(128_000, context_budget * 8)` tokens) from eval overrides. |

### 2. Provider-Bound Tool Catalogue Diff (Non-workspace vs Workspace)

Evaluated on identical `OmniToolRuntime.definitions()` (`service_id="hd2ai-beta"`, `caller_permission="write"`, same `UnifiedToolRegistry`):

| Tool | Non-workspace | Workspace | Difference Reason | Verdict |
|---|---|---|---|---|
| `math.calculate`, `system.delegate`, `system.echo`, `system.evidence_restore`, `system.get_datetime`, `system.task_plan_update` | YES | YES | Common runtime capabilities | PARITY PASS |
| `document.*` (Session Attachment readers via AGTools) | YES (when attached) | YES (when attached) | Session-scoped attachment contract | PARITY PASS |
| `workspace.*` (14 tools) | NO | YES (`workspace_id` bound via `context_inputs`) | `requires_workspace_context=True` | EXPECTED SCOPE |
| `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` | NO | YES (`workspace_id` bound via `context_inputs`) | `requires_workspace_context=True` | EXPECTED SCOPE |
