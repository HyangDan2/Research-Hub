# S04 Backlog Mapping

2026-12-12 · [TODO 기준선](../../TODO.md) · [PO Closure Order](../WO-B01-S03_PO_CLOSURE_ORDER.md)

| 원본 항목 | 매핑 | 인수 상태 |
|---|---|---|
| TODO S04 Skills / Rules / Hooks / MCP / Memory | CAP-02–06, GAP-02/03 → WP-02 | 구현 조사 완료. 허가된 구현 WO 및 계약 검증 대기 |
| TODO S04 LLM 재계획·과잉 실행 | CAP-07, GAP-04 → WP-03 | S02 SC-05 자연 복구 및 반복 차단 증적 재사용. 신규 비교는 S04 승인 후 |
| TODO S04 Approval / Resume | CAP-08, GAP-05 → WP-04 | R36 B-10과 A2 테스트를 출발점으로 사용. 영속 재개 범위는 PO 결정 |
| TODO S05 AGTools 기능 편입 / 기존 Tool Discovery 유지 | S05 · WP-02의 호환성 검사만 | `workspace.<op>` HF02 FIX-03 완료 기록 유지. 신규 편입·legacy endpoint 정리는 별도 판단 |
| TODO S06 Artifact 전달·편집·재입력 | S06 · WP-05의 기존 Delivery Gate 회귀만 | 편집·재입력 설계 미확정 |
| TODO Gateway 정상화 후 Intelligence Benchmark 재검증 | 별도 검증 · S04 WP-03 평가군의 참고 | provider·모델·평가군 확정 대기. C-5의 검증 상태와 독립 |
| S01 Checkpoint 1 / INT02 PO UAT 및 NET01 잔여 | 각 원본 워크오더 | 기존 PO 전환·UAT 기록 및 HOLD 유지. 실 provider declared→verified, Pi UI, HTTP LAN credential 방침, 추가 probe는 별도 판단 |
| LB-01 `LLMPlannerAdapter` / F-INT03-01 | Legacy Backlog | 제품 Entry 도달 불가, 수정안 반려 유지. [독립 감사 정정](../../evidence/b01-int01/cp1-audit/CP1_AUDIT_CORRECTION.md) |
| TODO W-AG-02 / W-AG-03, Windows 실검증 및 조립 lockfile 이월 | Desktop/격리 이월 | 별도 backlog. 영향이 관찰되면 PO에 제기한다. [INT04-HF02-R1](../WO-B01-INT04-HF02-R1_FINAL_REPORT.md) |
| S02 REG-01 / P-01 | 종결 기록 · GAP-02와 WP-05 회귀 참고 | R1에서 둘 다 CLOSED. [판정](../WO-B01-S02-INT01-R1_REPORT.md) |
| S02 UAT PDF, vision 및 S7 종료 상태·정보성 판단 | S02 PO UAT·별도 결정 | 수신 및 판단 대기. [S02 UAT](../B01-S02_PO_UAT_GUIDE.md) |
| S03 LARGE_SINGLE instruct −2/32, route parity, AGTools legacy endpoint, `_grounded_step`, GC 실삭제 | PO 이월 · 각각 별도 승인 | 신규 구현 범위 미지정. GC 실삭제 미승인. [S03 최종 기록](../WO-B01-S03_CLOSURE_REPORT.md) |
| S03 NVIDIA 기본 채택·추가 calibration/revision 관리·Gateway 운영 반영 | S03 PO 결정 | Supported Provider, Default Adoption HOLD, 0.30 Diagnostic Candidate, Nano/Local Hash 기본, `REVISION_UNKNOWN`, 명시 Re-index, Gateway 배포 HOLD 유지 |

## Deferred Verification

아래 7건의 상태는 모두 **NOT VERIFIED**다. S04 제품 작업의 완료 기준과 별도로 원본 판정을 유지한다. [PO Closure Order §3](../WO-B01-S03_PO_CLOSURE_ORDER.md#3-deferred-verification-uat--verification-backlog)

| 항목 | 담당 또는 대기 조건 |
|---|---|
| S02 PO UAT | PO UAT 및 필요한 PDF/환경 |
| S03 PO UAT | PO UAT |
| Real LLM Agent Baseline / Final Comparison (C-5 Phase A/B) | PO가 승인한 별도 비교 조건 및 credential |
| Desktop NVIDIA credential 및 DTA → NVIDIA Real Provider E2E | PO UAT·credential |
| Server Browser-level E2E | PO가 승인한 검증 환경 |
| NVIDIA Independent Calibration | 별도 PO 판단 |
| HF01 최종 SHA의 S02 전체 E2E 136 | 해당 SHA에서 미재실행 상태 보존 |

## S04 HF02 기술부채

| 항목 | 관찰된 영향 | 판정과 후속 범위 |
|---|---|---|
| F-QA2-03 · Frontend 기존 실패 49건 | 제거된 Workflow 클라이언트 경로를 참조하는 hook 실패 48건과 deferred polling 한 건이 기존 회귀 신호를 흐린다. 동결 기준선과 HF02의 실패 이름과 유형은 동일하며 S04의 새 5건은 통과했다. | 별도 Frontend 기술부채로 추적한다. 후속 정리는 영향을 받는 기존 계약과 제품 진입점을 대조한 뒤 별도 범위로 판단한다. Muse의 Finding 판정과 PO의 이월 승인은 대기 중이다. [동일 failset 증적](hf02/VERIFICATION_REPORT.md#qa-b01-s04-core-final-finding-follow-up) |
