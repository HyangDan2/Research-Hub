# HD2Lab Research Hub — QA Report (Phase 4 Qualification)

- **Work Order**: `WO-RESEARCH-HUB-R100` · Release `R1.0.0`
- **Branch**: `feat/research-hub-r100`
- **Qualified build**: 프로덕션 빌드 (`npm run build`) 결과 `dist/`를 GitHub Pages 하위 경로 `/Research-Hub/`에서 그대로 서빙
- **실행 일시**: 2026-12-05 (KST) · 결과 파일 `docs/qa/r100/results.json`, 요약 `docs/qa/r100/summary.md`
- **결과**: **22/22 PASS**, 콘솔 오류 0, 실패 요청 0, 스크린샷 54장

이 문서는 "테스트가 통과했다"가 아니라 **무엇을 어떤 조건에서 실제로 실행했고 무엇을 눈으로 확인했는지**를 기록합니다. 수치와 문구는 모두 `docs/qa/r100/results.json`의 실행 기록에서 인용했습니다. 재현 명령은 §1에 있습니다.

---

## 1. 실행 환경과 방법

| 항목 | 내용 |
| --- | --- |
| 런타임 | Node.js 22.14.0, Chromium 1254 (Playwright 1.64 `playwright-core`) |
| 서버 | `scripts/qa-browser.mjs`가 `dist/`를 `http://127.0.0.1:<port>/Research-Hub/`로 서빙 (Pages 프로젝트 사이트와 동일한 하위 경로 조건) |
| 뷰포트 | 1920×1080, 1440×900, 1366×768, 1280×720, 1024×768, 768×1024, 430×932, 390×844, 320×568 (아홉 개 전부) |
| 테마 | Light(Soft Iris) / Dark(Navy & Lavender) — `localStorage['hd2-theme']` 사전 주입 + `colorScheme` 동시 설정 |
| 비교 기준 | `docs/qa/baseline/measurements.json` — 라이브 Web-HQ(`https://hyangdan2.github.io/`, `6d9ab69`)에서 2026-12-04에 캡처한 토큰·로고·스위치 기하 |
| 라우트 렌더 | 6개 Workspace × [1440×900 light/dark, 390×844 light/dark, 1366×768 light, 320×568 light] = 36회 |
| Deep link | 6개 해시 URL 직접 진입 + `reload()` 재검증 |

```bash
npm ci
npm run build
node scripts/qa-browser.mjs \
  --shots=/tmp/qa-shots \
  --json=docs/qa/r100/results.json \
  --md=docs/qa/r100/summary.md
# 부가 검증
npm run qa:negative        # 데이터 계약 음성 케이스
npm run audit:public       # 공개 산출물 보안 감사 (--strict)
```

`scripts/qa-browser.mjs`의 각 검사는 브라우저에서 실제 DOM을 측정합니다. 스크롤 판정은 `scrollHeight` 비교가 아니라 **사용자 입력(휠)으로 문서가 실제로 움직이는지**로 하고, 콘텐츠 접근성은 잘림/가림 좌표 계산으로 판정합니다(§3).

---

## 2. QA-01 ~ QA-22 실행 결과

