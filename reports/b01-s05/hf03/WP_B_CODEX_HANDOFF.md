# WP-B 기술 인계 — Claude → Codex (B01-S05 HF03 CLOSE-03, 2026-12-17)

> 이 문서를 받는 사람은 Codex다. 실행 지시는 [`WO-B01-S05-HF03-WPB-REV00.md`](WO-B01-S05-HF03-WPB-REV00.md)에 있다.
> 이 문서는 그 지시를 수행하는 데 필요한 사실만 담았다. 여기 적힌 사실은 다시 조사하지 않아도 된다.
> "미확인 단서"라고 표시한 것만 직접 확인한다.
> WP-A 종료 판정은 [`WP_A_FINAL_CLOSURE.md`](WP_A_FINAL_CLOSURE.md)에 있다.

## 0. 먼저 읽을 것 (순서대로)
1. `/Volumes/Storage/CLDWS/AGENTS.md`: 작업 규칙. pi QA 라우트로 실모델 검증, 429가 나면 즉시 중단, 보호 라우트 금지.
2. `/Volumes/Storage/CLDWS/docs/STD-01_AGENT_TOOL_READ_PAGING.md`: 읽기 페이징 표준 초안 v1. R1–R8 규칙이 WP-B의 설계 기준이다.
3. `HF03_CLOSE02_LIVE_STRESS.md` §5: R1c 실측. 460K 기준선이 여기서 나왔다.
4. `CLOSE03_LIVE_UAT/LIVE_UAT_REPORT.md`: L15 행과 F-LIVE-06.

## 1. 아키텍처와 저장소 역할

```
사용자 브라우저 ─ FE(hd2ai-beta, React/Vite) ─ nginx /admin/hd2ai-beta/ (Server-HQ: SSO·Release Store·allowlist)
                                              │
                                              ▼
                                   AGCore (FastAPI, 에이전트 런타임) ── AGTools (문서 파싱·Office 분석)
                                              │
                                              ▼
                                   Gateway (Unix socket 추론 라우터, 라우트 계약) ── NVIDIA nemotron
Desktop(HDAI, Tauri+hdai supervisor)는 AGCore·AGTools·FE·DTA를 묶어 로컬에서 같은 구조로 띄운다.
```

| 로컬 clone (`/Volumes/Storage/CLDWS/`) | GitHub | 역할 | WP-B 관련성 |
|---|---|---|---|
| `AGPilot0005` | HyangDan2/AGPilot0005 | **AGCore**: 런타임(run·step·모델 호출·도구 디스패치·컨텍스트 압축·delivery gate), Workspace, Canvas, Workflow, 실행 원장 | **주 작업 대상** |
| `AGPilot0006` (+ worktree `AGPilot0006-wt`) | HyangDan2/AGPilot0006 | **AGTools**: DOCX/PDF/XLSX 파서, `document.*`(outline·read_chunk·search), `office.xlsx.analyze` | 목차·구간 읽기 API가 필요할 때만 |
| `AGPilot0011` | HyangDan2/AGPilot0011 | **FE** `hd2ai-beta/`: 채팅, Workspace, 승인 UI, coverage·partial 표시 | Coverage 상태 표시가 바뀔 때만 |
| `AGPilot0010` | HyangDan2/AGPilot0010 | **Gateway**: 라우트·정책. 변경 금지 | 없음(읽기만) |
| `AGPilot0017` | HyangDan2/AGPilot0017 | **Desktop** HDAI: 번들, `release-manifest.json`(DTA 핀) | 없음 |
| Server-HQ (`/Volumes/Storage/AGWS/Server-HQ`) | HyangDan2/Server-HQ | pi 운영 콘솔: SSO, nginx, `ReleaseStore`, 서비스 경로 | 없음 |
| `Research-Hub` | HyangDan2/Research-Hub | 증적·보고서(추가만 함) | 결과 기록 |

### WP-B가 건드리게 될 AGCore 코드 지도

