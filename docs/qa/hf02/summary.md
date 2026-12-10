# WO-RH-HF02 — qualification summary

- Run: 2026-12-10T04:31:33.865Z
- Build: http://127.0.0.1:37675/Research-Hub/
- Result: **20/20 PASS**

| Check | Result | Evidence |
| --- | --- | --- |
| QA-01 Global Navigation — 브랜드와 같은 한 행, 별도 Row 없음 | PASS | 1920/1440/1366: six tabs sit on the brand row, active state marked, header 76px, no second navigation row. |
| QA-02 Mobile — Global + Sub Navigation이 하나의 Hamburger Drawer에 | PASS | Below 1180px the global tabs and the workspace sub navigation live in one hamburger drawer; choosing an item closes it. No second row, no selector, one menu button. |
| QA-03 Context Panel — 모든 해상도에서 Overlay Drawer, 고정 Sidebar 0% | PASS | The research/benchmark/publication/evidence list is a fixed-position overlay at every width, starts closed, keeps the current selection marked and renders at most ten rows. |
| QA-04 Drawer — 동시 개방 금지, Backdrop/Escape/Close/선택 시 닫힘, Focus 복귀 | PASS | Only one drawer can be open; Escape, the backdrop and choosing an item all close it, and focus returns to the hamburger. |
| QA-05 Drawer Layout Shift — 개폐 시 Main 크기 변화 0px | PASS | Opening and closing the context drawer leaves the main workspace and its content at exactly the same geometry (0px). |
| QA-06 Hero 제거 — 5개 Workspace는 한 줄 Context Bar, Overview Hero 유지 | PASS | Research/Benchmarks/Publications/Evidence/Roadmap show one compact bar row (title, list button, sub tabs, Info); description, badges and metadata live in the Info sheet. The Overview hero is untouched. |
| QA-07 Latest-first — 연구·Suite·문서·Run·실험·최근 문서 정렬 | PASS | Research, benchmark suites, publications, runs, experiments and recent documents are ordered by updatedAt descending with ids as the stable tiebreak; items without a date sort last and read Unknown. |
| QA-08 자동 선택 — 최초 진입 시 최신 항목, Deep Link·직접 선택 우선 | PASS | Entering /research, /benchmarks or /evidence opens the newest item; a deep link and a manual pick keep their own selection. |
| QA-09 Pagination — 모든 Collection 목록 최대 10행과 `1–n of N` | PASS | Every collection drawer renders at most ten rows with a `1–n of N` range (4, 7, 6 rows measured). |
| QA-10 Pagination — Search/Filter 변경 시 1페이지 복귀 | PASS | Typing in the drawer search filters the list and returns to page 1; clearing restores the full first page. |
| QA-11 Pagination 경계 — 0 / 1 / 10 / 11 / 25 / 100개 | PASS | 12 rendered boundary assertions passed for 0/1/10/11/25/100 rows (each page ≤10 rows, correct range label, complete page walk). |
| QA-12 Last Updated 계약 — ISO 8601, 실제 변경 시에만 갱신 | PASS | schemaVersion 1.1 files carry createdAt/updatedAt/publishedAt/revision in ISO 8601. Publication timestamps differ per document, and rebuilding did not rewrite benchmark/evidence timestamps. |
| QA-13 결측 날짜 — Unknown으로 표시, 현재 시각 채우기 없음 | PASS | Experiments without a linked run show Unknown in the list; no current clock fills the gap and no NaN/Invalid Date leaks. |
| QA-14 HD2Markdown View Compatibility — 표·TOC·코드·KaTeX·상대경로·Unicode | PASS | GFM tables are wrapped for scrolling, heading ids feed the TOC, code blocks carry language badges and highlighting, KaTeX renders without errors, Korean text survives and no script/iframe reaches the page. |
| QA-15 Viewer 계약 — 원본 Markdown, ?url=, 다운로드, posts/assets 해석 | PASS | Publications expose the original Markdown (200), a download and the viewer deep link `?url=` pointing at the published file; the bundle adapter maps posts/{slug}-{hash8}.md and assets/{hash12}.ext back to existing files  |
| QA-16 Workspace Occupancy KPI — 실측 (DOM Bounding Box) | PASS | Fixed sidebar 0% · workspace region ≥100% wide, ≥85.6% desktop / ≥81.5% mobile tall · content box ≥95.1% wide (≥76.1% tall desktop) · drawer shift 0px · inaccessible nav 0 · max rows 10. |
| QA-17 모바일 가로/세로 · Safe Area — 844×390 | PASS | Landscape phone (844×390) and portrait (390×844) keep the 100dvh shell without document scroll, the bar and footer visible and the drawer working. |
| QA-18 Brand 보존 — Skew Mark, Wordmark, Soft Iris/Navy & Lavender, Theme Switch | PASS | Official Skew Mark geometry, HD2Lab wordmark, Research Hub suffix, slogan, favicon, OG title and the docked official theme switch are unchanged in both themes. |
| QA-19 Keyboard — Skip link, Drawer Focus Trap, Escape 복귀 | PASS | Skip link is the first stop; the context drawer takes focus, keeps Tab inside, closes on Escape and returns focus to its opener. |
| QA-20 공개 표면 — 보안 감사, Console 오류 0, 잘림 0, 접근 불가 Nav 0 | PASS | Public artifact audit is clean, five route/viewport renderings show no unreachable navigation and no clipped text, and the browser console reports no errors. |

