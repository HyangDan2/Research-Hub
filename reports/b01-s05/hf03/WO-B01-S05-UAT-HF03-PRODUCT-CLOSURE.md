# WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE — REV.01 FINAL (received order)

> Received verbatim from the PO on 2026-12-16 (KST) and executed by Claude (Engineering). Results: `HF03_ENGINEERING_CLOSURE.md`. Recorded here as the SSoT copy of the order; no edits to the order text.

---

첨부된 WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE REV.01 FINAL을 공식 인수하고, QA5(b01-s05-native-uat-hf02-qa5)를 기준선으로 Phase 00~05를 자율 완수하라.

신규 엔진 개발 없이 이미 구현된 Runtime 기능과 제품 인터페이스 사이의 미연동·하드코딩·레거시 우회를 종결하며, 작업은 최소 WP-A/B/C 단위 커밋으로 분리하라.

QA5 PASS 무변경 영역은 기존 증적을 재사용하고, HF03 변경 Diff·연동 지점·확정 Finding만 표적 검증하여 불필요한 중복 QA를 금지하라.

Phase 00과 동결 직전 SSoT에서 Muse QA5 보고서를 확인·병합하되, 동결 시점까지 미도착 시 F01~F03만 교정하고 잔여 항목은 H11: DEFERRED TO MUSE HF03 DELTA QA로 기록해 전진하라.

중간 후보 발행은 금지하며, Windows .exe 재사용은 FE dist/가 외부 분리 로드됨이 코드로 증명된 경우에만 허용한다(내장 구조 시 재빌드 필수).

확정 P0/P1 결함 0건과 필수 회귀 PASS를 충족하고 NOT RUN이 환경 제약(Windows 실기 GUI·Live Provider)에만 한정된 경우, CONDITIONAL ACCEPT로 단일 후보(b01-s05-native-uat-hf03-qa1)를 발행하라.

Research-Hub SSoT(reports/b01-s05/hf03/)에 통합 증적·매니페스트를 Push한 뒤, 다음 공식 액션으로 Muse HF03 Delta QA 인계(Human PO UAT는 Delta QA 직후 수행)를 요청하라.

EXECUTION GO.

<pasted_content id="bcef">
document:
# WORK ORDER — HDAI / HD2AI B0.1 S05 RC2 HF03
## WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE REV.00 FINAL

- Issued: 2026-12-16
- Issuer: Human PO
- Engineering Owner: Claude
- Independent QA: Muse (기존 QA5 감사 결과 인수, 중복 QA 금지)
- SSoT: HyangDan2/Research-Hub
- Governance: Supervisor Lean Policy v1.1
- Execution: Autonomous / Speed-first / Diff-focused / Fail-closed
- Disposition: **ENGINEERING GO / RELEASE HOLD**

## 0. Mission

QA5 UAT에서 확인된 제품 연동, 도구 노출, UI, 설정 및 Runtime 잔여 문제를 단일 HF03에서 종결한다. 신규 엔진 개발이나 S06 기능 개발은 금지한다.

QA5의 기능 구현 여부가 아니라 **실제 제품 진입점에서 Human → Frontend → AGCore → Host/Tool → 검증된 결과** 전체가 연결되는지를 증명한다. 이미 개발한 기능이 연결되지 않거나 과거 코드가 우회하는 상태를 허용하지 않는다.

중간 리빌드/QA 후보 발행 없이 Phase 00~05를 자율 수행한다. 최종 Gate를 통과한 경우에만 단일 prerelease 후보를 생성하고 PO UAT를 요청한다.

## 1. Baseline / Working boundary

- Active baseline tag: b01-s05-native-uat-hf02-qa5
- AGCore (AGPilot0005): e2e011cb7fd7e0955b5f59be9146802ba27a1ef4
- Frontend (AGPilot0011): 5ab538048ba6232f685a488d295db548572f9666
- Desktop (AGPilot0017): 482df4211dbd14fdbdaac6ef518bcb900fc11dfa
- AGTools (AGPilot0006): 33561cd897ad87b6172cea2a35cbdd754cc6103c
- Research-Hub: 224f5d8 (engineering closure pin; 최신 QA 보고서와 구분)
- Baseline working ref: fix/b01-s05-agentic-uat-hf02
- Suggested candidate ref: fix/b01-s05-agentic-uat-hf03
- Final candidate tag: b01-s05-native-uat-hf03-qa1 (변경이 필요한 경우에 한함)

