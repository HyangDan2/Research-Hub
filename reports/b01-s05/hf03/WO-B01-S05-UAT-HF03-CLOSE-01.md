# WO-B01-S05-UAT-HF03-CLOSE-01 — REV.00 FINAL

## 0. 발행 정보

- 발행일: 2026-12-16 (KST)
- Product: HDAI / HD2AI B0.1 S05 RC2
- Owner: Human PO
- Assignee: Codex (Engineering Closure)
- Execution: Autonomous / Supervisor Lean Policy v1.1 / 단일 작업 오더
- Baseline: `b01-s05-native-uat-hf03-qa1`
- Target: `b01-s05-native-uat-hf03-qa2` (제품 수정이 필요한 경우에 한해 단일 후보)
- Development branch: `fix/b01-s05-agentic-uat-hf03`
- Authority: 코드 수정, 회귀 검증, 후보 패키징 및 SSoT 갱신. Main 병합, RC2 승격, Production 배포 및 S05 최종 승인 금지.

## 1. Mission

HF03 QA1의 Engineering Conditional Accept를 인수한다. 신규 정적 리뷰 F01~F06과 추가 검증 Q07~Q13을 하나의 마감 패치로 종결한다.

Codex가 직접 후보 diff를 검토하고 결함을 재현·수정·검증한다. 이미 작성된 Muse HF03 Delta QA 또는 QA5 독립 감사 결과가 있으면 먼저 흡수한다. 수신되지 않았다면 그 사실과 H11의 미해결 범위를 명시하고 본 오더의 기술 검증을 진행한다. 독립 QA를 수행한 것으로 표시하지 않는다.

목표는 기존 엔진 보존, 확정 결함 교정, 실기 UAT 준비다. 추가 플랫폼 개편이나 광범위한 리팩토링은 금지한다.

## 2. Baseline pin 및 인수

| Repository | QA1 고정 SHA |
|---|---|
| HyangDan2/AGPilot0005 (AGCore) | f3783ad8a0342a09314aaeab275324e0fafff38b |
| HyangDan2/AGPilot0011 (FE) | 8f897ed3f1081638d088d46ebcdaaf3af5f8be95 |
| HyangDan2/AGPilot0017 (Desktop) | 6fcf34d852ad44ac1a2e385258f43aa29be92a45 |
| HyangDan2/AGPilot0006 (AGTools) | 33561cd897ad87b6172cea2a35cbdd754cc6103c |
| HyangDan2/AGPilot0010 (Gateway) | 31b9de901a7ddb31392923a7e2dec0eef1c8f046 |
| HyangDan2/CDXPilot0007 (DTA) | ed8dfdc880b9818fadd744ee0b49c5afca055a3d |
| HyangDan2/Research-Hub (SSoT) | d1c55e38661e4358af35f0cb0bf7b5ac2aef7e0f |

