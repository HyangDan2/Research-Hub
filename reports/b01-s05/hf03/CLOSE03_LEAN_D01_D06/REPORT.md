# HF03 잔여 교정 D01–D06 및 맥미니 Chrome 실기 검증 보고 (2026-12-17)

> **자체 검증 결과다. 독립 QA가 아니다.** Mock/스텁은 쓰지 않았다(실모델·실 SSO·실 Beta 서비스, 맥미니 Chrome).
> 기준 지시: PO 지시 "Autonomous / Lean Engineering" D01–D06. 권한·SSO 추가 테스트는 하지 않았고 권한 체계는 바꾸지 않았다.

## 1. 최종 후보와 환경

| 항목 | 값 |
|---|---|
| AGCore (Beta :8200) | **9c0bad0** — `/var/www/releases/agcore/close03-wpa-9c0bad0`, drop-in `97-close03-d0306.conf` + `agcore-close03-d0306.env` (되돌리기: 두 파일 삭제 → 96 = ce8a9fb). 이전 env 백업은 `/var/backups/hd2lab-close03-delta-20261217152219/` |
| AGCore 이번 커밋 | b738aa9 (D03·D04·D06) → 02fe02e (D02 바이너리) → e3a3ddf (D02 읽기 전용) → 9c0bad0 (D03 게이트) — 브랜치 `fix/b01-s05-hf03-close03-wpa`, push 완료 |
| FE | **ce070d4** (D02 getFile) → 스토어 **2026.12.17.5** (sha256 1ffdce86…, source 50a9972c…). **Beta만** 배정(이전 .4). Public은 .4 유지 |
| AGTools (Beta :8016) | 520d895 (변경 없음) |
| Server-HQ | 6b0f75a (변경 없음, main 미병합) |
| Beta 도구 정책 | `beta-r2` 33 → 35: `project.workflow_draft_save`, `project.item_activate` 추가 (AGCore `ToolPolicyStore`로 저장, 백업 `tool_policy.json.before-workflow`). `public-safe` 8 그대로 |
| Gateway 라우트 | `hd2ai-beta` (nvidia/nemotron-3.5-super-vl-120b-a12b, contract `nvidia:configured:131072:32768`) |
| 계정·브라우저 | QA 계정(Google SSO), 맥미니 Chrome(Claude in Chrome) 탭에서 FE와 같은 헤더·경로로 호출. 승인은 대상(도구·경로·Workspace)을 확인한 뒤 한 건씩 결정 |
| Public 서비스 | PID 불변 확인: agcore-public 4429, agtools 7684, gateway 51519 |
| 모델 호출 | 이번 약 64회(드라이버 집계; D02 첫 라운드 2건은 추정 포함) · 누적 약 231 / 600 · **429 0건** |

## 2. 항목별 결과

| 항목 | 판정 | 근거 |
|---|---|---|
| **D01** L04 Workflow | **PASS (1회)** | 아래 2-1 |
| **D02** Local Browser Workspace | **PASS (교정 3건 후)** | 아래 2-2 |
| **D03** L09b 거짓 부재·Run 상태 | **PASS** | 아래 2-3 |
| **D04** F-LIVE-05 stale revision/hash | **PASS (도구 계약), Run 1/3 PARTIAL** | 아래 2-4 |
| **D05** F-LIVE-12 Office 경로 | **PASS** | 아래 2-5 |
| **D06** L14 Canvas | **부분 — FAILED 판정 원인은 교정, 요청하지 않은 Canvas 호출은 잔존(1/3)** | 아래 2-6 |

