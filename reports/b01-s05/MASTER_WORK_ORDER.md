# WO-B01-S05-ADAPTIVE · Master Execution Order REV.01

HDAI / HD2AI Adaptive Agent Harness · B0.1 S05 · 2026-12-14

근거 PO-B01-S05-ENTRY-01 · Supervisor Lean Policy v1.1 · Autonomous / Speed-first / Lean Engineering

**REV.01 승인 · Phase 0 GO · Phase 0 충족 후 Engineering GO.** S05는 업무 성공률과 정확도를 유지하면서 위임과 경험 재사용으로 실행 비용을 낮춘다. Agent 수와 호출 수는 개선 목표의 대리 지표로 사용하지 않는다.

이 개정안은 기존 초안의 단일 실행 경로와 GATE-01~07을 유지한다. 최신 재판정을 반영하고, 기존 WP-01/02를 WP-A, WP-03을 WP-B, WP-04를 WP-C로 정리했다. 기존 WP-05는 공통 호환성 검증 및 인계로 편입했다. 실행과 승격의 경계, 고정 평가 기준, 개발 승인 후 연속 수행 조건을 확정 제안한다. [기존 Master Work Order 초안 이력](https://github.com/HyangDan2/Research-Hub/blob/c82599fd10bc155a403f0c0f27a1de2ec9192dd9/reports/b01-s05/MASTER_WORK_ORDER_DRAFT.md)

## S04 기준선 인수

| Gate | 인수 상태 |
| --- | --- |
| Engineering / Independent QA | ACCEPTED / PASS |
| Formal Acceptance / P0·P1 | APPROVED / 0·0 |
| Baseline / S05 Entry | FROZEN / AUTHORIZED |
| PO UAT | PENDING · S04 소유 |

동결 후보는 `b01-s04-core-hf02-qa1`이다. GitHub Release와 tag가 Desktop `db9a71a50f56092b64b1483650b7eb2d49f54431`을 가리키는 것을 확인했다. AGCore는 `b34bca0196d765d3f08ea2e79b1891623b827b99`다. AGTools, Gateway, DTA, Frontend, Desktop inference engine의 핀은 HF02 manifest를 그대로 사용한다. HF01 `b01-s04-core-hf01-qa1`은 이전 후보 전용 상태를 포함한 롤백 기준이다. [HF02 Release](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf02-qa1) · [Component Pin Manifest](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/hf02/component-pins.json) · [HF01 복원 절차](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/hf02/CLOSURE_REPORT.md)

| 인수 증적 | 최신 판정과 한계 |
| --- | --- |
| Engineering Runtime Smoke | 239/239 PASS. Windows x64 59, Linux x64 Desktop 58, macOS arm64 58, Linux x64 Server 6, Linux arm64 Desktop 58의 합계다. |
| Linux ARM64 Runtime | DEFER → PASS — Evidence Conditional. Pi 5 / Debian 12 aarch64 / 패키징 CPython 3.12.16의 smoke 58/58 범위다. |
| Linux Sandboxed MCPilot | DEFER → PASS — Evidence Conditional. Pi 5 bwrap 0.8.0 및 Ubuntu 22.04/aarch64 VM bwrap 0.6.1에서 Node 22.23.4와 fixture의 `--node-inline-wasm-bounds` 옵션을 사용했다. HTTP loopback을 fixture에서 허용했다. 기본 Node 옵션과 macOS 샌드박스, in-place 갱신, 신규 SDK 교차 검증은 이 PASS 범위 밖이다. |
| Real LLM Provider | DEFER / NOT VERIFIED. 실 Provider 호출 0건. Task Success는 미검증이다. |
| Muse 독립 실행 | 최신 재판정은 구조화 증적과 보고서의 대조에 기반한다. 최종 후보 독립 Runtime 재실행 0건이다. |

[최신 Muse QA 및 재판정](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md#defer-re-judgment--po-accepted-disposition-2026-12-14) · [구조화 Verification Evidence](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/hf02/closure-evidence.json) · [Engineering Verification Report](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/hf02/VERIFICATION_REPORT.md)

**S04 잔여 소유권**은 기존 S04 PO 세션에 있다. PO UAT, Desktop/Server 실 Provider, macOS sandbox EPERM, 기존 Frontend 실패 49건, 기존 collection 실패 35건, Research-Hub S04 상태 정합화와 UAT 후 Hotfix를 포함한다. S05는 완료 증적을 상속한다. 신규 S04 Finding이 실제 S05 경로에 영향을 주면 S04에서 교정한 SHA와 검증된 표적 Diff를 받아 S05 비교 기준에 대한 영향과 편입 승인을 기록한다. S05 기능과 S04 Hotfix는 별도 형상으로 관리한다.

## 구현 범위와 순서

[Capability Delta Audit](CAPABILITY_DELTA_AUDIT.md) · [Architecture Contract](ARCHITECTURE_CONTRACT.md) · [RFC-B01-S05-01](RFC_WORKFLOW_REPLAY.md)

| 순서 | 책임 및 의존성 | 납품 및 완료 조건 |
| --- | --- | --- |
| 0 · 기준 고정 | Codex · REV.01로 승인 | 핀과 테스트 입력/정답·실패 주입·환경·계량 설정을 잠근다. S04 HF02 샘플 비교와 S05 플래그 비활성 경로의 신규 표적 호환성 기준을 기록한다. |
| 1 · WP-A | AGCore · 기존 Runner/Graph/Validator, Omni, evidence와 ledger | 순차 위임과 계층 증적 → scope·예약·승인·취소 → 제한 병렬 실행 순으로 구현한다. 본문 A군 통과 후 Frontend/Desktop 기존 입구에서 상태 투영과 구 클라이언트 호환을 확인한다. |
| 2 · WP-B | AGCore · 기존 Workflow Library와 WP-A 증적 계약. 단일 run 후보 추출·binding은 WP-A 병렬 실행 완료 전 진행 가능 | 출처가 있는 템플릿 추출, 타입 입력, immutable revision, segment/적격성 및 복구 계약. Workflow-guided Execution은 REV.01 승인 범위다. Deterministic Tool Replay는 별도 RFC HOLD다. |
| 3 · WP-C | AGCore · WP-A lineage·증적과 WP-B 버전/적격성. 후보 저장·Skill 초안은 WP-B와 병행 가능 | 경험 수집 → Skill/Workflow 후보 → 평가 → 승인/거절 → scoped retrieval → revision 롤백. 기존 활성 경로의 S05 후보 우회를 차단하고 격리 환경에서 평가·승격·복구를 증명한다. |
| 4 · 통합 인계 | Codex Engineering → Muse 독립 QA → S05 PO | 계약 Diff와 실제 Snapshot, 후보 핀 및 재현 증적, 잔여 Finding·비활성화·복원 절차를 제출한다. Muse가 후보 검증 범위와 판정을 소유한다. |

AGCore가 실행·저장 계약을 소유하고 Frontend는 기존 SSE/REST 투영을 소비한다. Desktop은 패키지 및 진입점 검증을 소유한다. AGTools manifest·Gateway·DTA·Desktop engine·MCP Reference Server는 동결 계약을 사용한다. 다른 컴포넌트 변경이 필요하면 구체적인 실패 증거와 영향 범위로 PO가 범위를 결정한다.

## Phase 0 사전 동결

[Evaluation Contract](EVALUATION_CONTRACT.md) · [Reference Cost Model](COST_MODEL.json) · [Acceptance Matrix](ACCEPTANCE_MATRIX.md)

REV.01은 기존 설계 문서에 우선한다. Phase 0 완료 근거는 이 세 문서와 현 브랜치의 동결 commit이다. 필요한 구현 변경 없이 비용 공식, 평가군, holdout, 수용 기준, 이전 및 복원 경계를 확정한다. 승인 무료 Provider의 Model ID·credential 참조·현재 Ledger를 사전 확인한 결과는 평가 계약에 기록한다. BLOCKED이면 실 Provider를 호출하지 않고 다른 Engineering을 계속한다.

## Gate A~D · 완료와 승인

| Gate | 통과 근거 |
| --- | --- |
| A · Engineering | 승인된 WP 구현과 필수 로컬 테스트·영향 회귀·필수 안전 검증 PASS, Architecture 위반 및 신규 P0/P1 0건 |
| B · Candidate/Muse | Gate A 뒤 Desktop/Server 후보와 핀·manifest·검증 보고를 조립한다. 실 Provider 미완료 시 차단 근거와 영향 범위를 명시하고 ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED로 인계할 수 있다. |
| C · Performance | 실 Provider 비교에서 Task Success/Accuracy 비회귀, Delegation·Workflow·Learning 기여, 반복 업무의 성공 1건당 Reference Cost 15% 절감을 검증한다. 미실행은 NOT VERIFIED다. |
| D · Formal Acceptance | PO가 실측과 잔여 위험을 검토하고 결정한다. 미검증 항목의 수용에는 명시적 PO DEFER가 필요하다. |

## GATE-01~07 및 실행 권한

| Gate | 완료 요건 |
| --- | --- |
| 01/02 · Capability / Impact | 고정 소스와 Audit A1~X3, 영향 컴포넌트와 기존 failset 처리 |
| 03 · 목표 계약 | Architecture Contract 현재/목표 구조, 호환성·실패·복원 계약, Replay에 대한 RFC 판정 상태 |
| 04 · 실제 Diff | 핀과 제품 entry에서 확인한 실제 Snapshot 및 Diff. 신규 실행 우회 경로 0 |
| 05 · 검증 | Acceptance Matrix의 A/B/C/X 기준과 실 Provider 증거 유형별 결과, 비용·품질 비교, 누락 셀, P0/P1 |
| 06 · SSoT | 승인 기록, component pins, 후보 식별자, 입력/기대값·환경·명령과 digest, 원본 증적·Finding·복원 지침을 Research-Hub 승인본에 연결 |
| 07 · PO 리뷰 | Engineering 인수, Muse 독립 판정, 실 Provider 잔여 범위를 각각 확인. Main Merge와 Production Deployment는 별도 HOLD |

REV.01로 순차 위임, 검증된 read-only 병렬 위임, Workflow-guided Execution, 경험 자동 수집·후보 생성·평가와 평가 후 사용자 승인 활성화를 허용한다. 병렬 Side-effect, Deterministic Tool Replay, 무인 승격, 자기 수정, main 병합 및 운영 배포는 HOLD다. 후보 조립과 Muse 인계에는 각각 Gate A와 B를 적용한다.

Codex는 Phase 0 이후 A 위임·증적, B Workflow·복구, C 지속 학습, D 통합·평가, E 후보 조립 순서로 작업한다. 독립된 부분은 병행할 수 있다. 미승인 구조·권한 변경은 영향 경로만 HOLD한다. 기존 S04 Verification Track은 별도로 유지한다.

최종 납품에는 Capability Delta Final Report, Architecture Contract Diff, Delegation/Workflow/Learning/Frontend/Migration·Rollback 검증, Mandatory Safety Gate, 평가 보고 및 Cost Model·원시 지표, 후보 핀과 Release Candidate, Deferred Item Register, Muse QA Handoff, PO UAT Checklist를 포함한다. PASS는 반드시 검증 대상 SHA와 실제 증적에 연결한다.

## 실행 결과

[Engineering 검증](ENGINEERING_VERIFICATION.md) · [후보 Manifest](RELEASE_MANIFEST.json) · [Muse 독립 QA 인계](MUSE_QA_HANDOFF.md) · [PO UAT Checklist](PO_UAT_CHECKLIST.md)