| 영역 | 파일 · 심볼 |
|---|---|
| 읽기 페이지 크기 | `app/workspace/tools.py` `_workspace_read_file`; R1c 이후 `_read_page_tokens`, `_spend_run_read_budget`. `app/workspace/reader.py`(바이트 예산 절단) |
| 스텝별 남은 입력 예산 | `app/runtime/state.py` `AgentState.tool_read_budget_tokens`(R1); `app/runtime/graph.py` `record_tool_read_budget`(R1) |
| 컨텍스트 압축 | `app/runtime/context.py` `compact_with_report`(3단계 동적 압축, `CompactionReport`); `app/runtime/graph.py` 146행 부근(예산 결정·압축), 206행 부근(고정된 파일 읽기 오프로드 → rolling compaction), 381행(오버플로 재시도). 정책은 `app/core/runtime_config.py` `compaction_policy` |
| 도구 결과 원본 보관 | `app/runtime/tool_evidence.py`(증적 저장·복원), `app/runtime/conversation_archive.py`(`tool_evidence` 테이블, semantic compaction) |
| Evidence Coverage | `app/knowledge/references.py` `CoverageStatus{covered,missing,failed}`, `EvidenceEntry`, `compute_coverage`; `app/runtime/tasks/coverage.py`(분석 스냅샷 쪽 coverage·`partial_reasons`) |
| 종료 상태 판정 | `app/runtime/delivery_gate.py`(`partial_reasons`, scope-limited 판정 `_scope_limited_lookup`, 산출물 재검증); `app/runtime/truthfulness.py`(저장 주장 검증) |
| 예산·시간 | `app/core/runtime_config.py`(`DEFAULT_MAX_TOOL_CALLS=16`, `DEFAULT_RUN_TIMEOUT_SECONDS=180`, `max_tool_calls` 상한 32); `app/runtime/delegation.py`(run 예산 `budget.consume`); `app/runtime/runner.py` 1728·2015행(`run_timeout`); `app/runtime/langgraph_r1.py` 131·1053·1071행 |
| 모델 호출 | `app/runtime/graph.py` `_invoke_client`(480–560행); `app/gateway/client.py`(`finish_reason` 파싱 324·424행) |

### 미확인 단서 (코드를 읽고 찾은 것, 실측으로 확인하지 않음)
1. **출력 상한 2048.**
   - `graph.py` 500행: run 예산이 있으면(Beta의 delegation budget 경로) 모델 호출마다 `max_tokens = min(2048, …)`로 둔다.
   - nemotron은 reasoning 토큰도 출력 예산에서 쓴다. 그래서 긴 최종 답이 1–2 KB에서 잘린 것(F-LIVE-06, L15 "SEC-50-알"에서 끊김)과 `gateway_output_limit`을 설명할 수 있다.
2. **에이전트 경로는 `finish_reason`을 무시한다.**
   - `graph.py` 593·646행은 `finish_reason`을 받기만 하고 쓰지 않는다.
   - 분석 Task 경로(`app/runtime/tasks/services.py` 246·275행)는 `length`를 `output_token_limit`으로 처리한다.
   - 에이전트 run의 최종 답이 `length`로 잘려도 COMPLETED가 될 수 있다(과제 6의 직접 원인 후보).
3. **예약 토큰과 실제 사용량의 차이.** `budget.consume(tokens=input_limit + output_limit)`는 실제 프롬프트가 아니라 입력 예산 전체를 예약한다. 호출 수가 늘면 run 토큰 예산이 실제보다 빨리 소진될 수 있다(과제 7과 관련).

## 2. 기준 형상 · 브랜치 · 실행 환경

| 항목 | 값 |
|---|---|
| WP-B 시작점(QA4 후보) | AGCore **9c0bad06e0d1cb041a1820901e06e9c4e55bf5ab** (`fix/b01-s05-hf03-close03-wpa`), AGTools 520d895, FE ce070d4, Server-HQ 6b0f75a |
| WP-B 실험 브랜치 | AGCore `exp/b01-s05-hf03-close03-wpb-readpaging` = **d6a931172faa96209a7685245db45527695f3798** (qa3 2aa8f5f 위 3커밋, 아래 §4) |
| 실험 브랜치 ↔ 9c0bad0 | **충돌 있음**: `app/workspace/tools.py` 한 파일(git merge-tree 확인). 나머지 4개 파일은 자동 병합됨 |
| 로컬 Python | `/Volumes/Storage/CLDWS/.venv-agcore/bin/python` (AGCore 테스트용, 그대로 사용) |
| FE 테스트 | `cd AGPilot0011/hd2ai-beta && node --test tests/*.test.mjs`, 타입 검사 `npx tsc --noEmit -p .` |
| pi 접속 | `ssh -S ~/.ssh/cm-pi@192.168.219.122:22 -o ControlMaster=no raspberrypi` (사용자 pi, 무비밀번호 sudo) |
| Beta 라우트(운영 Beta) | `hd2ai-beta`: nvidia/nemotron-3.5-super-vl-120b-a12b, contract `nvidia:configured:131072:32768` |
| QA 라우트(개발 검증용) | `hd2ai-beta-qa`: 같은 모델, context 262,144 / output 16,384, Gateway rev 169, route v3. 테스트벤치는 AGENTS.md §2 |
| QA 테스트벤치 현재 코드 | `/opt/hd2ai-beta-qa/runtime-staging/source-staging/qa-code-close02-tg` (AGCore R1c d6a9311, AGTools 50a0225). 입력 가드는 추정 토큰(UTF-8 바이트 ÷ 3, 올림) |
| 의존성 | WP-A에서 바뀐 것 없음(Beta는 기존 venv `/opt/hd2lab-close03/agcore-venv`). 새 패키지가 필요하면 새 venv 사본에 설치하고 기존 venv는 건드리지 않는다 |

