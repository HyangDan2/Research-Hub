# HD2Lab Research Hub — Release Report (Phase 5 Delivery)

- **Work Order**: `WO-RESEARCH-HUB-R100` · Target release `R1.0.0`
- **Repository**: `HyangDan2/Research-Hub` (제안 저장소 — **원격 미생성**)
- **Branch**: `feat/research-hub-r100`
- **QA-qualified commit**: `17ec2f2` — `feat(research-hub): complete Phase 4 qualification and Phase 5 delivery` (author = committer = `HD2 <chunxiang2022@gmail.com>`)
- **선행 커밋**: `735311f` (Phase 1–3), `b8e98e9` (Phase 0 Brand Audit)
- **참조 Web-HQ 커밋**: `6d9ab69` (`HyangDan2/HyangDan2.github.io`, `main`) — 공식 자산·토큰·테마 런타임의 기준
- **목표 URL**: `https://hyangdan2.github.io/Research-Hub/`
- **작성일**: 2026-12-05 (KST)

---

## 1. 결론 요약

| 항목 | 결과 |
| --- | --- |
| Phase 1–3 (Foundation / Workspaces / Data & Visualization) | 완료 (`735311f`) |
| Phase 4 (Qualification, QA-01~22) | **완료 — 22/22 PASS**, 콘솔 오류 0, 실패 요청 0 (`docs/QA_REPORT.md`) |
| Phase 5 (CI/Pages 워크플로, QA/Release Report, Web-HQ 연동 PR) | **완료** (워크플로·문서·PR) / **배포는 미확인** |
| Research Hub 원격 저장소 | **없음** — `HyangDan2/Research-Hub` 404 |
| GitHub Pages 실제 배포·URL 응답 | **미확인** (저장소 생성 전에는 불가능) |
| Web-HQ 연동 PR | **제출 완료, 머지 안 함** — https://github.com/HyangDan2/HyangDan2.github.io/pull/104 |
| 연구 데이터 | **측정 전** — 공개 수치 0, 화면은 `Benchmark Pending` / `N/A` |

> Brand Consistency(QA-01~07), Research Integrity(QA-12~14, 17, 20), Scroll-less Qualification(QA-08~11) 셋 다 통과했으므로 **Release Ready 후보**로 보고합니다. 다만 "배포 완료"는 저장소 생성 이후에만 말할 수 있으므로 **배포 완료로 보고하지 않습니다**.

---

## 2. §12 Final Deliverables 체크리스트

| # | 산출물 | 경로 | 상태 |
| --- | --- | --- | --- |
| 1 | README | `README.md` | 완료 (Phase 4/5 상태·QA 명령 반영) |
| 2 | AGENTS | `AGENTS.md` | 완료 (검증 게이트·스크롤/FAB 규칙 추가) |
| 3 | Architecture | `docs/ARCHITECTURE.md` | 완료 (Phase 1–3) |
| 4 | Brand Provenance | `docs/BRAND_PROVENANCE.md` | 완료 (Phase 0, 사후 덮어쓰기 없음) |
| 5 | Data Contract | `docs/DATA_CONTRACT.md` | 완료 |
| 6 | Publication Guide | `docs/PUBLICATION_GUIDE.md` | 완료 |
| 7 | QA Report | `docs/QA_REPORT.md` + `docs/qa/r100/{results.json,summary.md}` | 완료 |
| 8 | Release Report | `docs/RELEASE_REPORT.md` (이 문서) | 완료 |
| 9 | Visual QA Screenshots | `docs/qa/r100/screenshots/` (25장) · 전체 54장 `downloads/research-hub-qa/` | 완료 |
| 10 | Research Hub Repository | 로컬 `feat/research-hub-r100` `17ec2f2` | **로컬만** (원격 404) |
| 11 | GitHub Pages Preview / Deployment URL | `https://hyangdan2.github.io/Research-Hub/` | **미확인** |
| 12 | Web-HQ Integration PR | `HyangDan2/HyangDan2.github.io` PR #104 (`feat/research-hub-link`, `a8ff634`) | **제출 완료, OPEN** |

추가 산출물: `scripts/qa-browser.mjs`, `scripts/qa-negative.mjs`, `scripts/audit-public.mjs`, `scripts/lib/{qa-spec,public-audit}.mjs`, `.github/workflows/deploy.yml`, `tests/{public-audit,qa-spec}.test.ts`.

---

## 3. 공식 디자인 재사용 범위 (BRAND-01~05)

