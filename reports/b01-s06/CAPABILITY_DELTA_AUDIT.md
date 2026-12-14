# S06 Capability Delta Audit

WO-B01-S06-PRE-01 · GATE-01/02 · 2026-12-15 · S05 QA2 동결 소스 정적 감사

S05 QA2 후보(`b01-s05-adaptive-rev01-qa2`)의 7개 컴포넌트 핀([component-pins.json](component-pins.json))과 `PKPilot0026`(`beta @ 9ad9dc3`)을 기준으로 Artifact / Canvas / File Editing / Verification / Version Restore 역량을 감사했다. 아래 판정은 설계 결정이며, 제품 코드 변경 및 구현 검증은 별도 PO 승인 이후 S06 Engineering에서 수행한다.

| 판정 | 적용 원칙 |
| --- | --- |
| **REUSE** | 기존 실행·저장·보안 계약을 유지하고 기존 Sole Agent Entry 및 API에서 조립한다. |
| **FIX** | 기존 경로의 설정 불일치·계약 누락·보안/호환성 간극을 최소 범위로 보완한다. |
| **NEW** | 제품 경로에 없는 편집기·어댑터·통합 투영 기능을 기존 소유 컴포넌트 안에 추가한다. |
| **DEFER** | 후속 릴리스 또는 별도 PO 승인으로 유보하고 S06 초기 구현 범위에서 제외한다. |

---

## 1. Capability Delta Matrix

