# WO-B01-UAT-HF03.1 — Gateway Registry UX Correction

- 일자: 2026-12-09
- 단계: Phase B0.1 S01 Final PO UAT. **Checkpoint 1 HOLD 유지.**
- Gateway: `HyangDan2/AGPilot0010` 브랜치 `fix/b01-uat-hf03.1`, 커밋 **`3537a438c530365cff1e4c9f534c2e3b7d62f553`** (Residual Correction). 이전 커밋: `70c4d9d`(추가 Acceptance Criteria), `5a85c99`
  - 기준: 운영에 배포된 `39a55b5`
  - PR #11 (Draft, base `fix/b01-uat-hf03`)
- **HF03.1 코드는 운영에 배포하지 않았다.**
- 운영 변경은 GW-08 모델 등록 2건뿐이다(PO 지시).
- 실제 Provider 호출(추론, Probe, Provider 모델 목록)은 하지 않았다.
- 증적 위치: `evidence/b01-uat-hf03-1/`
  - `hf031.diff`, `diffstat.txt`
  - `pytest_*.txt`, `ui_smoke.txt`
  - `screens/` (before = 운영 39a55b5, after = 5a85c99)

## 결과
| 항목 | 결과 |
|---|---|
| GW-08 실제 임베딩 모델 등록 | **운영 등록 완료.** rev 150 → 152. 내용은 아래 절 참조 |
| GW-09 통합 모델 등록 UI | 로컬 추가, 임베딩 등록, 인터넷 모델 추가를 "+ 모델 등록" 모달(scrim) 하나로 통합했다. 모델 등록 화면은 목록 중심으로 바꿨다. 카드에 Local/Cloud 위치와 선언한 기능을 표시한다. 임베딩 모델은 같은 Registry에 둔다 |
| GW-10 System Prompt 정책 | 서비스 목록의 각 행에 적용 중인 프롬프트 정책(Passthrough/Merge/Override)과 히스토리 처리 방식을 표시한다. "실행 정책" 모달에서 바꾼다 |
| PO 재검사 의견 (Gemini 3.6 Reasoning) | 원인을 확정하고 수정했다. 운영 반영 전이다 |

### GW-08 운영 등록 상세
- `ollama/qwen3-embedding:0.6b`
  - 로컬 Ollama 설치 목록에서 설치를 확인했다.
- `custom/nv43ba082fdf81` (`nvidia/nemotron-3.5-embed-8b`)
  - 기존 NVIDIA Base URL과 서버 키(`key_ref nvidia`)를 재사용한다.
  - 모델이 NVIDIA 카탈로그에 있다는 근거는 2026-12-04에 수집한 목록이다. 이번에는 Provider 호출 금지 조건 때문에 카탈로그를 다시 조회하지 않았다.
- 두 모델 공통 선언: Embedding 지원, Chat 미지원.
- 등록 방법과 안전장치
  - 배포된 등록 API와 같은 backend 경로(`Policies.apply` + 선언)를 사용했다.
  - 서비스 계정 권한으로 실행했고, 프로세스 간 파일 잠금을 사용했다.
  - 등록 전 state를 백업했다(Pi의 root 전용 디렉터리 `b01-hf031-prereg-20261209T213818`).
- 등록 후 운영 상태 확인(읽기 전용)
  - 두 모델이 모델 목록에 나온다.
  - 두 모델이 임베딩 할당 후보에 있다.
  - Chat 후보에는 없다.
  - 서비스 10개는 모두 미할당 상태로 남아 있다. 자동 할당은 없다.
- 임베딩 프로파일 생성과 할당은 PO가 진행한다.

### GW-09 상세
- **입력 항목:** Local/Cloud 선택, Base URL(Local은 Gateway 엔진 주소로 고정), 인증(기존 key_ref 재사용 또는 새 키), Model ID("목록 조회"로 엔진·Provider 목록에서 고를 수 있고 이미 등록된 모델은 표시됨), 7종 기능 선언(리랭킹은 비활성).
- **선언에 따른 기존 API 선택**

