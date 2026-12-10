# PR-008 — CHAI B0.2 S01: 워크스페이스·UX 통합 (Workspace & UX Integration)

- 날짜: 2026-12-10 · 브랜치 **beta** · 기준선 `d01ff8f` (B0.1)
- 제품 버전: **0.2.0** · 릴리스 라인: 별도 Draft **`v0.2.0-rc.1`** (B0.1 draft `v0.1.0-rc.1` 보존)
- 성격: **기능·제품 통합 검증** — Intelligence Score 산출 아님
- macOS DMG: **DEFERRED** — PO UAT·교정 후 Mac 로컬 빌드 (FAIL 아님)

## 1. 만든 것

B0.1의 단일 런타임(Sole Repository·Sole Runtime·Sole Frontend) 위에 워크스페이스와 제품 UX를 얹었다.
새 Gateway·Orchestrator·Agent 프레임워크·DB는 없다.

| 요구 | 구현 |
|---|---|
| U01 워크스페이스 관리 | 실제 폴더 등록/열기/이름 변경/등록 해제, 최근 사용 정렬, 재시작 복원. 데스크톱은 Tauri `chai_pick_folder`, 웹은 경로 입력 |
| U02 파일시스템 통합 | Deep Agents `FilesystemBackend(root_dir, virtual_mode=True)`를 워크스페이스 가상 라우트로 추가. UI 파일 API와 에이전트가 같은 실제 파일을 봄. 생성·읽기·수정·이름 변경·삭제·업로드·다운로드 |
| U03 세션 바인딩 | `sessions.workspace_id`(널 허용)로 세션–워크스페이스 바인딩, 워크스페이스별 목록, 재시작 복원, 대상 변경 409 |
| U04 테마 | CSS 토큰만으로 라이트/다크·타이포·색·간격·컴포넌트·markdown/코드/표·승인/오류/경고·스크롤바를 통일. 도구 결과 가독성 최우선 |
| U05 레이아웃 | 좌(워크스페이스/탐색기/세션)·중(대화/도구/컴포저)·우(미리보기/상태), 접기·리사이즈, 390px 드로어 |

안전 경계는 백엔드가 강제한다.

- `resolve_inside()`가 `..`, `~`, 루트 밖 절대경로, 심볼릭 링크 탈출을 거부한다.
- 에이전트 도구도 같은 `FilesystemBackend` 가드를 지난다 — `workspace/../outside`는
  `Error: Path traversal not allowed`로 끝나고 실제 파일을 만들지 않는다.
- `write_file`/`edit_file`/`delete`는 기존 HumanInTheLoop 승인 없이는 실행되지 않는다.
- 등록 해제는 레지스트리 행만 지운다(`files_deleted:false`) — 실제 파일은 남는다.

## 2. 검증 (Linux, 실제 프로세스·실제 폴더)

| 스위트 | 범위 | 결과 |
|---|---|---|
| API | U01 CRUD·재시작 복원, U02 파일 CRUD·경계, U03 세션 필터·B0.1 보존 | **30/30 PASS** |
| 에이전트 경유 | 실제 LangGraph + mock OpenAI wire: 승인→재개→실제 파일, 경계 차단, 삭제 게이트, 재시작 | **24/24 PASS** |
| UI | Playwright: 화면·상호작용·대비·레이아웃 | **23/23 PASS** |

- 도구 결과 대비: 라이트 **15.57:1**, 다크 **14.46:1** (13px, WCAG AA 4.5:1 기준).
- GFM 표·코드블록 렌더 확인(`pre=3 table=1`). 승인 카드 중복 없음(`cards=1`).
- 데스크톱 1440px·모바일 390px 모두 가로 넘침 0. 모바일 드로어 `drawer=nav, width=330`.
- 세션 복원 후 승인 대기 상태에서 재개해 실제 파일이 생성됨.
- 환경: Linux x86_64 컨테이너 · Python 3.12.16 · Node 22.23.2 · Chromium 152.

원본: `evidence/artifacts/b02-s01-verification-sanitized.json` (EV-012), 화면 EV-013–EV-016.

## 3. 한계

- 모델은 mock OpenAI wire다. 실제 provider 품질·지연·툴콜 편차는 이 검증에 포함되지 않는다.
- 실제 Windows 10/11 실기 UX(다중 모니터·고DPI·드래그 감각)는 PO UAT 범위다.
- Markdown 미리보기는 원문 텍스트다(별도 렌더러를 들이지 않아 XSS 표면을 늘리지 않는 선택).
- 텍스트 미리보기 2MB, 업로드 8MB 상한.
- macOS DMG는 DEFERRED.

## 4. Windows 빌드·릴리스

Windows x64 자산은 기존 GitHub Actions(`windows-latest` 1개)에서 빌드·스모크하고 별도 draft
`v0.2.0-rc.1`에 올린다. B0.1 draft와 macOS 자산은 건드리지 않는다. publish·main 병합은 PO UAT 승인 전
금지한다.

| 항목 | 결과 |
|---|---|
| Run | `48470129550` (attempt 1, `push`, success) · build `9f1f7d3` |
| 스모크 | **PASS** — W01–W10, W01B, W11 |
| 경로 스캔 | 차단 0 · 정보성 22(CI 러너 프로필 경로만) |
| Draft | `v0.2.0-rc.1` id `476160451`, 자산 11개, 미게시 |
| macOS DMG | **DEFERRED** (FAIL 아님) |

자산 sha256과 전체 스모크 표는 `evidence/artifacts/b02-s01-windows-release-manifest-sanitized.json`
(EV-017)에 있다. 설치 파일·압축 본문은 공개 허브에 올리지 않는다.

## 5. 지능 결과와의 관계

이번 WO는 기능·제품 통합 검증이다. Phase 3 지능 결과(E-001·BR-001)의 10개 카테고리 측정치와
Intelligence Score 표기는 바꾸지 않는다. 30/30·24/24·23/23은 기능 체크 수이지 지능 점수가 아니다.
