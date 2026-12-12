# S04 Master Work Order Draft

2026-12-12 · 제안 ID `WO-B01-S04` · **DRAFT / PO 승인 대기 / Implementation HOLD**

## 목표와 승인 경계

기존 Agent Harness에서 Skills / Rules / Hooks / MCP / Memory의 계약을 확인하고, 재계획·과잉 실행 및 Approval / Resume의 재현 가능한 평가를 마련한다. 승인 후 발견한 공백을 기존 실행·권한 경계 안에서 교정한다. 기준선은 [인벤토리](01_EXISTING_CAPABILITY_INVENTORY.md)의 6개 핀과 Research-Hub `6e63bd7`이다. S03은 Engineering CLOSED / Components FROZEN이다.

S03 동결·기존 후보 및 운영 상태에 대한 변경, Main 병합, 운영 배포, NVIDIA 기본 정책·추가 Calibration·revision 관리, GC 실삭제, S05 기능 편입, S06 편집·재입력 작업은 이 초안의 작업 범위 밖이다. 실 provider 호출에는 독립 승인 조건을 적용한다. [PO Closure Order](../WO-B01-S03_PO_CLOSURE_ORDER.md) · [Backlog Mapping](03_BACKLOG_MAPPING.md)

## 작업 패키지

| WP | 주관 / 협조 | 일과 산출물 | 종료 조건 |
|---|---|---|---|
| WP-01 기준선·계약 Lock | AGCore / 전체 | 코드·문서 SHA, Desktop pins, 의존성·환경·fixture, 현재 UML, Server/ Desktop API·SSE 관측점과 평가군 고정 | 동일 조건 재현 가능. 기준선 failset과 기존 NOT VERIFIED를 명시. PO Checkpoint A |
| WP-02 커스터마이징 | AGCore / AGTools, Desktop, Frontend | Skills lazy load 및 schema, Rules 우선순위·강제, Hooks scope·실패 정책, MCP manifest visibility·정상/불가, Memory 수정·삭제·회상 및 범위 테스트 | tenant/workspace/branch 간 누출 0, scoped fixture trace와 상태표. 영향 확인 후 필요한 영역만 코드 검토 |
| WP-03 재계획·과잉 실행 | AGCore / AGTools, DTA, Gateway | 기대 오류·보정 힌트·같은 대상 근거 복구, 실패 재시도·무관 호출·중복 부작용·예산 소진의 비교 trace | 정해진 한도에서 종료, 복구 근거 확인, 실패 상태 정직 표기. PO가 정한 완료율과 효율 기준 검토 |
| WP-04 Approval / Resume | AGCore / Frontend, Desktop | agent HTTP/SSE 기준 승인, 거부, cancel, 만료, replay·경합, scope 및 revision 변화, 재접속 매트릭스 | 미승인 부작용 0, 같은 run에서 승인된 실행은 최대 한 번 관찰, 거부·취소 이후 부작용 0. 프로세스 재시작은 K-02 결정에 따름 |
| WP-05 통합 및 인수 | 전체 / Research-Hub | 동결 기준선과 승인 후보 회귀 비교, provenance, 실제 Architecture Diff, CTQ 및 미해결 목록, 돌아갈 수 있는 기존 후보 확인 | 새 회귀 0 목표. 차이와 기존 failset을 명시하고 근거 누락은 미검증 처리. PO Final Gate |

## 시나리오와 지표

- **실행·전달**. 제품 HTTP 진입점에서 기대하는 final status, 근거 및 실제 전달물을 검증한다. 허위 완료와 cross-scope 실행 0건을 제안한다.
- **복구·효율**. 전체 사례, 오류가 실제 발생한 사례, 자연 복구 사례 수를 각각 기록한다. 동일 대상에서 content read 또는 동등한 근거가 돌아온 사례만 복구로 집계한다. 성공률, 호출 수, 불필요 호출 수, 반복 차단 수, 토큰, 지연 p50/p95를 사례군별로 비교한다. 측정 전 숫자는 Pending으로 둔다.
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

Checkpoint A는 기준선·K-01~K-05 승인, Final Gate는 결과 수용 여부 판정이다. 이 문서는 구현 착수 권한을 부여하지 않는다. [Kickoff 제안](05_KICKOFF_PROPOSAL.md)
