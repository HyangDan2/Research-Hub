# CHAI B0.1 Phase 3 — Stabilization & Intelligence Qualification

Technical Report · revision 0.1 · 2026-12-08 · R-004

- 측정 커밋 `0259af2` (브랜치 `beta`, 기준 `8368e2f`)
- 구성: - provider `nvidia` · model `nvidia/nemotron-3.5-super-vl-120b-a12b` · context window 131,072 tokens / - generation `{"max_tokens": 4096, "request_timeout_s": 120.0, "stream_usage": true, "temperature": 0.2}` / - compaction trigger 8,000 tokens (production-default) / - tools calc, word_count + MCP server fs (fs_* 14종 assembled) / - approval gate edit_file, write_file · memory /memories/preferences.md / - recursion_limit 40 · host CHAI 0.1.0 · 자동 fallback 없음(다중 provider 폴백 경로 삭제)
- 기능 검증(§5 단일 운영 구성 순차 E2E): 15 PASS / 0 FAIL /
  0 NOT-RUN — 최초 시도와 교정 후 재검증을 분리 기록
- 지능 벤치: CHAI Core Suite v0.5 (chai-core-scorer-0.4), 아래 10개 카테고리 실측

## 1. 카테고리 결과

| 카테고리 | 점수(0–100) | n | 최초 시도 점수 | 근거 | 판정 대상 |
|---|---:|---:|---:|---|---|
| Instruction Following | 100.0 | 8 | 62.5 | gold-probe (chai-core) | Constraint Adherence, Format Accuracy |
| Reasoning | 100.0 | 6 | 83.3 | gold-probe (chai-core) | Multi-step Arithmetic Accuracy, Deductive Validity |
| Planning | 100.0 | 3 | 100.0 | gold-probe (chai-core) | Dependency Order, Step Value Carry-over, Final Aggregation |
| Tool Intelligence | 100.0 | 5 | 100.0 | gold-probe + §5 기능 검증 evidence 재사용 | Selection Accuracy, Argument Correctness, Execution Success |
| Context Intelligence | 100.0 | 3 | 100.0 | gold-probe + §5 기능 검증 evidence 재사용 | Exact Identifier Retention, Post-compaction Continuity |
| Memory Intelligence | 100.0 | 2 | 100.0 | §5 기능 검증 evidence 재사용 — 독립 gold probe 아님 | Cross-session Recall, Preference Compliance |
| Skill Intelligence | 100.0 | 2 | 100.0 | §5 기능 검증 evidence 재사용 — 독립 gold probe 아님 | Auto Discovery, Pinned Reuse |
| Grounding | 66.7 | 3 | 66.7 | gold-probe + §5 기능 검증 evidence 재사용 | OCR Exact Read, No Hallucinated Extra |
| Reliability | 100.0 | 32 | 100.0 | run 계약 온전성 — gold 정답과 무관하게 SSE 이벤트·usage만 판정 | Run Contract Integrity, No Transport Retry |
| Efficiency | 98.7 | 17 | 98.7 | 실측 usage — single-turn gold probe만 정규화(도구 루프는 별도 공개) | Input Tokens per Item, Wall Latency |

"최초 시도 점수"는 항목·채점기 교정 이전 판정으로 계산했다(Instruction Following 62.5, Reasoning 83.3).
폐기한 항목과 사유는 삭제하지 않고 남긴다: {"IF-6": "v0.3 프롬프트 결함(요약할 본문을 주지 않고 불릿 3개를 요구) — 항목 폐기, IF-8로 교체. v0.3 FAIL 기록은 삭제하지 않는다.", "RS-3": "v0.1 골드 지정 오류(900초 = 15분 = 같다) — 항목 폐기, RS-4로 교체. v0.1 FAIL 기록은 삭제하지 않는다."}

## 2. 지능 점수에서 제외한 것

- pure-llm / basic-agent 비교군: 이번 work order에서 실행하지 않았다 — 미측정 카테고리는 null로 두고 같은 표에 나란히 놓지 않는다(WO §6 '동일 조건 비교만 허용').
- ablation 기여도: 제거 실험을 아직 돌리지 않아 전부 null.
- costUsd: 단가 근거가 없어 null. 토큰·지연 실측만 공개한다.
- desktop packaging·MCP 8K 임계 초과: §5에서 [NOT-RUN]으로 남긴 항목과 같은 근거.
- §5 기능 E2E 14항목 PASS 비율: 지능 점수로 환산하지 않는다 — 기능 검증 집계로만 별도 표시.

- 복합 Intelligence Score — 10개 카테고리를 하나로 묶는 정의가 승인된 채점 기준에 없다.
  대시보드는 이 값을 **미평가**로 표시한다.

## 3. 결함 교정 이력

