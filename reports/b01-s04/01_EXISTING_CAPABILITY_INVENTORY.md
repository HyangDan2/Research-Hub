# S04 Existing Capability Inventory

2026-12-12 · Read-only audit · [PO Closure Order](../WO-B01-S03_PO_CLOSURE_ORDER.md) · [최종 핸드오프](../B01-S03-HF01_CODEX_HANDOFF.md)

## 조사 기준

Research-Hub `6e63bd7`의 판정·TODO·보고서·증적과 아래 Git 객체를 대조했다. 제품 소스의 존재와 HTTP 진입점의 연결을 정적으로 확인했다. 실행 결과는 원래 SHA와 환경으로 귀속했다.

| 컴포넌트 | 저장소 | 조사 SHA | 기준 |
|---|---|---|---|
| AGCore | AGPilot0005 | `6853511` | HF01 태그 일치 |
| AGTools | AGPilot0006 | `7eeb4bc` | HF01 태그 일치 |
| DTA | CDXPilot0007 | `e1e5858` | HF01 태그 일치 |
| Desktop | AGPilot0017 | `d21acb3` | HF01 태그 일치. 조립 스크립트와 릴리스 매니페스트 확인 |
| Frontend | AGPilot0011 | `497facc` | S02 pin. Desktop 매니페스트 확인 |
| Gateway | AGPilot0010 | `31b9de9` | HF01 태그 일치. Closure Order상 운영 배포 HOLD. Desktop inference engine 소스는 `70eb0c3` |

## 현재 구현과 증거

아래 AGCore 경로는 `6853511` 기준이다. 테스트 파일명은 기존 검증의 범위를 추적하는 데 사용한다.

| ID | 기능 | 동결 소스에서 확인한 동작 | 기존 증거와 한계 |
|---|---|---|---|
| CAP-01 | Agent Harness | `app/api/agent.py::create_agent_run`이 인증된 범위로 Omni 세션을 준비하고 `AgentRunner`에 넘긴다. `app/runtime/langgraph_r1.py`의 propose → validate → execute와 `app/tools/dispatcher.py`가 제안과 실행을 연결한다. `app/runtime/delivery_gate.py`는 결과 전달 계약을 확인한다. | R36 PRE Final 12개 선택 suite 113/113, 실 LLM 9/9 실행 및 별도 B-07 BLOCKED. 이 수치는 R36 후보 기준이다. |
| CAP-02 | Skills | `app/library/{store,runtime,scoped}.py`, `app/workflow/skills.py`, `app/workflow/omni.py`에서 내장 라이브러리·작업공간 카탈로그, 요약 노출, dispatcher의 lazy `skill.load` 경로를 확인했다. | `test_r33_wp01_library.py`, `test_r33_wp02_project_memory.py`, `test_r35_autonomous_agent.py`. S02 INT01 REG-01 lazy-load 회귀는 R1에서 종결했다. |
| CAP-03 | Rules | `app/workflow/{rules,authorization}.py`와 `app/workflow/omni.py`에 계층·보호 카테고리·도구 허용/거부·승인·호출 상한 집행이 있다. `app/library/scoped.py`에서 프로젝트 Rules를 읽는다. | R3.5 denied-tool 테스트, S01-HF02 및 INT02 Rule 호환 기록. 현재 UI 전체 경로의 S04 재검증은 미실행이다. |
| CAP-04 | Hooks | `app/workflow/hooks.py` 및 `app/library/{runtime,scoped,hook_handlers}.py`에 이벤트·정의·실패 정책·작업공간 범위·승인된 handler가 있다. 제품 진입점에서 session-start를 dispatch한다. | R3.3 프로젝트 격리, R3.5 fail-closed 및 FIX001 권한 비상승 테스트 소스. 동결 후보 양쪽에서의 전체 lifecycle은 별도 검증 대상이다. |
| CAP-05 | MCP | `app/api/workflow.py`에서 서버 등록·목록·삭제를 관리한다. `app/workflow/{mcp,transport,capability_scope}.py`에 discovery, scoped visibility, stdio·streamable HTTP 및 실행 제어가 있다. `library/mcp.json`의 기본 서버 목록은 비어 있다. | `tests/fixtures/mcp_*_server.py`와 R3.5 MCP fixture 테스트. 실제 배포된 MCP 서버·설정·OS별 연결은 확인하지 않았다. |
| CAP-06 | Memory | `app/library/project.py`의 프로젝트 Memory와 `app/runtime/{conversation_archive,semantic_memory,natural_memory}.py`의 대화·브랜치 경로를 확인했다. `app/runtime/runner.py`가 작업공간 Memory를 turn에 연결한다. | R3.3 lifecycle·scope, R3.4 fast-path·job·lease 테스트 소스. R3.4 설계 문서의 목표치와 동결 코드의 실측은 별개다. |
| CAP-07 | 재계획·과잉 실행 | `app/runtime/recovery.py`는 오류·반복·재시도 제한을 다루고 LangGraph가 결과를 모델에 돌려준다. Delivery Gate는 관련성 없는 성공으로 미해결 실패를 가릴 수 없게 한다. | S02 초기 SC-05는 0/2로 trigger 미발생. UI-S1B는 반복 차단 관찰. 후속 HF01의 S5-HF01은 실패 → 힌트 → 모델의 새 호출 → 동일 참고자료 content read를 관찰했다. 이 증거는 해당 평가군에 한정된다. |
| CAP-08 | Approval / Resume | `app/api/agent.py::approve_agent_run`, `app/runtime/runner.py::resume_run`, `app/workflow/safety.py`에 사람 승인, scope·run·capability·args 바인딩, revision 확인, nonce 검사, 같은 run의 재개가 있다. Frontend `hd2ai-shared/agentClient.ts`에 승인 POST 클라이언트가 있다. 동결 Frontend의 `hd2ai-beta/src/App.tsx`에 있는 기존 Workflow 승인·재개 handler는 안내만 표시한다. | R36 B-10은 당시 HTTP 진입점의 pause → approve → resume을 관찰했다. `test_r35_fix002_a2_http_gate.py`는 현재 진입점에 맞춘 기존 테스트 출발점이다. `test_r3_workflow_acceptance.py`의 예전 workflow REST 증거는 역사적 증거다. |

