# WO-B01-S05-UAT-HF03-CLOSE-03 ADDENDUM 01 — F01~F05 마감 보고 (Engineering self-audit)

> 자체 검증이며 독립 QA·Human PO 최종 승인을 대체하지 않는다. Main merge / RC2 / Production / S05 Final Acceptance는 HOLD.
> Mock/스텁 기준 결과와 pi 실모델(Live) 결과를 각 항목에 따로 적는다.

## 0. 핀
| 구성 | QA3 (기준선) | 후보 (WP-A + ADDENDUM 01) |
|---|---|---|
| AGCore | 2aa8f5f | `fix/b01-s05-hf03-close03-wpa` a6ded5e (c02fb3c → f6ba659 F01 → 8fa8e8a F04 → a6ded5e F05) |
| FE | 864804e | `fix/b01-s05-hf03-close03-wpa` ea7ec9f (7206049 A3 → ea7ec9f F01) |
| AGTools | 50a0225 | 50a0225 (변경 없음) |
| Desktop | ac39cb1 | 변경 없음 |
| Live route | — | hd2ai-beta-qa / nemotron-3.5-super-vl-120b-a12b / Gateway rev 169 / route v3 |
| pi 코드 사본 | — | `qa-code-close03-wpa` (c02fb3c), `qa-code-close03-wpa2` (8fa8e8a). drop-in `zz-close03-wpa.conf`, `zz-close03-wpa2.conf` |

pi 실모델 호출 합계(ADDENDUM 01 범위): F02 6회, F01/F04 9회(F01 6, F04 스트림 3). 429 없음.

## 1. 판정 표
| ID | 상태 | 근거(요약) |
|---|---|---|
| F01 Quota 제외·부재 오판 | **FIXED** (P1) — 잔여 관찰 1 | 아래 §2 |
| F02 office.xlsx.analyze 실제 실행 | **PASS (Office XLSX)**, 세션첨부·AGTools 문서ID 참조 = NOT RUN, CSV = 해당 없음 | §3 |
| F03 Human Author Skill/Workflow E2E | **BLOCKED** | §4 |
| F04 첫 SSE 지연 | **FIXED** — Mock 기준 p95 0.19 s(부하), Live 첫 SSE 0.072–0.080 s | §5 |
| F05 QA3 vs WP-A 동일 조건 | **FIXED / CONDITIONAL** — 서버 hot-path 재귀 0, commands 115 s(검열)→17 ms, 20회 오류 0. FE 앱 warm 화면 미측정 | §6 |

Gate A 최종 판정: **BLOCKED** (F03 Live Human Author 검증 불가). 그 외 미충족: A-02 앱 내 warm 화면 시간 NOT MEASURED, A-06 실제 Windows NOT RUN.

| Gate A | 상태 | 값 |
|---|---|---|
| A-01 hot-path 중복 재귀 0 | PASS (Mock/스텁) | commands 0, context/files 1(명시적 탐색) |
| A-02 warm 화면 p95 <100 ms, 오염 0 | CONDITIONAL | 서버 재검증 p95 ≤ 89.8 ms, FE 앱 렌더 미측정, 오염 0(결정적 테스트) |
| A-03 카탈로그 100%, 스킬 질문, degraded≠empty | PASS (Mock) / Live 전역만 | Workspace 스킬 Live는 F03에 막힘 |
| A-04 첫 SSE p95 <500 ms | PASS | Mock 부하 p95 0.19 s, Live 0.08 s |
| A-05 참조 매트릭스, 업스트림 전 차단 | PASS (XLSX) | 17/17 + Live 6/6. 세션첨부·문서ID NOT RUN, DOCX/PDF는 기존 회귀 유지 |
| A-06 macOS/Windows | NOT RUN (Windows) | 경로 계약 일관(역슬래시 거부) |
| A-07 신규 실패 0 | PASS | AGCore·FE 기준 지문 동일 |
QA4는 발행하지 않았다(Gate A 미통과).

## 2. F01
- 원인: 폴더 스캔은 quota(테스트벤치 25)를 넘는 파일을 `file_limit`로 건너뛰고 index status에 `scan_partial`만 남겼다. 모델이 쓰는
  `workspace.list_files`/`find_files`에는 범위 표시가 전혀 없었고, 검색 도구의 안내문은 "색인 진행 중, 직접 읽으라"는 잘못된 원인이었다.
  QA3 코드(2aa8f5f)도 같은 경로(`sync.py` file_limit 건너뜀, `find_files` 범위 표시 없음) → 기존 결함, WP-A 회귀 아님.
  (코드 대조로 확인. QA3 코드로 동일 fixture Live 재실행은 하지 않음.)
