# HDAI / HD2AI TODO

2026-12-09 · B0.1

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
- [ ] **S02 진행 중 (2026-12-10~)** — Attachment / Workspace 참조 통합 및 PDF 읽기 오류 교정. Branch `feat/b01-s02`.
      - [x] Contract Lock Rev.1 + Incoming Inspection 제출 (Mid-Review). 구현은 PO 승인 후 U2.1부터.
      - [ ] PO 결정 P-1~P-6 (`docs/WO-B01-S02_CONTRACT_LOCK.md` §15).
      - [x] (PO 2026-12-11 "OK, Freeze") **U2.6 동결** — in-scope PASS (SC-05 자연 복구 달성). AGCore `ff84c36`, RH `1c75224`.
            인계: `reports/B01-S02_U2.6_HANDOFF.md`. S8(vision)·UAT PDF 원 결함은 NOT VERIFIED.
      - [ ] (PO 판단) R-09 S7 no_text_layer 런 종료 상태(failed vs 제한 사항 포함 완료), R-10/R-11 정보성, UAT PDF 제공.
      - [ ] **INT01 STOP (2026-12-11)** — `reports/WO-B01-S02-INT01_REPORT.md`. E2E 136/136 PASS, 아키텍처 계약 유지.
            REG-01 신규 회귀 1건: `test_r35_lazy_skill_load_and_schema_validation_via_dispatcher` (bdd66b8 DC-02, 대상 없는 search 재시도 → tool_failed_unrecovered).
            (PO 결정) REG-01 HF(1줄 수정, scratch 검증 failset=114) vs Known Issue; P-01 Desktop pin S01→S02 방식. UAT 환경·Portable·S03 Proposal 미착수.
      - [x] **INT01-R1 완료 (2026-12-11)** — `reports/WO-B01-S02-INT01-R1_REPORT.md`. REG-01 CLOSED (AGCore `fcf831e`, tag `b01-s02-u26-freeze-v2`),
            P-01 CLOSED (Desktop `b6fd650`, tag `b01-s02-desktop-freeze`). Failset == 114. S02 = Engineering Acceptance Candidate, RE-FROZEN.
            Manifest `evidence/b01-s02/int01-r1/FINAL_COMPONENT_MANIFEST.json`. Portable `AGPilot0017/dist/portable-s02/` (macOS arm64 VERIFIED, 나머지 NOT VERIFIED).
      - [ ] **(PO) S02 UAT** — `reports/B01-S02_PO_UAT_GUIDE.md`. Desktop candidate http://127.0.0.1:18780 / DTA 18767 실행 중 (키 입력 필요).
            Server candidate(Pi 격리 unit) backend READY, 브라우저 접근은 nginx 승인 필요(BLOCKED). UAT PDF로 U-11 확인.
      - [ ] **(PO) S02 Formal Closure** — UAT 결과 후.