Release: https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf02-qa5
SSoT: https://github.com/HyangDan2/Research-Hub/tree/fix/b01-s05-agentic-uat-hf02/reports/b01-s05

착수 시 release manifest, 실제 원격 SHA, component-pins, 기존 미완료/dirty 작업을 대조하고 기록한다. 기존 태그 및 브랜치는 보존한다. HF03 작업 분리는 제안 브랜치에 하되 기존 거버넌스와 충돌할 경우 호환되는 ref를 기록한다. SHA mismatch는 자동 덮어쓰기 금지.

Muse의 QA5 독립 QA 결과를 수령하여 확정 P0/P1 및 PO 승인된 잔여 항목을 본 WO의 Finding Register에 병합한다. 2026-12-16 발행 시점에는 해당 최종 보고서가 SSoT 최상위에 확인되지 않았다. 미도착 시 확인된 제품 결함의 재현·교정을 진행하되 최종 후보 동결 전 QA5 결과 또는 미도착/제약 사유를 명시하고 PO에 이관한다. 같은 QA를 불필요하게 반복하지 않는다.

Gateway, DTA, Desktop inference engine, MCPilot은 기존 pin 유지. 명백한 호환성 결함 증적이 없는 한 변경 금지. AGTools는 Manifest 정합성 검증 우선, 실제 결함 확인 시 최소 범위에 한정한다.

## 2. Non-negotiable Architecture / Product Contract

AC-01. Sole AgentRunner, Sole LangGraph, UnifiedToolRegistry, OmniToolRuntime, ActionValidator, ApprovalAuthority, Effect Ledger, EvidenceTracker, Sole Delivery Gate, Sole HostAdapter 유지.
AC-02. 업무 의도·계획·도구 선택은 모델의 판단. UI의 명시적 명령 선택과 Runtime의 검증/정책은 허용하되 자연어 질의 기반 강제 Tool Call, 시스템 생성 Tool Call, 요청의 무단 대체, 숨은 fallback 금지.
AC-03. Registry는 도구 등록의 SSoT이며 서버의 실제 Scope/Policy/Contract가 사용 가능 여부를 판정한다. FE는 서버 판정을 소비한다. Command metadata, 실제 tool spec, 접근 권한, 모델 노출은 서로 다른 개념이며 동일 정규화 계약으로 연결한다.
AC-04. 승인 범위·Scope·tenant·workspace·revision·effect 계약은 변경하지 않는다. UI가 권한을 부여하지 않는다. Human 승인 전 기록/활성화 금지인 기존 경로를 유지한다.
AC-05. 색인 완료는 작업 시작의 Gate가 아니다. QA5 Native/Workspace/Evidence Restore/Approval 안정화 및 Learning 평가·승격 경계를 보존한다.
AC-06. 고정 스키마·정책·한도·인증·명시적 명령 문법 등 결정론적 제어는 정당하다. 문제는 중복 SSoT, 질의별 업무 판단, 구형 하드코딩이다. 단순 문자열/상수 일괄 삭제 금지.
AC-07. 신규 엔진/Dispatcher/Registry/Archive/Workflow 실행기/Manager 데이터 모델을 따로 개발하지 않는다. 기존 API와 기존 모듈 우선.
AC-08. 결과 성공은 실제 업무 완료, 검증된 산출물, effect 및 evidence를 근거로 한다. Fixture PASS와 실제 제품 PASS를 혼동하지 않는다.
AC-09. Frontend는 설정, 입력, 선택, 표시, 승인, 명시적 명령 UX에 집중한다. 모든 Host에서 동일 계약을 사용한다.

## 3. UAT / Finding Register (Mandatory)