## 3. WP-A 완료 사항과 잔여 결함
- 완료 내역과 판정은 `WP_A_FINAL_CLOSURE.md` §2–§3에 있다. 다시 검증하지 않는다.
- **WP-B로 넘어오는 결함**:
  - **F-LIVE-06 / L15·L15b**: 긴 문서 "전체 요약"의 답이 잘렸는데 COMPLETED로 끝나고, partial 표시 없이 "80장 모두 확인"이라고 답한다. 실측 4+2회 모두 FAIL.

    | 실행 | run | 결과 |
    |---|---|---|
    | L15 | `run-a3d16bfffd7e46ec` | read 2회, 입력 85,943 / 출력 2,314 토큰, 80개 코드 중 49개 |
    | L15b #2 | `run-f87ba8c8364e4fb4` | 80개 중 8개 |
    | L15b #3 | `run-67ae49a341b74c10` | 80개 중 30개 |
    | 나머지 1회(L15 묶음 4회 중) | — | 80개 중 27개 |

  - **R1c L4-1**: 15만 자 "요약해줘" 요청을 기본 6k 페이지로 11회 순차 읽기 → 12번째 호출이 가드에 막혀 실패. 입력 누적 **약 465K**(PO 기준 수치 460K).
  - **R1b/R1c "끝으로 점프"**: 첫 페이지를 읽고 `offset`을 끝으로 옮긴다. 중간을 읽지 않고 completed가 된다.
  - **L3 다중 장문**: 한 스텝에서 32k 읽기 3개를 병렬로 해 다음 호출이 차단된다(0/2).
  - **D04·L14_8**: `gateway_output_limit` 1건, 180초 `run_timeout` 2건. 예산·종료 정합(과제 7)에서 함께 본다.
- **WP-B로 넘기지 않는 것(별도 후속 과제)**:
  - Canvas 제거, Artifact Explorer, 요청하지 않은 Canvas 호출(D06/F-LIVE-11)
  - 메모리 경량화
  - Local Browser Workspace 기능 확장
  - 권한·SSO
  - Windows 네이티브(A-06)

## 4. 실험 브랜치 `exp/b01-s05-hf03-close03-wpb-readpaging` (R1 → R1c)

| 커밋 | 내용 | 실측 결과(QA 라우트) |
|---|---|---|
| d2be7c7 **R1** | `workspace.read_file` 기본 페이지를 고정 `min(2000, budget)`토큰(≈6,000자)에서 "남은 입력 예산 ÷ 2"(최대 32k, 최소 64)로 바꿈. 명시 `max_tokens`도 이 값이 상한. 계약을 모르면 2,000 유지 | 60k 2/2. 150k·300k는 0/4(한글 32k토큰 페이지가 96k자로 오버플로) |
| ee71c19 **R1b** | 페이지를 글자가 아닌 UTF-8 바이트(추정 토큰 × 3)로 자름. 직접 파싱은 최악값(3바이트/자)으로 요청. 같은 스텝의 여러 읽기가 남은 예산을 나눠 씀 | 60k·150k 4/4. 300k 0/2(테스트벤치 바이트 가드). 150k "전체 요약"은 끝으로 점프 |
| d6a9311 **R1c** | run 안에서는 기본 페이지를 **6k 토큰으로 고정**하고, 남은 예산은 상한으로만 씀 | L1 6/6, PDF 2/2, DOCX 2/2. L3 0/2. **L4-1 실패(11회, 누적 465K)**. 끝으로 점프는 여전함 |

