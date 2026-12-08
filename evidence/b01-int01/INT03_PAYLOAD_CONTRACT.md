# INT-03 (2/2) — Outbound Payload Capture와 Contract Test

- 일시: 2026-12-08 14:40 KST
- 범위: PO 정정 지시에 따라 실제 Provider 호출, Capability Probe, 자동 Model Check를 모두 금지한 상태에서 수행했다. 외부 통신은 차단했다.
- 판정:
  - Gateway Candidate `5806381`: **PASS**. Passthrough, tool schema, stream, task_instructions 삽입이 모두 계약대로 동작한다. 운영 `3b94659`와 Provider payload가 byte 단위로 같다.
  - AGCore 쪽: **결함 1건(F-INT03-01)**. Planner 계약 프롬프트가 중복 전달된다.

## 1. 방법 (2단계 캡처, 실코드 사용)

| 단계 | 실행 위치 | 코드 | 대체한 부분 |
| --- | --- | --- | --- |
| Stage 1 | 로컬 | AGCore `71b737a`. LLM Planner·`AIGatewayClient`·ToolNameCodec 실코드 | Gateway transport를 MockTransport로, `get_call_token_limits`를 고정값으로 대체. 결과: `int03-capture/stage1_agcore_bodies.json` |
| Stage 2 | Pi, `systemd-run IPAddressDeny=any` | Gateway Candidate `5806381`과 운영 `3b94659`을 각각 in-process ASGI로 실행. 정책은 **운영 rev 141 복사본** | Provider transport를 MockTransport로 대체. credential과 caller token은 synthetic 값. lifespan을 실행하지 않아 model_checks 루프가 돌지 않는다. |

- 외부 호출 0회, Provider 과금·Quota 소모 0.
- 캡처된 Provider host는 `provider.invalid` 하나뿐이다.

## 2. 결과 (Candidate = 운영, 모든 case에서 payload sha256 일치)

| Case (AGCore 호출 경로) | Gateway 입력 roles | Provider 출력 roles | 판정 |
| --- | --- | --- | --- |
| 일반 대화 + tool 이력, non-stream (`graph.py`) | system, user, assistant(tool_calls), tool, user | 입력과 완전히 같다 | PASS: passthrough, persona·suffix 주입 0, tools 동일, `tool_choice=auto` 유지 |
| 일반 대화 + tool 이력, stream | 같음 | 같음, `stream=true` | PASS |
| Task service (`services.py`, user + task_instructions) | user | system(task_instructions), user | PASS: 1회 삽입 |
| Semantic memory (system + user) | system, user | 같음 | PASS |
| **LLM Planner** (`planner.py`, `AGCORE_R3_LLM_PLANNER=on`) | system(계약 1433자), user, 그리고 `task_instructions` = 같은 계약 | **system(계약), system(계약), user** | **FAIL (AGCore)**: 계약 2회 전달 |

- Tool 이름: AGCore ToolNameCodec이 `agtools.web_search`를 `agtools_web_search`로 바꾼다. Gateway는 이를 변경 없이 전달한다.
- Provider body 키: `model, messages, stream, temperature, max_tokens, tools, tool_choice`(chat case). 그 밖의 키는 없다.
- `reasoning_effort` 전달은 이번 synthetic credential 범위 밖이다. route가 서비스 프로필로 엔진을 정하기 때문이다. **NOT VERIFIED**로 둔다.

## 3. F-INT03-01: AGCore LLM Planner 계약 이중 전달 (Medium, NET01 결함 아님)

- 원인:
  - `app/workflow/planner.py` (`LLMPlannerAdapter.aplan`)는 계약을 `messages[0]`(system)에 넣고, 같은 내용을 `task_instructions`로도 보낸다.
  - 이 코드는 R3.2 override 모드에서 caller system이 버려지는 문제를 피하려고 넣은 것이다.
  - GW01(12-08 02:16)에서 beta route가 passthrough로 바뀌면서 두 경로가 모두 Provider에 도달하게 됐다.
- 영향:
  - 현재 운영 Beta(Planner on)의 workflow 계획 호출마다 계약 약 1.4k자가 중복된다. 입력 토큰이 낭비되고, 같은 system 지시가 반복된다.
  - Gateway는 계약대로 동작하므로 NET01 결함이 아니다(`reports/defects/` 대상 아님).
- 교정안(미실행): AGCore planner에서 passthrough route일 때 `task_instructions`를 보내지 않거나 system 메시지를 빼서 한 번만 전달한다. 회귀 테스트도 추가한다.
- **AGCore는 Frozen 상태라 수정하려면 PO 승인이 필요하다.** Checkpoint 1에서 결정을 요청한다.

## 4. 검증 유형

| 유형 | 상태 |
| --- | --- |
| Contract (실코드 + 운영 정책 + Mock Provider) | PASS (Gateway), FAIL 1 (AGCore planner) |
| Real Provider E2E | NOT VERIFIED (PO 지시로 금지. 조립 완료 후 제품 E2E에서 수행) |
| Capability Probe / Model Check | 실행 안 함 (금지) |
