# RFC-B01-S05-01 · Workflow Replay의 실행 권한

상태 **ACCEPTED IN REV.01 · Workflow-guided Execution** · WO-B01-S05-ADAPTIVE · 결정권자 S05 PO 및 Architecture 승인권자

S04는 복구를 포함해 시스템이 Tool Call을 생성하는 것을 금지한다. 따라서 저장된 성공 호출의 이름·인자·승인을 복원해 dispatcher에 전달하는 Replay는 이 금지와 충돌한다. 사용자 승인, 이전 실행 기록, idempotency key는 현재 모델 제안과 ActionValidator를 대체할 수 없다. [S04 QA 구조 판정](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md#qa-06-architecture--security-static-audit-at-b34bca0-pass) · [동결 LangGraph](https://github.com/HyangDan2/AGPilot0005/blob/b34bca0196d765d3f08ea2e79b1891623b827b99/app/runtime/langgraph_r1.py)

## 승인 범위

| 방식 | 처리 |
| --- | --- |
| 기존 advisory 선택 | 활성 Workflow revision을 가이드로 제공하는 S04 경로를 재사용한다. |
| 결정적 재사용 | 스키마 검증, 순수 값 바인딩과 순서 정규화, 현재 유효한 기존 근거 참조를 허용한다. 네트워크·파일 쓰기·도구 dispatch 및 외부 효과가 없는 입력 처리로 한정한다. |
| 적응형 재사용 | 검증된 구조·근거·실패 상태를 일반 모델 턴에 전달한다. 모델이 호출 여부·대상·인자를 새로 제안하고 ActionValidator와 Omni를 통과한다. |
| 저장 호출 자동 실행 | B0.1 S05 제안 범위에서는 유보한다. 조회 작업도 Tool Call이면 같은 모델 제안 경계를 적용한다. 자동 dispatch가 필요해지면 Constitution 변경 영향, 위협 분석, 권한·효과 모델 및 별도 승인을 포함한 후속 RFC가 선행한다. |

사용자가 이전 Workflow를 선택하거나 실행을 요청할 때 적용할 평가 규칙이다. `workflow_id + revision + digest`, 동일 scope 및 현재 접근권, 입력 스키마, 요구 capability/도구 revision, 증적 provenance·checksum·신선도, 금지된 효과와 상태 여부를 확인한다. 성공 결과는 새 실행 완료로 기록하지 않고 provenance를 표시한다. 불일치·만료·권한 변경은 structured reason으로 기록한다. 자동 효과가 필요한 요청은 현재 일반 모델 경로로 진행 가능한 경우에만 모델이 재계획한다. 불확실한 효과는 원장 확인까지 재시도할 수 없다.

PO는 REV.01 §5.3에서 검증된 가이드·순수 Parameter Binding·절차 검색 및 추천·현재 모델의 새 제안·기존 Validator·실패 시 모델 재계획을 승인했다. 저장된 호출 자동 실행, 승인과 scope 우회, 별도 실행기, 결정론적 Tool 실행 구간은 HOLD다. 향후 확장 가능한 표현 형식만 허용한다. 자동 dispatch를 검토할 경우 별도 RFC와 PO 승인으로 권한 및 위협 모델을 먼저 다룬다.

## 승인 후 검증

실행 trace 및 dispatch 경계의 fixture로 순수 segment의 Tool Call 0건, Tool Call별 새 모델 제안과 Validator 발행 근거, 재생 요청에서 과거 승인의 재사용 0건을 확인한다. stale revision, 바뀐 schema, 타 scope, 오염된 증적, 실패 중 취소, 불확실한 효과와 반복 요청을 포함한다. 동일 조건에서 복구로 완료된 경우와 명시적 차단된 경우를 각각 증적으로 남긴다. 회귀 시 신규 Replay 바인딩을 비활성화하고 기존 revision 선택으로 복구한다.