- 변경 파일: `app/runtime/graph.py`, `app/runtime/state.py`, `app/workspace/reader.py`, `app/workspace/tools.py`, `tests/test_b01_s05_uat_hf03_close02.py`(R1 테스트 9건). 합계 +201/−15.
- R1c의 회귀 결과는 당시 기준선과 같고, 신규 실패 0이었다.
- **결론(CLOSE-02 판정 그대로)**: 페이지 크기만 바꿔서는 "끝으로 점프"도 "누적 46만 토큰"도 해결되지 않는다. STD-01 R7(목차·검색·구간 요약)과 R8(정직한 상태)이 WP-B 본 과제다. R1c는 그 바탕(고정 기본값 + 예산 상한 + 바이트 기준 절단)으로 재사용한다.

## 5. 원시 증적과 토큰 계측 (Research-Hub `reports/b01-s05/hf03/`)

| 경로 | 내용 |
|---|---|
| `HF03_CLOSE02_LIVE_STRESS/` | `stress_live.py`(드라이버), `gen_stress.py`·`meta.json`(코퍼스: 규정집 60k/150k/300k자 md, 감사보고서.pdf 14p, 운영매뉴얼.docx, 확인 코드), `run_r1`·`run_r1b`·`run_r1c`(원시 출력·`run.log`), `patch_tokenguard.py` |
| `HF03_CLOSE02_LIVE_STRESS.md` | R1/R1b/R1c 표(완료율, 읽기 수, 중복 읽기, 제공자 입력 토큰, 지연) |
| `CLOSE03_LIVE_UAT/raw/qa_live_uat_raw_20261217.json` | Beta Live UAT 41 run(L15 포함). run마다 `input_tok`·`output_tok`·`model_calls`·traces |
| `CLOSE03_LIVE_UAT/raw/l15b_truth_codes.json` | L15b 무작위 확인 코드 80개(정답) |
| `CLOSE03_WPA_LIVE_DELTA/raw/qa_live_delta_raw_20261217.json` | Live Delta 25 run(L15b 0/2 포함) |
| `CLOSE03_LEAN_D01_D06/raw/beta_trajectory_20261217_d01_d06.json` | Beta `trajectory.db`를 읽기 전용으로 내보낸 23 run, 395 이벤트(Decision/Action/Outcome) |
| `CLOSE03_ADD02_REV01_A0/`, `CLOSE03_ADD01_PERF/` | Phase 0 계측 하네스(Mock LLM, 제어면 성능). WP-B 토큰 측정에는 쓰지 않는다 |

- **Beta 코퍼스 파일**: Workspace `ws_c2bf6eb0ef0d`(QA-LIVE-UAT-20261217, server_managed)에 있다.
  - `연간_운영_백서.md`: L15, 80장, 152–177 KB
  - `분기_점검_백서.md`: L15b, 무작위 코드
  - `대용량_로그.csv`·`접근_로그.csv`: 20 MB 초과 제외 파일
- **토큰 기준선**:
  - **460K** = R1c L4-1(15만 자 전체 요약, 6k 페이지 11회)의 누적 입력이다. 테스트벤치 추정기 기준이며, 제공자 실측은 추정보다 작았다.
  - L15 = 85,943 입력 토큰 / 3회 호출(답 불완전).
  - L1 = 100–107K(32k 페이지 2회).

## 6. Beta 배포·롤백 절차 (WP-A에서 쓴 방식 그대로)
WP-B 개발 중 실모델 검증은 **pi QA 테스트벤치(`hd2ai-beta-qa`)**에서 한다. Beta 배포는 PO 승인 후에만 한다.

### 6-1. AGCore (Beta `hd2lab-agcore`, :8200)
- 현재 drop-in 체인: `/etc/systemd/system/hd2lab-agcore.service.d/`
  - `95-close03-wpa.conf`: ccf2e91, ExecStart `/opt/hd2lab-close03/agcore-venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8200 --workers 1`
  - `96-close03-delta.conf`: ce8a9fb
  - `97-close03-d0306.conf`: **9c0bad0**. `WorkingDirectory=/var/www/releases/agcore/close03-wpa-9c0bad0`, `EnvironmentFile=/etc/hd2lab-agcore/agcore-close03-d0306.env`(PYTHONPATH만 있음)
