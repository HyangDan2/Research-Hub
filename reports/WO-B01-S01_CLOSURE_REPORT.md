# WO-B01-S01 — Stage 01 Closure Report (Workspace Foundation)

- **Date:** 2026-12-08
- **Branch:** `feat/b01-s01`
- **Status:** Stage 01 (U1.1~U1.5) Complete · Downstream Assembled & Beta Deployed · **PO UAT Requested**
- **Governance Holds:** Stage 02: **HOLD** · Main Merge: **HOLD** · Production Deployment: **HOLD**
- **Contract Lock:** `docs/WO-B01-S01_CONTRACT_LOCK.md`
- **Release Manifest:** `releases/B0.1-S01_RELEASE_MANIFEST.json`

## 1. Unit Completion & Immutable Commit SHAs (`AGPilot0005` / `AGPilot0011`)

| Unit | Scope | Repo & Commit SHA | Key Changes |
| :--- | :--- | :--- | :--- |
| **U1.1** | Workspace CRUD | `AGPilot0005` `27f732ef992304eec7926aa51560fb422907c6e9` | `server_managed` blob `reopen_workspace` 지원, External(`server_mounted_folder`) `disconnect` 시 호스트 파일 삭제 영구 차단, LLM/AGTools 비연결 CRUD E2E |
| **U1.2** | File / Folder CRUD | `AGPilot0005` `2731bf07b03890153262d529d03762232636f885` + `71b737afc0ccc7fcf31b23d4d8ea1cccc7e63f8a` | `store.py` v2→v3 Migration (`normalized_name` NFC + `casefold_name` Unicode casefold Partial Unique Index, 기존 v2 DB 무손실 마이그레이션), Cross-OS 예약문자/장치명/Traversal/Symlink 차단, Soft Delete 후 동일명 재생성 |
| **U1.3** | Session–Workspace Binding | `AGPilot0005` `44f5ebca5273de03889ad80d23d731b4d62398fd` | Composite Scope Key (`tenant, owner, service, conversation`) 검증 강화, 임의 Scope 기본값 차단, NULL Binding 유지, Cross-tenant/Cross-service Binding 차단 |
| **U1.4** | File Identity / Revision / Scope | `AGPilot0005` `274529b83a293266f07a6f3f2fe7468184cc7174` | `WorkspaceWriteRequest.expected_revision` CAS, `update_file` Rename+Move 원자적 락/CAS 체이닝, Folder-backed Pre-write External File Validation(디스크 SHA-256 `content_hash` 검증 → 외부 수정 시 덮어쓰기 거부 + 메타데이터 조정 + `409 CONTENT_CONFLICT`) |
| **U1.5** | Workspace Persistence & Recovery | `AGPilot0005` `5161e93bd8fc380d6681b8e8e7280eb55a809854` · `AGPilot0011` `5b321bfb068c5ffc418b8f635a0fd54106e72d0b` | AGCore 소유 폴더 temp(`.agcore-tmp.*.part`) 선별 정리 + `recover()` 멱등성 보강, 9종 자동화 Fault Injection 스위트(실제 Subprocess 강제종료·재시작 포함), Frontend `WorkspaceWriteRequest.expected_revision` 계약 정렬 |

Frozen Repositories (0 lines modified): `AGPilot0006` (`a3fa49a599d915537d034466668e16b3a4ea2f0f`), `AGPilot0010` (`3b9465972a4d9bf365c2f5567c19de842ac5624e`), `CDXPilot0007` (`bbc97e86134946da68399d767daba7b3609fd879`).

## 2. Verification Results (Fault Injection vs Product E2E Separated)

### A. Unit Regression & Automated Fault Injection (Test Harness — 0 Production Mocks)
- **AGPilot0005 Full Stage 01 + Prior Regression (17 suites):** **134/134 PASSED** (`4.58s`)
  - U1.1~U1.5 신규 테스트 21개 전수 PASS + 기존 R35/R36/Canvas/Planner 113개 전수 PASS
- **9-Scenario Automated Fault Injection (`tests/test_b01_s01_u15_persistence_recovery_fault_injection.py`):** **9/9 PASSED** (실패 이후 DB + Filesystem 정합성까지 검증)
  1. `FI-01` Temp write mid-stream I/O error → rev 1 보존, temp 0건
  2. `FI-02` Real subprocess `os._exit(137)` after blob stage before DB commit → `recover()` orphan blob 제거, rev 1 보존
  3. `FI-03` Real subprocess `os._exit(137)` after folder replace before metadata commit → 재기동 후 외부 변경 감지 및 덮어쓰기 거부
  4. `FI-04` Concurrent same-revision mutation → 정확히 1건만 성공, 3건 `409 REVISION_CONFLICT`
  5. `FI-05` Disk Full (`OSError(ENOSPC)`) → DB 및 rev 1 무손상
  6. `FI-06` SQLite write failure (`OperationalError`) → `recover()` 후 rev 1 무손상
  7. `FI-07` Workspace root inaccessible → `recover()` 자동 Close, 메타데이터 보존
  8. `FI-08` External file modification before write → 덮어쓰기 거부(`409 CONTENT_CONFLICT`), 메타데이터 조정, 원본 보존
  9. `FI-09` Crash mid-`recover()` + repeated `recover()` → 멱등성 확인, AGCore 소유 `.agcore-tmp.*.part`만 제거(사용자 `.part` 보존)
