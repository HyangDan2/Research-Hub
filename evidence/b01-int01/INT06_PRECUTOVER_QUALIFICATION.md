# INT-06 — Pre-Cutover Qualification (Candidate 격리 환경)

- 일시: 2026-12-08 · 제약: PO 정정 지시에 따라 실제 LLM, Provider, Probe 호출은 0회다.
> **정정 (2026-12-08, Checkpoint 1 독립 감사):** Public/Solver/Beta-QA 행, AGCore 전체 테스트 행, F-INT03-01 표기를 정정했다. 상세는 `cp1-audit/CP1_AUDIT_CORRECTION.md` §1·§2·§5에 있다.

- 판정: **격리 검증 PASS** (Regression / Contract / 비LLM E2E / Rollback). Real Provider E2E와 Pi 인증 UI UAT는 **NOT VERIFIED / UAT REQUIRED**.

## 1. Candidate Qualification Matrix

| 영역 | 검증 | 유형 | 결과 |
| --- | --- | --- | --- |
| Gateway Regression | pytest 124 passed / 2 skipped | Unit + Mock | PASS (skip 2 = 배포 스크립트 부재, NOT VERIFIED) |
| DTA Regression | pytest 105 passed (엔진 3b94659·5806381 각각) | Unit + Mock + Real loopback | PASS |
| AGCore Regression | S01 17 suites **134/134** (R36 12 suites 113 + S01 21). 기존 Closure Report 수치를 재현 | Unit + Fault Injection | PASS |
| AGCore 전체 수집 가능 테스트 | 651 passed / 53 failed / 63 errors. 기준선 `e2cc8ad`는 632 / 51 / 63 | Unit | **정정:** 기존 실패 114건은 기준선과 같다(대부분 R36 legacy 제거 후 미정리 테스트, 수정 금지). **S01 신규 실패 2건**(R-01, R-02)이 있다. NET01과는 무관하다. `cp1-audit/REGRESSION_FAILSET.md` |
| Prompt Passthrough · Tool Schema · Stream · task_instructions | AGCore 실코드 → Gateway 실코드 → Mock Provider 2단계 캡처 | Contract | Gateway PASS. Candidate와 운영 payload가 같다. (정정: F-INT03-01은 도달 불가 legacy → LB-01) |
| Overflow reject · Persona 충돌 · Caller 인증 | Candidate UDS 실호출 | Integration | PASS (422·422·403) |
| Public / Solver / Beta-QA 호환 | 운영 정책 rev 141 사본. **정정: 합성 caller body 2종**(system_user, history+stream), route당 2 case. 스크립트 `int03-capture/int06_routes_capture.py`, 결과 `int06_cand.json`·`int06_prod.json`(제출 누락분 보완) | Contract | PASS. 6개 case 모두 Candidate와 운영 payload가 같다. 실제 caller 형태(tools, task_instructions, 이미지)는 NOT VERIFIED |
| Model Management · Registry 보존 | 운영 정책·상태 사본으로 관리 API 9종 호출 | Integration (Mock auth) | PASS. 기존 데이터가 같고, 파일 쓰기와 비밀 노출이 없다. |
| Desktop Assembly E2E | Workspace 생성·close·reopen·rev1→2·stale 409·삭제, stop 후 orphan 0 | Real Product (비LLM) | PASS |
| Beta Candidate E2E | Workspace CRUD·CAS·Folder, Session–Workspace Binding, proxy secret 없으면 401, 타 서비스 403·타 사용자 404 | Real Product API (비LLM) | PASS |
| HF14 Legacy Key Cleanup | 실 Chromium에서 키 주입 → reload → 제거, 무관한 키 보존 | Real Browser | PASS |
| Runtime SHA / Config | 운영: `INT02_RUNTIME_BASELINE.md`. Candidate: `INT05_CANDIDATE_ASSEMBLY.md` | Static | PASS |
| Rollback | 아래 §2 | Real (격리) | PASS |
| 성능 Regression | Candidate·운영 코드 각각 `/limits` 100회 | Real (격리) | PASS (p50 2.8–2.9 ms vs 3.2 ms) |
| Real Provider E2E | — | — | **NOT VERIFIED** (PO 지시: 조립 후 제품 E2E에서만 수행) |
| 실제 LAN 모델 등록·추론 (DTA) | — | — | **NOT VERIFIED** |
| Pi Beta 인증 UI (HF17) | — | — | **UAT REQUIRED** (관리자 로그인이 필요해 Claude가 수행할 수 없다) |

## 2. Rollback 검증 (격리 소켓에서 실제 절차 수행)

| 시점 | 실행 코드 | health | beta limits | public(beta token) | 신규 관리 API | `/limits` p50/p95 |
| --- | --- | --- | --- | --- | --- | --- |
| T0 | Candidate `5806381` | 200 | 200 | 403 | 401(인증 요구) | 2.9 / 3.1 ms |
| T1 | **Rollback** → `3b94659` (운영 릴리스·런타임, 읽기 전용) | 200 | 200 | 403 | 404(구버전) | 3.2 / 4.4 ms |
| T2 | 재적용 → `5806381` | 200 | 200 | 403 | 401 | 2.8 / 3.0 ms |

- 정책 사본 sha256은 전후가 같다(`2214f5a7…`). 전환 중에도 Beta Candidate AGCore는 `gateway_connected:true`를 유지했다.
- 운영 Gateway·AGCore·Public은 내내 active였고 변경이 없다.

## 3. Deployment Plan (INT-07, PO Cutover 승인 후에만)

1. 승인된 Candidate SHA를 재확인한다: Gateway `5806381`, 엔진 소스 `5806381`.
2. 백업: `/opt/hd2lab-ai-gateway/current` 링크 대상, drop-in `98-gw01-r36-runtime.conf`, `gateway.json`·`model-checks.json`·`custom-keys.json`·`registry-requests.json`·`usage.sqlite3`.
3. 새 릴리스 `releases/r37-5806381`과 런타임 `runtimes/r37-5806381`(r36 venv 복제 + 엔진 교체. INT-05와 같은 절차, 의존성 변경 없음)을 준비한다.
4. drop-in으로 ExecStart를 새 런타임으로 바꾸고, `current`를 새 릴리스로 전환한다 → `daemon-reload` → Gateway 재시작.
5. 확인: health, Beta/Public/Solver limits, Public·Solver smoke, 실제 로그인 UI UAT, 실제 Prompt Passthrough·LLM E2E(PO가 호출 범위를 승인한 경우에만).
6. 실제 배포 SHA와 설정을 Release Manifest의 `deployed_runtime`에 기록한다.
- 주의(O-2): 자동 Model Check가 재기동 10초 뒤 검사 기한(24h)이 지난 모델을 실제 Provider로 probe한다. Cutover 직전 `model-checks.json` 상태와 호출 예상치를 PO에 보고한다.

## 4. Rollback Plan

1. `current`를 `releases/r36-3b94659`로 되돌리고 drop-in을 `98-gw01-r36-runtime.conf`로 복구한다 → `daemon-reload` → 재시작.
2. 정책·상태 파일은 백업본으로 복원한다(이번 Candidate는 정책을 쓰지 않았다).
3. 이 절차는 §2에서 격리 소켓으로 실행해 검증했다(T0→T1→T2).
