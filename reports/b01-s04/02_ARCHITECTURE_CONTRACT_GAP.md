# S04 Architecture / Contract Gap

2026-12-12 · GATE-01 현재 Snapshot 및 GATE-02 영향도 초안 · [구현 인벤토리](01_EXISTING_CAPABILITY_INVENTORY.md)

## 현재 Snapshot

```mermaid
flowchart TD
  UI["Frontend / Desktop shell"] --> API["AGCore POST /api/v1/agent/runs"]
  UI --> APPROVE["AGCore POST /api/v1/agent/runs/{run_id}/approve"]
  API --> OMNI["OmniRuntimeBridge · 실행 범위와 서비스 구성"]
  OMNI --> RUN["AgentRunner · Sole R1 LangGraph"]
  RUN --> MODEL["Gateway (Server) / DTA (Desktop)"]
  RUN --> DISPATCH["ActionValidator · Dispatcher · OmniToolRuntime"]
  LIB["Skills / Rules / Hooks / Memory"] --> OMNI
  LIB --> RUN
  DISPATCH --> TOOLS["UnifiedToolRegistry · Native / AGTools / MCP"]
  DISPATCH --> GATE["Sole Delivery Gate"]
  APPROVE --> RUN
  GATE --> UI
```

실행·승인·예산·완료의 권한은 AGCore 경로에 있고 모델은 도구 호출을 제안한다. Gateway/DTA는 모델 전송과 provider 계약을 담당한다. UI는 AGCore의 공개 상태·SSE를 표시한다. Desktop은 고정된 컴포넌트와 런타임을 조립한다. [R36 실행 구조](../WO-R36-PRE-FINAL_CLOSURE_REPORT.md) · [Stage 01 Architecture Audit](../../evidence/b01-s01/hf02/ARCHITECTURE_AUDIT.md)

## 계약 공백과 검증 질문

| ID | 관찰 | 승인 후 검증 또는 결정 |
|---|---|---|
| GAP-01 | product Entry는 공유 Omni 경로를 쓴다. R36 정적 감사와 이전 SHA의 증거가 있다. | 현 동결 핀에서 Server·Desktop 동일 시나리오의 권한 판정, 도구 입력/결과, SSE terminal 및 Delivery Gate 결과를 대조한다. 실행 진입점을 고정하고 내부 helper 테스트는 보조 증거로 둔다. |
| GAP-02 | `OmniRuntimeBridge.shared_services`는 작업공간 커스터마이징을 준비하고 일부 예외 시 fallback한다. Skills는 `_match_skills`의 검색어·토큰 기반 요약 노출과 lazy load가 공존한다. 관련 Skill이 요약에 없을 때 모델에게 제공되는 탐색 계약을 확인해야 한다. | 필수 정책 로드 실패의 상태와 선택 컨텍스트 누락의 관측 가능성을 따로 검증한다. 모델이 보는 스키마·설명·가용 범위, scope·precedence·hook 실패 정책을 매트릭스로 고정한다. fallback이 권한을 완화하는지는 정적 관찰만으로 판정하지 않았다. |
| GAP-03 | MCP registry와 transport는 구현되어 있으나 Git 기본 catalog가 비어 있다. Memory도 작업공간·대화 저장소 계약이 서로 다르다. | 승인된 fixture로 MCP discovery 갱신·권한 변경·연결 불가 상태를 확인한다. Memory는 tenant/workspace/branch 격리, 수정·삭제 후 회상, 재시작 후 상태, 컨텍스트 예산을 확인한다. 배포 설정이나 실제 provider는 별도 검증 대상이다. MCPilot0001과 B0.31-MCP 범위는 [중복 분석](07_MCP_COMPLIANCE_OVERLAP_ANALYSIS.md)을 따른다. |
| GAP-04 | S02에서 자연 복구와 반복 차단을 각각 관찰했다. 해당 증거로 실패 없는 과잉 호출, 잘못된 대상 전환, 다중 호출·무진전의 신규 평가군을 판정할 수 없다. | 오류 코드와 side-effect class를 고정한 fixture로 자연 복구, 수렴 실패, 호출 상한, 쓸 필요 없는 호출을 같은 평가군에서 분리 측정한다. 성공은 실제 관련 읽기 또는 결과 검증에 근거한다. |
| GAP-05 | 현재 agent 승인 재개는 `AgentRunner.sessions`의 세션을 조회한다. 같은 프로세스에서 같은 run 재개, args·권한·revision 및 nonce 검사 코드가 있다. Frontend의 `approveAgentRun`은 정의·반환 지점만 확인했다. `App.tsx`의 기존 Workflow 승인·재개 handler는 안내 문구만 표시한다. AGCore `run.awaiting_approval` 이벤트 전용 분기는 동결 `runAgentStream`에서 확인되지 않았다. | 정상 승인·거부·만료·중복·취소 경합·변경된 대상/계약·scope 거부 및 SSE 재접속을 실제 agent HTTP 계약으로 검증한다. 프로세스 종료 후 재개 필요 여부는 PO 결정 사항이다. 현재 경로에서 영속 재개를 확인하지 못했다. |
| GAP-06 | HF01에 구성요소별 suite와 Desktop smoke 기록이 있다. S04 지표와 동결 SHA의 교차 채널 Approval·MCP·Memory 결과는 별도다. | 기준선과 후보에 동일한 조건·지표·artifact를 적용한다. 실패·차단·미실행을 보존하고 범위가 다른 결과는 별도 표로 남긴다. |

## 목표 Snapshot 초안

현재 topology를 GATE-01 기준으로 유지하는 안이다. PO 승인 후 확인된 계약 공백에 한해 기존 경계에서 변경한다. 모델의 도구 선택과 재계획은 선언적 스키마 및 설명에 맡긴다. 결정적 가드는 실행 범위, 부작용 분류, 오류 분류, 예산 및 승인 메타데이터를 사용한다. 구조 변경이 없으면 GATE-04에서 `UNCHANGED`와 계약 diff를 기록한다. [컴포넌트 영향도](04_COMPONENT_DEVELOPMENT_SCOPE.md) · [Master Work Order 초안](06_MASTER_WORK_ORDER_DRAFT.md)
