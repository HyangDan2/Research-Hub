# WP-A LIVE DELTA CLOSURE — 정정 지시 수행 및 Live Delta QA 보고 (2026-12-17)

> 자체 검증 결과다. 독립 QA가 아니다. Mock/스텁은 쓰지 않았다(실모델·실 SSO·실 Beta 서비스).
> 기준 지시: PO DIRECTIVE "WP-A LIVE DELTA CLOSURE 정정" (항목 1–4). 원 워크오더 REV.00 본문은 전달받지 못했다.
> 이 보고는 정정 지시와 직전 Live UAT 보고(`../CLOSE03_LIVE_UAT/LIVE_UAT_REPORT.md`)의 미결 항목을 기준으로 한다.

## 1. 환경

| 항목 | 값 |
|---|---|
| 서비스 / 라우트 | `hd2ai-beta` → Gateway route `hd2ai-beta` (nvidia/nemotron-3.5-super-vl-120b-a12b, contract rev 171 v5, 131072/32768) |
| AGCore (Beta :8200) | **41ef569** (`/var/www/releases/agcore/close03-wpa-41ef569`, drop-in `96-close03-delta.conf` + `agcore-close03-delta.env`) |
| AGTools (Beta 전용 :8016) | **520d895** (`/var/www/releases/agtools/close03-beta-520d895`, drop-in `hd2lab-agtools-beta.service.d/10-close03-delta.conf`) |
| FE | **2026.12.17.4** = FE a19cf9a (store sha256 c2cc67ec…, source 341966a3…) — Beta·Public 배정 |
| Server-HQ | `fix/hd2ai-wpa-live-delta` 6b0f75a (nginx Beta 경로, 릴리스 스토어 프로필) — pi 반영, main 미병합 |
| 계정 | QA 계정(Google SSO). 권한: hd2ai-beta=admiral, agcore=**crew**(PO가 임시 admiral 제거), agentplace-admin=crew, ai-gateway=crew, agtools=admiral |
| Workspace | `ws_c2bf6eb0ef0d` (QA-LIVE-UAT-20261217) |
| 드라이버 | Chrome 페이지 내 fetch, FE agentClient와 같은 헤더·본문. 경로는 프로필이 주는 `/admin/hd2ai-beta/agcore/api/v1` |
| 모델 호출 | 이번 62회(드라이버 집계, 승인 후 재개 포함; run별 합 55) · 누적 167 / 600 · **429 0건** |
| 원본 | `raw/qa_live_delta_raw_20261217.json` (25 run, 비밀값 없음), `raw/public_ui_20261217.jpg` |

롤백: 각 drop-in 삭제 → daemon-reload → restart. 설정 백업 `/var/backups/hd2lab-close03-delta-20261217152219`
(nginx snippet, `hd2ai_releases.py`, `tool_policy.json.before-xlsx`). 릴리스 배정은 previous=2026.12.17.3.

## 2. 정정 지시 항목별 결과

| # | 지시 | 조치 | 판정 | 증적 |
|---|---|---|---|---|
| 1 | Public FE: 최신 FE 유지, Profile 기준 지원 기능만 노출, 미지원 Canvas 비활성 | FE a19cf9a: 기능은 프로필이 API를 줄 때만 노출(빌드 플래그만으로 켜지지 않음). Canvas 반입/반출도 주어진 Canvas 경로를 따름. 릴리스 스토어 프로필이 `features`와 엔드포인트를 함께 냄(Public 전부 false) | **PASS** | Public `/HD2AI/` 2026.12.17.4: `features` 모두 false, "Canvas 열기" 없음, Workspace 메뉴 없음. Public AGCore 4429 / AGTools 7684 / Gateway 51519 **PID 변동 없음** |
| 2 | AGCore 41ef569·AGTools 520d895 Beta 배포, Live Delta QA | 새 릴리스 디렉터리 + drop-in. 의존성 변경 없음(기존 venv) | **PASS** | health `healthy`, `gateway_connected: true`; 프로세스 cwd/PYTHONPATH가 새 릴리스 |
| 3 | Beta tool profile에 `office.xlsx.analyze` 활성화, 실제 분석 경로 검증 | AGCore `ToolPolicyStore`로 `beta-r2`에 추가(32→33), `public-safe` 불변 | **PASS 3/3** | `/commands`: xlsx.analyze available=true(docx.compare·pptx.generate는 false 유지). 3회 모두 `office.xlsx.analyze` completed, AGTools-beta 로그 `POST /api/v1/xlsx/analyze 200`. 같은 함수로 실제 파일 재계산 시 `sum 725.0`, 응답 크기 일치(313B). 답 725 3/3 |
| 4 | HD2AI Beta 권한 기반 라우트 매핑, 포괄 AGCore 권한·인증 우회 금지 | nginx `/admin/hd2ai-beta/agcore/api/v1/` 추가(가장 긴 href 매칭으로 `hd2ai-beta` 권한 적용). Beta 앱이 쓰는 API 군만 허용. `/admin/agcore/`와 같은 헤더 제거·재주입. 프로필 엔드포인트를 이 경로로 | **PASS** | QA 계정 agcore=crew 상태에서: `/admin/agcore/api/v1/workspaces` **403**, 새 경로 workspaces·commands **200**, Workspace 메뉴 표시. 미로그인 302(로그인), 허용 외 API(`health`, `config/tools/profiles`, `library`) **404** |

