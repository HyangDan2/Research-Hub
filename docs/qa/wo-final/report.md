# WO-RH-UI-FINAL-CORRECTION — 최종 교정 보고

- **워크오더**: `WO-RH-UI-FINAL-CORRECTION` (Target `R1.0.0-rc.1`, Priority P0)
- **저장소 / 브랜치**: `HyangDan2/Research-Hub` · `fix/wo-rh-ui-final-correction`
- **기준선**: `origin/main` `4da261a` (`fix(tables): contain sticky table headers so the page never scrolls`)
- **검증 환경**: Node 22.14.0 · Playwright Chromium 1254 · GitHub Pages 하위 경로(`/Research-Hub/`)로 서빙한 프로덕션 빌드
- **실행 일시 (KST)**: 2026-12-06
- **결과**: `QA-01 ~ QA-22` 중 **21 PASS · 0 FAIL · 1 UNVERIFIED**(실제 iOS Safari), 콘솔 오류 0 · 실패 요청 0, 단위 테스트 64/64, `tsc --noEmit` · `build` 통과

이 문서의 모든 수치는 `scripts/qa-wo-ui-final.mjs`(레이아웃 계측)와 `scripts/qa-wo-final-qa.mjs`(수락 매트릭스)가 브라우저에서 측정해 남긴 JSON에서 인용했습니다. 손으로 옮겨 적은 값은 없습니다.

---

## 1. 요약

| 지표 | Before | After | Delta |
| --- | ---: | ---: | ---: |
| Main Workspace Occupancy — Desktop 1920×1080 / Benchmarks | 87.78% | **92.78%** | +5.00 |
| Main Workspace Occupancy — Mobile 390×844 / Benchmarks | 86.97% | **91.59%** | +4.62 |
| Main Content Occupancy (선언된 콘텐츠 영역) — Desktop / Benchmarks | 69.77% | **83.52%** | +13.75 |
| Main Content Occupancy — Mobile 390×844 / Benchmarks | 52.81% | **80.21%** | +27.40 |
| Main Content Occupancy — Mobile 320×568 / Benchmarks | 29.89% | **74.82%** | +44.93 |
| Workspace Header 밴드 높이 — Desktop / Benchmarks | 94.5px | **36px** | −58.5 |
| Workspace Header 밴드 높이 — Mobile / Benchmarks | 150.25px | **32px** | −118.25 |
| Brand Header 높이 — Desktop / Mobile | 88 / 68px | **52 / 46px** | −36 / −22 |
| Footer 높이 — Desktop / Mobile | 44 / 42px | **26 / 25px** | −18 / −17 |
| Header 상태 배지 수 / 행 — Mobile Benchmarks | 3개 / 1행 | **1개 / 1행** | −2 |
| Workspace 전체 스크롤 필요량 — Mobile Overview | 1103px | **0px** | −1103 |
| Workspace 전체 스크롤 필요량 — 320×568 Benchmarks | 761px | **0px** | −761 |
| Drawer 패널 높이 / 뷰포트 | 6.54–11.80% | **100%** | +88~93 |
| Drawer 오픈 결함 (15회 측정) | 15 / 15 | **0 / 15** | −15 |
| 접근 불가 컨트롤 (Benchmarks 390 / Overview 375) | 1 / 2 | **0 / 0** | −1 / −2 |
| 가로 오버플로 | 0px | 0px | 0 |

---

## 2. Root Cause Analysis — 모바일 Drawer가 본문과 겹친 이유 (FIX-01)

### 2.1 증상
- `☰`를 누르면 Drawer가 화면 전체를 덮지 못하고, Drawer Header·메뉴·`HQ`/`GitHub` 링크가 **본문 위에 흩어져 겹쳐** 보임
- Backdrop이 화면을 덮지 않아 본문이 그대로 보임(관통)
- 메뉴 항목이 스크롤되지 않고 일부는 화면 밖으로 사라짐