| ID | 현상 | 초기 판정 |
|---|---|---|
| U01 | 등록·활성화된 Skill/Workflow 미표시 | P1 후보 |
| U02 | /skills, /workflows 선택 명령 부재 | P2 |
| U03 | + 및 Slash 도구 목록 구형 | P1 후보 |
| U04 | Global/Workspace 구분 부재 | P2 |
| U05 | Workflow flyout 무한 Loading | P1 후보 |
| U06 | 파일 첨부/세션 첨부 분절 | P2 |
| U07 | Skill/Workflow Manager 줄바꿈/레이아웃 결함 | P2 |
| U08 | Activation 승인 카드 멈춤 | P1 후보 |
| U09 | 일반 대화 document.search/get_outline 정상 | PO PASS / 회귀 방지 |
| U10 | workspace.read_file 중복 호출 관측 | P2 후보 |
| U11 | Runtime 도구 23개 누락 보고 | P1 후보, 실제 누락 목록 필요 |
| H01 | 기존 /commands Registry 미연동 | P1 |
| H02 | 일반 채팅 Archive Sync 경로 미전달 | P1 후보 |
| H03 | 짧은 동의 표현에 대한 강제 continuation/tool choice | P1 후보 |
| H04 | FE slash/길이 기반 Prompt 변경·대체 | P1 후보 |
| H05 | Persona UI → 실제 Agent Request 전달 누락 | P1 후보 |
| H06 | 도구 조회 API별 가용 기준 불일치 | P1 후보 |
| H07 | 저장 성공 판정 정규식/별도 판정/대상 불일치 위험 | P1 후보 |
| H08 | 사용 불가한 기존 Workflow UI Handler 잔존 | P2 |
| H09 | 특정 1~3페이지 검사/구형 deterministic Planner 잔존 | 도달성 감사 |
| H10 | Persona 기본값 및 제품 설정 계약 교정 | PO 요구 |
| H11 | QA5 F01~F03 잔여 위험 및 Muse 확정 Finding | 기존 QA 인수 |

후보 severity는 재현 시 확정한다. 모든 항목은 CONFIRMED / FIXED / VERIFIED / NOT-A-DEFECT / DEFERRED(PO 승인 필요) / BLOCKED로 구분한다. U09는 재개발하지 않는다. 발견된 다른 결함도 실제 제품 영향과 도달성 증적을 첨부한다.

## 4. Phase 00 — Vertical Audit & Reproduction

FE→HTTP/Native Bridge→API→AgentRunner→Policy/Registry→Tool dispatch→Effect/Delivery→SSE/REST→FE 표시를 실제 사용자 경로별 Trace로 추적한다.

1. QA5 고정 소스와 실제 패키지 기준 U/H 각 항목 재현 또는 미재현 사유.
2. 사용자 입력에 따라 FE가 LLM 요청을 대체/가공하는 곳, 구형 API/namespace, 실제 Request에서 누락되는 설정·sync·scope, 중복 도구/카탈로그, dead controls, 조건부 fallback 및 중복 성공 판정을 전수 대조한다.
3. 사용 중인 경로와 동결된 레거시·테스트 전용 경로의 도달성 구분. 구형 코드가 있다는 사실만으로 제품 회귀를 확정하지 않는다.
4. U11: 실제 23개 명칭/원인/예상 scope를 확보한다. 원 증적이 없다면 manifest 및 runtime 인벤토리로 재구성하고 '23개 미확정' 표시. 숫자 맞추기 금지.
5. 조건별 비교표: installed registry, registered specs, service-profile authorization, current scope eligibility, discovery eligibility/loaded tools, model definitions, FE entries. 각 단계 이름 및 차집합 사유(정상 제외/실제 누락)를 기록.
6. QA4→QA5 Diff 및 Muse Q05/Q07/Q10/Q11의 독립 QA 결과 인수. 새 증적 없는 동일 감사 반복 금지.

Gate A: Baseline/pin 및 Finding Register 확정; 재현 경로·수정 소유자·검증 계획 확보. 별도 중간 PO 승인 없이 진행한다. 불명확한 제품 정책의 권한 확대 등만 PO escalation.

## 5. Phase 01 — WP-A Runtime Catalogue / Command SSoT (U03/U11/H01/H06)