- **HD2AI Frontend (`AGPilot0011`):** `npx tsc -b` **0 errors**, `VITE_BASE_PATH=/admin/hd2ai-beta/ npx vite build` **PASS** (Monochrome UI 유지)

### B. Real Product E2E (Live Server Beta & Local Standalone Desktop)
- **HD2AI Pi Beta (`https://hd2lab.duckdns.org/admin/hd2ai-beta/`):**
  - 실제 Pi 기존 v2 SQLite DB → v3 마이그레이션 무손실 기동 확인 (`71b737a`, `b01-s01-fixed`)
  - `hd2lab-agcore`, `hd2lab-agtools`, `hd2lab-agcore-public`, `hd2lab-ai-gateway` **4/4 `active`**
  - Live Pi Beta E2E: `POST /workspaces` → `close` → `reopen` → `PUT /file` (rev 1) → `PUT /file` (`expected_revision: 1` → rev 2) → `DELETE` **PASS**
  - Production (`/HD2AI/`, `hd2lab-agcore-public` 8201) **미변경 유지**
- **HDAI Standalone Desktop (`AGPilot0017/dist/HDAI.app`):**
  - `start` 4/4 `ok` → `POST /workspaces` → `close` → `reopen` → `PUT /file` rev 1 → `expected_revision: 1` rev 2 → `stop` (`ORPHAN_PROCESSES: 0`) **PASS**

## 3. Explicit Concurrency / TOCTOU Limitation (Final Amendment §2)

- AGCore의 `workspace_lock`은 프로세스 내부 락이므로, Folder-backed(`server_mounted_folder`) 환경에서 Pre-write Content Hash 검증 직후 `os.replace` 실행 직전의 극소 시간창(TOCTOU window)에 **외부 OS 프로세스**가 동일 파일을 변경하는 경우까지 OS 레벨에서 원천 차단할 수는 없습니다.
- AGCore 내부 동시 요청은 `workspace_lock` + SQLite CAS로 100% 직렬화되며, Pre-write 시점에 감지된 외부 변경은 자동 덮어쓰기 없이 `409 CONTENT_CONFLICT` + 메타데이터 조정으로 안전하게 차단합니다.

---

## 4. WO-B01-S01-HF01 — Workspace UI & Binding Alignment Addendum

- **Hotfix Commits:**
  - `AGPilot0011` (`feat/b01-s01`): `705e8aa66d4d5052dfac041b6ba0dbb50c19b6a6`
  - `AGPilot0017` (`main`): `1a5263f88174fd81833ced68a5a7b17e2feb69e7`
  - Frozen Repos (0 lines modified): `AGPilot0005` (`71b737a`), `AGPilot0006` (`a3fa49a`), `AGPilot0010` (`3b94659`), `CDXPilot0007` (`bbc97e8`)
- **Root Cause Identified:**
  - `App.tsx`, `runtimeProfile.ts`, `provider.ts`, `workspaceHost.ts`에 하드코딩된 `runtimeProfile?.id === 'beta'` 분기가 존재하여, 정적 배포된 Pi Beta(`window.__HD2AI_PROFILE__ === undefined`)와 HDAI Desktop(`id: "desktop"`) 양쪽 모두에서 `workspaceSessionsEnabled`가 `false`로 평가되어 Legacy 전역 Workspace UI(`legacyWorkspace`, `hd2ai_workspace_active_v1`, 좌하단 전역 버튼)로 진입하던 결함을 제거했습니다.
  - `AGPilot0017/hdai/shell.py`에 로컬 루프백 `/auth/session` 엔드포인트를 추가하고 `scripts/assemble_b01.sh`에 `VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true VITE_ENABLE_SESSION_ATTACHMENTS=true` 플래그를 반영해 HDAI와 HD2AI가 동일한 Session–Workspace Binding 계약을 공유하도록 정렬했습니다.
