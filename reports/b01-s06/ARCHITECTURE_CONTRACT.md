# S06 Architecture Contract — Desktop / Server 공통 Artifact 편집 계약 및 E2E 생명주기

WO-B01-S06-PRE-01 · GATE-03 (초안) · 2026-12-15 · [Capability Delta Audit](CAPABILITY_DELTA_AUDIT.md)

---

## 1. 불변 아키텍처 원칙 (S04/S05 계승)

1. **단일 실행 진입점 (Sole Agent Entry)**: 별도의 Agent Runtime, 별도 Dispatcher, 별도 Tool Registry를 생성하지 않는다. 모든 Artifact 생성·조회·편집·검증·복원 요청은 기존 `AgentRunner → LangGraph → ActionValidator → OmniToolRuntime / UnifiedToolRegistry → EvidenceTracker → Sole Delivery Gate` 경로를 통과한다.
2. **사용자 승인 분리 (C-FIX-06 계승)**: 모델은 Artifact 초안 생성(`create`) 및 수정 제안(`propose_edit`)을 수행할 수 있으나, **사용자 승인 없이 기존 확정본을 임의로 덮어쓰거나(`canvas.apply_edit` 모델 비노출) 사용자 전용 버전 복원(`restore`)을 대리 실행할 수 없다.**
3. **낙관적 동시성 및 비파괴 이력**: 모든 수정과 복원은 `base_revision` 또는 `expected_content_hash`를 요구하며 불일치 시 `409`로 거부한다. 이력을 삭제하거나 덮어쓰지 않고 항상 새 revision을 append한다.
4. **거짓 성공 금지 (No False Success)**: 생성·편집·복원 모두 실제 저장소 byte read-back + SHA-256 일치 + 포맷 최소 무결성(`DeliveryGate`)을 통과해야만 성공으로 기록한다.

---

## 2. Desktop / Server 공통 Artifact 편집 계약

Desktop(`AGPilot0017`, 로컬 `hdai/shell.py` 프록시 + `state_dir`)과 Server(Nginx/SSO + 중앙 AGCore)는 **동일한 REST/SSE 및 데이터 계약**을 공유한다. 환경 차이는 오직 배포 설정(인증 주입 방식, 저장 루트 경로, 허용 서비스 목록)으로만 격리한다.

### 2.1 통합 `ArtifactEnvelope` (Additive 공통 투영 모델)

기존 Canvas(`art_*`)와 Workspace File(`file_*`)의 저장소를 억지로 하나로 합쳐 기존 계약을 깨뜨리지 않고, **상위 공통 투영 계약(`ArtifactEnvelope`)**으로 정렬한다.

```json
{
  "artifact_id": "art_... | wsfile_...",
  "kind": "canvas | workspace_file",
  "format": "markdown | plain_text | source_code | html | structured_json | docx | xlsx | pptx | pdf",
  "title": "Q4 Report",
  "workspace_binding": {
    "workspace_id": "ws_...",
    "file_id": "file_...",
    "relative_path": "reports/q4.md",
    "sync_state": "linked | detached | out_of_sync"
  },
  "revision": {
    "current": 4,
    "content_hash": "sha256:...",
    "actor": "user | ai | system | import",
    "operation": "create | patch | apply_proposal | restore | office_plan",
    "restored_from_revision": null,
    "updated_at": "2026-12-15T00:00:00.000Z"
  },
  "verification": {
    "delivery_gate": "passed | failed | not_run",
    "visual_verify": "passed | failed | running | not_run",
    "verified_revision": 4,
    "verified_hash": "sha256:...",
    "verification_run_id": "ver_...",
    "evidence_urls": []
  },
  "capabilities": {
    "editable_inline": true,
    "supports_ai_proposal": true,
    "supports_office_engine": false,
    "supports_visual_verify": false,
    "supports_restore": true
  }
}
```

### 2.2 Desktop / Server 환경 패리티 계약