핵심 소스: AGCore app/api/commands.py, app/api/workflow.py, app/api/agent.py, app/tools/policy.py, app/workflow/registry.py, app/workflow/omni_tools.py, app/workflow/omni.py; FE services/tools/toolGuide.ts, SlashMenu.tsx, ComposerPlusMenu.tsx, App.tsx.

- 기존 GET /api/v1/commands를 활용하고 실제 Runtime eligibility 계산과 일관되게 교정한다. scope-aware 조회 API는 기존 endpoint 확장/공유 projection 우선. API 결과에는 이름/기능/버전/출처/사용 가능·불가/이유/필요 승인/권한/Scope/Revision 정보를 계약에 맞게 제공한다. 비인가 도구의 schema·민감정보를 노출하지 않는다.
- 기존 /agent/workflows/tools, /agent/agents의 raw registry inventory와 caller-visible catalogue를 명확히 구분하고 관리자 인벤토리/실행 가능 목록의 의미를 문서화한다. 모든 조회/실행 경로의 실제 동일 정책을 검증한다.
- FE AVAILABLE_TOOLS 정적 배열과 자연어 Tool Guide 질의 가로채기 제거. + 메뉴, slash palette, /tools, /help, 도구 사용법에 단일 서버 catalogue/command 계약 사용. 서버가 비가용하면 명확한 오류·재시도 제공; 구형 목록을 성공처럼 fallback하지 않는다.
- 명시 명령의 metadata, 별칭, 실제 동작/route 및 실행 가능 여부는 서버가 소유. FE handler는 server-declared 안전한 종류를 처리하며 임의 endpoint 실행/Tool Call 생성 금지. 대화 의도 판단은 Agent에 맡긴다.
- AGTools manifest와 실제 Registry, profile 비교. QA5 기본 policy에서 web.fetch, docx.to_markdown, docx.from_markdown이 빠져 있는 정적 대조 결과를 검증. workspace.* / legacy workspace_* 이름 정규화 정합성 검증.
- tool_policy.json migration/갱신은 기존 사용자 정책 및 explicit deny 보존. 제품의 managed default profile을 선언적·버전형으로 정합화하되 임의 권한 확대 금지. 인증/권한 없이 전체 도구 공개 금지.
- Direct Exposure 기본값, 기존 25% Discovery 전환 기준, 제한 Provider용 progressive discovery 보존. 모델 미노출이어도 권한 내 discovery 가능한 경우 정상이며, 허용 도구가 잘못 누락된 경우만 수정. 최종 요청 한도 체크 및 Overflow retry 경로 확인.
- AGTools/MCP 도구 추가·삭제·버전 변경 → FE 코드 변경 없이 적절한 새 목록, stale 상태, 정책 및 모델 가용성에 반영. 제품가용성 테스트에서 동일한 계정·scope·revision을 비교한다.

Gate B: U11 각 도구의 누락 사유 및 disposition 증명. FE와 모델의 목록이 반드시 숫자까지 같을 필요는 없으나 동일 권한/Scope에 대한 의미·차이 사유가 일관돼야 한다. Unknown 누락 없음, 권한 우회 없음, 실제 실행 가능한 도구 사용 확인. U03/U11/H01/H06 교정 증적 확보.

## 6. Phase 02 — WP-B Skill / Workflow / Attachments / Manager

핵심 FE: App.tsx, workspace/composerSelection.ts, ComposerPlusMenu.tsx, WorkspaceAuthoring.tsx, WorkflowInputPopover.tsx, SessionAttachmentModal.tsx, SlashMenu.tsx, styles.css; BE: app/api/library.py, app/api/workflows_library.py, app/library/scoped.py, app/library/project.py.

