# PR-014 — CHAI B0.4 S03 Benchmark Adapter Provisioning

- Work Order: WO-CHAI-B04-0002
- 기준: CHAI B0.3 Frozen Candidate `67c18fa`
- 상태: Phase 0 어댑터 4종 구현/Mock 계약 PASS, Live NOT-RUN

## 내용

- A `PureLLMAdapter`, B `BasicAgentAdapter`, C `NativeDeepAgentsAdapter`,
  D `HostAdapter`(실제 동결 CHAI Host 기동)를 구현했다.
- 모든 LLM 호출은 공통 gateway를 통과해 Subagent·Compaction 호출까지 예산/Usage에 계수된다.
- 공통 도구 계약(echo/calc/word_count/recall_memory/read_file/flaky_lookup)을 정의하고,
  D는 평가용 MCP 서버로 echo/recall_memory/flaky_lookup을 동일 계약으로 노출한다.
- D는 제품 실행 경로를 수정하지 않고 env·워크스페이스 seed만 사용한다.
- 하네스 固有 기능(압축·파일·서브에이전트)과 공통 도구 비교를 분리한다.
- Mock에서 A/B/C/D 실행, D 실제 Host 기동, MCP 결선, 워크스페이스 seed, 실제
  SummarizationMiddleware 압축 발생을 확인했다.
- NVIDIA 자격증명 부재로 Live 성능/토큰은 NOT-RUN이다.

## 한계

- Mock 결과는 Intelligence 점수가 아니다.
- C 내장 도구와 D 내장 도구의 예산 계수/출력 형식은 제품 경로 그대로이며 완전히 같지 않다.
