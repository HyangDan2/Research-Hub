# WO-B01-S04-CORE-HF01 · Muse Remote QA Handoff

**S04 Engineering BLOCKED · 공식 Independent QA Gate BLOCKED.** Muse가 독립 검증을 시작할 수 있도록 후보와 재현 절차를 제공한다. B02의 B0.31-MCP F04/F06 정본 대조와 B03의 승인된 실 Provider 검증이 남아 있다. PO UAT와 Formal Acceptance는 PENDING이다. Main Merge, Production Deployment 및 S05 Adaptive는 HOLD다.

## GitHub Candidate 재현

후보 패키지는 **비공개 Desktop 저장소**의 QA prerelease에서 받는다. Muse VM에는 GitHub 저장소 읽기 권한과 GitHub 인증이 필요하다. 기존 SD Archive 없이 소스, 스크립트 및 체크섬을 모두 GitHub에서 가져올 수 있다. [Private QA Candidate](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf01-qa1) · [Release Manifest](release-manifest.json)

| 구성요소 | 원격 브랜치 | 조립 SHA |
| --- | --- | --- |
| AGCore | `feat/b01-s04-core` | [9022c7f8fbc2bd57fac6daae63d6dce1a966866b](https://github.com/HyangDan2/AGPilot0005/commit/9022c7f8fbc2bd57fac6daae63d6dce1a966866b) |
| AGTools | `feat/b01-s04-core` | [01f212b49061726fb3f8d71782bef5dbc34a6668](https://github.com/HyangDan2/AGPilot0006/commit/01f212b49061726fb3f8d71782bef5dbc34a6668) |
| Desktop | `feat/b01-s04-core` | [5762512bc30afcfc9909b9ca9ec6794bdc30a3af](https://github.com/HyangDan2/AGPilot0017/commit/5762512bc30afcfc9909b9ca9ec6794bdc30a3af) |
| Frontend | `feat/b01-s04-core` | [038e79b73bd4a458755411a411ab72ebc9566e42](https://github.com/HyangDan2/AGPilot0011/commit/038e79b73bd4a458755411a411ab72ebc9566e42) |
| Server Gateway | `feat/b01-s03-hf01` | [31b9de901a7ddb31392923a7e2dec0eef1c8f046](https://github.com/HyangDan2/AGPilot0010/commit/31b9de901a7ddb31392923a7e2dec0eef1c8f046) |
| DTA | `feat/b01-s03-hf01` | [e1e5858ead1c41bf5b2dc00e3f872e5315ee2614](https://github.com/HyangDan2/CDXPilot0007/commit/e1e5858ead1c41bf5b2dc00e3f872e5315ee2614) |
| Desktop bundled inference engine | `fix/b01-uat-hf03.1` | [70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7](https://github.com/HyangDan2/AGPilot0010/commit/70eb0c3cfa58f9022e55cc5fd7899b159d7d94a7) |

브랜치에서 해당 SHA가 도달 가능한지 검사한 뒤 고정된 커밋을 checkout한다. Gateway 저장소는 Server 및 Desktop engine 핀을 모두 확보한다. [Component Pin Manifest](component-pins.json) · [Source Checkout Script](fetch_candidate_sources.py)

```sh
git clone --branch feat/b01-s04-core https://github.com/HyangDan2/Research-Hub.git
qa="$PWD/Research-Hub/reports/b01-s04/qa"
python3 "$qa/fetch_candidate_sources.py" ./candidate-sources
```

### Desktop

1. 대상 플랫폼 ZIP과 `SHA256SUMS`를 내려받아 SHA256을 대조한 뒤 새 디렉터리에 푼다. Unix에서는 `unzip`으로 실행 권한 및 symlink를 보존한다. [Package Assets](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf01-qa1) · [SHA256SUMS](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf01-qa1/SHA256SUMS)
2. 번들 README의 launcher를 사용한다. 격리 QA에서는 macOS/Linux의 `runtime/bin/python3.12` 또는 Windows의 `runtime/python.exe`로 아래 smoke script를 실행한다. 릴리스에 별도로 올린 QA fixture가 새 상태 디렉터리, 로컬 포트, 네 서비스의 종료 및 재시작을 검증한다. 이 fixture에는 인증된 Workspace 바인딩을 먼저 생성하는 교정이 들어 있다. [Desktop Smoke Fixture](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf01-qa1/smoke_b01.py) · [Fixture Source](https://github.com/HyangDan2/AGPilot0017/blob/a454d6a2ade1bb91ccf736c218f142a018ddd318/scripts/smoke_b01.py)

   Windows에서는 로그가 한글 경로를 출력하므로 먼저 PowerShell에서 `$env:PYTHONUTF8 = "1"`을 설정한다.

   ```sh
   <packaged-python> <downloaded-qa-dir>/smoke_b01.py \
     --app <extracted-package>/app --out desktop-smoke.json
   ```

3. 소스 조립은 macOS/arm64 빌드 호스트에서 Python 3.12 및 Node/npm으로 Desktop `scripts/assemble_b01.sh`를 실행한다. `HDAI_ASSEMBLE_OUT`을 새 디렉터리로 지정하고 `Contents/Resources/components/frontend`를 portable packer의 `--frontend-dist`에 넘긴다. `--fetch`는 비어 있는 cache를 채운다. 외부 다운로드는 잠긴 배포 의존성과 검증된 CPython tarball만 사용한다. [Desktop Assembly](https://github.com/HyangDan2/AGPilot0017/blob/5762512bc30afcfc9909b9ca9ec6794bdc30a3af/scripts/assemble_b01.sh) · [Portable Packer](https://github.com/HyangDan2/AGPilot0017/blob/5762512bc30afcfc9909b9ca9ec6794bdc30a3af/scripts/pack_b01_portable.py)

### Server

```sh
bash "$qa/../core/assemble_server_candidate.sh" ./candidate-sources ./hd2ai-server "$qa/component-pins.json"
python3 "$qa/../core/smoke_server_candidate.py" ./hd2ai-server \
  --python <isolated-agcore-agtools-python> --gateway-python <isolated-gateway-python> \
  --out server-smoke.json
```

Server 후보는 소스 및 빌드된 Frontend를 포함한다. Server tarball을 다시 만들 때는 macOS 메타데이터를 포함하지 않는 `python3 -m tarfile -c HD2AI-Server-B01-S04-Core-HF01.tar.gz hd2ai-server`를 사용한다. 배포용 Python 환경은 각 컴포넌트 `requirements.lock`으로 분리한다. 공용 AGCore/AGTools 검사 환경을 사용하는 위 smoke는 loopback 서비스 세 개, 비인가 요청 차단, 프로세스 정리를 점검한다. Frontend 서브패스는 `/admin/hd2ai-beta/`다. [Server Assembly](../core/assemble_server_candidate.sh) · [Server Smoke](../core/smoke_server_candidate.py) · [Original UAT](../core/07_PO_UAT_GUIDE.md)

### Dependency Locks / Rollback

- Desktop `runtime/python-runtime.lock`, `runtime/python-runtime.windows.lock`, portable ZIP의 `app/assembly-provenance.json` 및 Python freeze를 대조한다. Frontend는 고정 SHA의 package lock으로 `npm ci`를 실행한다. [Desktop Runtime Locks](https://github.com/HyangDan2/AGPilot0017/tree/5762512bc30afcfc9909b9ca9ec6794bdc30a3af/runtime) · [Frontend Lock](https://github.com/HyangDan2/AGPilot0011/blob/038e79b73bd4a458755411a411ab72ebc9566e42/hd2ai-beta/package-lock.json)
- Server 설치 의존성은 고정 SHA의 저장소별 lock을 사용한다. [AGCore Lock](https://github.com/HyangDan2/AGPilot0005/blob/9022c7f8fbc2bd57fac6daae63d6dce1a966866b/requirements.lock) · [AGTools Lock](https://github.com/HyangDan2/AGPilot0006/blob/01f212b49061726fb3f8d71782bef5dbc34a6668/requirements.lock) · [Gateway Lock](https://github.com/HyangDan2/AGPilot0010/blob/31b9de901a7ddb31392923a7e2dec0eef1c8f046/requirements.lock)
- Rollback은 격리 후보 프로세스를 중지하고 이전 후보를 별도 디렉터리와 기존 후보용 상태에서 재기동한다. HF01 검증 상태와 로그는 후보 경로에만 보관한다. [S04 Core Handoff](../core/06_MUSE_QA_HANDOFF.md)

## B01 · Persistent Offloading & Exact Restoration

- AGCore는 인증된 Tool Result의 기존 dispatch 표현을 UTF-8 원본 그대로 Conversation Archive의 BLOB으로 보존한다. 16 KiB부터 적용한다. Evidence receipt에는 Reference, Revision, SHA256, 크기와 원래 Tool Call ID가 들어간다. 모델은 `system.evidence_restore`를 제안하고 검증된 문자 단위 조각을 읽는다. Context Compaction과 세션 복원을 가로질러 동일한 Reference를 재사용한다.
- 복원 시 tenant, user, service, conversation, workspace, branch와 원본 tool의 현재 권한 및 계약을 검증한다. 인증된 세션의 Workspace 파일 인벤토리와 허용된 Attachment 해시를 보수적으로 결합하므로, 관련성을 입증할 수 없는 Workspace 변경도 기존 receipt의 복원을 차단할 수 있다. 기존 사용자 정의 tool profile은 운영자가 `system.evidence_restore`를 명시적으로 허용해야 한다.
- 관리형 Attachment는 인증된 `GET /api/v1/conversations/{conversation_id}/attachments/{attachment_id}/original?revision=1&sha256=<hash>`에서 정확한 바이트를 반환한다. 기존 AGTools 원본 저장 파일과 DB 해시, 크기, scope를 대조한다. 파일 유실, 불일치, detach 및 delete는 복원을 차단한다.
- Muse는 긴 Unicode 및 CRLF 결과를 저장하고 receipt를 확보한 뒤 세션과 프로세스를 재시작한다. 조각을 결합한 SHA256이 receipt의 원본 SHA256과 같은지 확인한다. 다른 tenant/user/service/conversation 또는 stale revision으로 복원을 요청한다. 실제 Desktop smoke는 관리형 PDF의 재기동 후 동일 바이트와 권한 철회를 검사한다. [Tool Evidence Fixture](https://github.com/HyangDan2/AGPilot0005/blob/9022c7f8fbc2bd57fac6daae63d6dce1a966866b/tests/test_b01_s04_hf01_evidence.py) · [AGTools Original Fixture](https://github.com/HyangDan2/AGPilot0006/blob/01f212b49061726fb3f8d71782bef5dbc34a6668/tests/test_b01_s04_hf01_original.py)

## B02 · B0.31-MCP Compliance

**PENDING / BLOCKED.** 동결 MCPilot0001은 `v0.1.0-alpha`의 Freeze Record와 기존 Dynamic Client 증적을 재사용한다. F04/F06의 별도 Work Order 정본, 승인 SHA 및 제품 판정 증적은 연결되지 않았다. 현재 AGCore의 `MCPAdapter._to_spec`은 generic object Output Schema를 사용한다. `discover_tools`는 조회된 도구를 등록하지만 제거 및 목록 변경 알림을 제품 등록부에 반영하는 경로가 확인되지 않았다. F04/F06의 기존 승인 범위를 확인한 뒤 제품 범위와 대조한다. [Readiness MCP Overlap](../07_MCP_COMPLIANCE_OVERLAP_ANALYSIS.md) · [Frozen Reference](https://github.com/HyangDan2/MCPilot0001/blob/v0.1.0-alpha/FREEZE.md) · [HDAI MCP implementation](https://github.com/HyangDan2/AGPilot0005/blob/9022c7f8fbc2bd57fac6daae63d6dce1a966866b/app/workflow/mcp.py)

## B03 · Platform & Provider

**실 Provider BLOCKED.** Desktop은 DTA + bundled engine, Server는 별도 AI Gateway 경로다. 이 후보의 시험용 credential, 승인된 무료 Model ID 및 남은 호출 상한을 확인할 수 없었다. 실 호출 0건이며 Model ID는 양쪽 모두 미검증이다. 기존 ledger는 유지된다. 별도 검증 세션에서 최초 HTTP 429와 함께 해당 시험을 종료하고 재시도하지 않는다. [Baseline verification](../core/04_VERIFICATION.md)

## B04 · Engineering Evidence

GitHub에서 모든 Remote Pin을 검증하고 새 sibling checkout으로 가져왔다. Engineering 검증 증적과 fixture는 후보 릴리스에서 받을 수 있다. [Engineering Verification](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf01-qa1/engineering-verification.json)

| 검증 | 결과 |
| --- | --- |
| Remote Pin checkout | 7개 pin 확인 · 6개 저장소 |
| AGCore HF01, Attachment, Approval/Resume 및 변경 영향 | 71 passed. 동일 baseline 실패 1건 제외 |
| AGTools 원본 복원 및 변경 영향 | 20 passed |
| Server 루프백 기동 (macOS/arm64 개발 호스트) | 6/6 PASS, provider 0 |
| Frontend 산출물 서브패스 검사 | 2/2 asset 경로 PASS |
| Desktop macOS/arm64 패키지 실제 기동 | 58/58 PASS. PDF 원본 재기동 후 검증 포함 |
| Desktop Linux x64 패키지 실제 기동 | 58/58 PASS · [Linux engineering evidence](https://github.com/HyangDan2/AGPilot0017/actions/runs/49108474135) |
| Linux x64 Server 루프백 실제 기동 | 6/6 PASS · [Linux engineering evidence](https://github.com/HyangDan2/AGPilot0017/actions/runs/49108474135) |
| Desktop Linux ARM64 | STATIC VERIFIED · RUNTIME NOT VERIFIED |
| Desktop Windows x64 패키지 실제 기동 | 59/59 PASS. PDF 원본 재기동 후 검증 포함 · [Windows engineering evidence](https://github.com/HyangDan2/AGPilot0017/actions/runs/49108474135) |

기존 `test_run_endpoint_uses_archive_and_records_reply`의 execution mode replay 상태 차이는 S04 Core SHA `0ba5451`에서 같은 방식으로 재현됐다. 기존 `test_r34_content_first.py`의 제거된 모듈 import는 baseline과 동일하다. 이전 S02/S03 Deferred Verification과 Failset 114는 기존 기록을 따른다. 공유 디스크에서 발생한 fixture timeout과 로컬 디스크 I/O 오류는 격리 재실행에서 재현되지 않았다. 최초 GitHub Actions 재현에서 발견한 Windows ZIP 추출·UTF-8 콘솔과 Linux Server tar의 macOS 메타데이터 문제는 교정 후 동일 후보의 실제 런타임 검증을 통과했다.

**B04 인계 완료.** 비공개 릴리스의 Desktop ZIP 4종 및 Server tarball의 SHA256을 GitHub 업로드 digest와 대조했다. Desktop 조립 SHA와 원격 검증용 브랜치 HEAD는 분리된다. [QA workflow commit](https://github.com/HyangDan2/AGPilot0017/commit/4c20b0d29019c85eafc478de960d431b20ccc2b3)
