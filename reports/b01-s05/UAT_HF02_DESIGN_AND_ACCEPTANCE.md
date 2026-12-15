# D-02 — UAT HF02 Design & Acceptance Contract (Rev.04 — CLOSE-03)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-03 — REV.01 FINAL`
- **Candidate**: `b01-s05-native-uat-hf02-qa4`
- **Architecture Freeze 준수**: Sole AgentRunner / LangGraph Runtime / UnifiedToolRegistry / OmniToolRuntime / ActionValidator / ApprovalAuthority / Effect Ledger / EvidenceTracker / Delivery Gate / HostAdapter / 기존 Workspace Indexer·Watcher 유지. 신규 Runtime·Registry·Dispatcher·Approval·Index Engine 없음.
- **금지 사항 준수**: System-generated Tool Call 없음, 강제 인자 변조 없음, 권한 우회·Approval Bypass Flag 없음, 숨은 Fallback 없음(Fallback은 결정 시점·사유를 기록), 테스트 통과를 위한 계약 약화 없음.

## 1. FIX-07 — SSE & Approval Lifecycle

| Contract | 구현 | 위치 |
|---|---|---|
| 표준 SSE `id:` = JSON `event_id` (`{run_id}-{seq}`) | `SSEEvent.to_sse()`가 `id:` 줄을 기록, JSON 호환 유지 | AGCore `app/schemas/events.py` |
| 승인 재개 시 재접속 대기 | `RunEventBus.resume_pause()`가 Pause Marker 해제 → 이른 Last-Event-ID 재접속이 재개 이벤트를 수신 | `app/runtime/event_bus.py` |
| Cursor 검증은 서버 권위 | FE는 SSE `id:`를 Cursor로 유지(JSON id는 대체값). 서버가 Resume Cursor를 검증하므로 FE는 해석 불가 id로 스트림을 중단하지 않음 | FE `hd2ai-shared/agentClient.ts` |
| 응답 유실 조정 | 결정 응답이 유실되면 결정을 재전송하지 않고 Run 권위 상태를 조회 → Write 자동 재실행 없음 | 동일 |
| 복원 Card 동일 검증 | 새로고침 복원 Card가 실시간 Card와 동일 Binding(tool_name, contract/target revision) 전송, 응답 검증 후 재개 Run 추적 | FE `App.tsx` |
| 보안 검사 유지 | Approval ID·Tool·Arguments Hash·Target·Revision·Scope·Expiry 검증 변경 없음. 다른 사용자 승인 차단, 중복 승인 409, 만료 승인 0 Write | 기존 `ApprovalAuthority` |

## 2. FIX-08 — Evidence Restore

- `tool_evidence.project(fits=...)`: Context가 Soft Threshold를 넘을 때만 Offload (오래된 원본 → 오래된 복원 Slice 순). 후속 Tool Call만으로 복원 내용을 제거하지 않음. Offload된 Slice도 `restored_range`/`next_offset` 유지.
- `graph.py`: Restore 안내는 원본이 Prompt에 없는 Receipt만, `next_offset`과 함께 나열 (무조건 안내 제거).
- `restore_evidence`: 실패 사유 구체화(unknown reference, revision/sha 불일치와 현재값, source 변경, 잘못된 range). 이미 Prompt에 있는 범위는 `already_in_context`(바이트 재전송 없음). 동일 범위 3회 초과 → `evidence_restore_no_progress` (기존 Recovery 정책으로 제한).
- Non-workspace Session Attachment: Owner/Conversation Scope + Hash 검증으로 Workspace Binding 없이 복원. Workspace 파일 권한은 확대하지 않음.

## 3. FIX-09 — Tool Exposure & Budget

