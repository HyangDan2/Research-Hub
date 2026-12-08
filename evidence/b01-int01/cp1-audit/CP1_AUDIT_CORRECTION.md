# Checkpoint 1 독립 감사 정정 보고

- 일시: 2026-12-08 · 상태: **Checkpoint 1 HOLD 유지**. 이 문서는 감사 결과에 따른 정정만 담는다.
- 이번 정정 작업의 제약:
  - 모델·Provider 호출 0회, Capability Probe 0회, 자동 Model Check 0회.
  - 운영 서비스 변경 0건.
  - AGCore·AGTools·Gateway·DTA·Desktop 코드 변경 0건.
  - Engine Refactoring과 Legacy Runtime 수정 없음.
- 정적 감사 기준 코드: AGCore `71b737a`. Pi Beta 배포본과 파일 해시가 같다(INT-02, 579/579).

## 1. F-INT03-01: 수정안 반려, Legacy Backlog로 이관

### 1.1 감사 지적

INT-03 Stage 1은 `LLMPlannerAdapter`를 하네스에서 **직접 생성해 호출**했다. 따라서 이 캡처는 현행 Sole Runtime의 실행 증거가 아니다.

### 1.2 Call Path 정적 감사 (실제 Agent Entry 기준)

| 단계 | 결과 |
| --- | --- |
| 운영 진입점 | `app/main.py`가 등록하는 router: agent(`POST /api/v1/agent/runs` — `app/main.py:145` prefix `/api/v1` + `app/api/agent.py:24` prefix `/agent`, `:122` `/runs`; HF02 FIX-05 정정), conversations, canvas, workflow(`/tools`, `/skills`, `/mcp/servers`만 남음), workspace, knowledge, library, customizations, learning, verification, commands, demo, render. `/plan` 엔드포인트는 없다. |
| Agent 실행 경로 | `POST /api/v1/agent/runs` (`app/api/agent.py:122`) → `app.runtime.runner.runner` → `app/runtime/langgraph_r1.py` → `app/runtime/graph.py` `model_node` → `client.execute(...)` (`graph.py:335`) |
| `Planner(` / `build_llm_planner(` / `LLMPlannerAdapter(` 생성 | `app/` 안에서 **0건**. `app/workflow/__init__.py`는 이름을 re-export만 한다. `app/library/workflows.py`는 `PlanStep` 타입만 import한다. |
| `.aplan(` 호출 | `app/workflow/planner.py` 내부(`Planner.aplan` → `self.llm.aplan`)뿐이다. 외부 호출자는 없다. |
| `AGCORE_R3_LLM_PLANNER` 읽는 곳 | `build_llm_planner()` 한 곳. 이 함수의 호출자가 `app/`에 없으므로 운영 Beta 환경의 `AGCORE_R3_LLM_PLANNER=on`은 **효과가 없다**. |
| 동적 import | `importlib`/`__import__`로 planner를 불러오는 경로 0건 |
| 연결이 끊긴 시점 | `c34206e`(WO-R36-PRE-FINAL "physical elimination of legacy runtimes")가 `app/workflow/runtime.py`(1884줄)와 `app/workflow/__init__.py`의 `build_llm_planner(...)`·`Planner(llm=...)` 조립 코드, 그리고 `app/api/workflow.py`의 `/plan`·`/runs` 엔드포인트를 제거했다. `c34206e`는 `71b737a`의 조상이다. |
| 남은 사용처 | 테스트와 하네스뿐이다: `tests/test_r32_planner_contract.py` 등 6개 파일, `tests/uat_live/r34_planner_qualification.py`, `tests/qualification/*` |

**판정:** 실제 Agent Entry에서 `LLMPlannerAdapter.aplan`까지 **도달할 수 없다**(UNREACHABLE).

### 1.3 정정 내용