### 2.2 실측으로 확인한 원인
`390×844`에서 `☰`를 연 직후 DOM을 측정한 결과:

| 측정 항목 | 값 |
| --- | --- |
| `.app-header` 높이 | 68px |
| Drawer 컨테이너(`position: fixed; inset: 0`)의 실제 크기 | 390 × **67px** |
| Drawer 패널(`top:0; bottom:0`) 높이 | **67px** (= 뷰포트의 7.94%) |
| 패널 내부 overflow | **67px 클라이언트 / 175px 스크롤** (108px 초과) |
| 6개 메뉴 항목의 문서상 y 좌표 | 80 ~ 366px (헤더 밖 본문 위) |
| Backdrop 커버리지 | 뷰포트 미만 |

즉 `position: fixed; inset: 0`인 Drawer가 **뷰포트가 아니라 헤더 박스를 기준으로 배치**되고 있었습니다.

### 2.3 확정 실험 (z-index가 아니라 containing block 문제)
Drawer는 `.app-header`의 자식이었고, `.app-header`에는 `backdrop-filter: blur(14px)`가 걸려 있습니다. CSS Filter Effects 스펙상 `backdrop-filter`(≠none)를 가진 요소는 **fixed/absolute 자손의 containing block이 됩니다**. 그래서 `inset: 0`이 "뷰포트"가 아니라 "헤더의 padding box"로 해석되었습니다.

| 조건 | Drawer 패널 높이 |
| --- | --- |
| 현재 코드 그대로 | **67px** |
| `.app-header { backdrop-filter: none }` 주입 후(동일 DOM) | **844px** |

`z-index`를 70 → 9999로 올려도 이 상태는 바뀌지 않습니다. 패널은 헤더의 stacking context 안에 있고, 그 크기 자체가 헤더 높이로 잘려 있기 때문입니다. **따라서 이번 교정은 z-index 상향이 아니라 구조 변경입니다.**

### 2.4 구조적 해결
1. 모든 오버레이를 `document.body`로 **portal** 렌더 (`src/components/Overlay.tsx`). containing block이 다시 뷰포트가 되므로 헤더/툴바/푸터 어디서 열어도 동일하게 동작합니다. Drawer CSS는 `position: fixed; inset: 0; z-index: 90` 한 겹만 남았습니다.
2. 열려 있는 동안 `#root`에 `inert` → 뒤쪽 앱은 포커스·포인터 모두 차단.
3. `role="dialog" aria-modal="true"`, 열 때 첫 컨트롤로 포커스, Tab은 패널 안에서 순환, `Escape`·Backdrop·Close·메뉴 선택 시 닫힘, 닫힐 때 **직전 포커스 복원**.
4. 햄버거는 **한 개만** 존재: 1024px 미만에서만 `☰`(Workspace + 링크), 그 위에서는 상단 탭이 그 역할을 합니다(동시 노출 0건 — QA-04 실측).
5. Workspace 목록 Drawer(구 `.context-panel`)를 없애고 **목록 → 상세** 이동 + `← 목록` 복귀로 대체하여 같은 목적의 두 번째 메뉴를 제거했습니다.

재발 방지 규칙을 `docs/ARCHITECTURE.md` §3과 `AGENTS.md` §4에 명문화했습니다: *"스크롤·고정 자손의 containing block을 만드는 속성(`backdrop-filter`, `filter`, `transform`, `will-change`, `contain`)을 가진 조상 안에 fixed 오버레이를 두지 않는다. 오버레이는 body-level portal로 렌더한다."*

---

## 3. UI Architecture 변경 내역 (FIX-01 ~ FIX-10)