| 요소 | 출처 | 재사용 방식 |
| --- | --- | --- |
| Skew Mark (`.mark`, `.mark:after`) | Web-HQ `style.css` `6d9ab69` | 기하 그대로(17×22, 3px/2px, `skewY(-23deg)`), 값 변경 없음. QA-01이 기하·변환행렬을 라이브 값과 비교 |
| Wordmark | Web-HQ `style.css` | 25px / 800 / −1.5px, 라이트·다크 색상 토큰 연동 |
| Light 토큰 (Soft Iris) | Web-HQ `v3.css` / `assets/hd2-theme.css` | `src/styles/tokens.css`에 동일 값 선언, QA-02가 계산값 비교 |
| Dark 토큰 (Navy & Lavender) | 동일 | QA-03이 계산값 비교 |
| Theme Runtime | `assets/hd2-theme.js` · `hd2-theme.css` | **바이트 동일 복사**, 수정 없음. 스위치 주입·storage 동기화·이벤트 계약 그대로 사용 |
| Share UI | `assets/hd2-share.js` · `hd2-share.css` | 바이트 동일 복사, 공식 마크업 사용 |
| Favicon 3종 | `assets/favicon.*`, `favicon.ico` | 바이트 동일 복사 |
| 폰트 스택 | Web-HQ 토큰 | `--sans` / `--mono` 동일 |

**새로 만들지 않은 것**: 로고 심볼, 브랜드 컬러, 테마 스위치, 아이콘 세트. (워크오더 금지 사항 준수)

### 공식 자산 무결성

`public/assets/hd2lab/` 7종은 `6d9ab69` 원본과 바이트 동일합니다. 검증:

```bash
# Web-HQ 체크아웃에서
sha256sum assets/hd2-theme.css assets/hd2-theme.js assets/hd2-share.css assets/hd2-share.js \
          assets/favicon.svg assets/favicon-32x32.png favicon.ico
# Research Hub
sha256sum public/assets/hd2lab/*
```

---

## 4. 신규 구현 범위

| 영역 | 내용 |
| --- | --- |
| Application shell | `100dvh` 3행 그리드(Header / Workspace / Status Bar), 루트·셸 스크롤 차단, Workspace만 교체 |
| Navigation | 6 Workspace 탭 + 모바일 드로어(포커스 트랩), HashRouter |
| Workspaces | Overview(히어로·Featured Research·Intelligence Scorecard·KPI·Research Status·Archive), Research(질문/가설/아키텍처/방법론/설계/지표/한계/상태), Benchmarks(비교·이력·Ablation·Cost & Tokens·Latency·Pareto), Publications(아카이브+Reader), Evidence(실험·아티팩트 레지스트리), Roadmap(8단계 라이프사이클) |
| 시각화 | ECharts 래퍼(테마 토큰 파생 옵션), 빈 상태 전용 Radar 격자(SVG), Pareto/Latency/Box/Bar |
| 데이터 계약 | Zod 스키마 7종, 교차 문서 무결성 규칙 1곳(`schemas/integrity.js`), `--public=` 지원 검증기 |
| Markdown/수식 | marked + DOMPurify + KaTeX, Reader 내부 스크롤 |
| 반응형 정책 | 1100px 이하 또는 820px 이하 높이에서 1열 스택 + 내부 스크롤, 폰에서 서브내비 sticky |
| Phase 4 도구 | 브라우저 QA 러너, 음성 테스트 스위트, 공개 산출물 감사기, QA 매트릭스 단일 소스 |
| Phase 5 도구 | 8단계 GitHub Actions 워크플로, npm 검증 스크립트 |

### 이번 단계에서 수정한 파일

```
.github/workflows/deploy.yml        신규
scripts/qa-browser.mjs              신규 (22개 검사 + QA-SELF)
scripts/qa-negative.mjs             신규 (변조 5종)
scripts/audit-public.mjs            신규
scripts/lib/public-audit.mjs        신규 (규칙 공용)
scripts/lib/qa-spec.mjs             신규 (매트릭스 공용)
scripts/validate-data.mjs           --public=<dir> 추가
tests/public-audit.test.ts          신규 (양성 1 + 음성 2)
tests/qa-spec.test.ts               신규 (매트릭스 계약 5)
src/components/StatusBar.tsx        상태바 세그먼트 구조 개선
src/components/Modal.tsx            포커스 트랩·Escape·복귀
src/components/MobileDrawer.tsx     포커스 트랩·Escape·복귀
src/styles/tokens.css               루트 html overflow 차단
src/styles/shell.css                상태바 여백·스크롤 영역 FAB 여백
src/styles/workspaces.css           짧은 화면 스택 레이아웃, 폰 벤치마크 컬럼
package.json                        qa:browser / qa:negative / audit:public / verify / qa
README.md · AGENTS.md · docs/QA_REPORT.md
```

