# WO-B01-NET01 — Network & Model Adapter 최종 인수인계서 (→ Claude)

- **작성일시:** 2026-12-08 (KST)
- **작업 범위:** `WO-B01-NET01` NET-01 ~ NET-05 (AI Gateway + Desktop Model Adapter)
- **결과:** 구현·검증·푸시 완료. **STOP** (main 병합·Production 배포·공유 Gateway 교체 없음)
- **거버넌스 준수:** `AGCore`/`AGTools` 소스, Agent Orchestration/LangGraph, Application Embedding Engine,
  Local Hash Embedding/Vector Index/Cache/Batch, Frontend 공통 Application 계약 **무변경**.
  승인되지 않은 유료 API 호출 **0건**, 공유 Gateway 교체 **없음**.

---

## 0. 저장소·브랜치·SHA

| 저장소 | 역할 | Base 브랜치 | Base SHA | 작업 브랜치 | Final SHA | Dirty |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `HyangDan2/AGPilot0010` | AI Gateway | `recovery/r34-desktop` | `3b9465972a4d9bf365c2f5567c19de842ac5624e` | `feat/b01-net01` | `5806381939592b0ec5d2ae85fb20d381d8b4dd26` | 0 |
| `HyangDan2/CDXPilot0007` | DTA (Desktop Model Adapter) | `refactor/dta-model-runtime` | `bbc97e86134946da68399d767daba7b3609fd879` | `feat/b01-net01` | `d3838bbf884bda04e66be828f042a0d3f20430b6` | 0 |
| `HyangDan2/Research-Hub` | 설계·증적·인수인계 | `feat/b01-s01` | `7d7fe4a1edb18224c8b9cafbe0c3b9b294da7fdb` | `feat/b01-s01` | (본 문서 커밋) | 0 |

기준 브랜치 선택 근거: `releases/B0.1-S01_RELEASE_MANIFEST.json`과
`handoffs/HANDOFF_B01_S01_HF01_TO_CLAUDE_2026-12-08.md`가 두 저장소의 최신 개발 브랜치를
`recovery/r34-desktop @ 3b94659`, `refactor/dta-model-runtime @ bbc97e8`으로 고정하고 있으며,
실측 결과 두 브랜치가 각 저장소의 최신 커밋 라인이다(Gateway: `main @ aed05d9`보다 28 커밋 앞,
DTA: `recovery/r34-desktop`보다 30 커밋 앞). 기존 작업 유실·강제 초기화 없음.

커밋 작성자: 모든 커밋 `HD2 <chunxiang2022@gmail.com>`.

---

## 1. NET-01 ~ NET-05 완료 상태

| 항목 | 상태 | 요약 |
| :--- | :--- | :--- |
| **NET-01** AI Gateway Baseline | **DONE / PASS** (배포 버전 대조만 NOT VERIFIED) | System Prompt Passthrough·History Overflow Reject·Gateway 재작성 방지·Public/Solver 계약 보존은 `recovery/r34-desktop`에서 이미 구현되어 있었고, 이번 작업은 회귀 고정 + 배포 버전 조사·증거 기록. 실행 경로 코드 무변경 |
| **NET-02** Model Registry | **DONE / PASS** | 7개 기능(Chat·Reasoning·Vision·Tool Calling·Structured Output·Embedding·Reranking) 체크박스 다중 선택, `Declared`/`Verified` 분리, 기존 Registry 확장(중복 Registry 없음), 하위 호환 |
| **NET-03** Service Profile | **DONE / PASS** (Reranking은 미지원으로 정직하게 표시) | `Service \| Chat \| Embedding \| Reranking` 표, 기존 Chat Preset/Embedding Profile 계약 그대로 사용, 미할당 vs 미지원 구분, 저장·재시작 Persistence, 모델 삭제 참조 무결성 |
| **NET-04** DTA Network Adapter | **DONE / PASS** (실 LAN 장비 E2E NOT VERIFIED) | LAN 모델 서버 `Invalid model` Root Cause 특정·교정, Loopback/Private/External 경계 정리, SSRF·DNS Rebinding·Redirect·Credential 보호 유지, Inbound Listen Address 무변경 |
| **NET-05** Diagnostics | **DONE / PASS** | 5분류(Endpoint Validation·Authentication·Connection Failure·Invalid Model ID·Unsupported Capability) 적용, `Invalid model` 단일화 제거, 정상 상태 은폐·임의 Fallback 없음 |