| FIX | 요구 | 구현 | 확인 |
| --- | --- | --- | --- |
| **FIX-01** Navigation | Root Cause 규명, 중복 햄버거 제거, 단일 Overflow Menu, 외부 터치/Close/Escape/선택 닫기, 포커스 복원, Back/Forward·Deep Link 유지 | `Overlay.tsx`(body portal·focus trap·inert), `NavDrawer.tsx`(단일 메뉴), `AppHeader.tsx`(탭 ↔ 메뉴 상호 배타), `useSubView.ts`(URL 동기화) | QA-01·02·03·04·19 |
| **FIX-02** Hero 제거 | 모든 Workspace의 독립 Hero 폐기, 1행 Context Bar(`Title \| ID \| Status \| ⓘ`), 설명문 제거, Question/Methodology는 별도 화면 | `ContextBar.tsx`(+`ContextDetails`), 6개 Workspace에서 `.detail-head` 삭제 | QA-06 (Hero 노드 0, Context Bar 36px) |
| **FIX-03** Badge/Metadata | 기본 화면 Primary Status 1행, 나머지는 ⓘ/Sheet로, 글자 과축소 금지 | Context Bar에는 `R-001 · Phase · 상태` 1개 배지, 나머지(연구 제목·부제·축·조건·갱신일·프로그램 목록)는 ⓘ Sheet | QA-05 (48개 헤더 상태, 2행 0건, 배지 최소 10.5px) |
| **FIX-04** Shell | `100dvh` Flex/Grid 잔여 공간 배분, Desktop 80%·Mobile 70%, iOS 동적 뷰포트·Safe Area, Body overflow 금지 | `.app-shell` 3행 grid, `min-height:0` 체인, `--header-h/--context-h/--subnav-h/--status-h` 토큰, 높이 ≤820px에서 밴드 예산 축소, `env(safe-area-inset-*)` | QA-07·08 |
| **FIX-05.1** Overview | Hero 최소화, 대표 연구 Scorecard 중심, KPI Compact Strip, 상태·최근 보고서 접근 | Hero 폐기 → KPI Strip + Featured + Radar Scorecard + Status + Recent 그리드(데스크톱), 모바일은 KPI/Featured/Scorecard 3밴드 + 상태·최근 문서는 ⓘ Sheet | 화면 `overview-*` |
| **FIX-05.2** Research | 6 Sub-view 전환, 화면 밖으로 잘리는 Sub-nav 금지, 모바일 Selector | `SubNav.tsx`(탭 + 네이티브 select), `?view=` URL 동기화, 6개 화면 | QA-10 |
| **FIX-05.3** Benchmarks | 6 Sub-view, Chart가 주인공, Radar 동적 Resize, Legend/Axis/수치 잘림 금지 | `BenchmarksWorkspace` 6 Sub-view, `MetricGrid`(그룹 열이 잘리지 않는 그리드), Radar 라벨을 HTML 텍스트로 분리 | QA-10·12 |
| **FIX-05.4** Archive | 목록/Reader 분리, Compact Document Header, Metadata 상세, 최대 Reader, TOC, 목록 복귀, Reader 내부 스크롤만 | `PublicationsWorkspace`(목록 250px + Reader), `doc-head`(타입·리비전·날짜·TOC), TOC Sheet(문서 h2/h3 자동 추출), `← Archive` | QA-15 |
| **FIX-05.5** Evidence | Experiment Selector + Detail(Summary/Configuration/Environment/Artifacts/Verification) | 목록 + `?experiment=` 상세, 5 Sub-view | 화면 `evidence-detail` |
| **FIX-05.6** Roadmap | Viewport에 맞는 Timeline + 선택 시 Drawer/Detail | 8단계 가로 Timeline(데스크톱 8열, 모바일 가로 스크롤) + 선택 단계 Detail 패널 | 화면 `roadmap-*` |
| **FIX-06** Scroll-less | Workspace 전체 스크롤·무한 카드 나열·중첩 스크롤 제거 | 모든 Workspace가 `minmax(0,1fr)` 안에서 완결. 스크롤 허용: `.reader__scroll`, `.table-scroll`, `.metric-grid`, 상세 Sheet | QA-08 (48화면 휠 스크롤 0), §5 스크롤 0px |
| **FIX-07** Share/Footer | Floating Share 제거 → Header Utility로, 계약 유지, 타 Hub 무영향, Footer 1행 | `App.tsx`가 공식 `#share-toggle` 버튼을 헤더 슬롯으로 이동(스크립트·CSS·id 무수정), Footer = `BEYOND DIMENSIONS.   R1.0.0-dev · ↗` | QA-13·14 |
| **FIX-08** 시각화 무결성 | Pending에서 중앙 가짜 Zero Marker/폴리곤/Tooltip 제거, Legend `N/A`, Pending 안내 | `EmptyRadarGrid`의 중심 `<circle>` 삭제, ECharts 시리즈 미생성, 라벨 HTML화 | QA-11·12 |
| **FIX-09** OG | 프로그래밍 벡터 1200×630, 정적 Head 메타 완비, 절대 HTTPS URL, 캐시 갱신 | `scripts/build-og.mjs`로 SVG→PNG 생성(`public/og/`), `index.html` 15개 태그 | QA-17·18 |
| **FIX-10** 브랜드 | Skew Mark·Wordmark·Soft Iris·Navy & Lavender·`hd2-theme`·Typography·Favicon 유지 | `tokens.css` 브랜드 토큰 무변경(색·로고 기하), 공식 테마 런타임 그대로 | QA-16 |

