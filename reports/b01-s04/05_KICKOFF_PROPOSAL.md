# S04 Kickoff Proposal

2026-12-12 · **PO 검토용** · [Master Work Order 초안](06_MASTER_WORK_ORDER_DRAFT.md)

## 제안

첫 게이트에서 AGCore `6853511`을 중심으로 Server와 Desktop의 동결 조합을 고정한다. 하나의 제품 진입점으로 실행하며 Skills, Rules, Hooks, MCP, Memory 및 Approval의 기존 구현을 재사용한다. 동결 SHA와 승인된 후보에서 같은 시나리오와 같은 관측 지점으로 비교한다.

1. **계약 기준선**. 로컬 stub 및 fixture로 요청 → registry → validator → 실행 → delivery를 추적한다. 기존 suite 결과, 신규 평가군의 결과, 실 provider 증거를 별도 기록한다.
2. **커스터마이징과 scope**. 프로젝트 Skill/Rule/Hook, MCP discovery 및 Memory가 같은 tenant/workspace 경계를 따르는지 검사한다. 권한 축소, 변경된 설정, 실패 상태와 UI 귀속을 포함한다.
3. **모델 재계획과 호출량**. 적합한 도구를 최초 선택한 경우, 실패 후 올바른 대상을 회복한 경우, 힌트를 받았지만 수렴하지 않은 경우를 분리한다. 관련 없는 도구 실행과 같은 작업의 반복을 trace로 세고 정상 완료율과 함께 비교한다.
4. **Approval / Resume**. 사람 승인·거부·취소와 중복·만료·revision 경합을 같은 run에서 검증한다. Server/ Desktop의 API 및 UI 재접속을 관측한다.
5. **최종 PO 리뷰**. 현재·후보 Snapshot의 차이, Component별 범위, CTQ, 실패·차단·미검증 목록을 제출한다.

## 착수 판단이 필요한 사항

| 결정 | 제안 |
|---|---|
| K-01 Work Order 범위 | WP-01 기준선과 검증 설계부터 승인한다. WP-02–05는 기준선과 확인된 공백을 보고 PO가 GO를 판정한다. |
| K-02 Approval 내구성 | 같은 프로세스·같은 run의 재개와 SSE 재연결을 우선 검증한다. 프로세스 종료 후 영속 재개 요구가 있으면 상태·승인 토큰·부작용 복구의 별도 계약을 승인한다. |
| K-03 실 provider | 1차 평가는 호출 0으로 구성한다. 실 비교가 필요하면 모델/route·환경·credential·비용 상한·중단 조건을 별도 승인한다. C-5 Phase A/B 상태는 Closure Order를 따른다. |
| K-04 비교 지표 | 고정 평가군의 trace 판정 기준과 허용 변화폭을 기준선 리뷰에서 결정한다. 보안 경계 위반, 미승인 부작용, 허위 완료 허용 수는 각각 0을 제안한다. |
| K-05 실행 환경 | 로컬 격리 Server·Desktop 조합부터 검증한다. Pi/운영 브라우저 및 OS 실기기의 추가 접근은 별도로 결정한다. |

현재 S04 구현은 HOLD다. [PO Closure Order](../WO-B01-S03_PO_CLOSURE_ORDER.md)
