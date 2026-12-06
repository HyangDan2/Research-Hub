# ARCHITECTURE — HD2Lab Research Hub

기준: `WO-RESEARCH-HUB-R100` §3~§7 · `docs/BRAND_PROVENANCE.md`
범위: Phase 1 (Application Foundation) ~ Phase 3 (Data & Visualization)

---

## 1. 한 줄 요약

Research Hub는 **서버 없는 정적 SPA**입니다. 화면은 3행 그리드(Header / Workspace / Status Bar) 안에서만 바뀌고, 모든 수치는 `public/data/`의 JSON에서 Zod 검증을 거쳐 흐릅니다. 검증에 실패하면 수치 대신 오류 상태를 표시합니다.

```text
public/data/*.json  ──fetch──▶  schemas/*.js (Zod)  ──parse──▶  Dataset
        │                              │
        │                              └── integrity.js (교차 문서 규칙)
        ▼
   src/domain/*  ──▶  src/workspaces/*  ──▶  src/visualizations/* (ECharts)
```

## 2. 계층

| 계층 | 위치 | 책임 |
| --- | --- | --- |
| Data | `public/data/` | 공개 연구 데이터. UI 코드에 수치 없음 |
| Contract | `schemas/*.js` | Zod 스키마, 타입 추론, 교차 문서 규칙 |
| Domain | `src/domain/` | 로딩·검증, 표시 규칙(`N/A`), 파생 상태(radar series, KPI, roadmap 진행) |
| App | `src/app/` | 라우팅, 데이터 컨텍스트, 테마 브리지 |
| UI | `src/components/`, `src/workspaces/` | Shell, Workspace, Panel, Table, Reader |
| Visualization | `src/visualizations/` | ECharts 옵션 빌더, Radar(빈 격자 포함) |
| Style | `src/styles/` | 토큰 재선언, Shell, 컴포넌트, Workspace 반응형 |

`schemas/`가 JavaScript(ESM)인 이유: 같은 계약을 브라우저 앱과 `node scripts/validate-data.mjs`가 **빌드 없이** 함께 쓰기 위해서입니다. 타입은 `src/domain/schema.ts`에서 `z.infer`로만 파생시킵니다.

## 3. Scroll-less Application Shell (UI-01)

```css
body { overflow: hidden; }
.app-shell { height: 100dvh; display: grid; grid-template-rows: auto minmax(0,1fr) auto; }
.app-workspace { min-height: 0; overflow: hidden; display: flex; }
.workspace { flex: 1; min-height: 0; display: grid; overflow: hidden; }
```

- 문서(`html/body/#root`)는 절대 스크롤되지 않습니다. 스크롤이 필요한 곳은 **지정된 pane 내부**뿐입니다.
  - `.reader__scroll` — 장문 보고서 Reader (FIX-05.4)
  - `.table-scroll`, `.metric-grid` — 큰 데이터셋 표 (FIX-05.3)
  - `.sheet__body` — 상세 Drawer (Context Details, TOC, 문서)
  - `.context-list` — 목록이 화면보다 길 때
- 잘라내기 금지: 넘치는 콘텐츠는 pane 스크롤·Pagination·Sub-view·Drawer/Sheet 중 하나로 **접근 가능**해야 합니다.
  Workspace 전체를 하나의 긴 스크롤 영역으로 만들지 않습니다(FIX-06).
- `100dvh` + `env(safe-area-inset-bottom)`으로 모바일 주소창 변화와 홈 인디케이터를 처리합니다.

### Shell 밴드 예산 (`src/styles/tokens.css`)

| 밴드 | Desktop | Mobile (≤650px) | 짧은 화면 (≤820px 높이) |
| --- | --- | --- | --- |
| Brand Header (`--header-h`) | 52px | 46px | 44px |
| Context Bar (`--context-h`) | 36px | 32px | 30px |
| Sub Navigation (`--subnav-h`) | 34px | 34px | 32px |
| Footer (`--status-h`) | 26px | 24px | 22px |

