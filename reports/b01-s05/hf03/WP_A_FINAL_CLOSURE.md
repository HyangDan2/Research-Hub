# WP-A FINAL CLOSURE — B01-S05 HF03 CLOSE-03 (2026-12-17)

> 판정: **PO 승인 CONDITIONAL PASS** (PO 지시 "WP-A Closure & WP-B Handoff", 2026-12-17).
> 아래 결과는 Claude가 스스로 검증한 것이고 **독립 QA가 아니다**. Muse의 독립 Delta QA는 아직 하지 않았다.
> 이 문서를 마지막으로 WP-A는 동결한다. 추가 핫픽스, Live UAT, 권한 검증, 반복 회귀 테스트는 하지 않는다.

## 1. QA4 후보로 고정한 형상

| 구성요소 | 저장소 · 브랜치 | SHA |
|---|---|---|
| AGCore | `HyangDan2/AGPilot0005` · `fix/b01-s05-hf03-close03-wpa` | **9c0bad06e0d1cb041a1820901e06e9c4e55bf5ab** (qa3 2aa8f5f 위에 22커밋) |
| AGTools | `HyangDan2/AGPilot0006` · `fix/b01-s05-agentic-uat-hf03` | **520d895911195fde63bcaf601bf2bef4ab11d2e0** |
| FE | `HyangDan2/AGPilot0011` · `fix/b01-s05-hf03-close03-wpa` | **ce070d474de7482a1914935ab7994bded82b7948** → Release Store `hd2ai-beta` **2026.12.17.5** |
| Server-HQ | `HyangDan2/Server-HQ` · `fix/hd2ai-wpa-live-delta` (main 미병합) | **6b0f75a0f3e7aa8986633983e9cd2cdd5cb82414** |
| Research-Hub (증적) | `HyangDan2/Research-Hub` · `fix/b01-s05-agentic-uat-hf03` | **2d8c660** (D01–D06 보고) + 이 문서를 담은 커밋 |
| Desktop · Gateway · DTA · MCPilot | 변경 없음 | Desktop `AGPilot0017` ac39cb1(qa3 핀). DTA는 Desktop 번들 핀을 그대로 쓴다 |

- 매니페스트: [`WPA_FINAL/RELEASE_MANIFEST_QA4_CANDIDATE.json`](WPA_FINAL/RELEASE_MANIFEST_QA4_CANDIDATE.json)
- **QA4 패키지(설치본)는 아직 만들지 않았다.** 이번에는 형상만 고정했다. 빌드와 릴리스는 별도 PO 승인 후에 하며, 그때도 DTA는 포함하고 기존 qa1–qa3·S04 태그는 덮어쓰지 않는다.
- Beta 운영 설정도 후보의 일부다. AGCore 도구 정책 `beta-r2`는 35개다(qa3 33개 + `project.workflow_draft_save` + `project.item_activate`).
- **HOLD**: 모든 저장소의 main 병합, Production Backend 배포, QA4 패키지 릴리스.

## 2. WP-A에서 고친 것 (요약)

| 묶음 | 주요 내용 | 커밋(AGCore 외는 표시) | 상세 증적 |
|---|---|---|---|
| CLOSE-03 A1–A5 | `.agcore` 하위 트리만 읽는 제어면, 카탈로그·run 초기화를 스레드풀로 이동, 전체 카탈로그 manifest와 `skill.list`, 스키마 기반 파일 참조 fail-closed | f258da5 35629b2 56c38be addadac c02fb3c · FE 7206049 | `CLOSE03_PROGRESS.md` |
| ADDENDUM 01 | 할당량 제외 파일을 부재로 보지 않음, 제어면을 한 번만 읽음 | f6ba659 8fa8e8a a6ded5e | `CLOSE03_ADD01_*` |
| ADDENDUM 02 · REV.01 | 검증된 revision 바이트 읽기, 캐시 권한, 스캔 요약 영속화, 제외 파일 scope-limited 판정, skill.list 페이징, 카탈로그 경로 성능 | daee866 3230a96 62f2107 8451dcd 3708d13 f406b32 23c1512 ccf2e91 · FE 266946e 9e72bec | `CLOSE03_ADD02_*` |
| Live UAT | 크기 초과 파일을 "없음"이 아닌 제외로 처리(F-LIVE-07), DOCX section path(F-LIVE-03) | 41ef569 · AGTools 520d895 | `CLOSE03_LIVE_UAT/` |
| Live Delta | Office 경로 앞 `/` 허용(F-LIVE-12), 런타임 프로필 기준 기능 노출 | ce8a9fb · FE a19cf9a · Server-HQ 6b0f75a | `CLOSE03_WPA_LIVE_DELTA/` |
| Lean D01–D06 | Workflow 도구 정책 노출, Local Browser `getFile()`, 바이너리 및 읽기 전용 거부 계약, 제외 파일 안내, 커진 파일 `file_too_large`, Canvas 재검증, 게이트의 디스패처 payload 판독 | b738aa9 02fe02e e3a3ddf 9c0bad0 · FE ce070d4 | `CLOSE03_LEAN_D01_D06/REPORT.md` |

