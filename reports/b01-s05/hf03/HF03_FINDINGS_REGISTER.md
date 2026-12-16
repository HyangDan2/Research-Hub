# HF03 Findings Register — `b01-s05-native-uat-hf03-qa1`

- Work Order: WO-B01-S05-UAT-HF03-PRODUCT-CLOSURE REV.01 FINAL · Baseline QA5 `b01-s05-native-uat-hf02-qa5`
- Pins: AGCore `f3783ad8a0342a09314aaeab275324e0fafff38b` · FE `8f897ed3f1081638d088d46ebcdaaf3af5f8be95` · Desktop `6fcf34d852ad44ac1a2e385258f43aa29be92a45`
- Muse QA5 report: NOT RECEIVED at Phase 00 and at freeze (Research-Hub all branches fetched 2026-12-16) — H11: DEFERRED TO MUSE HF03 DELTA QA
- Open confirmed P0/P1: **0**
- Dispositions: FIXED 20, REGRESSION-GUARDED 1, NOT REPRODUCED (CODE) 1, NOT A DEFECT 1, PARTIAL — H11: DEFERRED TO MUSE HF03 DELTA QA 1, NOT A DEFECT (DEPLOYMENT AUTH MODEL) 1
- Claude engineering self-audit; independent verification is Muse HF03 Delta QA.

