# HD2Lab Research Hub

> **Beyond Dimensions.**
> 연구 가설, 실험 방법론, 정량적 성능 평가, 검증 자료와 기술 보고서를 공개하는 Research Workbench.

`WO-RESEARCH-HUB-R100` → `WO-RH-HF02` (워크스페이스 최적화) · Release target **R1.0.0** · 배포 예정 경로 `https://hyangdan2.github.io/Research-Hub/`

> **HF02 (2026-12-10)** — 헤더 한 행 글로벌 내비, 전 해상도 Overlay 목록 Drawer, Hero 제거와 한 줄 Context Bar,
> latest-first 정렬·페이지네이션(≤10), 마지막 갱신 데이터 계약(`schemaVersion 1.1`), HD2Markdown Viewer 계약.
> 상세: [`docs/QA_HF02.md`](docs/QA_HF02.md)

---

## 1. 지금 상태 (정직한 요약)

| 항목 | 상태 |
| --- | --- |
| Phase 1 — Application Foundation | **구현 완료** (Shell, Brand Lockup, Theme Runtime, 6 Workspaces, HashRouter) |
| Phase 2 — Research Workspaces | **구현 완료** (Overview, Research, Benchmarks, Publications, Evidence, Roadmap) |
| Phase 3 — Data & Visualization | **구현 완료** (Zod 계약, 데이터 파일, ECharts, 검증 스크립트, 문서) |
| Phase 4 — Qualification (Browser / Visual QA) | **완료** — 9개 해상도 × Light/Dark, QA-01~22 전부 PASS (`docs/QA_REPORT.md`) |
| Phase 5 — Delivery | **준비 완료** — CI/Pages 워크플로, QA/Release Report, Web-HQ 연동 브랜치·PR. 원격 `HyangDan2/Research-Hub` 저장소 미생성으로 **실제 Pages 배포는 미확인** |
| HF02 — Workspace Optimisation | **완료 (브랜치 `fix/hf02-workspace`)** — QA-01~20 HF02 통과, main 머지·배포는 PO 승인 전 금지 |
| 연구 데이터 (벤치마크 결과) | **측정 전** — 공개된 수치 없음. 화면은 `Benchmark Pending`과 `N/A`만 표시합니다. |

이 저장소는 **측정 이전 단계의 계약·프로토콜·시각화**를 담고 있습니다. HDAI의 실험 실행과 결과 수치는 별도 연구 작업의 산출물이며, 아직 존재하지 않습니다. 빈 차트와 `N/A`는 결함이 아니라 사실입니다.

---

## 2. 로컬 실행

```bash
npm install
npm run dev        # http://localhost:5173/Research-Hub/
npm run build      # tsc --noEmit + vite build → dist/
npm run preview    # 빌드 결과 프리뷰
npm run typecheck  # npx tsc --noEmit
npm run test       # vitest run (schema / integrity / theme / routing / render / markdown)
npm run validate:data   # node scripts/validate-data.mjs
npm run check      # 위 4단계를 순서대로 (typecheck → test → validate → build)

npm run qa:negative    # 데이터 계약 음성 케이스 5종 + 공개 데이터 승인
npm run audit:public   # 공개 산출물 보안 감사 (dist + public + src, --strict)
npm run verify         # typecheck → test → validate → negative → audit → build
npm run qa             # build 후 브라우저 QA 22개 검사 + 스크린샷
node scripts/hf02-audit.mjs --phase=after --full   # 해상도 × 테마 점유율 실측 + 스크린샷
node scripts/qa-hf02.mjs                            # HF02 QA-01~20
node scripts/migrate-hf02-dates.mjs --check         # 갱신 계약 마이그레이션 확인
```

> `npm run dev`도 `base: '/Research-Hub/'`를 사용하므로 주소에 하위 경로가 붙습니다.
> 이는 GitHub Pages 프로젝트 사이트 배포 경로와 동일한 조건에서 개발하기 위한 것입니다.

브라우저 QA (Phase 4 Qualification — 9개 해상도 × Light/Dark, 22개 검사)

```bash
npm ci
npm i --no-save playwright-core@1.64.0
npx playwright-core install chromium        # 또는 CHROMIUM_PATH로 로컬 Chrome 지정
npm run build
npm run qa:browser -- --shots=/tmp/qa-shots  # 결과 JSON·Markdown은 docs/qa/r100/
```

결과는 `docs/qa/r100/results.json`(검사별 기록)과 `docs/qa/r100/summary.md`에 남고, 스크린샷은 `--shots` 디렉터리에 저장됩니다. 결함이 있으면 종료 코드 1로 CI 배포를 막습니다.

## 3. 구조