- 교정(f6ba659, ea7ec9f, quota 유지):
  - sync가 제외 수를 사유별로 기록(`quota_exceeded`, `unreadable`), 발견 완전성(`discovery_complete`).
  - IndexSummary additive: `discovered_count`, `registered_count`, `indexed_count`, `excluded_count`, `excluded_reasons`, `discovery_complete`.
    스캔이 끝나기 전이나 재시작 후에는 None(=UNKNOWN). pending/failed는 등록으로 집계, 제외와 구분. 삭제 행은 집계 제외.
  - `list_files`/`find_files`에 `listing_coverage`(원인별 안내), 검색 도구 안내문도 원인별. 진행 중 안내(FIX-11 계약)는 유지.
  - 모델 컨텍스트 `[Workspace 범위]` 한 줄. FE 상태 표시 "발견 N · 등록 M · 제외 K(파일 수 한도 K)".
- 결정적 테스트(Mock/스텁 기준, 각 c02fb3c에서 RED): 24/25/26/43개 @quota 25 → (발견, 등록, 제외) = (24,24,0) (25,25,0) (26,25,1) (43,25,18),
  제외 파일 이름 검색 시 `files_excluded 18` 동반, 삭제 후 재동기화(한 번째 패스는 정직하게 보고, 다음 패스에서 수렴), UNKNOWN, 모델 안내.
- Live(8fa8e8a, 폴더 42파일 발견): `discovered 42 / registered 25 / excluded 17 (quota_exceeded 17)`, scan_partial true.
  제외된 `매출 보고서.xlsx` 질문 3회: "존재하지 않는다" 단정 0/3, 3/3 "등록·색인 범위에서 확인되지 않음"·미등록 가능성 언급.
  실제로 없는 파일 3회: 범위 설명과 함께 거절.
- 잔여 관찰 F01-R1(P2 제안): rep3에서 모델이 제외 파일을 `read_file`로 두 번 시도 → `file_not_found` → 런 상태 `failed(tool_failed_unrecovered)`.
  답변 자체는 정직. 미등록 경로의 `read_file` 오류에 범위 정보를 싣는 것은 이번 범위 밖으로 남김.
- 증적: `CLOSE03_ADD01_F01_F04_LIVE/`, `CLOSE03_WPA_LIVE/out_quota25/`(교정 전 오판), AGCore tests `test_f01_*`.

## 3. F02
- 직접 통합 E2E(Mock LLM이 스크립트된 도구 호출만 발행, AGCore f6ba659 작업트리 — resolver는 c02fb3c 이후 불변; 실제 AGCore→manifest/registry→resolver→실제 AGTools):
  18건 중 17 PASS, 1건 해당 없음. AGTools 앞단 계측 로그로 업스트림 호출 수와 전달 바이트 SHA-256을 fixture 해시와 대조.
  - 성공: 상대경로, 파일 ID, 같은 이름 하위폴더(값 21000 vs 최상위 210으로 구분), 시트 선택(비용 6), 수식 캐시값(합 12), 병합 셀(합 12),
    20,000행(값 열 합 990,000 · 번호 열 합 200,010,000 일치), 변경 revision(파일 ID로 새 내용 5 읽음).
  - 업스트림 호출 0건으로 구조화 거절(`file_resolution_failed`): 없는 ID, 없는 경로, `../` 탈출, 절대경로, 다른 Workspace 파일 ID, 빈 참조, 삭제된 파일 ID, 역슬래시 경로.
    역슬래시는 제품 전체 경로 계약(`validate_relative_path`)이 거부하므로 일관(NOT A DEFECT). 실제 Windows GUI는 NOT RUN.
  - `.csv`를 xlsx 도구로 호출 → AGTools 422(`tool_execution_failed`). XLSX 전용 도구를 CSV에 강제하지 않는 것이 계약이므로 PASS로 세지 않음(해당 없음).
  - NOT RUN: 세션 첨부 ID 참조, AGTools 문서 ID 참조(단위 테스트로만 확인).
