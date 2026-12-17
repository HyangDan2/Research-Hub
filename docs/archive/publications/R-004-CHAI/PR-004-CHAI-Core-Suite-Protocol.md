# CHAI Core Suite v0.5 — Evaluation Contract

R-004 프로토콜 · revision 0.5 · 2026-12-08 · 채점기 `chai-core-scorer-0.4`

이 문서는 CHAI B0.1 지능 벤치가 **어떤 항목을 어떻게 채점하는지**를 고정한다. 같은 문자열이
`research.json > metrics[].normalization.formula`에도 들어가고, 대시보드 값은
`build_intel_summary.py`가 evidence JSON에서만 계산해 옮긴다.

## 1. 실행 조건

- provider `nvidia` · model `nvidia/nemotron-3.5-super-vl-120b-a12b` · context window 131,072 tokens
- generation `{"max_tokens": 4096, "request_timeout_s": 120.0, "stream_usage": true, "temperature": 0.2}`
- compaction trigger 8,000 tokens (production-default)
- tools calc, word_count + MCP server fs (fs_* 14종 assembled)
- approval gate edit_file, write_file · memory /memories/preferences.md
- recursion_limit 40 · host CHAI 0.1.0 · 자동 fallback 없음(다중 provider 폴백 경로 삭제)

허용하지 않는 것: 자동 provider fallback, 평가 목적의 반복 connectivity test, 기능 검증에 필요하지 않은
LLM 호출, 다른 설정으로 실행한 결과를 단일 "전체 PASS"로 합산.

## 2. 항목 규칙

항목은 mapped checks 전부 true일 때만 맞다. 카테고리 점수 = 100 x 맞은 항목 / 채점 항목. 부분 점수·미실행 항목에 대한 점수 부여는 없다. §5 기능 E2E PASS 비율은 이 표에 들어오지 않는다.

- gold가 있는 프롭만 채점한다. 정답 값을 프롬프트에 미리 주입하지 않는다.
- capability 실패는 재시도하지 않는다. transport 재시도만 예외로 두고 그 횟수를 공개한다.
- 미실행 항목은 분모에 넣지 않는다. `[NOT-RUN]`은 점수가 아니라 기록이다.
- §5 기능 evidence를 재사용하는 항목은 매핑한 check 이름을 항목별로 밝힌다.

## 3. 카테고리 정규화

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

## 4. 채점기 qualification

허브에 데이터를 올리기 전, gold를 아는 프롭으로 채점기 자체를 검증했다. 그 결과 채점기 결함 4건
(정규식 word-boundary 경계, 라틴 전용 토큰화, 명세에 없는 조건 추가, 골드 값 오류)을 교정했고
교정 전후 판정을 모두 남긴다. 항목 폐기 2건: {"IF-6": "v0.3 프롬프트 결함(요약할 본문을 주지 않고 불릿 3개를 요구) — 항목 폐기, IF-8로 교체. v0.3 FAIL 기록은 삭제하지 않는다.", "RS-3": "v0.1 골드 지정 오류(900초 = 15분 = 같다) — 항목 폐기, RS-4로 교체. v0.1 FAIL 기록은 삭제하지 않는다."}.

## 5. 공개하지 않는 값

- 복합 Intelligence Score — 정의가 없어 미평가.
- costUsd — 단가 근거가 없어 null. 토큰·지연 실측만 공개한다.
- 비교군·ablation 점수 — 실행하지 않았으므로 null.