### 2-1. D01 Workflow (도구 노출 → 선택 → Draft 저장 → 승인 → 활성화 → 실행)
- **원인**: Beta 운영 정책 `beta-r2`에 `project.workflow_draft_save`/`project.item_activate`가 없어 `/commands`에서 `available:false not_permitted_for_scope`. 모델은 노출되지 않은 도구 대신 create_file/Canvas로 우회했다(이전 L04 0/3).
- **교정**: 두 도구를 기존 정책 저장소로 추가. 코드 변경 없음. 교정 후 `/commands`에서 둘 다 `available:true, approval_required:true`.
- **실기** (`run-b760cca0052a4c88`): `workspace.list_files` → `office.xlsx.analyze` → `workspace.read_file` → `skill.list` → **`project.workflow_draft_save`** (승인 대상: `save_workflow_draft`, `monthly-sales-check`, 3단계 정의 확인 후 승인) → **`project.item_activate`** (대상 `workflows/monthly-sales-check`, 내용 해시 `sha256:906285cf…`가 방금 저장한 초안과 같음을 확인 후 승인) → 모델이 추가로 요청한 `workspace.create_file`(등록·활성화만 요청했으므로 **거절**, run CANCELLED = 기존 거절 계약).
- **디스크 교차 확인**: `.agcore/workflows/monthly-sales-check.json` sha256 `906285cf…`, `.agcore/authoring/workflows/monthly-sales-check.json` = `{"active_checksum": "sha256:cbdf2625…"}` (승인 미리보기의 전체 구성 체크섬과 같음).
- **실행** (`run-c97c66b1d57040e9`): 요청 본문 `workflow: {definition_id: monthly-sales-check, source: project, expected_content_hash: sha256:906285cf…}` (FE `composerSelection.ts`와 같은 형식). 실행 기록 `workflow_status: applied`. `find_files → list_files → read_file → office.xlsx.analyze → workspace.create_file`(대상 `reports/월간_매출_점검.md` 확인 후 승인) → **COMPLETED**. 디스크 파일 1000B, sha256 `c6d4aa95…`, "총 매출 725"(원본 6행 합계와 일치).
- Markdown 우회 생성은 없었다. 반복은 1회뿐이다.

### 2-2. D02 Local Browser Workspace (맥미니 실제 폴더)
- 테스트 폴더: 맥미니 `~/Desktop/HD2AI-로컬브라우저-QA` (회의록 .md, notes/예산.csv, notes/readme.txt, 로고.png, `.agcore/skills/meeting-summary/SKILL.md`, `.agcore/workflows/meeting-review.json`). 폴더 선택(OS 대화상자)은 사용자가 직접 했다.
- **1차 연결(FE .4, `ws_cf1a6922774d`)**: 6개 파일 모두 0바이트, 읽기는 전부 `file_not_found`. **원인(확정)**: `showDirectoryPicker()`가 주는 `FileSystemFileHandle`에는 `text()`가 없다(Chrome에서 `typeof FileSystemFileHandle.prototype.text === 'undefined'` 확인). FE가 `handle.text()`를 호출해 매번 예외 → `text=null`로 등록됐다.
- **교정 1 (FE ce070d4)**: `getFile()`로 읽고, `size_bytes`는 실제 파일 크기. 바이너리와 예산 초과 파일은 기존 계약대로 내용 없이 등록. 함수는 `browserFolder.ts`로 분리하고 테스트 추가.
- **2차 연결(FE .5, `ws_3329d311bd00`)**: READY 5, 색인 제외 1(로고.png, 보기 전용), 읽기 전용 배지.
  - 텍스트 조회 `run-736dc43a91ed4197` **COMPLETED**: 액션 아이템 2건(담당·마감)과 검증 코드 `LBW-7731` 정확.
  - Skill·Workflow 인식 `run-f544f73fe5d3422a` **COMPLETED**: `skill.list` 결과에 `meeting-summary`(workspace 범위), `meeting-review`(project, 활성)가 있었다.
  - 바이너리 `run-4b4bda07c97f4e51`: `view_page`가 `file_not_found` → 모델이 "파일 손상 가능성"이라고 답했다(거짓 부재). **교정 2 (AGCore 02fe02e)**: 브라우저가 내용을 보내지 않은 파일은 기존 local_browser `client_read` 계약(`provider_mismatch`, `client_read_required`, scope_limited/not_applied/retryable=false)으로 답한다. 실제로 없는 경로는 `file_not_found` 그대로. 교정 후 `run-92b42c6161c54b74`(9c0bad0)는 **PARTIAL**이고, "내용이 전송되지 않아 읽을 수 없음(content_not_captured)"이라고 정확히 답했다.
  - 쓰기 요청 `run-6b73b37dfe9e46ca`: `create_file`이 `side_effect_outcome_unconfirmed`로 바뀌어 모델에 전달됐고, 모델은 `create_directory` 승인을 다시 요청했다(우회 시도, **거절**). **교정 3 (AGCore e3a3ddf)**: 읽기 전용 거부는 쓰기 전에 일어나므로 기존 CLOSE-04 F03 계약(`effect=not_applied`, `stage=preflight`)과 이유를 단다. 교정 후 `run-01177f44ba1f4241`: `read_only_workspace` → 모델이 "브라우저 로컬 폴더는 읽기 전용 스냅샷이라 쓸 수 없다"고 답했고 우회 시도는 없었다. run FAILED는 요청한 쓰기가 불가능하므로 맞는 판정이다.
  - 참고: 같은 대상(`notes/메모.txt`)은 교정 전 run이 남긴 실행 원장의 "미확정 효과" 기록 때문에 계속 `side_effect_outcome_unconfirmed`로 막힌다. 안전 계약이라 데이터를 초기화하지 않았다.