| ID | 영역 | 판정 | S05 QA2 고정 소스에서 확인한 동작 | S06 작업 범위 |
| --- | --- | --- | --- | --- |
| **ART-A1** | 실행 경로 및 도구 등록 | **REUSE** | AGCore `AgentRunner` → `langgraph_r1.py` → `ActionValidator` → `OmniToolRuntime` / `UnifiedToolRegistry` → `EvidenceTracker` → `DeliveryGate` 단일 경로 확립. `langgraph_r1.py`에 `canvas.*` 이벤트 투영 훅 존재. | 별도 Agent Runtime을 만들지 않는다. 모든 Artifact/Canvas/Office 도구는 기존 `UnifiedToolRegistry`와 `ActionValidator`를 통과한다. |
| **ART-A2** | Canvas Engine 활성화·설정 정합성 | **FIX** | `app/canvas/config.py` 기본값 `AGCORE_CANVAS_ENABLED=false`. Desktop `hdai/shell.py`는 `features.canvas=true`를 노출하나 `hdai/supervisor.py`가 `AGCORE_CANVAS_*` 환경변수를 미전달해 `503 canvas_disabled` 발생. | Desktop `supervisor.py`와 Server 환경 계약에 `AGCORE_CANVAS_ENABLED`, `AGCORE_CANVAS_DATA_DIR`, `AGCORE_CANVAS_ALLOWED_SERVICES`, `AGCORE_CANVAS_TOOLS_ENABLED`, `AGCORE_CANVAS_WORKSPACE_TOOLS_ENABLED` 및 tool profile opt-in을 정합화한다. |
| **ART-A3** | Canvas ↔ Workspace 양방향 바인딩 | **FIX** | `app/canvas/workspace.py`와 `canvas.save_to_workspace` / `load_from_workspace`, `app/workspace/api.py`의 `PUT /{ws}/file` 및 `artifact-references`가 존재하나 기본 비활성 및 통합 메타데이터(`artifact_ref`, `workspace_file_id`, `content_hash`) 동기화 미완성. | Canvas Artifact와 Workspace File을 단일 `ArtifactEnvelope` 계약으로 연결한다. Workspace 저장 시 `expected_content_hash` / `expected_revision`을 강제하고 양쪽 revision 링크를 기록한다. |
| **ART-B1** | Workspace 파일 CRUD & 낙관적 잠금 | **REUSE** | `app/workspace/tools.py`의 파일 읽기/쓰기/패치/이동/삭제 도구 및 `app/workspace/api.py`의 `PUT /{ws}/file`이 `expected_content_hash`·atomic write를 구현. | 기존 Workspace 파일 쓰기 계약(§A1.5)과 `ExecutionScope` 검증을 그대로 재사용한다. |
| **ART-B2** | Office 고보존 편집 엔진 (PKPilot0026) | **NEW** | 현행 AGTools `r3_office.py` / `docx_tools.py`는 Python 재생성 위주로 원본 서식·차트·테마 보존에 한계. `PKPilot0026`(`beta @ 9ad9dc3`)은 `@pkpilot0026/mcp-adapter`(PPTX 40 + DOCX 34 함수)와 `@pkpilot0026/xlsx`로 고보존 OPC 편집 제공. | `PKPilot0026`을 기존 `OmniToolRuntime` / MCP 어댑터 경계 뒤에 opt-in Office 편집 엔진으로 연동하는 계약을 설계·구현한다(초기 DOCX/PPTX 우선, XLSX manifest 통합 조건부). 기존 AGTools는 fallback 및 시각 렌더러로 유지한다. |
| **ART-B3** | Office 대량 일괄/협업 실시간 공동편집 | **DEFER** | 다중 사용자 CRDT 실시간 공동편집(Yjs/OnlyOffice/Collabora) 미존재. | S06 범위 제외(단일 사용자 + AI Proposal 기반 순차/낙관적 잠금 편집에 집중). |
| **ART-C1** | Delivery Hard Gate (생성·편집 무결성) | **FIX** | `app/runtime/delivery_gate.py`가 Workspace 파일에 대해 byte read-back, SHA-256, 포맷 최소 무결성(`ZIP/OOXML/PDF/JSON/CSV/TXT`) 검증 수행. Canvas 전용 Artifact는 Delivery Gate 연결 누락. | `DeliveryGate`가 Workspace 파일뿐 아니라 Canvas Artifact(`art_*`)의 최신 revision read-back, SHA-256, 포맷 바닥(JSON/HTML/Markdown/Code) 및 Workspace export 일치 여부도 검증하도록 확장한다. |
| **ART-C2** | 시각·구조 검증 (`artifact.verify`) | **REUSE** | AGCore `app/api/verification.py` + `artifact.verify` capability + AGTools `libreoffice_renderer.py` / `verification/capture.py` 존재. | 기존 `artifact.verify` 및 `/api/v1/verification/runs`를 재사용하고, 검증 결과(판정·이유·근거 PNG·대상 revision/sha256)를 Artifact 조회 응답 및 UI에 연결한다. |
| **ART-D1** | Canvas / Workspace 비파괴 버전 관리 및 복원 | **FIX** | Canvas `app/canvas/revisions.py`(`restore`는 새 revision append)와 Workspace `POST /{ws}/files/{file_id}/restore`(사용자 전용, `expected_revision` 요구)가 각각 존재하나, 두 저장소 간 통합 복원 흐름과 검증 결과 연결이 없다. | Canvas와 Workspace 모두 동일한 비파괴 복원 계약(`target_revision`, `expected_current_revision`, `actor=user`, 새 revision append + `restored_from_revision` 감사 메타)으로 정렬하고 복원 후 자동 무결성 검증을 연계한다. |
| **ART-D2** | AI 편집 제안(Proposal) ↔ 사용자 승인 분리 | **REUSE** | `app/canvas/tools.py`에서 `canvas.apply_edit`을 AI 노출 목록에서 제외(C-FIX-06). `POST /edit-proposals/{id}/apply`만 사용자 승인으로 반영. | AI가 직접 최종본을 덮어쓰지 않고 Proposal → Diff 확인 → 사용자 승인(또는 명시적 승인 정책 통과)으로 반영하는 기존 통제를 유지·확장한다. |
| **ART-E1** | Frontend 고성능 코드/마크다운/Diff 편집기 | **NEW** | Frontend `CanvasEditors.tsx` / `CodeTextArea.tsx`가 네이티브 `<textarea>` + 커스텀 정규식 하이라이트에 의존. `package.json`에 전문 에디터 없음. | **CodeMirror 6**(`@codemirror/view`, `state`, `lang-*`, `@codemirror/merge`, MIT, 자체 번들·무CDN)을 도입해 `CodeTextArea`와 `CanvasDiffView`를 업그레이드한다. 한국어 IME 안전성과 `sandbox=""` HTML 격리는 유지한다. |
| **ART-E2** | Frontend 통합 Artifact / 버전 복원 / 검증 UI | **FIX** | `CanvasPanel.tsx`, `CanvasHistory.tsx`, `WorkspaceFilePreview.tsx`가 분리되어 있으며 Workspace 파일의 버전 이력·복원·검증 결과·Office 미리보기 UI가 없다. | 기존 `CanvasPanel` + `WorkspaceFilePreview`를 단일 Artifact Inspector 흐름(조회 → 편집 → Diff/Proposal → 검증 상태 → 버전 복원)으로 통합한다. |
| **ART-E3** | Desktop / Server 공통 편집 계약 & 오프라인 번들 | **FIX** | Desktop(`AGPilot0017`)은 로컬 `hdai/shell.py` 프록시 + `state_dir`, Server는 Nginx/SSO 기반. 외부 CDN 금지(`AGENTS.md`). | Desktop과 Server가 동일한 `/api/v1/canvas` + `/api/v1/workspaces` + `/api/v1/verification` 계약을 소비하도록 통일하고, 모든 프론트엔드 에디터/미리보기 자산은 로컬 번들로 패키징한다. |
| **ART-X1** | Gateway / DTA / Desktop Inference Engine / S05 Adaptive Harness | **REUSE** | S05 QA2에서 동결됨(`AGPilot0010`, `CDXPilot0007`, S05 Delegation/Workflow/Learning). | 변경하지 않는다(UNCHANGED). 회귀 호환성만 검증한다. |
| **ART-X2** | 브라우저 내 바이너리 Office WYSIWYG 직접 편집 | **DEFER** | 브라우저에서 DOCX/PPTX 레이아웃을 MS Office 수준으로 직접 WYSIWYG 편집하는 기능은 대규모 엔진 필요. | S06에서는 구조적 검사/미리보기 + AI/명령 기반 고보존 편집(`PKPilot0026`/AGTools) + 텍스트/코드/MD/HTML/JSON 직접 편집에 집중한다. |

