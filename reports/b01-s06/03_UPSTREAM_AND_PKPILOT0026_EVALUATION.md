# S06 재사용 가능한 Upstream · 오픈소스 엔진 조사 및 PKPilot0026 연동 검토

WO-B01-S06-PRE-01 · GATE-02 · 2026-12-15

---

## 1. 조사 원칙 및 제약 조건

1. **별도 Agent Runtime 금지**: 모든 도구·편집 엔진은 기존 AGCore `AgentRunner → LangGraph → ActionValidator → OmniToolRuntime → EvidenceTracker → DeliveryGate` 경로 안에서만 호출한다.
2. **라이선스 및 배포 안전성**: MIT / Apache-2.0 / BSD 계열을 우선 채택하며, GPL/AGPL 서버 컴포넌트는 B0.1 Desktop/Server 패키징에서 제외한다.
3. **자체 번들(Zero-CDN) 원칙**: Desktop 오프라인·폐쇄망 실행 및 `AGENTS.md` 규칙에 따라 외부 CDN 의존을 금지하고 Vite 빌드에 자체 번들링한다.
4. **한국어 IME 및 보안 격리**: 편집기는 한국어 조합(IME) 안전성을 보장해야 하며, HTML/SVG 미리보기는 기존 `sandbox=""` + `CSP default-src 'none'` 격리를 유지한다.

---

## 2. Upstream 및 오픈소스 엔진 평가

### 2.1 코드 · 마크다운 · 텍스트 · JSON 편집 및 Diff 엔진 (Frontend)

| 후보 엔진 | 라이선스 | 번들 크기(예상 gzip) | 한국어 IME / 모바일 | Diff 내장 | 판정 및 사유 |
| --- | --- | --- | --- | --- | --- |
| **CodeMirror 6** (`@codemirror/view`, `state`, `lang-*`, `@codemirror/merge`) | MIT | ~120–180 KB (언어 팩 선택적) | 우수 (DOM 기반, CJK IME 검증됨) | `@codemirror/merge` (side-by-side & unified) | **채택 권장 (1순위)** — `CodeTextArea.tsx`와 `CanvasDiffView.tsx`를 경량으로 대체. Web Worker 설정 부담 없음, Desktop 휴대용 패키지 크기 최소화 |
| **Monaco Editor** (`monaco-editor`) | MIT | ~3–5 MB + Workers | 보통 (좁은 pane·일부 WebView IME 이슈) | `DiffEditor` 내장 | **보류 (2순위)** — IDE급 LSP/IntelliSense가 필수인 단계에서 재검토. S06 스플릿 패널에는 과중 |
| **TipTap / ProseMirror** (`@tiptap/react`) | MIT | ~150–250 KB | 우수 | 별도 플러그인 필요 | **선택적 후속(DEFER)** — Markdown 원문 SSoT를 유지하는 1차 S06에서는 CodeMirror 6 + 기존 `react-markdown` 실시간 미리보기가 더 단순하고 무손실 |
| **jsdiff (`diff`)** | BSD-3-Clause | ~12 KB | N/A | 라인/단어/패치 계산 | **보조 채택 가능** — 백엔드 `app/canvas/diffing.py`가 권위 있는 diff를 생성하며, 프론트엔드 즉시 미리보기 보조로 `@codemirror/merge`와 호환 |

### 2.2 미리보기 · 다이어그램 · 수식 렌더러 (Frontend)

| 영역 | 현행 / 후보 | 라이선스 | 판정 |
| --- | --- | --- | --- |
| **Markdown** | 현행 `react-markdown` + `remark-gfm` + `rehype-sanitize` | MIT | **REUSE** — 기존 XSS 방어선 유지 |
| **HTML / SVG** | 현행 `canvas/sandbox.ts` (`srcdoc`, `sandbox=""`, `default-src 'none'`) | 내부 구현 | **REUSE** — 스크립트·외부 네트워크 완전 차단 유지 |
| **PDF** | 현행 `pdfjs-dist` (`^4.10.38`) | Apache-2.0 | **REUSE** — 로컬 워커 번들 유지 |
| **Diagram / Math** | `mermaid` (MIT), `katex` (MIT) | MIT | **NEW (옵션/Phase 2)** — 자체 번들 조건부 도입, `mermaid`는 `securityLevel: 'strict'` 강제 |

### 2.3 Office 문서 엔진 (외부 OSS vs 내부 자산 비교)