## Capability별 Runtime 도달성과 TO-BE

여기서 도달성은 동결 소스의 제품 진입점 연결을 뜻한다. 활성 환경에서 해당 분기를 실측한 결과는 위 표의 증적과 SHA로 구분한다. TO-BE는 WO 검토용이다.

| ID | AS-IS Runtime Reachability | TO-BE · 승인 후 계약 |
|---|---|---|
| CAP-01 Harness | 제품 HTTP → Omni → AgentRunner의 정적 연결 확인. R36 실행 증거는 과거 SHA에 귀속. | 같은 Entry, Registry, 실행·완료 권한으로 Server/Desktop parity 입증. |
| CAP-02 Skills | `/skill` 명시 요청에서 scoped 본문·참조를 담을 수 있다. 일반 턴에는 관련 요약과 lazy `skill.load` 경로가 있다. | 명시 요청 또는 모델이 관련 Skill을 선택한 경우 scoped 본문만 제한 노출. 무관한 턴에는 Skill 본문 주입 0. |
| CAP-03 Rules | 공유 Tool Runtime에서 effective Rules를 준비하고 dispatcher 경계에서 집행한다. 프로젝트 Rules는 workspace가 필요하다. | scope·우선순위·보호 정책과 오류 처리 검증. 필수 정책 누락으로 권한 확대 0. |
| CAP-04 Hooks | 제품 진입점에서 session-start 연결 확인. 추가 Hook은 등록·scope·이벤트에 의존한다. | 등록된 handler만 범위 내 실행. 전파·실패 정책을 lifecycle fixture로 확인. |
| CAP-05 MCP | 관리/API 및 registry 통합 경로가 있다. 서버 등록·가시성·권한이 조건이며 배포 연결은 미실측이다. | Reference Server와 B0.31-MCP 증거를 재사용하고 HDAI 제품 도달·결과 귀속만 검증. [중복 분석](07_MCP_COMPLIANCE_OVERLAP_ANALYSIS.md) |
| CAP-06 Memory | 제품 runner가 활성 설정·scope·query를 사용해 관련 Memory를 선택하고 비어 있으면 삽입하지 않는다. | 관련 범위·버전·예산을 통과한 Memory만 선택 주입. 무관·미승인·삭제 항목은 주입 0. |
| CAP-07 재계획 | 정규화된 오류와 제한이 model turn으로 이어진다. S02에서 자연 복구를 관찰했다. | Task Success와 token·dispatch·tool 효율을 같은 평가군에서 분리 비교. |
| CAP-08 Approval/Resume | 백엔드 동일 run 경로는 연결되어 있다. 현 Frontend workflow 승인·재개 버튼에서 API 호출 연결은 확인되지 않았다. | 제품 UI와 HTTP/SSE를 동일 run에서 연결하고 승인 전·후·거부·중복·취소 부작용을 검증. |

## 증적 해석

- R3.5 FIX001의 Frozen-12 / Confirm-4 실험은 AGCore `d8b79d62` 기준이다. 보고된 12/12·4/4를 S04 기준선이나 HF01 결과로 사용하지 않는다. 출처는 AGCore `6853511:docs/r35/R35_FIX001_REPORT.md`다.
- S01-HF02는 선택 134/134와 전체 failset 114를 별도로 기록했다. S02 R1은 `fcf831e`의 REG-01 종결과 `ff84c36`의 E2E 136/136 재사용을 기록했다. HF01 전체 AGCore는 999 passed, 51 failed, 63 errors, 167 skipped와 동일 failset 114를 기록했다. AGTools 250 passed / 1 skipped, DTA 110 passed, Gateway 193 passed / 2 skipped, Desktop smoke 52/52도 HF01 기존 기록이다. [S01-HF02](../WO-B01-S01-HF02_CLOSURE_REPORT.md) · [S02 INT01-R1](../WO-B01-S02-INT01-R1_REPORT.md) · [S03-HF01](../WO-B01-S03-HF01_REPORT.md)
- S04 감사에서는 제품 테스트·실 provider·실 MCP·Desktop 후보 실행·Pi 접근을 수행하지 않았다. S03 Deferred Verification 7건은 그대로 NOT VERIFIED이며 [Backlog Mapping](03_BACKLOG_MAPPING.md)에 연결했다.

## Research-Hub 증적

[R36 PRE Final](../WO-R36-PRE-FINAL_CLOSURE_REPORT.md) · [R36 라이브 E2E 기록](../../evidence/r36-pre-final/live_nvidia_functional_e2e.json) · [INT02](../WO-B01-INT02_REPORT.md) · [S02 초기 실 LLM](../WO-B01-S02_U2.6_REAL_LLM_E2E_REPORT.md) · [S02 HF01 교정](../WO-B01-S02_U2.6_HF01_CORRECTION_REPORT.md)