- 제품 기본 **Direct Exposure** (`progressive_discovery=False`): 권한·Provider 활성·Contract·Scope를 통과한 AGTools/MCP Schema를 최초 호출부터 제공. `AGCORE_TOOL_EXPOSURE=discovery`로 기존 모드 유지 가능 (Discovery 코드 제거 없음).
- `OmniToolRuntime.plan_exposure()`가 **모델 호출 전** 결정: Schema 토큰 > `AGCORE_TOOL_SCHEMA_CONTEXT_RATIO`(기본 0.25, PO 초기 정책값) × Context Window, Provider 명시 Tool 개수 상한 초과, Prompt+Schema+응답 예약 > 입력 계약. Provider 한도 미확인 시 가상 한도 생성 없음. Run 내 Discovery 전환은 Sticky. 결정은 `context_report.tool_exposure` 및 `model.completed`로 기록, FE Run Progress에 Mode·Authorized/Visible 수·사유 표시.
- Adaptive 고정 8,000 Token 상한 제거 → Benchmark 설정(`AGCORE_ADAPTIVE_CONTEXT_CAP`)으로 분리. 명시 제한은 유지.
- Usage 미반환 시 입력+Tool Schema+출력으로 정산하고 `usage_estimated_*`로 표시 (Provider Usage로 보고하지 않음).

## 4. FIX-10 — Autonomous Authoring Lifecycle

PO Constitution: 명시적 승인 ≠ 사용자의 직접 저장. Agent가 작성·검증·저장·활성화하고, Human은 각 Effect를 승인/거부한다.

- **Thin Activation Tool** `project.item_activate` (WO §2.3 명시 예외): 기존 `ProjectCustomizations.set_item_enabled` 위의 얇은 경로. `approval_required`, write, Workspace-bound(`requires_workspace_context=True`), Human Principal 전용, 저장된 Content Hash에 Binding, Learning Candidate 제외. 결과는 Read-back(활성 상태 + Scope Runtime Catalogue)으로 검증. 별도 Activation Engine 없음, 기존 ApprovalAuthority·Effect Ledger 재사용.
- **Read-only Preflight**: id 패턴, SKILL.md/Workflow 검증, Content Hash, Memory Category/Secret Scan, Learning Candidate 제외를 **승인 요청·Ledger Claim 이전**에 수행 → 무효 초안은 사람에게 묻지 않고 효과 없음(`effect=not_applied`, `stage=preflight`), 정확한 계약과 함께 Recoverable 오류. Delivery Gate는 Preflight 거부 후 같은 도구의 수정 호출 성공을 Recovered로 판정.
- Draft/Memory 저장 확인은 Read-back 본문 + Content Hash (파일 존재 아님).
- 활성화 승인 Card에 실제 활성화될 내용(Redacted) 표시.
- Tool Policy Migration v3: `project.item_activate`만 추가 (버전별 단계, 기존 사용자 정책 보존, 데이터 초기화 없음).
- FE: Manager의 "초안만 제시" 요청은 History 없는 별도 Run으로 실행 → 채팅 Thread에 누출되지 않음. Manual Draft UI는 유지.
- Workspace 미연결: Authoring 불가 사유와 필요한 Workspace 연결을 안내 (Non-workspace 전역 Authoring 확장 없음).

## 5. FIX-11 — Non-blocking Workspace Admission & Indexing (AGENTS.md `1fdcae1`)

