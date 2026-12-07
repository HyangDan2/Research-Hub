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
