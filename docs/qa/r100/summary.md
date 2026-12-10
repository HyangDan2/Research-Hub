# Browser QA — 2026-12-10T04:37:38.609Z

| Check | Result | Detail |
| --- | --- | --- |
| QA-08 Desktop scroll — document overflow 없음 (1920~1024) | PASS | 5 desktop viewports × 2 themes: document scrollHeight/scrollWidth equal the viewport, header and status bar stay inside it. |
| QA-09 Mobile scroll — document overflow 없음 (430/390/320, 768 tablet) | PASS | Tablet and mobile viewports keep the document at the viewport size; workspace panels scroll internally only. |
| QA-11 Responsive — 지정 9개 해상도 전부 접근 가능 | PASS | All 9 required viewports × light/dark: no document overflow, no horizontal overflow, no clipped text, and the bottom-right share button never covers status-bar text (explicit 390×844 / 320×568 check). |
| QA-01 공식 로고 — 원본 Geometry / Wordmark 일치 | PASS | The CSS Skew Mark (17×22, skewY(-23deg), 3px/2px) and the 25px/800/-1.5px wordmark match the live Web-HQ baseline (docs/qa/baseline/measurements.json). Lockup reads "HD2Lab \| Research Hub". |
| QA-02 Light Theme — Soft Iris 원본 Token 계승 | PASS | Computed --bg/--surface/--border/--text/--accent/--accent-text equal the live Web-HQ Soft Iris values. |
| QA-03 Dark Theme — Navy & Lavender 원본 Token 계승 | PASS | Computed dark tokens equal the live Web-HQ Navy & Lavender values. |
| QA-04 Theme Switch — 공식 HD2Lab UI 및 동작 일치 | PASS | The official 58×30 sun/moon slide switch from hd2-theme.js docks into the React header slot (id hd2ThemeToggle, role=switch, is-docked) with the same aria contract as Web-HQ. |
| QA-05 Theme Persistence — reload 및 페이지 이동 후 유지 | PASS | Switch → dark is written to hd2-theme and survives a reload and a workspace change (theme-color meta follows). |
| QA-06 Cross-tab Sync — 동일 Origin 테마 동기화 | PASS | Two tabs at the same origin follow each other through the storage event in both directions. |
| QA-07 Initial Render — Theme Flash 없음 | PASS | Built index.html applies the stored theme from an inline <head> script before the bundle; with the bundle blocked the page still paints Navy & Lavender (body #0B1020). |
| QA-15 Chart Theme — 테마 변경 즉시 반영 | PASS | Every ECharts instance re-initialises with token-derived colours: the benchmark chart canvas pixels differ between Soft Iris and Navy & Lavender. |
| QA-10 Navigation — 6개 Workspace 정상 전환 | PASS | Header tabs switch all six workspaces without a page load, and each workspace renders without clipping or overflow at 1440×900, 390×844, 1366×768 and 320×568 (54 route renders). |
| QA-18 Deep Link — 직접 접근 및 새로고침 정상 | PASS | All six documented hash URLs open directly and keep the same workspace after F5 (no server rewrite needed on the Pages subpath). |
| QA-12 Radar Chart — 미측정 상태에서 가짜 Polygon 없음 | PASS | Pending benchmarks render the empty radar grid only (5 rings + 6 axes, zero filled polygon, zero series shape, no ECharts canvas). No score is invented before measurement (BENCH-03). |
| QA-13 Missing Data — null / N/A 정상 처리 | PASS | All six scorecard dimensions and every benchmark cell render N/A; no NaN/null/undefined leaks into the UI. |
| QA-16 Report Viewer — Markdown 및 수학 수식 렌더링 | PASS | The Reader panel renders Markdown (headings, tables, links) and KaTeX formulas inside its own scroll area, so long reports never move the application shell. |
| QA-17 Evidence — Benchmark Run 연결 검증 | PASS | Evidence renders experiment/dataset/model/revision context; every benchmarkRunId in evidence.json resolves to a run in benchmark.json (and scripts/validate-data.mjs blocks the inverse case). |
| QA-19 Accessibility — Keyboard Navigation 및 Focus | PASS | Skip link is the first tab stop, all six nav tabs are reachable with visible focus outlines, Enter activates navigation, the Conditions dialog and the mobile drawer open from the keyboard and close on Escape. |
| QA-20 Public Security — 민감 정보 노출 없음 | PASS | Scanner over dist/ + public/ + src/ (119 files) finds no credential, token, private URL, internal address or local path. R-001 HDAI stays unmeasured (0 values published), and R-004 CHAI publishes 10 values that every completed run in that file also carries — no synthetic number is published. |
| QA-21 GitHub Pages — Subpath Asset 정상 로딩 | PASS | Every request of the built app stays under /Research-Hub/ and returns 200; hashed JS/CSS are loaded from the Pages subpath. |
| QA-14 Schema Validation — 비정상 데이터 검출 | PASS | The validator accepts the published dataset and rejects all 5 mutated copies (fabricated metric, dangling run reference, verified-but-unsanitized artifact, forbidden aggregate score, broken schema). |
| QA-SELF Instrument control — 결함 주입 시 QA가 실제로 검출하는지 | PASS | With three deliberate defects injected at 390×844 the runner reports all of them (statusTextCollision, clippedText, documentScroll, contentUnderShare), so the passing matrix is not a blind pass. |

Console errors: 0
Failed requests: 0