- F-INT03-01을 "운영 Beta에서 발생 중인 Medium 결함"으로 분류한 것은 **틀렸다**. 운영 경로에서는 발생하지 않는다.
- 재분류: **Legacy Backlog (LB-01)**. 내용은 "도달 불가 legacy 코드 `LLMPlannerAdapter`의 계약 이중 전달"이다. 수정하지 않는다.
- 최소 변경안(`F-INT03-01_proposal.diff`)은 **반려**한다. Research-Hub 증적에서 삭제하며, 이력은 커밋 `7c0a827`에 남는다.
- Planner 경로의 F-INT03-01 판정을 철회하므로, INT-03 Gateway 쪽 판정은 PASS 하나만 남는다.

### 1.4 같은 기준으로 다시 본 INT-03 Stage 1의 나머지 case

Stage 1은 다섯 case 모두 하네스에서 `AIGatewayClient`를 직접 호출했다. 실제 Entry를 거친 캡처가 아니다. 각 case를 같은 기준으로 다시 분류한다.

| Stage 1 case | 실제 Entry 도달 여부 (정적) | 정정 |
| --- | --- | --- |
| planner | 도달 불가 | 위 §1.3 |
| chat_tools (stream 포함) | 도달. `graph.py:335 client.execute(messages, tools, tool_choice, stream, reasoning_effort, …)` | 형태 재현(직접 호출)으로 표기한다. Gateway 계약 PASS는 유지한다. |
| task_service (`app/runtime/tasks/services.py`) | **도달 불가**. `ModelInvoker`·`RequestPlanner`를 생성하는 곳이 `app/`에 0건이다(`c34206e`에서 `tasks/bootstrap.py`·`orchestrator.py` 제거). | "Task service 경로"라는 표기를 철회한다. 실제로 도달하는 `task_instructions` 호출자는 `app/library/learning.py:194`(`/api/v1/learning/proposals`)이다. 이 호출은 user 1개 + `task_instructions`로, 캡처한 형태와 같다. 정적 대조만 했고 Entry를 거친 캡처는 없다. |
| semantic_memory | 도달. `runner.py` → `semantic_memory.enqueue`, worker → `semantic_memory.py:249` | 형태 재현으로 표기한다. 실제 호출에는 `response_format=SCHEMA`가 붙는데 캡처에는 없었다. Gateway passthrough 판정에는 영향이 없다. |

## 2. Public / Solver / Beta-QA 보고와 제출물의 불일치

| 보고 내용 | 실제 | 정정 |
| --- | --- | --- |
| INT-06 표, Manifest `payload_contract`: "beta/public/solver/beta-qa에서 candidate와 deployed 일치" | 제출한 `stage2_gateway_capture.py`와 `stage2_*.json`은 **`hd2ai-beta` route만** 호출한다. 나머지 3개 route는 별도 스크립트 `int06_routes_capture.py`로 검증했는데, 스크립트와 결과 JSON이 **제출되지 않았다.** | 스크립트와 결과 JSON(`int06_cand.json`, `int06_prod.json`)을 `int03-capture/`에 추가했다. 운영 정책의 persona 본문은 sha256과 길이로 가렸다. 결과 JSON은 Pi 격리 디렉터리의 원본을 그대로 가져온 것이며, 재실행하지 않았다. |
| INT-06: "같은 caller body" | AGCore·Public·Solver 실제 caller의 payload가 아니다. **합성 body 2종**(`system_user`, `history`+stream)을 route마다 넣었다. | "합성 caller body 2종, 3개 route 각 2 case, 총 6 case"로 정정한다. 실제 caller 형태(tools, task_instructions, 이미지 등)는 이 3개 route에서 검증하지 않았다(**NOT VERIFIED**). |
| INT-03: "캡처된 Provider host는 `provider.invalid` 하나뿐" | beta 캡처에서는 맞다. route 캡처의 host는 운영 정책 engine에 따라 `api.exaone.ai`(public), `generativelanguage.googleapis.com`(solver), `provider.invalid`(beta-qa, 합성 credential)였다. | MockTransport가 요청을 가로챘고 실행 unit은 `IPAddressDeny=any` 상태였다. 그래서 외부로 나간 요청은 없다. 다만 "host 1개"라는 진술은 beta에만 해당하도록 정정한다. |
| "6개 case 모두 byte 단위로 같음" | 결과 JSON에서 `payloads`와 `results`가 모두 같다(cand == prod). | 유지 |