- [x] **WO-B01-S03 REV.01 U3.0 Baseline & Contract Lock** (2026-12-12) — S02 Engineering CLOSED/FROZEN (PO), S02 UAT 독립. `docs/WO-B01-S03_CONTRACT_LOCK.md`, `reports/B01-S03_U30_BASELINE_REPORT.md`, `evidence/b01-s03/u30/`. 제품 코드 변경 없음 (feat/b01-s03 = 동결 SHA). Nano qwen3-embedding:0.6b DTA 경유 검증(1024-d, L2, input_type 미지원→query prefix), corpus 74문항/4 bucket, snapshot v1 (LAN 101, External 0/100, 429 없음), retrieval baseline 측정. **STOPPED at PO Checkpoint.**
- [x] **WO-B01-S03 REV.01 U3.1–U3.6** (2026-12-12, PO C-1..C-6 GO) — final AGCore `474686b` / AGTools `1f1096a` / DTA `12e516a` / Desktop `c569d38`, tag `b01-s03-freeze-v1` (feat/b01-s03 pushed, main 미병합). R@10 SMALL .714 / MEDIUM .750 / LARGE .594 / MULTI .813 (= U3.0, keyword 이상), cross-fingerprint 0, stale 0; query embed p50 258ms, search warm 270ms. Full suite failset=114, AGTools 246P, DTA 110P + scope guard PASS, S02 E2E 136/136, candidate-s03 smoke 52/52. External 0/100, 429 없음. `reports/WO-B01-S03_CLOSURE_REPORT.md`, `reports/WO-B01-S03_KPI_REPORT.md`. **STOPPED at Final Gate.**
  - [x] U3.6 addendum Nano 0.6B vs NVIDIA nemotron-3.5-embed-8b (2026-12-12): NV 4096-d, input_type required, REVISION_UNKNOWN, 19 external calls / 429 없음, 공유 Gateway 무변경. Default gate에서 NV 열세(절대 sim 0.55 > NV top-1 max 0.51), ungated 순위는 NV 동등 이상. `reports/b01-s03/U3.6_NV_COMPARISON_RECORD.md`
  - [x] **WO-B01-S03-HF01 REV.01** (2026-12-12) — tag `b01-s03-hf01-freeze-v1`: GW `31b9de9`(미배포) / DTA `e1e5858` / AGCore `6853511` / AGTools `7eeb4bc` / Desktop `d21acb3`. Gateway profile input_types·identity·revision_available, retrieval policy(지문 결합, NV 0.30 diagnostic candidate), K=4 group CV(0 calls, NV sim 0.30 4/4 fold), unknown-revision restart → reindex_required(자동 재임베딩 0), Server E2E NVIDIA PASS / Desktop Nano PASS / DTA→NVIDIA NOT VERIFIED. 결함 2건 수정(AGTools Gateway 응답 형식, policy binding). External 30/100, 429 없음. failset 114 동일, smoke 52/52. `reports/WO-B01-S03-HF01_REPORT.md`. **PO ACCEPT / FREEZE (2026-12-12).**
  - [x] **PO CLOSURE ORDER (2026-12-12): S03 ENGINEERING CLOSED / FROZEN** — 최종 baseline `b01-s03-hf01-freeze-v1`. `reports/WO-B01-S03_PO_CLOSURE_ORDER.md`.
        결정: NVIDIA 8B Supported Provider, Default Adoption HOLD · NV 0.30 Diagnostic Candidate 유지 · Nano/Local Hash 기본 유지 · REVISION_UNKNOWN 유지 · 명시적 Re-index 유지 · Gateway Production 배포 HOLD · Desktop NVIDIA Real E2E PO UAT Pending. 추가 Calibration/Revision 관리 개발 지시 없음.
        상태: S03 Formal Closure = PO UAT / Deferred Verification Pending · S04 Readiness AUTHORIZED(read-only) · S04 Implementation HOLD · Main Merge / Production HOLD.
  - [ ] **(Deferred Verification — NOT VERIFIED, PASS 처리 금지)** S02 PO UAT · S03 PO UAT · Real LLM Agent Baseline/Final Comparison(C-5) · Desktop NVIDIA credential + Real Provider E2E · Server Browser-level E2E · NVIDIA Independent Calibration · HF01 최종 SHA의 S02 전체 E2E(136) 미재실행.
  - [ ] (PO) LARGE_SINGLE instruct regression −2/32 정책, Server route parity(Gateway profile에 revision/template 없음), AGTools legacy endpoint, `_grounded_step` 제거, GC 실삭제 미승인
      - [x] **(PO) U3.0 Checkpoint** (C-1..C-6 결정 완료) — C-1 query template, C-2 grace 24h report-only, C-3 fingerprint v1, C-4 B3 validator only, C-5 agent baseline(무료 chat route + PO credential, 격리 DTA :18867), C-6 evidence gate 기본값.
      - [x] U3.1 Embedding Contract Parity (DTA profile route, AGCore role encoding) → U3.2 Fingerprint → U3.3 AGTools D1 → U3.4 B3 validator → U3.5 Orphan GC dry-run → U3.6 KPI → Final Gate.
      - [ ] (Pending, 별도) S02 UAT PDF 결함 검증; Server browser UAT BLOCKED (SSH forward/격리 포트만, 운영 nginx 변경 금지).
