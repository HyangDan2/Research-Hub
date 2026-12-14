# PO UAT Checklist — B0.1 S04 Core HF02

Candidate: tag `b01-s04-core-hf02-qa1` (`db9a71a50f56092b64b1483650b7eb2d49f54431`), AGCore `b34bca0…`. Independent QA overall: **PASS (PO DEFER; see MUSE_FINAL_QA_REPORT.md)**. PO UAT / Formal Acceptance: PENDING. S05 Readiness / Design: GO. Implementation / main / production: HOLD. Do not UAT against Desktop branch HEAD — use the tag build; verify package SHA-256 against RELEASE_MANIFEST.json before install.

## 2026-12-14 · PO UAT 시작 절차

HF02는 S05의 잠정 기준점으로 동결됐다. S04 Formal Acceptance는 PENDING, Desktop·Server 실 Provider 검증은 BLOCKED, Muse의 전체 QA는 PO DEFER 근거로 PASS다. Pi ARM64와 sandboxed stdio의 Engineering 실측에 대한 Muse 표적 재판정은 PENDING이다. S05 Readiness / Design은 GO, 제품 구현은 Master Work Order 승인 대기다. Main 병합과 Production 배포는 HOLD다.

### Desktop Portable

| 플랫폼 | 동결 Package | SHA-256 |
| --- | --- | --- |
| Windows x64 | [ZIP](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/HDAI-B0.1-win-x64.zip) | `8c436ba2ec625e1b435f94e9c8ce12d6bdd7ddb22408f2a034679b2e525ad125` |
| macOS ARM64 | [ZIP](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/HDAI-B0.1-macos-arm64.zip) | `e7c2c10a2fb22e4dd6f97eed77f4c36d16add992766add53c691f8f9e03733b3` |
| Linux x64 | [ZIP](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/HDAI-B0.1-linux-x64.zip) | `bd2cff6f01781b6b0c90f17ae0e82b13a8d6c6f622ef52ffd560fd8ac5e1c384` |
| Linux ARM64 | [ZIP](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/HDAI-B0.1-linux-arm64.zip) | `0ed6bafc4c544837af0a0b2ff344fd08de2791f9e2879821a9293a1f95df2b2a` |

1. 비공개 Desktop 저장소 권한으로 ZIP을 받아 Windows는 `Get-FileHash -Algorithm SHA256`, macOS는 `shasum -a 256`, Linux는 `sha256sum`으로 표와 대조한다. ZIP의 `README-PORTABLE.md`를 따라 새 디렉터리에 푼다.
2. Windows는 `HDAI.cmd --state-dir <새_UAT_경로> start`, macOS/Linux는 `./hdai --state-dir <새_UAT_경로> start`로 시작한다. 같은 `--state-dir`로 `status`, `models`, `stop`을 실행한다. 별도 상태 폴더를 사용하면 평소 설정·대화에 영향을 주지 않는다.
3. `models`에서 Model Settings를 열고 승인된 NVIDIA 또는 LAN Provider의 모델을 등록·선택해 **Chat**에 할당한다. 키 입력은 PO가 해당 설정 화면에서 한다. 승인 모델·Credential·기존 Ledger 잔여 한도가 확인될 때까지 모델 조회나 Probe, 실제 Chat은 보류한다.

### Server Beta