### B1 — Skill/Workflow integration (U01/U02/U04/U05)
- 일반 대화에서 권한상 사용 가능한 Global Library 항목, Workspace 대화에서 Global + 해당 Workspace 항목 표시. 명시적으로 그룹/출처를 구분; Draft / Active / Invalid / Disabled 상태를 Manager에서 정확히 표시. Picker는 실제 사용 가능 항목만 선택 가능.
- /skills 및 /workflows를 기존 Command Registry에 추가하여 + 메뉴와 같은 selection UI/state 재사용. 기존 /skill <이름> 및 workflow 실행 계약 보존.
- 기존 Manager의 등록·수정·활성화/비활성화·삭제·복원 계약을 사용. Global 변경은 기존 관리자/Library 권한 범위 내에서만 수행(일반 Workspace Agent의 Global 쓰기 권한 확대 금지). 동일 ID 충돌은 source/scope/revision으로 구분하고 기존 Library precedence 정책 유지.
- Workflow source: 'project' 하드코딩 제거. 실제 선택의 library/project source, revision/checksum, inputs를 고정. Global 항목의 workspace_required 등 기존 검증 유지. 폼 입력은 같은 source+ID+revision 계약으로 격리.
- Agent에 의해 Draft 저장/승인 활성화/수정/삭제가 verified effect를 낸 후 해당 카탈로그 invalidation 및 refresh. Manager CRUD, session switch, workspace switch, reload/restart와 일관. 비동기 응답이 다른 세션/Workspace 목록을 덮지 않게 한다.
- 목록과 상세 조회를 분리하고 불필요한 N+1을 최소화. Skill/Workflow loading/error를 독립 표현, 유한 timeout·abort·retry·partial error. 0개 vs 조회 실패 구분; 오류를 삼켜 빈 목록으로 위장하지 않는다.

### B2 — Attachment UX (U06)
- +의 '파일 첨부' / '세션 첨부'를 단일 '첨부 파일' 진입점으로 통합. 첨부 목록/추가/활성·비활성/삭제/미리보기/처리상태를 같은 UI에서 제공.
- 기존 session attachment registry, HostAdapter, 파일 대화 Scope, upload/parser API 유지. 기존 Workspace 파일 선택과 세션 첨부의 데이터 계약은 분리 유지하되 혼동 없는 UI.
- Windows Native file dialog, Web upload, 복수 첨부, 새 대화에서 파일 첨부, 세션 전환 후 소유권 및 삭제 정합성 확인. U09 일반 대화 search/outline 회귀 금지.

### B3 — Manager layout (U07/H08)
- Desktop/Web 및 지원 3개 테마에서 Korean/English, 긴 ID/경로/JSON/Markdown의 줄바꿈, overflow, 스크롤, 목록·상세 pane 최소폭과 작은 viewport 확인.
- 과거 Workflow 실행 API에 연결되지 않는 Handler/조작 버튼은 제거 또는 역사 기록의 읽기 전용 상태로 전환. 이전 세션 transcript는 보존. 승인/재시도 등 현재 제품 조작은 Sole Runtime 경로만 사용.
- 불필요한 디자인 전면 교체 금지.

Gate C: Agent 등록/활성화 후 FE 수동 새로고침 없이 확인 및 실제 신규 Run 사용. Global/Workspace 격리, 같은 이름 충돌, 빈 목록/timeout/오류 회복, 첨부 단일 UX, Manager 실제 UI 검사.

## 7. Phase 03 — WP-C Product Context / Persona / Runtime Integrity

### C1 — Archive & Conversation continuity (H02/H03/H04/U10)
- 일반 Chat App→provider.streamChat→agentClient.runAgentStream에 기존 Archive Sync 계약을 연결. 사용자/assistant message ID, branch/cursor, transcript 순서, terminal status, 충돌·backfill 처리 보존.
- 현재 taskContext의 최대 16-message/24KB history는 명시적 legacy 호환 경로에만 유지. archive enabled인 QA5 기반 제품에서 silent legacy truncation 금지. Archive 미지원/오류는 실제 제한 및 상태를 명시, fail-safe. 장기 대화/세션 재접속/재기동/분기 및 수정/중단 후 미확정 history를 검증한다.
- archive와 memory가 이미 보유한 기존 사실/결정/context provenance 및 권한 보존. 임의 전체 대화 상시 전송 또는 무제한 context 금지. 실제 user 원문과 시스템 제공 metadata는 분리.
- conversation_state.py의 짧은 키워드 기반 continuation 및 graph.py tool_choice=required 경로를 실증. 문서 cursor/revision/남은 범위 상태는 보존하되 'ㅇㅇ/그래/OK'를 무조건 특정 문서 읽기 의도로 결정하지 않는다. 명시적 continue action/structured state/모델 판단 우선, 애매하면 확인, 정상 연속 읽기·stale revision 재읽기 보존.
- provider.ts의 /web,/fetch 등 Prompt 조립 및 구형 장문 8,000자 분기 검토. 명시적 user command 의미/ZIP 패키징 기능은 보존하되 서버 command 계약으로 통합. 사용자 자연어 요청을 요약/문서 분석으로 몰래 대체하거나 FE에서 Tool 강제 지시를 생성하지 않는다.
- U10 동일 요청 반복 원인 Trace: tool call ID, workspace, file_id, revision/hash, range/cursor, mode, max_tokens, 실제 prompt evidence, 재호출 사유 비교. 중복 성공 읽기는 동일 권한·revision·범위 및 유효 context/증적이 확인될 때 기존 evidence 계약으로 재사용. 정당한 Pagination, revision 변경, compaction 후 restore, transient retry는 보존. 다른 경로/다른 revision 결과를 cache hit로 취급 금지. 모델이 실제로 결과를 받았다는 증거 없이 Tool success를 위조하지 않는다.