- [x] **S04 — PO CONDITIONAL ACCEPT / ENGINEERING CLOSED / CANDIDATE FROZEN (2026-12-15)** — Skills / Rules / Hooks / MCP / Memory, Native Desktop & UAT-001~015 통합 안정화. 최종 동결 기준선: `b01-s04-native-hf01-qa3` (`AGPilot0017 @ b5862d15`, `AGPilot0011 @ c05d341a`, `AGPilot0005 @ 1c851cd1`, `AGPilot0006 @ 33561cd8`, `CDXPilot0007 @ ed8dfdc8`, `AGPilot0010 @ 70eb0c3c`). SSoT: `reports/b01-s04/native-hf01/`.
      - [x] **S04 Readiness (PO ACCEPT, 2026-12-13 · read-only audit 완료)** — [Capability Inventory](reports/b01-s04/01_EXISTING_CAPABILITY_INVENTORY.md) · [Architecture / Contract Gap](reports/b01-s04/02_ARCHITECTURE_CONTRACT_GAP.md) · [Backlog Mapping](reports/b01-s04/03_BACKLOG_MAPPING.md) · [Component별 범위](reports/b01-s04/04_COMPONENT_DEVELOPMENT_SCOPE.md) · [Kickoff Proposal](reports/b01-s04/05_KICKOFF_PROPOSAL.md) · [Master Work Order Draft](reports/b01-s04/06_MASTER_WORK_ORDER_DRAFT.md) · [MCP Compliance Overlap Analysis](reports/b01-s04/07_MCP_COMPLIANCE_OVERLAP_ANALYSIS.md).
      - [x] **WO-B01-S04-CORE / HF01 / HF02 (PO CONDITIONAL ACCEPT · Engineering Closed)** — Core Reliable Agent Harness, HF01 Evidence/Attachment 원본 복원(rollback 보존), HF02 MCP F04/F06 Compliance 교정 및 Pi ARM64/bwrap 증적 확보. [Core](reports/b01-s04/core/README.md) · [HF02](reports/b01-s04/hf02/CLOSURE_REPORT.md).
      - [x] **WO-B01-S04-NATIVE-01 & WO-B01-S04-NATIVE-HF01 REV.03 (PO CONDITIONAL ACCEPT · Engineering Closed · Candidate Frozen)** — Native Desktop (`b01-s04-native-qa1`), UAT-001~014 교정, WP-09 REV.03 Skill/Workflow UX 및 Composer Interaction Contract, 최종 통합 Candidate `b01-s04-native-hf01-qa3` (`HDAI-B0.1-win-x64.zip`, SHA256 `b11c5635...`) 조립·동결 완료. [Release Manifest](reports/b01-s04/native-hf01/RELEASE_MANIFEST.json) · [Deferred Finding Register](reports/b01-s04/native-hf01/06_DEFERRED_FINDING_REGISTER.md) · [S05 Handoff](reports/b01-s04/native-hf01/04_S05_FORWARD_PORT_HANDOFF.md).
      - [ ] **(S04 Deferred / Hold — NOT VERIFIED, PASS 승격 금지)** `DEF-S04-001` Native Zero-copy 과거 Revision 복원(`UNSUPPORTED`) · `DEF-S04-002` macOS ARM64 Native 재빌드(`NOT RUN`) · `DEF-S04-003` Windows 폐쇄망 실장비 PO UAT(`NOT RUN`, `PO UAT DEFERRED`) · `DEF-S04-004` Muse Single-pass Final QA(`PENDING`, 추가 FAIL은 후속 Backlog 이관). **MAIN MERGE HOLD / PRODUCTION DEPLOYMENT HOLD.**
- [ ] S05 Adaptive — `S05 HANDOFF AUTHORIZED` (`b01-s04-native-hf01-qa3` 기준선 인계 완료; S05 PO 및 Codex 주도 진행, Antigravity S04 트랙 종결). 기존 Tool Discovery 유지.
      - [x] Workspace Tool Namespace 정상화는 HF02 FIX-03에서 선행 완료 (`workspace.<op>`, AGCore `1042037`).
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
- [x] INT-03 Prompt Ownership: Outbound Capture + Contract로 검증(PO 지시: Provider 호출 0). Gateway Candidate와 운영 payload 동일.
- [x] INT-04 Model Adapter: 운영 데이터 사본 호환 PASS, 실제 추론 NOT VERIFIED.
- [x] INT-05 Candidate Assembly: Desktop(로컬)·Beta(Pi transient unit) 격리 조립.
- [x] INT-06 Pre-Cutover: 격리 검증 PASS, Rollback 실증 PASS.
- [x] S01-C01~C04: HF14 PASS(실브라우저), Binding·CRUD API E2E PASS, 회귀 134/134, HF17 UAT REQUIRED.
- [x] **Checkpoint 1 제출 (2026-12-08) — STOP. PO 승인 대기:** ① Stage 01 종결 ② NET01 Cutover ③ 미해결 항목 처리.
- [x] Checkpoint 1 독립 감사 정정 (2026-12-08, HOLD 유지): `evidence/b01-int01/cp1-audit/CP1_AUDIT_CORRECTION.md`
- [x] ~~F-INT03-01~~ → LB-01 Legacy Backlog: 실제 Entry에서 도달 불가. 수정 안 함(수정안 반려).
- [x] O-2 Gateway 자동 Model Check → Pickle 이관 (`reports/defects/NET01-O2.md`). Claude는 모델 테스트를 실행하지 않는다.
- [x] O-4 조립 재현성 → HF02 FIX-04 (Desktop `487905a`). Lockfile 충돌 9건은 병합하지 않음(PO 판단).
- [x] R-01·R-02 → HF02 FIX-01·02 해소. 전체 회귀 114 Baseline 동일, 신규 0.
- [x] WO-B01-S01-HF02 완료 (2026-12-09, Checkpoint 1 HOLD 유지): `reports/WO-B01-S01-HF02_CLOSURE_REPORT.md`
- [x] HF02-B1 저장 성공 오경고 교정 (AGCore `a362612`). Rule·권한·승인 호환성 확인: 차이 0건.