| ID | 항목 | 합격 기준 | 실제 결과 | 증거 |
| --- | --- | --- | --- | --- |
| QA-01 | 공식 로고 | 원본 Geometry 및 Wordmark 일치 | **PASS** — `.mark` 17px 폭, `border 3px`, `transform matrix(1,-0.424475,0,1,0,0)`(skewY −23°), wordmark 25px/800/−1.5px가 라이브 Web-HQ 값과 문자열 단위로 동일. 라이트/다크 양쪽 확인 | `results.json` → QA-01, `screenshots/brand-header-desktop-light.png`, `compare-brand-lockup.jpg` |
| QA-02 | Light Theme | Soft Iris 원본 Token 계승 | **PASS** — `--bg #FAFAFD`, `--surface #FFFFFF`, `--border #E8E4F2`, `--text #1D192B`, `--accent #8B6CE8`, `--accent-text #6B4CD6` 전부 라이브 값과 일치 | QA-02 |
| QA-03 | Dark Theme | Navy & Lavender 원본 Token 계승 | **PASS** — `--bg #0B1020`, `--surface #12192E`, `--border #253154`, `--text #EEF2FF`, `--accent #A78BFA`, `--accent-text #C4B5FD` 일치 | QA-03 |
| QA-04 | Theme Switch | 기존 공식 UI 및 동작 일치 | **PASS** — 공식 `hd2-theme.js`가 주입한 `#hd2ThemeToggle`이 React 헤더 슬롯에 `is-docked`로 안착, 58×30, `role="switch"`, `aria-checked` 라이트 `false`/다크 `true`, Sun+Moon SVG 2개 | QA-04, `screenshots/overview-1440x900-light.png` |
| QA-05 | Theme Persistence | Reload·페이지 이동 후 유지 | **PASS** — 스위치 클릭 → `data-theme=dark`, `hd2-theme=dark`, `theme-color #0B1020`; 새로고침 후 dark 유지; Workspace 전환 후 dark 유지 | QA-05 |
| QA-06 | Cross-tab Sync | 동일 Origin 테마 동기화 | **PASS** — 탭 A 토글 → 탭 B가 `storage` 이벤트로 dark 전환, 탭 B 토글 → 탭 A가 light로 복귀 (양방향) | QA-06 |
| QA-07 | Initial Render | Theme Flash 없음 | **PASS** — 빌드된 `index.html`의 인라인 부트스트랩이 번들보다 앞에 있고, **JS 번들을 차단한 상태**에서도 `data-theme=dark`, `body` 배경 `rgb(11,16,32)`로 첫 페인트 | QA-07, `screenshots/no-flash-bootstrap-dark.png` |
| QA-08 | Desktop Scroll | 전체 페이지 Overflow 없음 | **PASS** — 5개 데스크톱 뷰포트 × 2테마에서 휠 입력에도 문서 `scrollY` 0, 루트/바디 `overflow-y: hidden`, 헤더·상태바 모두 뷰포트 내부 | QA-08 |
| QA-09 | Mobile Scroll | 전체 페이지 Overflow 없음 | **PASS** — 768·430·390·320 × 2테마 동일 기준 통과. 내부 스크롤 컨테이너는 끝까지 도달 가능(`scrollTop + clientHeight ≥ scrollHeight`) | QA-09 |
| QA-10 | Navigation | 6개 Workspace 정상 전환 | **PASS** — 6개 탭 클릭 전환, 해시 6종 서로 다름, 데이터 오류 상태 0. 라우트 36회 렌더에서 잘림·오버플로 0 | QA-10 |
| QA-11 | Responsive | 지정 해상도 전부 접근 가능 | **PASS** — 9개 뷰포트 × 2테마: 문서 스크롤 0, 가로 오버플로 0, 잘린 텍스트 0, **390×844·320×568에서 공유 버튼과 상태바 텍스트 교차 면적 0** | QA-11 |
| QA-12 | Radar Chart | 미측정 상태에서 가짜 Polygon 없음 | **PASS** — 벤치마크 대기 상태에서 빈 격자(링 5 + 축 6)만 존재, 채워진 폴리곤 0, 시리즈 도형 0, ECharts 캔버스 0 | QA-12, `screenshots/route-benchmarks-1440x900-light.png` |
| QA-13 | Missing Data | null 및 N/A 정상 처리 | **PASS** — 스코어카드 6축 모두 `N/A`, 지표 표 18칸 이상 `N/A`, 화면에 `NaN`/`null`/`undefined`/`Infinity` 문자열 0 | QA-13 |
| QA-14 | Schema Validation | 비정상 데이터 검출 | **PASS** — 공개 데이터 승인 + 변조 5종(가짜 점수, 존재하지 않는 Run 참조, 검증 주장·비살균 아티팩트, 금지된 종합 점수, 스키마 위반) **전부 exit 1로 차단** | QA-14, `scripts/qa-negative.mjs` 출력 |
| QA-15 | Chart Theme | 테마 변경 즉시 반영 | **PASS** — Cost & Tokens 차트 캔버스 픽셀 해시가 테마 전환 시 달라짐(토큰 파생 색으로 재초기화) | QA-15, `screenshots/chart-benchmarks-light.png`·`-dark.png` |
| QA-16 | Report Viewer | Markdown 및 수학 수식 렌더링 | **PASS** — KaTeX 노드 19개(내부 span 140개), 표 2개, 제목 10개가 Reader 내부 스크롤 영역에 렌더(문서 스크롤 없음) | QA-16, `screenshots/route-publications-1440x900-dark.png` |
| QA-17 | Evidence | Benchmark Run과 연결 검증 | **PASS** — 실험 패널 3개(전부 `Not started`, `Not verified`, `0 artifacts`), `evidence.json`의 `benchmarkRunId`는 모두 `null`(측정 전)이라 끊어진 참조 0. 역방향(Run→없는 Evidence·없는 Run 참조)은 QA-14 음성 케이스로 차단 확인 | QA-17 |
| QA-18 | Deep Link | 직접 접근 및 새로고침 정상 | **PASS** — `#/overview`, `#/research/R-001`, `#/benchmarks/R-001`, `#/publications`, `#/evidence`, `#/roadmap` 6종 모두 직접 진입 + F5 후 동일 Workspace·동일 제목 | QA-18, `deeplink-*.png` |
| QA-19 | Accessibility | Keyboard Navigation 및 Focus | **PASS** — 첫 Tab 정지점이 skip link, 6개 탭 모두 Tab 도달 + 포커스 링 표시, Enter로 Research 이동, Conditions 모달·모바일 드로워가 키보드로 열리고 Escape로 닫힌 뒤 **트리거로 포커스 복귀** | QA-19 |
| QA-20 | Public Security | 민감 정보 노출 없음 | **PASS** — `dist/`+`public/`+`src/` 70개 파일 스캔: 토큰·자격증명·사설 URL·내부 주소·로컬 경로 0, 외부 CDN 0. 공개 벤치마크 측정값 0 유지 | QA-20, `npm run audit:public` |
| QA-21 | GitHub Pages | Subpath Asset 정상 로딩 | **PASS** — 모든 요청이 `/Research-Hub/` 하위, 404/실패 0, 해시된 JS·CSS가 하위 경로에서 로드, 빌드 HTML에 `/src/main.tsx` 잔존 없음 | QA-21 |
| QA-22 | HQ Regression | 기존 Web-HQ 기능 보존 | **PASS(별도 PR 기준)** — Web-HQ `main`(`6d9ab69`)에서 `feat/research-hub-link` 분기, 네비 항목만 추가. Web-HQ 자체 QA(레이아웃·테마·콘솔) 결과는 `docs/RELEASE_REPORT.md` §5 참조 | `RELEASE_REPORT.md` §5 |

