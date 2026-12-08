# Self-Audit — WO-B01-NET01 전체 Diff 독립 감사

- 감사일: 2026-12-08 (KST)
- 감사 대상: `AGPilot001 New` 아님 — `AGPilot0010 @ 58063819`(base `3b94659`), `CDXPilot0007 @ d3838bbf`(base `bbc97e8`)
  의 `base..HEAD` 전체 Diff + 신규 파일
- 감사 방식: Diff 전수 읽기, 실제 명령으로 확인(아래 각 항목의 명령·출력 요약 포함), 테스트 재실행

| # | 감사 항목 | 판정 | 근거 |
| :-- | :--- | :---: | :--- |
| A-01 | 기존 기능 의도치 않은 제거 | **이상 없음** | 제거된 `@app` 라우트 0건(`git diff HEAD~1 -- gateway.py \| grep '^-    @app'` → 없음, DTA 동일). 삭제된 공개 함수 0건. 유일한 대체는 모델 상세 다이얼로그의 `capability-image/tools/reasoning` 3개 select → 7개 체크박스(같은 저장 경로를 신규 엔드포인트로 통일, `POST /api/profiles action=capabilities`는 그대로 유지) |
| A-02 | 중복 Registry / 중복 Engine 생성 | **이상 없음** | 정책에 새 저장소 없음(`gateway.json` schema 3~7 그대로). `service_profiles.py`는 기존 profile/embedding grant를 읽는 **read model**, `diagnostics.py`(양 저장소)는 분류 함수만. 모델 검사 엔진·추론 엔진 신규 없음. DTA는 새 모델 저장소 없이 `ModelConfig` 필드 1개 추가 |
| A-03 | AGCore / AGTools 침범 | **이상 없음** | 변경 파일 목록에 `AGPilot0005`/`AGPilot0006` 관련 파일 0건. 소스 cross-import 없음(`grep -Ei agcore\|agtools\|AGPilot` → DTA 0건, GW는 자기 저장소 `web/`만) |
| A-04 | API Contract 변경(하위 호출자 관점) | **추가만** | 내부 호출자 경로(`/internal/*`, `/v1/*`, `/health`, `/ready`, `/internal/.../limits`) 응답 형태 무변경. 관리자 API는 신규 4개 추가. `capabilities` 스냅샷은 필드 추가(additive) — 기존 `features`/`vision`/`embedding`/`routes`/`budget_plan` 값 의미 불변(테스트 `test_snapshot_reports_explicit_settings_over_probe` 등 그대로 통과) |
| A-05 | Network Security Regression | **이상 없음** | DTA `test_network_guard.py` 기존 11개 테스트 **수정 없이 통과**(1개는 NET-04 스펙 변경 반영: 비승인 사설 리터럴은 여전히 거부, 승인 시에만 허용 + 링크로컬/메타데이터는 승인 후에도 거부). DNS rebinding 핀 고정·peer 재검증·redirect 전면 거부·`trust_env=False` 유지. Inbound `bind_address` 기본값 변경 없음 |
| A-06 | Config 하위 호환 | **이상 없음** | Gateway: 정책 schema·기존 capability 키(`image/tools/reasoning/enabled`) 유지, 미지의 키만 422. DTA: `private_network_authorized` 기본 False, `registry.json` schema 2 유지. 기존 테스트가 모두 그대로 통과 |
| A-07 | 하드코딩 / 임시 우회 | **이상 없음** | 신규 코드에 모델명·호스트·CIDR 외 상수 없음(사설 대역·capability 이름은 계약 상수). 테스트 전용 분기(`if TESTING` 류) 0건. `# type: ignore` 1건(data_boundary Literal 좁힘) — 런타임 영향 없음. TODO/FIXME 0건 |
| A-08 | 테스트–구현 정합성 | **이상 없음** | 테스트는 실제 진입점(HTTP API/정책 함수)을 통과. Mock은 provider 전송 계층(`httpx.MockTransport`)과 SSO auth 응답에만 사용 — 기존 스위트와 동일한 방식이며, 검증 대상(정책·경계·분류·표 구성)은 실제 코드로 수행. `skip`/`xfail` 신규 0건 |
| A-09 | 검증되지 않은 값의 PASS 처리 | **이상 없음** | 실 Provider E2E·실 LAN·실브라우저는 QA 매트릭스에서 NOT VERIFIED. capability는 `verified: null`/`not_probeable`로 노출, UI도 "미검증" 표기(jsdom으로 배지 확인) |
| A-10 | 문서–코드 불일치 | **이상 없음** | `docs/API.md`(라우트 33개·§8.1·변경 이력), `docs/API_CONTRACT.md`, `SECURITY_MODEL.md`, `CHANGELOG.md`를 실제 동작과 대조해 갱신. `SECURITY_MODEL.md`의 "LAN 미지원" 행을 NET-04 결과로 교체 |

## 감사 중 발견·교정한 결함

| # | 발견 | 교정 | 재검증 |
| :-- | :--- | :--- | :--- |
| F-1 | 서비스(라우트) 삭제 시 해당 서비스의 임베딩 grant가 남아, 이후 임베딩 프로파일 저장이 `unknown route`로 실패(운영자 교착) | 라우트 삭제 시 grant 정리(best-effort 2회 재시도) + 회귀 테스트 추가 | `test_removing_a_service_prunes_its_embedding_grant` PASS |
| F-2 | 모델 상세 저장이 `POST /api/profiles`의 `context_tokens`/`max_output_tokens` 키를 422로 거부(기존 버그) | 정책 검증에 예산 키 허용(정수 검증) + UI/엔드포인트에서 사용 | `test_registry_rejects_unknown_capability_and_unknown_model`의 budget 케이스 PASS |
| F-3 | `capabilities.py`가 `vision`(신규 이름) 선언을 레거시 `image`(AGTools 소비 키)에 반영하지 않아 같은 모델이 두 곳에서 다르게 보임 | `_normalized_settings()`로 양방향 정규화 | `test_a_declaration_is_never_reported_as_verified`의 `features.image.state == supported` PASS |
| F-4 | DTA `update_model`이 경계/승인 변경 시 이전 테스트 결과를 무효화하지 않음 | 비교 조건에 `private_network_authorized`, `data_boundary` 추가 | 기존 설정 테스트 PASS (동작 보수화) |
| F-5 | 공유 엔진 프로브가 제공자 상태 코드를 버려 404(모델 없음)와 연결 실패가 같은 코드로 분류 | 상태 코드 보존 + 코드 세분화(auth/model_missing/invalid_request/busy/provider_error) | Gateway 124 passed, 분류 테스트 PASS |
| F-6 | `ModelConfig.requires_credential` 미사용 코드(감사 중 자체 추가분) | 제거 | 105 passed |

## 감사 결론

- 요구된 7개 감사 축(기존 기능 제거, 중복 Registry/Engine, AGCore 침범, API Contract 변경, Network 보안 회귀,
  Config 하위 호환, 하드코딩/임시 우회, 테스트-구현 정합성)에서 **치명 결함 0건**, 발견 결함 6건은 모두 교정·재시험 완료.
- 테스트 기준선 대비: Gateway 109 → **124 passed**(+15), DTA 70 → **105 passed**(+35). 감소 없음, skip 증가 없음.
