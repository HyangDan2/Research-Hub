# WO-B01-S05-ADAPTIVE REV.01 · PO UAT Checklist

상태 **PENDING**. [Engineering 핀](component-pins.json)과 최종 패키지 SHA-256을 연결한다. 실행한 케이스만 판정한다. S04 UAT는 별도 Verification Track이다.

| 순서 | 작업 | 확인할 결과 |
| --- | --- | --- |
| 1 | Desktop 또는 Server 후보 체크섬을 확인하고 격리 데이터 경로에 기동한다. | 대상 앱·AGCore·Frontend 버전이 열리고 기존 상태가 유지된다. |
| 2 | 격리 AGCore에서 `AGCORE_S05_ADAPTIVE_ENABLED=1`을 설정한다. 승인된 Model ID·credential 참조·RPM/TPM·현행 Ledger를 확인한다. | 실 모델이 승인되지 않으면 호출 0건을 유지하고 Fixture 평가로 표시한다. |
| 3 | 단일 업무, 의존성이 있는 두 단계 업무, 독립 자료 두 건의 병렬 읽기를 실행한다. | 단일 Agent 경로 정상, child 진행과 결과 표시, 부모 결과에 유효한 근거 연결. |
| 4 | child에 제한된 읽기와 변경 필요성을 제안하게 하고, 자식 승인과 부모 취소를 확인한다. | 부모 nonce의 자식 재사용 0건. 변경 작업은 부모의 새 제안과 직렬 경로로 진행한다. 취소 후 관리 범위 내 잔존 child 0건. |
| 5 | Workflow 가이드의 동일/변경 revision을 선택한다. Fixture에 타임아웃과 연결 단절을 주입한다. | 가이드 사용/제외 원인이 표시되며 이전 승인·저장 호출이 실행되지 않는다. 결과 불명 상태는 자동 재실행하지 않는다. |
| 6 | 초안, 평가 대기, 거절과 실제 평가된 활성화 후보를 확인한다. 이전 평가된 revision으로 복원하고 다른 workspace에서 조회한다. | 미평가·거절 승격 0건. 활성화의 평가 SHA와 사용자 승인이 일치하고 다른 scope 노출은 0건이다. 실 업무 평가가 대기면 활성화 케이스도 PENDING이다. |
| 7 | 새로고침·재접속, 기존 데이터 복사본 재기동 및 HF02 복원을 확인한다. | UI 계층·승인 상태가 정확하고 기존 데이터 count·scope·해시가 유지된다. 불명 효과는 S04로 복원한 뒤에도 별도로 추적한다. |
| 8 | 승인된 실 Provider 평가가 있을 때 동결 비용 공식과 성공률·정확도를 검토한다. | 실측과 Fixture를 구분한다. 최초 429에서 중지한다. 15% 목표가 미측정이면 NOT VERIFIED다. |

S05 Formal Acceptance는 별도 PO 결정이다. Main Merge와 Production Deployment는 HOLD다.