---

## 2. Work Package 매핑 요약

| WP | 소유 컴포넌트 | 포함 Delta ID | 핵심 목표 |
| --- | --- | --- | --- |
| **WP-A** | AGCore · Desktop | ART-A1, ART-A2, ART-A3, ART-D1, ART-D2, ART-E3 | Desktop/Server 공통 Artifact 계약 정렬, Canvas 활성화·데이터 격리 수정, Canvas↔Workspace 바인딩 및 비파괴 복원 정합화 |
| **WP-B** | AGCore · AGTools | ART-C1, ART-C2 | `DeliveryGate` Canvas 확장, `artifact.verify` 결과와 Artifact revision 연결(생성→검증→복원 폐루프) |
| **WP-C** | AGCore · AGTools · PKPilot0026 어댑터 | ART-B1, ART-B2 | `PKPilot0026` Office Common Engine 연동 어댑터(MCP/OmniToolRuntime 경계) 및 AGTools fallback/시각 검증 연계 |
| **WP-D** | Frontend · Desktop | ART-E1, ART-E2, ART-E3 | CodeMirror 6 기반 편집/Diff 업그레이드, 통합 Artifact/검증/버전 복원 UI, 무CDN 번들 및 Desktop/Server 패리티 검증 |
| **HOLD/UNCHANGED** | Gateway · DTA · S05 Adaptive | ART-X1, ART-B3, ART-X2 | S05 QA2 동결 유지 및 범위 외 기능 유보 |
