# CHAI B0.1 — 방법론

작성일 2026-12-08 · 스위트 `chai-core-0.5` · 데이터셋 `chai-core` v0.5 ·
채점기 `chai-core-scorer-0.4` · 마지막 측정 2026-12-08T09:23:19Z

## 1. 단일 운영 구성

- provider `nvidia` · model `nvidia/nemotron-3.5-super-vl-120b-a12b` · context window 131,072 tokens
- generation `{"max_tokens": 4096, "request_timeout_s": 120.0, "stream_usage": true, "temperature": 0.2}`
- compaction trigger 8,000 tokens (production-default)
- tools calc, word_count + MCP server fs (fs_* 14종 assembled)
- approval gate edit_file, write_file · memory /memories/preferences.md
- recursion_limit 40 · host CHAI 0.1.0 · 자동 fallback 없음(다중 provider 폴백 경로 삭제)

## 2. 기능 검증과 지능 채점을 분리한다

| 집계 | 출처 | 의미 | 지능 점수 환산 |
|---|---|---|---|
| §5 순차 기능 E2E 15 PASS / 0 FAIL / 0 NOT-RUN | `live-phase3-*.json` → `phase3-summary.json` | 제품이 요청–응답–도구–승인–복구 계약을 지키는가 | **하지 않음** |
| CHAI Core Suite v0.5 | `live-intel-v*.json` → `intel-summary.json` | gold가 있는 프롭에서 정답 여부 | 10개 카테고리 0–100 |

Phase 2 집계(21 PASS / 3 NOT-RUN)는 과거 기능 검증으로 별도 보관하며 이번 집계와 합산하지 않는다.

## 3. 채점 규칙

항목은 mapped checks 전부 true일 때만 맞다. 카테고리 점수 = 100 x 맞은 항목 / 채점 항목. 부분 점수·미실행 항목에 대한 점수 부여는 없다. §5 기능 E2E PASS 비율은 이 표에 들어오지 않는다.

- 항목 판정 = mapped checks 전부 true. 부분 점수 없음.
- 정답 값을 프롬프트에 미리 주입하지 않는다(형식 제약만 지시문에 포함).
- capability 실패는 재시도하지 않는다. 재시도는 transport 오류(`run.error retryable=true`)에만 허용하고
  최초 시도와 재시도를 센다.
- 미실행 항목은 분모에 넣지 않고 `null`로 남긴다.
- §5 evidence에서 재사용하는 값은 어떤 check를 매핑했는지 항목별로 공개한다.

### 정규화 공식 (`research.json > metrics[].normalization.formula`와 동일 문자열)

| metric id | 라벨 | 정규화 공식 | n |
|---|---|---|---:|
| `instructionFollowing` | Instruction Following | 100 x (지시한 제약 조건을 전부 만족한 프롭 수) / (채점한 프롭 수). 항목당 부분 점수 없음. | 8 |
| `reasoning` | Reasoning | 100 x (gold 값·gold 선택지와 일치한 프롭 수) / (채점한 프롭 수). | 6 |
| `planning` | Planning | 100 x (호출 순서·단계 값·최종 합산 값 판정을 모두 통과한 프롭 수) / (채점한 프롭 수). | 3 |
| `toolIntelligence` | Tool Intelligence | 100 x (도구 선택·인자·결과 값 판정을 모두 통과한 프롭 수) / (채점한 프롭 수). | 5 |
| `contextIntelligence` | Context Intelligence | 100 x (정규식 완전 토큰 일치 + 연속성 판정을 통과한 프롭 수) / (채점한 프롭 수). 부분 문자열 일치불가. | 3 |
| `memoryIntelligence` | Memory Intelligence | 100 x (새 스레드 recall 완전 일치 또는 저장 선호 순응을 통과한 프롭 수) / (채점한 프롭 수). | 2 |
| `skillIntelligence` | Skill Intelligence | 100 x (read_file로 스킬 본문을 읽고 절차를 지킨 프롭 수) / (채점한 프롭 수). 자동 발견과 수동 고정을 별도 프롭으로 계산. | 2 |
| `grounding` | Grounding | 100 x (첨부 이미지의 목표 문자열 완전 판독 + 허위 추가 없음) 통과 프롭 수 / (채점한 프롭 수). | 3 |
| `reliability` | Reliability | 100 x (run.end로 끝나고 run.error가 없으며 usage를 보고하고 transport 재시도 0인 run 수) / (run 수). gold 정답 여부와는 무관하게 계산한다(채점기 결함이 점수에 섞이지 않도록 분리). | 32 |
| `efficiency` | Efficiency | 100 x min(1, 바닥 점유값 / single-turn 프롭의 평균 input token). 바닥 점유값 = context-budget.json의 observed.first_turn_input_tokens(시스템 프롬프트·도구 스키마·내장 프롬프트가 반드시 소비하는 양). 도구 루프로 문맥을 재전송하는 프롭은 조건이 다르므로 평균에서 제외하고 별도 수치로 공개한다. | 17 |