| 대상 | 기록 |
|---|---|
| IF-2 | 채점기: 지시가 'label은 문자열'이라 했으되 비어있지 않음을 요구했다 — 채점 기준을 명세에 맞춰 교정(v0.2 재실행). |
| RS-2 | 채점기: /v1/memory의 저장 선호 접미사(P3-MEMO-9)가 답에 붙어 선택지 판정을 가렸다 — 선택지 자체만 판정하고 순응 사실은 memoryIntelligence 근거로 별도 기록(v0.2 재실행). |
| IF-5 | 채점기: \btiger\b는 한글 조사에서 word-boundary가 성립하지 않는다 — (?<![A-Za-z])tiger(?![A-Za-z])로 교정(v0.4 재실행). |
| IF-7 | 채점기: 라틴 문자만 세는 토큰화 때문에 한글 답이 1단어로 집계됐다 — 공백 기준 토큰 수로 교정(v0.4 재실행). |
| IF-8 | 러너: ITEMS 등록 누락으로 KeyError(호출 0회, wall 0ms) — 등록 후 재실행(v0.4b). 실행되지 않은 run이므로 FAIL로 세지 않는다. |
| v0.5 | 난도 상승 4건(4단 의존 체인+유사 오답 함정 / 도구 1회 호출 억제 / 9글리프 OCR / 동시 6제약 표)을 추가해 각 1회만 실행했다. 전부 최초 시도 PASS — 재시도 없음. |
| GR-2 | 교정 대상 아님: 이미지 너비 384px / 64px당 1문자 = 6문자를 독립 검증했다. 모델은 'CHAI-42/길이 7'로 답했다 — 실제 실패로 유지. |

## 4. 한계

1. 비교군 미실행 — pure-llm·basic-agent를 이번 work order에서 실행하지 않아, 위 점수를 '에이전트 구조의 기여분'으로 해석할 수 없다. 동일 조건 비교만 허용되므로 다른 조건의 결과와 나란히 놓지 않는다.
2. 채점 n이 작다 — 카테고리당 n=2~32. n=2이면 0·50·100만 나오며 신뢰구간을 보고하지 않는다.
3. 복합 Intelligence Score 미공개 — 카테고리 값을 하나로 묶는 정의가 승인된 채점 기준에 없다. 대시보드의 Intelligence Score 칸은 이 정의가 승인되기 전까지 미평가로 표시한다.
4. 기능 E2E와 지능 점수는 별개 집계 — §5 14항목의 PASS 비율은 지능 점수가 아니다. Phase 2의 21 PASS / 3 NOT-RUN도 과거 기능 검증으로만 표시한다.
5. 첫 스위트 5/10 → 교정 후 재검증 — 최초 실패(압축 판정·승인 게이트 오판·healthz 오진)는 채점기·제품 결함 교정 후 개별 재검증한 것이며 최초 기록을 삭제하지 않는다.
6. 스킬 자동 발견은 네이티브 목록화(DISCOVERY_OK)로 확인됐으나, 모델이 read_file로 본문을 읽지 않은 시점이 있어 자동 발견과 수동 고정(pinned)을 별도 프롭으로 계산한다.
7. MCP 도구 스키마가 압축 임계를 초과할 수 있다 — 14종 스키마가 첫 턴 점유 토큰의 상당 부분을 차지해 8192 창 구성에서는 압축 임계 동작이 달라진다. 해당 구성은 [NOT-RUN]으로 남긴다.
8. desktop(Tauri) 네이티브 패키징 미검증 — 브라우저 프런트만 검증했고 데스크톱 빌드는 실행하지 않았다.
9. 로컬 ollama chat는 공식 평가·실행 경로에서 정책상 제외했다(PO 결정 2026-12-08). 연결 코드는 남았지만 가용성으로 release를 막지 않는다.
10. provider 리비전·시드 미보고 — model revision과 seed를 provider가 반환하지 않아 비교군 간 동등성 검증이 부분적이다.

## 5. 증거

| id | 라벨 | 파일 | sha256 | 검증 |
|---|---|---|---|---|
| EV-001 | CHAI Core Suite 점수 집계 (카테고리·n·정규화·raw) | `chai-core-scorecard-sanitized.json` | `628fe97ba31f5bb5…` | verified |
| EV-002 | CHAI Core Suite v0.5 gold 프롭 원 판정 (항목별 checks·usage) | `chai-core-v0.5-probes-sanitized.json` | `1f41032b2e0ac28f…` | verified |
| EV-003 | Phase 3 §5 순차 기능 E2E 14항목 집계 (기능 검증) | `phase3-functional-e2e-sanitized.json` | `b8046bc2cfe1cedf…` | verified |
| EV-004 | CHAI Core Suite 카테고리 점수 캡처 (증거 이미지) | `chai-core-scorecard.png` | `2d74d3ae61ec8c10…` | pending |

추가 산출물은 측정 저장소에 있다(`benchmarks/b01/evidence/` 하): `live-intel-v*.json`, `intel-summary.json`,
`live-phase3-*.json`, `phase3-summary.json`, `phase3-report.html`(모바일 자체완결형),
`phase3-report-mobile.png`, `intel-results-summary.png`.

## 6. 다음 게이트

1. PO 실사용 검수 — 대시보드 수치와 실제 동작을 대조한다. 통과 전에는 release로 표시하지 않는다.
2. 비교군(pure-llm, basic-agent)·ablation 실행 → 구조 기여분을 보고할 수 있는 유일한 경로.
3. desktop(Tauri) 패키징과 접근성(axe) 검증 — 현재 `[NOT-RUN]`.
4. Grounding 66.7의 재현 조건 확정 — 글리프 수 대비 판독 실패율.