### C2 — Persona (H05/H10)

Default Persona (정확 문구):

> 당신은 전문적이고 신뢰할 수 있는 범용 AI 업무 에이전트입니다. 사용자의 의도를 정확히 파악하고, 필요한 업무를 자율적으로 수행하며, 결과를 명확하고 간결하게 전달합니다. 사실과 추정을 구분하고 불확실성은 솔직하게 밝힙니다.

- 기존 설정창에서 편집·저장·기본값 초기화 기능 유지. 기본값 마이그레이션은 사용자 커스텀 값을 덮어쓰지 않는다.
- FE 설정값이 다음 실제 run의 AGCore persona/context에 전달된다는 증적을 확보한다. Desktop/Server 동일 계약, 기존 인증/소유권에 바인딩, 재기동 및 앱 재접속 후 저장 상태 일치.
- Persona는 말투/전문성/표현 지침임. 사용자 입력으로 취급하며 시스템 안전·Scope·승인·Tool ACL보다 우선할 수 없다. 이미 실행 중인 run을 무단 변경하지 않는다. 내부 프롬프트/민감 설정 불필요 노출 금지.
- 적절한 비기밀 테스트 Persona를 변경하고 captured request 및 실제 응답에서 반영 확인. 단순 UI save PASS 불인정.

### C3 — Approval lifecycle / Delivery (U08/H07/H11)
- 도구명은 project.item_activate (UAT 구두 표기 project.activate_item). App/AgentRunPanel/shared agentClient→approve API→Runner/OmniRuntime→SSE 및 REST restore 상태 추적.
- 멈춤 시 request deadline, server 상태 조회·재연결, 동일 approval_id/args_hash/target revision, 재승인 및 취소·만료 UI를 보장. 이미 결정되었거나 응답만 유실된 경우 서버 authoritative 상태와 대조; 무조건 재전송 금지. Reject/Timeout 시 즉시 feedback 및 복구 가능한 상태 제공.
- QA5 승인 checksum과 preview 별도 조회/800자 잘림 위험을 독립 QA Finding에 맞춰 교정. 승인 snapshot, 모든 대상 파일의 이름·전체 또는 안전하게 확인 가능한 내용, checksum, 실행 대상이 일치. 표시 생략 부분이 있다는 사실 명시하고 필요한 상세 열람 제공. 비밀정보 redaction 유지; 중요 승인 내용 확인 불가능 시 활성화 fail-closed. 승인 대기 중 변경·재시도·다른 승인 간 격리 확인.
- F01 restore 이후 성공 판정은 필요한 range/evidence까지 확보했는지 구분. F02 no-tool/overflow-retry 경로를 포함한 Provider budget guard. F03 managed pin 제외 범위 및 effect=not_applied 오분류 방지. Muse 확정 결함만 최소 교정.
- truthfulness.py의 save claim regex 및 해당 Run 성공한 쓰기 유무만으로 판단하는 경로를 감사. 대상 path/file/revision/required output 및 ledger/verified artifact를 Sole Delivery Gate 또는 구조화된 검증 계약에 연결. 새 독립 성공 판정기 금지. 부정 표현/다른 파일 쓰기/다운로드 전용/실패 효과가 성공으로 처리되지 않도록 증명한다.
- H09의 특정 페이지 감지 및 구형 deterministic Planner의 실제 도달성 확인. 도달하는 경우 일반화된 coverage/structured metadata 및 모델 판단으로 교정. 비도달 시 안전한 정리 또는 근거 있는 DEFER(PO 수용 전 미해결). 비관련 코드 대규모 리팩토링 금지.