### 보조 검사 — QA-SELF (검사기 자기검증)

"모두 PASS"가 **검사기가 아무것도 못 잡아서** 나온 결과가 아님을 증명하기 위해, 390×844 페이지에 고의 결함 3종(상태바 여백 제거, 본문 텍스트 강제 절단, 루트 스크롤 해제 + 900px 여백)을 주입하고 같은 측정기로 재측정했습니다.

```
statusTextCollision: true, clippedText: true, documentScroll: true, contentUnderShare: true
```

네 가지 모두 검출 → 검사기가 살아 있음을 확인한 뒤의 PASS입니다.

---

## 3. 결함 발견 → 수정 → 재검증

Phase 4에서 **화면을 실제로 열어 보고** 찾은 결함과 교정 내역입니다. 모두 수정 후 위 22개 검사를 다시 통과했습니다.

| # | 발견 (수정 전) | 원인 | 교정 | 재검증 |
| --- | --- | --- | --- | --- |
| D-01 | 320×568에서 상태바가 `R1.0.0-DEV`만 남고 `Benchmarks Pending`이 사라짐. 공유 버튼과 텍스트 간격 4px | ≤930/≤650 미디어 쿼리가 상태바 세그먼트를 `display:none`으로 잘라냄 | 세그먼트를 모두 유지하고 줄바꿈 허용, `padding-right: 76px`로 공유 버튼 여백 확보. 470px 이하에서만 Data 날짜 1개 제외(개정·벤치마크 상태는 유지) | 390·320에서 개정+상태 동시 노출, 교차 면적 0, 상태바 텍스트 우측 경계와 버튼 사이 최소 12px(320px 기준 버튼 좌단 256px, 텍스트 영역 244px) |
| D-02 | 스크롤 패널의 마지막 줄이 우하단 공유 버튼 뒤로 들어가 영구히 가려짐 | 스크롤 컨테이너에 FAB 여백 없음 | ≤1100px 스크롤 영역에 `padding-bottom: 66px + safe-area` | 스크롤 끝 상태에서 FAB 아래 텍스트·컨트롤 0건 |
| D-03 | 1366×768·1280×720에서 Overview 고정 그리드가 요약문(2줄에서 절단)과 스코어카드 축 목록·진행 바를 잘라냄 | 높이 720~768에서도 2행 고정 그리드 유지 | `@media (max-width:1100px), (max-height:820px)`로 1열 스택 + Workspace 내부 스크롤 | 1366·1280에서 잘림 0, 스크롤로 전체 도달 |
| D-04 | 320×568 Benchmarks에서 문서 자체가 스크롤(휠 입력 시 `scrollY 347`) | 모바일에서 `bench-body` flex + `min-height:0` 조합이 패널을 104px로 압축, 넘친 내용이 문서로 전파 | ≤650px에서 `workspace-main--three`를 단일 스크롤 컬럼으로, `bench-body` block flow, 루트 `overflow:hidden` 고정 | 휠 스크롤 `scrollY 0`, 패널 320px 유지, 내부 스크롤로 전부 도달 |
| D-05 | 모달/드로워를 Escape로 닫으면 포커스가 사라지고 Tab이 배경으로 탈출 | 포커스 트랩·복귀 미구현 | `Modal`·`MobileDrawer`에 열기 시 포커스 이동, Tab 순환, 닫을 때 트리거 복귀 구현 | QA-19 통과 |