route별 결과 (cand = prod):

| Route | mode | case | Provider 출력 roles | 비고 |
| --- | --- | --- | --- | --- |
| hd2ai-public | override / trim | system_user | system(route persona), user | caller system 버림 |
| hd2ai-public | | history+stream | system(persona), user, assistant, user | |
| hd2ai-solver | merge / reject | system_user | system(persona), system(caller), user | `reasoning_effort` 키 포함 |
| hd2ai-solver | | history+stream | system(persona), user, assistant, user | |
| hd2ai-beta-qa | passthrough / reject | system_user | system(caller), user | 합성 nvidia credential |
| hd2ai-beta-qa | | history+stream | user, assistant, user | |

## 3. O-2 자동 Model Check: Pickle에게 이관

- 이관 문서: `reports/defects/NET01-O2.md`
- Claude는 자동·수동 모델 테스트를 실행하지 않는다. Candidate의 egress 차단도 유지한다.

## 4. O-4 교정안 (Assembly 재현성 한정, 미적용)

- 파일: `cp1-audit/O-4_assemble_b01_proposal.diff`. 대상은 `AGPilot0017/scripts/assemble_b01.sh`이고 `git apply --check`를 통과했다.
- 범위: 아래 두 가지만 바꾼다.
  1. **고정 SHA Frontend 빌드:** `git archive $FRONTEND_SHA hd2ai-beta hd2ai-shared`로 임시 디렉터리에 풀고 `npm ci`(lockfile) 후 빌드한다. 작업 트리와 기존 `node_modules`는 쓰지 않는다.
  2. **Python Dependency 격리:**
     - 공유 `.venv` symlink를 없애고 bundle 안에 `venv --copies`로 새 런타임을 만든다.
     - AGCore·AGTools `requirements.lock`을 설치한다.
     - `hd2_inference_engine`은 고정 `ENGINE_SHA`의 archive에서 설치한다.
     - DTA는 고정 SHA archive에서 일반 설치한다(editable 아님).
     - `pip freeze`로 editable 설치가 0건인지 검사하고 provenance 파일을 기록한다.
     - launcher의 system python fallback을 제거한다(fail-closed).
- 범위 밖이라 바꾸지 않는 것: 고정 SHA 값(`DTA_SHA=bbc97e8` 유지, `ENGINE_SHA=3b94659`는 같은 baseline 짝), Info.plist, supervisor, 서명·배포.
- 검증 상태:
  - `bash -n`과 `git apply --check` PASS.
  - Frontend archive 빌드의 바이트 일치는 INT-05에서 같은 방식으로 확인했다.
  - **Python 런타임 구성과 전체 실행은 NOT EXECUTED**: 적용하지 않았다.
- 알려진 위험 (미검증):
  - AGCore `requirements.lock`은 Pi aarch64·Python 3.11 기준이고, AGTools lock과의 동시 설치 충돌 여부를 확인하지 않았다.
  - `venv --copies`도 base Python stdlib를 참조하므로 완전한 relocatable bundle은 아니다. 기존 symlink 방식과 같은 한계다.
- 적용하려면 PO 승인이 필요하다. 대상은 S01 Desktop 저장소다.

## 5. Regression: 기존 실패와 신규 실패 분리

상세: `cp1-audit/REGRESSION_FAILSET.md`

