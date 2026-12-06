# AGENTS.md — HD2Lab Research Hub 작업 규칙

이 문서는 이 저장소에서 작업하는 AI 에이전트(그리고 사람)가 **반드시 지켜야 하는 규칙**입니다.
워크오더 `WO-RESEARCH-HUB-R100`과 `docs/BRAND_PROVENANCE.md`가 상위 기준이며, 충돌하면 그쪽이 우선합니다.

## 1. 절대 금지

1. **가짜 연구 수치.** 측정하지 않은 값을 숫자로 표시하지 않습니다. 결측은 `null` → `N/A` / `Pending`.
2. **결측의 0 변환.** 평균·합계·차트 어디에서도 `null`을 0으로 바꾸지 않습니다.
3. **종합 점수 생성.** `Overall Score`, `Intelligence Gain`, `Composite Score` 같은 집계 필드를 만들지 않습니다.
   `schemas/integrity.js`가 이런 키를 발견하면 error로 처리합니다.
4. **미완료 실험의 성공 표시.** `planned`/`running`/`failed` 실행을 완료로 바꾸지 않습니다.
5. **조건이 다른 실행의 동일 조건 표시.** 조건 필드가 `null`이면 "같은 조건"이 아닙니다.
6. **Evidence 없는 검증 완료.** 완료된 Run에 Artifact가 없으면 검증 완료로 표시할 수 없습니다.
7. **Radar Polygon 생성 (측정 전).** 측정값과 정규화 공식이 없으면 빈 격자만 그립니다.
8. **브랜드 변형.** 로고 기하(17×22, 3px/2px, `skewY(-23deg)`), 테마 토큰, `HD2Lab` 명칭, `Beyond Dimensions.` 문구를 바꾸지 않습니다.
9. **새 테마 스위치 제작.** 공식 `hd2-theme.js`가 주입하는 Sun/Moon 슬라이드만 사용합니다.
10. **외부 CDN.** KaTeX·ECharts·폰트를 포함한 모든 런타임 의존성은 자체 번들에 포함합니다.
11. **민감 정보 커밋.** API 키, 토큰, 비공개 저장소 URL, 내부 네트워크 주소, 개인 로컬 경로, 미승인 원본 로그는 `public/`에 넣지 않습니다.

## 2. 브랜드 자산

- `public/assets/hd2lab/`의 7개 파일은 **Web-HQ `6d9ab69` 원본과 바이트 동일**해야 합니다. 수정·리포맷·최적화 금지.
- `src/styles/tokens.css`의 토큰 값은 `docs/BRAND_PROVENANCE.md` §3 표와 일치해야 합니다.
- 로고는 CSS로만 그립니다. SVG/이미지 로고를 새로 만들지 않습니다.
- 페이지 경로는 항상 `base`(`/Research-Hub/`) 기준입니다. `/assets/...` 같은 루트 절대 경로를 쓰지 않습니다.

## 3. 데이터 계약

- 스키마는 `schemas/*.js`(Zod, ESM + JSDoc)가 단일 소스입니다. 필드를 바꾸면 스키마·데이터·문서(`docs/DATA_CONTRACT.md`)를 함께 바꿉니다.
- `schemaVersion`은 호환되지 않는 변경에서만 올립니다. 필드 추가도 스키마 버전과 문서에 반영합니다.
- 교차 문서 규칙은 `schemas/integrity.js` 한 곳에만 구현합니다. 앱·스크립트·테스트가 같은 함수를 씁니다.
- 합성 fixture는 `tests/` 안에만 둡니다. `public/data/`에 예시 수치를 넣지 않습니다.
- 데이터 변경 후 반드시 `npm run validate:data`를 통과시킵니다.

## 4. 코드 규칙

- React 19 + TypeScript strict + Vite. `npx tsc --noEmit`이 통과해야 합니다.
- 연구 수치를 컴포넌트에 하드코딩하지 않습니다. `public/data` → Zod → domain → component 순서로만 흐릅니다.
- 스크롤 금지 원칙: `html`, `body`, `#root`, `.app-shell`에 스크롤을 만들지 않습니다. 콘텐츠가 넘치면 Reader/Pane 내부 스크롤, Pagination, Sub-view, Drawer/Modal을 사용합니다.
- 우하단 고정 공유 버튼(`.hd2-share`, 48px, bottom 18px)과 콘텐츠가 겹치지 않게 스크롤 컨테이너에 `padding-bottom`을 둡니다. 상태바는 `padding-right: 76px`로 버튼 자리를 비웁니다.
- 스크롤 금지를 이유로 텍스트를 잘라내지 않습니다. 고정 그리드가 들어가지 않는 높이(≤820px)에서는 1열 스택 + 내부 스크롤로 전환합니다.
- 새 Workspace를 추가하면 `src/app/navigation.ts`의 `NAV_ITEMS`와 `ROUTE_PATHS`에 함께 등록합니다 (테스트가 검증).
- 사용자에게 보이는 오류는 "데이터 계약 오류"처럼 원인을 밝히고, 수치를 대신 만들지 않습니다.

## 5. 검증

```bash
npm run typecheck
npm run test
npm run validate:data
npm run qa:negative      # 데이터 계약 음성 케이스 (변조 데이터가 통과하면 실패)
npm run audit:public     # 공개 산출물 보안 감사 (--strict)
npm run build
npm run qa:browser       # 9개 해상도 × Light/Dark, QA-01~22 (+ QA-SELF)
```

모든 단계가 통과해야 커밋합니다. 테스트를 통과시키기 위해 검증 규칙을 약화시키지 않습니다.
Browser/Visual QA 전에는 "Release Ready"라고 보고하지 않습니다.

- QA 매트릭스(해상도·딥링크)는 `scripts/lib/qa-spec.mjs`가 단일 소스이고 `tests/qa-spec.test.ts`가 강제합니다. 매트릭스를 줄이지 않습니다.
- 검사기는 `QA-SELF`에서 고의 결함 3종을 스스로 주입해 검출되는지 확인합니다. 이 검사가 실패하면 다른 PASS도 믿지 않습니다.
- 결함을 찾으면 `docs/QA_REPORT.md` §3에 발견·원인·교정·재검증을 남깁니다.

## 6. Git

- 커밋 작성자: `HD2 <chunxiang2022@gmail.com>` (author = committer).
- 작업 브랜치: `feat/research-hub-r100`.
- Web-HQ 등 다른 저장소의 Production 설정을 별도 승인 없이 수정하지 않습니다.

## 7. 문서

- 사용자에게 보이는 문구는 한국어를 기본으로 하되, Workspace 이름·상태 값·지표명은 워크오더의 영문 용어를 유지합니다.
- `docs/BRAND_PROVENANCE.md`는 Phase 0 감사 기록이므로 사후에 값을 덮어쓰지 않습니다. 변경이 필요하면 변경 이력에 덧붙입니다.

## HDAI Architecture Review Gate

모든 HDAI Work Order는 AGCore의 GATE-01~07과 같은 Component ID 및 Work Order ID를 쓴다.
구조 변경이 없으면 기존 Snapshot에 UNCHANGED를 기록한다.
착수 전에 현재/목표 UML, 코드 SHA, 영향도를 공개 가능 범위에서 검토한 뒤 구현한다.
구현 이후 실제 Snapshot과 Diff, 검증된 평가군 집계, CTQ와 Blocker를 갱신한다.
운영 형상과 실험 형상, 계획과 실제, 전달 대리지표와 Desktop 전달 실측을 구분한다.
Research-Hub는 이 기록을 표시하며, 코드 또는 배포 승인 상태를 추정하지 않는다.