### 검증 요약

| 저장소 | 테스트 | 결과 |
| :--- | :--- | :--- |
| AI Gateway | `python -m pytest -q` | **124 passed, 2 skipped** (기준선 109 passed / 2 skipped) |
| DTA | `python -m pytest -q` | **105 passed** (기준선 70 passed) |
| AI Gateway UI | jsdom DOM 스모크 (`tests/ui/panel_smoke.cjs`) | **17/17 PASS** — `evidence/b01-net01/gateway_panel_smoke.txt` |
| DTA UI | jsdom DOM 스모크 (`tests/ui/console_smoke.cjs`) | **8/8 PASS** — `evidence/b01-net01/dta_console_smoke.txt` |
| QA 매트릭스 | `QA-01` ~ `QA-16` × 2 저장소 | `evidence/b01-net01/QA_MATRIX.md` |
| Self-Audit | 전체 Diff 독립 감사 | `evidence/b01-net01/SELF_AUDIT.md` |

---

## 2. Root Cause 및 교정 방법

### 2.1 NET-04 — LAN 모델 서버에서 `Invalid model`

**증상.** Loopback 외 LAN 모델 서버(`http://192.168.x.x:…`, `http://gpu-box.lan/v1`)를 등록하면
원인 문구 없이 `invalid_model`만 표시되고 등록이 거부됨.

**Root Cause (2단 중첩).**

1. `provider_adapter/network.py::endpoint()`가 경계를 **loopback / external 두 가지**로만 판정했다.
   - 리터럴 사설 IP → `ValueError('private_endpoint_not_allowed')`
   - 호스트명 → 항상 `external`로 간주 → 연결 시 `authorize_addresses(boundary='external')`가
     사설 주소를 `address_not_permitted`로 차단.
   즉 "승인된 LAN 서버"를 표현할 상태 자체가 없었다.
2. `provider_adapter/api.py`의 모델 등록 라우트가 `ConfigError`를 잡아
   `HTTPException(exc.status, exc.code)`로 **코드만** 재전달했다. Pydantic 검증 메시지
   (`private_endpoint_requires_authorization`, 모델 ID 패턴 오류, `https_required`, capability 오류)가
   전부 사라지고 `invalid_model` 한 단어로 통합됐다. → NET-05의 원인이기도 하다.

**교정.**

- `network.py`: 3번째 경계 `private` 추가. 사설 대역은 `10/8`, `172.16/12`, `192.168/16`,
  `100.64/10`, `fc00::/7`로 명시. `endpoint()`가 `Endpoint(url, boundary)`를 반환.
  - 리터럴 사설 IP: `private_network_authorized=True` 없으면 거부, 있으면 `private`.
  - 링크로컬(169.254/16, fe80::/10)·멀티캐스트·예약·미지정: **승인 후에도** 거부(메타데이터 SSRF 차단).
  - 호스트명: 승인 시 `private`, 미승인 시 `external`. `localhost`는 loopback 이름으로 유지.
- `configuration.py`: `private_network_authorized` 필드, `data_boundary`에 `private` 추가.
  승인/경계 변경 시 이전 테스트 결과 무효화.
- `GuardedTransport(boundary_resolver=store.boundary_for_url)`: **등록된 모델 기준**으로 경계 결정.
  승인된 LAN 호스트명 → private 검증, 미등록 호스트명 → external 검증(사설 응답은 여전히 차단).
- `protocols.build_adapter`: LAN 평문 HTTP는 허용하되 **자격 증명이 있으면**
  `plaintext_credential_transfer_refused`로 거부(키를 평문 전송하지 않음).
- DNS Rebinding 핀 고정·연결 후 Peer 재검증·Redirect 전면 거부·`trust_env=False`·
  Inbound listen `127.0.0.1` **모두 그대로 유지**.

