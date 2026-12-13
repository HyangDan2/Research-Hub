# PR-015 — CHAI B0.4 S03 CM-02 Experiment

- Work Order: WO-CHAI-B04-0002
- 기준: CHAI B0.3 Frozen Candidate `67c18fa`
- 상태: CM-02 opt-in 구현, Mock 압축 관찰, Live 비교 NOT-RUN, ADOPT 없음

## 내용

- CM-02는 Pi 형식 구조화 체크포인트 요약 + 절대 Token Budget 최근 메시지 보존이다.
- 공식 `SummarizationMiddleware`의 `summary_prompt`, `keep=("tokens", N)`,
  `trigger=("tokens", N)`만 사용했다. 새 Dependency/Runtime/Middleware는 없다.
- 제품 기본값은 `CHAI_SUMMARY_STRATEGY=cm01`이며 기존 동작과 같다.
- D0(cm01), D1(cm02), D1p(프롬프트 축만), D1t(Token Budget 축만) 변형을 구현했다.
- 실제 동결 Host Mock에서 네 변형 모두 요약 호출이 gateway에 계수되었고,
  Token Budget 축이 보존 prompt를 더 작게 유지했다(단일 표본, Mock).
- 요약 품질·제약 보존·정확도 비退化·토큰/시간 개선은 Live 비교 전 판정하지 않는다.
- 20% token 절감은 가설이며 KPI가 아니다.
- 실패 시 `CHAI_SUMMARY_STRATEGY=cm01`로 즉시 원복할 수 있다.

## 제품 코드 변경

- `apps/host/chai_host/summary_strategy.py` (신규)
- `apps/host/chai_host/config.py` (실험 env 5개, 기본 cm01)
- `apps/host/chai_host/agent.py` (미들웨어 생성부 교체 + fingerprint)
- 그 외는 평가 코드/문서.