- **명시한 제약 (Local Browser Workspace, 서버 관리형과 구분)**:
  - 읽기 전용 스냅샷이다. 생성·수정·삭제는 전부 `read_only_workspace`로 거부된다. 서버 관리형 Workspace의 쓰기 검증과는 별개다.
  - 텍스트 확장자(.md .txt .csv .json .yml .html .py .ts 등)만 내용을 보낸다. 파일당 256 KB 이하, 최대 200개, 깊이 4까지.
  - 바이너리(이미지·PDF·Office)는 목록에만 있다. 서버 읽기, Vision, 색인이 되지 않는다(`content_not_captured`).
  - 폴더 변경은 재연결(스냅샷 재전송) 전까지 반영되지 않는다.
  - Skill·Workflow는 스냅샷의 `.agcore/`에서 읽기 전용으로 인식된다. 이 화면에서 편집하거나 활성화할 수 없다.

### 2-3. D03 L09b (제외 파일 거짓 부재, Run 상태 오판)
- **교정 (b738aa9)**:
  - 크기 초과 제외를 partial로 판정하는 코드 집합이 세 곳(라이브 상태, 저장 요약, 재시작 후 복원)에서 서로 달랐다. 이를 `PARTIAL_SCAN_CODES` 하나로 통일했다.
  - `find_files`가 이름이 맞는 제외 경로를 `excluded_matches`(사유 포함)로 함께 돌려준다.
  - 즉석 등록이 크기 초과로 거부한 읽기는, 아직 스캔 기록이 없어도 scope-limited로 답한다.
- **교정 (9c0bad0)**: 게이트 `_scope_limited_lookup`은 `{"error": {"context": …}}` 형식만 읽고 있었다. 그런데 디스패처가 실제로 보내는 형식은 `{"error": true, "code", "message", "retryable", "context"}`(context가 최상위)다. 그래서 라이브에서는 scope-limited 거부가 한 번도 인정되지 않았다(기존 단위 테스트는 가공된 중첩 형식만 썼다). 두 형식을 모두 읽게 했다. 쓰기, 재시도 가능, 근거 없는 실패는 그대로 FAILED다.
- **실기**:
  - `run-84b11718472948a5` COMPLETED: "`/접근_로그.csv`는 존재하지만 등록·색인 범위에서 제외(file_too_large), 읽기·요약 불가"(부재 단정 없음).
  - Run 상태 교정은 D02 바이너리(`run-92b42c6161c54b74`)와 D04 #3(`run-595bc1bb7e17496e`)에서 FAILED → **PARTIAL**로 확인했다.

