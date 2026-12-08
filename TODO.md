# HDAI / HD2AI TODO

2026-12-08 · B0.1

## 지금 할 일
- [x] AI Gateway 정상화: Passthrough, 모델 등록 체크박스, Chat / Embedding / Reranking 프로파일.
      → `WO-B01-NET01` 완료(`AGPilot0010 feat/b01-net01 @58063819`). Declared/Verified 분리, 7기능 체크박스,
        `Service | Chat | Embedding | Reranking` 할당 표. Reranking은 Gateway 미지원으로 표시(할당 불가).
        실 Provider E2E는 미실행(NOT VERIFIED).
- [x] DTA LAN 모델 연결 오류 교정.
      → `WO-B01-NET01` 완료(`CDXPilot0007 feat/b01-net01 @d3838bbf`). Root cause: loopback/external 2경계 +
        `invalid_model` 단일화. Private 경계 + 명시적 승인(`private_network_authorized`)으로 교정.
        실 LAN 장비 E2E는 미실행(NOT VERIFIED).
- [ ] Gateway/DTA 검증 및 재동결, S01 잔여 UAT 종결.
      → 코드 검증·Self-Audit 완료(테스트 124/105). **재동결과 UAT는 PO 판단 대기**
        (`handoffs/HANDOFF_B01_NET01_TO_CLAUDE.md` §5·§8). 배포·main 병합은 여전히 HOLD.

## 다음 단계
- [ ] S02 — Attachment / Workspace 참조 통합 및 PDF 읽기 오류 교정.
- [ ] S03 — RAG / Embedding / Index 호환성 검증. 기존 엔진은 필요한 경우에만 개선.
- [ ] S04 — Skills / Rules / Hooks / MCP / Memory, LLM 재계획 및 과잉 실행 개선, Approval / Resume 검증.
- [ ] S05 — Tool Namespace 정상화 (`builtin.workspace_list_files` → `workspace.list_files`; API 전달명 `workspace_list_files`), AGTools 기능 편입. 기존 Tool Discovery 유지.
- [ ] S06 — Artifact 전달 및 편집·재입력 방식 검토 (설계 미확정).
- [ ] Gateway 정상화 후 Intelligence Benchmark 재검증.

## WO-B01-NET01 이월 항목 (다음 작업에서 필요)
- [x] 배포 Gateway 실제 SHA 확인 → `3b94659` (파일 해시 48/48 일치, 정책 rev 141). `evidence/b01-int01/INT02_RUNTIME_BASELINE.md`
- [ ] 실 Provider E2E로 declared → verified 승격 1회(Gateway: 모델 1개, DTA: LAN 모델 1대).
- [ ] Pi Beta UAT: 관리자 로그인 후 `/admin/ai-gateway/` 모델 등록 체크박스·서비스 할당 표 클릭 검증.
- [ ] (정책 결정) 평문 HTTP LAN 서버에 자격 증명이 필요한 경우의 허용 여부 — 현재는 HTTPS 등록만 허용.
- [ ] (선택) Structured Output / Embedding / Reranking 검증 프로브 추가 여부 결정 — 현재 `not_probeable`로 정직 표기.

## WO-B01-INT01 진행 (2026-12-08)
- [x] INT-01 Incoming Inspection: Gateway 124/2skip, DTA 105, UI 17/17·8/8 재현. 기존 테스트 삭제 0. 결함 0.
- [x] INT-02 Runtime Baseline 실측(운영 Gateway `3b94659`, Beta caller token 격리 확인).
- [x] AGCore Beta PYTHONPATH drift 해소 (2026-12-08, PO 승인): B01 전용 `agcore-b01.env`를 `93-b01.conf`의 EnvironmentFile로 추가 → 프로세스 PYTHONPATH가 `b01-s01-fixed`가 됨. 누적 PYTHONPATH drop-in 정리는 미조치(Low).
- [ ] (Pickle) `hd2-inference-engine` 내용 변경 시 버전 0.1.0 유지 — Manifest에 소스 SHA 병기로 대응.
- [ ] (정리) Beta route `no_think_suffix` 잔존값 — passthrough에서 미적용, 설정 정리 여부 판단.
- [ ] INT-03~06, S01-C01 → Checkpoint 1.

## 원칙
- 기존 Embedding Engine, Cache, Batch, Index는 이번 Gateway 작업에서 변경하지 않음.
- Stage 단위 PO 승인 및 동결. 승인 전 S02 착수·main 병합·Production 배포 금지.
- 완료 여부는 실제 검증 후 갱신.
