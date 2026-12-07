# Handoff Document — WO-B01-S01 & HF01 → Claude 이어받기 인수인계서

- **작성일시:** 2026-12-08 (KST)
- **인계 범위:** `WO-B01-S01` (Stage 01: Workspace Foundation U1.1~U1.5) + `WO-B01-S01-HF01` (Workspace UI & Binding Alignment FIX-01~FIX-06)
- **현재 상태:** 구현·빌드·조립·Pi Beta 배포·로컬 UI E2E 및 증적 갱신 완료 → **PO UAT 대기 중**
- **거버넌스 HOLD (PO 명시적 승인 전 절대 금지):**
  - `Stage 02` 착수: **HOLD**
  - `main` 브랜치 머지: **HOLD**
  - Production 배포 (`/HD2AI/`, `hd2lab-agcore-public.service` 8201): **HOLD**

---

## 1. 전체 저장소 현황 (2026-12-08 실측 기준, 7/7 Clean & Pushed)

로컬 워크스페이스 루트: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE`  
공통 Python 3.12 가상환경: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/.venv`

| 저장소 | 역할 | 브랜치 | HEAD SHA | Dirty | HF01 정책 |
| :--- | :--- | :--- | :--- | :---: | :--- |
| `AGPilot0005` | AGCore (Backend / Workspace Engine) | `feat/b01-s01` | `71b737a` | 0 | **FROZEN** (U1.1~U1.5 완료) |
| `AGPilot0011` | HD2AI / Shared Frontend (`hd2ai-beta`) | `feat/b01-s01` | `705e8aa` | 0 | **HF01 반영 완료** |
| `AGPilot0017` | HDAI Standalone Desktop (macOS) | `main` | `1a5263f` | 0 | **HF01 조립 완료 (`dist/HDAI.app`)** |
| `Research-Hub` | 설계·증적·릴리스 매니페스트·인수인계 | `feat/b01-s01` | `73aa44d` (+본 문서) | 0 | **증적 갱신 완료** |
| `AGPilot0006` | AGTools | `feat/r36-pre` | `a3fa49a` | 0 | **FROZEN** |
| `AGPilot0010` | AI Gateway | `recovery/r34-desktop` | `3b94659` | 0 | **FROZEN** |
| `CDXPilot0007` | DTA (Local Model Runtime) | `refactor/dta-model-runtime` | `bbc97e8` | 0 | **FROZEN** |

---

## 2. 지금까지 완료된 작업 요약

### A. `WO-B01-S01` (Stage 01 — Workspace Foundation, `AGPilot0005` `71b737a`)
- **U1.1 (Workspace CRUD):** `server_managed` blob `reopen_workspace` 지원, External(`server_mounted_folder`) `disconnect` 시 호스트 원본 파일 삭제 영구 차단(`SOURCE_DELETE_NOT_PERMITTED`).
- **U1.2 (File/Folder CRUD + Cross-OS):** SQLite v2→v3 무손실 마이그레이션 (`normalized_name` NFC + `casefold_name` Unicode casefold Partial Unique Index, 기존 v2 DB 업그레이드 시 인덱스 생성 순서 보정 포함), Cross-OS 예약문자/장치명/Traversal/Symlink 차단, Soft Delete 후 동일명 재생성.
- **U1.3 (Session–Workspace Binding):** Composite Scope Key(`tenant, owner, service, conversation`) 검증 강화, 임의 Scope 기본값 차단, 일반 세션 NULL Binding 유지, Cross-tenant/Cross-service 차단.
- **U1.4 (Identity / Revision / Pre-write Validation):** `expected_revision` CAS, `update_file` Rename+Move 원자적 락/CAS, Folder-backed 쓰기 직전 디스크 SHA-256 `content_hash` 검증(외부 변경 감지 시 덮어쓰기 거부 + 메타데이터 조정 + `409 CONTENT_CONFLICT`).
- **U1.5 (Persistence & Recovery + Fault Injection):** AGCore 소유 temp(`.agcore-tmp.*.part`) 선별 정리, `recover()` 멱등성 보강, 실제 Subprocess `os._exit(137)` 종료·재시작 포함 9종 자동화 Fault Injection 테스트(프로덕션 코드 Mock 0건).