변경 파일: `src/components/{Overlay,NavDrawer,ContextBar,SubNav,DocumentSheet,StatusBar,AppHeader,NavTabs,MarkdownView}.tsx`, `src/app/useSubView.ts`, `src/workspaces/**`, `src/visualizations/{IntelligenceRadar,MetricGrid}.tsx`, `src/styles/{shell,components,workspaces,tokens}.css`, `index.html`, `public/og/*`, `scripts/{qa-wo-ui-final,qa-wo-final-qa,compare-wo-final,build-og}.mjs`.
삭제: `src/components/{MobileDrawer,ContextPanel,WorkspaceHeader,Modal}.tsx` (Overlay/Sheet/ContextBar로 대체).

---

## 4. 레이아웃 비교 — Viewport × Workspace (Main Content Occupancy %, Light)

`Main Content Occupancy = 선언된 콘텐츠 영역(`[data-region="workspace-body"]`)의 가시 높이 ÷ App Viewport 높이 × 100`.
(WORK ORDER의 MAIN WORKSPACE 밴드 = Sub-nav 아래 ~ Footer 위 영역)

| Viewport | overview | research | benchmarks | publications | evidence | roadmap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| fhd (1920×1080) | 73.96 → 87.41 | 69.24 → 83.52 | 69.77 → 83.52 | 72.55 → 87.41 | 72.73 → 87.41 | 55.22 → 87.41 |
| laptop (1366×768) | 66.62 → 86.07 | 56.97 → 81.38 | 57.72 → 81.38 | 61.63 → 86.07 | 61.89 → 86.07 | 37.65 → 86.07 |
| compact (1280×720) | 64.56 → 85.14 | 54.48 → 80.14 | 55.28 → 80.14 | 59.44 → 85.14 | 59.72 → 85.14 | 34.26 → 85.14 |
| tablet (768×1024) | 75.59 → 86.72 | 63.67 → 82.62 | 64.23 → 82.62 | 57.79 → 86.72 | 71.66 → 86.72 | 53.97 → 86.72 |
| mobile-l (430×932) | 73.18 → 86.59 | 53.65 → 82.08 | 57.48 → 82.08 | 51.34 → 86.59 | 66.58 → 86.59 | 45.5 → 86.59 |
| mobile (390×844) | 66.14 → 85.19 | 48.58 → 80.21 | 52.81 → 80.21 | 46.03 → 85.19 | 60.72 → 85.19 | 39.58 → 85.19 |
| mobile-s (375×667) | 57.16 → 83.96 | 34.93 → 78.56 | 40.29 → 78.56 | 31.71 → 83.96 | 50.3 → 83.96 | 18.79 → 83.96 |
| mobile-min (320×568) | 46.52 → 81.16 | 20.42 → 74.82 | 29.89 → 74.82 | 12.9 → 81.16 | 41.64 → 81.16 | — → 81.16 |