### 2.2 NET-02 — Capability 선언만으로 "지원"이 되던 문제

`capabilities.effective_state()`는 운영자 선언(`image/tools/reasoning`)을 곧바로 `supported`로
반환했다. 선언과 검증을 구분할 필드가 없었고, 기능 이름도 레거시 5종(`text/image/tools/reasoning/embedding`)뿐이라
DTA의 7종 체계와 맞지 않았다.

교정: 모델별 `capabilities` 블록에 `declared`(선언) / `verified`(모델 검사 근거) / `state`(기존 소비자용
실효값) / `source`를 분리. `structured_output`·`embedding`·`reranking`은 프로브가 없어
`verified: "not_probeable"`. `select_model(..., require_verified=True)`로 "선언 금지, 검증 필수"
선택을 명시적으로 요구할 수 있게 했고 기본값은 기존 계약(선언 기반)을 유지했다.
AGTools가 읽는 knowledge payload(`features`, `capabilities` 문자열 목록)의 **어휘와 구조는 불변**.

### 2.3 NET-03 — 서비스별 기능 할당을 한 화면에서 볼 수 없던 문제

Chat 할당은 route→profile, Embedding 할당은 embedding grant로 **서로 다른 저장소**에 있었고
Reranking은 어디에도 없었다. 새 저장소를 만들지 않고 두 계약을 읽는 read model
(`service_profiles.py`)만 추가했다. Reranking은 Gateway에 엔진·어댑터가 없으므로
`state: unsupported` + 사유(`gateway_rerank_adapter_absent`)로 표시하고 **할당 요청은 422로 거부**한다.
UI만 구현한 것처럼 보이게 하지 않았다.

### 2.4 NET-05 — 실패 원인 분류

Gateway `diagnostics.py`, DTA `provider_adapter/diagnostics.py`가 동일한 5분류 어휘를 사용한다.
분류는 구체 코드를 대체하지 않고 `error.diagnostic`(Gateway) / 최상위 `diagnostic`(DTA)로 병기된다.

추가 교정(공유 엔진 프로브): `probe_local_model`/`probe_custom_engine`이 제공자 상태 코드를 버리고
있어 404(모델 없음)와 연결 실패가 같은 `connection_failed`로 보였다. 상태 코드를 보존하고
401/403=auth, 404=model_missing, 400/422=invalid_request, 429=busy, 5xx=provider_error로 구분했다.
이 두 함수의 소비자는 Server Gateway뿐이며(DTA는 자체 `run_connection_test` 사용), DTA가 의존하는
`hd2-inference-engine==0.1.0` 배포본은 변경하지 않았다.

---

## 3. API Contract / Config Migration

### 3.1 AI Gateway

| 구분 | 내용 | 호환성 |
| :--- | :--- | :--- |
| 신규 엔드포인트 | `GET /admin/ai-gateway/api/registry`, `PUT /admin/ai-gateway/api/registry/{engine}/{model}`, `GET /admin/ai-gateway/api/service-profiles`, `PUT /admin/ai-gateway/api/service-profiles/{route}` | **추가만** (기존 경로·메서드 변경 없음) |
| 기능 스냅샷 | `capability_schema: 2`, `capability_names`, `probeable_/not_probeable_capabilities`, 모델별 `capabilities`·`declaration` | **추가 필드**. 기존 `features`/`vision`/`embedding`/`budget` 필드와 값 의미 불변 |
| `model_capabilities` 정책 키 | `chat`, `vision`, `tool_calling`, `structured_output`, `embedding`, `reranking`, `context_tokens`, `max_output_tokens` 허용 | 기존 `image/tools/reasoning/enabled` 계속 유효. 이전에는 `context_tokens`가 저장 시 422로 거부되던 버그도 함께 해소 |
| 삭제 가드 | 로컬 모델·커스텀 엔진 삭제 시 이를 참조하는 임베딩 프로파일이 있으면 **409**(기존에는 참조가 남아 이후 임베딩 저장이 실패) | 동작 강화(데이터 손실 방지). 정책 참조 정리는 기존 로직 유지 |
| 서비스 삭제 | 라우트 삭제 시 해당 서비스의 임베딩 grant 자동 정리 | 동작 강화(댕글링 grant 제거) |
| 마이그레이션 | **없음.** 정책 schema(3~7) 변경 없음. 기존 `gateway.json`을 그대로 읽는다 | 기존 설치 무중단 호환 |

