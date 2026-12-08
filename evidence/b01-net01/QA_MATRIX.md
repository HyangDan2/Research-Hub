# QA-01 ~ QA-16 검증 매트릭스 — WO-B01-NET01

- 실행일: 2026-12-08 (KST)
- 대상: `AGPilot0010` AI Gateway (`feat/b01-net01 @ 58063819`), `CDXPilot0007` DTA (`feat/b01-net01 @ d3838bbf`)
- **주의(정직성):** 워크오더 원문의 QA-01~16 항목 목록은 어느 저장소에도 문서로 존재하지 않는다
  (`grep -rn "QA-0[1-9]\|QA-1[0-6]"` 결과는 Research-Hub 웹사이트 자체 QA-01~22뿐). 따라서 아래 16개 항목은
  NET-01~05 요구사항을 중복 없이 덮도록 구성한 매트릭스이며, 원문 목록과 번호 대응이 다를 수 있다.
- 상태 표기: **PASS**(실행·증거 있음) / **FAIL** / **NOT VERIFIED**(환경 제약으로 미실행) / **N/A**(제품에 해당 없음)

| # | 검증 항목 | AI Gateway | 증거 | DTA | 증거 |
| :-- | :--- | :--- | :--- | :--- | :--- |
| QA-01 | 저장소 기준선·브랜치 정합성(Base SHA에서 분기, 기존 작업 무손실) | **PASS** | `recovery/r34-desktop @3b94659` → `feat/b01-net01 @58063819`, `git status` clean, remote SHA 일치 | **PASS** | `refactor/dta-model-runtime @bbc97e8` → `feat/b01-net01 @d3838bbf`, clean, remote SHA 일치 |
| QA-02 | 기존 정책·레지스트리 파일 하위 호환(마이그레이션 없이 기동) | **PASS** | `tests/test_gateway.py`, `test_retired_routes.py`, `test_contract_fixes.py` (schema 3 정책 그대로), `test_net01_net05_gateway.py` | **PASS** | `tests/unit/test_configuration.py::test_v1_provider_registry_migrates_to_v2_without_data_loss`, `test_unified_model_crud_and_persistence_excludes_secrets` |
| QA-03 | 모델 등록부에 7개 Capability 존재(Chat·Reasoning·Vision·Tool Calling·Structured Output·Embedding·Reranking) | **PASS** | `GET /api/registry` → `capability_names` 7종, `test_registry_lists_the_seven_capabilities_with_declared_and_verified` | **PASS** | `configuration.CAPABILITIES` 7종, `GET /api/models` → `capabilities` 목록, 콘솔 체크박스 7개(DOM 스모크) |
| QA-04 | Declared와 Verified 구분, **선언만으로 검증 성공 간주 금지** | **PASS** | `test_a_declaration_is_never_reported_as_verified`(vision declared/verified null/미검증 배지), `test_verified_beats_nothing_and_a_failed_probe_stays_unverified` | **PASS** | `tested_capabilities`(검사)와 `capabilities`(선언) 분리, 콘솔 "Declared only" 표기, `test_net04_lan_boundary.py` |
| QA-05 | 모델 등록/편집 화면 Checkbox 다중 선택 및 저장 | **PASS** | `PUT /api/registry/{ref}` + DOM 스모크 17/17 (`seven capabilities as checkboxes`, `save calls PUT registry/<ref>`) | **PASS** | 콘솔 `#m-caps` 7개 체크박스, DOM 스모크 8/8 |
| QA-06 | 서비스별 할당 UI가 `Service \| Chat \| Embedding \| Reranking` 표로 동작(실제 등록 서비스 기준 동적) | **PASS** | `test_service_profile_table_is_built_from_registered_services`, DOM 스모크(행 수 = 등록 서비스 수, 4개 컬럼) | **PASS**(동등 기능) | `GET /api/routing` + 콘솔 Routing 3카드(chat/embedding/reranking), `POST /v1/rerank` 구현됨 |
| QA-07 | 미지원 vs 미할당 구분 표시(가짜 구현 금지) | **PASS** | Reranking `state:unsupported`+사유, 할당 요청 422(`test_reranking_assignment_is_refused_instead_of_faked`), Embedding `unassigned` 별도 | **PASS** | 미할당 route `assigned:false`, capability 미선언 시 `422 unsupported_capability`(선택 전 차단) |
| QA-08 | 할당·기능 설정 저장 후 **재시작 Persistence** | **PASS** | `test_assigning_an_embedding_profile_is_explicit_and_persisted`(새 app 인스턴스로 재조회), 정책 atomic+`revision` CAS | **PASS** | `registry.json` atomic 저장/재로드(`test_unified_model_crud_and_persistence_excludes_secrets`), `record_test_result` 재기동 유지 |
| QA-09 | 모델 삭제 시 참조 무결성(서비스 할당·프로파일·프리셋·임베딩 프로파일) | **PASS** | `test_deleting_a_model_used_by_an_embedding_profile_is_refused`(409), `test_removing_a_service_prunes_its_embedding_grant`, 기존 프리셋/프로파일 409 로직 유지 | **PASS** | `delete_model`이 `ROUTING_FUNCTIONS` 참조를 즉시 해제, `update_model`이 만족 못하는 라우트 해제(`test_routing_guardrails...`) |
| QA-10 | System Prompt Passthrough 정상화(호출자 프롬프트 보존, Gateway 재작성·임의 Override 방지) | **PASS** | `tests/test_r34_prompt_ownership.py`(3 backend × stream/unary, sentinel·역할·순서 보존), `test_prompt_ownership_defaults_are_unchanged` | **N/A** | DTA는 호출자 메시지를 재작성하지 않고 프로토콜 변환만 수행(계약 변경 없음) |
| QA-11 | History Overflow Reject 검증(디스패치 전 422, 자동 trim 금지) | **PASS** | `test_authenticated_http_rejection_precedes_provider_dispatch`(upstream 호출 0), `test_budget_accounts_for_schema_and_never_trims_passthrough` | **N/A** | 해당 없음(호출자 예산은 Gateway 소관) |
| QA-12 | Public / Solver 호환성 및 Context Limit·Inference Configuration 계약 보존 | **PASS** | `test_gateway.py`(routes/limits/readiness), `test_r32_local_engine_default.py`, `test_retired_routes.py`, `/internal/{route}/limits` 응답 무변경 | **PASS** | `/internal/provider-adapter/limits`·`/capabilities` 응답 무변경, `test_dta_full_contract_and_routing` |
| QA-13 | Network 보안 회귀 없음(SSRF·DNS Rebinding·Redirect 재검증·비인가 사설망 차단·Credential 보호·Inbound bind) | **N/A**(경계 정책은 DTA 소관; Gateway는 LAN Ollama URL 형식 검증만 유지·불변) | `engine.local_endpoint()` 무변경 | **PASS** | `tests/security/test_network_guard.py`(전부 유지) + `test_net04_lan_boundary.py`(비승인 사설망 차단, unregistered name→private 차단, redirect 거부, 평문 자격증명 거부, peer 검증) |
| QA-14 | 모델 등록/연결 실패 원인 분류 5종 표시, `Invalid model` 통합 금지 | **PASS** | `tests/test_net01_net05_gateway.py` 3건(401→authentication, 404→invalid_model_id, ConnectError→connection_failure), `diagnostics.py` | **PASS** | `test_registration_failure_is_classified_not_collapsed`, `test_http_api_returns_the_classification_for_a_rejected_registration`, `test_connection_test_failure_carries_a_category`, `test_unknown_model_on_the_provider_is_invalid_model_id`, 분류 매핑 24건 |
| QA-15 | 실제 Provider / 실 LAN 장비 E2E (Mock과 구분) | **NOT VERIFIED** | 유료 API 금지·Gateway는 Unix socket+SSO 뒤 → 실 호출 미실행. Mock 124 passed | **NOT VERIFIED** | 실 LAN 모델 서버 없음. Mock 105 passed + 실 loopback `http.server` 1건만 실제 소켓 |
| QA-16 | 실제 브라우저 UI UAT(렌더링·로그인 후 클릭) | **NOT VERIFIED** | jsdom DOM 스모크 17/17 PASS, 실브라우저/Pi SSO 로그인은 미실행 | **NOT VERIFIED** | jsdom DOM 스모크 8/8 PASS, 실브라우저 렌더링 미실행 |