```text
Research-Hub/
├── index.html                  # 공식 Theme 무깜빡임 스크립트, favicon, OG, 공식 Share 마크업
├── public/
│   ├── assets/hd2lab/          # Web-HQ 6d9ab69에서 바이트 동일 복사한 공식 자산 7종
│   └── data/                   # 공개 연구 데이터 (manifest + R-001)
├── schemas/                    # Zod 데이터 계약 (JS ESM — 앱과 Node 스크립트가 함께 사용)
├── src/
│   ├── app/                    # 데이터 로더, 라우팅, 테마 브리지
│   ├── components/             # Shell, Panel, Table, Reader, Modal …
│   ├── workspaces/             # overview / research / benchmarks / publications / evidence / roadmap
│   ├── visualizations/         # ECharts 래퍼, Radar, Benchmarks 차트
│   ├── domain/                 # 타입 브리지, 표시 규칙, Scorecard 파생 상태
│   ├── lib/                    # Markdown + KaTeX + DOMPurify
│   └── styles/                 # tokens / shell / components / workspaces
├── scripts/
│   ├── validate-data.mjs       # 공개 데이터 계약 + 상호 참조 검증 (--public=<dir> 지원)
│   ├── hf02-audit.mjs          # HF02 점유율·정렬·페이지 실측 + 스크린샷 (--phase=before|after)
│   ├── qa-hf02.mjs             # HF02 QA-01~20 브라우저 검사
│   ├── migrate-hf02-dates.mjs  # createdAt/updatedAt/publishedAt 채우기 (--check 지원)
│   ├── qa-browser.mjs          # Phase 4 브라우저 QA 22개 검사 + 스크린샷
│   ├── qa-negative.mjs         # 데이터 계약 음성 케이스 (변조 5종)
│   ├── audit-public.mjs        # 공개 산출물 보안 감사
│   ├── lib/public-audit.mjs    # 감사 규칙 (스크립트·테스트 공용)
│   └── lib/qa-spec.mjs         # 해상도·딥링크 매트릭스 (스크립트·테스트 공용)
├── .github/workflows/deploy.yml # Install → Type Check → Test → Schema → Build → Browser QA → Audit → Pages
├── tests/                      # Vitest (fixture는 tests/에만 존재)
└── docs/                       # ARCHITECTURE, BRAND_PROVENANCE, DATA_CONTRACT, PUBLICATION_GUIDE, QA_REPORT, RELEASE_REPORT
    └── qa/                     # baseline(Web-HQ 캡처·측정값), r100(실행 결과·증거 스크린샷)
```

## 4. 브랜드

- 공식 자산 `public/assets/hd2lab/` 7종은 **수정하지 않습니다** (Web-HQ `6d9ab69` 기준, `docs/BRAND_PROVENANCE.md`).
- 로고는 이미지가 아니라 CSS `Skew Mark`(`.mark` / `.mark:after`, 17×22, 3px/2px, `skewY(-23deg)`)입니다.
- Light **Soft Iris**, Dark **Navy & Lavender** 토큰을 `src/styles/tokens.css`에 재선언했습니다. 새 브랜드 컬러는 없습니다.
- 테마 스위치는 공식 `hd2-theme.js`가 `[data-hd2-theme-slot]`에 스스로 주입합니다. 자체 버튼을 만들지 않았습니다.

## 5. 데이터

- 모든 화면 수치는 `public/data/`의 JSON에서만 옵니다. 컴포넌트에 연구 수치를 하드코딩하지 않습니다.
- 로딩 시 Zod로 검증하고, 실패하면 **데이터 오류 상태**를 표시합니다. 임의 값으로 채우지 않습니다.
- 교차 문서 규칙(점수-정규화, Evidence 사슬, 금지 필드 등)은 `schemas/integrity.js`에 한 번만 구현되어 앱·검증 스크립트·테스트가 공유합니다.

자세한 형식은 [`docs/DATA_CONTRACT.md`](docs/DATA_CONTRACT.md), 발행 절차는 [`docs/PUBLICATION_GUIDE.md`](docs/PUBLICATION_GUIDE.md)를 참고하세요.

## 6. 접근성 / 반응형

- 문서 전체 스크롤 없음(`html, body { overflow: hidden }`, `100dvh` 그리드). 스크롤은 Workspace·Reader Panel·목록 pane 내부에서만 발생하며, 우하단 고정 공유 버튼과 겹치지 않도록 스크롤 영역에 하단 여백을 둡니다.
- 높이 820px 이하(1366×768·1280×720)에서는 Overview가 1열로 쌓이고 Workspace가 스크롤합니다. 잘라내지 않습니다.
- 6개 Workspace는 HashRouter로 직접 접근·새로고침을 지원합니다: `#/overview`, `#/research/R-001`, `#/benchmarks/R-001`, `#/publications`, `#/evidence`, `#/roadmap`.
- 1180px 이하에서는 글로벌 탭과 Workspace 하위 메뉴가 **하나의 Hamburger Drawer**로 들어갑니다(별도 행·Dropdown 없음).
- 자료/문서 목록(`자료 목록`)은 **모든 해상도에서 Overlay Drawer**입니다. 고정 좌측 Sidebar가 없으므로 열고 닫아도 본문 크기는 0px 변합니다.
- 목록은 최신순(`updatedAt`)·페이지당 최대 10개(`1–10 of 37 ‹ 1 / 4 ›`)이며, 검색·필터를 바꾸면 1페이지로 돌아갑니다.
- 키보드 포커스 링(`outline: 3px solid var(--accent)`)과 `skip-link`를 제공합니다.

## 7. 커밋 규칙

- 커밋 작성자: `HD2 <chunxiang2022@gmail.com>` (author = committer).
- 브랜치: `main`에서 분기한 `feat/research-hub-r100`.
- Phase 4/5 결과: `docs/QA_REPORT.md`(QA-01~22 실제 실행 기록), `docs/RELEASE_REPORT.md`(배포·연동 상태).
- 기존 Web-HQ Production은 무단 수정하지 않습니다. Web-HQ 연동은 `feat/research-hub-link` 브랜치의 PR로만 제출하며 **머지는 PO 승인 후**입니다.