- 새 후보 배포:
  1. 새 릴리스 디렉터리 `/var/www/releases/agcore/<name>-<sha7>`에 `git archive <sha>`를 풀고 `REVISION`을 적는다.
  2. 다음 번호의 drop-in(`98-…conf`)과 env 파일을 추가한다.
  3. `daemon-reload` → `restart hd2lab-agcore`.
  4. `/api/v1/health`에서 `healthy`, `gateway_connected: true`를 확인한다.
  5. 프로세스 cwd·PYTHONPATH가 새 릴리스를 가리키는지 확인한다.
- 롤백: 마지막 drop-in과 그 env 파일을 지운다 → `daemon-reload` → `restart`. 그러면 바로 앞 번호로 돌아간다. 데이터는 바꾸지 않는다.
- env 백업: `/var/backups/hd2lab-close03-delta-20261217152219/`
- **재시작하면 진행 중인 run과 승인 대기 run이 사라진다.** 재시작 전에 대기 run이 없는지 확인한다.
- 도구 정책: `/var/lib/hd2lab-agcore/close03-beta/tool_policy.json`(`beta-r2` 35개). 반드시 AGCore `ToolPolicyStore`로만 수정한다. 백업은 `tool_policy.json.before-workflow`, `.before-xlsx`.

### 6-2. AGTools (Beta 전용 `hd2lab-agtools-beta`, :8016)
- `/var/www/releases/agtools/close03-beta-520d895`, drop-in `hd2lab-agtools-beta.service.d/10-close03-delta.conf`. 롤백은 drop-in 삭제.

### 6-3. FE (Release Store)
- 빌드:
  1. `cd AGPilot0011/hd2ai-beta`에서 `VITE_BASE_PATH=./ VITE_ENABLE_WORKSPACE=true VITE_ENABLE_CANVAS=true VITE_ENABLE_SESSION_ATTACHMENTS=true npx vite build`를 실행한다.
  2. `brand/`를 `assets/brand/`로 옮긴다.
  3. `release.json`을 쓰고 zip으로 묶는다.
- 배정: pi에서 `hd2lab-admin` 사용자로 Server-HQ `ReleaseStore.import_archive(zip)` → `assign("beta", <ver>, <prev>)`를 실행한다.
- 롤백: `assign("beta", <prev>)`. Beta 현재 값은 **2026.12.17.5**(이전 .4)이고 Public은 **2026.12.17.4**다. **Public 배정은 절대 바꾸지 않는다.**
- 상세 기록: `CLOSE03_BETA_DEPLOY/BETA_DEPLOY_REPORT.md`
- **불변 확인**: 배포 전후로 Public PID가 그대로인지 본다(agcore-public 4429, agtools 7684, gateway 51519).

### 6-4. QA 테스트벤치(개발 검증)
- AGENTS.md §2 "새 후보를 올리는 법"을 따른다.
  1. bundle → bare repo `refs/<wo>/<candidate>`
  2. 새 코드 사본 `qa-code-<wo>`
  3. 새 data-root, drop-in `zz-<wo>.conf`
  4. 준비 확인
- 이전 drop-in·코드·데이터는 지우지 않는다.
- QA 브리지는 슬롯이 하나다. 180초 timeout 뒤에는 120초 쉬고 다음 run을 시작한다(`qa_gateway_slot_busy` 429 예방).

## 7. 불변 조건과 금지 정책 (위반하면 작업 무효)
1. 하드코딩 금지: 특정 파일명·질문 문구·키워드로 분기하지 않는다. 코퍼스 이름이나 확인 코드를 코드에 넣지 않는다.
2. 우회 금지:
   - System-generated Tool Call(런타임이 모델 대신 도구를 호출해 결과를 끼워 넣는 것) 금지
   - 인자 강제 변조 금지
   - 숨은 Fallback 금지
   - 예외 삼키기 금지
   - 증적 없는 완료 판정 금지
3. 계약 약화 금지:
   - delivery gate, 승인(approval), 실행 원장(ledger) 계약을 약화하지 않는다. Approval Bypass Flag를 추가하지 않는다.
   - 테스트 통과를 위해 검증 조건을 완화하지 않는다.
   - 기존 실패 테스트를 삭제하거나 skip하지 않는다.
