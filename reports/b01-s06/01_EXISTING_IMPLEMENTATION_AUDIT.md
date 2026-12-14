# S06 기존 Artifact / Canvas / File Editing 구현 조사

WO-B01-S06-PRE-01 · GATE-01 · 2026-12-15 · S05 QA2 동결 형상(`b01-s05-adaptive-rev01-qa2`) 정적 감사

> 이 문서는 S05 QA2 동결 핀([component-pins.json](component-pins.json))의 실제 소스 코드를 변경 없이 정적 조사한 결과다. 제품 코드 및 S05 Candidate는 일체 수정하지 않았다.

---

## 1. 핵심 발견 요약

현재 HDAI 스택(AGCore · AGTools · Frontend · Desktop)에는 **이미 상당한 수준의 Artifact / Canvas / File Editing / Verification 구현이 존재**한다. 다만 R2(Canvas), R3/R3.1(Workspace & Office Artifact), R3.3(Verification), R3.5(Delivery Gate) 단계를 거치며 **3개의 서로 다른 표면이 분리·부분 연결된 상태**로 남아 있으며, 특히 Desktop 패키징에서 설정 불일치로 Canvas가 런타임에 동작하지 않는 결함이 확인되었다.

| 영역 | 현행 구현 위치 (S05 QA2 핀) | 성숙도 | 핵심 단절/한계 |
| --- | --- | --- | --- |
| **1. Canvas Engine (Text/Code/MD/HTML/JSON)** | AGCore `app/api/canvas.py`, `app/canvas/*` (21개 모듈), Frontend `hd2ai-beta/src/canvas/*` (24개 모듈) | Backend 계약·SQLite/Blob 저장·낙관적 잠금·복원·Proposal 분리 완비 | 기본 비활성(`AGCORE_CANVAS_ENABLED=false`), 툴 프로파일 미노출, Desktop `shell.py`(`canvas: true`) ↔ `supervisor.py`(미설정) 불일치로 `503 canvas_disabled`, Frontend가 순수 `<textarea>` 기반 |
| **2. Workspace File & Office Lifecycle (DOCX/XLSX/PPTX)** | AGCore `app/workspace/*`, `app/workspace/artifacts.py`, `app/workspace/api.py`, AGTools `app/api/v1/r3_office.py`, `docx_tools.py` | Atomic write, `expected_content_hash`/`expected_revision`, `/restore` API, Office 생성→재파싱→재읽기 SHA-256 검증 구현 | Canvas와 저장소·Revision ID·UI가 이원화됨. Office 편집은 AGTools Python 파서 기반이라 기존 OOXML 서식/차트/테마 보존에 한계. Frontend `WorkspaceFilePreview`는 텍스트 인플레이스 편집만 지원(Office 미리보기/편집 불가) |
| **3. Verification & Delivery Gate** | AGCore `app/runtime/delivery_gate.py`, `app/api/verification.py`, AGTools `app/api/v1/verification.py`, `app/verification/*` | Byte read-back + SHA-256 + 포맷 최소 무결성(`ZIP/OOXML/PDF/JSON/CSV/TXT`) 하드 게이트 및 `artifact.verify`(렌더·시각 판정) 구현 | `DeliveryGate`는 Workspace 파일 중심이며 Canvas 전용 Artifact 검증/연결과 분리됨. Frontend에서 검증 결과·근거 이미지·버전 복원을 단일 Artifact 흐름으로 통합 표시하지 못함 |

---

## 2. 컴포넌트별 상세 구현 현황

### 2.1 AGCore (`AGPilot0005` @ `744f18a`)

