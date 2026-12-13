# WO-B01-S04-CORE-HF02 · Delta pre-audit

- AGCore의 작업 시작 원격 HEAD는 HF01 `9022c7f8fbc2bd57fac6daae63d6dce1a966866b`와 일치했다. Research-Hub 기준은 `a710958b4e203370c1b1169594f2f6f2626f9351`이며 HF01 후보는 보존했다. [HF01 Handoff](../qa/QA_HANDOFF.md)
- HF01은 `2025-06-18`을 제안하고 응답 버전과 Capability를 저장했다. stdio는 요청 처리 중 알림을 지나쳤고 Streamable HTTP는 지연 수신 GET 경로를 열지 않았다. `tools/list`는 첫 페이지에 한정됐다.
- `MCPToolDefinition → UnifiedToolSpec`에서 원본 Input Schema와 Tool Name/Description 필터를 사용했다. Output Schema는 generic object로 대체됐고 단일 text block 정규화는 Structured Content 및 Content Block 메타데이터를 소비자에게 전달하지 못했다.
- `MCPClientManager.discover_tools`는 도구를 추가·갱신했다. 제거 및 빈 목록을 반영하지 않았고 `OmniToolRuntime.ensure_catalogue`는 Registry에 서버 도구가 하나라도 있으면 재조회를 생략했다. 기존 allowlist, scope, host effect policy, lazy schema와 approval snapshot을 재사용한다.
- 공식 명세는 paginated listing, `notifications/tools/list_changed`, 선택적 Output Schema 및 성공 결과의 Structured Content 검증을 정의한다. [MCP 2025-11-25 Tools](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
- Reference 구현은 MCPilot0001 `v0.1.0-alpha`, 승인 SHA `580b088289cb643c2c27407f3e4f58dd3593afc6`다. TypeScript SDK 1.32.2를 독립 비교에 사용한다. [Freeze Record](https://github.com/HyangDan2/MCPilot0001/blob/v0.1.0-alpha/FREEZE.md)

Architecture Gate · HF01과 동일한 Sole AgentRunner → LangGraph → OmniToolRuntime → UnifiedToolRegistry → MCP Manager/Transport 책임 구성을 적용한다. 이번 교정은 레지스트리 발행, 결과 검증 및 실행 직전 기존 계약 확인에 해당한다. [Core Architecture](../core/03_ARCHITECTURE_AND_IMPLEMENTATION.md)