> 수정은 모두 Research Hub 저장소 안에서만 했고, 공식 자산(`public/assets/hd2lab/` 7종)과 토큰 값은 건드리지 않았습니다.

### HF02 (워크스페이스 최적화) 재검증 — 2026-12-10

`WO-RH-HF02` 적용 후 같은 22개 검사를 다시 돌렸고, 새로 찾은 결함 5건을 교정했습니다.
전체 기록·점유율 실측·호환성 매트릭스·스키마 마이그레이션은 [`docs/QA_HF02.md`](QA_HF02.md)에 있습니다.

| # | 발견 | 원인 | 교정 | 재검증 |
| --- | --- | --- | --- | --- |
| D-06 | Overview의 `HD2AI benchmark` 바로가기가 공유 버튼 아래로 들어감 | Recent 목록이 7건으로 늘어 마지막 링크가 FAB 위치까지 내려옴 | `.recent-panel .panel__body` 내부 스크롤 + `padding-bottom:58px` | QA-08/09/11 PASS |
| D-07 | 390/320에서 Benchmark 패널 하단 note 잘림 | ≤650px에서 `bench-body`는 `overflow: visible`인데 main이 `overflow: hidden` | ≤650px Benchmarks·Evidence main 세로 스크롤 | QA-10/20 PASS |
| D-08 | 320px 상태바 텍스트가 공유 버튼 밑으로 | Revision + Benchmark 상태가 한 줄에 다 들어가지 않음 | ≤430px에서 Revision·구분자 숨김(벤치 상태 유지) | QA-11 PASS |
| D-09 | Drawer를 열어도 포커스가 열기 버튼에 남음 | `visibility: hidden → visible` 첫 프레임의 `focus()` 무시 | rAF 후 120ms에 포커스 이동 | QA-19 PASS |
| D-10 | 390px 지표 표 헤더가 20줄로 늘어남 | `table-layout: fixed` + 4열 | `.data-table--fit { min-width: 540px }` 가로 스크롤 | QA-10/20 PASS |

### D-11 — Overview 최근 문서 목록 접힘 (2026-12-11)

| 발견 (수정 전) | 원인 | 교정 | 재검증 |
| --- | --- | --- | --- |
| Overview의 `최근 문서` 목록(`.recent-list`)이 1440×900에서 46px, 1440×840에서 20px로 접혀 첫 행 한 줄만 잘린 채 보임(사용자 보고 29px). 목록 자체 스크롤바는 40px 행을 담지 못해 사실상 사용 불가 | 고정 그리드의 4번째 행이 `minmax(0, 1fr)`이라 최근 문서 패널이 남는 높이만 받음. 패널 본문은 `flex` 컬럼인데 자식 중 `.recent-list`만 `flex: 1; min-height: 0`이라, 머리(59px)·페이지네이션(35px)·벤치마크 바로가기(56px)·공유 버튼 여백(58px)을 뺀 뒤 모자란 높이를 목록 혼자 흡수해 0에 가깝게 수축 | 4번째 행을 `minmax(320px, 1fr)`로 바꿔 패널이 최소 320px을 유지하게 하고, 여유는 `1.32fr` Featured 패널이 가져가도록 함. FAB 여백(`padding-bottom: 58px`, D-06)과 내부 스크롤 구조는 그대로 유지 | 9개 해상도 × Light/Dark: 목록 높이 102px(2.6행)·1920×1080 124px(3.1행), 온전히 보이는 행 2개 이상, 문서 스크롤 0·가로 오버플로 0·FAB 교차 0. `qa-browser.mjs`에 목록 최소 높이(80px)·온전한 행 2개 검사를 추가해 QA-08/09/11에 반영 |

