# WP-B Live Benchmark 재개 결과

**판정 HOLD · HTTP 429로 전체 Live 중단.** AGCore `4522954b2ccd22ab645376be2e9c225374d900c6`을 Pi의 격리된 `hd2ai-beta-qa`에서 실제 Nemotron 모델로 검증했다. Research-Hub 출발점은 `ab70473a541ddab465618dea5339db16be86d80d`다. 수행 도중 새 후보를 투입하지 않았다.

B2의 2회차 `run-168d7822e81d4e3c`의 첫 디스패치가 HTTP 429를 반환했다. Runtime 오류 코드는 `gateway_http_429`다. REST `failed / INTERRUPTED`, SSE `run.failed`, trajectory `failed`를 확인했다. 드라이버 종료 코드는 42였다. 이후 모델 호출과 자동 재시도는 없었다. 브리지 슬롯 상태와 제공자 제한 중 429를 발생시킨 구체적 원인은 미확인이다.

[429 원시 REST·SSE·Trajectory](raw/STOP_429.json) · [전체 원시 증적](raw/) · [실행별 KPI](LIVE_RUNS.csv) · [집계](LIVE_METRICS.json)

## 사용량과 결과

| 항목 | 실측 |
| --- | ---: |
| 실행 시도 / AGCore 모델 디스패치 시도 | 11 / 39 |
| 입력 추정 합계 | 1,000,462 토큰 |
| 제공자 usage 수신 | 36 / 39 |
| 제공자 수신분 소계, 입력 / 출력 | 858,416 / 6,980 토큰 |
| 실행 지연 중앙값 | 12.1초 |
| REST 상태, completed / partial / failed | 5 / 4 / 2 |

제공자 전체 사용량은 미확정이다. 입력 추정 합계에는 422, 취소로 끝난 하위 호출, 429로 끝난 디스패치가 포함된다. 제품 전체 작업 성공률은 필수 평가 미완료로 판정하지 않았다. B5 1회차는 다섯 질의 모두 요구 확인 코드에 적중했다. 기준선과 비교할 전체 반복은 수행하지 못했다.

## G1–G8

| 게이트 | 판정 | 관찰 |
| --- | --- | --- |
| G1 | FAIL | B1 1회차 입력 추정 247,635로 161K 초과. B1 2회차는 121,091이었으며 `partial`로 종료했다. 비교 Live 기준선은 460K다. |
| G2 | FAIL | B2 1회차는 80개 중 50개 적중, Document Coverage 6.33%에서 `completed`. B1 2회차는 73/80이고 누락 7개 모두 선언된 미독 구간에 있었다. |
| G3 | 미입증 | B3 1회차는 정상 종료 신호를 받았다. 출력 상한까지 도달한 결과를 얻지 못했다. |
| G4 | 미실행 | B4 예산별 Live 검증은 미실행. 확보한 11건에서 REST·SSE·trajectory 종료 상태가 일치했다. |
| G5 | 미완료 | B5 1회차에서 Markdown 3종의 중간·끝 코드와 PDF·DOCX 코드에 모두 적중했다. 반복과 비교 게이트는 미완료. |
| G6 | 미완료 | B6 1회차에서 세 코드 모두 적중하고 미독 구간을 표시했다. 반복은 미실행. |
| G7 | FAIL | 관측 중복 읽기 0건. HTTP 429 1건으로 중단했다. |
| G8 | 기존 통과 | `4522954`의 ADDENDUM 01 자동 회귀 증적 기준 신규 실패 0. 별도 Coverage 교정 체크포인트도 AGCore 신규 실패 ID 0. |

B1 1회차는 세 개 원문 페이지를 연달아 읽었다. 네 번째 요청의 입력 추정치는 111,473토큰으로, QA 브리지의 JSON 수집 상한 262,144바이트를 초과하는 크기였다. 브리지는 이 수집 경로에서 422 `qa_gateway_invalid_request`를 반환할 수 있다. QA 저장소에서 B1/B2의 Workspace 원문 영수증은 발견되지 않았다. 드라이버는 Workspace ID를 요청에 전달했으며 대화 바인딩 API를 호출하지 않았다. 기존 영수증 생성 계약은 대화와 Workspace의 바인딩 검증을 요구한다. 동일 권한으로 표준 바인딩을 수행하는 Delta 드라이버를 준비했고 Live에서 실행하지 않았다.

B1 2회차에서 모델은 원문 페이지 누적 대신 구간 요약을 선택했다. 도구 제한 도달 시 확인한 앞부분을 보존했고 해당 실행에서 부모 모델을 다시 호출하지 않았다. 두 B1 실행은 모델의 도구 선택이 달랐다. 247,635와 121,091의 차이를 Compaction 단독 효과로 귀속할 수 없다. 동일 조건의 Live A/B 및 Prefix Cache 효과는 미측정이다. ADDENDUM의 683,516 Dry-run 대조군은 Live 기준선 계산에 사용하지 않았다.

H01–H12의 독립 실모델 평가를 시작하기 전에 중단했다. 필수 사실 정확도, 할루시네이션 비율, 인용 및 실행 신뢰성의 통합 판정은 미검증이다. 위 B2의 허위 완료는 Live에서 직접 확인한 결함이다.

## Delta와 PO 판단

검색 결과가 추가되면 범위 선언이 없는 부분 원문 읽기를 targeted 요청으로 간주하던 Coverage 판정 조건을 교정했다. 범위를 명시한 targeted 경로와 기존 전 범위 판정은 유지했다. `49c63140b8fc0a9f0c6389d764ea506192a3ae81`은 오프라인 엔지니어링 체크포인트이며 `fix/b01-s05-hf03-wpb-live-coverage-delta`에 보존했다. RED에서 재현했고 집중 테스트 12건을 통과했다. 전체 AGCore 자동 회귀는 1,264 passed, 76 failed, 177 skipped, 63 errors로 WP-A 고정 목록과 실패·오류 ID 집합이 동일했다. FE 변경은 없다. Sole AgentRunner, UnifiedToolRegistry, OmniToolRuntime, Gateway와 기존 승인·무결성 계약은 그대로다.

최종 후보 SHA는 미확정이다. Delta Live, 남은 G 게이트 반복, H01–H12는 PO의 별도 재개 지시를 기다린다. Main 병합, 운영 Beta·Production 배포, 최종 릴리스 동결은 수행하지 않았다.

[COVERAGE RED](raw/coverage-red.txt) · [COVERAGE GREEN](raw/coverage-green.txt) · [회귀 ID 비교](raw/delta-regression.tsv)
