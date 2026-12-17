# CHAI B0.4 HF01 — Benchmark Integrity Correction & Live Readiness

WO-CHAI-B04-0002-HF01 / branch `wo-chai-b04` / baseline `4eadc66` / frozen candidate `67c18fa`

## 결론

HF01은 Intelligence Algorithm 추가가 아니라 측정 시스템 신뢰성 교정 라운드다. FIX-01~07을
반영하고 Mock 실행 계약과 자동 검증을 통과했다. Live Intelligence는 NVIDIA 자격증명 부재로
NOT-RUN이며, Mock 결과를 점수로 승격하지 않는다.

| Gate | 값 |
| --- | --- |
| Benchmark Integrity | PASS |
| Execution Contract | MOCK_PASS (342 planned / 324 MOCK_PASS / 18 NA / FAIL 0) |
| Live Readiness | READY_FOR_CREDENTIALS |
| Live Intelligence | NOT-RUN |
| CM-02 Adoption | HOLD |
| Independent Holdout | NOT-PROVISIONED |

## 교정

- **Frozen 분리**: `DF`는 `67c18fa`를 git archive로 export해 실행하고, `D0/D1*`는 작업 트리를
  실행한다. 결과에 `source.kind/commit_sha/dirty/fingerprint/runtime/summary_config`를 남긴다.
  S03의 "D0=Frozen" 표기는 교정 대상이며, S03 266 run 증거는 보존한다.
- **압축 진단 분리**: Controlled(DG-CM-3, 공통 Window 16384/Trigger 3000/Keep 1200)와
  Production Policy(DG-CM-4, 제품 설정)를 분리했다. Controlled 5/5 실제 압축, Production
  D0(CM-01 8000)만 압축되고 CM-02 4변형은 114688 reserve 미도달로 NOT-TRIGGERED다.
- **단일 축 ablation**: D0/D1p/D1t/D1r/D1. CM-02 제품 규칙이 8000을 context-reserve로
  해석하므로 ablation baseline은 명시값 8192를 쓴다. default/controlled 축 검증 PASS,
  production은 제품 정책 비교(POLICY)이며 keep<trigger는 3/3 PASS.
- **Trace/예산**: tool.call/tool.result를 `call_id`로 연결하고, Parent/Subagent/Compaction
  LLM 호출과 도구 예산을 실제 호출 단위로 계수한다. 서브에이전트 내부 도구는 UNOBSERVABLE,
  D MCP 도구는 PARTIAL로 명시한다.
- **집계**: NA/NOT-RUN/Mock을 Applicable 분모에서 제외하고 Coverage 분모에는 남긴다.
  5 PASS+5 NA → Applicable 100%, Coverage 50% fixture. 실행 0건은 NOT-RUN.
- **Usage**: PROVIDER_REPORTED/ESTIMATED/UNAVAILABLE을 분리하고, 요약 호출 usage는 별도
  subset으로 기록한다. 누락은 null이며 0으로 대체하지 않는다. 미승인 모델/endpoint는
  fail-closed(BLOCKED)다.
- **Holdout**: repo 내부 세트는 Visible Validation Set으로 재분류했다. 독립 holdout은 repo 밖
  경로 + 사전 등록 SHA-256이 있어야 읽으며, 현재 NOT-PROVISIONED다.

## 증거

- 테스트 41 OK (contract 30, cm02 10, mock smoke 1).
- HF01 Mock 342 planned / 324 MOCK_PASS / 18 NA / 0 FAIL, 6변형(D0,D1p,D1t,D1r,D1,DF).
- DF Mock 2/2, `FROZEN_CANDIDATE`, healthz 0.2.0, frozen export에 `summary_strategy.py` 없음.
- Stage 계획: preflight 798/18096, smoke 15/336, baseline 288/6912,
  cm02_controlled 5/160, cm02_production 5/240, holdout 0.
- B0.3 Candidate `67c18fa` 무변경, 작업 트리 `apps/` 변경 0.

## 한계

Live NVIDIA 성능·토큰은 NOT-RUN이다. 독립 holdout은 제공 전까지 NOT-PROVISIONED다.
서브에이전트 내부 Tool과 D MCP Tool 일부는 PARTIAL/UNOBSERVABLE이며, Mock 토큰은 ESTIMATED로
효율 비교에서 제외한다. Production CM-02의 NOT-TRIGGERED는 10라운드 Mock 조건의 결과다.