| ID | 항목 | Severity | Disposition | 원인 (actual) | 교정 (expected 반영) | 증적 |
|---|---|---|---|---|---|---|
| U01 | 등록·활성화된 Skill/Workflow 미표시 | P1 | FIXED | FE catalogVersion은 Manager 콜백에서만 증가(에이전트 저장·활성화 후 갱신 없음), 일반 대화는 Workspace 미연결 시 Global 항목조차 숨김 | 단일 /commands 카탈로그에서 Global+Workspace 항목 로드, 검증된 project.skill_draft_save/workflow_draft_save/item_activate 성공 시 재조회 | hf03-catalogue: U01/U04, U01 refresh; test_u01_general_conversation_lists_global_library_workflows |
| U02 | /skills, /workflows 명령 없음 | P2 | FIXED | 명령 레지스트리에 선택 명령 부재 | /skills·/workflows selection 명령 추가(handler kind=selection), FE가 + 메뉴 해당 하위 메뉴로 연결 | test_h06_commands_report_the_runtime_catalogue_with_reasons_and_no_schemas |
| U03 | + 및 Slash 도구 목록 구형 | P1 | FIXED | FE 정적 AVAILABLE_TOOLS 배열 사용 | 정적 목록 제거, slash·+도구·키보드 필터가 서버 명령 레지스트리 사용(비가용 항목은 사유와 함께 비활성 표시) | hf03-catalogue: U03/H01 |
| U04 | Global/Workspace 구분 없음 | P2 | FIXED | 목록 그룹 없음 | source/scope 기준 'Global 라이브러리'/'이 Workspace' 그룹, Workspace 필요 워크플로는 사유와 함께 비활성 | hf03-catalogue: U01/U04 |
| U05 | Workflow flyout 무한 Loading | P1 | FIXED | N+1 /file 요청에 타임아웃 없음, 서버 dynamic 예외를 빈 목록으로 삼킴 | 단일 요청 10초 deadline+abort, 오류는 재시도 버튼과 함께 표시, 서버 dynamic.errors로 '0건'과 '로드 실패' 구분 | hf03-catalogue: WP-A deadline; hf03-wpb: U05; test_u05_a_listing_failure_is_reported_not_returned_as_an_empty_list |
| U06 | 파일 첨부/세션 첨부 분리 | P2 | FIXED | + 메뉴에 두 진입점 | 세션 첨부 활성 시 '첨부 파일' 단일 진입(추가·토글·미리보기·제거는 첨부 관리자) | hf03-catalogue: U06 |
| U07 | Skill/Workflow Manager 줄바꿈/레이아웃 | P2 | FIXED | 한글 라벨 글자 단위 줄바꿈, flex 자식 min-width 없음 | Manager 범위 CSS: keep-all, 버튼·탭·상태 pill nowrap, 긴 id 말줄임, 필드행 wrap | hf03-wpb: U07 |
| U08 | 활성화 승인 카드 submitting 고착 | P1 | FIXED | 승인 결정 요청에 deadline 없음 | 20초 deadline(ApprovalTimeoutError), live·복원 카드 모두 run 상태로 정산(approvalDecisionSettled), 재전송 없음 | hf03-wpc: U08; test_fix07_actual_backend_sse_approval_roundtrip_and_fe_parser_contract |
| U09 | 일반 대화 document.search/get_outline 정상 | GUARD | REGRESSION-GUARDED | PO PASS 항목 | 재개발 없음. HF03 패키지 일반 대화 카탈로그에 document.search/get_outline/read_chunk 가용, workspace.* 비가용(workspace_context_required) — 누출 없음 | HF03_CATALOGUE_RECONCILIATION.json |
| U10 | workspace.read_file 중복 호출 | P2 | NOT REPRODUCED (CODE) | 제품 경로에서 read_file을 자체 호출하는 코드 없음(recovery는 제안만, AC-02), 런타임 노출 이름 1개 | 변경 없음. 실제 trace로 재현 시 Muse Delta QA에서 판정 | app/runtime/recovery.py; HF03_CATALOGUE_RECONCILIATION.json |
| U11 | 23개 도구 누락 보고 | P1 | FIXED | 관리형 AGTools provider URL이 :8006 하드코딩(Desktop은 동적 포트) → manifest 동기화 실패로 AGTools 도구 0개, admin-full에 web.fetch/docx.* 누락 | 배포 주소(AGCORE_AGTOOLS_URL, loopback 한정) 추종(관리자 지정 주소 불변), 정책 v4 마이그레이션으로 관리형 admin-full에만 3개 추가(사용자 제거 보존) | test_u11_*; HF03_CATALOGUE_RECONCILIATION.json |
| H01 | /commands 레지스트리 미사용 | P1 | FIXED | FE가 /commands를 호출하지 않음 | FE 단일 소비 계약 getCommandCatalogue | hf03-catalogue |
| H02 | Archive Sync 미전달 | P1 | FIXED | provider가 sync를 전달하지 않아 16개/24KB로 잘림 | 본 전송 경로가 WO-R34 sync(이번 턴 id+전사본, 서버 요청 시 backfill) 전달 | hf03-wpc: H02/H05 (2건) |
| H03 | 짧은 동의어에 강제 continuation/tool_choice | P1 | FIXED | 이전 턴의 읽기 위치+'ㅇㅇ' 등 단순 동의가 항상 CONTINUE_MARKER→required | 단순 동의는 최신 답변이 이어 읽기를 제안했을 때만 이어 읽기, 명시적 '계속'은 기존 유지, 구 상태는 저장된 제안 유지 | test_h03_*; test_wo_uat01_continuity (23) |
| H04 | FE 프롬프트 재작성 | P1 | FIXED | /web·/fetch를 '반드시 … 도구를 사용해'로 재작성, 8000자 초과 입력을 등록 여부와 무관하게 대체 | 도구 강제 문구 제거(모델이 런타임 카탈로그로 선택), 긴 입력은 이번 턴 문서 등록 시에만 대체 | hf03-wpc: H04 |
| H05 | Persona 미전달 | P1 | FIXED | ChatRequest.persona를 provider가 버림, AGCore 필드 없음 | AgentRunRequest.persona(≤4000) → 시스템 규칙 아래 fenced 사용자 선호 블록(≤2000자, 펜스·제어문자 제거) | test_h05_persona_reaches_the_model_request_below_the_system_rules; hf03-wpc: captured request |
| H06 | 도구 API 간 불일치 | P1 | FIXED | /commands는 프로필 이름, /agent/agents는 무인증 raw registry | /commands가 실행 시와 같은 OmniToolRuntime 기반 caller catalogue(사유 포함) 제공, /agent/agents 인증 필수 | test_h06_* |
| H07 | 저장 주장 regex | P1 | FIXED | 검증된 쓰기가 하나라도 있으면 모든 주장 통과, 파일명이 들어간 주장은 탐지조차 안 됨 | 주장 대상 파일명별 검증(이름 없는 검증 쓰기는 상한으로만 인정), 부정문 제외, 파일명 내 '.' 허용 | test_h07_*; test_r31_wo03_truthfulness |
| H08 | Dead workflow UI handler | P2 | FIXED | workflowApi/workflowToolsApi export 미사용 | 모듈 export 제거(프로필 필드는 호환 유지) | hf03-wpb: H08 |
| H09 | Page-specific/deterministic planner | P2 | NOT A DEFECT | composition.py 1~3페이지 검사는 tasks 패키지 내부에서만 도달, Planner/RequestPlanner 미인스턴스화 | 변경 없음 | app/runtime/tasks/presentation/legacy_citations.py import 범위 |
| H10 | Persona 기본값·계약 | P1 | FIXED | 구 '향단이' 기본값 | WO 지정 문구로 기본값 교체, 구 기본값과 같을 때만 읽기 시 이관(사용자 값 보존), 설정 문구 정정 | hf03-wpc: H10 |
| H11 | QA5 F01–F03 잔여 위험 및 Muse 발견사항 | P1 | PARTIAL — H11: DEFERRED TO MUSE HF03 DELTA QA | Muse QA5 보고서 미도착(Phase 00·동결 직전 확인). 활성화 승인 미리보기 800자 무표시 절단·별도 재읽기 | 미리보기를 승인 체크섬과 대조한 단일 스냅샷으로, 파일별 이름·크기·sha256 전체 목록, 생략 크기 명시, 불일치 시 '활성화되지 않음' 표시(fail closed) | test_h11_* |
| X01 | 비가용 명령 사유가 실제 원인과 다름 (/canvas) | P2 | FIXED | 도구가 모두 비가용인 명령은 항상 '도구 정책에서 허용되지 않았습니다'로 표시. 패키지 UI에서 /canvas는 실제로 이 설치의 canvas 기능 꺼짐(feature_disabled) | 명령 사유를 같은 런타임 카탈로그의 reason(우선순위 workspace>feature>scope>not_registered)에서 가져옴, 카탈로그 사유가 없을 때만 기존 문구 | test_h06_commands_report_the_runtime_catalogue_with_reasons_and_no_schemas (/canvas, /web 사유 단언); AGPilot0005 f3783ad |
| X02 | + 메뉴 Workspace 안내 문구가 HF03 동작과 불일치 | P3 | FIXED | 일반 대화에서 Global 항목이 표시되는데도 '워크스페이스를 연결하면 … 선택할 수 있습니다'라고 안내 | '워크스페이스를 연결하면 그 Workspace의 스킬과 워크플로도 함께 표시됩니다'로 정정 | AGPilot0011 8f897ed (App.tsx 문구 1줄) |
| X03 | Desktop에서 헤더 없는 loopback 호출이 /agent/agents 200 | — | NOT A DEFECT (DEPLOYMENT AUTH MODEL) | Desktop은 AGCORE_DEFAULT_SERVICE로 헤더 없는 loopback 호출자를 로컬 사용자로 인증(app/core/auth.py resolve_caller_scope, 변경 없음). /commands 등 모든 인증 엔드포인트가 동일 | 변경 없음. /agent/agents가 다른 엔드포인트와 같은 require_authenticated_caller를 쓰는지 패키지에서 확인(둘 다 200), 서버 모드 거부는 단위 테스트로 확인 | product_e2e_hf03: 'raw /agent/agents uses the same auth gate as /commands'; test_h06_raw_agent_inventory_requires_authentication |