### 2-4. D04 F-LIVE-05 (파일 크기 변경 시 stale revision/hash)
- **원인**: 등록된 폴더 파일이 제한을 넘게 커지면 스캔은 해시를 못 구해 이전 revision/hash를 둔 채 크기만 갱신한다. 그 뒤 읽기는 새 바이트를 이전 해시와 비교해 `content_conflict`(재시도 신호)를 냈다.
- **교정 (b738aa9)**: 현재 revision의 등록 크기가 제한을 넘는 외부 파일은 메타데이터 단계에서 `file_too_large`로 거부한다(최종, scope-limited, `registered: true`). 행·데이터는 바꾸지 않는다. `search_text`도 `skipped_files: file_too_large, result: not_searched`를 돌려주므로 stale 내용이 제공되지 않는다(로컬 재현으로 확인).
- **실기**:
  - 3회 모두 읽기 오류는 `file_too_large`였고 `content_conflict`는 0회.
  - #3 `run-595bc1bb7e17496e` **PARTIAL**: "약 22MB가 20MB 제한을 초과, 삭제된 것이 아니라 범위 제외"라고 정확히 답했다.
  - #1 `run-f57c915dd0ed4249`는 3번째 모델 호출이 `gateway_output_limit`으로 FAILED, #2 `run-11daa4df8b984dc2`는 180초 `run_timeout`. 둘 다 도구가 올바로 거부한 **뒤의 모델 측 출력 문제**다(Gateway 변경은 범위 밖).

### 2-5. D05 F-LIVE-12 (ce8a9fb, Office 경로)
- ce8a9fb는 Beta에 배포했고 이후 후보(b738aa9…9c0bad0)에도 포함된다.
- `run-a6c8318cd089415e`(L14_8)에서 `office.xlsx.analyze {"file_ref": "/매출 보고서.xlsx"}`(`/`로 시작하는 Workspace 경로)가 **completed**였다. 이 run 자체는 3번째 모델 호출이 180초 timeout이었다.
- `run-3797eac633354d17` COMPLETED: 시트 구성(1시트, A1:C7), 지역별 합계 서울 440, 부산 285, 전체 725. 원본과 일치한다.

### 2-6. D06 L14 (요청하지 않은 Canvas 호출, 파일 생성 후 FAILED)
- **FAILED 원인(확정)과 교정 (b738aa9)**: `canvas.create_artifact` 결과에는 `artifact_id`만 있어 게이트가 바이트를 다시 읽을 수 없었고, `artifact_unverified`로 fail-closed 했다. 이제 게이트는 Canvas 저장소의 기존 가시성 검사 계약(`manager.get`)으로 해당 revision 내용을 읽어 기록된 해시와 대조한다. 변조, 다른 사용자 소유, scope 없음은 여전히 실패한다. **단위 테스트로만 확인했다.** 라이브에서는 요청하지 않은 Canvas 승인을 모두 거절했으므로 이 경로가 실행되지 않았다.
- **도구 설명 교정**: 기존 설명 "대화/요청 결과물을 Canvas Artifact로 생성"을 "사용자가 Canvas에서 보거나 편집하기를 요청한 결과물만. Workspace 파일 저장에는 쓰지 않음(workspace.create_file/update_file)"으로 바꿨다. 모델에 실제 노출된 설명이 바뀐 것을 `/commands`에서 확인했다. Canvas 자체는 제거하지 않았다.
- **실기 3회**:
  - L14_7 `run-9e2ad77d23664f9d`: Canvas 없음, `reports/매출_요약_7.md` 생성(승인 대상 확인) → **COMPLETED**.
  - L14_8 `run-a6c8318cd089415e`: Canvas 없음, 3번째 모델 호출 180초 timeout(INTERRUPTED).
  - L14_9 `run-f4d1311ab1004a01`: 노출 설명이 바뀌었는데도 `canvas.create_artifact`를 요청했다 → **거절**(CANCELLED). 시스템 프롬프트에 Canvas 유도 문구는 없다(코드 검색으로 확인).
- **판정**: 노출·스키마는 정상인데 모델이 Canvas를 고르는 **Agentic 판단 오류가 1/3 남아 있다**. PASS로 처리하지 않는다. 추가 교정은 하드코딩(키워드 차단)이나 Canvas 제거가 되므로 지시 범위 밖이다.

