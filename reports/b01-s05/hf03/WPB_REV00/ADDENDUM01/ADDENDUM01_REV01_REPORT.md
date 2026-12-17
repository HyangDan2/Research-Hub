# WP-B ADDENDUM 01 REV.01 — Engineering Closure

Engineering 자체 검증을 완료했다. Live Benchmark는 HOLD이며 실모델 또는 추론 API 호출은 0회였다. 운영 Beta·Production 배포, Main 병합, 최종 후보 지정은 별도 승인 대기 상태다.

- AGCore `feat/b01-s05-hf03-wpb` · `4522954b2ccd22ab645376be2e9c225374d900c6`
- 기준 AGCore `355fd588f66c0b91b79ef084f6ff559dcfb72e2e` 및 WP-A `9c0bad0`
- AGTools `520d895`, FE `ce070d4`, 연구 인계 `948317d`
- Research-Hub 증적 브랜치 `fix/b01-s05-hf03-wpb-addendum01`

## Engineering Closure Gate

| Gate | 결과 | 증거 |
| --- | --- | --- |
| EC01 | PASS | 신규 실패 3건의 WP-A / RED / GREEN 비교 및 수정. |
| EC02 | PASS | 기존 B1 trace와 오프라인 재현. 도구 Deadline 전달, 검증된 구간 보존과 자동 후속 호출 중단. Provider 429의 상세 원인은 미확인. |
| EC03 | PASS | 실제 Gateway 직렬화 22회 오프라인 캡처. 누적 추정 원문 683,516 → 영수증 156,759토큰. |
| EC04 | PASS | 원문 구간·revision·커서 보존, 영수증 원문 복원, targeted/full coverage 분리. |
| EC05 | PASS | 지정 T01–T11 로컬 검증. HTTP/SSE/trajectory 종료 계약과 FE 재생 확인. |
| EC06 | PASS | H01–H12 독립 fixture, 평가기, 정상·결함 주입 대조 통과. |
| EC07 | PASS | AGCore·FE 기준선 대비 신규 실패 ID 0. |
| EC08 | 원격 확인 | AGCore 코드와 Research-Hub 증적을 개별 작업 브랜치에 동기화. |

[회귀 분석](REGRESSION_ANALYSIS.md) · [성능 프로파일](PERFORMANCE_PROFILE.md) · [Compaction 계측 및 무결성](COMPACTION_FIDELITY_REPORT.md) · [Grounding 평가 계약](HALLUCINATION_EVAL_PROTOCOL.md)

## 종료 계약 증적

| ID | 근거 |
| --- | --- |
| T01–T02 | 전 범위와 targeted 요청을 같은 원문 범위로 평가했다. 미독 구간이 있는 전 범위 요청은 완료 불가이며 targeted 결과는 별도 관리한다. |
| T03, T09–T10 | 반복 상태 직렬화, coverage 범위·revision·cursor, 늦게 도착한 이전 revision, 실제 원문 복원 및 11턴 영수증 투영을 비교했다. |
| T04, T07, T11 | 주입한 모델 응답과 일반 완료를 REST·SSE·trajectory에서 비교했다. 출력 한도와 중단은 partial이고 일반 응답은 completed다. |
| T05 | 작은 토큰 예산으로 디스패치 없이 종료하는 케이스에서 REST·SSE·trajectory를 비교했다. 기존 그래프의 hard deadline / timeout 계약을 회귀로 확인했다. |
| T06 | 두 번째 하위 응답 지연의 제한 도달에서 `tool_timeout`과 확인된 앞부분을 보존했다. |
| T08 | 주입 HTTP 429 이후 두 번째 디스패치 요청을 같은 Run에서 거부했다. Provider API에는 연결하지 않았다. |

종료 집중 테스트 24건, 읽기·복원 집중 회귀 87건 통과. FE 기존 클라이언트는 실제 백엔드 테스트가 출력한 SSE 4건에서 partial, completed, failed를 그대로 투영했다. 독립 Muse QA와 실제 제품 Live 결과는 미실시다.

[종료 원시 로그](raw/termination.txt) · [FE 재생](raw/fe-replay.txt) · [읽기·복원 회귀](raw/compat.txt)

## 아키텍처 검토

Sole AgentRunner, LangGraph, UnifiedToolRegistry, OmniToolRuntime 및 Gateway 소유권 유지. 아래 그림은 실행과 판정의 책임 변경을 표시한다.

```mermaid
flowchart LR
  A["AgentRunner · 기존 Run Deadline"] --> B["LangGraph · Action Validator"]
  B --> C["Dispatcher · 기존 권한과 Ledger"]
  C --> D["Workspace · 검증한 revision의 원문"]
  D --> E["동일 Run의 요약 디스패치 · 도구 제한 전달"]
  E --> F["기존 Gateway"]
  D --> G["Coverage · 기존 turn checkpoint"]
  D --> H["tool_evidence · 원문 hash와 복원 키"]
  H --> B
  B --> I["AgentRunner · 기존 Delivery Gate 뒤의 종료 상태"]
  I --> J["REST · SSE · Trajectory"]
```

AGCore의 도구는 동일 Registry와 read 경로를 재사용한다. Context Compaction은 실행 상태 저장소를 변경하지 않고 모델용 입력을 투영한다. 제품 완료 상태는 기존 Delivery Gate를 통과한 뒤 trajectory와 SSE에 기록한다. FE 소스, AGTools, 권한·승인 규칙, 배포 형상은 WP-A 핀을 사용했다.

## PO 판단 요약

엔지니어링 측면에서 재개 판단 자료가 준비됐다. Live는 PO의 별도 재개 명령을 대기한다. 재개 시 같은 평가군에서 G1–G8과 H01–H12를 함께 실행하고 실측 작업 성공률, 누적 입력 161K 이하, 사실·출처·수치 정확성과 허위 완료 0건을 모두 검증한다. 고정 모델 호출 한도 없이 사용량을 기록하고, 429가 발생하면 즉시 중단한다. PDF/DOCX·시각 도구의 원문 문자 좌표를 제공할 수 없는 케이스는 unknown으로 유지한다.