| 항목 | Desktop (`AGPilot0017`) | Server (AGCore 운영/Beta) | 공통 불변 규칙 |
| --- | --- | --- | --- |
| **API Base** | `hdai/shell.py` → `/api/v1/{canvas,workspaces,verification}` 프록시 | Nginx → `/api/v1/{canvas,workspaces,verification}` | 경로·스키마·에러 코드 100% 동일 |
| **인증 / Scope** | 로컬 신뢰 프록시 토큰 + `service_id=hdai-desktop` | SSO / Trusted Proxy + `ExecutionScope` | 도구 인자에서 `tenant_id/owner_id/service_id` 수용 금지 |
| **Feature Gate** | `supervisor.py`가 `AGCORE_CANVAS_ENABLED`, `AGCORE_CANVAS_TOOLS_ENABLED`, `AGCORE_CANVAS_WORKSPACE_TOOLS_ENABLED`, `AGCORE_CANVAS_ALLOWED_SERVICES=hdai-desktop` 명시 전달 | 배포 환경변수 및 `AGCORE_CANVAS_ALLOWED_SERVICES`로 서비스별 opt-in | `profile.js`의 `features.canvas`는 서버 `/api/v1/canvas/capabilities` 실제 활성 상태와 불일치 금지 |
| **저장 위치** | `AGCORE_CANVAS_DATA_DIR={state_dir}/canvas`, `AGCORE_WORKSPACE_STORAGE_DIR={state_dir}/workspace` | 운영 데이터 볼륨(`/var/lib/hd2lab-agcore/...`) | SQLite `BEGIN IMMEDIATE` + 불변 SHA-256 Blob |
| **Office 엔진** | 로컬 번들 Node 22 + `PKPilot0026` MCP 어댑터(opt-in) + 로컬 AGTools | 서버 Node 20+ `PKPilot0026` MCP 어댑터(opt-in) + AGTools | 동일 `AgentToolDescriptor` / `AgentToolResult` 및 `ActionValidator` 통과 |
| **에디터 자산** | Vite 로컬 번들(CodeMirror 6, Zero-CDN) | Vite 로컬 번들(`VITE_BASE_PATH` 준수, Zero-CDN) | 외부 네트워크/CDN 호출 0건 |

### 2.3 공통 쓰기·충돌·오류 계약

- **필수 전제조건**:
  - Canvas 패치/복원: `base_revision` (+ 범위 편집 시 `expected_original_text`).
  - Workspace 쓰기/복원: `expected_content_hash` 또는 `expected_revision`.
- **표준 오류 코드 (Additive, 기존 Canonical Error 유지)**:
  - `409 revision_conflict` / `409 content_conflict` / `409 expected_text_mismatch` — 자동 덮어쓰기 금지, UI에서 최신본 비교(Diff) 후 사용자 재시도 유도.
  - `403 restore_requires_user` / `403 approval_required` — AI 또는 비소유자의 직접 확정·복원 차단.
  - `422 artifact_integrity_failed` — 포맷 최소 무결성 또는 byte read-back 실패.
  - `503 canvas_disabled` / `503 office_engine_unavailable` — 기능 비활성 시 fail-closed(숨은 fallback 금지).

---

## 3. E2E 아키텍처: 생성 → 조회 → 편집 → 검증 → 버전 복원

### 3.1 전체 실행 흐름 (Sole Agent Entry 유지)

```mermaid
flowchart LR
  U["User / Frontend (CodeMirror 6 + Artifact Panel)"] -->|REST / SSE| API["AGCore API (/agent, /canvas, /workspaces, /verification)"]
  API --> R["AgentRunner (Sole Entry)"]
  R --> G["LangGraph / Model Proposal"]
  G --> V["ActionValidator (Scope / Policy / Approval)"]
  V --> O["OmniToolRuntime / UnifiedToolRegistry"]
  O -->|Text/Code/MD/HTML/JSON| C["CanvasService (SQLite + SHA256 Blob)"]
  O -->|Workspace Files| W["WorkspaceManager (Atomic FS + Revision Store)"]
  O -->|DOCX/PPTX/XLSX opt-in| PK["PKPilot0026 MCP Adapter (Node)"]
  O -->|Visual Render / Fallback| AT["AGTools (LibreOffice / Verification / Office)"]
  C & W --> E["EvidenceTracker"]
  E --> DG["Sole Delivery Gate (Byte Read-back + SHA256 + Format Floor)"]
  DG -->|Verified ArtifactEnvelope| U
```