4. 정직한 상태: 일부만 읽었거나 출력이 잘렸으면 COMPLETED가 아니라 PARTIAL이고 사유가 있어야 한다. FAILED와 PARTIAL의 경계는 기존 `delivery_gate` 규칙을 따른다(scope-limited 읽기 거부는 PARTIAL, 쓰기·재시도 가능·근거 없는 실패는 FAILED).
5. 기존 Registry·Runtime·Workspace·Tool Policy 계약을 재사용한다. 새 도구를 노출하려면 기존 ToolPolicyStore와 카탈로그 경로를 쓴다.
6. 데이터 보호:
   - 사용자 데이터 초기화와 무단 Migration을 하지 않는다. 스키마 변경은 추가 컬럼과 하위 호환만 허용한다.
   - 실행 원장의 "미확정 효과" 기록은 지우지 않는다.
7. 릴리스·브랜치 보호:
   - 기존 Release(qa1–qa3, S04/S05)와 QA4 후보 핀을 덮어쓰지 않는다.
   - main 병합과 Production 배포는 PO 승인 전까지 HOLD.
   - force-push와 reset을 하지 않는다.
8. 라우트·서비스 보호:
   - Gateway, Public Backend, 보호 라우트(`hd2ai-admin`, `hd2ai-public`, `hd2ai-beta`의 운영 정책)를 변경하지 않는다.
   - 신뢰 프록시 헤더(`X-HD2Lab-User` 등)를 주입하지 않는다.
   - 서비스 토큰을 사람으로 위조하지 않는다.
9. 비밀값: 토큰·쿠키·CSRF는 출력하지도 기록하지도 않는다. 보고서와 로그에서 마스킹한다.
10. 실측 규칙:
    - **HTTP 429가 나오면 즉시 중단하고 보고한다.** 재시도 루프를 쓰지 않는다.
    - Mock/스텁 결과에는 "Mock/스텁 기준"이라고 적는다. 자체 검증은 독립 QA가 아니라고 표시한다.
11. Research-Hub는 추가만 한다. 원시 증적을 덮어쓰지 않는다.

## 8. 회귀 기준선과 미검증 항목

### 회귀 기준선 (`WPA_FINAL/baseline/`)

| 대상 | 명령 | 기준 |
|---|---|---|
| AGCore | `cd AGPilot0005 && ../.venv-agcore/bin/python -m pytest -q -p no:cacheprovider tests --ignore=tests/bench --ignore=tests/qualification --continue-on-collection-errors -rfE` | 9c0bad0: **76 failed / 1232 passed / 176 skipped / 63 errors**(54.9 s). 목록은 `agcore_baseline_fail.txt`(기존 기준선)와 `agcore_9c0bad0_fail.txt`(같은 집합). 전체 출력은 `agcore_9c0bad0_full.txt` |
| FE | `cd AGPilot0011/hd2ai-beta && node --test tests/*.test.mjs` | **55 fail**. 이름 목록은 `fe_baseline_fail.txt`(테스트·스위트 이름 56줄) |

- 비교 방법: `FAILED|ERROR <nodeid>` 줄을 집합으로 만들어 차집합을 본다. 신규 항목이 0이어야 한다.
- 알려진 flake: `tests/test_b01_s05_uat_hf02_close03_fix11.py::test_restart_reconciles_unfinished_admission_and_requeues_index_jobs`(스레드 타이밍). 신규 실패로 보이면 단독으로 다시 실행해서 판정한다.

### 미검증 항목 (WP-A에서 넘어옴. WP-B가 해결할 의무는 없음)
- A-06 Windows·macOS 네이티브 NOT RUN
- A-02 실제 FE warm paint, A-04 실제 TTFT NOT RUN
- F03/A-03 Human Author E2E BLOCKED
- D06 게이트의 Canvas 재검증은 라이브 미실행
- D01 E2E 1회
- 테스트벤치 바이트·추정 가드와 제품 Gateway의 실제 한도 차이(CLOSE-02 §3-2) 미검증
- 독립 QA(Muse) NOT RUN

## 9. 모델 호출 예산 상태
- Beta 라우트 누적 약 231/600(WP-A). WP-B의 실모델 예산은 워크오더 §5에 따로 정한다.
- QA 라우트 사용량은 Beta 예산과 별도로 집계한다.