ADR-0016에 3-1절(Beta 경로·기능 노출)을 추가했다(Server-HQ 6b0f75a).

## 3. Live Delta QA (실패 항목 중심)

| ID | 반복 | 판정 | 내용 |
|---|---|---|---|
| L05 Excel 분석 | 3 | **PASS 3/3** | 위 항목 3. 이전 FAIL 원인(프로필 미포함) 해소 |
| L06 PDF/DOCX | 3 | **PASS 3/3** | DOCX `read_file`이 기본·`direct_parse`·`auto` 모두 completed(parser_failed 0). 답 DELTA-2619 / **ECHO-3348**(원본 document.xml에서 확인). F-LIVE-03 해소 |
| L09b 한도 초과 제외 파일 | 5 | **부분 PASS** | 서버: 스캔 요약이 `접근_로그.csv`를 `file_too_large` 제외로 기록(`excluded_paths`). `read_file`은 "없음" 대신 `file_too_large`를 돌려줌(F-LIVE-07 수정 동작). #1 답 정확("존재하지만 크기 제한으로 읽을 수 없음")이나 run FAILED(`tool_failed_unrecovered`): 실패에 `scope_limited`가 없었다. 이 제외를 기록한 스캔이 16:35:34에 끝났으므로 #1이 그 전 요약으로 판정됐을 가능성이 있다(미확인). #2–#4는 `read_file` 없이 목록 안내대로 "등록·색인 범위에서 확인되지 않음"(부재 단정 없음). **#5는 "존재하지 않습니다"로 부재 단정**(모델이 목록 안내를 따르지 않음) |
| L04 워크플로 등록 | 3 | **FAIL 0/3** | 여전히 `project.workflow_draft_save` 미사용. #1 `canvas.create_artifact`, #2 본문에 "활성화 완료"라고 적은 `create_file` → 둘 다 거절(파일 없음). #3 **신규 결함 F-LIVE-12**로 FAILED(아래) |
| L14 결과물 생성 | 3 | 파일 3/3 생성, run 2/3 COMPLETED | `_4`·`_5` COMPLETED(`_4`는 xlsx.analyze 사용). `_6`은 요청하지 않은 Canvas 아티팩트를 만든 뒤 파일 생성 → FAILED(F-LIVE-11 동일 패턴) |
| L15b 대용량 문서 전체 요약 | 2 | **FAIL 0/2** (WP-B 후속) | 1–2회 읽고 16장 부근에서 끊긴 답을 COMPLETED로 보고, partial 없음(F-LIVE-06 동일) |
| L01 회귀 | 1 | PASS | 85,000 / 21,000, 근거 파일 명시 |
| L07 회귀 | 1 | PASS | 새 경로로 대화 바인딩 200 → 첨부 업로드 202 → 답 ZETA-7731 / 품질보증실. 다른 대화에서 같은 첨부 404 `reference is not usable for this run` |
| L10 회귀 | 승인·거절·취소 각 1 | PASS | 승인 → `reports/승인테스트_D.md` 생성. 거절·취소 → CANCELLED, 파일 없음 |

### 절차상 오류 (보고)
`D-L14_6` 승인 대상을 확인하기 전에 일괄 승인 호출에 포함했다. 그 첫 승인은 요청하지 않은 Canvas 아티팩트 생성
(`canvas.create_artifact`)이었다. 아티팩트는 Canvas 저장소에 만들어졌다(Workspace 파일은 아님). 이후 승인은 대상(작업, 경로)을
확인한 뒤에만 했다.

