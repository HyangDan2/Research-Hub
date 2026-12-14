# S05 Capability Delta Audit

WO-B01-S05-ADAPTIVE · GATE-01/02 · 2026-12-14 · REV.01 고정 소스 정적 감사

HF02 manifest의 7개 핀으로 GitHub 소스 스냅샷을 확보했다. AGCore의 등록된 API부터 Runner, LangGraph, Validator, Omni와 Library 호출 경로를 추적하고, 나머지 컴포넌트는 변경 접점과 패키지 의존성을 확인했다. 아래 판정은 소스에 대한 설계 결정이다. 제품 경로 재실행과 독립 QA 판정은 각각 후속 Engineering과 Muse의 증적을 사용한다. [HF02 Component Pins](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/hf02/component-pins.json)

| 판정 | 적용 |
| --- | --- |
| REUSE | 기존 실행 또는 데이터 계약을 유지하고 기존 진입점에서 조립한다. |
| FIX | 기존 경로에 확인된 통제 또는 호환성 차이를 좁게 보완한다. |
| NEW | 제품 경로에 없는 기능을 기존 소유자 안에 추가한다. |
| DEFER | 소유 세션 또는 선행 승인으로 넘기고 현재 작업 범위에서 제외한다. |

| ID | 판정 | 고정 소스에서 확인한 동작 | S05 작업 |
| --- | --- | --- | --- |
| A1 | REUSE | AGCore `api/agent.py`의 Agent run API와 `runtime/runner.py`의 `AgentRunner`가 세션·실행·승인·취소를 맡는다. `runtime/autonomous_harness.py`는 기존 Runner에 위임한다. `core/auth.py`의 owner delegation은 인증 계약이다. | 동일 Runner/Graph에서 자식 run을 소유한다. 기존 인증과 제품 입구를 사용한다. |
| A2 | NEW | Runner 세션과 `runtime/langgraph_r1.py`의 Propose → Validate → Execute 흐름은 단일 run 중심이다. 제품 경로에서 동적 부모·자식 run, 의존성 조인, 병렬 예약 계약을 확인하지 못했다. | 타입이 있는 모델 제안, 서버 발급 lineage, 의존성 조인, 순차·제한 병렬 실행을 추가한다. |
| A3 | FIX | `runtime/policy/validator.py`, `workflow/safety.py`, Runner에 scope·인자·nonce·만료·tool revision 검증이 있다. `gateway/dispatch_budget.py`와 `workflow/budget.py`는 기존 dispatch 및 컨텍스트 한도를 다룬다. | 기존 경계에 부모·자식 예약과 총량 정산, 취소·승인 전파, 개별 자식 승인 바인딩을 보완한다. |
| A4 | REUSE | `workflow/omni.py` → `workflow/omni_tools.py`는 `UnifiedToolRegistry`/ToolSpec을 사용한다. AGTools `app/api/v1/tool_manifest.py`가 manifest를 제공한다. `workflow/ledger.py`의 기존 효과 원장은 중복 실행 및 불확실한 결과를 처리한다. | manifest·효과 정책과 원장의 기존 의미를 유지한다. 안정적인 작업 식별자와 현재 scope 검증을 사용한다. |
| A5 | FIX | `knowledge/references.py`의 EvidenceTracker, `runtime/event_bus.py`, `runtime/task_state.py`, `tracing/events.py`와 `runtime/delivery_gate.py`에 증적·진행·전달 경계가 있다. | 자식 증적과 lineage를 검증·중복 제거해 부모의 기존 EvidenceTracker에 반영한다. 부모가 사용자 전달을 결정한다. |
| B1 | REUSE | `api/workflows_library.py::workflow_guidance`가 고정 revision과 검증 입력을 모델 가이드로 구성한다. `library/workflows.py`가 입력 스키마와 binding을 검증하며 `library/project.py`가 revision·활성 checksum·복원을 관리한다. | 기존 Library·Runner 경로에서 선택한 가이드를 바인딩한다. `api/workflow.py`에 남은 관리 API는 유지한다. 과거 실행 API는 삭제되어 있다. |
| B2 | NEW | S04 Workflow는 작성·검증·선택·가이드에 해당한다. 완료 run에서 버전 있는 재사용 후보를 추출하거나 deterministic/adaptive segment로 구분하는 제품 계약을 확인하지 못했다. | 증적에서 구조와 타입 있는 파라미터를 추출한다. 순수 계산과 가이드 재사용의 적격성 및 재계획 계약을 추가한다. |
| B3 | REUSE | `runtime/recovery.py`, `runtime/langgraph_r1.py`는 실패 원인과 복구 제약을 모델에 전달한다. Omni 효과 원장은 완료·실패·불확실 상태를 갖는다. | 복구 힌트와 원장 상태를 그대로 쓴다. 새로운 Tool Call은 현재 모델이 새로 제안한다. |
| B4 | DEFER | `langgraph_r1.py`에는 복구를 포함한 시스템 Tool Call 생성 금지가 명시돼 있다. 오래된 R3 실행 문서·테스트는 현재 API 계약과 차이가 있다. | 저장 정의에서 직접 dispatch를 일으키는 자동 Replay는 RFC 별도 결정으로 유보한다. |
| C1 | REUSE | `api/learning.py`와 `library/learning.py`의 SkillLearning이 완료/부분 run의 성공 Tool Evidence를 확인하고 Skill 초안·출처·유사도·검증을 제공한다. `api/agent.py`의 feedback은 소유·무결성·중복을 확인한다. | 경험·후보·평가를 동일 근거에 연결한다. 의견과 부분 성공은 후보 가설의 신호로 사용한다. |
| C2 | FIX | `SkillLearning.approve`는 형식 검증 뒤 Project에 기록하고 scoped registry를 갱신한다. `_extract`는 모델 실패 시 deterministic outline으로 전환하며 extractor 출처는 현재 후보에 기록한다. | S05 출처를 가진 후보는 scope·revision·평가·사람 승인을 검사하는 경로로 한정한다. 기존 승인/활성 API에서 S05 후보 우회를 막고 extractor 출처와 실패를 노출한다. |
| C3 | NEW | `library/project.py`는 revision과 활성 checksum을, `library/scoped.py`는 scoped Skill 선택을, `runtime/semantic_memory.py`는 메모리 후보 검증을 제공한다. 평가 결과에 연결된 후보 격리→승격→이전 revision 복귀 계약은 확인하지 못했다. | 기존 저장·선택 경계에 평가, 검토, 격리, 승인된 revision만 조회, 원복 및 감사 기록을 연결한다. |
| C4 | DEFER | 현재 제공 증거에 실 Provider Task Success가 없다. | 검증되지 않은 후보의 승격은 금지한다. 운영 활성화, 무인 승격, 교차 tenant 재사용은 이번 승인안의 실행 범위에서 제외한다. |
| X1 | FIX | Frontend `hd2ai-beta/src/AgentRunPanel.tsx`와 공유 승인 카드가 기존 실행 투영을 소비하며 Desktop 패키지가 해당 Frontend를 조립한다. | 기존 SSE/REST를 additive 방식으로 확장한다. 실제 입구에서 자식 승인·취소·증적 요약을 확인하고 기존 클라이언트를 호환한다. |
| X2 | REUSE | DTA `provider_adapter/protocols/base.py`, Gateway `gateway.py`, Desktop engine `engine.py`는 기존 Provider 라우팅·도구 응답 계약의 일부다. Desktop `.github/workflows/`는 기존 조립 경계다. | Gateway·DTA·Desktop engine 및 MCP Reference Server 핀은 기준선으로 유지한다. Desktop은 조립·호환성 영향만 검증한다. |
| X3 | DEFER | S04 QA 판정과 PO 지시에 잔여 검증 및 부채의 소유자가 정해져 있다. | S04 세션이 처리한다. S05 영향이 확인되면 관련 핀·호환성·회귀 증적만 조정한다. |

