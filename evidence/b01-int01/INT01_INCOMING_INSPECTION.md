# INT-01 — NET01 Incoming Inspection

- 일시: 2026-12-08 KST · 수행: Claude (Intelligence & Integration Layer)
- 대상(Pinned, Immutable): Gateway `AGPilot0010 @ 5806381939592b0ec5d2ae85fb20d381d8b4dd26`, DTA `CDXPilot0007 @ d3838bbf884bda04e66be828f042a0d3f20430b6`
- 방식: 각 SHA를 detached worktree로 고정하고 저장소별 격리 venv에서 실행했다. Merge·Cherry-pick·수정 없음.
- 판정: **PASS (Mock / Unit / jsdom 범위)** · 결함 0건 · 관찰 1건(O-1)

## 1. Diff 범위

| 구성요소 | 기준 → 후보 | 커밋 | 파일 | 변경 |
| --- | --- | --- | --- | --- |
| Gateway | `3b94659` → `5806381` | 1 | 13 | +1383 / −32 |
| DTA | `bbc97e8` → `d3838bb` | 1 | 16 | +1011 / −68 |

## 2. 감사 항목

| 항목 | 결과 | 근거 |
| --- | --- | --- |
| 기존 API Contract 유지 | PASS | Gateway는 관리 API 4개 추가만 했다. 추론 경로(`/internal/*`, `/v1/*`)는 무변경이다. DTA의 `/internal/provider-adapter/*`, `/v1/*`, `/health`, `/ready` 형태도 무변경이다. |
| Gateway Prompt 경로 무변경 | PASS | `engine.py`의 변경은 `probe_local_model`·`probe_custom_engine`(관리 프로브)뿐이다. passthrough/persona/trim/task_instructions 로직은 변경 0줄이다. `gateway.py` 변경은 관리 엔드포인트·프로브 오류 분류·삭제 가드에 한정된다. |
| 기존 테스트 삭제·약화 | PASS | 수집 ID 비교: Gateway 109 → 124(삭제 0), DTA 70 → 105(삭제 0). `logs/*_test_id_delta.txt` 참고. 기존 assert 변경은 DTA 2줄로, 반환 타입이 namedtuple로 바뀐 데 따른 `.url`/`.boundary` 검증 교체다. 약화가 아니라 강화다. |
| Model Capability / Service Profile | PASS (Mock) | 7종 체크박스, Declared/Verified 분리, Reranking `unsupported` 422 거부 |
| DTA Private Network 보안 | PASS (Mock + Real loopback) | DNS rebinding pin·peer 재검증·redirect 거부·`trust_env=False` 제거 0건. link-local·metadata는 승인 후에도 거부한다. 평문 HTTP 자격증명은 `plaintext_credential_transfer_refused`로 거부한다. |
| Inbound Listen Address | PASS | `127.0.0.1` 유지 |
| AGCore / AGTools 무변경 | PASS | `AGPilot0005 71b737a`, `AGPilot0006 a3fa49a` 원격 HEAD가 Baseline과 같다. |
| 신규 Dependency | PASS | `requirements.lock`, `pyproject.toml`, `DEPENDENCIES.json` 변경 없음 |
| 설정·Registry 호환 | PASS (Mock) | 정책 schema 7 유지, DTA registry schema 2 유지. 마이그레이션 없음. |

## 3. 테스트 재현

| 구성요소 | 보고 | 재현 | 유형 | 로그 |
| --- | --- | --- | --- | --- |
| Gateway pytest | 124 / 2 skip | **124 passed, 2 skipped** | Unit + Mock Contract | `logs/gw_pytest.txt` |
| DTA pytest (엔진 `3b94659`) | 105 | **105 passed** | Unit + Mock + Real loopback | `logs/dta_pytest_eng3b94659.txt` |
| DTA pytest (엔진 `5806381`) | — | **105 passed** | 동일 | `logs/dta_pytest_eng5806381.txt` |
| Gateway UI smoke | 17/17 | **17/17, exit 0** | jsdom (실브라우저 아님) | `logs/gw_panel_smoke.txt` |
| DTA UI smoke | 8/8 | **8/8, exit 0** | jsdom (실브라우저 아님) | `logs/dta_console_smoke.txt` |

Skip 사유(2건): `test_release.py`, `test_startup_repair.py`. 운영 배포 스크립트가 checkout 밖에 있어서 건너뛴 환경 의존 테스트다. GW01 배포 때 Server-HQ 정본 스크립트로 별도 통과했다는 기록이 있다(`reports/WO-B01-GW01_DEPLOYMENT_REPORT.md`). 이번 재현에서는 실행하지 않았다(NOT VERIFIED).

## 4. 검증 유형 구분

| 유형 | 상태 |
| --- | --- |
| Static Audit | PASS |
| Unit / Mock Contract | PASS |
| Real loopback socket (DTA) | PASS |
| Real Provider E2E (Gateway Candidate) | NOT VERIFIED → INT-03/04 |
| Real LAN 장비 E2E (DTA) | NOT VERIFIED → INT-04 |
| 실브라우저 UI / Pi SSO UAT | NOT VERIFIED / UAT REQUIRED |

## 5. 관찰 사항

**O-1 (Packaging identity, Severity Low, 결함 아님)**
- `5806381`은 `packages/hd2_inference_engine` 내용을 바꿨지만(프로브 오류 분류) 버전은 `0.1.0`을 그대로 유지했다.
- DTA는 `hd2-inference-engine==0.1.0`만 pin하고, 로컬 공유 `.venv`는 이 패키지를 `AGPilot0010` checkout 경로에서 editable로 설치한다.
- 그래서 같은 버전 번호로 서로 다른 엔진 내용이 조립될 수 있다.
- DTA 테스트는 두 엔진 빌드 모두에서 105 PASS다. 프로브 함수는 DTA가 쓰지 않는다(`run_connection_test` 사용).
- 조치: Candidate Release Manifest에 엔진 **소스 SHA**를 함께 기록한다. 버전 정책은 Pickle 영역이므로 TODO에만 남긴다.
