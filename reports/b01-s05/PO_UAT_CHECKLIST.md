# PO UAT Checklist — `b01-s05-native-uat-hf02-qa5`

- **Candidate**: `b01-s05-native-uat-hf02-qa5` (Prerelease; QA1~QA4 불변 보존)
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (SHA-256 `da9f5710f13532ab86b466de2dd4159d65ce3bbc865017e90bffff36caa205e7`)
- **Windows `HDAI.exe`**: QA3 Binary 재사용 (`9a9ed274…a693`, Native IPC 불변)
- **QA4 대비 변경**: AGCore만 (F01 Evidence 복원, F02 Provider 계약, F03 활성화 승인 무결성). 아래 QA4 항목 A(G01~G11)는 그대로 유효하며 qa5 패키지로 수행. 추가 항목:

- [ ] **G12 — 활성화 승인 전체 내용 표시 (F03)**: 참조 파일(`references/…`)이 있는 Skill을 Agent에게 만들고 활성화하도록 요청 → 활성화 Card에 SKILL.md와 **모든 참조 파일** 내용이 표시됨 → 승인 → 사용 가능.
- [ ] **G13 — 승인 대기 중 변경 (F03)**: 활성화 Card가 떠 있는 동안 해당 Skill 폴더의 참조 파일을 직접 수정/추가 → 승인 → **활성화되지 않고**, Agent가 바뀐 내용으로 새 활성화 승인 Card를 다시 띄움.
- [ ] **G14 — 소형 컨텍스트 Provider (F02)**: 입력 한도가 작은 Provider에서 도구가 많은 상태로 질문 → 탐색(Discovery)으로 도구를 찾아 사용하거나, 한도를 맞출 수 없으면 "provider input contract … not sent" 진단으로 종료 (한도 초과 요청 오류가 Provider에서 나오지 않음).

---

## 이전 Checklist (`qa4`)

## PO UAT Checklist — `b01-s05-native-uat-hf02-qa4`

- **Candidate**: `b01-s05-native-uat-hf02-qa4` (Prerelease; QA1/QA2/QA3 불변 보존)
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (SHA-256 `ecbc5513d74df4d087f43215f5b0244313a4ae8c6de6448a804cf7037e6da1eb`)
- **Windows `HDAI.exe`**: QA3 Binary 재사용 — 8,398,848 B, SHA-256 `9a9ed274c5b6083ad669e90ac31643f28f7c50d37a13ef5c50375dc68888a693` (Native IPC 불변; 신규 FE·AGCore는 패키지 `app/components/`에 포함)
- **사전 조건**: 기존 사용자 데이터는 그대로 사용 가능 (초기화·Migration 없음; Tool Policy는 `project.item_activate` 추가만). 실 Provider는 폐쇄망 승인 범위 내에서 사용.
- **변경**: QA3의 "Skill Manager에서 수동 활성화" 단계는 제거됨 — Agent가 별도 승인 후 직접 활성화한다.

## A. 필수 Windows GUI / Live Provider Gates

- [ ] **G01 — Native IPC 보존**: 폴더 선택(한글·공백 경로)과 파일 첨부(단일·복수)가 QA3와 같이 동작하고 `not allowed by ACL` 오류가 없음.
- [ ] **G02 — SSE 승인 Card**: Workspace에서 "`notes/hello.md`에 Hello 작성" 요청 → **Composer 위 승인 Card** 표시 (작업·대상 경로·미리보기). "서버에서 보낸 승인 요청을 확인할 수 없습니다" 오류 없음. 승인 전 디스크 0 Write → 승인 → 파일 생성 → 같은 Run이 이어서 완료.
- [ ] **G03 — 거부·만료·재접속**: (a) **거부** → 0 Write, 같은 Thread 다음 요청 정상. (b) Card 대기 중 **F5/세션 전환** → Card가 복원되고 승인 시 정상 저장. (c) 승인 클릭 후 네트워크 끊김/재연결 → 파일이 **한 번만** 저장됨.
- [ ] **G04 — 대형 결과 Evidence**: 큰 문서(수백 KB 첨부 또는 Workspace 파일)를 "전체를 읽고 요약" 요청 → `system.evidence_restore`가 같은 범위를 반복하지 않고 완료.
- [ ] **G05 — Direct Tool Exposure**: Workspace 미연결 새 대화에서 Run Progress의 도구 노출 표시가 **Direct**이고, 사용 가능한 AGTools/MCP 도구(문서·Web 등)를 탐색 없이 바로 사용. Workspace 연결 시 공통 도구는 동일하고 `workspace.*`/`project.*`만 추가.
- [ ] **G06 — Non-workspace 첨부**: Workspace 없이 파일 첨부 후 요약 → 정상, 이어지는 질문에서도 첨부 내용 사용.
- [ ] **G07~G08 — Skill 자율 작성·활성화·재사용 (수동 조작 없음)**:
  1. Workspace에서 "`Hello!`라고 입력하면 `Yay!`라고 응답하는 Skill을 만들어서 바로 쓸 수 있게 해 줘."
  2. 저장 승인 Card → 승인 → Draft 저장.
  3. **별도 활성화 승인 Card**(활성화될 내용 표시) → 승인. Skill Manager를 직접 열 필요 없음.
  4. 새 Session과 앱 재시작 후 `Hello!` → `Yay!`.
  5. 활성화 Card를 **거부**하면 Skill은 비활성 Draft로 남음.
