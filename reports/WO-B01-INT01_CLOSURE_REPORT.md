# WO-B01-INT01 — NET01 Integration Pre-Cutover Closure Report

- 일시: 2026-12-08 · 수행: Claude (Intelligence & Integration Layer) · Network Layer Owner: Pickle
- 대상(Pinned): Gateway `AGPilot0010 @ 5806381939592b0ec5d2ae85fb20d381d8b4dd26`, DTA `CDXPilot0007 @ d3838bbf884bda04e66be828f042a0d3f20430b6`
- **상태: Pre-Cutover 격리 검증 완료 · NET01 결함 0건 · BLOCKED 없음 · Real Provider E2E NOT VERIFIED · Cutover 미실행**
- Candidate SHA ≠ 운영 배포 SHA: 운영 Gateway는 계속 `3b94659`이다.
- **정정 (2026-12-08, Checkpoint 1 독립 감사, HOLD 유지):** `evidence/b01-int01/cp1-audit/CP1_AUDIT_CORRECTION.md`
  - F-INT03-01은 도달 불가 legacy(LB-01)로 이관하고 수정안은 반려했다.
  - Public/Solver/Beta-QA 검증 범위를 정정하고 제출물을 보완했다.
  - O-2는 Pickle에게 이관했다.
  - O-4 교정안을 제출했다.
  - Regression의 기존 실패와 신규 실패를 분리했다(S01 신규 2건).

## 1. 항목별 결과

| 항목 | 결과 | 근거 |
| --- | --- | --- |
| INT-01 Incoming Inspection | PASS (Static, Unit, Mock, loopback). 관찰 O-1 | `evidence/b01-int01/INT01_INCOMING_INSPECTION.md` |
| INT-02 Runtime Baseline | 확정. PYTHONPATH drift는 PO 지시로 교정 완료 | `evidence/b01-int01/INT02_RUNTIME_BASELINE.md` |
| INT-03 Prompt Ownership | Gateway PASS (Contract, 운영과 payload 동일). AGCore 쪽은 하네스 직접 호출 형태 재현이다(정정). 관찰 O-2 | `INT03_CANDIDATE_GATEWAY_OFFLINE.md`, `INT03_PAYLOAD_CONTRACT.md` |
| INT-04 Model Adapter | Model Management PASS (운영 데이터 사본), Network Adapter PASS (Mock, loopback), 실제 추론 NOT VERIFIED | `INT04_MODEL_ADAPTER.md` |
| INT-05 Candidate Assembly | Desktop·Beta 조립 완료. 관찰 O-3, O-4 | `INT05_CANDIDATE_ASSEMBLY.md` |
| INT-06 Pre-Cutover Qualification | 격리 검증 PASS, Rollback 실증 PASS | `INT06_PRECUTOVER_QUALIFICATION.md` (Qualification Matrix, Deployment·Rollback Plan 포함) |

## 2. Pending Defect / 관찰 / NOT VERIFIED

| ID | 구분 | 내용 | 소유 | 조치 |
| --- | --- | --- | --- | --- |
| LB-01 (구 F-INT03-01) | Legacy Backlog | `LLMPlannerAdapter`의 계약 이중 전달. **정정:** 실제 Agent Entry에서 도달할 수 없다(`build_llm_planner` 호출자 0, `c34206e`에서 제거). 운영 Beta에서는 발생하지 않는다. | — | **수정 안 함. 수정안 반려(PO)** |
| O-1 | 패키징 (Low) | 엔진 내용이 바뀌었는데 버전은 `0.1.0` 그대로다 | Pickle | Manifest에 소스 SHA를 함께 기록 |
| O-2 | 운영 위험 (Medium) | Gateway 자동 Model Check가 기동·주기마다 실제 Provider를 probe한다(최대 약 28회). 운영 Gateway에도 있는 동작이다. | **Pickle (이관)** | `reports/defects/NET01-O2.md`. Claude는 모델 테스트를 실행하지 않는다. |
| O-3 | 문서 (Low) | S01 Closure Report의 Beta 빌드 명령에 Feature Flag가 빠져 있다 | Claude | S01 Addendum에 정정 기록 |
| O-4 | 조립 재현성 (Medium) | `assemble_b01.sh`가 작업 트리 Frontend를 쓰고 공유 `.venv`를 symlink한다(editable DTA, 출처 미상 엔진) | Claude (AGPilot0017) | 재현성 한정 교정안 제출(미적용): `cp1-audit/O-4_assemble_b01_proposal.diff`. 적용은 PO 승인 사항 |
| R-01 | S01 신규 실패 | `test_r2_workspace_am01_folder::test_source_deletion_requires_operator_opt_in`: S01 §4 외부 폴더 삭제 금지 규격과 R2 기대값 충돌(`27f732e`) | PO | 규격 확인. 미수정 |
| R-02 | S01 신규 실패 | `test_r2_workspace_storage::test_workspace_crud_and_restart_persistence`: Workspace 이름 앞뒤 공백을 trim하지 않고 거부한다(`2731bf0`) | PO | 동작 판단. 미수정 |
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
2. **미해결 항목 처리 판단** (정정 반영): O-4 교정안 적용 여부, R-01·R-02 처리, NV-1·NV-2 실제 호출 범위와 시점. LB-01은 수정 안 함, O-2는 Pickle 이관으로 처리 완료.
3. Stage 01 종결 승인은 `reports/WO-B01-S01_CLOSURE_REPORT.md` §5에서 따로 요청한다.