- Live 모델 tool-use(c02fb3c, 6회): `office.xlsx.analyze` 6/6 실행·성공, 참조는 `wf_` 파일 ID로 해석, tool_call_id 기록.
  "도구명 지정" 3/3 합계 725 정답, "자연어" 3/3은 지역별 합계를 위해 `read_file`을 추가 호출해 440/285 정답.
- 증적: `CLOSE03_ADD01_F02/direct_e2e/`(f02_result.json, agtools_calls.jsonl), `CLOSE03_ADD01_F02/live/`.

## 4. F03 — BLOCKED
- AGCore에서 사람 주체는 (a) 프록시 비밀을 가진 trusted proxy가 실제 로그인 사용자 헤더를 넣는 경로, (b) 운영자가 `principal_kind: "user"`로
  선언한 credential scope 둘뿐이다(`app/core/auth.py`). pi 테스트벤치의 AGCore 자격은 서비스(machine) credential이라 활성화는 403
  `human_author_required`(의도된 정책, 부작용 0: 활성화 안 됨, 초안만 저장).
- 위조 금지 지시에 따라 서비스 토큰에 사용자 헤더를 덧붙이거나 credential을 user로 바꾸지 않았다.
- 대체 증거(Live 아님, Mock/스텁 기준): 로컬 결정적 스택(dev trusted-proxy 사용자)에서 Workspace 스킬 6개·워크플로 3개 생성·활성화 후
  카탈로그에 Global/Workspace 구분으로 노출(U02), 서비스 주체의 활성화 거부 단위 테스트(`test_fix10_*`) 유지.
- PO 선행조건: 아래 §8.

## 5. F04
- 측정(Mock/스텁 기준, 3,038파일 Workspace, 유효 admission 런, 조건별 20회, monotonic):
  | 후보 | 조건 | 첫 SSE p50 / p95 / max |
  |---|---|---|
  | QA3 2aa8f5f | idle 5 + reindex 5 | 56.8 / 70.4 / 70.4 s (런마다 재귀 열거 29–34회, 루프 정지 53–68 s) |
  | c02fb3c(WP-A) | idle 20 | 0.409 / 0.445 / 0.454 s |
  | c02fb3c(WP-A) | reindex 20 | 0.621 / **0.735** / 0.988 s → 게이트 미달 |
  | 8fa8e8a(F04) | idle 20 | 0.093 / 0.148 / 0.158 s |
  | 8fa8e8a(F04) | reindex 20 | 0.094 / **0.190** / 0.206 s |
- 병목 특정: 단계 계측에서 `shared_services` p50 0.374 s(초기화 1회에 .agcore 목록 ~28회, 동일 파일 ~25회 읽기). 교정은 한 패스당 목록 1회 +
  (file_id, revision, content_hash) 키 내용 캐시. SSE/event-bus 구조 변경 없음, admission/auth/429 등 사전 HTTP 상태 그대로.
- Live(8fa8e8a, 스트림 3회): 헤더 0.072–0.079 s, 첫 SSE 0.072–0.080 s, provider 요청 0.103–0.116 s, 첫 answer.delta(TTFT) 0.79–1.31 s,
  terminal `run.completed` 1.0–2.3 s. 지연 대부분은 provider/network. 짧은 런이라 heartbeat(2 s 주기) 미발생 → heartbeat는 기존 계약 테스트 근거.

## 6. F05 — QA3 vs 후보 동일 조건 (Mock/스텁 기준, 서버 측 계측)
조건 동일: 같은 드라이버(`phase0.py`, switch 구간만), 같은 코퍼스 생성기(WS-L 3,038파일·WS-S 62·스킬 6/워크플로 3 작성 후 2,980파일 추가·동기화),
같은 Mac·로컬 디스크·stub DTA·실제 AGTools 50a0225, 클라이언트 timeout 60 s, 전환마다 context/files/commands 3요청 병렬, 캐시 없음(서버).
AGCore RSS/CPU는 1초 간격 `ps` 표본. 이 코퍼스는 pi 25파일 quota fixture와 섞지 않았다. FE 캐시 warm 화면 시간은 앱에서 측정하지 않음(아래).

