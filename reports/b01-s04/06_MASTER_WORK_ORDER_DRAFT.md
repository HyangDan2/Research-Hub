# S04 Master Work Order Draft

2026-12-13 · 제안 ID `WO-B01-S04` · **Readiness ACCEPT / DRAFT REVIEW PENDING / Implementation HOLD**

## 목표와 승인 경계

기존 Agent Harness에서 Skills / Rules / Hooks / MCP / Memory의 계약을 확인하고, 재계획·과잉 실행 및 Approval / Resume의 재현 가능한 평가를 마련한다. 승인 후 발견한 공백을 기존 실행·권한 경계 안에서 교정한다. 기준선은 [인벤토리](01_EXISTING_CAPABILITY_INVENTORY.md)의 6개 핀과 Research-Hub `6e63bd7`이다. S03은 Engineering CLOSED / Components FROZEN이다.

S03 동결·기존 후보 및 운영 상태에 대한 변경, Main 병합, 운영 배포, NVIDIA 기본 정책·추가 Calibration·revision 관리, GC 실삭제, S05 기능 편입, S06 편집·재입력 작업은 이 초안의 작업 범위 밖이다. 현재 지시는 실 provider 호출 금지다. 초안의 평가는 로컬 stub 및 fixture 기준이며 S02/S03 Deferred Verification은 별도 상태를 유지한다. [PO Closure Order](../WO-B01-S03_PO_CLOSURE_ORDER.md) · [Backlog Mapping](03_BACKLOG_MAPPING.md)

## 작업 패키지

| WP | 주관 / 협조 | 일과 산출물 | 종료 조건 |
|---|---|---|---|
| WP-01 기준선·계약 Lock | AGCore / 전체 | 코드·문서 SHA, Desktop pins, 의존성·환경·fixture, 현재 UML, Server/ Desktop API·SSE 관측점과 평가군 고정 | 동일 조건 재현 가능. 기준선 failset과 기존 NOT VERIFIED를 명시. PO Checkpoint A |
| WP-02 커스터마이징 | AGCore / AGTools, Desktop, Frontend | Skills lazy load 및 schema, Rules 우선순위·강제, Hooks scope·실패 정책, MCP manifest visibility·정상/불가, Memory 수정·삭제·회상 및 범위 테스트 | tenant/workspace/branch 간 누출 0, scoped fixture trace와 상태표. 영향 확인 후 필요한 영역만 코드 검토 |
| WP-03 재계획·과잉 실행 | AGCore / AGTools, DTA, Gateway | 기대 오류·보정 힌트·같은 대상 근거 복구, 실패 재시도·무관 호출·중복 부작용·예산 소진의 비교 trace | 정해진 한도에서 종료, 복구 근거 확인, 실패 상태 정직 표기. PO가 정한 완료율과 효율 기준 검토 |
| WP-04 Approval / Resume | AGCore / Frontend, Desktop | agent HTTP/SSE 기준 승인, 거부, cancel, 만료, replay·경합, scope 및 revision 변화, 재접속 매트릭스 | 미승인 부작용 0, 같은 run에서 승인된 실행은 최대 한 번 관찰, 거부·취소 이후 부작용 0. 프로세스 재시작은 K-02 결정에 따름 |
| WP-05 통합 및 인수 | 전체 / Research-Hub | 동결 기준선과 승인 후보 회귀 비교, provenance, 실제 Architecture Diff, CTQ 및 미해결 목록, 돌아갈 수 있는 기존 후보 확인 | 새 회귀 0 목표. 차이와 기존 failset을 명시하고 근거 누락은 미검증 처리. PO Final Gate |

## Unit별 Acceptance Criteria

