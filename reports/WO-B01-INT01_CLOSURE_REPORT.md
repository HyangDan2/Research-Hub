# WO-B01-INT01 — NET01 Integration Pre-Cutover Closure Report

- 일시: 2026-12-08 · 수행: Claude (Intelligence & Integration Layer) · Network Layer Owner: Pickle
- 대상(Pinned): Gateway `AGPilot0010 @ 5806381939592b0ec5d2ae85fb20d381d8b4dd26`, DTA `CDXPilot0007 @ d3838bbf884bda04e66be828f042a0d3f20430b6`
- **상태: Pre-Cutover 격리 검증 완료 · NET01 결함 0건 · BLOCKED 없음 · Real Provider E2E NOT VERIFIED · Cutover 미실행**
- Candidate SHA ≠ 운영 배포 SHA: 운영 Gateway는 계속 `3b94659`이다.

## 1. 항목별 결과

| 항목 | 결과 | 근거 |
| --- | --- | --- |
| INT-01 Incoming Inspection | PASS (Static, Unit, Mock, loopback). 관찰 O-1 | `evidence/b01-int01/INT01_INCOMING_INSPECTION.md` |
| INT-02 Runtime Baseline | 확정. PYTHONPATH drift는 PO 지시로 교정 완료 | `evidence/b01-int01/INT02_RUNTIME_BASELINE.md` |
| INT-03 Prompt Ownership | Gateway PASS (Contract, 운영과 payload 동일). **AGCore F-INT03-01**. 관찰 O-2 | `INT03_CANDIDATE_GATEWAY_OFFLINE.md`, `INT03_PAYLOAD_CONTRACT.md` |
| INT-04 Model Adapter | Model Management PASS (운영 데이터 사본), Network Adapter PASS (Mock, loopback), 실제 추론 NOT VERIFIED | `INT04_MODEL_ADAPTER.md` |
| INT-05 Candidate Assembly | Desktop·Beta 조립 완료. 관찰 O-3, O-4 | `INT05_CANDIDATE_ASSEMBLY.md` |
| INT-06 Pre-Cutover Qualification | 격리 검증 PASS, Rollback 실증 PASS | `INT06_PRECUTOVER_QUALIFICATION.md` (Qualification Matrix, Deployment·Rollback Plan 포함) |

## 2. Pending Defect / 관찰 / NOT VERIFIED

| ID | 구분 | 내용 | 소유 | 조치 |
| --- | --- | --- | --- | --- |
| F-INT03-01 | AGCore 결함 (Medium) | LLM Planner가 계약을 system 메시지와 task_instructions로 **이중 전달**한다. GW01 passthrough 전환 이후 **현재 운영 Beta에서도 발생 중**이다(Planner on). | Claude (AGCore Frozen) | 최소 변경안 +4/−1과 테스트 2건 검증 완료, 미적용 → **PO 승인 필요** |
| O-1 | 패키징 (Low) | 엔진 내용이 바뀌었는데 버전은 `0.1.0` 그대로다 | Pickle | Manifest에 소스 SHA를 함께 기록 |
| O-2 | 운영 위험 (Medium) | Gateway 자동 Model Check가 기동·주기마다 실제 Provider를 probe한다(최대 약 28회). 운영 Gateway에도 있는 동작이다. | Pickle / PO | Cutover 시 호출 예상치를 보고. 비활성화 여부는 PO가 판단 |
| O-3 | 문서 (Low) | S01 Closure Report의 Beta 빌드 명령에 Feature Flag가 빠져 있다 | Claude | S01 Addendum에 정정 기록 |
| O-4 | 조립 무결성 (Medium) | `assemble_b01.sh`가 작업 트리 Frontend를 쓰고 공유 `.venv`를 symlink한다(editable DTA, 출처 미상 엔진) | Claude (AGPilot0017) | 수정 여부 PO 판단 |
| NV-1 | NOT VERIFIED | Real Provider E2E (Chat, Stream, Tool, Vision, Structured, Embedding) | — | PO 지시: 조립 후 제품 E2E에서 수행 |
| NV-2 | NOT VERIFIED | DTA 실제 LAN 모델 등록·추론 | — | 같음 |
| NV-3 | NOT VERIFIED | Gateway skip 2건(배포 스크립트 테스트) | — | Server-HQ 정본으로 Cutover 시 실행 |
| NV-4 | UAT REQUIRED | Gateway·DTA 관리 UI 실브라우저, Pi Beta 인증 UI | PO | — |

- NET01 결함 보고서(`reports/defects/NET01-*`): 해당 없음(0건).

## 3. 운영 영향 기록

- PO 승인 작업: Beta AGCore 재시작 2회, PYTHONPATH 교정(`agcore-b01.env` 추가, `93-b01.conf`에 EnvironmentFile 1줄 추가).
- 그 밖에 운영 서비스 재시작, 설정 변경, symlink 교체, 공유 Gateway 교체는 없다. Production `/HD2AI/`·8201은 건드리지 않았다.
- 실제 LLM·Provider 호출 0회. 모든 Candidate는 `IPAddressDeny=any`로 외부 통신을 막았다.
- 실행 중인 격리 Candidate(Pi): `hd2lab-gw-int03-cand`, `hd2lab-int05-agtools`, `hd2lab-int05-agcore`. 모두 transient unit이다.
  - 중지: `sudo systemctl stop hd2lab-int05-agcore hd2lab-int05-agtools hd2lab-gw-int03-cand`
  - 정리: `/var/lib/hd2lab-int03-cand`, `/var/lib/hd2lab-gw-int03`, `/var/lib/hd2lab-int05-beta` 삭제

## 4. PO 승인 요청 (Checkpoint 1)

1. **NET01 Candidate Cutover 승인** (INT-07): Gateway `5806381`, DTA `d3838bb`. 절차는 `INT06_PRECUTOVER_QUALIFICATION.md` §3·§4.
2. **미해결 항목 처리 판단**: F-INT03-01 교정 승인 여부, O-2·O-4 조치 여부, NV-1·NV-2 실제 호출 범위와 시점.
3. Stage 01 종결 승인은 `reports/WO-B01-S01_CLOSURE_REPORT.md` §5에서 따로 요청한다.