Workspace는 남는 공간(`minmax(0,1fr)`)을 전부 차지하고, 8개 해상도에서 콘텐츠 점유율이 Desktop 80% · Mobile 70% 이상이 되도록 유지합니다(`docs/qa/wo-final/report.md`).

### Header / Nav / Overlay

- 데스크톱(≥1024px): `brand | nav | actions` **한 줄**. 배경은 Soft Iris 토큰 `--header-bg` + `blur(14px)` + 하단 1px 경계.
- <1024px: 상단 탭을 감추고 `☰`(`menu-button` 36×36)만 노출합니다. **탭과 햄버거가 동시에 보이지 않습니다**(중복 메뉴 금지, FIX-01).
- 헤더 유틸리티: 공식 테마 스위치 슬롯(`[data-hd2-theme-slot]`), 공유 버튼 슬롯(`[data-share-slot]`), 데스크톱 한정 `HQ`/`GitHub` 링크.
- 공유 버튼은 공식 `#share-toggle` 마크업을 **그대로** 헤더 슬롯으로 옮겨 닿습니다(`src/App.tsx`). 우하단 floating 버튼은 사용하지 않습니다(FIX-07).
- 320px 폭까지 접미어(`Research Hub`) 축소/숨김 규칙을 `BRAND_PROVENANCE §4.2`대로 유지.

#### 고정 오버레이 규칙 (FIX-01 Root Cause)

`backdrop-filter`·`filter`·`transform`·`will-change`·`contain`이 걸린 요소는 **fixed 자손의 containing block**이 됩니다.
이 저장소는 `.app-header`에 `backdrop-filter`를 쓰므로, Drawer를 헤더 안에 렌더하면 `inset: 0`이 뷰포트가 아니라
헤더 높이(67px)로 잘립니다(z-index를 올려도 해결되지 않음 — 실제로 측정된 값).

- 모든 오버레이(메뉴, Context Details, TOC, 문서)는 `src/components/Overlay.tsx`를 쓰고 **`document.body`로 portal** 합니다.
- 오버레이는 `role="dialog" · aria-modal`, 열 때 포커스 이동, Tab 순환, `Escape`·Backdrop·Close로 닫힘, 닫힐 때 포커스 복원.
- 열려 있는 동안 `#root`는 `inert`입니다.
- 새 오버레이를 추가할 때도 이 규칙을 따릅니다(헤더 내부 렌더 금지).

## 4. 라우팅 (HashRouter)

- `HashRouter` + `base: '/Research-Hub/'`. 해시 경로는 서버 rewrite가 필요 없어 GitHub Pages 하위 경로·새로고침에 안전합니다.
- 경로 표는 `src/app/navigation.ts`의 `ROUTE_PATHS` 하나이며, `tests/routing.test.ts`가 직접 접근 경로를 검증합니다.
- `#/`는 `#/overview`로 redirect. 알 수 없는 경로는 404 Workspace를 표시합니다(앱은 살아 있음).
- Workspace 전환 시 Header·Theme Switch·Status Bar는 다시 마운트되지 않습니다.

## 5. 공식 브랜드 / 테마 통합

### 5.1 자산

`public/assets/hd2lab/` 7종은 Web-HQ `6d9ab69`의 원본과 바이트 동일합니다. 빌드 시 `dist/assets/hd2lab/`로 그대로 복사되어 `/Research-Hub/assets/hd2lab/...`로 서비스됩니다.

### 5.2 무깜빡임

`index.html` `<head>` 최상단의 인라인 스크립트가 CSS·JS보다 먼저 `data-theme`을 적용합니다. 이 스니펫은 원본과 동일하며 수정하지 않습니다.

### 5.3 스위치 주입 시점 (중요)

공식 `hd2-theme.js`는 실행 시점에 `[data-hd2-theme-slot]`을 찾아 버튼을 **첫 자식 앞에** 주입합니다. 그런데 클래식 `defer` 스크립트는 React 트리 생성 전에 실행되므로, 그대로 두면 슬롯을 찾지 못해 우하단 floating 버튼으로 떨어집니다.

