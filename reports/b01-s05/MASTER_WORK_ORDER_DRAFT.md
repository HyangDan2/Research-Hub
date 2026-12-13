# WO-B01-S05-ADAPTIVE · Master Work Order 초안

**Design GO · Implementation 승인 대기.** 기준은 HDAI B0.1 S04 Core HF02의 고정 후보와 [Component Pins](../b01-s04/hf02/component-pins.json)다. AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`, Desktop `db9a71a50f56092b64b1483650b7eb2d49f54431`. S04 UAT, 실 Provider, Muse 판정과 Formal Acceptance를 각각 추적한다. 본 초안의 승인으로 main 병합이나 배포가 열리지는 않는다.

Muse의 S04 전체 QA는 PO DEFER 근거로 PASS이며 P0/P1은 0이다. 실 Provider 품질은 미검증이고 Pi ARM64·sandboxed stdio의 Engineering 실측은 Muse 표적 판정 대기다. [독립 판정 이력](https://github.com/HyangDan2/Research-Hub/blob/a900100af0139eaa610ae4186f15cf775d1432ff/reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md#final-closure--po-defer-decision-2026-12-14)

## GATE-01 · 기존 구현 감사

감사 대상은 HF02 고정 소스와 Research-Hub의 [S04 아키텍처](../b01-s04/core/03_ARCHITECTURE_AND_IMPLEMENTATION.md), [Backlog](../b01-s04/03_BACKLOG_MAPPING.md), [S05 인계](../b01-s04/hf02/CLOSURE_REPORT.md#s05-engineering-handoff)다. 아래 판정은 코드 검토다.

| 범위 | 동결된 동작 | S05 계약 초안 |
| --- | --- | --- |
| Subagent / Delegation | `app/runtime/runner.py`의 AgentRunner가 진입, 세션, 승인·취소를 소유한다. `autonomous_harness.py`는 이 경로로 위임하는 facade다. `core/auth.py`의 delegated owner는 호출자 인증 계약이다. | 별도 Agent Runtime 없이 동일 Runner에서 부모가 선언된 자식 작업을 제안하고 기존 Validator가 허용된 범위만 발행한다. 자식의 모델·도구 호출은 같은 프로비저닝과 예산 원장을 통과한다. |
| Trace / Shared Task State | `runtime/event_bus.py`의 실행 이벤트, `tracing/events.py`의 trajectory, `runtime/task_state.py`의 계획·todo projection, conversation archive와 EvidenceTracker가 있다. | 서버가 발급한 부모·자식 식별자와 이벤트 인과관계를 기존 trace에 추가하고, 버전이 있는 작업 상태에만 자식 기여를 반영한다. 최종 전달 판정은 부모의 Sole Delivery Gate에 남는다. |
| Scope / Approval | `workflow/safety.py`, `runtime/policy/validator.py`, `runner.py`가 scope·효과·승인 nonce와 tool revision을 검증한다. | 위임 scope는 부모 권한과 요청 범위의 교집합이다. 자식에 부모의 승인 증표를 묵시 전달하지 않는다. 사람 승인은 자식 run, 도구와 revision, 대상, 인자 해시와 만료에 귀속한다. |
| Workflow Reuse | `library/workflows.py`가 입력과 파라미터를 검증하고 `library/runtime.py`가 버전 있는 정의를 제공한다. `runner.py`는 S04 Workflow를 모델 가이드로 사용한다. | 승인된 정의·revision의 가이드를 기존 Runner에 바인딩한다. 효과 기록은 출처로 참조하며, Replay와 실제 효과 재실행은 별도 Architecture Contract 및 PO 승인 대상으로 둔다. |
| Continuous Learning / Promotion | `library/learning.py`는 성공한 Tool Evidence를 이용해 검토할 Skill 초안을 만든다. `api/agent.py`의 feedback은 소유권·무결성·중복을 확인한다. `runtime/semantic_memory.py`는 별도 scope의 메모리 후보를 검증한다. | 기존 학습 후보·검증 증거의 출처와 평가를 연결한다. 학습 산출물을 런타임 Library에 자동 활성화하는 경로는 만들지 않는다. 생산 승격은 별도 계약과 PO 권한을 요구한다. |
| AGTools / Tool Discovery | AGTools manifest와 효과 메타데이터는 UnifiedToolRegistry를 거쳐 OmniToolRuntime에 노출된다. | 기존 discovery 계약과 namespacing을 유지한다. 선언된 capability만 상속하며 대상별 키워드, 도구명 규칙, 자연어 정규식으로 실행 여부를 결정하지 않는다. |

## GATE-02 / GATE-03 · 제안 구조와 구현 범위

```mermaid
flowchart LR
  E[Existing Agent Entry] --> R[Sole AgentRunner]
  R --> G[Sole LangGraph Runtime]
  G --> P[Model proposal]
  P --> V[Existing Action Validator]
  V --> O[OmniToolRuntime / UnifiedToolRegistry]
  V --> C[Scoped child run in the same AgentRunner]
  C --> G
  O --> T[EvidenceTracker and existing Trace]
  C --> T
  T --> D[Sole Delivery Gate]
  T --> L[Experience candidate and evaluation]
  L --> H[PO-approved promotion contract]