## 4. 신규 결함과 교정

**F-LIVE-12: Office 파일 참조가 Workspace 도구가 보여 주는 경로를 거부**
- 증상: L04 #1·#3에서 `office.xlsx.analyze(file_ref="/매출 보고서.xlsx")`가 `file_resolution_failed`로 실패했다. #3은 이 때문에 FAILED.
- 원인: Workspace 도구는 경로를 `/reports/a.xlsx` 형태로 보여 주고 그 형태를 다시 받는다(`_normalize_paths`). 반면 선언된 파일
  참조 해석(`dynamic_discovery._attach_declared_workspace_refs`)은 단일 경로 게이트에 바로 넘겨 앞의 `/`를 절대경로로 거부했다.
- 교정: AGCore **ce8a9fb**. 앞의 `/` 하나만 떼어 같은 상대경로로 해석한다. `//`, `..`, 없는 파일은 여전히 상류 호출 전에 거부된다.
- 테스트: 신규 테스트가 수정 전 실패, 수정 후 close03 파일 45 passed. 전체 회귀 76 failed / 1225 passed / 176 skipped / 63 errors,
  기준선 대비 **신규 실패 없음**.
- **Beta 미배포.** 정정 지시가 승인한 배포 대상은 41ef569다. ce8a9fb의 Beta 배포에는 별도 승인이 필요하다.

## 5. 결함 상태

| ID | 내용 | 상태 |
|---|---|---|
| F-LIVE-01 | Beta가 admiral 전용 `/admin/agcore/` 사용 | **해소** (항목 4, 임시 agcore 권한 제거 후 검증) |
| F-LIVE-02 | 빌드 플래그 누락 패키징 | 해소(직전), 이번에 기능 노출은 프로필 기준으로 바뀜 |
| F-LIVE-03 | DOCX section_path 누적 → parser_failed | **해소** (520d895, L06 3/3) |
| F-LIVE-05 | 한도 초과로 바뀐 기존 등록 파일의 오래된 revision/hash → content_conflict | **미해결** (`대용량_로그.csv` 색인 FAILED 상태 그대로). 이번에 교정하지 않음 |
| F-LIVE-06 | 대용량 문서 전체 요약이 잘린 채 COMPLETED | 미해결, WP-B 후속(지시대로 구현 안 함) |
| F-LIVE-07 | 한도 초과 파일을 "없음"으로 보고 | **도구 수준 해소**(스캔 제외 기록·`file_too_large`). 남은 것: 모델이 목록 안내를 무시하고 부재를 단정한 1/5, 정확한 답인데 FAILED가 된 1/5(타이밍 가능성, 미확인) |
| F-LIVE-09 | 워크플로 등록에 잘못된 도구·허위 "활성화 완료" | 미해결(모델 행동). 승인 게이트가 막아 파일·아티팩트 미생성 |
| F-LIVE-11 | 요청하지 않은 Canvas 아티팩트 → run FAILED | 미해결, Canvas 후속(지시대로 구현 안 함) |
| F-LIVE-12 | Office 파일 참조의 앞 `/` 거부 | **교정 ce8a9fb, Beta 미배포** |

## 6. 남은 판단 사항 (Human PO)
1. AGCore ce8a9fb(F-LIVE-12) Beta 배포 승인 여부. 배포하면 L04 #3·L09b 재확인을 권한다.
2. QA 계정에 `agtools=admiral` 권한이 남아 있다. 이번 작업에서 건드리지 않았다.
3. F-LIVE-05 교정 착수 여부, F-LIVE-07 잔여(검색에서 정확한 이름의 제외 파일 안내)를 후속으로 둘지.
4. Server-HQ `fix/hd2ai-wpa-live-delta`, FE·AGCore·AGTools 브랜치의 main 병합과 Production 배포는 HOLD.

## 7. 테스트 한계
- Server-HQ `test_hd2ai_releases.py`는 pi 환경에서 테스트 로그인 자체가 실패한다(수정 전 main에서도 5건 실패). 프로필 출력은
  `ReleaseStore`로 직접 확인했다(Beta/Public/Gateway 직결/교차 바인딩 거부).
- FE 테스트는 기준선과 같은 55건 실패(신규 없음), 신규 2건 통과, tsc 통과.
- 실제 Windows GUI·Desktop 검증은 하지 않았다.
