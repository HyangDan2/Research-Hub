# HF02 Closure and Muse Handoff

[Muse Candidate](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf02-qa1) · [Component Pins](component-pins.json) · [Release Manifest](RELEASE_MANIFEST.json) · [Gate Matrix](PROTOCOL_COMPLIANCE_MATRIX.md) · [Verification](VERIFICATION_REPORT.md)

비공개 Desktop 저장소 읽기 권한을 사용한다. 릴리스에서 플랫폼 ZIP 또는 Server tarball과 SHA256SUMS를 받아 확인한 뒤 새 디렉터리에 푼다. 소스 조립은 Component Pin Manifest의 정확한 SHA를 sibling checkout에 확보한다. Desktop의 lock과 스크립트는 Desktop 조립 SHA에서 사용하고, Server Gateway와 Desktop bundled inference engine pin을 각각 적용한다. [SHA256SUMS](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/SHA256SUMS) · [Desktop Assembly](https://github.com/HyangDan2/AGPilot0017/blob/db9a71a50f56092b64b1483650b7eb2d49f54431/scripts/assemble_b01.sh) · [Portable Packer](https://github.com/HyangDan2/AGPilot0017/blob/db9a71a50f56092b64b1483650b7eb2d49f54431/scripts/pack_b01_portable.py) · [Server Builder](../core/assemble_server_candidate.sh)

Desktop은 번들 launcher를 사용하거나 번들 Python으로 `tools/smoke_b01.py --app <package>/app --out desktop-smoke.json`을 실행한다. Windows에서 한글 경로를 출력하려면 먼저 `PYTHONUTF8=1`을 설정한다. Server 기동은 tarball 안의 `smoke_server_candidate.py`로 loopback에서 재현한다. [HF01 격리 실행 절차](../qa/QA_HANDOFF.md) · [HF02 CI](https://github.com/HyangDan2/AGPilot0017/actions/runs/49112923573)

Muse는 독립 상태 디렉터리와 loopback 포트로 제품 경로를 검증한다. F04는 정상·오류·제약 위반 Structured Content를 비교한다. F06은 동일 stdio 프로세스와 HTTP 세션에서 허용 도구를 attach, schema 변경, detach한다. 목록 갱신 후 기존 lazy schema 및 승인으로 실행할 수 없는지 확인한다. HF01의 원본 복원과 기존 Native/API 도구는 변경 영향 회귀로 검증한다.

Rollback은 HF02 격리 환경을 중지하고 보존된 HF01 후보 `b01-s04-core-hf01-qa1`을 이전 후보용 상태로 실행한다. 후보 간 데이터 경로, 포트 및 Credential을 공유하지 않는다. [HF01 Candidate](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf01-qa1)

F04와 F06은 PASS다. G01–G18과 최종 Candidate 인계를 완료하여 MCP Compliance Engineering은 COMPLETE이며 Muse의 HF02 독립 QA는 READY다.

전체 S04 Engineering과 전체 S04 공식 Independent QA Gate는 기존 실 Provider 검증 미완료로 BLOCKED다. PO UAT 및 Formal Acceptance는 PENDING이다. S05 Adaptive, Main Merge 및 Production Deployment는 HOLD다.

## WO-B01-S04-HF02-CLOSE · Engineering disposition

**Formal Closure BLOCKED.** The frozen HF02 candidate and all five package hashes are verified. The Raspberry Pi ARM64 package passed 58/58, sandboxed MCPilot completed on two Linux ARM64 hosts with the documented Node launch option, and the updated G13 fixture passed. No new P0/P1 was found in this scope; the last Muse verdict reported P0/P1 = 0. [Final verification and evidence](VERIFICATION_REPORT.md#wo-b01-s04-hf02-close--2026-12-14)

Two mandatory gates remain. Muse must issue the independent verdict on the returned evidence. Desktop and Server real-provider verification still requires an approved model ID, candidate credential and confirmed Ledger allowance. PO UAT materials are ready for review; UAT execution and Formal Acceptance remain PENDING. [Muse review request](../qa/HANDOFF_S04_FINAL_QA_MUSE.md#targeted-re-verification-request--wo-b01-s04-hf02-close) · [PO UAT checklist](../qa/PO_UAT_CHECKLIST.md)

### S05 Engineering Handoff

- Start from frozen HF02 `b01-s04-core-hf02-qa1`, Desktop tag SHA `db9a71a50f56092b64b1483650b7eb2d49f54431`, and exact [component pins](component-pins.json). Rollback uses `b01-s04-core-hf01-qa1` and its own state/credentials.
- Inherit the single Agent entry, AgentRunner, LangGraph runtime, Registry/Spec, Omni runtime, Propose → Validate → Execute, EvidenceTracker, Delivery Gate, canonical errors and fail-closed contract. Reuse existing Tool Discovery for S05's AGTools integration. [Architecture snapshot](../core/03_ARCHITECTURE_AND_IMPLEMENTATION.md)
- Carry the isolated execution commands, evidence and known compatibility conditions into S05 readiness. Keep the 49-test Frontend baseline debt on the backlog. Any further legacy Workflow remediation or optional verification transfer requires its own scope and PO decision. [Backlog](../03_BACKLOG_MAPPING.md)
- Request S04 Formal Acceptance and S05 authorization together after the mandatory verification gates and Muse's PASS. S05 engineering, main merge and production deployment remain HOLD. Release, rollback and operating state remain under separate PO decisions.

## 2026-12-14 · PO Freeze & Parallel Advance

HF02 태그와 Component Pin Manifest를 S05의 잠정 설계 기준으로 동결한다. HF01은 롤백 후보이며 Formal Acceptance는 PENDING이다. S04 UAT 준비와 S05 Readiness / Design을 병행한다. UAT 실행, 실 Provider 검증, Muse 최종 판정은 각각 추적한다. S05 구현은 Master Work Order 승인 대기, main 병합과 Production 배포는 HOLD다. [PO UAT 절차](../qa/PO_UAT_CHECKLIST.md#2026-12-14--po-uat-시작-절차) · [S05 설계 브랜치](https://github.com/HyangDan2/Research-Hub/tree/feat/b01-s05-adaptive)

Muse 이후 판정은 **PASS (PO DEFER, P0/P1 = 0)**다. Provider·sandboxed stdio·Linux ARM64의 독립 실행 범위는 DEFER로 기록됐다. Engineering의 Pi ARM64·bwrap 실측에 대한 차이 재판정과 Formal Acceptance는 대기 상태다. [Muse 최종 보고서](../qa/MUSE_FINAL_QA_REPORT.md#final-closure--po-defer-decision-2026-12-14)