### 3.2 DTA

| 구분 | 내용 | 호환성 |
| :--- | :--- | :--- |
| 모델 설정 | `private_network_authorized: bool = False`, `data_boundary`에 `private` 추가 | **추가 필드**, 기본값 False → 기존 설정·기존 거부 동작 유지 |
| 요청 스키마 | `POST/PATCH /api/models`에 `private_network_authorized` 허용 | 추가 |
| 응답 | 모델 뷰에 `private_network_authorized`; `/api/models/{id}/test`에 `diagnostic`, `capability_diagnostics`, `upstream_status` | 추가 필드 |
| 오류 본문 | `ConfigError`가 코드와 함께 **메시지**를 전달(`detail`은 기존처럼 문자열) + 최상위 `diagnostic` | 메시지 노출은 강화. `code`/`detail` 타입 불변 |
| taxonomy | `plaintext_credential_transfer_refused` 추가(422) | 추가 코드 |
| AGCore 연동 경로 | `/internal/provider-adapter/*`, `/v1/*`, `/health`, `/ready`, `/internal/.../limits` 응답 형태 **무변경** | 기존 계약 100% 보존 |
| 레지스트리 파일 | schema 2 유지. 새 필드는 기본값으로 읽힘 | 기존 registry.json 그대로 사용 가능 |
| 마이그레이션 | **없음** (스키마 버전 증가 없음) | - |

---

## 4. Mock / Real E2E · 성능 Regression

| 구분 | 내용 | 판정 |
| :--- | :--- | :--- |
| Gateway 단위·계약 테스트 | 124 passed / 2 skipped. 신규 15건: registry declared/verified, 선언≠검증, 미지원 표시, service 표 구성·할당·Persistence(재기동), reranking 거부, chat 할당 계약, 모델 삭제 가드, grant 정리, 분류 3종, UI 정합성 2종 | **PASS (Mock)** |
| Gateway 모델 검사·프로브 | `httpx.MockTransport` 기반. 실제 로컬 Ollama/NVIDIA 호출 없음 | **Mock only** |
| Gateway 실제 Provider E2E | 미실행 — 이 환경에서 Gateway는 Unix socket·SSO 뒤에 있고 유료 API 호출 금지 | **NOT VERIFIED** |
| DTA 단위·보안 테스트 | 105 passed. 신규 35건: private 승인/거부, private→public 차단, 경계별 resolver, unregistered name SSRF 차단, redirect 거부, 평문 자격증명 거부, LAN 모델 API E2E(MockTransport+resolver), 분류 매핑 24건 | **PASS (Mock)** |
| DTA 실 LAN 장비 E2E | 실 LAN Ollama/on-premise 서버 없음 → 실기기 등록·추론 미검증 | **NOT VERIFIED** |
| DTA 실 Loopback Provider | 기존 `tests/security/test_network_guard.py`의 실제 `http.server` + 실 소켓 테스트 유지·통과 | **PASS (Real loopback)** |
| 성능 Regression | Gateway: 테스트 실행 시간 9.2s(기준선 10.2s), 추론 경로 코드 무변경. DTA: 3.0s(기준선 5.2s). registry 표는 라우트 수(≤수십) 선형 계산, 요청 경로에 추가 비용 없음(경계 resolver는 모델 목록 선형 탐색, 요청당 1회) | **PASS (no regression)** |
| UI | jsdom DOM 스모크 17/17 + 8/8 PASS. **실제 브라우저 렌더링·Pi SSO 로그인 후 클릭 UAT는 미실행** | 부분 PASS / 실브라우저 **NOT VERIFIED** |

---

## 5. 미해결 이슈 / 검증 제한