### B. `WO-B01-S01-HF01` (Workspace UI & Binding Alignment, `AGPilot0011` `705e8aa` / `AGPilot0017` `1a5263f`)
- **근본 원인 제거:** `App.tsx`, `runtimeProfile.ts`, `provider.ts`, `workspaceHost.ts`의 하드코딩된 `runtimeProfile?.id === 'beta'` / `'desktop'` 분기를 전면 제거해, 정적 배포된 Pi Beta와 HDAI Desktop 모두 동일한 Session–Workspace Binding 경로(`workspaceSessionsEnabled = workspaceEnabled && orchestratorEnabled && !isPublicChat`)를 타도록 통일.
- **단일 상태 권한:** `legacyWorkspace` 및 `WORKSPACE_ACTIVE_KEY` 읽기/쓰기 제거(앱 시작 시 `localStorage.removeItem('hd2ai_workspace_active_v1')`만 1회 안전 정리). `listWorkspaces()`/`listFiles()` 실패 시 빈 목록으로 마스킹하지 않고 명시적 오류 표시.
- **사이드바 CRUD UX:** 좌하단 레거시 전역 `워크스페이스` 버튼 제거. 좌측 사이드바 `WORKSPACES` (`+ 추가`) + 워크스페이스별 `⋯` 메뉴(`이름 변경`, `워크스페이스 닫기`/`다시 열기`, `연결 해제`) + `+` 새 세션 + `일반 대화` 계층으로 정리. Monochrome 디자인 유지.
- **Explorer & 알림 & Canvas:** 일반 세션에서 컴포저 상단 중복 `WorkspaceChip` 제거, 세션 전환 시 이전 워크스페이스 상세·미리보기 초기화, 비오류 토스트 `3500ms` 자동 닫힘(오류·재시도 알림 유지), Canvas 자동 열림 방지 및 기존 기능 보존.
- **HDAI Desktop Shell (`AGPilot0017`):** `hdai/shell.py`에 로컬 루프백 `/auth/session` 엔드포인트(프로세스별 CSRF 발급) 추가, `scripts/assemble_b01.sh`에 `VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true VITE_ENABLE_SESSION_ATTACHMENTS=true` 반영 후 `dist/HDAI.app` 재조립.

---

## 3. 배포 환경 및 롤백 정보

### A. Raspberry Pi Beta (`hyogidevrsp` — `https://hd2lab.duckdns.org/admin/hd2ai-beta/`)
- **활성 정적 경로:** `/var/www/HD2Lab/hd2ai-beta` → `/var/www/releases/hd2ai-beta/b01-s01-hf01-705e8aa`
  - Assets: `assets/index-D7h9W3Bi.js`, `assets/index-D0MVnT8-.css` (`VITE_BASE_PATH=/admin/hd2ai-beta/` 검증 완료)
  - **즉시 롤백 명령:** `sudo ln -sfn /var/www/releases/hd2ai-beta/b01-s01-5b321bf /var/www/HD2Lab/hd2ai-beta`
- **백엔드 서비스 (4/4 `active`):**
  - `hd2lab-agcore.service` (`8200`, Beta): `AGPilot0005` `71b737a`, SQLite v3 마이그레이션 완료
  - `hd2lab-agtools.service` (`8006`): `AGPilot0006` `a3fa49a`
  - `hd2lab-agcore-public.service` (`8201`, **Production**): **미변경 유지 — 절대 건드리지 말 것**
  - `nginx.service`: `/admin/hd2ai-beta/` 인증 게이트(`HTTP 302`) 및 `/HD2AI/`(`HTTP 200`) 정상
- **배포 주의사항:** macOS에서 `tar` 생성 시 `COPYFILE_DISABLE=1`을 반드시 붙여 `._*` AppleDouble 파일 유입을 방지할 것.

### B. HDAI Standalone Desktop (macOS)
- **조립 산출물:** `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0017/dist/HDAI.app`
  - Assets: `assets/index-CqfZmfAa.js`, `assets/index-D0MVnT8-.css` (`VITE_BASE_PATH=/`)
- **로컬 실행/중지 (격리 state-dir 예시):**
  ```bash
  PYTHONPATH=/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0017/dist/HDAI.app/Contents/Resources \
    /Users/jaehyukshim/AGWS/HDAI-R36-PRE/.venv/bin/python -m hdai.cli --state-dir /tmp/hdai-uat start --no-open
  # 종료:
  PYTHONPATH=/Users/jaehyukshim/AGWS/HDAI-R36-PRE/AGPilot0017/dist/HDAI.app/Contents/Resources \
    /Users/jaehyukshim/AGWS/HDAI-R36-PRE/.venv/bin/python -m hdai.cli --state-dir /tmp/hdai-uat stop
  ```

---

## 4. 검증 현황 및 미실행/주의사항

### 실행 완료 (PASS)
- `AGPilot0011` 정적 감사(`legacyWorkspace`, `runtimeProfile?.id === 'beta'`, `WORKSPACE_ACTIVE_KEY` **0건**), `npx tsc -b` **0 errors**, Beta & Desktop `vite build` **PASS**.
- `AGPilot0005` Stage 01 테스트 (`tests/test_b01_s01_u11..u15`): **21/21 PASSED** (`0.95s`, 9종 Fault Injection 포함).
- `HDAI.app` 로컬 실제 브라우저 UI E2E (`http://127.0.0.1:8780/`): `HF-01`~`HF-13`, `HF-15`, `HF-16` **PASS** (증적 스크린샷: `Research-Hub/evidence/b01-s01/hf01/hdai_desktop_hf01_verified.png`).