---

## 5. Web-HQ 연동 PR (DEPLOY-02 / QA-22)

| 항목 | 값 |
| --- | --- |
| PR | https://github.com/HyangDan2/HyangDan2.github.io/pull/104 |
| 상태 | **OPEN** (머지 안 함 — PO 승인 대기) |
| base ← head | `main` `6d9ab69` ← `feat/research-hub-link` `a8ff634` |
| 변경 | 2 파일, +4줄, −0줄 |
| 내용 | 랜딩(`index.html`)·About(`about/index.html`)의 데스크톱 내비 + 모바일 드로어에 `Research` 항목 (Info ↔ About 사이) |

### Web-HQ 회귀 검증 (QA-22)

두 트리(`6d9ab69`와 `a8ff634`)를 동시에 서빙해 같은 조건으로 캡처·비교했습니다.

| 검사 | 결과 |
| --- | --- |
| 픽셀 차이 범위 | 내비 스트립에만 국한 — 1440×900 `(712,25)-(1221,63)`, 1024×768 `(296,25)-(805,63)`, About 1440 `(705,38)-(1218,51)` |
| 모바일(390×844) | 드로어 닫힘 상태 캡처 **완전 동일**(차이 0) |
| 문서 크기 | 랜딩 1440×900 / 1024×768 정확히 뷰포트, About 페이지 스크롤 길이 변화 없음 |
| 내비 넘침 | 줄바꿈·가로 스크롤 없음(1024·1440) |
| 콘솔/네트워크 | 오류 0, 4xx·5xx 0 |
| 테마 스위치 | 다크↔라이트 정상 동작 |
| 드로어 항목 | `Web-HQ, Apps, Play, Tech, Diary, Info, Research, About` |

증거: `downloads/research-hub-qa/webhq-regression/` (`before-*` / `after-*`), `docs/qa/r100/screenshots/webhq-nav-before-after.png`

### PR 머지 조건

1. `HyangDan2/Research-Hub` 저장소 생성 → `feat/research-hub-r100` 푸시 → Pages 활성화(GitHub Actions 소스)
2. `https://hyangdan2.github.io/Research-Hub/` 응답 확인
3. 그 다음 PR #104 머지 → 랜딩 내비에서 Research 진입 확인

---

## 6. 배포 상태와 절차

### 현재 상태

- `dist/` 프로덕션 빌드는 로컬에서 생성·검증 완료(`base: '/Research-Hub/'`, 해시 자산, `/src/main.tsx` 미포함).
- Pages 워크플로는 **작성만** 되어 있고 GitHub Actions에서 실행된 적이 없습니다(저장소 없음).
- `main` 브랜치는 현재 Phase 0 커밋(`b8e98e9`)에 머물러 있습니다. **그대로 푸시하면 배포 가능한 사이트가 올라가지 않습니다.**

### 게시 절차 (PO 승인 후)

```bash
# 1) GitHub에서 HyangDan2/Research-Hub 저장소 생성 (public)
cd work/Research-Hub
git remote add origin https://github.com/HyangDan2/Research-Hub.git
git push -u origin feat/research-hub-r100

# 2) main을 QA 통과 커밋으로 올린 뒤 푸시 (main이 Phase 0에 머물러 있음)
git checkout main && git merge --ff-only feat/research-hub-r100 && git push -u origin main

# 3) 저장소 Settings → Pages → Source: GitHub Actions
# 4) Actions에서 "Build & Deploy Research Hub" 실행 → 8단계 통과 시 배포
```

> 워크오더 규칙(Feature Branch + PO Review)에 따라 **로컬 `main`은 건드리지 않았습니다.** 저장소를 처음 만들 때 `main`을 그대로 푸시하면 Phase 0 커밋이 올라가므로, 반드시 위 2단계(merge --ff-only)를 먼저 실행해야 합니다.

---

## 7. 실제 수행한 QA 결과

상세 표는 `docs/QA_REPORT.md` §2에 있습니다. 요약:

