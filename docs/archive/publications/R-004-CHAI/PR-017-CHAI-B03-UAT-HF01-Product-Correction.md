# CHAI B0.3 UAT HF01 — Desktop Native Correction & Agent UX Completion

WO-CHAI-B03-UAT-HF01 / branch `wo-chai-b03-uat-hf01` / base `67c18fa` / implementation `620cf21`

## 결론

이 라운드는 **제품 보정**이며 Intelligence 측정이 아니다. B0.3 rc.1 PO UAT에서 확인된 Native IPC/ACL, 첨부 무결성, Workspace Native E2E, 실행 상태 UX, Composer Plus/Skill, Reasoning Control, Slash Discovery를 FIX-01~07로 교정했다.

자동/Mock 검증은 PASS다. Windows Tauri/WebView2 실기와 실제 NVIDIA LLM은 이 환경에서 **NOT-RUN**이며, Mock UI 결과를 Native PASS나 Intelligence Score로 승격하지 않는다. rc.2 패키징/Draft는 PO Gate V 승인 전까지 시작하지 않았다.

| Gate | 값 |
| --- | --- |
| Automated | PASS |
| Mock UI | 55/55 checks, 52 screenshots |
| Windows Native IPC/ACL | NOT-RUN |
| Windows Native Attachment | NOT-RUN |
| Windows Workspace E2E | NOT-RUN |
| Live LLM | NOT-RUN |
| Gate V | PO UAT REQUIRED |
| Intelligence Score | not-measured (변동 없음) |
| rc.2 Packaging | NOT-STARTED |

## 교정

- **FIX-01 IPC/ACL**: Tauri AppManifest에 7개 앱 명령을 등록하고 `main` 창에 `allow-chai-*` 최소 권한만 부여했다. Sidecar loopback 오리진만 허용하며 scheme/userinfo/host/포트를 명령 진입점에서 다시 검증한다. IPC 상태를 CONNECTING/CONNECTED/DISCONNECTED/RESTARTING/PERMISSION_DENIED로 분리하고, 3초 폴링의 동일 오류 반복을 억제하며 복구 시 오류를 지운다. 파일 선택 취소와 실제 실패를 `PickOutcome`/`IpcError.code`로 구분한다.
- **FIX-02 첨부 무결성**: Desktop·Browser·Host가 같은 계약을 쓴다. 이미지는 base64+magic byte, 텍스트는 strict UTF-8 원문, 지원 형식은 TXT/MD/CSV/JSON과 PNG/JPEG/WebP/GIF다. 10개/200000B/600000B 상한, NUL·비 UTF-8·미지원 바이너리·선언/실제 불일치를 명시적으로 거부한다. Base64를 텍스트로 해석하지 않는다.
- **FIX-03 Workspace**: 새 엔진을 만들지 않았다. 기존 Workspace/FilesystemBackend/Scope 경로를 그대로 두고 Windows 실기 재검증 항목만 분리했다.
- **FIX-04 실행 상태**: 숨겨진 실행 칩을 제거하고 실제 SSE 관찰값 기반 28px 단일 `ExecutionRow`를 표시한다. 생각 중/응답 중/도구 실행/위임/승인 대기/중단/실패를 구분하고, 첫 SSE 전에도 표시하며 완료 시 행을 지운다.
- **FIX-05 Plus/Skill**: 공용 `MenuRow`로 Lucide·모노크롬·단일 행·키보드·Selected/Disabled·Ellipsis/Tooltip을 통일했다. 세션 Artifact와 Workspace 파일을 분리하고, Skill은 이름/선택 상태/간단 설명과 기존 Pin-Unpin을 유지한다.
- **FIX-06 Reasoning**: Composer 선택을 RunRequest → Provider capability → Native ChatModel 파라미터로 실제 전달한다. 세션에 저장하고 run 시작 시 고정하며, default는 기존과 같이 파라미터를 보내지 않는다. 미지원 모델은 비활성+사유를 표시하고 미지원 값은 400으로 거부한다.
- **FIX-07 Slash Discovery**: `/` 메뉴는 실제 Runtime Registry(`/v1/tools`)의 Native/MCP 도구와 등록 Skill, UI 명령만 노출한다. 검색/↑↓/Enter/Esc/마우스와 한글 IME 가드를 적용하고, 도구 선택은 이름 삽입만 하며 실행을 강제하지 않는다.

## 검증

- `tsc --noEmit` PASS, `vite build` PASS(3135 modules), Host `compileall` PASS.
- B0.3 RC 계약 체크 PASS(`fails: []`).
- Host 첨부 경계 단위: 한글 200000B 경계, +1B 413, MD, PDF 415, image magic mismatch 415, NUL 415, `../` 이름 무해화.
- Mock UI: 실제 Host·실제 Web 번들·실제 SSE, Mock LLM/Embedding, Linux Chromium 1440/1024/390/360 Light/Dark — 55/55 PASS.
- Reasoning은 Mock 모델 요청 기록에서 `medium`이 실제 전달됨을 확인했다.

## 한계

- Windows Tauri/WebView2 실기 IPC, 외부 오리진 차단, 네이티브 파일 다이얼로그, Workspace E2E는 NOT-RUN이다. Playwright Chromium은 이를 대체하지 못한다.
- 실제 NVIDIA 모델의 reasoning 파라미터 수용과 장시간 tool 실행은 자격증명 부재로 NOT-RUN이다.
- HDAI Plus Menu 전용 화면 원본은 제공되지 않았다. 디자인 기준 SHA는 `HyangDan2/AGPilot0011` `hd2ai-beta/src` @ `83d4006ac07e2219f5584ce59e397c675a15ace6`이며, HF03 모노크롬 토큰으로 구현했다. 픽셀 동일성은 PO 확인 범위다.
- 독립 QA RC Gate는 rc.2가 없어 수행하지 않았다.

## 증거

- `b03-uat-hf01-gate-v-sanitized.json` — Gate V 판정/동결
- `b03-uat-hf01-fix-matrix-sanitized.json` — FIX-01~07 상태
- `b03-uat-hf01-visual-results-sanitized.json` — Mock UI 55 checks, viewport, 한계

## Intelligence와의 분리

이 출판물의 PASS는 기능·제품 보정 검증이다. B0.1 Core Suite, B0.4 Intelligence/Benchmark Run, 어떤 카테고리 점수도 변경하지 않는다. Live Intelligence는 기존과 같이 NOT-RUN이며 0점 대체를 하지 않는다.