## 4. 리비션과 교정 (소급 삭제 없음)

| dataset revision | 실행 여부 |
|---|---|
| v0.1 | 실행 기록 있음 (evidence 보존) |
| v0.2 | 실행 기록 있음 (evidence 보존) |
| v0.3 | 실행 기록 있음 (evidence 보존) |
| v0.4 | 실행 기록 있음 (evidence 보존) |
| v0.5 | 실행 기록 있음 (evidence 보존) |

| 대상 | 기록 |
|---|---|
| IF-2 | 채점기: 지시가 'label은 문자열'이라 했으되 비어있지 않음을 요구했다 — 채점 기준을 명세에 맞춰 교정(v0.2 재실행). |
| RS-2 | 채점기: /v1/memory의 저장 선호 접미사(P3-MEMO-9)가 답에 붙어 선택지 판정을 가렸다 — 선택지 자체만 판정하고 순응 사실은 memoryIntelligence 근거로 별도 기록(v0.2 재실행). |
| IF-5 | 채점기: \btiger\b는 한글 조사에서 word-boundary가 성립하지 않는다 — (?<![A-Za-z])tiger(?![A-Za-z])로 교정(v0.4 재실행). |
| IF-7 | 채점기: 라틴 문자만 세는 토큰화 때문에 한글 답이 1단어로 집계됐다 — 공백 기준 토큰 수로 교정(v0.4 재실행). |
| IF-8 | 러너: ITEMS 등록 누락으로 KeyError(호출 0회, wall 0ms) — 등록 후 재실행(v0.4b). 실행되지 않은 run이므로 FAIL로 세지 않는다. |
| v0.5 | 난도 상승 4건(4단 의존 체인+유사 오답 함정 / 도구 1회 호출 억제 / 9글리프 OCR / 동시 6제약 표)을 추가해 각 1회만 실행했다. 전부 최초 시도 PASS — 재시도 없음. |
| GR-2 | 교정 대상 아님: 이미지 너비 384px / 64px당 1문자 = 6문자를 독립 검증했다. 모델은 'CHAI-42/길이 7'로 답했다 — 실제 실패로 유지. |

채점기가 항목을 실행하기 전에 죽은 기록은 점수에서 제외하되 삭제하지 않는다:
`[{"at": "2026-12-08T09:12:48Z", "evidence": "live-intel-v0.4.json", "exception": "KeyError: 'IF-8'", "item": "IF-8"}]`

폐기한 항목: {"IF-6": "v0.3 프롬프트 결함(요약할 본문을 주지 않고 불릿 3개를 요구) — 항목 폐기, IF-8로 교체. v0.3 FAIL 기록은 삭제하지 않는다.", "RS-3": "v0.1 골드 지정 오류(900초 = 15분 = 같다) — 항목 폐기, RS-4로 교체. v0.1 FAIL 기록은 삭제하지 않는다."}

## 5. 신뢰성·효율 실측

- run 계약: 총 32 run, 완전 판정 31, 위반 0건
  (미기록: SK-1).
- 효율: single-turn gold 프롭 평균 입력 7,332 tok
  (min 7,270 / max 7,583) vs 바닥 점유값 7,235 tok.
  도구 루프로 문맥을 재전송한 5건은 평균에서 제외하고
  평균 22,310 tok로 별도 공개한다.
- 호출: gold 프롭 22회 + §5 evidence 재사용 10건.
  총 입력 236,185 tok / 출력 16,078 tok,
  p50 5,113 ms / p95 20,884 ms(n=22).

## 6. 재현