1. **배포 버전 대조 (NET-01 요구) — NOT VERIFIED.**
   - GitHub 기준: `recovery/r34-desktop @ 3b94659`(2026-12-06). `main`은 `aed05d9`(2026-11-21)로
     R34 계열 커밋 28개가 없다.
   - 배포 실측: `https://hd2lab.duckdns.org/admin/ai-gateway/` → `302 /auth/login`,
     `/admin/ai-gateway/api/*` → `401`. Gateway는 **TCP 리스너가 없고**(Unix socket) nginx가
     `/admin/ai-gateway/` 프리픽스만 노출하므로 외부에서 버전·라우트 목록을 판별할 수 없다.
   - Release Manifest는 `ai_gateway: frozen @ 3b94659`로 선언하지만, S01 인수인계서의 Pi 실행
     서비스 목록(4/4)에는 **AI Gateway 유닛이 없다**. 따라서 배포 SHA는 호스트 접근 없이 확정 불가.
   - 확인 명령(호스트에서 1회):
     `systemctl cat hd2lab-ai-gateway.service`, `cd <gateway checkout> && git rev-parse HEAD`,
     `curl --unix-socket /run/hd2lab-ai-gateway/api.sock http://localhost/health`.
   - 상세: `evidence/b01-net01/NET01_DEPLOYED_VERSION_EVIDENCE.md`
2. **실 모델 E2E**: 유료 API·실 LAN 장비 부재로 declared→verified 승격은 실측하지 못했다. UI·API는
   `not_probeable`/`null`로 정직하게 표시하므로 "검증된 것처럼" 보이지 않는다.
3. **Structured Output / Embedding / Reranking 검증 프로브 없음**: Gateway `model_checks`는
   text/image/tools/reasoning 4종만 검사한다. 요구사항은 "선언만으로 검증 성공 간주 금지"이므로
   미검증 표기가 정답이며, 프로브 추가는 별도 작업(모델별 비용·부작용 큼).
4. **실브라우저 UI UAT**: jsdom은 DOM·이벤트만 검증한다. CSS 레이아웃, 실제 이미지, Pi SSO 세션
   흐름은 PO UAT 대상.
5. **DTA 평문 LAN + 자격증명**: 평문 HTTP LAN 서버에 키가 필요한 경우 HTTPS 등록만 허용한다.
   현장에 평문+키 조합이 있으면 정책 결정(예: 승인된 CIDR allowlist + 키 전송 허용)이 필요하다.
6. **Gateway 라우트 삭제 → grant 정리**는 best-effort(2회 재시도). 동시 편집 충돌이 2회 연속
   발생하면 grant가 남고, 다음 임베딩 저장 시 409가 날 수 있다(수동 정리 필요).

---

## 6. Claude Integration 절차

1. **브랜치 확인(병합 금지)**
   ```bash
   git -C AGPilot0010 fetch origin feat/b01-net01
   git -C AGPilot0010 checkout feat/b01-net01   # 58063819…
   git -C CDXPilot0007 fetch origin feat/b01-net01
   git -C CDXPilot0007 checkout feat/b01-net01  # d3838bbf…
   ```
2. **기준 SHA 고정 확인**: `58063819`(Gateway), `d3838bbf`(DTA). 이 SHA에서 테스트 124/105 통과를
   재현할 수 있어야 한다.
3. **Stage 02 작업과의 충돌 점검**: Claude는 Stage 02(Attachment/Workspace)에서 `AGPilot0005`(AGCore),
   `AGPilot0011`(HD2AI), `AGPilot0017`(Desktop Shell)을 만진다. 이번 변경은 그 3개 저장소를
   **건드리지 않았고**, Gateway/DTA의 공개 계약(`/internal/*`, `/v1/*`, `/health`, `/limits`)도
   변경하지 않았다. Stage 02 코드가 `model_capabilities`를 직접 쓰는 경우 확장 키
   (`structured_output`/`embedding`/`reranking`/`chat`/`vision`/`tool_calling`)가 추가로 보일 뿐이다.
