# HF02 Closure and Muse Handoff

[Muse Candidate](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf02-qa1) · [Component Pins](component-pins.json) · [Release Manifest](RELEASE_MANIFEST.json) · [Gate Matrix](PROTOCOL_COMPLIANCE_MATRIX.md) · [Verification](VERIFICATION_REPORT.md)

비공개 Desktop 저장소 읽기 권한을 사용한다. 릴리스에서 플랫폼 ZIP 또는 Server tarball과 SHA256SUMS를 받아 확인한 뒤 새 디렉터리에 푼다. 소스 조립은 Component Pin Manifest의 정확한 SHA를 sibling checkout에 확보한다. Desktop의 lock과 스크립트는 Desktop 조립 SHA에서 사용하고, Server Gateway와 Desktop bundled inference engine pin을 각각 적용한다. [SHA256SUMS](https://github.com/HyangDan2/AGPilot0017/releases/download/b01-s04-core-hf02-qa1/SHA256SUMS) · [Desktop Assembly](https://github.com/HyangDan2/AGPilot0017/blob/db9a71a50f56092b64b1483650b7eb2d49f54431/scripts/assemble_b01.sh) · [Portable Packer](https://github.com/HyangDan2/AGPilot0017/blob/db9a71a50f56092b64b1483650b7eb2d49f54431/scripts/pack_b01_portable.py) · [Server Builder](../core/assemble_server_candidate.sh)

Desktop은 번들 launcher를 사용하거나 번들 Python으로 `tools/smoke_b01.py --app <package>/app --out desktop-smoke.json`을 실행한다. Windows에서 한글 경로를 출력하려면 먼저 `PYTHONUTF8=1`을 설정한다. Server 기동은 tarball 안의 `smoke_server_candidate.py`로 loopback에서 재현한다. [HF01 격리 실행 절차](../qa/QA_HANDOFF.md) · [HF02 CI](https://github.com/HyangDan2/AGPilot0017/actions/runs/49112923573)

Muse는 독립 상태 디렉터리와 loopback 포트로 제품 경로를 검증한다. F04는 정상·오류·제약 위반 Structured Content를 비교한다. F06은 동일 stdio 프로세스와 HTTP 세션에서 허용 도구를 attach, schema 변경, detach한다. 목록 갱신 후 기존 lazy schema 및 승인으로 실행할 수 없는지 확인한다. HF01의 원본 복원과 기존 Native/API 도구는 변경 영향 회귀로 검증한다.

Rollback은 HF02 격리 환경을 중지하고 보존된 HF01 후보 `b01-s04-core-hf01-qa1`을 이전 후보용 상태로 실행한다. 후보 간 데이터 경로, 포트 및 Credential을 공유하지 않는다. [HF01 Candidate](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s04-core-hf01-qa1)

F04와 F06은 PASS다. G01–G18과 최종 Candidate 인계를 완료하여 MCP Compliance Engineering은 COMPLETE이며 Muse의 HF02 독립 QA는 READY다.

전체 S04 Engineering과 전체 S04 공식 Independent QA Gate는 기존 실 Provider 검증 미완료로 BLOCKED다. PO UAT 및 Formal Acceptance는 PENDING이다. S05 Adaptive, Main Merge 및 Production Deployment는 HOLD다.
