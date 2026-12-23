# AGENTS.md — HD2Lab Research Hub 작업 규칙

이 저장소는 **공개(PUBLIC)** 사이트입니다. 작업하는 AI 에이전트와 사람이 함께 지키는 규칙입니다.

## 1. 절대 금지

1. **민감 정보 게시** — 자격증명·토큰, 비공개 저장소 URL/파일, 내부 네트워크 주소, 개인 로컬 경로, 미승인 원본 로그를 `public/`·`src/`·`dist/`에 넣지 않습니다.
2. **내부 용어 노출** — 진행현황판 문구에 내부 추적 번호(`R-00x`), 작업 번호(`WO-..`), `HF`/`Phase` 코드, 40자 커밋 해시를 쓰지 않습니다(`schemas/index.js`의 `FORBIDDEN_BOARD_TERMS`).
3. **미실행의 통과 승격** — 미실행(NOT RUN)·보류 항목을 통과로 적지 않습니다. 실측하지 않은 수치를 만들지 않습니다.
4. **브랜드 변형** — CSS Skew Mark(17×22, 3px/2px, `skewY(-23deg)`), 25px/800/-1.5px 워드마크, `HD2Lab` 명칭, `Beyond Dimensions.` 문구, 테마 토큰 값을 바꾸지 않습니다.
5. **공식 자산 수정** — `public/assets/hd2lab/`의 7개 파일(파비콘 · `hd2-theme.*` · `hd2-share.*`)은 Web-HQ 원본과 바이트 동일해야 합니다. 공식 `hd2-theme.js`가 주입하는 Sun/Moon 슬라이드 스위치 외의 새 테마 스위치를 만들지 않습니다.
6. **외부 CDN** — 런타임 의존성은 모두 자체 번들에 포함합니다.
7. **워크플로 수정** — `.github/workflows/deploy.yml`은 Human Officer 소유입니다. 수정하지 말고, 워크플로가 실행하는 명령이 모두 통과하도록 유지합니다.
8. **보호된 이슈** — 열린 이슈 `#16`, `#19`, `#20`은 다른 에이전트의 진행 중 작업 기록입니다. 닫거나 수정하지 않습니다.
9. **main 병합·배포** — `main` 병합과 Pages 배포는 사용자(PO) 승인 사항입니다. 작업 브랜치와 Draft PR까지만 진행합니다.

## 2. 구조

- 화면은 두 개뿐입니다: **진행현황판**(`/`) · **문서함**(`/docs/:docId`). 새 화면은 `src/app/navigation.ts`의 `NAV_ITEMS`와 `src/app/AppRoutes.tsx`에 함께 등록합니다.
- 데이터 계약은 `schemas/index.js`(Zod)가 단일 소스입니다. 필드를 바꾸면 스키마·데이터·문서를 함께 고치고 `npm run validate:data`를 통과시킵니다.
- 앱은 `HashRouter`를 쓰고 모든 경로는 `import.meta.env.BASE_URL`(`/Research-Hub/`) 기준입니다.
- 스크롤은 셸(`html`/`body`)이 아니라 진행현황판의 `.board-scroll`, 문서함의 `.doc-scroll` 안에서만 일어납니다. 콘텐츠가 넘친다고 텍스트를 잘라내지 않습니다.
- 우하단 고정 공유 버튼(`.hd2-share`, 48px)과 겹치지 않도록 스크롤 영역에 아래 여백을 두고, 상태바는 `padding-right`로 자리를 비웁니다.

## 3. 검증

```bash
npm run typecheck
npm run test
npm run validate:data
npm run build
npm run audit:public
node scripts/qa-browser.mjs --shots=qa-shots --json=docs/qa/r100/results.json --md=docs/qa/r100/summary.md
```

- 브라우저 QA 매트릭스(1440 × 1920 × 390, Light/Dark, 진행현황판 + 문서함)는 `scripts/lib/qa-spec.mjs`가 단일 소스입니다. 매트릭스를 줄이지 않습니다.
- `QA-SELF`가 고의 결함(가로 넘침·세로 스크롤·텍스트 잘림)을 스스로 주입해 검출되는지 확인합니다. 이 검사가 실패하면 다른 통과도 믿지 않습니다.
- 테스트를 통과시키기 위해 검증 규칙을 약화시키지 않습니다.

## 4. Git

- 커밋 작성자: `HD2 <chunxiang2022@gmail.com>` (author = committer).
- 작업 브랜치: `feat/progress-board-and-docs`.
- 사용자에게 보이는 문구는 한국어 존댓말을 기본으로 하며, 짧고 읽기 쉬운 요약·표·타임라인을 씁니다.