| 선언 | 사용하는 API | 등록 시 확인 |
|---|---|---|
| Chat 지원 + Local | `local-models` | 기존 연결 확인 |
| Chat 지원 + Cloud | `custom-engines/add` | 기존 연결 확인 |
| Chat 미지원 + Embedding 지원 | `embedding-models` | 모델 목록만 확인 |

- 등록이 끝나면 `PUT registry/<ref>`로 선언을 저장한다.
- 등록과 모델 검사는 분리되어 있다. 등록 과정에서 Model Check를 실행하지 않는다.
- 백엔드 변경 2건
  - `embedding-models`가 일반 HTTPS Cloud Base URL도 받는다. key_ref 또는 새 키를 쓸 수 있고, 목록 확인만 한다.
  - Picker용 읽기 전용 `provider-models` API를 추가했다.
  - 신규 Engine이나 Adapter는 만들지 않았다.

### GW-10 상세
- 저장은 기존 서비스별 API(`routes/<id>`, version guard 포함)를 쓰며, 두 필드만 보낸다.
- 다른 서비스와 같은 서비스의 다른 설정은 변하지 않음을 테스트로 확인했다.
- Passthrough를 고르면 UI가 history_overflow를 reject로 고정한다. 백엔드 규칙도 그대로 유지된다(Passthrough + trim 조합은 거부).
- "새 서비스 직접 추가" 대화상자에도 같은 제약을 적용했다.
- 운영 서비스의 프롬프트 정책은 바꾸지 않았다.

### Gemini 3.6 Flash Reasoning (PO 재검사 의견)
- **확인한 사실:** 운영에 저장된 결과를 보면, 배포 후 재검사(21:28)의 reasoning 결과가 `failed · http_400`이었다. HF03 이전에는 `200 · no_feature_evidence`였다.
- **원인:** HF03에서 Gemini 검사 요청에 `thinking_config`를 추가했는데, 기존 `reasoning_effort`도 함께 보냈다. Gemini 문서에 따르면 두 설정은 같이 쓸 수 없다.
- **수정:** Gemini 검사 요청에서 `reasoning_effort`를 뺀다. 다른 Provider의 요청은 그대로다.
- **진단 보강:** 실패한 검사는 Provider의 오류 메시지를 짧게 저장한다. 최대 200자이고, 키와 토큰은 마스킹한다. 모델 상세 화면에 표시된다.
- **미검증:** 실제 Gemini가 수정된 요청에 사고 과정을 반환하는지는 확인하지 않았다(Provider 호출 금지). HF03.1을 배포한 뒤 PO가 재검사해야 확인된다. 다시 실패하면 저장된 오류 메시지로 원인을 볼 수 있다.

## 테스트 (변경 범위 · HF03 PASS 증적 재사용)
- Gateway pytest 전체: **170 passed, 2 skipped** (HF03 164 + 신규 6).
- 신규 `tests/test_b01_uat_hf03_1.py` 6건:
  - Cloud 임베딩 등록(새 키): 목록만 확인하고 추론 호출 0건.
  - 키 보호: 키 없음, 서버 키에 새 키를 덮어쓰려는 경우, 서버 키를 다른 주소에 쓰려는 경우, http 주소를 모두 거부.
  - Picker 목록 조회가 GET만 사용함(읽기 전용).
  - 프롬프트 정책 저장, Passthrough 규칙, version 충돌(409), 다른 서비스 불변.
  - Gemini 요청 형식.
  - 실패 사유 저장과 비밀값 마스킹.
- HF03 테스트 1건 계약 변경: Gemini 검사 요청에 `reasoning_effort`가 **없어야** 한다. 이전 계약(유지)이 운영 400의 원인이었다.
- jsdom UI smoke: **69 ok / 0 FAIL** (HF03 47 + 신규 22).
- Playwright 데스크톱(1366)·모바일(390) 스크린샷: 문서와 모달 모두 가로 넘침 없음.

## 추가 Acceptance Criteria 반영 (커밋 `70c4d9d`)
증적은 `evidence/b01-uat-hf03-1/criteria/`에 있다: `criteria.diff`, `pytest_*.txt`, `ui_smoke.txt`, `screens/`.