이 Mac의 브라우저에서 **[격리 Beta](https://127.0.0.1:19443/admin/hd2ai-beta/)**를 연다. localhost TLS 인증서는 이번 UAT 인스턴스 전용이며, 운영자는 별도 전달한 인증서와 로컬 자격 증명 파일을 사용한다. 로그인 계정은 격리 DB의 `hd2service`다. 운영 SSO 계정과 DB를 공유하지 않는다.

- 전용 ARM64 Linux VM에서 frozen Server tarball과 HF02 컴포넌트를 사용한다. macOS 호스트에는 TLS loopback 포트만 전달한다. AGCore·AGTools·MCPilot의 내부 포트, Gateway·Admin Auth 소켓과 앱 상태는 VM 안에 둔다. 인증은 기존 Admin Auth의 세션·역할·CSRF 계약을 사용한다.
- Provider를 설정하려면 제공한 `uat-control provider nvidia` 또는 `uat-control provider lan`으로 승인된 모델용 키 또는 LAN URL을 입력한다. 비밀은 격리 VM에 저장된다. `server-stop` 후 `server-start`를 사용하고 [격리 Gateway](https://127.0.0.1:19443/admin/ai-gateway/)에서 **hd2ai-beta**에 승인된 Chat 모델을 배정해 라우트를 활성화한다. fallback은 비워 두고, 자동 모델 점검은 사용하지 않는다. 준비 검증 당시 라우트는 비활성이었으며 실제 모델 호출은 0건이다.
- `uat-control mcp register`는 준비한 stdio와 Streamable HTTP fixture를 등록한다. `mcp attach`, `mcp detach`, `mcp attach hf02-schema-fixture`, `mcp detach hf02-schema-fixture`, `mcp disconnect`, `mcp register`로 시나리오 2–5 및 12를 진행한다. attach/detach는 HTTP fixture에 적용된다. 스키마 변경은 격리된 대체 module을 붙이는 시나리오다. 승인 요청이 열린 동안 모듈을 교체하여 이전 승인 재사용이 거부되는지 확인한다. Linux stdio는 bwrap과 Node 인라인 경계 검사를 사용한다. Windows Desktop에서 stdio confinement가 제공되지 않으면 Linux 후보에서 stdio 시나리오를 실행한다.
- **종료·롤백** · `uat-control server-stop`으로 격리 서비스만 종료한다. HF02의 state와 증적은 그대로 보관한다. HF01 복귀가 필요하면 [HF01 릴리스](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf01-qa1)를 검증한 뒤 HF01 전용 작업 디렉터리와 별도 상태로 실행한다. 서로 다른 후보 사이에서 DB·Credential을 이동하지 않는다.
- 재시작 또는 별도 VM 재구성에 사용할 격리 실행 코드와 bootstrap 문서는 [격리 UAT 실행 기록](uat/README.md)에 있다.

### 실제 모델 통합 UAT

기존 12개 시나리오를 그대로 기록한다. 공통 [합성 Workspace 예제](uat/uat-sample.md)와 [CRLF 원본](uat/uat-original-crlf.txt)을 내려받아 새 Workspace에 업로드한다. CRLF 원본의 SHA-256은 `1b59f1e891d116285b29f4516c52ad50ba9d8f06e4268da9276ad7add0d76eba`다. GitHub에서는 Raw 파일을 내려받는다.

- **S01** · Chat 모델 선택, 채팅 응답과 올바른 상태 표시 및 첨부가 없는 새 세션.
- **S02** · Workspace 자료 검색, 근거와 결과 파일을 검토한다. 원본에 없는 Dune 이력을 자료와 구분한다.
- **S03** · 사용 가능한 승인 Embedding 모델이 있을 때만 등록된 프로필과 재색인 경계를 확인한다. 기존 결과의 provenance와 재시작 후 상태를 확인한다. 승인된 Embedding 모델이 없으면 해당 실 호출은 BLOCKED로 기록한다.
- **S04** · 샘플 프롬프트로 계획, evidence, 사람 승인/거부, 종료와 실제 파일 전달을 확인한다. 첨부 원본은 재시작 후 다시 내려받아 바이트 단위로 대조한다. 긴 결과와 승인 유효기간은 별도 실행으로 확인한다.

허용된 실 모델 테스트는 기존 Ledger에 요청을 기록하고 최초 HTTP 429에서 중단한다. 재시도, 유료 전환, 한도 초기화는 하지 않는다. PO 기록에는 플랫폼·SHA·워크스페이스·시나리오·결과·redacted trace를 남긴다.

## Must-pass scenarios

1. Install tagged package on target platform; checksum matches manifest; app starts; version shows B0.1.
2. MCPilot0001 v0.1.0-alpha connect (stdio and Streamable HTTP): discovery lists tools; execute a tool; structured content returned intact.
3. Attach module → new tool appears without restart → execute new tool.
4. Detach module → removed tool execution blocked; existing tools still execute.
5. Schema-change module: changed tool requires fresh approval; old approval not reused.
6. Large tool result: full original preserved and restorable after context compaction and after app restart (byte-exact, Unicode/CRLF intact).
7. Managed attachment: exact bytes restored after restart; revoked/stale reference blocked.
8. Approval flow: approve/deny/expire behave; steering mid-run invalidates stale approval; cancel stops safely.
9. Sandbox: side-effecting tool requires approval; annotation-only read claim does not bypass approval.
10. Plan/Todo/Evidence: delivery gate reflects evidence, not todo completion alone.
11. Skill/workflow authoring: draft→validate→activate→restore; protected rule refusal.
12. Disconnect/reconnect: catalogue recovers; stale tools not callable during discovery failure.

## Known limitations to confirm acceptance

- Real LLM provider quality NOT VERIFIED (BLOCKED, no approved credential).
- Linux arm64 runtime NOT RUN (static only).
- Sandboxed stdio interop NOT RUN; G13 recovery evidence weak (P2).
- Independent QA execution at final candidate BLOCKED pending PO execution-access decision or local-engineer evidence.

## Sign-off

- [ ] PO UAT pass/fail per scenario recorded with build SHA + package hash.
- [ ] Formal Acceptance decision by PO (separate from QA verdict).
- [ ] S05 / main merge / production remain HOLD until PO releases each explicitly.

## Update 2026-12-13 23:16 KST

PO approved QA execution resume; independent execution still BLOCKED by execution-risk check (0 tests run). UAT must not treat QA as PASS. Checklist scenarios unchanged.

## Current engineering evidence and pending checks

- Desktop and Server real-provider quality remains BLOCKED. Use the approved model, candidate credential and existing Ledger before running. Stop at the first HTTP 429.
- Linux arm64 Desktop tagged ZIP ran on Raspberry Pi 5 with 58/58 engineering smoke checks. Record the user's own UAT platform separately.
- Real sandboxed MCPilot ran on Linux with the documented Node inline Wasm bounds option. The G13 populated recovery fixture passed. [Verification evidence and launch conditions](../hf02/VERIFICATION_REPORT.md#wo-b01-s04-hf02-close--2026-12-14)
- The local engineer returned targeted evidence. Muse's independent verdict remains BLOCKED pending review.

## Update 2026-12-14 — closure qualification (WO-B01-S04-HF02-FINAL-QA)

Overall QA remains **BLOCKED** (not PASS): G13, regression classification, architecture, release integrity PASS; Linux x64 bwrap PASS scope-limited. Mandatory open: live provider (0 calls), sandboxed MCPilot stdio NOT RUN, ARM64 runtime NOT RUN. P0/P1=0.
PO decision requested: (a) approve provider trial + supported-host sandboxed run, or (b) explicitly defer provider/sandboxed-stdio/ARM64 with recorded acceptance → then QA PASS + UAT recommendation. Formal Acceptance and S05 entry are PO decisions; S05/main/production HOLD until approval.

## Final update 2026-12-14 — QA PASS (PO DEFER)

PO explicitly DEFERRED provider / sandboxed-stdio / ARM64. **Overall Independent QA: PASS — S04 closure qualified, PO UAT recommended** (P0/P1=0). Deferred items are NOT VERIFIED and remain UAT/S05 entry risks: live provider quality, sandboxed stdio interop, ARM64 runtime. Checklist scenarios above unchanged; record deferred-item acceptance at sign-off.
QA PASS ≠ Formal Acceptance. PO decision requested: S04 Formal Acceptance + S05 entry. S05/main/production HOLD until PO releases each explicitly.

### Engineering update · PO Freeze & Parallel Advance

The current PO Directive authorizes S05 design in parallel. Formal Acceptance and real Provider execution retain their own gates. Pi ARM64 and Linux sandboxed MCPilot have Engineering runtime evidence, with Muse's targeted independent disposition pending. [Engineering evidence](../hf02/closure-evidence.json)

## DEFER re-judgment update (2026-12-14)

PO accepted the DEFER disposition ("재판정 수용해, QA 문서 업데이트해"). Linux ARM64 runtime and Linux sandboxed MCPilot stdio are now **PASS (evidence-conditional)** per independently re-checked `closure-evidence.json` (Pi 5 58/58; bwrap stdio+HTTP lifecycle with `--node-inline-wasm-bounds` condition; macOS EPERM OPEN). Live provider remains **DEFERRED / NOT VERIFIED** (0 calls) and is the sole remaining DEFER entry risk. QA PASS and Formal Acceptance unchanged.