- 320×568 `roadmap`의 Before 값은 측정 불가(1열 스택에서 그리드가 0 높이로 접혀 `.roadmap-grid` 가시 영역이 0) — `—`로 표기했습니다.
- 가장 작은 화면에서도 After는 **74.82% 이상**, 390 기준 **80.21% 이상**입니다.

### 4.1 Shell 밴드 높이 (실측, Light)

| 항목 | 1920×1080 | 1366×768 | 390×844 | 320×568 |
| --- | ---: | ---: | ---: | ---: |
| Brand Header | 52 | 44 | 46 | 44 |
| Context Bar | 36 | 30 | 32 | 30 |
| Sub Navigation (Research/Benchmarks/Evidence) | 34 | 32 | 34 | 32 |
| Footer | 26 | 23 | 25 | 24 |
| Main Workspace(콘텐츠) | 83.52% | 81.38% | 80.21% | 74.82% |

워크오더 §4의 예산(Header 44~52 / Context 32~40 / Sub-nav 32~36 / Footer 22~28) 안에 모두 들어옵니다.

---

## 5. 스크롤 실태 (FIX-06)

| 화면 | Before | After |
| --- | ---: | ---: |
| Mobile Overview — Workspace 스크롤 필요량 | 1103px | **0px** |
| Mobile 320 Benchmarks — Workspace 스크롤 필요량 | 761px | **0px** |
| 48개 화면(8 viewport × 6 workspace) 전체 | — | **Workspace 스크롤 0px, 문서 스크롤 0px, 가로 오버플로 0px** |

허용된 내부 스크롤만 남았습니다: 장문 Reader(`.reader__scroll`, 예: PR-001 2210px), 대형 표(`.table-scroll`), Metric 그리드(`.metric-grid`), 상세 Sheet(`.sheet__body`). 이들은 화면 안에서 스크롤되며 페이지는 움직이지 않습니다.

---

## 6. QA-01 ~ QA-22 결과