[AGCore 고정 소스](https://github.com/HyangDan2/AGPilot0005/tree/b34bca0196d765d3f08ea2e79b1891623b827b99) · [AGTools 고정 소스](https://github.com/HyangDan2/AGPilot0006/tree/01f212b49061726fb3f8d71782bef5dbc34a6668) · [Frontend 고정 소스](https://github.com/HyangDan2/AGPilot0011/tree/038e79b73bd4a458755411a411ab72ebc9566e42) · [Desktop 고정 소스](https://github.com/HyangDan2/AGPilot0017/tree/db9a71a50f56092b64b1483650b7eb2d49f54431)


## REV.01 Backlog Reconciliation

WP-A는 A1~A5와 X1의 계층 관측을 소유한다. A2/A3의 병렬 실행은 검증된 read-only에 한정하며 부모가 side-effect를 직렬 처리한다. WP-B는 B1~B4와 A4의 효과 원장 확장을 소유한다. B4는 Deterministic Tool Replay에만 적용하고 Workflow-guided Execution은 승인 범위다. WP-C는 C1~C4와 X1의 평가·승인 상태를 소유한다. C4 중 평가된 후보의 사용자 승인 활성화는 허용하며, 무검증·무인 승격은 계속 HOLD다. X2는 동결 의존성 검증, X3은 S04 Verification Track이다. 최초 Capability Gap과 실제 구현 Diff를 구분하며 변경된 대상 SHA를 최종 보고에 추가한다.