> 수정 전후 Featured 패널 본문은 1440×900에서 257px → 202px로 줄었고, 그 높이에서도 요약문이 잘리지 않고(내부 스크롤 0) 들어갑니다. 864px 이하에서는 Featured 본문이 내부 스크롤(24~48px)로 전체 내용에 도달합니다. 1920×1080은 변경 전과 동일(패널 342px, 목록 124px)입니다.

### D-12 ~ D-14 — Publications·Roadmap 모바일 교정 (2026-12-17)

사용자가 아이폰(390×844)에서 Publications·Roadmap 화면을 보고 제보한 결함입니다.

| # | 발견 (수정 전) | 원인 | 교정 | 재검증 |
| --- | --- | --- | --- | --- |
| D-12 | Publications를 열면 본문 위에 목차 상자와 안내문이 먼저 차지하고, 햄버거 드로어 하단에 `문서 목차`(문서 제목 7~10개)가 `WORKSPACES`와 함께 떠 있음 | `useWorkspaceSubNav(subItems, '문서 목차')`가 Reader 목차를 Workspace 하위 메뉴로도 등록했고, ≤1180px에서 `.reader__meta`가 목차·안내문만 남은 가로 띠로 남음 | Publications의 subNav 등록과 `subNavLabel` 제거(드로어에는 `WORKSPACES` 6개만). ≤560px에서 `.reader__meta`·`.reader__toc`·`.reader__notice`를 `display:none` 처리하고 Reader를 단일 행으로 | 390×844: TOC·notice `hidden`, 본문 상단 118px에서 시작, 문서 스크롤·가로 오버플로 0, 드로어 그룹 `['Workspaces']`만. 1280×720: 좌측 TOC 7항목 유지 |
| D-13 | Roadmap 하단 `LIFECYCLE SUMMARY` 패널이 05·06 단계 카드를 덮어 겹쳐 보임 | ≤930px에서 `.roadmap-board`는 `grid-template-rows: auto auto auto`인데 `.roadmap-grid`가 `min-height:0` + `overflow:visible`이라, 높이가 모자라면 카드가 자기 행을 벗어나 아래 행(요약)을 침범 | ≤930px에서 `.roadmap-board`를 flex 컬럼 + `overflow-y:auto`로, `.roadmap-grid`·`.roadmap-summary`를 `flex:0 0 auto`·`min-height:auto`로 변경 | 390×844 상단·하단 스크롤 모두 카드-요약 교차 0, 요약 패널 끝까지 도달, 보드 내부 스크롤 1308/690. 1280×720 교차 0 |
| D-14 | 데스크톱 목차에 `Correction &amp; Agent`처럼 HTML 엔티티가 그대로 보임 | `marked` inline 렌더 결과(HTML)에서 태그만 지우고 `&amp;`를 되돌리지 않음 | heading 텍스트에서 태그 제거 후 엔티티(`&amp;`·`&lt;`·`&gt;`·`&quot;`·숫자 참조)를 복원 | 1280×720 TOC가 `Correction & Agent`로 표시 |

> Roadmap 요약 패널의 고정 안내문도 "실험·검증은 아직 시작되지 않았습니다"에서 현재 단계 상태를 설명하는 문장으로 바꿨습니다(B0.4 진행 후 사실과 달라져 있었음).

### 의도적으로 남긴 축약 (수정 대상 아님)

- **마스터-디테일 목록 행 제목 2줄 클램프**(`context-item__label` 등): 상세 화면에 전체 제목이 그대로 나오므로 목록 미리보기로 판단해 유지. 단, 본문·요약·축 목록 같은 **1차 콘텐츠에는 클램프를 남기지 않았고** 검사기가 그 경우 실패로 처리합니다.
- **320×568 Benchmarks 지표 표의 가로 스크롤**: 4열(지표 + 3실험군)이 320px에 들어가지 않아 표 컨테이너 안에서만 가로 스크롤. 문서 가로 오버플로는 0.