| Unit | 승인 후 확인 기준 |
|---|---|
| U04.0 · WP-01 | 코드·문서 SHA, 구성 및 fixture, 관측점과 평가군을 잠근다. F04/F06은 기존 소유·증적을 대조하고 미확보 항목은 중복 판정 보류로 기록한다. |
| U04.1 · Skills | 명시 선택과 모델 lazy load 모두 기존 scoped catalog 및 schema 검증을 통과한다. 승인된 관련 본문만 예산 내에 전달되며 무관한 턴과 타 workspace의 본문 주입은 0건이다. |
| U04.2 · Rules / Hooks | 허용·거부·우선순위·실패 fixture가 선언된 계약과 일치한다. 등록 범위 밖 Hook 실행, 권한 확대, 필수 정책 우회는 0건이다. |
| U04.3 · MCP | 기존 registry/dispatcher에서 scope 내 목록·호출·결과를 관찰한다. 미허용 또는 stale 항목 실행은 0건이다. 중복 판정이 보류된 F04/F06 후보는 검증 집계에서 제외하고 Integration Gate에 남긴다. [중복 분석](07_MCP_COMPLIANCE_OVERLAP_ANALYSIS.md) |
| U04.4 · Memory | 관련 Memory가 선택적으로 전달되고 token 예산과 tenant/workspace/branch 경계를 지킨다. 삭제·철회·무관 Memory가 prompt에 포함되는 사례는 0건이다. |
| U04.5 · WP-03 | 같은 평가군에서 Task Success와 Token / Dispatch / Tool Efficiency를 각각 보고한다. 오류 발생·복구·무진전을 구분하고 허위 완료 0건을 요구한다. 허용 변화폭은 Checkpoint A에서 잠근다. |
| U04.6 · WP-04 | `run.awaiting_approval`은 비종료 상태다. 인증된 사람의 승인 POST는 같은 `run_id`와 보류된 호출을 재개하고 동일 SSE stream에서 완료를 확인한다. scope·args hash·계약/대상 revision 및 nonce를 검증한다. 이전 완료 부작용의 재실행, 미승인·거부·취소 후 부작용은 0건이며 승인된 부작용은 최대 1회다. 중복·만료·변경·재접속을 포함한다. 프로세스 재시작 내구성은 K-02 결정에 따른다. |
| U04.7 · WP-05 | 동일 평가군의 후보 증거, provenance, Architecture Diff, 회귀 delta와 복원 경로를 제출한다. 미실행·차단 항목을 별도 집계하고 아래 Integration Gate에 회부한다. |

## 시나리오와 지표

- **실행·전달**. 제품 HTTP 진입점에서 기대하는 final status, 근거 및 실제 전달물을 검증한다. 허위 완료와 cross-scope 실행 0건을 제안한다.
- **Agent Task Success**. 고정 평가군 전체 대비 기대 상태·근거·요청된 실물 산출물을 충족한 건수를 성공률로 기록한다. 오류 발생군과 자연 복구 건수를 별도로 집계한다. 동일 대상의 content read 또는 동등한 근거가 돌아와야 복구로 센다.
- **Token / Dispatch / Tool Efficiency**. 동일 입력·예산·stub 조건의 기준선과 후보에서 입력·출력 tokens, 모델 dispatch 수(재시도 포함), 도구 제안 수와 실제 dispatch 수, 불필요·중복 호출 수, 반복 차단 수를 run별로 기록한다. 전체 사례와 성공 사례당 비용을 함께 비교한다. stub 값은 실 provider 실측과 별도로 표기하고 측정 전 수치는 Pending으로 둔다.
- **승인**. trace는 승인 전 부작용 수, 승인 후 영향 횟수, 거부·취소 후 영향 횟수와 SSE 재생 일치를 남긴다. 모의 도구와 격리된 fixture로 관찰한다.
- **회귀**. R36/S01/S02/S03 증거의 당시 SHA와 이 WO의 실행 결과를 구분한다. 플랫폼별 미실행, 차단 및 실패를 개별 기록한다. [증거 인벤토리](01_EXISTING_CAPABILITY_INVENTORY.md)

## Architecture Review Gate

| Gate | 제출 또는 판정 |
|---|---|
| GATE-01 | WP-01 기준선 핀·환경·UML·실행/상태/예산/완료 소유자 |
| GATE-02 | 변경 후보와 호환·안전 영향, 목표 CTQ. [컴포넌트 영향도](04_COMPONENT_DEVELOPMENT_SCOPE.md) |
| GATE-03 | PO GO 이후 승인 범위에서 구현. 기존 단일 진입·registry·delivery 경로 사용 |
| GATE-04 | 실제 diff와 변경 위치, 변경이 없는 구조에는 `UNCHANGED` |
| GATE-05 | 같은 평가군·조건의 검증, 실측·대리지표·미실행 구분 |
| GATE-06 | Research-Hub에 승인된 비식별 집계, Snapshot/Diff, 증거 링크 |
| GATE-07 | PO가 구조와 코드·결과를 함께 리뷰하고 수용/보류 판정 |

## S04 최종 Integration Gate

Checkpoint A에서 기준선·K-01~K-05와 Unit별 판정 기준을 잠근다. 최종 Gate에서는 아래 증거를 함께 PO에 제출한다.

- 동결 기준선과 승인 후보의 SHA·조립 provenance, Server/Desktop 경로별 Unit 결과, 동일 run 승인·재개 trace.
- 동일 평가군의 Task Success와 효율 delta, 전체 회귀 차이, 실패·차단·미실행 목록, 복원 경로와 Architecture Diff.
- MCPilot0001 증거의 재사용 범위, F04/F06 정본 대조 결과, 중복 항목의 원 소유자 및 남은 HDAI 검증 범위. 정본 대조가 남아 있으면 관련 통합 판정은 HOLD다.

모든 필수 Unit과 승인 기준 충족 여부를 PO가 판정한다. S02/S03 Deferred Verification은 별도 상태를 유지한다. 현재 Master Work Order는 REVIEW PENDING이고 제품 구현은 HOLD다. [Kickoff 제안](05_KICKOFF_PROPOSAL.md)