## 집계

| 상태 | AI Gateway | DTA |
| :--- | :---: | :---: |
| PASS | 12 | 11 |
| N/A | 2 (QA-10, QA-11) | 3 (QA-10, QA-11, QA-13은 DTA가 담당하므로 GW 쪽 N/A) |
| NOT VERIFIED | 2 (QA-15, QA-16) | 2 (QA-15, QA-16) |
| FAIL | 0 | 0 |

> 표기 정정: QA-13의 Gateway 값은 N/A, DTA 값은 PASS이며, 집계의 "N/A 3"은 GW 기준 QA-10·QA-11·QA-13을
> 뜻한다. FAIL 0건.

## 미실행 사유와 다음 단계

1. **QA-15**: 유료 API 호출 금지(거버넌스) + 이 환경에서 Gateway 소켓/SSO 접근 불가 + LAN 장비 부재.
   → PO 승인 후 Pi 또는 데스크톱 실기기에서 `declared` → `verified` 승격 1회, LAN 모델 1대 등록·추론 1회.
2. **QA-16**: 이 브라우저 세션은 loopback에 접근할 수 없어(원격 Windows Chrome) 로컬 관리자 화면을 열 수 없다.
   → Pi Beta UAT(관리자 로그인 후 `/admin/ai-gateway/`)로 종결.
3. 두 항목 모두 "구현이 미완"이 아니라 **환경이 없어 실측하지 못한** 항목이며, 코드·API는 미검증을
   `null`/`not_probeable`로 표시하므로 검증된 것처럼 보이지 않는다.
