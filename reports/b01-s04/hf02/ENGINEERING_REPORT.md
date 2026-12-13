# HF02 Engineering Report

AGCore `b34bca0196d765d3f08ea2e79b1891623b827b99`가 제품 변경을 포함한다. Desktop `db9a71a50f56092b64b1483650b7eb2d49f54431`은 AGCore pin 및 잠긴 Python 배포 의존성을 반영한다. [AGCore Diff](https://github.com/HyangDan2/AGPilot0005/compare/9022c7f8fbc2bd57fac6daae63d6dce1a966866b...b34bca0196d765d3f08ea2e79b1891623b827b99)

- F04 · JSON Schema Draft 2020-12 기본 및 명시된 Draft 2019-09/Draft 7을 지원한다. `jsonschema`를 사용해 중첩 및 조합 제약을 평가한다. 외부 스키마를 가져오지 않으며 해석할 수 없는 참조는 실패한다. 선택적 Output Schema는 null로 보존하고 정의된 성공 Structured Content를 검증한다. 기존 정규화된 소비자 필드와 원본 `mcp_result`를 함께 보존한다. MCP Tool Error와 schema mismatch는 성공 증적에 포함되지 않는다.
- F06 · 새 stdio stdout 프레임 수신 및 Streamable HTTP SSE 수신을 기존 Transport에 연결했다. 정본은 모든 `tools/list` 페이지를 검증한 결과다. 서버 단위 스냅샷을 교체하며 stale 목록은 제품 경로에서 비노출한다. 제한된 재연결과 명시적 갱신을 이용하며 상시 polling은 추가하지 않았다.
- 적용 경계 · 현재 서버 ACL과 기존 Tool policy를 사용하고, 변경·삭제된 스펙에 연결된 lazy schema와 승인 스냅샷을 검증한다. 툴이 모두 제거된 성공 스냅샷과 조회 실패는 별도 상태다. 이미 전달된 Tool 결과의 검증 기준은 전달 승인 당시 스펙이다. 기존 HF01 증적 복원은 현재 Tool 계약으로 동일하게 재검증한다.
- 유지 범위 · MCPilot0001, AGTools, Frontend, Gateway, DTA, HF01 릴리스 및 Freeze Tag. Desktop 변경은 pin, lock 및 QA workflow다. 실 Provider 호출은 0건이다.

[Pre-audit](PRE_AUDIT.md) · [Gate Matrix](PROTOCOL_COMPLIANCE_MATRIX.md) · [Verification](VERIFICATION_REPORT.md)