## 3. 검증 결과 (실모델 `hd2ai-beta`, 맥미니 Chrome, 자체 검증)

| 항목 | 판정 |
|---|---|
| D01 Workflow 노출·선택·Draft·승인·활성화·실행 | PASS(1회) |
| D02 Local Browser Workspace(맥미니 실제 폴더) | PASS(교정 3건 후) |
| D03 제외 파일 거짓 부재·Run 상태 | PASS |
| D04 커진 파일의 stale revision | 도구 계약 PASS. Run 1/3 PARTIAL, 2/3은 모델 출력 한도·timeout |
| D05 Office 경로(ce8a9fb) | PASS |
| D06 Canvas | 부분. FAILED 원인은 교정했고, 요청하지 않은 Canvas 호출이 1/3 남음 |
| 이전 Live(L05·L06·L01·L07·L10) | PASS(`CLOSE03_WPA_LIVE_DELTA`) |

- 모델 호출은 누적 약 **231/600**이고 **HTTP 429는 0건**이다.
- 회귀(9c0bad0):
  - AGCore: 76 failed / 1232 passed / 176 skipped / 63 errors. 기준선과 같고 **신규 실패 0**.
  - FE: 55 fail로 기준선과 같고 **신규 실패 0**.
  - 기준선 목록은 `WPA_FINAL/baseline/`에 있다.

## 4. 남은 결함과 미검증 항목 (조건부 통과의 조건)

| ID | 내용 | 처리 |
|---|---|---|
| F-LIVE-06 / L15 | 긴 문서 전체 요약이 잘렸는데 COMPLETED로 보고되고 "다 읽었다"고 답함 | **WP-B 범위** |
| (R1c 계측) | 15만 자를 6k 페이지로 순차 요약하면 11회 호출에 입력 누적 약 46만 토큰이 들고 실패 | **WP-B 범위** |
| D06 / F-LIVE-11 | 모델이 요청하지 않은 `canvas.create_artifact`를 고름(1/3). 게이트의 Canvas 재검증은 단위 테스트만 함 | Canvas·Artifact Explorer 후속 과제 |
| D04 | `gateway_output_limit` 1건, 180초 `run_timeout` 2건(L14_8 포함) | WP-B의 예산·종료 상태 정합 과제에서 다시 측정 |
| D01 | E2E 1회만 반복 | QA4 독립 QA에서 확인 |
| F-LIVE-04 | 거절 뒤에도 trace 상태가 `awaiting_approval`로 남음(Low) | 기록만 함 |
| F-LIVE-10 | `document.read_chunk("0")` invalid_request로 호출 1회 낭비(Low) | 기록만 함 |
| A-06 | Windows·macOS 네이티브, Server/Docker | NOT RUN |
| F03 / A-03 | Human Author E2E | BLOCKED. PO 지시로 범위에서 제외 |
| A-02 / A-04 | 실제 FE warm paint p95, 실제 TTFT | NOT RUN |
| 독립 QA | Muse Delta QA | NOT RUN, 별도 PO 지시를 기다림 |

## 5. Local Browser Workspace 제약 (제품 계약)
- 브라우저가 연결한 로컬 폴더는 읽기 전용 스냅샷이다. 쓰기는 `read_only_workspace`(`effect=not_applied`)로 거부된다.
- 내용은 텍스트 확장자만 보낸다. 제한은 256 KB/파일, 200개, 깊이 4다.
- 바이너리는 목록에만 나오고 `content_not_captured`로 표시된다.
- 변경 사항은 폴더를 다시 연결해야 반영된다.

## 6. 롤백
- 절차는 [`WP_B_CODEX_HANDOFF.md` §6](WP_B_CODEX_HANDOFF.md)에 있다.
- 요약하면 AGCore는 drop-in `97` 파일을 지워 ce8a9fb로 돌아가고, FE는 Release Store에서 Beta를 `.4`로 재배정한다.
- 도구 정책은 백업 `tool_policy.json.before-workflow`에서 ToolPolicyStore로 복원한다.

## 7. 세션 종료
- Claude의 WP-A 세션은 인계 문서를 Push하면 종료한다.
- WP-B는 Codex가 맡는다. 근거는 [`WP_B_CODEX_HANDOFF.md`](WP_B_CODEX_HANDOFF.md)와 [`WO-B01-S05-HF03-WPB-REV00.md`](WO-B01-S05-HF03-WPB-REV00.md)다.