### 미실행 / PO UAT 확인 필요 항목
1. **`HF-14` (`localStorage` 잔존 키 런타임 주입 검증):** 코드 구현은 완료(`App.tsx` 시작 `useEffect`에서 `hd2ai_workspace_active_v1` 삭제). 브라우저 샌드박스에서 `page.evaluate`/`localStorage` 주입이 차단되어 런타임 주입 테스트는 미실행 상태.
2. **`HF-17` (Pi Beta 인증 브라우저 UI 클릭 검증):** 배포·자산·인증 게이트(`HTTP 302`) 확인 완료. 실제 관리자 로그인 후 클릭 UAT는 PO 진행 대상.

### 관측된 부수 참고 사항 (Out-of-Scope, 추후 단계 참고)
- HDAI 로컬 쉘(`http://127.0.0.1:8780/`) 브라우저 콘솔에서:
  - `/theme-toggle.js` 요청이 SPA fallback HTML을 받아 `Unexpected token '<'` 콘솔 오류 발생 (Pi 서버 루트 자산이 로컬 데스크톱 쉘에 부재).
  - `/api/v1/canvas/*`가 로컬 AGCore에서 `503 Service Unavailable` (로컬 Canvas 백엔드 미활성 상태), `/api/v1/agent/runs/status` `404`.
- AGCore `workspace_lock`은 프로세스 내부 락이므로 Folder-backed 외부 OS 프로세스와의 극소 TOCTOU 창은 원천 차단 불가 (Final Amendment §2에 제한 사항으로 명시됨).

---

## 5. 아키텍처 헌법 및 작업 규칙 (필수 준수)

1. **Sole Architecture & Single Entry:** 모든 에이전트 실행은 AGCore `POST /api/v1/agent/runs` 단일 진입점만 사용. Direct Gateway fallback / Mock fallback 금지.
2. **Sole Workspace State Authority:** 워크스페이스 활성 상태는 `activeSession?.workspaceId` + AGCore DB만 신뢰. `legacyWorkspace` / 전역 `localStorage` 키 / `runtimeProfile?.id === 'beta'` 제품 분기 재도입 금지.
3. **Freeze 준수:** `AGPilot0005`, `AGPilot0006`, `AGPilot0010`, `CDXPilot0007` 수정이 필요하면 즉시 중단하고 PO 승인 요청.
4. **프런트엔드 빌드 규약 (`AGENTS.md`):**
   - 공개 HD2AI: `VITE_BASE_PATH=/HD2AI/`
   - 관리자 HD2AI Beta: `VITE_BASE_PATH=/admin/hd2ai-beta/`
   - HDAI Desktop: `VITE_BASE_PATH=/`
   - 배포 전 `dist/index.html` 내 자산 경로(`src`, `href`) 서브패스 포함 여부 필수 검증.
5. **예외/도구 설계 규약:** 시스템 규약 예외 임의 하드코딩 금지(ADR 선결), 에이전트 도구 선택은 모델 자율 판단(특정 도메인/키워드 정규식 하드코딩 금지), 비밀/인증서/로그 추적 금지.

---

## 6. 다음 작업 (Claude 착수 가이드)

1. **PO UAT 피드백 수신:**
   - Pi Beta(`https://hd2lab.duckdns.org/admin/hd2ai-beta/`, `Cmd+Shift+R`) 및 `HDAI.app` UAT 결과 확인.
   - UI 결함 발견 시 `AGPilot0011` (`feat/b01-s01`)에서 수정 → 재빌드 → `AGPilot0017` 재조립 & Pi Beta 재배포.
2. **PO UAT Go 승인 후:**
   - PO로부터 `WO-B01-S02` (Stage 02) 워크오더 수령 후 착수.
   - PO의 명시적 승인 없이는 `main` 머지 및 Production(`/HD2AI/`, 8201) 배포를 진행하지 않는다.

## 7. 핵심 증적 및 문서 경로

- Release Manifest: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/Research-Hub/releases/B0.1-S01_RELEASE_MANIFEST.json`
- Stage 01 + HF01 Closure Report: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/Research-Hub/reports/WO-B01-S01_CLOSURE_REPORT.md`
- Stage 01 Contract Lock: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/Research-Hub/docs/WO-B01-S01_CONTRACT_LOCK.md`
- HF01 Verification Matrix: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/Research-Hub/evidence/b01-s01/hf01/HF01_VERIFICATION_MATRIX.md`
- HF01 Verified UI Screenshot: `/Users/jaehyukshim/AGWS/HDAI-R36-PRE/Research-Hub/evidence/b01-s01/hf01/hdai_desktop_hf01_verified.png`