1. **Canvas Engine (`app/api/canvas.py`, `app/canvas/*`)**
   - **지원 타입(5종)**: `markdown`, `plain_text`, `source_code`, `html`, `structured_json`.
   - **저장소(`app/canvas/storage.py`)**: `CanvasStorage` Protocol + SQLite(`canvas.db`, `SCHEMA_VERSION=3`) + Content-Addressed SHA-256 불변 Blob(`blobs/`). `BEGIN IMMEDIATE` 트랜잭션으로 메타데이터·리비전·헤드 포인터 원자성 보장.
   - **Revision & Patch(`app/canvas/revisions.py`, `patching.py`, `diffing.py`, `offsets.py`)**:
     - 모든 변경은 새 revision을 append(이력 비파괴).
     - `restore` 역시 이력을 삭제하지 않고 `operation="restore"`로 새 revision을 append.
     - `base_revision` 불일치 시 `409 revision_conflict`, `expected_original_text` 불일치 시 `409 expected_text_mismatch`.
     - UTF-16 오프셋 매핑 지원, `actor`(User/AI/Import/System) 및 `change_reason` 기록.
   - **승인 분리(`app/canvas/tools.py`, `approval.py`)**:
     - 10개 도구 정의: `canvas.create_artifact`, `read_artifact`, `list_artifacts`, `propose_edit`, `apply_edit`, `list_revisions`, `restore_revision`, `export_artifact`, `save_to_workspace`, `load_from_workspace`.
     - `AI_EXPOSED_TOOL_NAMES`에서 `canvas.apply_edit`을 의도적으로 제외(WO-C17 / C-FIX-06): 모델은 `propose_edit`까지만 수행하고 실제 반영은 사용자 승인(`POST /api/v1/canvas/edit-proposals/{id}/apply`)으로만 수행.
   - **Runtime 연결(`app/workflow/omni.py`, `app/runtime/langgraph_r1.py`, `app/tools/policy.py`)**:
     - `OmniToolRuntime`은 `canvas_tools_enabled()`(`AGCORE_CANVAS_TOOLS_ENABLED`)가 참일 때만 `install_canvas_tools` 호출.
     - `langgraph_r1.py` L732–795에 이미 `canvas.*` 도구 호출 결과를 SSE/Artifact 이벤트로 투영하는 훅이 존재.
     - 그러나 `app/canvas/config.py` 기본값이 `AGCORE_CANVAS_ENABLED=false`이고, 기본 tool profile에 `canvas.*`가 포함되지 않아 실제 제품 경로에서는 휴면 상태.

2. **Workspace File Editing & Office Artifact Lifecycle (`app/workspace/*`)**
   - **공통 쓰기/복원 API(`app/workspace/api.py`)**:
     - `PUT /api/v1/workspaces/{workspace_id}/file` (`WorkspaceWriteRequest`: `expected_content_hash`, `overwrite` 지원 — Canvas/Coding Agent 공통 쓰기 계약 §A1.5).
     - `POST /api/v1/workspaces/{workspace_id}/files/{file_id}/restore` (`revision`, `expected_revision` 요구, `classify_principal(scope) == "user"` 강제).
     - `POST/GET/DELETE /{workspace_id}/artifact-references`로 Workspace ↔ Artifact 참조 연결 존재.
   - **Agent 파일 도구(`app/workspace/tools.py`, `app/tools/policy.py`)**:
     - 읽기: `workspace_list_files`, `find_files`, `get_file_info`, `read_file`, `view_page`, `search_text`, `retrieve`.
     - 쓰기: `workspace_create_file`, `workspace_create_document`, `workspace_update_document`, `workspace_patch_file`, `workspace_move_file`, `workspace_delete_file`, `workspace_create_directory`.
   - **Office 생명주기(`app/workspace/artifacts.py::ArtifactLifecycle`)**:
     - `.docx`, `.xlsx`, `.pptx` 대상: `generate(AGTools) → validate(재파싱) → save(atomic workspace write, revision conflict) → verify(재읽기 SHA-256 대조) → register/index`.
     - 실패 시 임시 문서 삭제 및 `saved: false` 명시, 기존 revision 보존.

3. **Delivery Gate & Verification (`app/runtime/delivery_gate.py`, `app/api/verification.py`)**
   - `delivery_gate.py`: `AgentRunner._run_loop()` 완료 직전 실행. `<delivery_contract>` 선언 파일에 대해 실제 backing-store byte read-back, 권한/리비전/SHA-256 확인, 포맷 최소 무결성(`ZIP/DOCX/XLSX/PPTX/PDF/JSON/CSV/TXT`) 검증.
   - `app/api/verification.py`: `/api/v1/verification/runs` 및 `artifact.verify` 가상 capability(`OmniToolRuntime`에 등록됨). AGTools의 렌더링/시각 캡처를 호출해 문서를 검증(read-only, 자동 수정 금지).

### 2.2 AGTools (`AGPilot0006` @ `01f212b`)

- **Office 생성/변환/비교**:
  - `app/api/v1/docx_tools.py`: `docx-to-md`, `md-to-docx` 및 24시간 TTL 다운로드.
  - `app/api/v1/r3_office.py`: `/xlsx/analyze`, `/docx/compare`, `/pptx/generate` 등 R3 Office 엔드포인트.
  - `app/knowledge/engines/*`: `docx_engine.py`, `xlsx_engine.py`, `pptx_engine.py`, `pdf_engine.py`, `text_engine.py`.
- **시각 렌더링 및 검증**:
  - `app/api/v1/render.py`, `app/api/v1/verification.py`, `app/parsers/renderers/libreoffice_renderer.py`, `pdf_renderer.py`, `app/verification/capture.py`.
  - LibreOffice headless + PDF/PNG 렌더링으로 시각 검증 근거 이미지를 생성.