### 3.2 단계별 상세 계약

```mermaid
stateDiagram-v2
  [*] --> Created: 1. 생성 (Create)
  Created --> Viewed: 2. 조회 (View / Preview)
  Viewed --> Proposed: 3a. AI 편집 제안 (propose_edit / office_plan)
  Viewed --> Editing: 3b. 사용자 직접 편집 (CodeMirror 6)
  Proposed --> Edited: 사용자 Diff 확인 및 승인 (apply)
  Proposed --> Viewed: 사용자 거절 (reject)
  Editing --> Edited: 낙관적 잠금 저장 (base_revision / hash)
  Edited --> Verifying: 4. 검증 (DeliveryGate + artifact.verify)
  Verifying --> Verified: Byte/SHA256/Format/Visual PASS
  Verifying --> VerificationFailed: 결함/근거 표시 (자동 덮어쓰기 금지)
  Verified --> Restored: 5. 버전 복원 (User Restore -> New Revision Append)
  VerificationFailed --> Restored: 5. 이전 정상 버전 복원
  Restored --> Verifying: 복원본 재검증 (SHA256 + Integrity)
```

1. **생성 (Create)**
   - **텍스트/코드/MD/HTML/JSON**: 모델이 `canvas.create_artifact` 호출(또는 사용자가 Canvas 생성) → `CanvasStorage`가 `revision=1` + SHA-256 Blob을 단일 `BEGIN IMMEDIATE` 트랜잭션에 기록. 필요 시 `canvas.save_to_workspace`로 Workspace 파일에 바인딩.
   - **Workspace / Office 문서**: 모델이 `<delivery_contract>` 선언 후 `workspace_create_file` / `workspace_create_document` / `PKPilot0026` 생성 도구 호출 → `ArtifactLifecycle`이 재파싱·atomic write·재읽기 SHA-256 검증 후 `revision=1` 확정.
   - **이벤트 투영**: `langgraph_r1.py`가 기존 SSE 스트림에 `artifact_created` additive 이벤트를 방출해 Frontend Artifact 패널을 자동 동기화.

2. **조회 (View)**
   - **단일 조회 계약**: Frontend는 `ArtifactEnvelope`을 통해 메타데이터, 현재 revision, `content_hash`, Workspace 바인딩, 검증 배지를 함께 표시.
   - **포맷별 렌더러**:
     - `source_code`, `structured_json`, `plain_text`: CodeMirror 6 읽기/편집 뷰.
     - `markdown`: CodeMirror 6 원문 + 기존 `react-markdown`(`rehype-sanitize`) 미리보기 분할 뷰.
     - `html`: CodeMirror 6 원문 + 기존 `sandbox=""` / `CSP default-src 'none'` 격리 iframe 미리보기.
     - `pdf`: 기존 `pdfjs-dist` 로컬 뷰어.
     - `docx / pptx / xlsx`: 구조 요약(시트/슬라이드/섹션 메타) + AGTools 렌더링 페이지 이미지(또는 Phase 2 `PKPilot0026` 브라우저 미리보기) + 다운로드/Workspace 열기.