| ID | 검증 항목 | 결과 | 실측 근거 |
| --- | --- | --- | --- |
| QA-01 | Navigation | **PASS** | 데스크톱 탭 6/6 해시 일치, 모바일 Drawer 6/6 해시 일치 + 선택 후 자동 닫힘 |
| QA-02 | Drawer | **PASS** | 5개 폰 폭 × 3 화면 = 15회 오픈 측정, 패널이 헤더 위에서 시작(전체 높이), 패널 내부에 본문 요소 0개, Backdrop이 뷰포트 전체 커버 — 결함 0/15 |
| QA-03 | Overlay | **PASS** | Backdrop 클릭·Close 버튼·Escape·메뉴 선택 모두 닫힘, Context Details도 동일 |
| QA-04 | Header | **PASS** | 헤더 52/44/44/52/46/46/44/44px, 중복 내비게이션 0, Hero 노드 0, Context Bar ≤40px |
| QA-05 | Badge | **PASS** | 8 viewport × 6 route = 48개 헤더 상태에서 배지 2행 이상 0건, 최소 배지 글자 10.5px |
| QA-06 | Hero | **PASS** | `.detail-head` 0개, 설명문 요소 0개, Context Bar 36px, 본문이 y=104에서 시작 |
| QA-07 | Occupancy | **PASS** | Desktop 최저 80.14% (목표 80), Mobile 최저 74.82% (목표 70) |
| QA-08 | Body Scroll | **PASS** | 48화면에서 휠 입력 후 `scrollY` 0, 문서 scrollHeight 여유 0, 가로 오버플로 0px |
| QA-09 | Content Visibility | **PASS** | 48화면 360개 컨트롤을 중심점 `elementFromPoint`로 검사 — 가려짐/잘림 0 |
| QA-10 | Sub Navigation | **PASS** | Research 탭 6/6이 `?view=`를 바꾸고 `aria-pressed` 반영, 모바일 `<select>` 6/6 동일 |
| QA-11 | Radar | **PASS** | 링 5개, 데이터 폴리곤 0, 마커 0, ECharts 캔버스 0, Legend `N/A/N/A/N/A`, 축 6개, `Benchmark Pending` 안내 |
| QA-12 | Chart Resize | **PASS** | 826×793 → 538×516 → 312×300 → 220×211 → 120×115로 재계산, 5개 크기 모두 축 라벨 6/6이 패널 안에 있음 |
| QA-13 | Share | **PASS** | 8 viewport × 2 route = 16회, 공유 버튼이 헤더 안(`position: static`)에 있고 패널·차트·표와 겹침 0 |
| QA-14 | Footer | **PASS** | 26px(데스크톱) / 25px(모바일), 1행 |
| QA-15 | Reader | **PASS** | Reader 내부만 스크롤(페이지 0px), TOC 버튼 활성(문서 h2/h3 9개), `← Archive` 복귀, 목록은 Reader 열림 시 숨김 |
| QA-16 | Theme | **PASS** | Light `#FAFAFD / #8B6CE8`, Dark `#0B1020 / #A78BFA`, 공식 `#hd2ThemeToggle.is-docked` 유지, Skew Mark `matrix(...)` 유지 |
| QA-17 | OG Image | **PASS** | `GET /Research-Hub/og/research-hub-og.png` → 200, `image/png`, **1200×630**, 98,230 bytes |
| QA-18 | OG Metadata | **PASS** | `<title>Research Hub \| HD2Lab`, `og:title`=`HD2Lab \| Research Hub`, og/twitter/canonical 15종 정적 태그, 이미지 URL 절대 HTTPS |
| QA-19 | Browser History | **PASS** | 뒤로: `#/publications` → `#/research` → `#/overview`, 앞으로 복원, Sub-view(`?view=cost`)도 히스토리 항목으로 동작 |
| QA-20 | Mobile Safari | **UNVERIFIED** | 이 환경에 iOS 기기가 없고 Playwright WebKit도 호스트 라이브러리(`libgstreamer-1.0`, `libgtk-4`, `libgdk_pixbuf-2.0`, `libcairo-gobject`) 부재로 실행 불가. Chromium에서 `100dvh` 셸·`env(safe-area-inset-*)`·회전 재계산 코드 경로만 확인 |
| QA-21 | Accessibility | **PASS** | dialog 열림 시 포커스 진입, Tab이 패널 안에서 순환, 닫힐 때 `menu-button`으로 복원, 24px 미만 터치 타깃 0/10, 200% 텍스트 확대 시 가로 오버플로 0px |
| QA-22 | Regression | **PASS** | KPI 4 · 6축 · 지표 6행 × 3그룹(18개 N/A) · 문서 2 · 실험 3 · 로드맵 8단계 — 데이터 무변경 |

Runtime: **콘솔 오류 0 · 실패 요청 0** (모든 실행에서 수집).

### 6.1 Benchmark 시각화 (FIX-08)

- Before: 빈 격자 중앙에 `--accent` 색 2px 원(가짜 0점 마커)이 있었습니다.
- After: 격자(링 5 + 축 6 + 눈금 20~100)만 존재. 데이터 폴리곤·마커·툴팁·캔버스 모두 생성되지 않으며, Legend는 `N/A`, 패널 하단에 `Benchmark Pending — 아직 측정된 실행이 없습니다.`를 표시합니다.
- 픽셀 검증은 캔버스 유무(0개)와 `elementFromPoint`로 확인했고, Light/Dark·리사이즈·Workspace 전환 후에도 동일합니다.

---

## 7. 신규 OG Thumbnail (FIX-09)

