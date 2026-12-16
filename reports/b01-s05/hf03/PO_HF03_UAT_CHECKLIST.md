# PO UAT Checklist — `b01-s05-native-uat-hf03-qa1`

- **Candidate**: `b01-s05-native-uat-hf03-qa1` (Prerelease; QA1~QA5 불변 보존). **Muse HF03 Delta QA 완료 후** 수행.
- **Primary Package**: `HDAI-B0.1-win-x64.zip` (SHA-256 `5c251801e7edd43bbd234d1c5182baecc14cdac3176334c4137e0720a53d93f6`)
- **Windows `HDAI.exe`**: QA3 Binary 재사용 (`9a9ed274…a693`, Native IPC 불변). HF03 Frontend·AGCore는 패키지 `app/components/`에 포함.
- **설치**: 기존과 동일 — zip 해제 후 `HDAI.exe` 실행(또는 `HDAI-Start`). 기존 사용자 데이터 그대로 사용 가능(초기화 없음). Tool Policy는 관리형 admin-full에 `web.fetch`, `docx.to_markdown`, `docx.from_markdown` 추가만(사용자가 뺀 도구는 유지). Persona는 구 기본값(향단이)을 그대로 쓰던 경우에만 새 기본값으로 바뀜.
- **실 Provider**: 폐쇄망 승인 범위 내에서만. 이번 후보 Engineering 검증에서 외부 Provider 호출 0건.
- QA5 Checklist(G01~G14)는 유효하며 qa1 패키지로 수행. HF03 추가 항목:

## A. 도구·명령 (U03/U11/H01/H06)
- [ ] **P01 — 일반 대화 도구**: Workspace 없이 `+` → 도구, 그리고 `/` 입력 → `/web`, `/fetch`, `/doc`, `/rag`, `/skills`, `/workflows` 등이 표시. `/verify`·`/learn`은 "Workspace를 연결한 대화에서 사용할 수 있습니다"로 비활성, `/canvas`는 "이 설치에서 해당 기능이 꺼져 있습니다"로 비활성.
- [ ] **P02 — AGTools 도구 실제 사용**: 일반 대화에서 첨부 문서 요약 요청 → `document.search`/`document.get_outline` 사용(U09 회귀 없음). URL을 주고 요약 요청 → `web.fetch` 사용.
- [ ] **P03 — `/tools`, `/help`**: 서버 목록과 같은 도구·사유가 표시. 일반 질문 중 "도구"라는 단어만으로는 도움말로 가로채지 않음.

## B. Skill / Workflow / 첨부 / Manager (U01/U02/U04/U05/U06/U07)
- [ ] **P04 — Global 목록**: Workspace 없이 `+` → 워크플로·스킬에 "Global 라이브러리" 항목 표시. Workspace 연결 시 "이 Workspace" 그룹 추가.
- [ ] **P05 — Agent 작성 후 즉시 반영**: Agent에게 Skill 작성·저장·활성화 요청(각 승인) → 새로고침 없이 `+` → 스킬과 `/skills`에 표시 → 새 대화에서 사용.
- [ ] **P06 — 로딩 실패 회복**: (AGCore 일시 중지 등으로) 목록 로드 실패 시 무한 로딩 없이 오류와 "다시 시도" 표시, 복구 후 재시도 성공.
- [ ] **P07 — 첨부 단일 진입**: `+` 메뉴에 "첨부 파일" 하나만. Windows 파일 선택 대화상자, 복수 첨부, 새 대화 첨부, 대화 전환 후 첨부 소유·삭제 정상.
- [ ] **P08 — Manager 레이아웃**: 스킬·워크플로 관리 창(창 너비 최소/최대, 3개 테마)에서 한글 라벨·버튼이 글자 단위로 끊기지 않음.

## C. 맥락·Persona·승인 (H02/H03/H04/H05/H10/U08/H11)
- [ ] **P09 — Persona**: 설정의 기본 Persona가 WO 지정 문구. 사용자 Persona(예: "항상 존댓말로 세 줄 요약")를 저장하면 실제 답변에 반영. 안전·승인 규칙은 Persona로 바뀌지 않음.
- [ ] **P10 — 짧은 동의**: 긴 문서 읽기 중 Agent가 "이어서 읽을까요?"라고 제안 → "ㅇㅇ" → 이어 읽기. 제안이 없던 답변 뒤 "ㅇㅇ"는 강제 도구 호출 없이 대화로 응답.
- [ ] **P11 — 긴 대화 맥락(Archive)**: 30턴 이상 대화 후 초반 내용 질문 → 맥락 유지. 앱 재시작 후에도 유지.
- [ ] **P12 — `/web` 원문 보존**: `/web 오늘 환율` 입력 시 모델이 원래 요청으로 판단(강제 문구 없음), 실제 검색 수행.
- [ ] **P13 — 승인 카드 멈춤 없음**: Skill 활성화 승인 클릭 → 카드가 "처리 중"에 머무르지 않고 완료/오류로 정리. 네트워크 끊김 시 20초 내 상태 정산, 재클릭으로 중복 실행되지 않음. 앱 재시작 후 복원된 카드도 실제 상태 표시.
- [ ] **P14 — 활성화 미리보기**: 참조 파일이 여러 개인 Skill 활성화 Card에 파일별 이름·크기·sha256 목록, 길이 제한 생략 시 생략 크기 표시. 승인 대기 중 파일 변경 → "이 승인으로는 활성화되지 않습니다".
- [ ] **P15 — 저장 주장 정확성**: Agent가 "a.md와 b.md를 저장했습니다"라고 말했는데 하나만 저장된 경우 경고(미검증 대상 표시).

## D. 잔여 판정
- [ ] **P16 — Gateway route persona**: 사용 중인 Gateway route에 별도 persona가 설정되어 있으면 사용자 Persona보다 앞에 붙음. 유지/비우기(설정 변경) 판단.
- [ ] **P17 — U10 중복 읽기**: 같은 파일 요약 요청에서 `workspace.read_file`이 같은 범위로 반복 호출되는지 관찰(Trace 첨부).
- [ ] **P18 — Live Provider / 소형 컨텍스트 Provider**: QA5 G14와 함께 실제 Provider에서 도구 사용·오류 메시지 확인.