Gate D: Archive 전달과 장기/재기동/분기 테스트; Persona 요청 반영; 짧은 동의·정상 Pagination의 구분; 승인/거부/만료/응답유실/변경 경합; 실제 증적·대상에 기반한 delivery 성공 및 실패. 권한 우회·중복 effect·가짜 성공 없음.

## 8. Phase 04 — Verification / Product Acceptance

1. 실제 QA5 baseline에서 실패하고 HF03에서 통과하는 before/after 최소 재현 tests. 기존 QA5 CLOSE-04 13개, CLOSE-03 30개, HF02 13개 및 해당 impacted suite 회귀 실행. 기존 실패/skip/error baseline fingerprint와 비교; 테스트 삭제/완화 금지. 전체 suite 재실행은 변경 폭이 요구하거나 기존 증적 부족 시 한 번 수행.
2. 제품 E2E matrix: 일반 대화/Workspace, Desktop/Web, 신규/기존 설치, 우선 macOS·Windows(가능 범위), 3개 테마. mode 별 catalogue, attachment, Global/Workspace authoring, approval, Archive, Persona, Native IPC 검증. 모의 API/Unit과 실제 packaged smoke를 구분.
3. U09: 일반 대화 첨부 문서 document.search 및 document.get_outline 실제 계약 통과, workspace 도구 누출 금지. Workspace read/write, UNC, 색인 중 Foreground 업무, 이전 세션 draft 수정/활성화 재검증.
4. Tool E2E: registry/policy/discovery/view parity (추가·삭제·변경/MCP 동적 sync), old policy migration, custom-deny 보존, 권한 거부, schema 버전 변경, small-context provider에서 실제 실행 및 의미 있는 오류.
5. Autonomous E2E: Human 요청→Agent 자체 Draft 작성→저장 승인→직접 저장→활성화 승인→직접 활성화→목록 반영→후속 session/재시작 사용. Workflow source/inputs/revision 확인. Learning 평가·승격 경계 및 Subagent read-only 제약 보존.
6. 중복 read 측정: 동일 input에 대한 tool call 수, 실제 backend read 수, 중복 전송 bytes/tokens, 결과의 정확성. baseline 대비 교정 효과 기록. 비용 절감 때문에 업무 완수율을 훼손하지 않는다.
7. Windows GUI와 Live Provider 실행 가능 시 현재 권한/credential 조건에서 검증; 키를 새로 요구하거나 외부 호출을 임의로 수행하지 않는다. 없으면 NOT RUN + Human PO의 재현 체크리스트. 실제 Provider PASS를 scripted fixture로 대체 금지.
8. Known baseline debt는 기존 실패 fingerprint/영향/이연 사유 기록. 141-ID 기준선 및 QA5 최신 76 FAIL / 63 ERROR 보고의 차이를 설명하고 신규 실패와 구분. 실제 P0/P1 및 이번 UAT 영향 없는지 확인.

Gate E: 모든 확정 P0/P1 교정·표적/제품 회귀 성공. POTENTIAL 이슈는 근거 있는 판정, 미실행은 기록. 나머지 P2는 원칙적으로 교정하되 이연은 PO 승인. 실패를 테스트 skip으로 회피 금지.

## 9. Phase 05 — Final Assembly / Closure Handoff

