# S04 Component별 개발 필요 범위

2026-12-12 · 제안 범위 · [기준선 및 증거](01_EXISTING_CAPABILITY_INVENTORY.md) · [계약 공백](02_ARCHITECTURE_CONTRACT_GAP.md)

| Component ID | 동결 소스와 현재 계약 | 승인 후 제안 범위 | 예상 변경 |
|---|---|---|---|
| AGCore | `6853511` · `app/api/agent.py`, `app/runtime/{runner,langgraph_r1,recovery}.py`, `app/workflow/{omni,registry,safety}.py` · 실행, scope, registry, 예산, 승인, 완료 권한 | GAP-01–06의 검증 주관. 기존 경로에서 커스터마이징·오류·부작용·예산·재개 계약을 고정한다. 실패 재현이 확인된 경계만 교정한다. | 1차 구현 후보. 동일 프로세스 재개를 우선 검증. 영속 재개는 PO 결정 |
| AGTools | `7eeb4bc` · `app/api/v1/tool_manifest.py`, `app/r3_capabilities.py` · canonical manifest 및 도구 실행/결과 | 기존 manifest 스키마, stale/disabled, 구조화된 결과·오류 및 side-effect metadata를 AGCore discovery의 fixture로 검증한다. 필요한 계약 보완은 소유자가 정의하고 양측 호환성을 증명한다. | 검증 우선. 기능 편입은 S05 |
| DTA | `e1e5858` · `provider_adapter/{api,contracts,routing}.py` · Desktop tool-calling 옵션과 모델 한도 계약 | 고정된 DTA에서 모의 provider 기반 tool call/result, 오류, streaming 및 limits 계약을 확인한다. 실제 모델 비교는 별도 승인에 따른다. | 검증 우선. 기존 chat·credential·routing·auth 범위 유지 |
| Desktop | `d21acb3` · `scripts/assemble_b01.sh`, `release-manifest.json` · 고정 pins 및 패키징 | 기존 조합에서 로컬 승인·거부·SSE 재접속·실패 표시와 fixture에서 MCP transport 경계를 확인한다. 승인된 제품 SHA가 생기면 새 격리 후보에 provenance를 기록한다. | 검증·승인 후 후보 조립. OS별 상태 따로 기록 |
| Frontend | `497facc` · `hd2ai-shared/agentClient.ts`, `WorkflowApprovalCard.tsx`, `workflowUiState.ts`, `hd2ai-beta/src/App.tsx` · 승인 POST 및 상태 표시 | 기존 승인·재개 handler와 agent API/SSE 연결 공백을 제품 경로에서 재현한다. 승인 payload, 같은 run 복구 및 이전 SSE cursor, 중복 클릭·거부·취소·만료·재접속 표시를 Server/ Desktop 양쪽에서 검증한다. 관찰된 UI 계약 공백만 교정한다. | UI 연결 구현 후보. 기존 conversation scope와 CSRF 보존 |
| Gateway | `31b9de9` · `gateway.py` · Server caller/model route와 provider 계약 | 격리된 모델 stub으로 tool-call envelope 및 limits/오류 전달을 확인한다. 운영 SHA는 Closure Order와 별도로 기록한다. | 검증 우선. 배포·embedding 정책 변경 HOLD |

## Repository별 변경 유형

| 작업 유형 | 후보 Repository / Component | 적용 조건 |
|---|---|---|
| 신규 개발 | 승인 요청 대상 없음 | 영속 Resume 등 신규 계약은 PO의 별도 범위 결정 전 제외한다. |
| 기존 기능 연결 | `AGPilot0011` / Frontend | 현 승인 클라이언트와 제품 UI/SSE 연결. `AGPilot0005` / AGCore의 기존 승인 API를 사용한다. |
| 결함 교정 | `AGPilot0005` / AGCore, `AGPilot0011` / Frontend | 재현으로 확인된 계약 공백에 한해 기존 소유자가 대응한다. AGTools manifest 계약 변경은 소유자 확인 및 PO 범위 결정이 필요하다. |
| 검증 전용 | `AGPilot0005` / AGCore, `AGPilot0006` / AGTools, `CDXPilot0007` / DTA, `AGPilot0017` / Desktop, `AGPilot0011` / Frontend, `AGPilot0010` / Gateway | WP별 기존 실행 경로 검증. MCPilot0001은 동결 Reference Server로만 참조한다. 후보가 승인될 경우 Desktop의 pin 조립은 WP-05에 기록한다. |

Fallback이나 오류 표시는 계약과 기존 호출자를 기준으로 검증한다. 하드 가드는 스키마, 메타데이터 및 플랫폼 경계에 둔다. 모델의 판단에 특정 도구명·업무·문장 정규식 기반의 새 호출 규칙을 추가하지 않는다. [Kickoff 제안](05_KICKOFF_PROPOSAL.md)