| 기준 | 반영 내용 | 검증 |
|---|---|---|
| Declared / 미검증 초기화는 신규 모델에만 적용 | 이미 등록된 모델을 다시 등록하면 409를 돌려준다. revision, 선언, 검증 이력 모두 그대로다. 신규 모델은 선언 상태와 미검증으로 시작한다. 같은 식별자로 삭제된 과거 등록의 검사 결과가 남아 있으면 그 1건만 지운다. | `test_existing_models_keep_their_declaration_and_check_history` |
| `/models`가 없는 Provider | 세 상태를 구분한다. 목록 조회 불가 → 502, 키 거부 → 400(수동 우회 불가), 목록에는 있으나 해당 모델 없음 → 404(미지원). 수동 등록은 목록 조회 불가일 때만 허용하며 결과를 `verification: unverified`로 보고한다. 실제 추론으로 대신 검증하지 않는다. | `test_a_provider_without_a_listing_is_told_apart_and_registers_only_manually`, UI smoke |
| 등록과 선언의 정합성 | 통합 Modal은 `POST models/register` 1회로 등록한다. 모델과 선언을 기존 `Policies.apply` Transaction(`declare_capabilities`)으로 같은 revision에 저장한다. 별도 registry PUT은 없앴다. 저장에 실패하면 등록 성공으로 보고하지 않고, 이번 시도에서 저장한 새 키를 회수한다. | `test_unified_registration_declares_in_one_revision_without_inference`, `test_a_failed_declaration_store_leaves_no_partial_registration`, `test_registration_rejects_a_declaration_it_cannot_store_whole` |
| Mock Test 추론 호출 0건 | Mock Transport가 모든 엔진 요청을 기록한다. 추론 Endpoint 호출이 0건이고 전체 요청이 목록 GET뿐임을 assert한다. 검사한 Endpoint: `/api/generate`, `/api/chat`, `/api/embed(dings)`, `/v1/chat/completions`, `/v1/completions`, `/v1/embeddings`, `/v1/responses`, `/v1/rerank`. | 위 테스트 전부, UI smoke(Probe·레거시 API 미호출) |

- 기존 경로 변경
  - 5a85c99에서는 Chat 모델 등록이 `local-models`와 `custom-engines/add`를 거쳤다. 이 경로의 기존 Probe는 `/api/generate`와 chat "ping"으로 실제 추론을 한다. 이것이 새 기준에 맞지 않아 Modal에서 이 경로를 쓰지 않게 했다. 두 API는 삭제하지 않았다.
  - "설치 모델 일괄 가져오기"도 모델마다 같은 Probe를 돌리므로 Modal에서 버튼을 뺐다. Endpoint는 유지했다.
  - `embedding-models`는 같은 공용 등록 함수를 쓰도록 바꿨다. HF03 테스트는 모두 통과한다.
- 저장 구조
  - 신규 저장 필드는 없다. 수동 등록 여부는 응답에서만 보고하고 저장하지 않는다.
  - 화면에서는 검사 이력이 없으므로 미검증으로 표시된다.
- 테스트
  - Gateway pytest: 175 passed, 2 skipped. 신규 5건이 추가됐고, 기존 listing 응답 기대값에 `listing` 필드가 추가됐다.
  - UI smoke: 75 ok, 0 FAIL. jsdom에 `structuredClone` polyfill을 추가했다.

## Residual Correction (커밋 `3537a43`, 기준 `70c4d9d`)
독립 코드 리뷰에서 미충족 2건이 확인됐다. 증적은 `evidence/b01-uat-hf03-1/residual/`에 있다: `residual.diff`, `diffstat.txt`, `pytest_residual_scope.txt`.

**FIX-01 — Legacy 등록 경로**
- 추론 Probe 호출
  - `gateway.py`에서 `probe_local_model`과 `probe_custom_engine`을 모두 제거했다(import 포함, 참조 0건).
  - 이 내용은 소스 검사 테스트로 확인한다.
