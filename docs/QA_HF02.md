# QA_HF02 — Research Hub Workspace Optimisation (WO-RH-HF02)

작업 브랜치 `fix/hf02-workspace` · 기준 `main @ 9ac693b12d82a8b96d6d03c6bae5208aac96dabc` · 커밋 작성자 `HD2 <chunxiang2022@gmail.com>`
검증일 2026-12-10 · 브라우저 Chromium 1254 (headless) · 저장소 QA 컨테이너

> **상태: 2026-12-10 PO 승인으로 `main` 머지(PR #4 · squash `2c78133`)·Pages 배포 완료. 라이브 스모크 결과는 §13.**

---

## 1. 결과 요약

| 항목 | 결과 |
| --- | --- |
| HF02 자체 QA (QA-01~20) | **20 / 20 PASS** — `docs/qa/hf02/results.json` |
| 기존 R100 QA (QA-01~22 + QA-SELF) | **22 / 22 PASS** — `docs/qa/r100/results.json` |
| 점유율 실측 | 고정 Sidebar **0%**, Main 폭 **100%(내부 콘텐츠 95.1~98.3%)**, 높이 Desktop **81.5~90.4%** / Mobile **81.5~91%**, Drawer Shift **0px** |
| Pagination 경계 | 0 / 1 / 10 / 11 / 25 / 100행 전부 **≤10행**, 라벨·페이지 수 정확 (`tests/pagination-boundaries.test.tsx`, 12/12) |
| 데이터 계약 | `schemaVersion 1.0 → 1.1`, `validate:data` **0 error 0 warning**, 음성 케이스 6/6 |
| 단위·통합 테스트 | **101 / 101 PASS** (10 files) |
| 공개 산출물 보안 감사 | **PASS** (119 files, `--strict`) |
| 스크린샷 | Before 24장 · After 80장 (9 viewport + 844×390 가로, Light/Dark) |

---

## 2. Root Cause Analysis — 왜 워크스페이스가 좁았나

| # | 원인 | 코드 근거 (Before) | 결과 |
| --- | --- | --- | --- |
| RC-1 | 목록이 **고정 좌측 Grid Column**이었다 | `shell.css` `.workspace--split { grid-template-columns: minmax(220px,268px) minmax(0,1fr) }` | 1440px에서 본문 폭 **74.7%**, 화면의 **18.6%**를 상시 목록이 차지 |
| RC-2 | 목록이 **모바일에서만** Drawer로 바뀌었다 | `components.css` `@media (max-width: 930px)` 안에만 `.context-panel { position: fixed }` | 데스크톱에서는 접을 수 없어 문서 폭이 영구히 손실 |
| RC-3 | 모든 Workspace가 **Hero + Badge + Action + 별도 Sub-nav 행**을 가졌다 | `WorkspaceHeader.tsx` + `workspace-main--three`(3행 Grid) | 헤더·설명·배지·버튼·탭이 세로로 5줄을 먹고 본문이 그만큼 줄어듦 |
| RC-4 | 글로벌 내비가 **1180px 이하에서 두 번째 행으로 접혔다** | `shell.css` `@media (max-width:1180px) { grid-template-areas: "brand . actions" "nav nav nav" }` | 헤더 높이가 늘고 본문이 다시 줄며, Global Nav Row가 별도로 존재 |
| RC-5 | 문서 아카이브가 **전량 렌더 · 날짜 정렬 없음** | `PublicationsWorkspace`(전 문서 flatMap, `date` 내림차순만), `ContextPanel`(slice 없음) | 항목이 늘면 목록·표가 한 번에 렌더되고 “최근 것”이 항상 첫 화면이라는 보장이 없음 |
| RC-6 | 목록 항목에 **갱신 시각이 없었다** | `PublicationSchema`에 `date`만, `ResearchSchema.updatedAt`은 날짜, Suite/Run은 시간만 | “최신순”을 구현할 공통 기준이 없어 화면마다 다른 순서 |
| RC-7 | Markdown 뷰어가 **HD2Markdown Viewer와 계약이 달랐다** | `lib/markdown.ts` (TOC 없음, 코드 하이라이트 없음, frontmatter 없음, 상대 이미지 미해석) | `?url=`로 넘겼을 때와 이 화면의 렌더 결과가 달라 보임 |

**교정 방향**: RC-1·2 → 전 해상도 Overlay Drawer(WP-02), RC-3 → 한 줄 Context Bar + Info Sheet(WP-03),
RC-4 → 헤더 한 행 + Drawer 통합(WP-01), RC-5·6 → `updatedAt` 계약 + latest-first + Pagination(WP-04·05·06),
RC-7 → Viewer 계약 정합(WP-07). 셸은 `100dvh` 3행 구조를 유지하고 여백·chrome만 줄였다(WP-08).

---

## 3. WP 준수 내역

### WP-01 Global Navigation 통합
- `AppHeader`는 `brand → global tabs → actions(테마/HQ/GitHub/Hamburger)`의 **한 행**입니다. `1180px` 이하에서 탭만 Drawer로 이동하며 **두 번째 행이 생기지 않습니다**. 헤더 높이는 기준선 88px에서 **76px로 감소**(증가 금지 조건 충족).
- Drawer(`MobileDrawer`)는 `Workspaces`(6개) + `현재 Workspace 하위 메뉴`(Research 섹션 / Benchmark 뷰 / Publications 목차 / Evidence 트랙 …)를 한 곳에 그룹으로 담고, 항목 선택 시 자동 닫힘. 별도 Dropdown/추가 Hamburger 없음.
- 활성 Workspace는 `.nav-tab.is-current`로 강조(`aria-current`).

### WP-02 Context Sidebar → Drawer
- `ContextPanel`은 **모든 해상도에서 `position: fixed` 좌측 Overlay Drawer**. `workspace--split` 고정 Column은 제거했습니다(테스트: `grid-template-columns`가 1열, `staticPanels = 0`).
- 기본 닫힘, 좌/우 Drawer 동시 개방 불가(`DrawerProvider` 상태 머신), Backdrop·Escape·Close·항목 선택 시 닫힘, 선택 상태(`is-current`) 유지, Focus는 Drawer 안으로 들어가고 opener로 복귀.
- 개폐 시 Main 기하 변화 **0px**(QA-05, 1440/390 실측).

### WP-03 Hero 제거
- `WorkspaceHeader` 삭제. Research/Benchmarks/Publications/Evidence/Roadmap은 **한 줄 Context Bar**(`[자료 목록] Title [Sub Tabs] [Info]`, 모바일 `[자료 목록] Title · SubTab [Info]`)로 통합.
- 설명·Badge(1행)·Revision·Metadata·조건 버튼·트랙 전환은 **Info Sheet**로 이동. `Overview` Hero는 그대로.
- Bar 높이 42px, 한 행(중심 정렬)임을 QA-06이 확인.

### WP-04 Latest-first
- 공통 모듈 `src/lib/collection.ts` — `updatedAt` 내림차순, 동률은 **ID 오름차순 안정 정렬**, 결측은 맨 뒤 `Unknown`, 현재 시각 채우기 금지.
- 적용: Research, Benchmark Suite, Benchmark Run, Publications, Experiments(연결 Run의 `startedAt`), Evidence Artifacts(`reviewedAt`), Recent Updates. 로드맵 단계·평가 축·TOC는 고정 순서 유지.
- 최초 진입 시 최신 항목 자동 선택(Research/Benchmarks/Evidence/Roadmap은 최신 트랙으로 `replace` 이동, Publications는 최신 문서 선택). Deep Link·직접 선택 우선.

### WP-05 Pagination
- `src/lib/pagination.ts` + `Pagination.tsx`. 목록 Drawer·DataTable 모두 **페이지당 최대 10개**, 라벨 `1–10 of 37`, `‹ n / N ›`.
- 검색어/필터 변경 시 1페이지 복귀. 무한 스크롤·Show All 없음.

### WP-06 Last Updated 계약
- `schemaVersion 1.0 → 1.1`. Research: `createdAt`, `updatedAt`(ISO date/date-time), `revision`. Publications: `publishedAt`, `createdAt`, `updatedAt`.
- 마이그레이션은 `scripts/migrate-hf02-dates.mjs` — 값은 **이미 저장소에 있는 사실**만 사용(연구 시작일, 발행일, 문서 파일의 실제 커밋 시각). 재빌드/재배포로 `updatedAt`이 바뀌지 않습니다(QA-12가 benchmark/evidence 타임스탬프 불변을 확인).

### WP-07 HD2Markdown Viewer Compatibility
- `lib/markdown.ts`를 Viewer(PKPilot0008 @ df7c379) 계약에 맞춤: GFM 표(스크롤 래퍼), Task List(disabled checkbox), Heading id + TOC, 코드 언어 배지 + highlight.js, YAML frontmatter 카드, 상대 이미지 경로 해석, Unicode/Hangul, DOMPurify.
- Publications Info Sheet에 **HD2Markdown Viewer에서 열기(`?url=`)**, **원본 Markdown**, **다운로드**.
- `src/domain/viewerBundle.ts` — `posts/{slug}-{hash8}.md`, `assets/{hash12}.{ext}` 번들을 기존 파일로 되돌리는 어댑터(이동·복제 없음).

### WP-08 Main Workspace 최대화
- `100dvh` 3행 셸, `html/body/#root/.app-shell` 스크롤 없음, 상태바 **한 줄 28px**, 안전 영역(`env(safe-area-inset-*)`), 가로 844×390 대응, 긴 문서는 `.reader__scroll` 내부에서만 스크롤.
- 워크스페이스 여백을 `clamp(8px, 1.1vw, 16px)`로 줄여 내부 콘텐츠 폭이 **95% 이상**이 되게 했습니다.

### WP-09 Brand 보존
- Skew Mark(17×22, 3px/2px, `skewY(-23deg)`), Wordmark `HD2Lab`, `Research Hub`, Soft Iris / Navy & Lavender 토큰, 공식 `hd2-theme.js` 스위치(`hd2-theme`, `hd2-theme-change`), favicon/OG, `Beyond Dimensions.` **모두 불변**(QA-18, QA-01~07 R100).

---

## 4. Workspace Occupancy 실측 (DOM Bounding Box)

`node scripts/hf02-audit.mjs --phase=after --full` · 원본 `docs/qa/hf02/after/occupancy.json`
“Main 영역” = Header 아래·Footer 위 전체(한 줄 Context Bar 포함), “내부 콘텐츠” = Bar를 제외한 본문 박스.

| Viewport | 유형 | Main 폭 × 높이 | 내부 콘텐츠 폭 × 높이 | 고정 Sidebar | Drawer Shift |
| --- | --- | --- | --- | --- | --- |
| 1920×1080 | Desktop | 100% × 90.4% | 98.3% × 84.1% | 0% | 0px |
| 1440×900 | Desktop | 100% × 88.4% | 97.8% × 80.9% | 0% | 0px |
| 1366×768 | Desktop | 100% × 86.5% | 97.8% × 77.6% | 0% | 0px |
| 1280×720 | Desktop | 100% × 85.6% | 97.8% × 76.1% | 0% | 0px |
| 768×1024 | Tablet | 100% × 91.0% | 96.9% × 85.0% | 0% | 0px |
| 430×932 | Mobile | 100% × 90.1% | 95.1% × 83.5% | 0% | 0px |
| 390×844 | Mobile | 100% × 89.1% | 95.1% × 81.8% | 0% | 0px |
| 320×568 | Mobile | 100% × 83.8% | 95.3% × 72.9% | 0% | 0px |
| 844×390 | Landscape | 100% × 81.5% | 97.2% × 67.2% | 0% | 0px |

**Before(기준선)** — 1440×900 Split Workspace: Main **74.7% × 80.9%**, 고정 Sidebar **18.6%**; 390×844는 이미 Drawer(94.1% × 79.1%).
**KPI 판정**: 고정 Sidebar 0% ✓ · Main 폭 ≥95% ✓(내부 콘텐츠 최소 95.1%) · Main 높이 Desktop ≥80% ✓(최소 81.5%) · Mobile ≥70% ✓ · Drawer Shift 0px ✓ · 페이지당 ≤10 ✓ · 접근 불가 Nav 0 ✓.
가로 844×390에서 Bar를 제외한 콘텐츠 높이는 67.2%입니다 — 390px 높이에 Header·Bar·Footer가 모두 필요한 결과이며, 문서 스크롤은 Reader 내부에서만 일어납니다.

---

## 5. Before / After Screenshots

- 저장소: `docs/qa/hf02/before/shots/`(24장) · `docs/qa/hf02/after/shots/`(80장)
- 열기 편한 사본: `/workspace/downloads/research-hub-hf02/before/`, `/workspace/downloads/research-hub-hf02/after/`
- Before: 1440×900·390×844 × Light/Dark × 6 Workspace
- After: 위와 동일 + 1920×1080·1366×768·1280×720·768×1024·430×932·320×568·844×390(Light/Dark, 4개 대표 Workspace는 JPEG)

| 비교 | Before | After |
| --- | --- | --- |
| Research 데스크톱 Light | `before/shots/before-research-1440x900-light.png` | `after/shots/after-research-1440x900-light.png` |
| Research 데스크톱 Dark | `before/shots/before-research-1440x900-dark.png` | `after/shots/after-research-1440x900-dark.png` |
| Benchmarks 모바일 Light | `before/shots/before-benchmarks-390x844-light.png` | `after/shots/after-benchmarks-390x844-light.png` |
| Publications 모바일 Dark | `before/shots/before-publications-390x844-dark.png` | `after/shots/after-publications-390x844-dark.png` |
| Overview 1920 Light | `before/shots/before-overview-1440x900-light.png` | `after/shots/after-overview-1920x1080-light.jpg` |

---

## 6. HF02 QA-01 ~ QA-20

`node scripts/qa-hf02.mjs` — 원본 `docs/qa/hf02/results.json`, 요약 `docs/qa/hf02/summary.md`

| ID | 검사 | 결과 | 근거 |
| --- | --- | --- | --- |
| QA-01 | Global Navigation 한 행, 별도 Row 없음 | PASS | 1920/1440/1366에서 brand·nav 중심 y 동일, 탭 6개, header 76px |
| QA-02 | 모바일: Global + Sub Nav 통합 Drawer, 선택 시 닫힘 | PASS | 390/768/1120: 헤더 탭 0, Hamburger 1, `<select>` 0, Drawer global 6 + sub ≥6, 선택 후 닫힘 |
| QA-03 | Context Panel 전 해상도 Overlay, 고정 Sidebar 0% | PASS | `.context-panel` position fixed, 기본 닫힘, Grid 1열, 선택 유지 |
| QA-04 | 동시 개방 금지·Backdrop/Escape/Close/선택 닫힘·Focus 복귀 | PASS | 1440 단독 개방, 390 상호 배타, Escape/Backdrop/선택 닫힘 |
| QA-05 | Drawer 개폐 Layout Shift 0px | PASS | 1440/390: main·content delta 전부 0 |
| QA-06 | Hero 제거·한 줄 Bar·Info Sheet | PASS | 5개 Workspace bar 42px·1행, `.detail-head` 0, Info Sheet 배지/설명/메타 8행, Overview Hero 유지 |
| QA-07 | Latest-first (연구·Suite·문서·Run·실험·최근) | PASS | R-004 → R-001, PR-007 → …, 날짜 내림차순·동률 ID, Unknown 실험 존재 |
| QA-08 | 최초 진입 최신 자동 선택, Deep Link·직접 선택 우선 | PASS | `/research|/benchmarks|/evidence` → `/R-004`, `#/research/R-001` 유지, 수동 선택 반영 |
| QA-09 | Pagination ≤10행·라벨·페이지 수 | PASS | Drawer 4/7/6행, 단일 페이지에서 next 비활성 |
| QA-10 | Search/Filter 변경 시 1페이지 복귀 | PASS | `PR-007` 검색 → `1–1 of 1`, page 0, 해제 시 복원 |
| QA-11 | 경계 0/1/10/11/25/100 | PASS | `tests/pagination-boundaries.test.tsx` 12/12, 각 페이지 ≤10행 전체 순회 |
| QA-12 | Last Updated 계약(ISO·실제 변경 시에만) | PASS | schemaVersion 1.1, 문서별 updatedAt 상이, benchmark/evidence 타임스탬프 불변, 미래 시각 없음 |
| QA-13 | 결측 날짜는 Unknown | PASS | `/evidence/R-001` 3개 실험 모두 Unknown, NaN/Invalid Date/undefined 없음 |
| QA-14 | Markdown 호환(표·TOC·코드·KaTeX·Unicode·Sanitize) | PASS | PR-007 표 9/래퍼 9, heading id=TOC, 코드 하이라이트, TOC 점프 스크롤, PR-001 KaTeX 0 error |
| QA-15 | Viewer 계약(`?url=`·원본·다운로드) | PASS | `?url=` 디코드 = 게시된 `.md` 절대 URL, 원본 HTTP 200, download 속성, 번들 어댑터 단위 테스트 |
| QA-16 | 점유율 KPI | PASS | §4 표 (Sidebar 0%, 콘텐츠 폭 ≥95.1%, 높이 ≥81.5%) |
| QA-17 | 가로/세로·Safe Area | PASS | 844×390: 문서 overflow 0, Main 81.5%, Bar·Footer·Drawer 동작 |
| QA-18 | Brand 보존 | PASS | Mark 17×22/3px/skew, Wordmark·Suffix·Slogan·Favicon·OG·공식 스위치, 토큰 2종 |
| QA-19 | Keyboard·Focus | PASS | Skip link 첫 스톱, Drawer Focus Trap(24 Tab 유지), Escape 후 opener 복귀 |
| QA-20 | 공개 표면(보안·Console·잘림·Nav) | PASS | audit 119 files 0 findings, 5 route/viewport 잘림 0, Console error 0 |

---

## 7. Pagination 경계 테스트

| 총 행 | 페이지 | 페이지당 최대 | 라벨 | 전체 순회 |
| --- | --- | --- | --- | --- |
| 0 | 1 | 0 | `0 of 0` | ✓ |
| 1 | 1 | 1 | `1–1 of 1` | ✓ |
| 10 | 1 | 10 | `1–10 of 10` | ✓ |
| 11 | 2 | 10 | `1–10 of 11` | ✓ |
| 25 | 3 | 10 | `1–10 of 25` → `11–20` → `21–25` | ✓ |
| 100 | 10 | 10 | `1–10 of 100` → … → `91–100` | ✓ |

공개 데이터의 최대 목록은 Publications 7건이라 실제 화면에서는 1페이지입니다. 그래서 경계는 **렌더 수준 테스트**(`ContextPanel`을 0/1/10/11/25/100행으로 렌더)로 고정했습니다.

---

## 8. HD2Markdown Compatibility Matrix

기준: PKPilot0008 `main @ df7c379` (markdown-it + highlight.js + DOMPurify).

| 기능 | Viewer | Research Hub HF02 | 비고 |
| --- | --- | --- | --- |
| GFM 표 | ✓ (`.table-wrap`) | ✓ (`.table-wrap` + 가로 스크롤) | 정렬은 `class="align-*"` |
| 취소선/자동 링크 | ✓ | ✓ (marked gfm) | `linkify` 옵션 차이는 아래 |
| Task List | ✓ disabled checkbox | ✓ disabled checkbox + `.task-list`/`.task-item` | input은 checkbox 외 제거 |
| YAML Frontmatter | ✓ 메타 카드 | ✓ 접이식 카드 + `frontmatter` 반환 | 현재 공개 문서엔 frontmatter 없음 |
| Heading id / TOC | ✓ | ✓ slug(한글 유지) + 중복 `-2`, Reader TOC + Drawer 목차 | |
| Code Block | ✓ 언어 배지 + highlight.js | ✓ 언어 배지 + highlight.js(11개 언어 등록) | 미등록 언어는 escape만 |
| 상대 이미지 | ✓ 문서 기준 해석 | ✓ `resolveRelativeAsset` → `data/...` | 원격/`data:`는 그대로 |
| KaTeX | (viewer 범위 밖) | ✓ `$…$`, `$$…$$` | 기존 호환 유지 |
| Unicode/한글 | ✓ | ✓ | 테스트 포함 |
| HTML Sanitization | DOMPurify | DOMPurify (script/iframe/form/style 제거) | |
| `?url=` 열기 | ✓ | ✓ Publications Info Sheet 버튼 | 절대 URL 인코딩 |
| Export 번들 `posts/{slug}-{hash8}.md`, `assets/{hash12}.{ext}` | ✓ | ✓ Path Resolver/Adapter (`viewerBundle.ts`) | 기존 파일 이동·복제 없음 |
| **차이** | markdown-it `html:true`, typographer, linkify | marked + `breaks:true`, 원문 HTML은 sanitize 후 통과 | 문단 줄바꿈·타이포그래피가 다를 수 있음(공개 문서엔 영향 없음, QA-14 확인) |
| **차이** | 뷰어 전용 UI(복사·ZIP/PDF 내보내기) | 없음(원본 MD·Viewer 열기로 위임) | 제품 범위 밖 |

---

## 9. Schema Migration Report (1.0 → 1.1)

| 파일 | 추가/변경 | 값의 출처 |
| --- | --- | --- |
| `manifest.json`, `research.json`, `benchmark.json`, `evidence.json`, `publications.json` | `schemaVersion: "1.1"` | 상수 |
| `research.json` | `createdAt` | `startedAt` (연구 착수일) |
| `research.json` | `updatedAt` | 기존 편집 값 유지, date·date-time 모두 허용 |
| `research.json` | `revision: "1.0"` | R1.0.0 발행 기준 첫 부여 |
| `publications[]` | `publishedAt` | 기존 `date` |
| `publications[]` | `createdAt` | 그 `.md` 파일의 첫 커밋 시각 |
| `publications[]` | `updatedAt` | 그 `.md` 파일을 실제로 바꾼 마지막 커밋 시각 |

- ID·경로·`evidenceIds`/`benchmarkRunIds`·sha256은 **하나도 바꾸지 않았습니다**. `validate:data`가 교차 참조를 재확인했습니다.
- `createdAt/updatedAt/publishedAt`은 `IsoTimestamp`(날짜 또는 오프셋 일시)만 허용합니다.
- 마이그레이션은 `scripts/migrate-hf02-dates.mjs`, `--check`로 미리보기, 재실행 시 변화 없음(멱등).
- benchmark/evidence의 `updatedAt`은 손대지 않았고, 재빌드 후에도 값이 그대로임을 QA-12가 확인했습니다.

---

## 10. 검증 명령과 결과

```text
npm run typecheck        PASS
npx vitest run           PASS — 101 tests / 10 files
npm run validate:data    PASS — 0 error, 0 warning
npm run qa:negative      PASS — 6 cases behave as required
npm run audit:public     PASS — 119 files, 0 findings
npm run build            PASS
node scripts/qa-browser.mjs   PASS — 22/22 (R100 매트릭스 재실행)
node scripts/qa-hf02.mjs      PASS — 20/20
node scripts/hf02-audit.mjs --phase=after --full   80 captures, 0 KPI failures
```

---

## 11. 발견·교정 결함

| # | 발견 (HF02 QA 중) | 원인 | 교정 | 재검증 |
| --- | --- | --- | --- | --- |
| D-1 | Overview의 `HD2AI benchmark` 바로가기가 공유 버튼 아래에 깔림 | Recent 목록이 7건으로 늘며 마지막 링크가 FAB 위치로 내려옴 | `.recent-panel .panel__body` 내부 스크롤 + `padding-bottom: 58px` | QA-08/09/11 R100 PASS, fabCoverage 0 |
| D-2 | 390/320에서 Benchmark 패널 하단 note가 잘림 | ≤650px에서 `.bench-body { overflow: visible }`인데 `.workspace-main`이 `overflow: hidden` | ≤650에서 Benchmarks/Evidence의 main을 세로 스크롤 | QA-10/20 PASS |
| D-3 | 320px에서 상태바 텍스트가 공유 버튼 밑으로 들어감 | Revision + Benchmark 상태가 한 줄에 다 들어가지 않음 | ≤430px에서 Revision·구분자 숨김(벤치 상태 유지) | QA-11 R100 PASS |
| D-4 | Drawer를 열어도 포커스가 열기 버튼에 남음 | `visibility: hidden → visible` 전환 첫 프레임에 `focus()`가 무시됨 | Overlay 포커스는 rAF 후 120ms에 이동 | QA-19 PASS(포커스 트랩·복귀) |
| D-5 | 390px Benchmark 지표 표 헤더가 20줄로 늘어남 | `table-layout: fixed` + `white-space: normal` + 4열 | `.data-table--fit { min-width: 540px }`로 가로 스크롤 전환 | QA-10/20 PASS |

기존 R100 QA에서 **선택자·계약 변경**만 갱신했습니다(약화 아님): `.detail-head__title → .context-bar__title`(Hero 제거), `.subnav__item → .context-bar__tab`(Sub-nav 통합), `Enter on Research` 목적지 `#/research/R-004`(latest-first), `#/evidence`가 최신 트랙 deep link로 `replace`되는 것 허용.

---

## 12. 남은 한계 / UNVERIFIED

- **실기기(iOS Safari·Android Chrome) 미검증** — 이 컨테이너에는 실기기가 없어 Chromium headless로만 확인했습니다. `100dvh`·Safe Area·회전은 CSS 계약과 844×390/390×844 실측까지입니다. 실기기 확인 전까지 “Release Ready”가 아닙니다.
- ~~프로덕션 배포·Pages 미확인~~ — 2026-12-10 머지·배포 후 라이브에서 확인했습니다(§13).
- **Nav 라벨** — 워크오더 WP-01은 탭 목록을 `… Benchmarks Archive Evidence …`로 적었지만, 화면·라우트·테스트·R100 계약의 Workspace 이름은 `Publications`입니다(WP-02/03/05도 같은 이름). 이름을 바꾸면 UI-02 계약이 깨지므로 **`Publications`을 유지**하고 “Archive”는 그 Workspace의 목록 제목(`자료 목록` Drawer 헤더)으로만 사용했습니다. PO가 탭 라벨 변경을 원하면 별도 지시로 바꿉니다.
- **Publications `createdAt`/`updatedAt`** — git 커밋 시각을 근거로 채웠습니다. 편집자가 파일을 바꾸지 않고 커밋 메시지만 고친 경우 등은 구분하지 않습니다.
- **Research revision** — 발행 개정 번호가 데이터에 없어 `1.0`으로 시작했습니다. 문서 내용 변경 시에만 올리는 규칙이며, 이번 HF02의 계약 보완은 연구 내용 변경이 아니므로 올리지 않았습니다.
- **가로 844×390의 콘텐츠 높이 67.2%** — Header·Bar·Footer를 모두 유지한 결과입니다(문서 자체는 Reader 내부 스크롤).

---

## 13. 머지·배포·라이브 확인 (2026-12-10)

| 항목 | 결과 |
| --- | --- |
| PR | `#4 fix/hf02-workspace → main` · head `652ea69` · squash 머지 `2c78133` (2026-12-10T08:25:37Z) |
| PR CI (`Qualify` 1~7) | **success** — run `48503777923` (Type Check · Unit 101 · Schema · Build · Browser QA 22/22 · Artifact Audit) |
| 배포 | run `48504497598` — `Qualify` + `Deploy to GitHub Pages` **success**, Pages 게시 08:29:44Z |
| 라이브 URL | https://hyangdan2.github.io/Research-Hub/ |

**main 병합 시 해소한 충돌** — 브랜치 분기 뒤 `main`이 B0.2 S01/HF01 데이터 커밋 2건(`579c750`, `2240690`)을 받아 세 파일이 갈렸습니다.
- `public/data/research/R-004-CHAI/research.json` — `main`의 최신 summary(PR-008·PR-009 반영)를 채택하고 HF02 계약(`schemaVersion 1.1`·`createdAt`·`revision`)을 재적용
- `publications/publications.json` — 새 PR-008/PR-009에 `publishedAt`/`createdAt`/`updatedAt`을 `scripts/migrate-hf02-dates.mjs`로 채움
- `docs/qa/r100/{results.json,summary.md}` — 병합 트리에서 QA 매트릭스 재실행(22/22 PASS, 133 files)으로 갱신

**라이브 스모크** — Chromium headless, 6 Workspace × 2 뷰포트(1440×900 · 390×844), 각 뷰는 해시 URL로 새 문서 로드.

| 확인 | 결과 |
| --- | --- |
| HTTP | 12/12 `200` |
| Console error / page error / 실패 요청 | **0 / 0 / 0** (12회 로드 전부) |
| 문서 오버플로 | 가로·세로 0 (12/12) |
| 활성 Nav 탭 | 6/6 뷰에서 해당 탭 `aria-current` 일치 |
| 해시 라우팅 | `#/research`·`#/benchmarks`·`#/evidence`·`#/roadmap`이 최신 트랙(`/R-004`)으로 replace 이동 — 설계대로 |
| Deep link 새로고침 | `#/benchmarks/R-001` 유지, `HDAI Core Suite` 렌더 |
| 자료 목록 Drawer | 데스크톱·모바일 모두 오버레이로 열림(최신순 PR-009·PR-008 → PR-007 …), 배경 딤 처리 |
| 다크 테마 | Navy & Lavender 정상, 토글 상태 반영 |

**남은 미검증** — 실기기(iOS Safari·Android Chrome)는 여전히 `UNVERIFIED`입니다.
