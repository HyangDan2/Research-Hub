# HD2Lab Research Hub — 진행현황판 & 문서함

`HDAI` · `CHAI` · `MicroAgent` 세 제품의 현황과 문서를 위한 공개 사이트입니다.

- **진행현황판** (`#/`) — 프로젝트 카드 3장(현재 상태·5단계 타임라인·막힌 점·갱신일), 통합 현황표, 최근 마일스톤
- **문서함** (`#/docs/:docId`) — Eleventy / PKPilot0008 스타일 Markdown 뷰어. 좌측 문서 목록, 전체 폭 본문, 우측 목차(모바일은 서랍), 체크리스트·표·코드 복사, 라이트/다크 테마

라이브: <https://hyangdan2.github.io/Research-Hub/>

## 무엇을 담고 있나

- `public/data/progress-board.json` — 세 프로젝트의 공개 안전 현황(상태, 현재 단계, 막힌 점, 통합 현황표, 마일스톤, 주의 문구)
- `public/data/docs/catalog.json` — 문서함 분류(`개요` · `HDAI` · `CHAI` · `MicroAgent`)와 문서 5편의 메타데이터
- `public/data/docs/*.md` — 사람이 읽은 한국어 Markdown 문서
- `src/` — React 19 + TypeScript + Vite 앱 (진행현황판 / 문서함 두 화면)
- `schemas/index.js` — Zod 데이터 계약과 교차 문서 규칙
- `scripts/` — 데이터 검증(`validate-data.mjs`), 공개 산출물 감사(`audit-public.mjs`), 브라우저 QA(`qa-browser.mjs`)

예전의 벤치마크 대시보드 · Mission Control · 비교 차트 · R-001~R-004 리서치 화면은 모두 정리했습니다.

## 공개 범위 원칙

- 이 저장소는 **PUBLIC**입니다. 공개 안전한 고수준 요약만 싣습니다.
- 내부 추적 번호, 커밋 해시, 비공개 저장소 주소/파일, 내부 네트워크 주소, 개인 로컬 경로, 원본 로그는 올리지 않습니다.
- 미실행(NOT RUN) 항목은 통과로 올리지 않고, 실측하지 않은 수치는 표시하지 않습니다.
- `public/data/progress-board.json`은 `scripts/validate-data.mjs`가 금지 표현(`R-00x`, `HF..`, `Phase ..`, 작업 번호, 커밋 해시, 내부 주소 등)을 함께 검사합니다.

## 개발

```bash
npm ci
npm run dev            # 로컬 개발 서버
npm run typecheck
npm run test
npm run validate:data  # 진행현황판·문서함 데이터 계약 검증
npm run build
npm run audit:public   # dist·public·src 공개 안전 감사 (--strict)
node scripts/qa-browser.mjs --shots=qa-shots --json=docs/qa/r100/results.json --md=docs/qa/r100/summary.md
```

브라우저 QA는 `playwright-core`와 Chromium이 필요합니다(앱 의존성이 아니므로 CI의 자체 단계에서 설치합니다). 로컬에서는 `CHROMIUM_PATH`로 실행 파일을 지정할 수 있습니다.

## 배포

`.github/workflows/deploy.yml`이 `main` 푸시와 Pull Request에서 **1 설치 → 2 타입 체크 → 3 단위 테스트 → 4 스키마 검증 → 5 프로덕션 빌드 → 6 브라우저 QA → 7 공개 감사**를 통과시킨 뒤 GitHub Pages(`/Research-Hub/`)로 배포합니다. 워크플로 파일은 Human Officer 소유이므로 함부로 수정하지 않습니다.

- 사이트는 `HashRouter`를 사용해 정적 하위 경로에서도 직접 접근·새로고침이 동작합니다(`#/`, `#/docs/:docId`).
- 모든 런타임 의존성은 자체 번들에 포함하며 외부 CDN을 쓰지 않습니다.
- `public/assets/hd2lab/`의 7개 파일(파비콘·공용 테마·공유 스크립트)은 Web-HQ 원본과 바이트 동일하게 유지합니다.
- 브랜드 표기: `HD2Lab`, `Beyond Dimensions.` — CSS Skew Mark(17×22, 3px/2px, `skewY(-23deg)`)와 25px/800/-1.5px 워드마크를 그대로 씁니다.
