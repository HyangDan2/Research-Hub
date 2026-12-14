# WO-B01-S06-ARTIFACT · Master Work Order (DRAFT)

HDAI / HD2AI Artifact & Canvas Engineering · B0.1 S06 · 2026-12-15

근거 `WO-B01-S06-PRE-01` · S05 QA2 동결 기준선(`b01-s05-adaptive-rev01-qa2`) · **상태: DRAFT — PO 승인 전 제품 구현 HOLD**

> 이 문서는 `WO-B01-S06-PRE-01` 선행 설계의 산출물인 초안(DRAFT)이다. S06 제품 코드 구현은 별도 PO 승인(Engineering GO) 이후에만 착수하며, S05 QA2 동결 형상 및 Candidate는 변경하지 않는다.

---

## 1. 목적 및 핵심 원칙

S06는 기존에 분리되어 있던 **Canvas Engine(R2)**, **Workspace 파일·Office Lifecycle(R3/R3.1)**, **Verification & Delivery Gate(R3.3/R3.5)**, **Frontend 편집/미리보기 UI**를 단일 계약으로 통합하여, Desktop과 Server 모두에서 **생성 → 조회 → 편집 → 검증 → 버전 복원**의 신뢰 가능한 Artifact 워크플로를 완성한다.

1. **기존 구현 최대 재사용**: AGCore `app/canvas/*`, `app/workspace/*`, `app/runtime/delivery_gate.py`, `app/api/verification.py`, AGTools, Frontend `src/canvas/*`와 `src/workspace/*`를 재사용한다.
2. **별도 Agent Runtime 금지**: 모든 Artifact/Canvas/Office 도구는 기존 `AgentRunner → LangGraph → ActionValidator → OmniToolRuntime / UnifiedToolRegistry → EvidenceTracker → Sole Delivery Gate` 단일 경로로만 실행한다.
3. **Desktop / Server 계약 패리티**: 두 환경이 동일한 API·오류 코드·낙관적 잠금·복원·검증 계약을 사용하며, 외부 CDN을 금지한다.
4. **S05 QA2 무손상 격리**: 모든 S06 신규 기능은 독립 브랜치 및 feature flag 격리 하에 개발하며, S05 QA2 핀(`b01-s05-adaptive-rev01-qa2`)으로 무손실 롤백 가능해야 한다.

---

## 2. S05 QA2 기준선 인수

기준선 핀은 [component-pins.json](component-pins.json)에 고정한다.

| 컴포넌트 | 저장소 | S05 QA2 동결 SHA | S06 영향 예상 |
| --- | --- | --- | --- |
| AGCore | `AGPilot0005` | `744f18aded569061a12fb8fb986eefe3799dad89` | WP-A, WP-B, WP-C |
| AGTools | `AGPilot0006` | `01f212b49061726fb3f8d71782bef5dbc34a6668` | WP-B, WP-C (최소 변경/시각 검증 유지) |
| Frontend | `AGPilot0011` | `d8e565dd56f39abba3543ef86d05fe72c7c59785` | WP-D |
| Desktop | `AGPilot0017` | `1e6e1999e7f4d07f32ea5bc4d024d3b350674e67` | WP-A, WP-D (`supervisor.py` Canvas 정합화, 번들) |
| Gateway | `AGPilot0010` | `31b9de901a7ddb31392923a7e2dec0eef1c8f046` | UNCHANGED (회귀만 확인) |
| DTA | `CDXPilot0007` | `e1e5858ead1c41bf5b2dc00e3f872e5315ee2614` | UNCHANGED (회귀만 확인) |
| Desktop Inference Engine | `AGPilot0010` | `70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7` | UNCHANGED (회귀만 확인) |
| PKPilot0026 (신규 연동 후보) | `PKPilot0026` | `beta @ 9ad9dc3acc95f4988534b9db624d8a1d4fdfcdeb` | WP-C (PO 결정 후 고정 핀/tarball 확정) |

---

## 3. Work Package 구성 및 실행 순서

근거: [기존 구현 조사](01_EXISTING_IMPLEMENTATION_AUDIT.md) · [Capability Delta Audit](CAPABILITY_DELTA_AUDIT.md) · [Upstream & PKPilot0026 평가](03_UPSTREAM_AND_PKPILOT0026_EVALUATION.md) · [Architecture Contract](ARCHITECTURE_CONTRACT.md)

