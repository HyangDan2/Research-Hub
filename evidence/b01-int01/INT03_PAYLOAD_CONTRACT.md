# INT-03 (2/2) — Outbound Payload Capture와 Contract Test

- 일시: 2026-12-08 14:40 KST
> **정정 (2026-12-08, Checkpoint 1 독립 감사):**
> - Stage 1은 실제 Agent Entry가 아니라 하네스에서 `AIGatewayClient`·`LLMPlannerAdapter`를 직접 호출한 형태 재현이다.
> - Planner와 Task service 경로는 현행 Runtime에서 도달할 수 없다.
> - 그래서 F-INT03-01은 Legacy Backlog(LB-01)로 이관했고, 수정안은 반려했다.
> - 상세는 `cp1-audit/CP1_AUDIT_CORRECTION.md` §1에 있다. 아래 본문은 제출 당시 기록이며, 정정한 줄에는 표시를 남겼다.

- 범위: PO 정정 지시에 따라 실제 Provider 호출, Capability Probe, 자동 Model Check를 모두 금지한 상태에서 수행했다. 외부 통신은 차단했다.
- 판정:
  - Gateway Candidate `5806381`: **PASS**. Passthrough, tool schema, stream, task_instructions 삽입이 모두 계약대로 동작한다. 운영 `3b94659`와 Provider payload가 byte 단위로 같다.
  - ~~AGCore 쪽: 결함 1건(F-INT03-01)~~ → **정정: 도달 불가 legacy 경로. LB-01로 이관하고 수정하지 않는다.**

## 1. 방법 (2단계 캡처, 실코드 사용)

| 단계 | 실행 위치 | 코드 | 대체한 부분 |
| --- | --- | --- | --- |
| Stage 1 | 로컬 | AGCore `71b737a`. LLM Planner·`AIGatewayClient`·ToolNameCodec 실코드 | Gateway transport를 MockTransport로, `get_call_token_limits`를 고정값으로 대체. 결과: `int03-capture/stage1_agcore_bodies.json` |
| Stage 2 | Pi, `systemd-run IPAddressDeny=any` | Gateway Candidate `5806381`과 운영 `3b94659`을 각각 in-process ASGI로 실행. 정책은 **운영 rev 141 복사본** | Provider transport를 MockTransport로 대체. credential과 caller token은 synthetic 값. lifespan을 실행하지 않아 model_checks 루프가 돌지 않는다. |

- 외부 호출 0회, Provider 과금·Quota 소모 0.
- 이 beta 캡처의 Provider host는 `provider.invalid` 하나뿐이다. 정정: INT-06 route 캡처에는 운영 engine host가 나타난다. 모두 MockTransport가 가로챘고 외부 전송은 0이다.

## 2. 결과 (Candidate = 운영, 모든 case에서 payload sha256 일치)

| Case (AGCore 호출 경로) | Gateway 입력 roles | Provider 출력 roles | 판정 |
| --- | --- | --- | --- |
| 일반 대화 + tool 이력, non-stream (`graph.py`) | system, user, assistant(tool_calls), tool, user | 입력과 완전히 같다 | PASS: passthrough, persona·suffix 주입 0, tools 동일, `tool_choice=auto` 유지 |
| 일반 대화 + tool 이력, stream | 같음 | 같음, `stream=true` | PASS |
| user + task_instructions 형태. 정정: `services.py`는 도달 불가. 같은 형태로 실제 도달하는 호출자는 `app/library/learning.py:194` | user | system(task_instructions), user | PASS: 1회 삽입 |
| Semantic memory (system + user) | system, user | 같음 | PASS |
| LLM Planner (`planner.py`). **정정: 실제 Entry에서 도달 불가** | system(계약 1433자), user, 그리고 `task_instructions` = 같은 계약 | system(계약), system(계약), user | Gateway는 계약대로 동작. AGCore 쪽 중복은 LB-01(legacy, 미수정) |

- Tool 이름: AGCore ToolNameCodec이 `agtools.web_search`를 `agtools_web_search`로 바꾼다. Gateway는 이를 변경 없이 전달한다.
- Provider body 키: `model, messages, stream, temperature, max_tokens, tools, tool_choice`(chat case). 그 밖의 키는 없다.
- `reasoning_effort` 전달은 이번 synthetic credential 범위 밖이다. route가 서비스 프로필로 엔진을 정하기 때문이다. **NOT VERIFIED**로 둔다.

## 3. ~~F-INT03-01~~ → LB-01: AGCore LLM Planner 계약 이중 전달 (정정: 도달 불가 Legacy, 수정 안 함)

> 아래 "영향"과 "최소 변경안"은 **철회**한다. 운영 Beta에서는 발생하지 않는다. `build_llm_planner()`를 호출하는 곳이 `app/`에 없고, `c34206e`에서 연결이 제거됐다. 수정안 diff는 증적에서 삭제했다(이력은 `7c0a827`).


- 원인:
  - `app/workflow/planner.py` (`LLMPlannerAdapter.aplan`)는 계약을 `messages[0]`(system)에 넣고, 같은 내용을 `task_instructions`로도 보낸다.
  - 이 코드는 R3.2 override 모드에서 caller system이 버려지는 문제를 피하려고 넣은 것이다.
  - GW01(12-08 02:16)에서 beta route가 passthrough로 바뀌면서 두 경로가 모두 Provider에 도달하게 됐다.
- 영향:
  - 현재 운영 Beta(Planner on)의 workflow 계획 호출마다 계약 약 1.4k자가 중복된다. 입력 토큰이 낭비되고, 같은 system 지시가 반복된다.
  - Gateway는 계약대로 동작하므로 NET01 결함이 아니다(`reports/defects/` 대상 아님).
- 최소 변경안(미적용, `int03-capture/F-INT03-01_proposal.diff`):
  - `task_instructions`를 쓸 때는 `messages[1:]`(user만)을 보내고, 계약은 task_instructions 채널로 한 번만 전달한다.
  - `invalid_task_instructions` fallback일 때는 원래 `messages`(system 포함)로 되돌린다.
  - `planner.py`는 +4/−1줄이고, 회귀 테스트 2건을 추가한다.
- 변경안 검증(폐기용 worktree에서 실행, AGCore 저장소 무변경):
  - planner 계약 테스트 12/12 PASS.
  - Stage 1 재캡처 결과: Gateway 입력이 `[user]`와 task_instructions다. 따라서 Provider에는 `[system(계약), user]`로 한 번만 간다.
  - AGCore 전체 수집 가능 테스트를 기준선과 비교했다(기준선 651 passed / 53 failed / 63 errors, 환경 의존 기존 실패).
  - 실패 집합이 같다. 예외 1건은 형제 저장소 상대경로(`../AGPilot0006`)를 찾는 테스트로, worktree 위치 때문에 생긴 것이며 원위치에서는 PASS한다.
- **AGCore는 Frozen 상태라 수정하려면 PO 승인이 필요하다.** Checkpoint 1에서 결정을 요청한다.

## 4. 검증 유형

| 유형 | 상태 |
| --- | --- |
| Contract (Gateway 실코드 + 운영 정책 + Mock Provider; AGCore 쪽은 직접 호출 형태 재현) | PASS (Gateway). AGCore planner 중복은 LB-01(도달 불가) |
| Real Provider E2E | NOT VERIFIED (PO 지시로 금지. 조립 완료 후 제품 E2E에서 수행) |
| Capability Probe / Model Check | 실행 안 함 (금지) |