그래서 Research Hub는:

1. `index.html`에는 스위치 마크업을 두지 않고 **호스트 슬롯만** React가 렌더링하고,
2. 마운트 직후 `src/app/theme.ts`의 `ensureHd2Theme()`가 **공식 파일을 그대로** `<script>`로 1회 로드합니다.

파일 내용은 수정하지 않으며, 로드 후 `window.HD2Theme` 계약(`localStorage['hd2-theme']`, `get/set/toggle`, `hd2-theme-change`, `storage` 동기화)이 그대로 동작합니다. 테스트(`tests/theme.test.ts`)가 이 계약을 실제 파일로 검증합니다.

### 5.4 토큰

`src/styles/tokens.css`가 `:root`(Soft Iris)와 `[data-theme="dark"]`(Navy & Lavender)를 재선언합니다. Web-HQ `style.css`/`v3.css` 전체를 복사하지 않고, 필요한 값만 옮겼습니다. 차트 색은 `useChartPalette()`가 **CSS 변수에서 읽어** 만들므로 테마 전환 시 차트도 같은 소스를 따릅니다.

## 6. 데이터 로딩과 오류 상태 (ARCH-01/03)

```text
loadDataset(baseUrl)
  ├─ GET data/manifest.json                → ManifestSchema
  ├─ for each research:
  │    ├─ research.json                    → ResearchSchema
  │    ├─ benchmarks/benchmark.json        → BenchmarkDatasetSchema
  │    ├─ publications/publications.json   → PublicationIndexSchema
  │    ├─ evidence/evidence.json           → EvidenceIndexSchema
  │    └─ validateDataset(...)             → 교차 문서 규칙
  └─ Dataset { manifest, bundles, bundleById }
```

- 어떤 단계든 실패하면 `DataContractError`를 던지고 UI는 **Data contract error** 화면을 표시합니다(파일, 메시지, 이슈 목록, `node scripts/validate-data.mjs` 안내). 수치를 대신 만들지 않습니다.
- `public/data/` 안의 상대 경로만 허용합니다. 스키마의 `PublicPath`가 절대 URL·`..` 탈출을 거부합니다.
- 문서(Markdown)는 화면 진입 시 `loadText()`로 가져와 렌더링합니다.

## 7. 시각화 (Phase 3)

- **Apache ECharts 5** 자체 번들. `src/visualizations/EChart.tsx`가 옵션 변경(테마 포함)마다 인스턴스를 재생성하고 `ResizeObserver`로 크기를 따라갑니다.
- **Radar**: 측정값이 하나라도 없거나 정규화 공식이 없으면 `src/domain/scorecard.ts`의 `radarSeries()`가 **빈 배열**을 돌려주고, `EmptyRadarGrid`가 6축·5링 격자를 그립니다. 폴리곤·마커·중심점은 절대 그리지 않습니다(FIX-08). 격자는 SVG(기하만), 축 이름과 눈금은 **HTML 텍스트(고정 크기)** 로 그려 패널이 120px이든 826px이든 라벨이 잘리거나 겹치지 않습니다.
- **시리즈 구분(BENCH-02)**: 색 + 선 스타일(dotted/dashed/solid) + 마커(circle/triangle/diamond) + HTML 범례. 색만으로 구분하지 않습니다.
- **빈 차트**: Quality/Cost, Token, Latency, Pareto는 축·격자만 렌더링하고 `Benchmark Pending` 오버레이를 표시합니다. 시리즈 데이터가 생기면 같은 옵션 빌더가 그대로 그립니다.
- 테마 변경 → `hd2-theme-change` → `useTheme()` → 팔레트 재계산 → 옵션 재생성 → 차트 재초기화.

## 8. 보고서 렌더링 (WS-04)

```text
fetch(md) → marked (GFM + math 확장) → KaTeX renderToString → DOMPurify.sanitize → dangerouslySetInnerHTML
```