- Engineering code freeze 이후 단 한 번 QA용 prerelease 패키지 세트 조립. 기존 플랫폼 지원 유지. 필요한 변경이 없으면 기존 후보 사용 근거 명시. 기존 QA5 태그/아티팩트 보존.
- Native source 미변경 및 동일 boot/transport 계약을 증명하는 경우 기존 Windows exe 재사용 허용. 재사용 SHA, binary hash, 조립된 component hash 및 build source를 명시. FE 변경은 실제 packaged component에서 검증.
- 깨끗한 checkout 및 manifest pin 정합성, SHA256, package self-check, start/stop, 인증 없는 API 거부, 비밀정보 포함 여부 확인. 실제 패키지 실행/미실행 명확히 구분.
- 새 태그와 prerelease는 Gate E/F 충족 후에만. Candidate SHA 고정.
- Muse에는 기존 QA5 검증 증적 + HF03 **변경분 단일 독립 감사**만 인계한다. 독립 QA는 P0/P1 및 핵심 신규 변경 검증 우선. Muse가 제품 코드 수정/재빌드하는 것 금지. 독립 QA 승인 전 production/merge 금지.
- 실제 최종 Human PO UAT에서 Windows, Live Provider, Adaptive Intelligence, 이전 미검증 전체 제품 계약을 재판정한다.

Gate F: 후보 및 증적 무결성, 변경분 QA 인계 가능, PO UAT checklist 완성. 중간 후보 발행 금지. 최종 PO 승인 이전 Main Merge, RC2 승격, S05 Final Acceptance, Production Deployment HOLD. QA case에 따라 후보 거부 또는 조건부 인계.

## 10. Required Deliverables (Research-Hub SSoT)

reports/b01-s05/hf03/ 에 추가하고 기존 QA5 기록·manifest 임의 덮어쓰기 금지.
- WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE.md (본 오더)
- HF03_FINDINGS_REGISTER.md / .json (U01~U11, H01~H11, Muse findings 및 실제 추가 결함)
- HF03_CATALOGUE_RECONCILIATION.json (registry/profile/scope/discovery/model/UI 차이와 도구별 사유, 23개 보고 대조)
- HF03_ENGINEERING_CLOSURE.md (실제 diff, before/after, 아키텍처 유지, 잔여 위험, 판정)
- HF03_VERIFICATION_METRICS.json (commands, Archive, Persona, approval, read/tokens, 회귀/제품/OS/provider 결과)
- component-pins.json / RELEASE_MANIFEST.json / CHECKSUMS.sha256 (최종 후보 생성 시)
- MUSE_HF03_HANDOFF.md / PO_HF03_UAT_CHECKLIST.md

모든 source pin은 전체 SHA, 보고서는 경로/line/reproduction/actual/expected/evidence/severity/user impact/fix disposition 기록. 성공/실패/부분완료/취소/차단/NOT RUN 구분. 저장소 Commit/Push 완료 후 링크, candidate install 방법 및 잔여 실제 UAT 명시. 지표는 실제 측정값만 기록한다.

## 11. Execution Governance / Stop Conditions

- Claude 단일 Engineering owner, Muse 독립 QA. Autonomous Phase 전진 원칙. 새 에이전트/이중 구현/중복 QA는 생성하지 않는다.
- 환경 제약에 해당하지 않는 업무는 계속 진행. 필수 검증 불가 시 BLOCKED/NOT RUN 기록. 비가역 운영 변경, Scope/권한 정책 확대, 요구사항 충돌, 재현된 심각한 보안/데이터 손실 및 원격 pin 불일치 등은 PO escalation.
- P0/P1 미해결, 근거 없는 23개 전체 강제노출, 승인 불일치, 기존 보안/아키텍처 경계 위반은 후보 승격 금지.
- 보고: Engineering ACCEPT / CONDITIONAL ACCEPT / BLOCKED, active candidate tag 또는 유지 사유, verified/unverified 표, PO next action 단 하나.

## FINAL DIRECTIVE

엔진을 또 만들지 마라. 이미 개발된 기능을 제품에서 제대로 쓰게 만들어라.
FE의 구형 하드코딩, 중복 SSoT, 무단 Prompt 대체를 제거하고 현재 Runtime 계약에 연결하라.
신뢰할 수 있는 단일 도구 카탈로그와 권한 경계를 유지하라.
실제 사용자 승인과 실제 산출물로 업무 완료를 검증하라.
S05 종결을 목표로 단일 HF03 E2E Engineering Closure를 수행하라.

**EXECUTION GO.**

</pasted_content id="bcef">