| 실행 | 결과 |
| --- | --- |
| 기준선 `e2cc8ad` (R36-PRE 최종, S01 직전) | 632 passed / 51 failed / 63 errors |
| S01 head `71b737a` | 651 passed / 53 failed / 63 errors |
| 실패 ID 비교 | 공통 114 · **신규 2** · 해소 0 |

**기존 실패 114건**은 기준선과 같으며 수정하지 않는다.

| 분류 | 건수 |
| --- | --- |
| A: R36 legacy 물리 제거로 없어진 모듈·이름을 import | 71 |
| B: 제거된 엔드포인트·속성 호출 | 17 |
| C: 환경 의존(sandbox-exec) | 1 |
| D: 그 밖의 기대값 불일치(개별 원인 미분석) | 25 |

- 정정: 기존 보고의 "환경 의존 기존 실패(공개 저장소에 없는 모듈, 형제 저장소 경로 등), S01과 무관"은 틀렸다. 대부분 **R36 legacy 제거 후 정리되지 않은 테스트**다. 그리고 S01과 무관하지 않은 2건이 있다.

**신규 실패 2건**은 S01에서 생겼고, 둘 다 미수정이다. 기존 S01 회귀 134건(17 suites)에 포함되지 않은 legacy R2 테스트라서 S01 Closure 때 드러나지 않았다.

| 테스트 | 원인 커밋 | 내용 | 판단 필요 |
| --- | --- | --- | --- |
| `test_r2_workspace_am01_folder.py::test_source_deletion_requires_operator_opt_in` | `27f732e` (S01 U1.1) | S01 §4 규칙("외부 server_mounted_folder disconnect는 host 파일을 절대 삭제하지 않음")에 따라 `confirm=True`여도 `SOURCE_DELETE_NOT_PERMITTED`가 난다. R2 테스트는 confirm 후 삭제를 기대한다. | 의도된 규격 변경이다. legacy 테스트 기대값을 갱신할지, S01 규격을 재확인할지 정해야 한다. |
| `test_r2_workspace_storage.py::test_workspace_crud_and_restart_persistence` | `2731bf0` (S01 U1.2) | `validate_name`이 앞뒤 공백을 trim하기 **전에** 끝의 공백·마침표를 거부한다. 그래서 Workspace 표시 이름 `"  첫 워크스페이스  "`가 이전에는 trim 후 생성됐지만 지금은 `INVALID_PATH`로 거부된다. | API 동작 변경이다. Beta UI(`705e8aa`)에서는 `createWorkspace` 호출자가 0건이라 현재 화면 영향은 없다(정적 확인). Workspace 표시 이름에 파일명 규칙을 적용할지 PO가 판단해야 한다. |

- 영향:
  - S01 Closure Report의 "회귀 134/134"는 선택한 17개 suite 기준으로는 맞다.
  - 그러나 "전체 실패는 S01과 무관"이라는 진술은 정정한다.
  - AGCore는 Frozen 상태라 수정하지 않았다.

## 6. 정정된 Pending 목록

| ID | 이전 | 정정 |
| --- | --- | --- |
| F-INT03-01 | AGCore 결함 Medium, 운영 발생 중, 수정안 승인 요청 | **LB-01 Legacy Backlog**: 도달 불가, 수정 안 함, 수정안 반려 |
| O-2 | Pickle / PO 판단 | **Pickle 이관** (`reports/defects/NET01-O2.md`). Claude는 모델 테스트를 실행하지 않는다. |
| O-4 | 수정 여부 PO 판단 | 재현성 한정 교정안 제출(미적용). 적용은 PO 승인 사항 |
| R-01 (신규) | — | S01 신규 실패: am01 source delete. 규격 확인 필요 |
| R-02 (신규) | — | S01 신규 실패: Workspace 이름 trim 거부. PO 판단 필요 |
| 보고 정정 | Public/Solver/Beta-QA "같은 caller body" | 합성 body 2종으로 정정. 제출물 보완 |
| NV-1 ~ NV-4 | — | 변동 없음 |