- **제작 방식**: `scripts/build-og.mjs`가 공식 토큰(Soft Iris / Navy & Lavender)으로 SVG를 코드로 생성하고 Chromium으로 1200×630 PNG로 래스터화합니다. 생성형 이미지·스톡 이미지·외부 리소스 없음.
- **구성**: 공식 Skew Mark(17×22, 3px/2px, skewY −23° 기하를 2.4배로 재현) · `HD2Lab` Wordmark · `Research Hub` · Intelligence Scorecard(측정 전 상태: 격자만, `N/A`, `NOT MEASURED · NO SCORE PUBLISHED`) · `R-001 / Phase 0 / Benchmark Pending` 상태 칩 · `BEYOND DIMENSIONS.` · `hyangdan2.github.io/Research-Hub`
- **산출물**: `public/og/research-hub-og.svg`(벡터 원본), `public/og/research-hub-og.png`(1200×630)
- **공개 URL**: `https://hyangdan2.github.io/Research-Hub/og/research-hub-og.png`
- **메타(정적 HTML)**: `og:title`, `og:description`, `og:image`(+`:type`/`:width`/`:height`/`:alt`), `og:url`, `og:type`, `og:site_name`, `twitter:card`(summary_large_image)/`title`/`description`/`image`/`image:alt`, `canonical`, 공식 favicon(svg/32px/ico), `<title>` = `Research Hub | HD2Lab`
- **캐시 갱신**: 이미지 URL에 `?v=20261206`을 붙였습니다. 이후 교체 시 `v` 값만 올리면 됩니다(OG image 캐시는 플랫폼별로 남으므로 2~7일 지연 가능). 파일명 교체 방식도 가능하나 이번에는 쿼리 버전을 사용했습니다.
- **검증**: QA-17(서버 응답·PNG 시그니처·크기), QA-18(정적 태그). GitHub Pages 하위 경로에서 정상 로딩됩니다.
- **제약**: HashRouter 기반 개별 문서의 OG는 크롤러가 구분하지 못합니다(워크오더 §9에 명시된 한계). 문서별 미리보기가 필요하면 정적 공유 진입 페이지를 별도 생성해야 하며, 이번 범위에는 포함하지 않았습니다.

---

## 8. 브랜드 보존 (FIX-10)

- `tokens.css`의 색·타이포·로고 관련 값은 그대로입니다(Light `--bg #FAFAFD`, `--surface #FFFFFF`, `--border #E8E4F2`, `--text #1D192B`, `--accent #8B6CE8`; Dark `#0B1020 / #12192E / #253154 / #EEF2FF / #A78BFA`). 새 브랜드 색이나 로고를 만들지 않았습니다.
- `.mark` 기하(17×22, 3px/2px, `skewY(-23deg)`), `.brand-name` 25px/800/-1.5px, 접미어 규칙(≤650 → 22px, ≤420 → 21px, ≤360 → 숨김)은 `docs/BRAND_PROVENANCE.md` §4.2 그대로 유지했습니다.
- 공식 `hd2-theme.js` / `hd2-share.js` / `hd2-theme.css` / `hd2-share.css` / favicon은 **바이트 무수정**입니다(테스트 `tests/theme.test.ts` 포함).
- 변경된 것은 셸의 레이아웃 토큰(`--header-h`, `--status-h`, `--context-h`, `--subnav-h`, `--header-bg`)과 배치뿐입니다.

---

## 9. 재현 방법

```bash
npm ci
npm run build

# 레이아웃 계측 + 대표 화면 캡처 (8 viewport × 6 route × Light/Dark)
node scripts/qa-wo-ui-final.mjs --out=./qa/before --label=before   # 기준선 빌드에서
node scripts/qa-wo-ui-final.mjs --out=./qa/after  --label=after

# QA-01 ~ QA-22 수락 매트릭스 (섹션 단위 실행 가능)
node scripts/qa-wo-final-qa.mjs --out=./qa/after --name=qa-a --only=QA-01,QA-03,QA-04,QA-06
node scripts/qa-wo-final-qa.mjs --out=./qa/after --name=qa-b --only=QA-02,QA-05
# … QA-22까지. 전체를 한 번에 돌리면 10분 이상 걸립니다.

# Before/After 비교표 생성
node scripts/compare-wo-final.mjs --before=./qa/before --after=./qa/after

# OG 썸네일 재생성 (SVG → PNG)
node scripts/build-og.mjs

npm run typecheck && npm run test && npm run validate:data && npm run qa:negative && npm run audit:public
```