- [ ] **G09 — Memory / Workflow**: "이 Workspace에서 보고서는 항상 한국어로 쓴다고 기억해 줘", "매일 점검 Workflow 초안을 만들어 줘" → 각각 승인 후 저장, 재시작 후 유지. Workspace 미연결 시에는 저장 불가 사유와 연결 안내.
- [ ] **G10 — 색인 중 사용**: 파일 수천 개 폴더 연결 → **즉시 연결**되고 Chip에 "파일 탐색 중 — n/N개 등록" 표시. 탐색 중에도 채팅 전송, 특정 파일 읽기 요청, 파일 저장(승인)이 지연 없이 동작. 완료 시 "완료 — 색인 N/N".
- [ ] **G11 — 성능 체감**: 로컬 폴더 연결 응답 1초 이내 (100 / 1,000 / 10,000 파일 중 가능 규모). 소수 파일 수정 후 해당 파일만 재색인. 가능하면 네트워크 드라이브도 연결해 앱이 멈추지 않는지 확인.
- [ ] **G12 — FIX-06 Recovery**: 일반 작업 중 갑작스러운 "실행 제약 조건에 의해 중단되었습니다" 없음; 잘못된 인자 후 Agent가 스스로 교정.
- [ ] **G13 — HF01 보존**: DTA Settings, Model Readiness 새로고침, Queue, Canonical Termination, Clarification, Output Format 검증, Server Web Host `/admin/hd2ai-beta/`.
- [ ] **G14 — 연결 해제 안전성**: 탐색 중 Workspace 닫기/연결 해제 → 오류 없이 중단, 다시 열면 탐색이 다시 실행되어 완료됨 (기존 등록분 유지).

## B. 판정 기록

| 항목 | PO 결과 | 비고 |
|---|---|---|
| Windows GUI (G01~G03, G06, G10, G13, G14) | | |
| Live Provider (G02, G04, G05, G07~G09, G12) | | |
| 성능 (G11) | | Windows NTFS / 네트워크 드라이브 |
| Deferrable 이연 승인 (OS Event Watcher, Scan Cursor Resume, Throughput 최적화) | | 서면 승인 필요 |

Main Merge / Production Deployment: **HOLD** (본 Checklist 완료 및 PO 결정 이후).

---

## 이전 Checklist (`qa3`)

## PO UAT Checklist — `b01-s05-native-uat-hf02-qa3`

- **Candidate**: `b01-s05-native-uat-hf02-qa3`
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (`SHA-256: a38753e8964d06f071332ba77cc34ca5a63074d7ce02a99b45a14e122633a18e`)
- **Compiled Windows `HDAI.exe`**: `8,398,848` bytes, `SHA-256: 9a9ed274c5b6083ad669e90ac31643f28f7c50d37a13ef5c50375dc68888a693` (built on `windows-latest` Run `49527088149` with Tauri v2 `AppManifest` + 10 `allow-hdai-*` ACL permissions)

### A. CLOSE-02 + FIX-06 Mandatory Windows UAT Gates

- [ ] **G01 — Native Folder Picker (Tauri v2 ACL)**: Launch `HDAI.exe`, open Workspace Folder dialog, pick a local folder (Korean/space path) -> confirm **NO `not allowed by ACL` error** and writable workspace binding succeeds.
- [ ] **G02 — Native File Attachment (1 MiB Chunked, Zero Base64)**: Attach single & multiple files via Native Picker -> confirm upload succeeds and Agent reads content.
- [ ] **G03 — Enterprise Write Approval Card Above Composer**: Ask Agent to create/edit a workspace file -> confirm **Approval Card appears pinned directly above Composer** with operation, target path, and structured preview; 0 disk writes before approval; approve -> file written.
- [ ] **G04 — Non-workspace Attachment Read**: Without connecting a workspace, attach a file and ask Agent to summarize -> confirm Session Attachment reader works cleanly.
- [ ] **G06 — Constraint Diagnostics & Argument Recovery**: Confirm no sudden generic `"실행 제약 조건에 의해 중단되었습니다."` on normal tasks; if a hard limit triggers, accurate reason is displayed.
- [ ] **G07 ~ G09 — `Hello! -> Yay!` Skill E2E**:
  1. In a Workspace, ask: `"Hello!라고 입력하면 Yay!라고 응답하는 Skill을 만들어 줘."`
  2. Approve Draft save in the Composer-pinned Approval Card -> verify Draft saved (stays **inactive**).
  3. Open Skill Manager (opaque Light/Dark modal) -> separately **Activate** the Skill.
  4. Start a new Session (and again after app restart), select the Skill, send `Hello!` -> confirm `Yay!`.
- [ ] **G10 — Approval Refresh / Reconnect**: While an Approval Card is pending, press F5 / reload -> confirm the Approval Card restores above Composer from Backend state and Approve/Reject still works.
- [ ] **G11 — Approval Reject / Cancel**: Click **거부** -> confirm 0 files written and next prompt in the same thread works normally.
- [ ] **G12 — Multiple Writes**: Ask Agent to create 2 files -> confirm each write requires its own individual approval.
- [ ] **G13 — Managed Memory / Workflow Save**: Confirm Memory & Workflow Draft saves require approval and persist cleanly.
- [ ] **G14 — HF01 Preservation**: DTA Settings window, Model Readiness refresh, Queue, Canonical Termination, Clarification, Output Format Verification, Server Web Host (`/admin/hd2ai-beta/`).
