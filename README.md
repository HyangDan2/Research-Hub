# HD2Lab Research Hub

> **Beyond Dimensions.**
> 연구 가설, 실험 방법론, 정량적 성능 평가, 검증 자료와 기술 보고서를 공개하는 Research Workbench.

`WO-RESEARCH-HUB-R100` · Release target **R1.0.0** · 배포 예정 경로 `https://hyangdan2.github.io/Research-Hub/`

---

## 1. 지금 상태 (정직한 요약)

| 항목 | 상태 |
| --- | --- |
| Phase 1 — Application Foundation | **구현 완료** (Shell, Brand Lockup, Theme Runtime, 6 Workspaces, HashRouter) |
| Phase 2 — Research Workspaces | **구현 완료** (Overview, Research, Benchmarks, Publications, Evidence, Roadmap) |
| Phase 3 — Data & Visualization | **구현 완료** (Zod 계약, 데이터 파일, ECharts, 검증 스크립트, 문서) |
| Phase 4 — Qualification (Browser / Visual QA) | **미착수 — 다음 단계** |
| Phase 5 — Delivery (Pages 배포, Web-HQ 연동 PR, QA/Release Report) | **미착수 — 다음 단계** |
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
```

> `npm run dev`도 `base: '/Research-Hub/'`를 사용하므로 주소에 하위 경로가 붙습니다.
> 이는 GitHub Pages 프로젝트 사이트 배포 경로와 동일한 조건에서 개발하기 위한 것입니다.

선택: 로컬 스크린샷/스크롤 검사 (Phase 4 Visual QA의 씨앗)

```bash
npm run build
npm i -D playwright-core          # 로컬에만 설치
CHROMIUM_PATH=/path/to/chrome node scripts/preview-capture.mjs
# 결과: .preview/*.png (git에 포함되지 않음), 콘솔 오류·문서 스크롤·테마 주입 여부 출력
```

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
├── scripts/validate-data.mjs   # 공개 데이터 계약 + 상호 참조 검증
├── tests/                      # Vitest (fixture는 tests/에만 존재)
└── docs/                       # ARCHITECTURE, BRAND_PROVENANCE, DATA_CONTRACT, PUBLICATION_GUIDE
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

- 문서 전체 스크롤 없음(`body { overflow: hidden }`, `100dvh` 그리드). 스크롤은 Reader Panel과 목록 pane 내부에서만 발생합니다.
- 6개 Workspace는 HashRouter로 직접 접근·새로고침을 지원합니다: `#/overview`, `#/research/R-001`, `#/benchmarks/R-001`, `#/publications`, `#/evidence`, `#/roadmap`.
- 320×568 ~ 1920×1080 대응. 930px 이하에서 상단 메뉴는 Drawer, Context Panel은 별도 Drawer로 전환됩니다.
- 키보드 포커스 링(`outline: 3px solid var(--accent)`)과 `skip-link`를 제공합니다.

## 7. 커밋 규칙

- 커밋 작성자: `HD2 <chunxiang2022@gmail.com>` (author = committer).
- 브랜치: `main`에서 분기한 `feat/research-hub-r100`.
- Phase 4/5(Browser QA, Pages 배포, Web-HQ 연동 PR)는 별도 단계에서 진행하며, 기존 Web-HQ Production을 무단으로 수정하지 않습니다.
