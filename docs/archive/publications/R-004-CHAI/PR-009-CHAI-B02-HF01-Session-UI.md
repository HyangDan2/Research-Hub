# PR-009 — CHAI B0.2 HF01: 세션 복원·UI 정밀화 (Session Recovery & UI Refinement)

- 날짜: 2026-12-10 · 브랜치 **beta** · 기준선 `d7a08c5` (B0.2 rc.1에서 PO UAT FAIL)
- 제품 버전: **0.2.0** · 릴리스 라인: 별도 Draft **`v0.2.0-rc.2`** (rc.1 `476160451`·B0.1 `474698578` 보존)
- 성격: **결함 교정·회귀 검증** — Intelligence Score 산출 아님
- macOS DMG: **DEFERRED** — PO UAT 후 Mac 로컬 빌드 (FAIL 아님)

## 1. 교정 대상

PO UAT에서 FAIL로 지적된 세션 복원 P0와 UI 정밀화 항목을 기준선 `d7a08c5`에서 재현하고 고쳤다.
새 기능·엔진 재설계는 없고, 기존 Workspace·Agent 동작은 그대로 둔다.

| 항목 | 교정 |
|---|---|
| A01 세션 500 | provider가 제거된 세션의 `GET /v1/threads/{id}`가 `UnknownProvider`로 500이던 문제. 복원 그래프를 요청 → 세션 meta → 활성 → 첫 ready provider 순으로 폴백(없을 때만 503), 상태 읽기 실패는 422+원인 표면화. 빈 대화 대체 없음 |
| A02 복원·전환 | 클릭 즉시 로딩, 마지막 클릭 우선(seq guard), 이전 응답이 덮어쓰지 않음, 표시 대화·활성 행·저장 ID 일치, B0.1 미바인딩 복원, 승인 대기 카드 waiting 표시, 재시작 복원 |
| A02 실행 중 | 전송 직후 `run.start` 전 구간까지 전환 차단. 새 run 시작 시 이전 `completed` 제거, `run.end` 없는 종료는 `incomplete` |
| A03 보존 | `sessions.sqlite3.b0.1-backup` 1회 생성 + 행 수 검증. 백업 7열/1행, 라이브 8열/19행, `b01-thread` workspace NULL 유지 |
| B 컴포저 | `[첨부][입력][전송/중단]` 단일 1행, 자동확장 8행 내부 스크롤, Enter/Shift+Enter, 한글 IME Enter 미전송(`isComposing`·keyCode 229), 첨부 칩, 전송/중단 동일 좌표 |
| C 테마 | HDAI 토큰만 사용. 라이트/다크 사용자 말풍선·placeholder·disabled·도구/코드/표·승인 실측 AA 통과(placeholder 4.4 → 4.88 교정) |
| D 도구 UX | 승인 컨트롤은 트레이 1곳, running/complete/error/waiting 구분, 완료 기본 접힘, 2,000자 미리보기+전체/다운로드(원문 동일), JSON/Text/Markdown |
| E 탐색기 | 워크스페이스→세션→파일 계층, 범위 필터, 1행·불릿 없음·최신순, 기본 10+더 보기, ID/턴/provider는 툴팁 |
| F 레이아웃 | 데스크톱 좌/중/우, 우측 미리보기 기본 닫힘, 모바일 상단바+드로어(하단 떠 있는 버튼 없음), 컴포저 가림/가로 넘침 0, 설정 고정 푸터 |

## 2. 검증 (Linux, 실제 번들·실제 폴더·실제 호스트)

| 스위트 | 범위 | 결과 |
|---|---|---|
| HF01 통합 UI | A01/A02/A03, B, C, D01/D02, E, F — Playwright 148 checks | **148/148 PASS** |
| 500 회귀 | 제거 provider 세션 GET: 기준선 500 vs 교정 200 | PASS |
| 마이그레이션 | B0.1 백업 7열/1행, 라이브 8열/19행, 미바인딩 유지 | PASS |

- 5xx 0 · uncaught pageerror 0 · console error 0(파비콘 제외).
- 대비 실측: 라이트 사용자 14.84·어시스턴트 16.46·선택/도구 15.57·코드 15.98·표 16.46·placeholder 4.88·disabled 4.83,
  다크 사용자 10.35·어시스턴트 17.16·도구 14.46·코드 17.65·표 17.16·placeholder 6.18·disabled 7.09,
  승인 라이트 16.17 / 다크 15.16 (WCAG AA 4.5:1).
- 도구 결과: 3,127자 원문을 2,000자 미리보기 후 전체 보기/다운로드와 byte 동일하게 비교.
- 환경: Linux x86_64 컨테이너 · Python 3.12.16 · Node 22.23.2 · Chromium 152 · mock OpenAI wire.

원본: EV-018(500 before/after), EV-019(148/148 results), EV-020–EV-025(실제 화면).

## 3. 한계

- 모델은 mock OpenAI wire다. 실제 provider 품질·지연·툴콜 편차는 이 검증에 포함되지 않는다(live NOT-RUN).
- 실제 Windows 10/11 실기 UX(다중 모니터·고DPI·드래그 감각)는 PO UAT 범위다.
- macOS DMG는 DEFERRED.
- Markdown 미리보기는 원문 텍스트다(별도 렌더러를 들이지 않아 XSS 표면을 늘리지 않는 선택).

## 4. Windows 빌드·릴리스

HF01은 rc.1 자산을 건드리지 않고 별도 draft `v0.2.0-rc.2`에 올린다. 기존 GitHub Actions
(`windows-latest` 1개)만 사용하고 macOS Actions·유료 Runner는 만들지 않는다. publish·main 병합은
PO UAT 승인 전 금지한다.

| 항목 | 결과 |
|---|---|
| Run | `48481426538` — attempt 1, `push`, success · build `cbbd344` |
| 스모크 | **PASS** — W01–W11(W01B 포함). W03은 HF01 사이드바/설정/컴포저 렌더 확인 |
| 경로 스캔 | 차단 0 · 정보성 22(CI 러너 프로필 경로만) |
| Draft | `v0.2.0-rc.2` id `476231251`, 자산 11종, **미게시** |
| 보존 | rc.1 `476160451`·B0.1 `474698578` draft/자산 그대로 |
| macOS DMG | **DEFERRED** (FAIL 아님) |

첫 rc.2 시도(`48479922694`)는 W03이 HF01에서 제거된 `status-panel`/`settings-open` 셀렉터를 기다려
FAIL이었다. 렌더 체크를 `sidebar`·`open-settings`·`composer`로 바꾼 뒤(`cbbd344`) 재실행해 PASS했다.
자산 sha256과 스모크 상세는 EV-026에 있다.

## 5. 지능 결과와의 관계

이번 WO는 결함 교정·UI 정밀화다. Phase 3 지능 결과(E-001·BR-001)의 10개 카테고리 측정치와
Intelligence Score 표기는 바꾸지 않는다. 148/148은 기능·회귀 체크 수이지 지능 점수가 아니다.