- KaTeX는 `katex/dist/katex.min.css`를 번들에 포함(폰트 포함), CDN 없음.
- `$...$` 인라인, `$$...$$` 블록. 파싱 실패 시 `<code class="math-error">`로 표시하고 페이지는 계속 렌더링합니다.
- DOMPurify: `html + mathMl + svg` 프로파일, `script/iframe/object/embed/form/style` 금지, `annotation/semantics` 허용(KaTeX TeX 소스가 본문으로 새지 않게).
- Reader Panel 내부만 스크롤합니다. 보고서가 길어도 페이지는 스크롤되지 않습니다.

## 9. 상태와 무결성

| 상태 | 표시 |
| --- | --- |
| 미측정 | `N/A` / `Pending` (값 없음) |
| 데이터 계약 위반 | Data contract error 화면 (수치 숨김) |
| Benchmark 미측정 | 빈 Radar + `Benchmark Pending` |
| Evidence 없음 | `No evidence artifact` + `Not verified` |
| Roadmap | Development / Research 두 트랙을 분리 표시 |

교차 문서 규칙은 `schemas/integrity.js`에만 있습니다. 주요 규칙:

1. 파일들의 `researchId`가 서로 일치해야 합니다.
2. 세 실험군(`pure-llm`, `basic-agent`, `agcore-full`)이 모두 정의되어야 합니다.
3. 점수(0–100)가 있으면 **정규화 공식**과 **완료된 Run**이 있어야 합니다.
4. `pending` 상태에는 Run도 점수도 있을 수 없습니다.
5. 완료된 Run은 Evidence와 최소 1개 지표를 가져야 합니다.
6. `verified` Artifact는 `sanitized: true` + 검토 시각이 필요합니다.
7. 측정 결과를 가진 Experiment는 `verified` Artifact가 필요합니다.
8. Publication이 참조하는 Run/Evidence는 실존해야 합니다.
9. `overall*Score`, `intelligenceGain` 같은 집계 필드는 금지입니다.
10. `completed` 상태에 미완료 Run이 섞이면 오류입니다.

## 10. 배포 / 서브패스

- `vite.config.ts`: `base: '/Research-Hub/'`.
- `index.html`의 모든 정적 링크는 `%BASE_URL%`을 사용합니다. 하드코딩된 `/assets/...` 없음.
- `localStorage`(테마)는 origin 단위이므로 `hyangdan2.github.io` 루트의 Web-HQ와 `/Research-Hub/`가 테마를 공유합니다.
- Phase 5에서 GitHub Actions(typecheck → test → validate → build → Pages)와 Web-HQ 진입 링크 PR을 추가합니다. **현재 저장소에는 워크플로가 없습니다.**

## 11. 이번 범위에서 하지 않은 것

| 항목 | 상태 |
| --- | --- |
| Playwright Browser/Visual QA, 스크린샷 비교 | Phase 4 — 미착수 |
| GitHub Actions 워크플로, Pages 배포 | Phase 5 — 미착수 |
| Web-HQ 내비게이션 연동 PR | Phase 5 — 미착수 (별도 저장소·별도 승인) |
| 실제 벤치마크 실행/수치 | 별도 연구 작업 — 데이터 없음 |
| iOS Safari / Android Chrome 실기기 검증 | 미검증 (`backdrop-filter`, `100dvh`, safe-area) |

## 12. 알려진 제약

- 번들 크기: ECharts 전체 번들을 포함해 JS 약 1.77MB(gzip ~567KB). Phase 4에서 코드 스플리팅(차트 lazy import)을 검토할 수 있습니다.
- Pretendard는 웹폰트로 싣지 않았습니다(원본과 동일하게 시스템 폰트 스택). 설치되지 않은 환경에서는 폴백 폰트로 보입니다.
- 해시 라우팅이므로 URL이 `#/...` 형태입니다. OG 메타데이터는 사이트 단위 1종이며, 딥링크별 OG는 Phase 5 과제입니다.