- **Detail Evidence & Matrix:** `evidence/b01-s01/hf01/HF01_VERIFICATION_MATRIX.md` 및 `evidence/b01-s01/hf01/hdai_desktop_hf01_verified.png` 참조.
- **Deployment & Rollback:**
  - **Pi Beta:** `/var/www/HD2Lab/hd2ai-beta` → `/var/www/releases/hd2ai-beta/b01-s01-hf01-705e8aa` (`index-D7h9W3Bi.js`, `index-D0MVnT8-.css`, Monochrome 유지). 롤백 명령: `sudo ln -sfn /var/www/releases/hd2ai-beta/b01-s01-5b321bf /var/www/HD2Lab/hd2ai-beta`
  - **Production:** `/HD2AI/` 및 `hd2lab-agcore-public.service` (8201) 100% 미변경 유지 (`HTTP 200 OK` 확인).
  - **HDAI Desktop:** `AGPilot0017/dist/HDAI.app` 재조립 완료 (`index-CqfZmfAa.js`, `index-D0MVnT8-.css`).

---

## 5. WO-B01-S01-CLOSURE Addendum (2026-12-08, Claude)

> **정정 (Checkpoint 1 독립 감사):**
> - F-INT03-01 → LB-01(도달 불가 legacy, 수정 안 함).
> - O-4 교정안 제출.
> - 전체 테스트의 S01 신규 실패 2건(R-01·R-02)을 식별했다.
> - 상세는 `evidence/b01-int01/cp1-audit/CP1_AUDIT_CORRECTION.md`에 있다.

### S01-C01 잔여 검증

| 항목 | 결과 | 유형 | 근거 |
| --- | --- | --- | --- |
| HF14 Legacy LocalStorage Key Cleanup | **PASS** | Real Browser (Chromium, Desktop Candidate) | `hd2ai_workspace_active_v1` 주입 → reload → 제거됨. 무관한 키는 보존. 이전 상태 "SANDBOX-BLOCKED" 해소 |
| HF17 Pi Beta 인증 UI UAT | **UAT REQUIRED** | — | 관리자 로그인이 필요하다. 302 게이트·정적 자산 응답만으로는 PASS로 처리하지 않는다. |
| Session–Workspace Binding | **PASS** | Real Product API (Beta Candidate, 비LLM) + Unit | 바인딩 200, 재바인딩 409 `conversation_workspace_conflict`, 타인 workspace 404, NULL 바인딩 200 |
| Workspace CRUD | **PASS** | Real Product API (Desktop + Beta Candidate) | create/close/reopen/delete |
| File / Folder CRUD | **PASS** | Real Product API + Unit | rev1→2, stale 409 `revision_conflict`, folder 201 |
| Desktop / Server 정합성 | **PASS** | Real Product API | Desktop과 Beta에서 같은 API·같은 결과 |
| Persistence / Recovery | **PASS** (Unit + Fault Injection 9/9) / Live 재시작 복구는 기존 S01 E2E 기록 | Unit | `test_b01_s01_u15_*` |
| 회귀 | **134/134 PASSED** (선택 17 suites) | Unit | 17 suites (R36 12 suites 113 + S01 21). 이 보고서 §2-A 수치를 재현. **정정:** 전체 수집 가능 테스트에서는 S01 신규 실패 2건(R-01·R-02)이 있다. 기준선 `e2cc8ad` 대비 |

### S01-C02 Architecture Preservation

- Frontend `705e8aa`: 하드코딩 제품 분기(`runtimeProfile.id === 'beta'|'desktop'`) 0건. Legacy 전역 Workspace 키는 정리용 상수로만 남아 있다.
- Monochrome CSS `index-D0MVnT8-.css`는 Desktop·Beta 공통이다.
- 제품 격리 확인: 타 서비스 403(`workspace_disabled_for_service`), 타 사용자 404, proxy secret이 없으면 401.
- AGCore·AGTools·Frontend 코드 변경 0. Sole Workspace Authority·Composite Scope·CAS·Migration 계약에 변경이 없다.

### S01-C03 Residual Fix

- S01 범위에서 새로 수정한 코드는 없다.
- 교정 후보(모두 승인 필요, 미적용):
  - ~~F-INT03-01~~ → **LB-01**: 실제 Entry에서 도달할 수 없는 legacy 코드다. 수정하지 않는다(수정안 반려).
  - **O-4**: `AGPilot0017/scripts/assemble_b01.sh`가 Frontend를 작업 트리에서 빌드하고 공유 `.venv`를 symlink한다. 재현성 한정 교정안을 제출했다(`evidence/b01-int01/cp1-audit/O-4_assemble_b01_proposal.diff`, 미적용).
  - **R-01 / R-02**: S01 변경(`27f732e`, `2731bf0`)과 legacy R2 테스트 기대값이 충돌한다. 미수정이며 PO 판단이 필요하다.
- 문서 정정(O-3): §2-A의 Beta 빌드 명령은 실제로 `VITE_BASE_PATH=/admin/hd2ai-beta/ VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true VITE_ENABLE_SESSION_ATTACHMENTS=true vite build`였다. 이 명령으로 빌드하면 배포본 16개 파일과 sha256까지 같다.