3. **편집 (Edit)**
   - **경로 A — 사용자 직접 편집**: CodeMirror 6에서 편집 → `PATCH /api/v1/canvas/artifacts/{id}`(`base_revision`) 또는 `PUT /api/v1/workspaces/{ws}/file`(`expected_content_hash`) 호출. 충돌 시 `409`와 함께 `@codemirror/merge` 기반 3-way/2-way Diff를 띄워 수동 해결.
   - **경로 B — AI 선택 영역/구조 편집 제안**:
     - 텍스트/코드: 모델이 `canvas.propose_edit`(UTF-16 `selection`, `expected_original_text`, `replacement`)를 생성 → `EditProposal` 저장 → Frontend `CanvasDiffView`(`@codemirror/merge`)에서 변경 전/후 확인 → 사용자 `POST /edit-proposals/{id}/apply` 클릭 시에만 새 revision append.
     - Office 문서: 모델이 `PKPilot0026` 배치 계획(`runPlan` / `invokeAgentTool`)을 제안 → `ActionValidator` 정책/승인 경계 통과 후 임시 후보 바이트 생성 → `ArtifactLifecycle`이 검증·atomic write하여 새 Workspace revision 생성(원본 revision 보존).

4. **검증 (Verify)**
   - **1차 자동 바닥 검증 (Sole Delivery Gate — 동기/필수)**:
     - 모든 Agent 산출물(Workspace 파일 + Canvas Artifact)에 대해 완료 판정 전 backing-store byte read-back, SHA-256 일치, 포맷 최소 무결성(`ZIP/DOCX/XLSX/PPTX/PDF/JSON/CSV/TXT/HTML/MD`) 검사.
     - 실패 시 `completed` 전환을 차단하고 `partial` 또는 `failed`와 구체적 오류 코드를 반환.
   - **2차 심층/시각 검증 (`artifact.verify` — 비동기/온디맨드)**:
     - `POST /api/v1/verification/runs` 또는 `artifact.verify` tool 호출 → AGTools LibreOffice/PDF/PNG 렌더링 + 요구사항 대조 → 검증 결과와 근거 PNG(`/api/v1/verification/runs/{id}/evidence/{name}`)를 대상 `(artifact_id, revision, content_hash)`에 고정 결합.
     - 이후 새 revision이 생성되면 이전 검증 결과는 자동으로 `stale` 표시되어 낡은 PASS가 최신본에 전이되는 것을 차단.

5. **버전 복원 (Version Restore)**
   - **권한**: `classify_principal(scope) == "user"` 전용(AI 자율 복원 금지).
   - **비파괴 Append 모델**:
     - Canvas: `POST /api/v1/canvas/artifacts/{id}/revisions/{target}/restore` (`expected_current_revision` 검증 → `operation="restore"`, `restored_from_revision=target`으로 새 revision `N+1` 생성).
     - Workspace: `POST /api/v1/workspaces/{ws}/files/{file_id}/restore` (`revision=target`, `expected_revision=N` → 새 revision `N+1` 생성 + 인덱스 재등록).
   - **복원 후 재검증**: 복원된 revision `N+1`의 `content_hash`를 대상 revision `target`의 `content_hash`와 대조하고, `DeliveryGate` 포맷 바닥 검사를 통과한 뒤에만 `restored: true`를 반환.
   - **이력/Diff UI**: Frontend `CanvasHistory` + Workspace Revision Drawer에서 임의의 두 revision(`rev A ↔ rev B`)을 `@codemirror/merge`로 비교하고 원클릭 복원 확인 다이얼로그를 제공.

---

## 4. 상태 이전 · 기능 격리 · 롤백 계약

- **Feature Flag 격리**: S06 신규 기능(`PKPilot0026` 어댑터, 통합 Artifact Delivery Gate 확장, CodeMirror 6 에디터)은 각각 명시적 설정 플래그로 제어하며, 플래그 비활성 시 S05 QA2 동작과 100% 호환되어야 한다.
- **저장소 호환성**: 기존 `canvas.db`(`SCHEMA_VERSION=3`) 및 `WorkspaceStore` 레코드를 그대로 읽을 수 있는 additive 스키마 확장만 허용한다.
- **롤백**: S06 후보에 문제 발생 시 `b01-s05-adaptive-rev01-qa2` 핀으로 즉시 복귀할 수 있으며, 불변 SHA-256 Blob 구조로 인해 기존 Canvas/Workspace 데이터 손실 없이 다운그레이드 가능하다.