| 순서 | WP | 소유 컴포넌트 | 핵심 납품물 및 완료 조건 |
| --- | --- | --- | --- |
| **0** | **Phase 0 · 계약 동결** | Research-Hub (PO 승인) | `ARCHITECTURE_CONTRACT.md`, `ACCEPTANCE_MATRIX.md`, `PKPilot0026` 핀/연동 옵션(Option 1 MCP 어댑터 vs Option 2) 확정, S05 QA2 기준선 회귀 테스트셋 고정 |
| **1** | **WP-A · 공통 계약 & 활성화 정합화** | AGCore · Desktop | (1) Desktop `supervisor.py`에 `AGCORE_CANVAS_*` 및 `state_dir/canvas` 격리 연결(`503 canvas_disabled` 결함 해소), (2) `ArtifactEnvelope` additive 투영 API/SSE 정렬, (3) Canvas↔Workspace 바인딩·충돌(`409`)·비파괴 복원(`actor=user`, 새 revision append) 통합 테스트 PASS |
| **2** | **WP-B · 검증 폐루프 (DeliveryGate + Verify)** | AGCore · AGTools | (1) `DeliveryGate`에 Canvas Artifact(`art_*`) read-back·SHA-256·포맷 바닥 검증 추가, (2) `artifact.verify` 결과와 근거 PNG를 `(artifact_id, revision, content_hash)`에 고정 결합 및 revision 변경 시 `stale` 처리, (3) 복원 직후 자동 무결성 재검증 PASS |
| **3** | **WP-C · PKPilot0026 Office 엔진 연동** | AGCore · PKPilot0026 어댑터 · AGTools | (1) `@pkpilot0026/mcp-adapter` 기반 MCP 래퍼(Node >= 20) + `OmniToolRuntime` opt-in 등록(DOCX/PPTX 우선, XLSX 조건부), (2) 고수준 파사드/도구 노출 최적화 및 `ActionValidator` 정책 결합, (3) `ArtifactLifecycle` 경유 atomic write + AGTools 시각 검증 연계, (4) 비활성 시 fail-closed 확인 |
| **4** | **WP-D · Frontend 에디터 & 통합 UX** | Frontend · Desktop | (1) CodeMirror 6 + `@codemirror/merge` 로컬 번들 도입(무CDN, 한국어 IME 검증), (2) `CanvasPanel` + `WorkspaceFilePreview` 통합 Artifact Inspector(조회·편집·AI Proposal Diff·검증 배지/근거·버전 이력/복원), (3) HTML `sandbox=""` 보안 회귀 0건, (4) Desktop/Server 양쪽 브라우저 E2E 스모크 PASS |
| **5** | **통합 인계 · Muse 독립 QA** | Engineering → Muse QA → PO | 실제 Snapshot/Diff, Component Pins, Candidate Release(`b01-s06-artifact-qa1`), Verification Evidence, Rollback 검증 보고서 제출 |

---

## 4. Gate A~D 및 GATE-01~07 수용 기준

### 4.1 Gate A~D (릴리스 게이트)

| Gate | 통과 요건 |
| --- | --- |
| **Gate A · Engineering** | WP-A~D 단위/통합/보안 테스트 PASS, Architecture 위반(별도 Runtime, C-FIX-06 우회, CDN 외부 호출) 0건, 신규 P0/P1 0건, S05 QA2 회귀 0건 |
| **Gate B · Candidate & Muse QA** | Desktop/Server 후보 조립 + Component Pins + `SHA256SUMS` + 독립 Muse QA 검증(생성→조회→편집→검증→복원 전 경로 실측) |
| **Gate C · Parity & Preservation** | Desktop(macOS/Windows/Linux) ↔ Server 편집 계약 패리티 검증, Office 고보존(preservation) 테스트 PASS, 한국어 IME 및 대용량 파일(512KB) 편집 성능 확인 |
| **Gate D · Formal PO Acceptance** | PO UAT 통과 및 명시적 승인. `main` 병합과 운영 배포는 별도 HOLD |

### 4.2 GATE-01~07 추적표

| Gate | S06 Pre-Dev 현재 상태 | Engineering 완료 시 요구 증적 |
| --- | --- | --- |
| **GATE-01/02** Capability / Impact | **COMPLETE (PRE)** — `01_EXISTING_IMPLEMENTATION_AUDIT.md`, `CAPABILITY_DELTA_AUDIT.md`, `03_UPSTREAM_AND_PKPILOT0026_EVALUATION.md` | 구현 후 실제 변경 파일·SHA 대조 갱신 |
| **GATE-03** Target Contract | **DRAFT** — `ARCHITECTURE_CONTRACT.md` | PO 승인 후 REV.01 동결 |
| **GATE-04** Actual Diff | PENDING (구현 HOLD) | 고정 핀 대비 실제 Diff 및 신규 우회 경로 0건 감사 |
| **GATE-05** Verification | PENDING (구현 HOLD) | 단위/통합/보안/브라우저/Office 보존/롤백 실측 증적 |
| **GATE-06** SSoT | IN PROGRESS (`feat/b01-s06-artifact`) | Research-Hub 최종 Manifest·Pins·Evidence 연결 |
| **GATE-07** PO Review | PENDING (PO 승인 대기) | Engineering 인수 + Muse QA 판정 + PO UAT |

---

## 5. PO 의사결정 요청 사항 (Engineering GO 선행 조건)

S06 Engineering 착수(PO 승인) 시 아래 3개 항목에 대한 PO 결정을 요청한다.

1. **WP 범위 확정**: WP-A(공통 계약/Desktop Canvas 활성화) + WP-B(검증 폐루프) + WP-C(PKPilot0026 연동) + WP-D(CodeMirror 6 및 통합 UI)를 단일 S06 릴리스로 일괄 착수할지, **Phase 1(WP-A/B/D) → Phase 2(WP-C PKPilot0026)**로 단계적 착수할지 결정.
2. **PKPilot0026 기준 핀 고정**: `PKPilot0026`의 `beta` 브랜치에서 S06 연동용 고정 태그/tarball을 발행할지, 그리고 `XLSX_MANIFEST` 통합을 S06 필수 범위에 포함할지(기본 제안: DOCX/PPTX 1차, XLSX 조건부) 결정.
3. **Markdown WYSIWYG / Mermaid·KaTeX 범위**: S06 1차에서 CodeMirror 6 + 기존 `react-markdown` 분할 미리보기로 고정하고 TipTap WYSIWYG는 DEFER하는 제안 승인 여부.

---

**현재 상태: PRE-DEVELOPMENT COMPLETE · PRODUCT IMPLEMENTATION HOLD (PO 승인 대기).**
