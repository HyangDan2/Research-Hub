# HD2Lab Research Hub — QA Report

- **대상**: `HDAI · CHAI · MicroAgent 진행현황판 & 문서함` (Research Hub R2.0.0)
- **브랜치**: `feat/progress-board-and-docs`
- **빌드**: `npm run build` → `dist/`를 GitHub Pages 하위 경로 `/Research-Hub/`에서 그대로 서빙
- **실행 명령**: `node scripts/qa-browser.mjs --shots=qa-shots --json=docs/qa/r100/results.json --md=docs/qa/r100/summary.md`
- **결과**: **14 / 14 PASS**, 콘솔 오류 0, 실패 요청 0, 스크린샷 14장
- **기록**: `docs/qa/r100/results.json`, `docs/qa/r100/summary.md`

## 1. 실행 매트릭스

| 항목 | 내용 |
| --- | --- |
| 뷰포트 | 1440×900, 1920×1080, 390×844 (3개) |
| 테마 | Light (Soft Iris) / Dark (Navy & Lavender) — `localStorage['hd2-theme']` 사전 주입 |
| 화면 | 진행현황판 `#/`, 문서함 `#/docs/:docId` (overview · hdai · chai · microagent) |
| 서빙 | `scripts/qa-browser.mjs`가 `dist/`를 `http://127.0.0.1:<port>/Research-Hub/`로 서빙 |

## 2. 검사 항목

| ID | 내용 | 결과 |
| --- | --- | --- |
| BOARD-01 | 진행현황판 렌더링 — 카드 3장, 통합 현황표 3행·5열, 마일스톤 8건, 상단 탭 2개 | PASS |
| BOARD-02 | 데스크톱(1440·1920, Light/Dark) 카드 3열 배치, 가로 넘침·텍스트 잘림·공유 버튼 가림 0 | PASS |
| BOARD-03 | 모바일 390 — 카드 1열 스택, 현황표 카드형 전환, 햄버거 메뉴, 가로 넘침 0 | PASS |
| DOCS-01 | 문서함 데스크톱 — 좌측 문서 목록(4분류·5편) · 전체 폭 본문(1440에서 약 880px, 1920에서 약 1350px) · 우측 목차 · `keep-all` 줄바꿈 | PASS |
| DOCS-02 | 문서 선택 — 사이드바 전환, 이전/다음 문서, 없는 문서 안내 | PASS |
| DOCS-03 | 체크리스트 블록 흐름(항목 높이 ≥ 20px, 비활성 체크박스), 표 `.table-wrap` 가로 스크롤, 코드 복사 버튼, 목차 스크롤 이동 | PASS |
| DOCS-04 | 문서함 모바일 390 — 사이드바·목차 숨김, 제목이 상단에 바로 보임, 서랍에서 문서·목차 선택 | PASS |
| THEME-01 | 헤더 슬롯 58×30 슬라이드 스위치, 다크 저장·새로고침·문서함 이동 유지, 번들 차단 시 깜빡임 없음 | PASS |
| BRAND-01 | 공식 Skew Mark(17×22, 3px, skewY(-23deg)), 25px/800/-1.5px 워드마크, Soft Iris / Navy & Lavender 토큰 | PASS |
| A11Y-01 | 스킵 링크 첫 탭 정지, 상단 탭 2개 키보드 접근, 모바일 서랍 Enter/Escape | PASS |
| DEEP-01 | 해시 경로 직접 접근·새로고침 유지, 알 수 없는 경로 404 안내 | PASS |
| PUBLIC-01 | `dist`·`public`·`src` 50개 파일 공개 감사 0건, 모든 요청 `/Research-Hub/` 하위 200, 외부 호스트 0 | PASS |
| RUNTIME-01 | 전체 세션 콘솔 오류 0, 실패 요청 0 | PASS |
| QA-SELF | 고의 결함(가로 넘침·세로 스크롤·텍스트 잘림) 주입 시 모두 검출 | PASS |

## 3. 정적 검증

| 명령 | 결과 |
| --- | --- |
| `npm run typecheck` | PASS |
| `npm run test` | 7개 파일, 32개 테스트 PASS |
| `npm run validate:data` | PASS — 0 error, 0 warning (진행현황판 + 문서 5편 + 교차 규칙) |
| `npm run build` | PASS |
| `npm run audit:public` | PASS — 50개 파일, 민감 정보 0건 |

## 4. 스크린샷

`qa-shots/`에 14장이 저장됩니다.

- 진행현황판: `board-1440x900-{light,dark}.png`, `board-1920x1080-{light,dark}.png`, `board-390x844-{light,dark}.png`
- 문서함: `docs-1440x900-{light,dark}.png`, `docs-1920x1080-{light,dark}.png`, `docs-390x844-{light,dark}.png`
- 상호작용: `docs-chai-light.png`, `docs-drawer-390-light.png`