- **22/22 PASS** — QA-01(로고 기하) ~ QA-22(Web-HQ 회귀), 각 항목 실제 측정값과 증거 파일 경로 포함.
- **QA-SELF PASS** — 390×844에 고의 결함 3종을 주입해 검출되는지 확인(검사기 자기검증).
- **정적 검증**: `tsc --noEmit` 통과, Vitest **60개** 통과(8 파일), 데이터 계약 검증 `0 error / 0 warning`, 음성 케이스 6/6 기대대로, 공개 감사 70파일 무결점, 프로덕션 빌드 성공.
- **브라우저 검증**: 9개 해상도 × 2테마(18회) + Overview 외 6 Workspace × 6조건(36회) + 딥링크 6회 · 콘솔 오류 0 · 실패 요청 0.

---

## 8. 미해결 이슈 및 제한 사항

| # | 항목 | 영향 | 다음 단계 |
| --- | --- | --- | --- |
| 1 | `HyangDan2/Research-Hub` 원격 저장소 없음 | Pages 배포·실제 URL·Actions 실행 모두 불가 | 저장소 생성 후 §6 절차 |
| 2 | PR #104 링크 대상 미배포 | 링크가 404로 이동 | Research Hub 배포 후 머지 |
| 3 | 실기기(iOS Safari / Android Chrome) 미검증 | 주소창 변화·`dvh` 대응은 뷰포트 에뮬레이션으로만 확인 | 배포 후 실기기 확인 |
| 4 | 연구 데이터 없음 | Benchmark는 전부 `Pending`/`N/A` — 의도된 상태 | HDAI Testbench 측정 후 `docs/PUBLICATION_GUIDE.md` 절차로 발행 |
| 5 | 브라우저 QA 의존성 비고정 | `playwright-core`는 CI가 설치(`1.64.0` 고정) | 필요 시 lockfile에 devDependency로 고정 |
| 6 | 지표 표 가로 스크롤(320px) | 4열 표가 320px에 안 들어가 표 컨테이너 내부 가로 스크롤 | 필요 시 Sub-view 전환으로 개선 |

---

## 9. 커밋 목록

| 커밋 | 내용 |
| --- | --- |
| `b8e98e9` | Phase 0: Brand Audit and BRAND_PROVENANCE |
| `735311f` | Phase 1–3 구현 |
| `17ec2f2` → `c2eea6b` | Phase 4 Qualification + Phase 5 Delivery (이번 단계) |
| `b8e98e9` 위 후속 | 문서 커밋 — 워크플로 등록 안내(`docs/ci/`) + 본 §10 |
| `a8ff634` | (Web-HQ) `feat(nav): link Research Hub from the Web-HQ navigation` |

모든 커밋 작성자·커미터는 `HD2 <chunxiang2022@gmail.com>` 입니다.

---

## 10. 원격 푸시 이후 상태 (2026-12-05 08:20 KST)

`HyangDan2/Research-Hub`가 생성되어 `main`과 `feat/research-hub-r100`을 푸시했습니다.

- **원격 `main` = `d16a152`**, `feat/research-hub-r100` = `d16a152` (동일 트리, `--ff-only` 머지 상태)
- **히스토리 재작성 1회**: Pickle GitHub 연결에 `workflows` 권한이 없어 `.github/workflows/deploy.yml`이 포함된 커밋은 푸시가 거절됐습니다(`refusing to allow a GitHub App to create or update workflow ... without 'workflows' permission`). 워크플로 파일만 제외하고 `filter-branch`로 다시 써서 푸시했고, 그래서 `17ec2f2` → `c2eea6b`, `8959b52` → `d16a152`로 SHA가 바뀌었습니다(원본 히스토리는 `work/research-hub-archive/pre-rewrite-8959b52.bundle`에 보관).
- **워크플로는 아직 원격에 없습니다** — `docs/ci/deploy-workflow.yml.txt`(91줄, 원본과 바이트 동일)를 소유자가 웹에서 `.github/workflows/deploy.yml`로 등록해야 합니다(절차: `docs/ci/README.md`).
- **Pages는 아직 비활성** — `GET /repos/HyangDan2/Research-Hub/pages` → 404, `POST .../pages`(`build_type: workflow`) → 403 `Resource not accessible by integration`(`pages` 권한 없음). 소유자가 Settings → Pages에서 `GitHub Actions` 소스를 선택하면 됩니다.
- **기본 브랜치가 `probe-no-workflow`로 잡혀 있음** — 권한 진단용으로 만든 임시 브랜치가 첫 푸시라 기본 브랜치가 되었고, `PATCH repos`(`administration` 권한)가 403이라 API로 되돌리지 못했습니다. Settings에서 `main`으로 변경 후 해당 브랜치를 삭제해야 합니다.