| §7.2 Mandatory Cut-line | 구현 | 상태 |
|---|---|---|
| 1. Non-blocking Admission | `open_folder`는 인증·Root Scope·실제 읽기 가능 여부(`_probe_root`, `os.scandir`) 확인 후 즉시 반환. 초기 Scan은 Bounded Background Pool(기본 2)에서 Workspace당 1개 Job + Rerun 병합 | 완료 |
| 2. Scan과 Commit Lock 분리 | 재귀 Scan·Content Hash는 Lock 밖. Metadata는 50행 Batch로 Commit하며 Batch마다 Lock 안에서 Lifecycle·Cancel Epoch 재확인 | 완료 |
| 3. On-demand Direct Read | 정확 경로는 인덱스 조회(`get_file_by_rel_path`), 미스캔 파일은 동일 Root·Symlink·Exclude·`.gitignore` 게이트(`stat_relative`)로 즉시 등록 | 완료 |
| 4. Foreground Write 우선 | 사전 계산 Hash는 계산 당시 Revision에만 적용 → Scan 중 Foreground Write가 항상 우선. 삭제는 Snapshot과 동일 + 완전 Scan + 디스크 부재일 때만 (mtime 단독 판단 없음). Root Probe Single-flight로 Scan과 Write가 서로 실패시키지 않음 | 완료 |
| 5. Non-blocking Status UI | `IndexSummary`에 `scan_state`·`files_discovered`(집계 전 null)·`files_committed`·`scan_partial`·`scan_error`. FE Chip/Drawer가 연결됨/탐색 중/색인 중/부분/완료/일시정지/오류를 Polling으로 표시, Modal·Composer Lock 없음, 가짜 총계 없음 | 완료 |
| 6. 동시성·취소·부분 Scan 안전 | close/disconnect가 Scan 취소(Epoch) 후 같은 Lock에서 상태 변경 → 종료 후 늦은 Commit 없음. 검색 결과는 색인 미완료 시 `index_coverage`로 범위 불완전을 명시 | 완료 |
| 7. 재시작 Reconciliation | 미완료 초기 Scan 재예약, 중단된 색인 Job은 기존 INDEXING→PENDING 복구. Watcher는 Scan 중인 Workspace 건너뜀 | 완료 |

**Deferrable (PO 서면 승인 필요, 미착수)**: OS Event Watcher, 세밀한 Scan Cursor Resume, 추가 Throughput 최적화. 필수 Gate(G10/G11/G14)는 이 항목 없이 충족됨 (D-03 §4).

## 6. Change Impact

| Repo | Diff (QA3 → Final) | 영향 |
|---|---|---|
| AGCore | `app/` 23 files, +1,158 / −225 | FIX-07~11 |
| Frontend | 11 files, +280 / −25 | Approval/SSE, Tool 상태, Authoring 격리, Workspace 상태 |
| Desktop | `scripts/assemble_b01.sh`, `release-manifest.json` Pin만 | Native Host FREEZE (QA3 `HDAI.exe` 재사용) |
| AGTools / DTA / Gateway | 0 | FREEZE / UNCHANGED |

## 7. Native Binary Reuse Boundary (WO §10.1)

- `src-tauri` diff `b75508d..b7f5772` = **0** → Native Build Input 불변, QA3 `HDAI.exe` (SHA-256 `9a9ed274…a693`, 8,398,848 B, Run `49527088149`) 재사용.
- `tauri.conf.json` `frontendDist="boot"` → FE Bundle은 EXE에 내장되지 않고 `components/frontend`로 배포됨. 따라서 FE 변경에도 Binary 재빌드 불요.
- 재컴파일 생략 ≠ 재패키징 생략: QA4는 신규 FE `dist/`와 AGCore 자산으로 전체 재패키징했고, 패키지 내부 자산을 Pin과 직접 대조함 (D-03 §5).

---

## 이전 개정 기록 (Rev.03 — CLOSE-02 + FIX-06, `qa3`)

## D-02 — UAT HF02 Design & Acceptance Contract (Rev.03 — CLOSE-02 + FIX-06)

- **Work Order**: `WO-B01-S05-UAT-HF02-CLOSE-02 — REV.01 FINAL` + `FIX-06`
- **Candidate**: `b01-s05-native-uat-hf02-qa3`

### 1. Tauri v2 IPC ACL & Drift Prevention Contract (FIX-01)

- `src-tauri/build.rs` registers exact 10 `HDAI_COMMANDS` via `tauri_build::try_build(Attributes::new().app_manifest(AppManifest::new().commands(HDAI_COMMANDS)))`.
- `src-tauri/capabilities/default.json` grants `"core:default"` + exact 10 hyphenated `allow-hdai-*` permissions strictly to `"windows": ["main"]` and loopback `"remote": { "urls": ["http://127.0.0.1:*", "http://localhost:*"] }`.
- `tests/test_upstream_compatibility.py::test_uct07_tauri_acl_commands_and_handler_in_sync` enforces 3-way equality across `build.rs`, `main.rs::generate_handler![]`, and `capabilities/default.json`.
- CLOSE-01 security preserved: 256-bit CSPRNG single-use TTL handles, session/workspace binding, symlink/file-swap guard, 1 MiB chunked binary IPC, zero Base64 attachment fallback, async UNC bounded probe.