### 6.1 QA3 3회 vs 후보 3회 (A→B→A, WS-L 3,038파일)
| 요청 | QA3 2aa8f5f p50 / max (n=3) | 후보 a6ded5e p50 / max (n=3) | 재귀 열거/요청 QA3 → 후보 |
|---|---|---|---|
| commands@WS-L | 115,356 / 117,561 ms **(검열: 클라이언트 60 s 초과)** | 16.6 / 17.4 ms | 59 → 0 |
| context@WS-L | 235,355 / 239,285 ms (검열) | 67.4 / 88.6 ms | 1 → 1 (사용자 탐색용) |
| files@WS-L | 118,542 / 236,098 ms (검열) | 67.2 / 86.5 ms | 1 → 1 |
| commands@WS-S | 3,193 / 5,799 ms | 9.0 / 9.5 ms | 27 → 0 |
| 이벤트 루프 최대 지연 | 117,548 ms | 24.4 ms | |
| 클라이언트 timeout | 15건 | 0건 | |
| AGCore RSS peak (switch 구간) | 187.3 MiB | 180.0 MiB | |
| AGCore CPU (switch 구간) | 423.9 s | ≈0 s (표본 1개, 구간 < 2 s) | |
QA3 값은 서버가 끝까지 처리한 시간이며 클라이언트는 60 s에서 끊었다(검열). n=3이므로 p95를 주장하지 않는다. 속도 배수는 산출하지 않는다(검열 값).

### 6.2 후보 a6ded5e 20회 반복 (A→B→A 20회 + cold 1회)
| 요청 | p50 | p95 | max | n | 재귀/요청 | 루프 지연 max |
|---|---|---|---|---|---|---|
| commands@WS-L | 16.8 ms | 19.1 ms | 19.1 ms | 20 | 0 | 1.2 ms |
| commands@WS-S | 8.6 | 10.3 | 10.3 | 20 | 0 | 1.2 |
| context@WS-L | 70.9 | 89.8 | 90.3 | 21 | 1 | 32.6 |
| context@WS-S | 9.0 | 11.2 | 11.2 | 20 | 1 | 1.2 |
| files@WS-L | 52.9 | 88.6 | 88.6 | 20 | 1 | 25.5 |
| files@WS-S | 5.1 | 8.1 | 8.1 | 20 | 1 | 1.2 |
- 성공 120/120, 오류 0, timeout 0(유일한 422는 드라이버가 의도적으로 쓰는 잘못된 스킬 파일 — 전환 경로 아님). cold 첫 전환: commands 21.8 / files 61.2 / context 76.0 ms.
- RSS: setup peak 179.5 MiB, switch peak 199.6 MiB(8fa8e8a 20회 202.5 MiB와 같은 수준). QA3 187.3 MiB 대비 +12 MiB, 20회 동안 단조 증가 없음 → 누수 징후 없음.
  내용 캐시 상한 512항목 × 256 KiB 텍스트.
- 남는 1회 재귀 호출은 사용자의 명시적 파일 탐색(`files?recursive=true`)과 채팅 컨텍스트이며 hot-path 중복이 아니다.
- 교차 scope 오염: 서버 측 카탈로그는 workspace별(U02 WS-L만 ws-skill-*), FE 캐시는 identity+workspace 키·generation 가드 결정적 테스트 6건. 앱 GUI에서의 오염 관찰은 NOT RUN.
- stale revision 실행 0: F02 changed_revision 케이스(파일 ID로 새 revision 바이트 전달, SHA-256 일치), 내용 캐시는 revision+hash 키.

### 6.3 측정하지 못한 것
- A-02 "캐시 기반 warm 화면 p95 < 100 ms": FE 앱(브라우저/Desktop) 내 렌더 시간 **NOT MEASURED**. 서버 재검증 시간만 위 표. → 성능 PASS 선언 불가.
- QA3 20회 반복: 지시대로 실행하지 않음(3회 실측 사용).
- 실제 Windows 네이티브: NOT RUN.

## 7. 회귀
- AGCore 전체: 76 failed / 1204 passed / 63 errors — close01 기준 지문과 동일, 신규 실패 0. CLOSE-03 신규 테스트 24건.
- FE: 실패 55 = 기준선 동일, 신규 0. close03-scope-cache 6건. F06 단언은 같은 격리 불변식을 A3 구현에 대해 검사(약화 아님).

## 8. PO 다음 조치 (1개)
pi QA 테스트벤치에서 사용할 **QA Human Author 인증 경로 1개를 지정**해 주십시오 — 예: QA 라우트 앞단의 실제 로그인 trusted-proxy(프록시 비밀 포함)
또는 `principal_kind: "user"`로 선언된 QA 전용 credential scope. 지정 전에는 F03을 BLOCKED로 유지하고 Gate A·QA4 발행을 보류합니다.
