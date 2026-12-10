# PR-010 — CHAI B0.2 HF02: Desktop IPC · Workspace Recovery · Product UI

- 연구: R-004 CHAI (Phase 4 — Productization)
- 기준선: `c7c5951` (beta, rc.2) → HF02 교정 `fb87d8c`
- 타깃: Draft `v0.2.0-rc.3` (publish·main 병합 없음)
- 검증 환경: Linux x86_64 컨테이너 · Python 3.12 · Node 22 · Chromium 152 · mock OpenAI wire

## 요약

HF02는 PO UAT rc.2 FAIL에 대한 데스크톱 통합·워크스페이스 복구 라운드다. 지시 순서
IPC → WORKSPACE → UI → VERIFY → BUILD → PUSH를 지켰고, 새 에이전트 엔진·게이트웨이는 만들지 않았다.

## 1. HF02-A 데스크톱 IPC (P0)

`apps/web/src/chai/desktop.ts`의 두 결함을 교정했다.

1. `core()`가 Tauri core 객체 자체를 invoke로 돌려주던 계약 오류 → `window.__TAURI__.core.invoke`를
   찾아 바인딩. 브라우저에는 `__TAURI__`가 없으므로 `isDesktop()`이 false가 된다.
2. catch에서 모든 예외를 null로 바꿔 실패를 숨기던 문제 → `DesktopIpcError`로 명령 이름과 원인을 보존해
   던진다. 사용자 취소(null)와 실제 IPC 오류를 분리한다.

폴더 선택·첨부 선택·산출물 저장·백엔드 상태·데이터 폴더 열기가 같은 계약을 사용하고, UI는 IPC 오류를
구체 메시지로 표시한다. localhost IPC 보안 경계는 그대로다.

계약 회귀 `benchmarks/b02/e2e/hf02_ipc_contract.mjs` **6/6 PASS**(모의 브리지).
실제 Tauri 창의 네이티브 호출은 Linux 환경에서 **NOT-RUN**이며, Windows 실기 PASS로 표기하지 않는다.

## 2. HF02-B 워크스페이스 복구 (P0)

- 등록 직후 최신 `WorkspaceInfo`를 세션 생성에 직접 넘겨, 이전 목록 상태를 참조하던 stale 바인딩을 제거.
- 워크스페이스 선택 → 최근 세션 복원(없으면 새 세션) → 세션·워크스페이스·에이전트 도구 루트가 같은 실제 폴더.
- 한글·공백 경로에서 실제 read/write, 승인 전 파일 미생성, 승인 후 디스크 생성, `../` 400 차단,
  세션 목록 `workspace_id` 일치를 확인.
- 동일 데이터 폴더의 복사본으로 새 호스트 프로세스를 띄운 뒤에도 워크스페이스·활성 선택·세션 바인딩·메시지가
  복원됨을 확인(재기동 지속성).

## 3. HF02-C 레이아웃 / F / G 제품 UI

- 좌/우 토글을 상단 고정 Title Bar로 이동. 접기/복원 전후 버튼 좌표 동일(1440/1024/390), 별도 rail 없음.
  main은 접힘 시 `x=270 → 0`, 복원 시 원폭으로 돌아온다.
- 좌측: 프로젝트(워크스페이스) > 세션 계층, 워크스페이스별 새 세션, 접기, 최근 5개+더 보기,
  미지정 일반 대화 분리, 이름 변경/등록 해제. 좌측 파일 탐색기는 제거.
- 우측: 선택 워크스페이스의 실제 파일 계층, 미리보기·다운로드·CRUD, 에이전트 run 후 자동 갱신. 기본 표시.
- Composer `+`: 파일 첨부 / Workspace 파일 참조 / 산출물 / 스킬. 참조는 `<WORKSPACE>/<실제 경로>`로 전송되고
  핀 스킬은 `pinned_skills`로 전송된다(파일 복사·중복 주입 없음). 칩으로 식별·제거.
- 브랜딩: CHAI=Curated Harness AI, CH2AI=Curated Harness AI Server, Persona ChunHyang,
  HD2Lab, Beyond Dimensions. 원문을 재해석하지 않는다.

## 4. HDAI Frontend Design Parity — BLOCKED

Amendment 01의 Design Parity Gate는 HDAI 프런트 소스·화면 자료가 제공되지 않아 **BLOCKED/NOT-RUN**이다.
확보된 HDAI 벤치마크 스크린샷 1장은 8개 화면 동일 해상도/테마 비교의 근거가 될 수 없다.
필요 자료: HDAI 프런트 리포(또는 빌드·소스), 라이선스, Workspace/Session Explorer·Chat·Tool Execution·
Composer/Plus Menu·Artifact Panel·Settings·Sidebar Collapse·Mobile Drawer 캡처.

## 5. 검증

| 스위트 | 결과 | 산출물 |
|---|---|---|
| IPC 계약 | 6/6 PASS (모의) | `hf02_ipc_contract.mjs` |
| 워크스페이스 | PASS — read/write/승인/경계/바인딩/재기동 | `evidence/artifacts/b02-hf02-workspace-sanitized.json` |
| UI E2E | 20/20 PASS — 트리·Artifact·+ 메뉴·토글·모바일·HF01 회귀 | `evidence/artifacts/b02-hf02-ui-e2e-sanitized.json` |

화면: `b02-hf02-workspace-light.png`, `b02-hf02-plus-menu.png`, `b02-hf02-artifact-preview.png`,
`b02-hf02-mobile-drawer.png`.

## 6. 한계

- 네이티브 Tauri IPC·Windows WebView2 픽셀: NOT-RUN (Linux 환경).
- HDAI Design Parity: BLOCKED (자료 없음).
- live LLM: NOT-RUN (자격증명 없음). Intelligence Score 변동 없음.
- Windows rc.3 빌드·Draft 업로드는 이 문서 시점에 실행 전/확인 불가. rc.1·rc.2·B0.1 자산은 보존.
- macOS DMG: DEFERRED.