### 2. Full Registry Tool Effect Audit Table (FIX-05 §8.3)

| Tool Name | Source | Effect Class | Write Scope | Approval Required | Classification Evidence |
|---|---|---|---|---|---|
| `math.calculate` | builtin | `none` | none | NO | Pure computation |
| `system.echo`, `system.get_datetime` | builtin | `none`/`read` | none | NO | Read-only utility |
| `system.evidence_restore`, `system.task_plan_update`, `system.delegate` | builtin | `none` | internal run state | NO | Internal execution state / read-only child delegation |
| `workspace.find_files`, `workspace.get_file_info`, `workspace.list_files`, `workspace.read_file`, `workspace.retrieve`, `workspace.search_text`, `workspace.view_page` | builtin | `read` | workspace read | NO | Read-only workspace inspection |
| `workspace.create_directory`, `workspace.create_file`, `workspace.patch_file`, `workspace.move_file`, `workspace.create_document`, `workspace.update_document` | builtin | `write` | workspace write | **YES** | User file/document mutation (`approval_required=True` + `side_effects_require_approval=True`) |
| `workspace.delete_file` | builtin | `destructive` | workspace write | **YES** | Irreversible user file deletion |
| `project.memory_save`, `project.skill_draft_save`, `project.workflow_draft_save` | builtin | `write` | workspace `.agcore` managed | **YES** | Managed authoring (`draft=True, active=False`, `context_inputs=("workspace_id",)`), separate activation approval |
| `agtools.*` (`document.*`, office/web) | agtools | per manifest (`read`/`write`/`external`) | per manifest | `True` if `side_effect in (write, external, destructive)` | `registry.py:572` + `omni_tools.py:650` |
| `mcp.*` | mcp | declared or fail-closed `external` | external | **YES** for all write/external/unverified annotations | `omni_tools.py:642-658` (`require_declared_mcp_effects=True`) |

### 3. Approval Payload, Composer UX & Lifecycle (FIX-05)

- **Additive-only DTO (`runner.py::_build_approval_preview_payload`)**: `approval_id`, `run_id`, `session_id`, `tool_name`, `capability`, `operation`, `target_path`, `workspace_id`, `args_hash`, `approval_binding_digest`, `contract_revision`, `expected_content_hash`, `target_file_id`, `target_revision`, `preview_summary`, `preview_diff` (redacted, never raw JSON), `expires_at`.
- **Refresh / Reconnect**: `GET /api/v1/agent/runs/{run_id}` returns `pending_approval` whenever `status == "awaiting_approval"`; Frontend `App.tsx` restores `AgentApprovalCard` pinned directly above the Composer bound to `activeSession.id`.
- **Intentional Policy Change Test Impact (§9)**:
  - `tests/test_b01_s04_control.py::test_paused_batch_only_executes_approved_remaining_calls`: `fixture.prepare` has `side_effect="write"`; under `side_effects_require_approval=True` it now pauses for approval before executing, and the 3rd write (`label="after"`) requires its own separate approval (confirming G12 Multiple Write Approval). Updated test harness to approve each write explicitly without any product bypass flag.

### 4. Validator Recovery & Adaptive Product Budget (FIX-06)

- Recoverable tool argument errors (`invalid_tool_arguments_json`, `invalid_tool_arguments_type`, `tool_arguments_must_be_object`) mint `ActionType.RECOVER_TOOL_ARGS` (bounded by `max_fallback_depth=3`) instead of immediate `TERMINATE`.
- `PolicyProposal.signature()` includes canonical SHA-256 of tool arguments and `CALL_MODEL` compaction/tool state so corrected retries are allowed while identical repeated failures still fail closed (`RETRY_LOOP_PREVENTED`).
- Product Adaptive `Budget` uses `model_calls = max(max_steps, 16)` and `tokens = max(128_000, context_budget * 8)` (eval overrides via `AGCORE_ADAPTIVE_MAX_MODEL_CALLS` / `AGCORE_ADAPTIVE_MAX_TOKENS`).