- [Release](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf03-qa1)
- [HF03 Closure / Findings / Pins / Manifest / Metrics / UAT](https://github.com/HyangDan2/Research-Hub/tree/d1c55e38661e4358af35f0cb0bf7b5ac2aef7e0f/reports/b01-s05/hf03)
- 인수 시 원격 ref, 작업트리 및 후보 artifact를 확인한다. 예상 밖 변경은 덮어쓰거나 리셋하지 않는다. 기준 SHA가 다르면 후보와 실제 작업 HEAD를 별도로 기록하고 차이를 검토한다.
- QA1~기존 QA 후보 보존. 이전 후보 tag, asset, 체크섬 수정 금지.
- Gateway, DTA, AGTools, MCPilot, inference engine은 원칙적으로 pin 유지. 원인 분리 결과 변경이 불가피하면 PO 승인 없이는 범위 확대하지 않는다.

## 3. 실행 순서 및 처리 기준

### Phase A — Delta triage

- QA1의 HF03 변경분과 본 오더 F01~F06, Q07~Q13을 조사한다.
- 최신 Muse QA5/HF03 보고서가 존재하는지 확인하고 신규 발견사항을 중복 제거하여 등록한다.
- 각 건에 CONFIRMED / NOT A DEFECT / NOT REPRODUCED / BLOCKED / NOT RUN을 기록하고 근거(파일·라인, 입력·출력, trace)를 남긴다.
- P1은 필수 처리 대상이며 P2는 실증된 결함만 국소 교정한다. 명백한 코드 계약 위반은 최소 재현 테스트를 작성한다. P0/P1 잔존 상태에서 최종 PASS 선언 금지.
- 재현이 끝난 항목은 별도 PO 중간승인 없이 국소 패치를 진행한다. 범위 변경 또는 돌이킬 수 없는 조치만 escalate한다.

### Phase B — 단일 통합 수정

| ID | Priority | Required correction / acceptance |
|---|---|---|
| F01 | P1 | 승인 POST와 timeout 후 GET 상태 재조회 전체에 절대 Deadline 및 취소 전달 적용. live/restored 카드 공통 경로에서 서버 지연, 응답 유실, 둘 다 정지, 사용자 취소를 검증. 서버 처리가 확인되지 않으면 UNKNOWN/확인 불가로 보고하며 자동 재승인·재전송 금지. 단순 run status 추정이 아니라 해당 approval ID와 실제 decision의 권위 있는 증적으로 결론을 낸다. |
| F02 | P2 | commands catalogue와 실제 실행의 Workspace Scope/Rules 및 approval metadata 정합성 확인. 동일한 권위 계약을 사용한다. 턴별 provider context budget, discovery/loaded schema 또는 개별 모델의 노출 수와 UI 숫자의 강제 일치 작업 금지. 의도된 차이는 이유를 명시한다. |
| F03 | P1/P2 | `handler.kind` 및 target 기반 지원 계약을 따르도록 한다. 서버 available인데 FE 미지원인 실제 명령을 모두 특정하고 해당 사용자 노출 결함은 P1로 교정(지원하거나 정확한 미지원 사유). `tool.name === 'workflow'` 이름 분기는 P2로 합리적으로 제거. 직접 타이핑/Enter, Slash 선택, + 메뉴, alias, 미지원·비가용을 각각 검증. 문자열별 또 다른 하드코딩 목록 금지. |
| F04 | P2 (실제 불일치 시 상향) | Skill 카탈로그의 기존 실제 checksum/revision을 소비할 수 있는지 확인. 서버가 해당 값을 제공하면 FE의 가짜 content_hash/revision=0 대신 사용한다. 제공하지 않으면 기존 activation/run 시점 검증 및 동일 version의 내용 변경 처리 확인. 새 관리 시스템 도입이나 대규모 스키마 변경 금지. Global과 Workspace 동일 이름 충돌도 확인. |
| F05 | P1 | 저장 주장과 검증된 write 결과를 정규화한 Workspace 상대경로/안정적 file identity로 비교. folderA/report.md vs folderB/report.md, 분리된 두 파일, 경로 없는 이름, 쓰기 결과에 이름 없음, 다중 주장, 실제 성공 및 부정문 검증. 모호하면 확인 불가로 표시하고 특정 경로의 성공 증거로 임의 인정하지 않는다. 권한 경계 유지; 기존 Delivery Gate를 우회하지 않는다. |
| F06 | P1 | caller_catalogue()의 광범위한 예외 삼킴 교정. 정상 0건, 부분 동기화/목록 오류, 전체 조회 실패를 구조화 상태/오류로 구분. 세부 내부 예외/비밀 정보 노출 금지. FE에서 실패 상태·재시도 및 오래된 다른 Workspace 카탈로그 미사용, 무한 Loading 방지. 빈 정상 응답도 무한 Loading 금지. |

주요 위치: AGCore `app/api/commands.py`, `app/workflow/omni.py`, `app/runtime/truthfulness.py`, `app/library/managed_authoring.py`; FE `hd2ai-shared/agentClient.ts`, `hd2ai-beta/src/App.tsx`, `workspace/composerSelection.ts`, `workspace/ComposerPlusMenu.tsx`.

### Phase C — 제품 및 패키지 Delta 검증

| ID | 검증 | Acceptance |
|---|---|---|
| Q07 | Windows FE 실제 포함 | QA3 HDAI.exe 재사용 시 boot→shell→외부 frontend dist 계약과 QA2 FE 빌드/아카이브 내부 해시 대조. Native 코드 변경 시 새 binary provenance 확보. Windows GUI 실행 없이 실기 PASS 선언 금지. |
| Q08 | AGTools 배포 회귀 | Desktop 동적 loopback 포트, 기존 Server 고정 포트, 관리자 지정 URL, 실제 사용되는 Docker 설정/지원 환경별 의존 서비스 주소를 검증. 배포 계약상 지원되는 설정에서 동기화 정상. 관리자가 명시한 주소 보존. 지원하지 않는 환경을 신규 개발하지 않고 명시적으로 NOT RUN/BLOCKED. |
| Q09 | Archive Sync | 기존 QA1 이전 세션 열기/이어 말하기, transcript/ID 보존, 409 backfill, 신규 세션, Workspace/non-workspace. fixture 증적과 실제 Live 응답을 분리. |
| Q10 | 첨부 통합 | 단일 첨부 진입점, 추가·활성화·미리보기·삭제, 일반 대화 document.search/get_outline/read_chunk 정상 경로. Workspace에 따른 권한 및 잘못된 문서 참조 차단. |
| Q11 | Activation Preview | 승인 미리보기의 파일별 이름·사이즈·SHA256 및 생략 명시. 800자 초과, 참조 파일 추가/삭제/변경, 체크섬 불일치, 승인 이후 변경을 확인한다. 미리보기 및 binding은 동일 snapshot을 검증하고 불일치·미확인 시 fail-closed (실제 미활성화 상태 포함). |
| Q12 | QA5/H11 | Muse QA5 발견사항 수신 시 항목별 해결 여부를 교차 검증. F01 evidence restore, F02 discovery & provider budget, F03 approval revision나 reference file 변경 잔여 위험 포함. 미수신이면 H11을 명시적 UNVERIFIED로 남겨 final acceptance 조건에 반영. |
| Q13 | workspace.read_file 중복 호출 | 실제 tool trace(호출 ID, 파일 ID/revision, range/cursor, retry reason)로 의미 있는 동일 조회인지 구분. pagination, revision 변경, recoverable failure에 필요한 read는 유지. 불필요 중복을 재현했을 때만 국소 교정. trace가 없으면 NOT MEASURED. blanket caching/무조건 de-dup 금지. |

- 기존 U01~U11, H01~H11 보호. 특히 persona 주입 및 사용자 설정 보존, Gateway route persona 충돌 여부를 기록한다. 설정 정리가 필요한 경우 PO에 정확한 설정 안내만 제시하며 무단 변경 금지.
- 실제 Provider 호출용 키·비용 승인 없이 외부 호출 금지. 요청 포착 및 fixture는 engineering contract 증거로만 인정.
- 기존 known test debt는 QA1의 정확한 test ID fingerprint와 비교. 건수만 같다고 회귀 없음으로 결론 내지 않는다. 신규 실패 0, 필수 변경분 테스트 모두 PASS를 요구한다. 기존 실패의 삭제·skip·완화 금지.
- 최소 검증: HF03 29건, CLOSE-03/04 및 HF02 필수 suite, 변경 영역 회귀, FE typecheck, build, macOS package smoke/product E2E 및 Server auth/health 포함. 접근 불가 플랫폼은 별도 NOT RUN/BLOCKED로 기록. Full suite는 변경 범위의 필요성과 baseline 비교 비용에 따라 1회 실행하며 중복 재실행 금지.

### Phase D — 단일 후보, SSoT 및 종료

- 제품 수정이 존재하고 필수 gate를 통과한 경우에만 Desktop assembly를 갱신하여 `b01-s05-native-uat-hf03-qa2` 단일 prerelease를 생성한다. 코드 수정 없이 검증만 완료하면 QA1을 유지하고 보고서만 갱신한다.
- 기존 후보 tag/asset은 보존. Main merge/RC2 promotion/production/deletion 금지. 무한 패키지 재빌드·새 QA 후보 증식 금지.
- Research-Hub의 현재 HF03 보고서 경로에 새 마감 증적을 추가하고 기존 QA1 보고서 및 체크섬을 덮어쓰지 않는다.
- 후보 full SHA, artifact 목록, SHA256SUMS, component-pins, manifest, Windows binary provenance, 변경된 코드와 테스트 결과, 기존 대비 신규 실패 목록을 일치시킨다.
- 과거 Muse 독립 QA 결과는 보존한다. 이번 Codex 결과는 Engineering Self-Audit이다. 독립 QA가 필요한 경우 변경분만 대상으로 하며 전체 감사 반복은 금지.

## 4. Gate 및 완료 선언

| Gate | 통과 기준 |
|---|---|
| A | 후보 Pin 일치, QA1~HF03 diff 및 F/Q disposition 전량 등록 |
| B | 확인된 P0/P1 전량 해결, P2 범위 한정, 승인·권한·SSoT 회귀 없음 |
| C | 신규 실패 0, 필수 검증 PASS, 환경상 미실행은 정확히 분리 |
| D | 단일 후보 및 provenance·핀·해시 일치, 남은 조건 및 PO UAT 체크리스트 제공 |

Engineering closure 판정: PASS(기술 증적 완결) / CONDITIONAL ACCEPT(실기·독립 QA 등 명시적 잔여 조건) / BLOCKED(확정 P0/P1 미해결 또는 필수 게이트 실패). 실기 미실행을 최종 제품 PASS로 표기하지 않는다.

Human PO Windows/Live UAT와 S05 Formal Acceptance는 본 오더에서 하지 않는다. 완료 후 다음 액션은 하나만 보고한다: 독립 Delta 확인이 남아 있으면 그 확인 요청, 이미 충족되었으면 Human PO UAT 요청.

## 5. 완료 보고 양식

1. Engineering verdict / baseline / final candidate / exact pins
2. F01~F06 및 Q07~Q13 disposition, 증적 링크, 잔여 리스크
3. 테스트 Before→After, 실제 실행과 NOT RUN 구분
4. 릴리스·SSoT·패키지 해시 링크 (생성한 경우)
5. PO Next Action 1개

보고는 짧고 증거 중심으로 한다. 허용되지 않은 진행 가지를 만들지 말고 기존 시스템의 국소 교정으로 S05 마감에 집중한다.