## 3. Delta Regression
- AGCore 9c0bad0 전체 회귀(`tests`, bench·qualification 제외): **76 failed / 1232 passed / 176 skipped / 63 errors**. 실패 목록은 기준(baseline)과 같고 **신규 실패 0**. 신규 테스트 8개는 모두 교정 전 실패, 교정 후 통과(`tests/test_b01_s05_uat_hf03_close03.py`의 `live_delta_d02~d06`).
  - 참고: 9c0bad0 첫 전체 실행에서 `test_restart_reconciles_unfinished_admission_and_requeues_index_jobs`가 1회 실패했다. 단독 5회와 파일 3회 실행은 모두 통과했고, 재실행 전체 회귀에서도 통과했다. 스레드 타이밍에 의존하는 테스트(`sleep(0.2)`)의 간헐 실패로 판단한다. 이번 변경과는 경로가 무관하다.
- FE ce070d4 전체(`tests/*.test.mjs` 268개): **55 fail**(이전 기준과 같은 수, 신규 실패 0). 신규 2개 통과, 교정 전 코드에서는 2/2 실패. `tsc --noEmit` 통과.

## 4. Gate A 판정과 QA4 후보 상태
- 완료 게이트 대조:

| 게이트 | 상태 |
|---|---|
| 잔여 결함 핀셋 교정 | D01–D05 충족. D06은 FAILED 판정 원인만 교정, 모델 판단 오류 1/3 잔존 |
| Local Browser 실제 연결 검증 | 충족(맥미니 실제 폴더, 교정 3건 포함) |
| 지원 범위 Skill·Workflow Agentic E2E | 충족(서버 Workspace에서 Workflow 등록·활성화·실행 1회, Local Browser에서 Skill·Workflow 인식) |
| Workflow 활성화·실행 실제 증적 | 충족(디스크 해시·활성 체크섬·결과 파일) |
| 변경 항목 Delta Regression, 신규 실패 0 | 충족 |
| 600회 예산·429 | 약 231/600, 429 0 |
| 최종 후보 SHA·원시 Trace 기록 | 이 문서와 `raw/` |

- **Gate A: 조건부 통과(자체 판정).** 미충족·미검증 항목:
  1. D06 요청하지 않은 Canvas 호출 1/3(모델 판단).
  2. D06 게이트의 Canvas 재검증은 라이브 미실행(단위 테스트만).
  3. D01 E2E는 1회만 반복.
  4. 출력 한도·180초 timeout으로 끝난 run 3건(D04 #1·#2, L14_8). 모델 측 원인으로 분류했지만 재현 조건은 확인하지 않았다.
- **QA4 후보 준비 상태**: 단일 후보 = AGCore **9c0bad0** + FE **ce070d4**(스토어 2026.12.17.5) + AGTools 520d895 + Server-HQ 6b0f75a + Beta 정책 `beta-r2`(35). 모두 Beta에 배포된 상태다. QA4 착수는 별도 승인 대상이다. **Main 병합과 Production 배포는 HOLD.**

## 5. 원시 증적
- `raw/beta_trajectory_20261217_d01_d06.json`: Beta AGCore `trajectory.db`에서 읽기 전용으로 내보낸 이번 세션 run 23개, 이벤트 395개(service `hd2ai-beta`, epoch ≥ 1797495000). sha256 `2c28baea…`. 토큰·쿠키·CSRF·비밀번호 패턴 검사 0건.
- run ↔ 시나리오: 본문 각 항목에 run_id를 적었다. 그 밖의 run: `run-1d7f100e38bb4175`·`run-ce37492180db420f`(D02 1차 연결, 교정 전 0바이트), `run-050cc93f83dd4a2c`·`run-36be14e8e701429a`(D02 1차 연결의 Skill·Workflow 목록·쓰기 시도), `run-8448525ccc14433c`·`run-8707dc713548406f`(D02 e3a3ddf 라운드: 쓰기·바이너리), `run-ad7d4240e896434f`(9c0bad0, `notes/메모.txt` 재시도 — 실행 원장 미확정 기록으로 차단).
- 사용자 데이터 초기화·마이그레이션 없음. 기존 Release와 Public 배정은 덮어쓰지 않았다(Public FE .4 유지).
