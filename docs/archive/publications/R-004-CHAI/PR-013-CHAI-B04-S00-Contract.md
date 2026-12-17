# PR-013 — CHAI B0.4 S00 평가 계약

- Work Order: WO-CHAI-B04-0001
- 기준: CHAI B0.3 Frozen Candidate `67c18fa`
- 상태: 계약 정의 완료, Live NOT-RUN

## 내용

- 12차원·24과업(공개 1 + visible holdout 1)·10지표·40 fixture 채점기 계약을 정의했다.
- 평가군 A(pure LLM)·B(basic agent)·C(Deep Agents 0.7.46)·D(동결 CHAI Host)의 비교 조건과
  실행 예산(LLM 24 / 도구 24 / 300초)을 고정했다.
- 채점기 self-test 40건 PASS. 이는 채점기 동작 검증이며 모델 성능 점수가 아니다.
- NVIDIA 자격증명이 없어 Live 결과는 NOT-RUN이며 0점으로 대체하지 않는다.
- B0.1 R-004 역사 기준선은 B0.4 결과와 합산하지 않는다.

## 산출물

- `docs/B04_BASELINE_PROTOCOL.md`
- `docs/B04_OSS_ALGORITHM_AUDIT.md`
- `docs/B04_ALGORITHM_CANDIDATE_MATRIX.md`
- `docs/B04_BENCHMARK_RESULTS.json`
- `docs/B04_GATE_A_REPORT.md`