Chromium 경로는 `CHROMIUM_PATH`, 추가 라이브러리는 `LD_LIBRARY_PATH`로 지정합니다(이 환경은 `/workspace/.libs`).

---

## 10. 미해결 · 제한 사항

1. **QA-20 실제 iOS Safari — UNVERIFIED.** 실기기 검증 없이는 Dynamic Viewport·Safe Area·Drawer 동작을 PASS로 표기하지 않습니다. Chromium에서 `100dvh`, `env(safe-area-inset-*)`, orientation 재계산 코드 경로만 확인했고, **WebKit 시뮬레이션도 호스트 라이브러리 부재로 실행하지 못했습니다**. 실기기 확보 시 동일 스크립트를 WebKit/iOS에서 실행하면 됩니다.
2. **문서별 OG 미리보기 미지원** — HashRouter 특성상 정적 크롤러는 한 가지 메타만 봅니다. 필요 시 정적 공유 진입 페이지를 별도 생성해야 합니다.
3. **모바일 Overview의 상태·최근 문서**는 별도 패널 대신 ⓘ Context Details 안에 있습니다(320×568에서 대시보드 4개 카드를 무스크롤로 배치할 수 없어 우선순위에 따라 이동). 모든 항목은 1탭 거리에 있으며 링크로 이동합니다.
4. **320px에서 Benchmark 그룹 헤더**(`AGCORE FULL INTELLIGENCE`)는 좁은 열 폭 때문에 단어 중간에서 줄바꿈됩니다. 값(N/A)은 잘리지 않습니다.
5. **`scripts/qa-browser.mjs`**는 Phase 4 당시 셸 마크업을 전제로 작성되어 현재 UI에서는 통과할 수 없습니다. 파일은 그대로 두되, 이제 **새 러너 두 개를 호출하는 위임 스크립트**로 바꿔 기존 명령(`npm run qa:browser`)과 Pages 워크플로 6단계가 계속 동작하도록 했습니다(`--shots`/`--json`/`--md` 인자 유지). `docs/QA_REPORT.md`는 R1.0.0 Phase 4 시점 기록으로 남겨 두었습니다(문서 상단에 대체 안내 추가).
6. `main` 머지·프로덕션 배포는 **하지 않았습니다**(PO 승인 대기, Draft PR).

---

## 11. 브랜치 / 커밋 / PR

- 브랜치: `fix/wo-rh-ui-final-correction` (기준선 `origin/main` `4da261a`)
- 커밋 (author = committer = `HD2 <chunxiang2022@gmail.com>`)
  - `124200a95ccabd6e4752197a58357c51d4d02b29` — `fix(ui): rebuild the application shell per WO-RH-UI-FINAL-CORRECTION`
  - `d9ff81448d2319da616f300bb384fd511dd82d18` — `docs(qa): record WO-RH-UI-FINAL-CORRECTION measurements and QA matrix`
  - `55cc3d8` — `test(qa): delegate qa-browser to the shell and acceptance runners`
- Draft PR: **#1** https://github.com/HyangDan2/Research-Hub/pull/1 — `WO-RH-UI-FINAL-CORRECTION: Research Hub UI 전면 교정 (R1.0.0-rc.1)` (base `main`, Draft)
- 산출물(스크린샷·측정 JSON·QA 매트릭스): 워크스페이스 `downloads/research-hub-ui-fix/` (`before/`, `after/`, `comparison.md`, `qa-matrix.json`, `research-hub-og.png`) — 저장소에는 스크립트와 OG 산출물만 포함
