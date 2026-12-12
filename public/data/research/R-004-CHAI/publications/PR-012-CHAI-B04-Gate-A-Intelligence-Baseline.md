# PR-012 — CHAI B0.4 Gate A: Intelligence Baseline & Algorithm Candidates

- 연구: R-004 CHAI (Phase 4 — Productization)
- 브랜치: `wo-chai-b04` · Baseline `67c18fa` · B0.4 산출물 `672c872`
- 범위: S00 Intelligence Baseline, S01 OSS Algorithm Audit, S02 Candidate Selection
- 판정 등급: 데이터셋 계약 **PASS** · 채점기 자체검증 **PASS(fixture 40)** · Live Intelligence **NOT-RUN** · 제품 코드 변경 **0**

## 요약

B0.4 Gate A는 CHAI B0.3 Frozen Candidate(`67c18fa`)를 기준으로 지능 측정 계약과 OSS 알고리즘 후보를 고정했다.
NVIDIA 자격증명이 없어 Live 측정은 수행하지 않았고, 어떤 점수도 새로 만들지 않았다.
B0.1 역사 기준선(PR-003)은 참조로만 보존하며 B0.4 결과와 합산하지 않는다.

## 1. S00 — 평가 계약

- 평가군: A Pure LLM, B Basic Agent, C Native Deep Agents 0.7.46, D CHAI B0.3 Frozen.
- 12차원 × 2과업(공개 1 + holdout 1) = 24과업, holdout 0.5.
- 통제: `nvidia/nemotron-3.5-super-vl-120b-a12b`, temp 0.2, max 4096, context 131072, summary 8000/4, 반복 cold 1 + warm 2, 예산 LLM 24/도구 24/300초.
- 지표 10개: 성공률, 결과·근거 정확도, input/output token, LLM/도구 호출, 벽시계 p50/p95, 실패 복구율, 불필요 재시도.
- 하네스: `benchmarks/b04/{suite,scoring,run_b04}.py`. 계약 PASS, 채점기 fixture 40케이스 PASS, Live NOT-RUN.

## 2. S01 — OSS 알고리즘 감사

| 후보 | Commit | License | 핵심 |
|---|---|---|---|
| Deep Agents 0.7.46 | `1d7190f` | MIT | 요약 기본값, tool-result evict 20k/50k, skills progressive disclosure, task subagent, tool disclosure/exclusion |
| Hermes 0.19.0 | `dfd4cd3` | MIT | head/tail 보호 궤적 압축, memory prefetch gate, subagent 상태기계·재개 원장·복구 힌트, skill index delta |
| Pi 1.8.0 | `867444a` | MIT | `reserveTokens=16384`/`keepRecentTokens=20000`, 구조화 체크포인트 요약, 증분 갱신 |
| Mem0 2.2.1 | `94c3fe9` | Apache-2.0 | ADD/UPDATE/DELETE 추출, hash 중복 제거, BM25+vector |

Letta(전체 Runtime)와 LlamaIndex(검색 프레임워크)는 전체 이전 금지·역할 중복으로 제외했다.
CHAI는 이미 Deep Agents의 요약·`write_todos`·`task`·skills를 사용하므로 이는 KEEP이다.

## 3. S02 — 후보 매트릭스

| 분류 | 건수 | 항목 |
|---|---|---|
| KEEP | 7 | 요약 8000/4, Store memory, skills, write_todos, task, SubagentFailureMiddleware, workflow reuse |
| ADOPT | 1 | CM-02 Pi식 구조화 체크포인트 요약 |
| ADAPT | 4 | CM-03 증분 요약, MR-02 prefetch gate, SD-02 수명주기 상태, FR-02 오류 분류·재시도 |
| EXPERIMENT | 7 | CM-04 offload, MR-03 사실 메모리, MR-04 hybrid, SK-02 index delta, PL-02 tool disclosure, SD-03 재개 원장, SD-04 복구 힌트 |
| REJECT | 7 | Hermes compressor 전체, Mem0 통합, skill bundle, 별도 planner, workflow engine, Letta, LlamaIndex |

예상 비용: Phase 0 5–8 pd, Phase 1 2–3 pd, Phase 2 7–9 pd, Phase 3 전체 19–26 pd. 신규 Dependency 0.

## 4. 무결성과 한계

- B0.3 Candidate `67c18fa`, tag `v0.3.0-rc.1`(`4636a9d`), Draft `479257201`, rc.4 자산: 변경 없음.
- B0.4 변경 경로: `docs/B04_*`, `benchmarks/b04/*`만. 제품 엔진·UI 무변경.
- Live LLM·유료 Runner·대체 Provider 미사용. Mock을 점수로 승격하지 않음.
- Live 측정과 알고리즘 적용은 S03 PO 승인 후에만 진행한다.