```

1. **WP-01 위임과 통제** · AGCore 소유. 스키마 기반 제안 → 검증 → 실행, 감사 가능한 scope 교집합, 상한을 공유하는 depth·fan-out·모델 및 tool budget, 부모 취소 전파, effect 상태 확인을 정의한다. 자식 오류는 Canonical Error Contract를 유지한다.
2. **WP-02 상태와 Trace** · AGCore 소유. root/parent/child IDs, 이벤트 순서와 명시적 병합 권한, 취소·오류·승인 projection을 정의한다. Frontend는 기존 SSE/REST projection을 표시한다. Desktop은 호환성·조립 검증만 한다.
3. **WP-03 Workflow reuse** · AGCore와 AGTools 계약 검토. 기존 정의 revision과 검증된 input binding을 재사용한다. 만료·비활성·타 workspace 입력·변경된 capability에 대한 fail-closed 계약과 기존 Tool Discovery를 검증한다.
4. **WP-04 경험 평가** · 기존 Library와 feedback 경로로 scope, 도구/모델/계약 버전, 증거, 평가 조건, 재현 가능한 근거를 저장한다. 초기 상태는 검토 가능한 후보만 허용한다. 평가 실패·오염·만료가 활성 동작을 바꾸지 못해야 한다. 별도 승격 계약에 평가 기준, 권한, 서명된 revision, 롤백과 감사 이력을 제안한다.
5. **WP-05 호환성 및 인계** · Gateway·DTA·MCP Reference Server의 동결 계약을 유지하고 필요 영향이 드러나면 PO에게 범위를 제기한다. S01~S04 입구, 승인, Canvas, Workspace·증적, SSE와 오류 호환성을 확인한다.

## GATE-04~07 · 검증 및 승인

| 기준 | 제출할 증적 |
| --- | --- |
| GATE-04 실제 Diff | 동일 실행 경로의 기준과 실제 Snapshot/UML. 별도 Registry·Dispatcher·Agent Runtime이 생기지 않았음을 diff와 제품 entry 경로로 보인다. |
| GATE-05 실행 검증 | 동일 고정 workload의 위임 없이/위임 포함 실행, tenant·workspace·도구 권한 누출 0, 중복 효과 0, stale 승인 거부, 자식 예산 합계, 부모 취소·타임아웃 시 live 자식 0, 부모의 증적 기반 전달 판정, 승인된 Workflow revision만 사용, 평가 실패/오염 시 승격 0. Fixture·실행·실 Provider 증거를 구분한다. Provider 비용·호출 상한과 학습 평가 기준은 승인 전에 고정한다. |
| GATE-06 SSoT | GOV 승인, component pin, 실행 조건, 증적, 리포트와 Finding의 링크. Frontend 기준선 실패 49건은 별도 기술부채로 남긴다. |
| GATE-07 PO 리뷰 | 구현 착수, Workflow Replay, 운영 학습 승격을 각각 승인한다. Muse는 승인된 범위에서 독립 판정한다. |

S04 Finding은 S04 브랜치에서 교정·표적 회귀 후 필요한 변경만 S05로 가져온다. P0/P1 또는 핵심 구조 결함이 발견되면 영향받는 S05 범위를 중단하고 PO에게 보고한다. HF02 태그와 HF01 롤백은 보존하며 S05 기능은 S04에 역반영하지 않는다.