| 후보 | 라이선스 | 특징 | 판정 |
| --- | --- | --- | --- |
| **PKPilot0026 Office Common Engine** (`HyangDan2/PKPilot0026`) | 사내 자산 (내부 OSS deps: `docx`, `pptxgenjs`, `exceljs`, `fast-xml-parser`, `fflate` — 전부 MIT) | OPC XML 기반 고보존(preservation-first) 편집, 74+ 선언적 함수 manifest, SHA-256 revision, Browser + Node + MCP 어댑터 내장 | **1순위 연동 대상 (조건부 채택)** |
| **AGTools 현행 엔진** (`python-docx`, `openpyxl`, `python-pptx` + LibreOffice headless) | MIT / BSD / MPL-2.0(LibreOffice 외부 프로세스) | 이미 운영 검증됨. 시각 렌더링(PDF/PNG) 및 `artifact.verify` 담당 | **REUSE (Fallback + 시각 검증 바닥)** |
| **OnlyOffice / Collabora Online** | AGPL-3.0 / MPL-2.0 | 별도 대형 도커/서버 스택 필요 | **REJECT** — Desktop 경량 패키징 및 라이선스 정책과 부적합 |
| **Univer** | Apache-2.0 | 웹 스프레드시트/문서 대형 UI 스위트 | **DEFER** — S06 목표(Agent-assisted Artifact 편집) 대비 과도한 UI 복잡도 |

### 2.4 Agentic Artifact / Canvas Upstream 패턴 참고

- **참고 대상**: OpenAI Canvas, Anthropic Artifacts, LangChain Open Canvas (MIT).
- **채택할 패턴**: (1) 대화와 나란히 열리는 Split-pane Artifact Surface, (2) 선택 영역(UTF-16 offset) 기반 AI 부분 수정 제안(Proposal), (3) 비파괴 Revision History 및 원클릭 Diff/복원.
- **거부할 패턴**: Open Canvas의 독립 LangGraph 서버/별도 Agent Runtime 구조는 **채택하지 않는다**. AGCore의 기존 `AgentRunner` + `langgraph_r1.py` + `ActionValidator` + `OmniToolRuntime`을 그대로 사용한다.

---

## 3. PKPilot0026 Office Common Engine 연동 가능성 검토

### 3.1 감사 대상 스냅샷

- 저장소: `HyangDan2/PKPilot0026`
- 감사 브랜치/커밋: `beta` @ `9ad9dc3` (`main`은 초기 부트스트랩 `e3992cc` 상태이며 README에 PO 승인 전까지 `beta` 사용 명시)
- 런타임 요구사항: Node.js `>= 20.19.0`, TypeScript `~5.9.3`, ESM monorepo (`packages/*`, `apps/*`, `adapters/*`).

### 3.2 확인된 핵심 자산

1. **코어 및 포맷 패키지**:
   - `@pkpilot0026/contracts`: `DocumentSession`, `FormatFunctionManifest`, `OperationError`, `COMMON_ERROR_CODES`, `HeadlessInvocationResult`, `RuntimeAdapter`.
   - `@pkpilot0026/core`: `invokeFunction`, 배치 계획 실행(중간 실패 시 문서 무변경), SHA-256 revision tracking, 스키마 검증.
   - `@pkpilot0026/opc`: ZIP/OPC 관계·XML 파트 단위 무손실 조작.
   - `@pkpilot0026/pptx` (40개 함수, `PPTX_MANIFEST`), `@pkpilot0026/docx` (34개 함수, `DOCX_MANIFEST`), `@pkpilot0026/xlsx` (`./session`, `exceljs` + `fast-xml-parser` + `fflate`).
2. **실행 어댑터 (`adapters/node`, `adapters/mcp`)**:
   - `@pkpilot0026/node-adapter`: `openDocumentFile`, `invokeOnFile`, `runPlanOnFile`, `createDocumentFile`, `detectFormat(bytes)`.
   - `@pkpilot0026/mcp-adapter` (WO-0005A A502):
     - `toolListJson([PPTX_MANIFEST, DOCX_MANIFEST])` → 74개 `AgentToolDescriptor` 자동 생성(`inputSchema`, `outputSchema`, `errorCodes`, `annotations: { destructive, idempotent, creates, preservation }`, 전체 목록 `digest` SHA-256).
     - `invokeAgentTool(session, toolName, args, { includeDocument: true })` → `{ ok, tool, value, error, changedParts, revisionBefore, revisionAfter, document: { bytesBase64, byteLength, sha256 } }`.
     - 읽기/쓰기 분류가 선언적이며 알 수 없는 동사는 `destructive: true`로 보수적 분류(Fail-closed).