### S01-C04 Closure 정보

- **최종 S01 Candidate Baseline:** AGCore `71b737a`, AGTools `a3fa49a`, HD2AI `705e8aa`, Desktop `1a5263f`. 이 baseline은 Pi Beta 운영 배포본과 파일 해시가 같다.
- **Known Limitations:**
  - TOCTOU (§3).
  - Desktop 로컬 쉘의 `/theme-toggle.js` SPA fallback 오류, 로컬 Canvas 503 (HF01 handoff 관찰과 같음).
  - AGCore 전체 테스트 실패: 53 failed / 63 errors. **정정:** 이 중 114건은 기준선과 같은 기존 실패다(대부분 R36 legacy 제거 후 미정리, 수정 금지). 2건은 S01 신규 실패다(R-01·R-02).
- **Pending Verification:** HF17 Pi Beta 인증 UI (UAT REQUIRED), 실제 LLM 경유 Workspace 동작 (NOT VERIFIED, PO 지시로 실제 호출 금지).
- **PO 승인 요청:** **Stage 01 종결 승인**. Claude는 Stage 01을 CLOSED로 처리하지 않는다. S02는 승인 전까지 HOLD다.

## 6. WO-B01-S01-HF02 — Final Baseline Alignment Addendum (2026-12-09, Claude)

> Checkpoint 1은 **HOLD를 유지**한다. Stage 01은 CLOSED가 아니다. S02는 착수하지 않았다. 상세: `reports/WO-B01-S01-HF02_CLOSURE_REPORT.md`.

| FIX | 결과 | Commit |
|---|---|---|
| FIX-01 R-01 | 테스트를 S01 계약에 맞게 정정했다. 원본 삭제는 opt-in·confirm과 관계없이 거부(`SOURCE_DELETE_NOT_PERMITTED`)되고, 정상 disconnect 후에도 원본이 보존된다. Production 코드는 변경하지 않았다. | AGCore `6541e1a` |
| FIX-02 R-02 | Workspace 표시 이름의 trim을 복원했다(`validate_display_name`). 파일시스템 이름에는 기존 `validate_name`을 그대로 적용한다. | AGCore `6b9469a` |
| FIX-03 Namespace | `builtin.workspace_<op>`를 `workspace.<op>`로 바꿨다(wire `workspace_<op>`). Source, Capability, Handler, Policy는 그대로다. | AGCore `1042037` |
| FIX-04 O-4 | 고정 SHA로 Frontend를 빌드하고, Bundle 전용 Python runtime을 쓰고, editable install을 제거했다. 조립을 2회 수행해 동일한 결과를 확인했다. | Desktop `629a27f`, `487905a` |
| FIX-05 | LB-01을 유지했다. Endpoint 표기를 `POST /api/v1/agent/runs`로 정정했다. 114건은 Baseline Backlog로 둔다. | Research-Hub |

- 회귀: 전체 Suite 682 passed / 51 failed / 63 errors. Failset은 `e2cc8ad` Baseline의 114건과 동일하다. 신규 실패 0건, R-01·R-02 해소.
- 제품 Smoke(QA-09, LLM 없음): Candidate 앱으로 20/20 PASS. Orphan process 0개, 사용자 데이터 변경 없음.

## 7. Stage 01 종결 (2026-12-10, PO 승인)

PO 결정: **"S01은 Closure, S02로 진입"**. Stage 01은 **CLOSED**다. Checkpoint 2 GO.

| Repo | Branch | 최종 SHA | 비고 |
|---|---|---|---|
| AGPilot0005 AGCore | `feat/b01-s01` | `403bb8b` | HF02-R1 최종. Pi Beta 배포본은 `a362612`(403bb8b 미배포) |
| AGPilot0006 AGTools | `feat/r36-pre` | `a3fa49a` | 동결 |
| AGPilot0011 Frontend | `feat/b01-s01` | `705e8aa` | Pi Beta 배포본과 같음 |
| AGPilot0017 Desktop | `feat/b01-s01-windows` | `27c79d2` | Portable ZIP 4종 |
| AGPilot0010 Gateway | `fix/b01-uat-hf03.1` | `70eb0c3` | 동결, 공유 Gateway 배포 |
| CDXPilot0007 DTA | `feat/b01-net01` | `d3838bb` | 동결 |

- 태그 `b01-s01-final`: AGCore, Frontend, Desktop, Research-Hub.
- S02 분기: 위 SHA에서 `feat/b01-s02`.
- 종결 시 미검증으로 이월: Windows·Linux 실기 실행(NOT VERIFIED), macOS x64(BLOCKED), HF17 Pi Beta 인증 UI(UAT REQUIRED), 실제 LLM 경유 Workspace 동작(NOT VERIFIED).
- 유지되는 HOLD: Main Merge, Production(Public) Deployment.