---

## 4. Visual QA 증거

전체 캡처 54장은 작업 공간 증거 폴더 `downloads/research-hub-qa/`에 있고, 핵심 증거 25장은 저장소 `docs/qa/r100/screenshots/`에 함께 커밋했습니다.

| 비교 대상 | 파일 |
| --- | --- |
| Web-HQ Light vs Research Hub Light (데스크톱) | `compare-desktop-light.jpg` |
| Web-HQ Dark vs Research Hub Dark (데스크톱) | `compare-desktop-dark.jpg` |
| Web-HQ vs Research Hub (모바일 390×844, Light/Dark) | `compare-mobile-light.jpg`, `compare-mobile-dark.jpg` |
| Desktop / Mobile Brand Lockup | `compare-brand-lockup.jpg`, `brand-header-desktop-light.png`, `brand-header-mobile-light.png` |
| Official Theme Switch (헤더 도킹, 58×30) | `overview-1440x900-light.png` 상단 |
| Overview (1920 / 1440 / 768 / 390 / 320, Light·Dark) | `overview-*.png` |
| Benchmark Workspace (Pending, 빈 Radar) | `route-benchmarks-1440x900-light.png` |
| Publication Reader (KaTeX 수식·표) | `route-publications-1440x900-dark.png` |
| Research / Evidence / Roadmap | `route-research-1440x900-dark.png`, `route-evidence-390x844-dark.png`, `route-roadmap-1440x900-light.png` |
| Chart 테마 반영 | `chart-benchmarks-light.png`, `chart-benchmarks-dark.png` |
| JS 번들 차단 상태의 첫 페인트 (무깜빡임) | `no-flash-bootstrap-dark.png` |

비교 시트는 `docs/qa/baseline/`의 라이브 Web-HQ 캡처와 Research Hub 캡처를 같은 폭으로 맞춰 나란히 붙인 것입니다(라벨 포함).

---

## 5. 데이터 계약 음성 검증 (QA-14 / QA-17 근거)

`scripts/qa-negative.mjs`는 공개 데이터를 임시 디렉터리에 복제해 규칙 하나씩을 깨고, **실제 검증기**(`scripts/validate-data.mjs --public=<복제본>`)를 돌립니다.

```
✓ published-dataset (control)          exit 0   PASS — 0 error(s), 0 warning(s)
✓ fabricated-metric                    exit 1   score-without-run, score-without-normalization
✓ dangling-run-reference               exit 1   missing-benchmark-run
✓ verified-without-sanitizing          exit 1   verified-unsanitized
✓ forbidden-aggregate-score            exit 1   Unrecognized key 'overallScore'
✓ broken-schema                        exit 1   question: Required
```

---

## 6. 남은 제약 (정직한 기록)

1. **원격 Research-Hub 저장소 부재** — `HyangDan2/Research-Hub`는 2026-12-05 현재 GitHub에서 404(미생성)입니다. 따라서 모든 산출물은 **로컬 커밋**까지이며, Pages 배포·실제 URL 확인은 저장소 생성과 `main` 푸시 이후에만 가능합니다. `https://hyangdan2.github.io/Research-Hub/`의 실제 응답은 **확인하지 않았습니다**.
2. **CI 워크플로 미실행** — `.github/workflows/deploy.yml`은 작성·검토만 했고 GitHub Actions에서 아직 돌지 않았습니다(저장소 미존재). 각 단계는 로컬에서 동일 명령으로 통과를 확인했습니다.
3. **브라우저 QA 의존성** — `playwright-core`는 앱 의존성이 아니라 QA 실행 시 설치합니다(`npm i --no-save playwright-core@1.64.0`). CI에서는 `npx playwright-core install --with-deps chromium`로 브라우저를 받습니다.
4. **스크린샷 기준 배율** — 저장소 증거 이미지는 1× 캡처(비교 시트는 라이브 2× 캡처를 1×로 축소)입니다. 픽셀 단위 검증이 필요하면 `downloads/research-hub-qa/`의 1× 원본과 `docs/qa/baseline/`의 2× 라이브 캡처를 함께 보십시오.
5. **실기기 검증 없음** — iOS Safari·Android Chrome 실기기에서의 주소창 변화(`dvh`) 대응은 뷰포트 에뮬레이션으로만 확인했습니다. 실기기 확인은 저장소 배포 이후 별도 단계가 필요합니다.