- **한계**: 기존 Office 수정 시 문서 전체 재구성(re-generate) 비중이 높아 원본 OOXML의 스타일·테마·차트·수식 서식 보존(preservation)이 취약함.

### 2.3 Frontend (`AGPilot0011` @ `d8e565d`)

- **Canvas UI(`hd2ai-beta/src/canvas/*`)**:
  - `CanvasPanel.tsx`, `CanvasLauncher`, `CanvasEditors.tsx`, `CanvasPreview.tsx`, `CanvasDiffView.tsx`, `CanvasHistory.tsx`, `CanvasAiEdit.tsx`, `CanvasWorkspaceExport.tsx`, `controller.ts`, `api.ts`, `sandbox.ts`가 이미 구현되고 `App.tsx`에 마운트됨.
  - **에디터 한계**: `package.json` 의존성은 `react-markdown`, `remark-gfm`, `rehype-sanitize`, `pdfjs-dist`, `jszip`, `lucide-react`뿐이며 전문 코드/문서 에디터 엔진이 없음. `CanvasEditors.tsx`와 `CodeTextArea.tsx`는 네이티브 `<textarea>` + 정규식 기반 커스텀 하이라이트(`highlight.ts`)로 동작하여 대용량 코드·구조적 diff·접기/검색·서식 편집에 한계가 있음.
  - **보안 강점(재사용 대상)**: `CanvasPreview.tsx` + `sandbox.ts`는 HTML 미리보기를 `srcdoc` + `sandbox=""` + `CSP default-src 'none'`으로 격리하며, Markdown은 기존 `rehype-sanitize` 파이프라인을 재사용.
- **Workspace UI(`hd2ai-beta/src/workspace/*`)**:
  - `WorkspaceFilePreview.tsx`에 텍스트 파일 인플레이스 편집(`expected_content_hash` 기반 낙관적 잠금) 및 `onOpenCanvas` 버튼 존재.
  - 그러나 Workspace 파일의 **버전 이력 조회·비교·복원 UI**, **Office 파일 인라인 미리보기**, **Verification(`artifact.verify`) 결과/근거 이미지 뷰어**는 통합되어 있지 않음.

### 2.4 Desktop (`AGPilot0017` @ `1e6e199`)

- **프록시 및 프로필(`hdai/shell.py`)**:
  - `/api/v1/{path:path}` 전체를 로컬 AGCore로 프록시(REST + SSE).
  - `/profile.js`에서 `features.canvas = true`, `endpoints.canvas = "/api/v1/canvas"`를 Frontend에 노출.
- **확인된 설정 불일치 결함(`hdai/supervisor.py` L388–405)**:
  - `supervisor.py`는 `AGCORE_WORKSPACE_ENABLED=true`, `AGCORE_AGTOOLS_ENABLED=true`, `AGCORE_TOOL_POLICY_SERVICE_BINDINGS=hdai-desktop=admin-full`만 설정하고 **`AGCORE_CANVAS_ENABLED`, `AGCORE_CANVAS_TOOLS_ENABLED`, `AGCORE_CANVAS_WORKSPACE_TOOLS_ENABLED`, `AGCORE_CANVAS_ALLOWED_SERVICES`, `AGCORE_CANVAS_DATA_DIR`를 설정하지 않는다.**
  - 결과적으로 Desktop에서 Frontend가 Canvas UI를 표시하고 `/api/v1/canvas`를 호출하면 AGCore가 `503 canvas_disabled`를 반환한다.
  - 또한 `AGCORE_CANVAS_DATA_DIR`가 `self.state_dir / "canvas"`에 바인딩되지 않아 Portable 패키지 내 데이터 격리가 누락되어 있다.

---

## 3. 구조적 단절 진단 (S06 설계 출발점)

1. **이중 Artifact 모델**: 텍스트/코드 계열은 Canvas(`art_*`, SQLite+Blob)에, 파일/Office 계열은 Workspace(`file_*`, WorkspaceStore)에 분리되어 있어 사용자와 모델 모두 일관된 "생성 → 조회 → 편집 → 검증 → 버전 복원" 계약을 공유하지 못한다.
2. **Desktop / Server 활성화·계약 드리프트**: Desktop `shell.py`와 `supervisor.py`, Server 배포 설정 간 feature flag 및 데이터 디렉터리 계약이 어긋나 있다.
3. **편집기·미리보기·검증 UX 공백**: Frontend의 `<textarea>` 한계, Workspace 버전 복원 UI 부재, Office 파일의 고보존(high-preservation) 편집 및 인라인 미리보기 부재, `DeliveryGate`/`artifact.verify` 결과의 Artifact 패널 통합 부재.