## WO-B01-INT02 (2026-12-09) — HF02 + NET01 통합 Candidate
- [x] Desktop 통합 Candidate (`AGPilot0017 84203d5`; Gateway·Engine `5806381`, DTA `d3838bb`). Smoke 20/20, Runtime SHA 확인, 모델 호출 0.
- [x] HD2AI Beta 통합 Candidate (Pi 격리): AGCore `a362612` + 후보 Gateway `5806381`. Runtime SHA를 파일 해시로 확인.
- [x] 기존 사용자 Rule 호환성: Beta 저장 Tool Policy(`beta-r2` 포함) 차이 0건.
- [x] AGCore `a362612`·Desktop `84203d5` 코드 동결.
- [ ] PO UAT (`reports/WO-B01-INT02_REPORT.md` §5). 실제 LLM 호출은 승인된 시나리오에서만.
- [x] Service Profile Chat Filter, Embedding Unsupported/Unassigned 표시, O-2 → PO 허용으로 Claude가 처리 (`AGPilot0010 feat/b01-net01-fix` `eb65ebc`, `evidence/b01-int02/net01-fix/`). Pi 격리 Candidate 반영.
- [x] WO-B01-INT03 (2026-12-09): 공유 Gateway `eb65ebc` Cutover, Beta AGCore `a362612` 적용, 자동 Model Check OFF 확인 (`reports/WO-B01-INT03_REPORT.md`).
- [x] WO-B01-INT04 (2026-12-09): Windows x64 Desktop Candidate 조립 (`AGPilot0017 feat/b01-s01-windows` `e0808b7`, PR #2, `reports/WO-B01-INT04_REPORT.md`). macOS 50/50, **Windows 실행 NOT VERIFIED**.
- [x] WO-B01-INT04-CLEANUP: 임시 Pre-release `b01-int04-win-x64-rc1`·Asset 삭제 (Tag 보존). 배포 방식 = 대상 PC Local Assembly (`AGPilot0017` `a7e8977` README).
- [x] WO-B01-INT04-HF01 (2026-12-09): Windows 백지 화면 Hotfix. Shell의 명시적 MIME 지정, Desktop에서 theme-toggle.js/.css 제공, 누락 Asset 404 반환 (`AGPilot0017` `1f1a47e`). Browser Smoke(Playwright) 추가: macOS 22/22, Windows 시뮬레이션 22/22, Unit 29/29. Windows 실검증 NOT VERIFIED.
- [x] WO-B01-INT04-HF01 FIX-04: Launcher 실행 디렉터리 격리. `-P`, `pushd app`, Strict Component 적용(Sibling Repo로의 Fallback 차단), 격리 위반 시 시작 거부 (`AGPilot0017` `e3143eb`). macOS: Unit 39/39, 외부 경로 3곳 e2e 21/21, Repo 루트 기준 Smoke 52/52, Browser 22/22. Windows `.cmd` 실행은 NOT VERIFIED.
- [ ] (PO) 기존 Windows Candidate에 HF01+FIX-04 반영(보고서 §11.4, 변경 파일만 복사). Repo 루트와 `C:\` 두 곳에서 실행해 `services.json`의 `components` 경로 확인, Browser Smoke 결과 JSON·PNG 전달. §10.4는 §11.4로 대체.
- [x] WO-B01-INT04-HF02: Desktop Readiness를 `/api/v1/desktop/status`(AGCore Health + DTA Chat Route, 실시간 판정)로 연결하고, Send 버튼을 가리던 DTA Pill을 이동 (`AGPilot0017` `951e3c3`). Unit 52/52, Browser 25/25, Mock e2e 17/19(남은 2건은 아래 계약 불일치). Windows NOT VERIFIED.
- [x] ~~권장안 A (DTA Sentinel)~~: PO가 Shell Readiness와 함께 **불승인** (HF02-R1).
- [x] WO-B01-INT04-HF02-R1 계약 분석 완료, 코드 변경 없음 (보고서 §13). 결함은 AGCore에 있음: `client.py:153` `model=route`, Desktop용 실행 준비 상태 API 없음.
- [x] WO-B01-INT04-HF02-R1 구현 (PO GO, 보고서 §14):
      - AGCore `6eed7e5`: C1 Chat 요청 본문에서 `model` 제거. C2 `GET /api/v1/agent/status` 신설(health·model·agent 판정 분리, DTA `/ready` 판정 사용).
      - Desktop `0e63dbd`: C3 Shell의 준비 상태 판정 제거(Pill 위치 수정은 유지). C4 AGCore 고정 SHA 갱신(macOS·Windows 공통).
      - QA: Mock E2E 21/21(HF02 19건 재현 + R1 2건), AGCore 36/36, Shell 44/44, Server Gateway 46/46. Windows NOT VERIFIED.
- [x] ~~(PO) 기존 Candidate에 R1 반영(§14.4)~~: PACK01 Portable ZIP이 대체함 (중간 Hotfix 적용 불필요).
- [ ] (PO/AGCore) Desktop에서 `/api/v1/canvas/*` 503 처리 방침 결정 (HF01 범위 밖). `/agent/runs/status` 404는 R1에서 해소: 준비 상태 확인이 `/agent/status`로 이동.
- [x] ~~Windows Local Assembly(`assemble_b01.ps1 -SetupRuntime`)~~: PACK01에서 폐기, Portable ZIP으로 대체.
- [ ] (PO 결정) W-AG-01 AGCore `O_BINARY` 3줄 교정 승인 여부 (`evidence/b01-int04/W-AG-01_agcore_proposal.diff`). 그 전까지 Desktop shim으로 완화.
- [ ] (Backlog) W-AG-02 rootfs 대소문자 경로 비교, W-AG-03 NTFS Junction 미검출.
- [ ] (PO) HDAI Desktop / HD2AI Beta UAT.
- [x] (PO 결정 2026-12-10) **S01 종결, S02 착수.** 태그 `b01-s01-final`. main 병합·Production(Public) 배포는 HOLD 유지.
- [ ] (PO, UAT 후) 격리 Candidate unit 정리: `hd2lab-gw-int03-cand`, `hd2lab-int05-agcore`, `hd2lab-int05-agtools`.
- [ ] (PO 결정) Real Provider E2E·LAN 모델 검증 범위와 시점 (NV-1, NV-2). HF17 Pi Beta 인증 UI UAT.
- [ ] (정리) 격리 Candidate 중지·삭제: Pi transient unit 3개, `/var/lib/hd2lab-int03-cand`, `/var/lib/hd2lab-gw-int03`, `/var/lib/hd2lab-int05-beta`.

## WO-B01-S01-PACK01 (2026-12-10) — Self-contained Portable ZIP (Checkpoint 1 HOLD)
- [x] HF02-R1 Final Contract Correction 확인: AGCore `403bb8b`.
      - Fail-closed 판정, `/limits`만으로 Ready 처리하던 Fallback 제거, Mock Mode는 Ready로 표시하지 않음.
      - 변경 범위 테스트 33/33, 동결 Gateway `70eb0c3` 테스트 46/46.
      - 실제 조립 SHA와 Provenance 일치 (`reports/WO-B01-S01-PACK01_REPORT.md` §1).
- [x] Network Freeze Metadata (Desktop `51e3058`): DTA `d3838bb`, Gateway `70eb0c3`. `ENGINE_SHA`를 `70eb0c3`으로 갱신(Engine 패키지 Tree 동일). 네트워크 소스 수정 없음.
- [x] Portable ZIP 4종 (Desktop `27c79d2`, `dist/portable/`): win-x64, macos-arm64, linux-x64, linux-arm64.
      - Python·Node·Git 사전 설치 불필요. 번들 CPython 3.12.16, 고정 Lock 72건 사전 설치.
      - 4종 모두 Component Tree가 고정 SHA의 git archive와 일치하고, Manifest와 Provenance도 일치.
- [x] macOS arm64 실검증: Product Smoke 52/52, Mock E2E 21/21, Browser 24/24, Launcher 정상. 시스템에 Python·Git·Node가 없는 PATH에서 실행.
- [ ] (PO) Windows x64 실행 검증 — **NOT VERIFIED** (정적 검사는 PASS). `README-PORTABLE.md` §1–3.
- [ ] (PO) Linux x64 / arm64 실행 검증 — **NOT VERIFIED** (정적 검사는 PASS).
- [ ] **(PO 결정)** macOS x64 — **BLOCKED**. `onnxruntime==1.32.0`과 `pymupdf==2.2`에 macOS x86_64 Wheel이 없음. 미지원 유지, 또는 별도 Lock 재검증 중 선택 필요.
- [x] BASELINE 정합성 교정 (PO S01 Consolidation): `ENGINE_SHA` `70eb0c3`, Python Runtime `20261208`, 폐기된 Windows 조립 경로 표기 정리. ZIP 4종 유지, macOS x64 BLOCKED 이월.

## WO-B01-UAT-HF03 (2026-12-09) — AI Gateway Final UAT 교정 (Checkpoint 1 HOLD)
- [x] GW-01 원인 확정·교정: 정책 저장 시 chown EPERM이 503으로 변환되던 문제 (`AGPilot0010 fix/b01-uat-hf03` `39a55b5`, PR #10 Draft, `evidence/b01-uat-hf03/GW01_ROOT_CAUSE.md`).
- [x] GW-02 레거시 임베딩 프로파일 메뉴 제거 → 서비스 할당 표의 모달로 통합. GW-06/07 프리셋·프로파일 편집 모달 전환.
- [x] GW-03/04 임베딩 모델 등록 기능 (`qwen3-embedding:0.6b`, `nvidia/nemotron-3.5-embed-8b`). Embedding 지원·Chat 미지원으로 선언하며 자동 할당 없음.
- [x] GW-05 Reasoning 증거 판정과 상태 표 통일 (검증됨/미지원/판정 보류/검사 실패/검증 불가/미검증). 테스트: pytest 164/2 skip, UI smoke 47/0 (`reports/WO-B01-UAT-HF03_REPORT.md`).
- [x] Gateway `39a55b5` 운영 배포 (PO 승인, 2026-12-09 21:20). release `b01-39a55b5`, runtime은 기존 것을 유지. 서비스 계정 조건에서 저장 성공을 확인했다. 롤백은 `current` → `b01-eb65ebc` 후 restart.
- [ ] (PO 승인, 배포 후) 운영에 두 임베딩 모델 등록, 임베딩 프로파일·할당 결정, Gemini 3.6 Flash Reasoning 수동 재검사, NVIDIA embed 차원·`input_type` 연결 시험.
- [x] WO-B01-UAT-HF03.1 (2026-12-09): GW-08 운영 임베딩 모델 2건 등록 (rev 152 · `ollama/qwen3-embedding:0.6b`, `custom/nv43ba082fdf81`), GW-09 통합 모델 등록 Modal, GW-10 프롬프트 정책 표시·편집, Gemini Reasoning 400 원인 교정 (`5a85c99`, PR #11 Draft, `reports/WO-B01-UAT-HF03.1_REPORT.md`).
- [ ] (PO 승인) HF03.1 `5a85c99` 운영 배포 → Gemini 3.6 Flash Reasoning 재검사.
- [ ] (PO) 임베딩 프로파일 생성·할당, NVIDIA embed 연결 시험.
- [ ] (PO) HF03 재검증 UAT → 승인 후 PR #10 병합 판단.

## 원칙
- 기존 Embedding Engine, Cache, Batch, Index는 이번 Gateway 작업에서 변경하지 않음.
- Stage 단위 PO 승인 및 동결. 승인 전 S02 착수·main 병합·Production 배포 금지.
- 완료 여부는 실제 검증 후 갱신.