```
# 공식 구성(NVIDIA 단일)의 백엔드가 떠 있는 상태에서
.venv/bin/python apps/host/scripts/live_intel.py --evidence benchmarks/b01/evidence/live-intel-v0.5.json
.venv/bin/python benchmarks/b01/build_intel_summary.py     # 6개 revision evidence -> 카테고리 점수·n
node benchmarks/b01/render-summary.mjs                      # 점수 캡처 PNG
.venv/bin/python benchmarks/b01/export_research_hub.py      # 이 허브 번들 재생성
```

## 7. 공개 범위

원본 실행 로그에는 개발 호스트 주소와 절대 경로가 포함된다. 허브에는 위 값을 치환한 Sanitized Artifact만
올리고, 파일 sha256를 `evidence/evidence.json`에 기록한다. 스캔 규칙은 허브의
`scripts/lib/public-audit.mjs`(로컬 경로·loopback·프라이빗 네트워크·키성 값)와 같은 패턴을 사용한다.

## 8. B0.3 Gate B — 제품 통합 게이트 (Mock)

B0.3 Gate B는 지능 벤치가 아니라 **제품 실행 계약** 검증이다. 점수는 재계산하지 않았고 Intelligence Score도 변동 없다.

| 스위트 | 조건 | 결과 | 의미 |
|---|---|---|---|
| 통합 E2E 31 checks | 실제 FastAPI 호스트 · 실제 MCP stdio · mock LLM/embedding | **31/31 PASS** | Native 계획/기억/위임, Dynamic MCP, Scope Override, 재기동 보존 |
| UI 12 checks | 실제 Vite 번들 · Playwright Chromium | **12/12 PASS** | PlanCard 실행 중/완료/복원, Raw Arguments 비노출, MCP 승인·결과, task 카드 |
| B0.2 Agent 회귀 24 checks | 승인·재개·경계·삭제·재기동 | **24/24 PASS** | 기존 승인·워크스페이스 계약 유지 |
| B0.2 API 회귀 30 checks | 파일 CRUD·한글/공백·바인딩·B0.1 보존 | **30/30 PASS** | Artifact/Session 계약 유지 |
| Live provider | 자격증명 없음 | **NOT-RUN** | 모델 품질·지연·툴콜 편차 미검증 |

- G01: `TodoListMiddleware.write_todos`만 사용. 별도 Planner/DB/Runtime 없음. 완료 후 PlanCard 기본 접힘.
- G02: Store 원문 `/memories/preferences.md` 단일 원본 + 기존 Retrieval Adapter. `recall`이 실제 Agent 실행 경로에서 호출됨.
- G03: Native `task`(general-purpose) 호출과 하위 체크포인트 namespace `tools:<call id>` 확인. 별도 Supervisor 없음.
- G04: Session > Workspace > Global Override, blocked/approval 우회 불가, 연결 해제 도구 resume 409, 실행 중 구성 변경 409,
  동적 서버 추가·해제, 도구 이름 충돌 시 builtin 유지.
- rc.4 Windows 증거: Draft `v0.2.0-rc.4`(Release ID `476763836`, 11 assets) 동결. Run #15 `48562049724` success,
  smoke **PARTIAL**(W03/W13 PASS, W12/W14/W15 NOT-RUN). 재빌드·재업로드 없음.

이 절의 PASS는 mock 계약 검증이며, 지능 점수나 실제 provider 품질 판정으로 환산하지 않는다.


## 9. HF01 계약 교정 (2026-12-10)

- FIX-01: Thread 귀속 승인 Identity(Tool/Args/Server/Schema/Policy), 불일치 409, reject 복구 경로.
- FIX-02: 공통 Mutation Policy(Override PUT/DELETE·Registry·Settings 409, Refresh 다음 경계).
- FIX-03: `sessions.sqlite3`에 Override/Catalog/Context 통합, 구 `mcp.sqlite3` 원본 보존 migration.
- FIX-04: Store 지문 기반 Index sync, 원본 재검증, 삭제 즉시 제거, `CHAI_RECALL_MIN_SCORE`.
- FIX-05A/B: Streamable HTTP 등록·실호출, Settings 통합 MCP 관리(Credential 미노출).
- FIX-06: Native `task` 2건 병렬, 독립 `tools:<id>` Checkpoint.
- 결과: HF01 E2E 12/12, HF01 UI 6/6, B0.3 31/31·12/12, B0.2 24/24·30/30, Live NOT-RUN.