- 등록 경로
  - `local-models`, `local-models/sync`(Bulk Import), `custom-engines/add`가 공통 `_register()`를 쓴다.
  - 공통 등록은 목록만 확인하고, 모델과 선언을 1 revision에 함께 저장한다.
  - 등록 직후 상태는 Declared(chat) / 미검증이다.
- 응답 스키마
  - 일반 등록의 응답은 기존대로 policy이고, `registration` 필드가 추가됐다.
  - sync의 응답은 기존 `{added, failed, policy}`를 유지한다.
- `custom-engines/{id}/test`는 목록만 확인한다.
- 오류 응답은 기존 NET-05 분류 Envelope(`code`, `detail`, `error.diagnostic`)를 유지한다.

| 코드 | HTTP 상태 |
|---|---|
| `auth_failed` | 400 |
| `connection_failed` | 502 |
| `listing_unavailable` | 502 |
| `model_missing` | 404 |

- 중복 등록 판정
  - 같은 Endpoint의 같은 모델이라도 다른 키로 등록하면 별도 엔진이다. 기존 동작과 같다.
  - 같은 키로 다시 등록하면 409를 돌려준다.

**FIX-02 — Credential 정제**
- 마스킹
  - 실제 요청에 쓴 인증 헤더 값과 `?key=` 값을 직접 찾아 `***`로 바꾼다.
  - 그 다음 기존 패턴 치환을 적용한다.
- 다음 중 하나라도 해당하면 상세 메시지를 버리고 `http_NNN`만 기록한다.
  - 정제 후 키의 8자 이상 조각이 남아 있다.
  - 출처를 모르는 고엔트로피 토큰(32자 이상, 서로 다른 문자 12종 이상)이 있다.
  - 키가 8자 미만이라 탐지를 보장할 수 없다.
  - 응답이 JSON 오류 형식이 아니다.
- Response Body 원문은 저장하지 않는다. 저장하는 것은 `error.message`, `message`, `detail` 중 하나를 정제한 텍스트(최대 200자)뿐이다.

**검증 (변경 범위만. 기존 175 PASS / UI 75 PASS 증적 재사용. 전체 Regression 재실행 없음)**
- 신규 Mock Test 6건 PASS(`tests/test_b01_uat_hf03_1_residual.py`)
  - Legacy local과 Bulk Import 경로, Legacy cloud 경로와 연결 테스트에서 추론 Endpoint 호출이 0건이고, 요청은 목록 GET뿐임을 확인한다.
  - 키 원문 마스킹, 정제 불가 시 상세 폐기, header와 query 키 수집을 확인한다.
- 변경 모듈 범위
  - HF03 / HF03.1 / auto-checks-off: 47 passed
  - Legacy 등록 경로를 호출하는 기존 테스트 24건(grep으로 선별, 43 test node): 43 passed
- 기존 테스트 변경: `tests/test_gateway.py` 4건
  - Mock이 추론 Probe 대신 모델 목록(`/v1/models`)에 응답하도록 계약을 바꿨다.
  - 각 테스트의 의도는 유지했다: 실패한 모델은 추가하지 않는다, 실패 시 키를 저장하지 않는다, key_ref를 재사용한다.
  - 추론 호출 0건 assert를 추가했다.
  - 테스트 1건은 "probe 실패 모델"을 "목록에 없는 모델(404 `model_missing`)"로 바꿨다.
- UI 변경은 없다. UI 75 PASS 증적을 그대로 쓴다.
- 운영 Registry(rev 152)와 서비스 설정은 건드리지 않았다. 실제 Provider 호출도 없었다.

## 운영 반영 대기 (PO 승인 필요 · 미수행)
1. HF03.1 `3537a43` 배포. 배포 방법은 HF03과 같다: release 디렉터리를 교체하고 runtime은 그대로 쓴다. HF03.1은 `packages/`와 `requirements.lock`을 바꾸지 않았다.
2. 배포 후 PO 작업
   - Gemini 3.6 Flash Reasoning 재검사
   - 임베딩 프로파일 생성과 할당
   - NVIDIA embed 연결 시험
