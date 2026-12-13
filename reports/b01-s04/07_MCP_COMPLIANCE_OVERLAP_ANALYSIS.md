# S04 MCP Compliance Overlap Analysis

2026-12-13 · Supervisor Lean Policy v1.1 · Readiness ACCEPT / Master Work Order REVIEW PENDING

## 동결 증거와 소유권

| 범위 | 확인한 AS-IS | S04 취급 |
|---|---|---|
| MCPilot0001 Reference Server | `v0.1.0-alpha` (태그 commit `9ba9064`, 승인 구현 `580b088`). MCP `2025-11-25`, TypeScript SDK `1.32.2`. Close Report는 stdio 호출과 Composition smoke를 기록하며, 기존 HF01 증거는 표준 전송, 동적 목록 갱신·재연결 및 모듈 lifecycle을 다룬다. | **증거 재사용.** 동결된 Core, Client SDK, Protocol, Runtime, Composition/Module 계약은 S04 변경 대상에서 제외한다. Reference Server가 필요하면 승인된 릴리스와 Manifest의 무결성으로 fixture를 식별한다. |
| AGCore MCP client 경계 | `AGPilot0005@6853511`의 `app/workflow/{mcp,transport,capability_scope}.py`와 Omni registry를 제품 경로에서 사용하도록 연결했다. 사용에는 승인된 등록과 실행 scope가 필요하다. 기본 서버 목록은 비어 있다. transport의 요청 기본값은 `2025-06-18`이며 협상 응답 버전을 저장한다. | **검증 전용 후보.** 승인 범위에서 기존 경로의 discovery, 모델 노출, 권한 판정, 호출·결과 귀속을 확인한다. 버전 차이는 호환성 증거 확인 항목이다. 이 차이만으로 불호환 또는 protocol bump 필요를 판정하지 않는다. |
| B0.31-MCP F04 | MCPilot0001 Freeze Record에서 B0.31-MCP Reference Server 지정을 확인했다. F04 개별 범위·판정·증적은 확인 가능한 자료에서 찾지 못했다. | **범위 대조 대기.** 정본과 대조할 때까지 F04 후보 작업을 S04 구현·재검증으로 배정하지 않는다. |
| B0.31-MCP F06 | 같은 Reference Server 지정이 적용된다. F06 개별 범위·판정·증적은 확인 가능한 자료에서 찾지 못했다. | **범위 대조 대기.** 정본과 대조할 때까지 F06 후보 작업을 S04 구현·재검증으로 배정하지 않는다. |

[MCPilot0001 Freeze Record](https://github.com/HyangDan2/MCPilot0001/blob/v0.1.0-alpha/FREEZE.md) · [Close Report](https://github.com/HyangDan2/MCPilot0001/blob/v0.1.0-alpha/docs/wo-mcp-02-close/CLOSE_REPORT.md) · [Dynamic MCP Client 계약](https://github.com/HyangDan2/MCPilot0001/blob/v0.1.0-alpha/docs/wo-mcp-02/DYNAMIC_CLIENT_CONTRACT.md) · [S04 Capability Inventory](01_EXISTING_CAPABILITY_INVENTORY.md)

## WP-02와 통합 게이트 적용

1. F04/F06 각각의 정본 범위·승인 SHA·검증 환경·기존 증거를 WP-01에서 연결한다. 일치하는 계약은 기존 소유자와 증거를 기록한다. 정본이 미확보된 항목은 **판정 보류**로 유지한다.
2. S04는 HDAI의 기존 제품 경로에서 필요한 도달성과 scope·budget·approval·결과 귀속을 검증한다. 대상 서버나 transport에 대한 기존 증거와 HDAI에서의 Runtime 도달성은 별도 판정한다.
3. 중복 제거 후 남는 HDAI 통합 공백을 재현한 경우에만 담당 컴포넌트와 변경 유형을 PO가 정한다. 신규 MCP 런타임·공통 SDK 교체·기존 Reference Server 변경은 범위 밖이다. F04/F06의 PASS 또는 S04 통합 완료 판정에는 정본 대조 결과가 필요하다. [Master Work Order Draft](06_MASTER_WORK_ORDER_DRAFT.md)