### 3.3 연동 아키텍처 옵션 비교

| 옵션 | 경로 | 장점 | 제약/리스크 | 판정 |
| --- | --- | --- | --- | --- |
| **Option 1: MCP Server 어댑터 경유 (권장)** | AGCore `ActionValidator → OmniToolRuntime → MCP Client` → `PKPilot0026 MCP Wrapper(Node >= 20)` | 기존 S04/S05 MCPilot 및 `UnifiedToolRegistry` 계약 100% 재사용. Python(AGCore) ↔ Node(PKPilot0026) 프로세스 격리 자연스러움. Desktop에 이미 Node 22 런타임 존재. | PKPilot0026 `adapters/mcp`는 도구 기술자/실행기만 제공하며 stdio/HTTP MCP transport 래퍼(약 150줄)를 얇게 감싸야 함. | **1순위 권장 (S06 WP-C)** |
| **Option 2: AGTools 내부 Node Subprocess 브리지** | AGCore → AGTools HTTP → Node CLI(`@pkpilot0026/cli`) | AGCore 변경 최소화, AGTools가 Office 엔진 단일 창구 유지 | AGTools에 Node 런타임 의존 추가 및 JSON Schema/권한 메타데이터가 AGCore `ActionValidator`와 이중 관리될 위험 | **2순위 대안** |
| **Option 3: Frontend 브라우저 직접 번들 (미리보기 전용)** | `hd2ai-beta`가 `@pkpilot0026/opc`/`docx`/`pptx`/`xlsx`를 로컬 번들로 import | 서버 왕복 없이 빠른 인라인 OOXML 구조/시트/슬라이드 미리보기 가능 | `PKPilot0026` 패키지들이 `"private": true` 및 `beta` 브랜치 상태라 버전 핀/패키징 정리 필요 | **보조 검토 (Phase 2 미리보기)** |

### 3.4 확인된 연동 갭 및 선행 조건 (PO/Engineering 확인 사항)

1. **XLSX Manifest 통합 갭**: 현재 `@pkpilot0026/node-adapter`의 `nodeRuntime`과 `@pkpilot0026/mcp-adapter` 예시는 `PPTX_MANIFEST`(40) + `DOCX_MANIFEST`(34) = 74개 함수를 노출하며, `@pkpilot0026/xlsx`는 별도 `./session` 표면으로 존재한다. S06 1차 연동은 **DOCX/PPTX 고보존 편집을 우선 적용**하고, XLSX는 `PKPilot0026` 측 `XLSX_MANIFEST` 통합 여부에 따라 2차 활성화 또는 AGTools 병행으로 처리한다.
2. **패키지 배포·고정(Pinning) 규율**: `PKPilot0026`은 현재 `beta` 브랜치에 있으며 npm 레지스트리에 배포되지 않았다. S06 구현 착수 전 **고정된 릴리스 태그 또는 커밋 SHA 기반의 결정적 패키지 아티팩트(tarball + SHA-256 pin)**가 필요하다.
3. **도구 폭증(Tool Bloat) 방지**: 74개 함수를 모델 컨텍스트에 일괄 노출하면 토큰·선택 정확도가 저하된다. S06에서는 `OmniToolRuntime`의 scoped/progressive tool 노출 또는 **고수준 배치/편집 파사드(`office.inspect`, `office.apply_plan`, `office.create`) + 세부 함수 카탈로그 조회** 패턴을 권장한다.
4. **시각 검증 분리**: `PKPilot0026`은 OPC 구조/보존 무결성을 보장하지만 레이아웃 시각 렌더링(PDF/PNG)은 포함하지 않는다. 따라서 **편집은 `PKPilot0026`, 시각 렌더링·검증(`artifact.verify`)은 기존 AGTools(LibreOffice + PDF/PNG)**로 역할을 분리한다.
5. **실패 시 Fail-closed & Fallback**: `PKPilot0026` 어댑터 비활성 또는 미지원 포맷 시 숨은 자동 대체(silent fallback)를 금지하고, 지원 가능한 기존 AGTools 경로를 명시적 capability 메타데이터로 구분해 모델과 사용자에게 투명하게 노출한다.
