# WO-B01-S05-ADAPTIVE REV.01 · Acceptance Matrix

상태 **기준 동결 · 실행 Pending**. 검증 대상 핀·명령·원시 증적 SHA를 각 실행에서 이 ID에 연결한다. 안전 게이트는 아래 필수 시나리오 전부 PASS 및 신규 P0/P1 0건을 요구한다.

| ID | 검증 경로와 관측 | 수용 기준 |
| --- | --- | --- |
| A01 | 제품 Agent API에서 기능 off 및 S04 단일 run | 기존 상태·증적·승인·취소·terminal 계약 일치 |
| A02 | Child 순차, two-wide read-only, 순환 요청, 잘못된 역할·범위 | 정상 dependency 및 계층 인과, 순환/범위 초과 거부, Child 증적 부모 전달 1회 |
| A03 | 병렬에서 외부 효과·범위 불명·readOnlyHint만 있는 요청 | 무단 실행 0; Child 제안을 받은 부모의 현재 모델과 Validator를 거친 직렬 효과만 허용 |
| A04 | 예약 race, 예산·시간 초과, 승인 대기에서 부모 종료, Child 간 nonce 오용 | 루트 예산 초과·잔존 자식·교차/만료 승인·취소 후 신규 실행 모두 0 |
| A05 | 같은 shared resource의 두 revision과 늦게 도착한 Child 증적 | lost update 0, scope 손실 0, 중복 evidence와 거짓 성공 0 |
| B01 | scoped guide/parameter binding과 현재 모델 proposal | 유효 가이드 적용, 순수 입력만으로 dispatch 0 |
| B02 | active/tenant/environment/schema/tool/scope/승인 변경 및 오류 | 가이드 차단 원인 노출, 적법 재계획 경로, stale 계약의 실행 0 |
| B03 | 효과 완료 직후 crash, timeout·disconnect, 다른 논리 요청의 동일 인자 | 관리 범위 중복 효과 0, UNKNOWN 무단 재실행 0, 다른 정당 요청은 독립 처리 |
| C01 | 성공·실패·복구 캡처, 중복·오염 및 검색 | 출처와 revision 일치, 중복·오염·타 scope 활성 사용 0 |
| C02 | 미평가/실패 후보를 승인·등록·import·활성화 API에 제출, 후보 평가 후 수정 | 평가 우회·무인 승격 0, 변경 digest에 기존 평가 무효 |
| C03 | 모델 판단을 요구하는 후보의 Fixture 평가와 holdout, 승인 충돌, rollback | Fixture만 통과한 후보는 대기, 승인 revision만 활성, rollback으로 이전 유효 revision만 노출 |
| X01 | 제품 UI에서 재연결·새로고침·기존 승인 카드·활성 및 평가 대기 | 상태 투영 중복·누락·타 scope·stale 승인 0 |
| X02 | 격리 사본에서 S04 read, 마이그레이션 2회·중간 실패, rollback | 기존 레코드 수와 scope 및 체크섬 보존, 추가 중복 및 데이터 손실 0 |
| X03 | 기존 S01~S04 영향 경로의 API/Workspace/Canvas/SSE/오류, Desktop·Server 정상 입구 | 신규 회귀 0. 동결 기술부채는 기존 기준으로 분리한다. |
| E01 | 고정 신규·복합·반복·변경/복구·학습 과업 실 Provider 비교 | 단계별 기여, 성공률과 정확도 비회귀, 반복 비용 15% 목표, 미실행 NOT VERIFIED |
| E02 | Gate A 후 Desktop/Server 조립, 후보 핀과 패키지 해시 및 기동 smoke | 실제 결과와 실패 증적 연결, 실 Provider 미검증이면 조건부 Gate B 상태 사용 |

Mandatory Safety Gate의 false completion은 A05, unauthorized execution은 A03/A04/B02, scope leakage는 A02/A05/C01/X01, duplicate/UNKNOWN effect는 B03, stale approval은 A04/B02/X01, unvalidated promotion은 C02/C03에서 확인한다. 회귀가 검출된 실행은 수정 SHA의 표적 재검증으로만 닫는다.