4. **Gateway 통합 순서(권장)**
   - 정책 파일 백업 → 새 코드로 기동 → `GET /admin/ai-gateway/api/registry`에서 기존 선언이
     `declared`로 그대로 보이는지 확인 → `GET /api/service-profiles`에서 Chat/Embedding 할당이
     기존과 동일한지 확인 → 실제 추론 1회(`/internal/hd2ai-public/chat/completions` dry run).
   - `model_checks` 자동 루프(24h)가 기존과 동일하게 동작하는지 로그 확인.
5. **DTA 통합 순서(권장)**
   - 기존 registry.json 그대로 기동 → `GET /api/models`에서 `data_boundary`가 기존과 같은지 확인
     (`loopback`/`external`) → loopback 모델 추론 1회 → LAN 모델이 있다면 `private_network_authorized`
     승인 후 등록·테스트 → `diagnostic.category`가 의도한 분류인지 확인.
6. **Rollback**
   ```bash
   # 코드
   git -C AGPilot0010 checkout recovery/r34-desktop      # 3b94659
   git -C CDXPilot0007 checkout refactor/dta-model-runtime  # bbc97e8
   # 정책·레지스트리
   # Gateway: 정책 파일은 schema 변경이 없어 그대로 사용 가능.
   #          직전 설정은 같은 디렉터리의 gateway.previous.json(정책 저장 시 자동 생성).
   # DTA: registry.json은 schema 2 그대로이며 새 필드는 무시되므로 되돌릴 파일이 없다.
   #      (private_network_authorized를 True로 저장한 모델은 구버전에서도 읽히지만
   #       구버전은 LAN 등록 자체를 거부하므로 해당 항목을 삭제하거나 URL을 loopback으로 바꾼다.)
   ```
   - Gateway 임베딩 프로파일을 새로 만들었다면 `embedding-profiles.json`을 백업본으로 복원
     (파일이 없으면 기존 "capability 선택" 동작으로 돌아간다).
   - 배포(HOLD): Pi 정적/서비스 반영은 PO 승인 후에만. 이번 커밋은 **배포되지 않았다**.

---

## 7. 산출물 위치

| 산출물 | 경로 |
| :--- | :--- |
| Gateway 변경 | `AGPilot0010` `feat/b01-net01` (`capabilities.py`, `policy.py`, `gateway.py`, `service_profiles.py`, `diagnostics.py`, `web/*`) |
| Gateway 테스트 | `AGPilot0010/tests/test_net01_net05_gateway.py`, `tests/ui/panel_smoke.cjs` |
| Gateway 문서 | `AGPilot0010/docs/API.md` §5.2, §8.1, §10 |
| DTA 변경 | `CDXPilot0007` `feat/b01-net01` (`provider_adapter/network.py`, `configuration.py`, `service.py`, `api.py`, `execution.py`, `protocols/__init__.py`, `diagnostics.py`, `web/index.html`) |
| DTA 테스트 | `CDXPilot0007/tests/security/test_net04_lan_boundary.py`, `tests/security/test_network_guard.py`, `tests/ui/console_smoke.cjs` |
| DTA 문서 | `CDXPilot0007/CHANGELOG.md`, `docs/API_CONTRACT.md`, `docs/SECURITY_MODEL.md` |
| QA 매트릭스 | `Research-Hub/evidence/b01-net01/QA_MATRIX.md` |
| Self-Audit | `Research-Hub/evidence/b01-net01/SELF_AUDIT.md` |
| 배포 버전 증거 | `Research-Hub/evidence/b01-net01/NET01_DEPLOYED_VERSION_EVIDENCE.md` |
| UI 스모크 로그 | `Research-Hub/evidence/b01-net01/gateway_panel_smoke.txt`, `dta_console_smoke.txt` |

---

## 8. STOP

- `main` 병합 **없음**, Production 배포 **없음**, 공유 Gateway 교체 **없음**.
- 다음 판단(배포·Stage 02 착수)은 PO 승인 사항이며, 이 문서는 그 승인 없이 어떤 배포도 하지 않았다는
  사실과 함께 인계한다.
