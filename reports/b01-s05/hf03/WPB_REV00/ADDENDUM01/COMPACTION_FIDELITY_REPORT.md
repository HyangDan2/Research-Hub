# Compaction Fidelity

동일한 149,590자 입력과 동일 요청, 동일 경로 계약, 동일 제안 읽기 11회에 대해 원문 유지와 영수증 투영을 A/B 비교했다. `AIGatewayClient`의 실제 HTTP 직렬화 바이트를 네트워크가 없는 `httpx.MockTransport`에서 캡처했다. 입력 토큰은 UTF-8 JSON 바이트 ÷ 3의 올림이다.

| 조건 | 11턴 누적 입력 추정 | 마지막 턴 |
| --- | ---: | ---: |
| 원문 누적 | 683,516 | 111,925 |
| 영수증 | 156,759 | 16,177 |

누적 약 77.1% 절감이다. A/B 원문 누적 기준은 새 Dry-run의 대조군이다. 기존 Live 460K와 161K 목표는 후속 Live에서 같은 평가군으로 검증한다. Provider usage와 캐시 적중률은 Null이다. CSV의 공통 wire prefix는 로컬 바이트 비교 수치다.

CSV에 System Prompt, Tool Schema, Workspace Context, Conversation History, Raw Tool Result, Compacted Summary, 사용자 목표, JSON envelope의 비중을 따로 기록했다. 각 행의 구간 합은 실제 wire 바이트에 일치한다. 원문과 같은 내용을 담은 영수증 메타데이터가 현재 tool message에 있으면 사용자 메시지에 다시 주입하지 않는다. Rolling compaction에서 사라진 복원 키는 다시 전달한다.

최종 영수증 조건에서 과거 10개 원문은 복원 키·해시·revision·범위·커서가 있는 영수증으로 대체됐다. 테스트에서 보관된 원문을 정확히 복원하고, 이전 revision의 늦은 보고가 새 coverage에 합쳐지지 않음을 검증했다. Coverage는 읽기 구간을 기준으로 유지하며 모델이 작성한 요약이나 계획 상태는 완료 근거에 추가하지 않는다. 승인과 권한 상태는 기존 Dispatcher와 Ledger가 계속 관리한다. 자연어 요약에서 핵심 사실이 실제로 유지되는지는 향후 Live에서 별도로 검증한다.

[턴별 계측](TOKEN_BREAKDOWN.csv) · [직렬화 원시 캡처](raw/serialized_payloads.json.gz) · [복원 검증](raw/fidelity.txt)
