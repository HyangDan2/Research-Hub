# NET01-O2 — Gateway 자동 Model Check가 실제 Provider를 호출함 (Pickle 이관)

- 보고: Claude (Intelligence & Integration Layer) · 2026-12-08 · 이관 대상: **Pickle (Network Layer Owner)**
- 구분: 관찰 → 이관. NET01에서 새로 생긴 동작이 아니다. 운영 Gateway `3b94659`에도 같은 코드가 있다.
- 심각도(제안): Medium. 기동과 주기 실행마다 과금이 생기고 무료 Quota·Credit이 소모된다.
- Claude 조치 범위:
  - 자동·수동 모델 테스트를 실행하지 않는다.
  - Gateway 코드를 수정하지 않는다.
  - Candidate 격리(egress 차단)를 유지한다.

## 1. 동작

- 위치: `AGPilot0010` `model_checks.py` `ModelChecks.loop`(L161–177). `gateway.py` lifespan의 `spawn(model_checks.loop(spawn))`(L64)가 이 루프를 시작한다.
- 루프 동작:
  - 기동 10초 뒤 시작하고 이후 15초 주기로 돈다.
  - 다음 조건을 모두 만족하는 모델이 있으면 `start('automatic', …)`를 호출한다.
    - `model_capabilities[ref].enabled`가 false가 아니다.
    - `defer_auto` 기한이 지났다.
    - 결과가 없거나 마지막 검사가 24시간(86400초) 이상 지났다.
- 검사 내용: 모델마다 `text`, `image`, `tools`, `reasoning` 4개 feature를 **실제 Provider로** 호출한다(`ModelChecks.run`).
- 버전 비교: `3b94659`와 `5806381`의 L150–215는 같다. NET01 diff에서 `model_checks.py` 변경은 0줄이다.

## 2. 영향 추정 (운영 정책 rev 141 기준, 실제 호출 없음)

- 대상 모델은 NVIDIA 1개, custom 5개(EXAONE·NVIDIA·Gemini ×3), Ollama 1개다.
- 기동 또는 24시간 만료 시점마다 최대 약 28회(7 × 4)의 Provider 호출이 나갈 수 있다.
- 운영 결과 파일의 다음 만료 시각(12-08 관측 값): 16:50, 21:13. 이 시각에 실제로 호출됐는지는 확인하지 않았다.

## 3. Candidate에서 한 일

- 운영 `model-checks.json`을 복사해서 fingerprint가 같은 모델은 재검사 대상에서 빠지게 했다.
- systemd `IPAddressDeny=any` / `IPAddressAllow=localhost`로 외부 통신을 차단했다.
- 결과: Candidate 기동 후 `model-checks.json`에 변화가 없었다. 외부 호출 0회.

## 4. 요청 (Pickle 판단 영역)

1. 자동 검사를 정책으로 끌 수 있게 할지, 또는 수동 전용으로 바꿀지.
2. 기동 직후 자동 실행 여부와 24시간 주기의 적정성.
3. Cutover(INT-07) 재기동 때 예상 호출 수를 사전에 알리는 방식.
4. 무료 Quota·Credit 소모 최소화 정책(PO 12-08 지시)과의 정합성.

PO 지시에 따라 Claude는 이 항목의 수정이나 검증 호출을 하지 않는다. 결과를 받으면 Checkpoint 문서에 반영만 한다.

## 5. 이관 상태 (WO-B01-S01-HF02, 2026-12-09)

- 상태: **OPEN — Pickle 처리 대기.** `AGPilot0010 feat/b01-net01`는 `5806381`, `CDXPilot0007 feat/b01-net01`는 `d3838bb`에 그대로 있다(2026-12-09 fetch 기준, 신규 커밋 없음).
- PO가 Pickle에게 요구한 정책:
  - 자동 Model Check는 기본 OFF로 한다.
  - 주기 Probe는 OFF로 한다.
  - 수동 Check는 유지한다.
  - 기존 Capability 결과를 보존한다.
  - Inference 경로는 바꾸지 않는다.
- Claude가 하는 일과 하지 않는 일:
  - 이 문서의 상태만 관리한다.
  - Gateway·DTA는 수정하지 않는다.
  - 자동·수동 모델 테스트는 실행하지 않는다.
  - O-2 처리를 기다리지 않고 HF02를 진행했다.
- HF02 Desktop Candidate의 DTA는 `bbc97e8` 그대로다. Smoke는 빈 provider registry(임시 state)로 실행했다. 모든 서비스 로그에서 Provider·model-check·capability 호출은 0건이었다.

## 6. 교정 (2026-12-09, Claude — PO "Gateway 수정 허용")

- 상태: **FIXED in candidate**, 공유 Gateway 미반영(Cutover HOLD).
- `AGPilot0010 feat/b01-net01-fix` `eb65ebc`: 자동 Loop는 `GATEWAY_AUTO_MODEL_CHECKS=true`일 때만 기동한다(기본 OFF). 수동 Check, 기존 결과 파일, Inference 경로는 변경 없음.
- 검증은 오프라인 테스트로만 했다(모델 검사 0회). Pi 격리 Candidate를 `eb65ebc`로 교체한 뒤 60초간 `model-checks.json`이 변하지 않았다.
- 관찰: 구 Candidate(5806381)는 12-08 16:52·21:13에 자동 검사를 시도했으나 egress 차단으로 모두 실패(`invalid_or_unreachable`/`timeout`/`custom_key_missing`). Provider 도달·과금 없음.
- 상세: `evidence/b01-int02/net01-fix/README.md`.

## 7. 운영 반영 (2026-12-09, WO-B01-INT03)

- 상태: **CLOSED in shared Gateway.** 운영 `hd2lab-ai-gateway`가 `eb65ebc`로 전환됐다. `GATEWAY_AUTO_MODEL_CHECKS`는 설정하지 않았다(OFF).
- Cutover 뒤 90초간 운영 `model-checks.json`의 해시와 mtime(12-08 21:13)이 변하지 않았다. 기존 결과는 보존됐다.
