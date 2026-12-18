# WP-B ADDENDUM 02

Pi의 격리된 NVIDIA QA Gateway 브리지에 **30 RPM / 최소 2.0초 간격**을 적용했다. 확인은 QA 라우트의 `GET /limits`와 `GET /status`로만 진행했다. 실모델 요청은 0회다. Live Benchmark는 PO 별도 승인을 기다린다.

## Provider 요청 제한

공용 Gateway의 현재 실행 형상에는 조절 가능한 RPM 슬롯이 없다. QA 전용 브리지의 기존 영속 단일 슬롯을 재사용했다. `QA_GATEWAY_REQUESTS_PER_MINUTE` 환경 설정으로 RPM을 지정하고 최소 간격을 `60 / RPM`으로 계산한다. 메인 Agent, Subagent, 문서 구간 요약은 같은 QA 라우트로 들어온 실제 디스패치 시도 단위로 하나의 SQLite 원장에 기록된다. 요청자나 Run별로 제한 상태를 만들지 않는다.

이미 확인된 QA 라우트 계약은 v3, 입력 컨텍스트 262,144와 최대 출력 16,384다. 브리지는 기존 호출 제한 시간 안에서 대기하며, 대기 중 취소·연결 종료·Deadline은 아직 전송하지 않은 호출을 집계하지 않는다. 멈춘 스트림의 결과를 확인할 수 없으면 기존 영속 리스를 유지한다. HTTP 429는 그대로 전달하며, 기존 Live 드라이버는 검증 전체를 즉시 중단한다. 재시도나 계정 변경 경로를 추가하지 않았다.

QA 상태 조회는 최근 60초 디스패치 수, 입력 추정 TPM, 실제 provider usage 수신분 TPM과 표본 수, 슬롯 점유, 승인된 대기시간 평균·최댓값을 제공한다. 슬롯 점유에는 종료가 확인되지 않은 리스도 포함된다. 실제 제공자 사용량이 없으면 Null로 표시한다. 로컬 합성 요청으로 페이싱, 재기동 후 공유 상태, 429 cooldown, 취소·Deadline, 첫 SSE 본문 전 연결 종료를 검증했다. 브리지 테스트 9건은 저장소 기준 형상과 배치한 QA 라우트 형상에서 각각 통과했다.

QA 서비스만 다시 시작했으며 공용 Gateway 프로세스 PID가 동일함을 확인했다. 이전 QA 코드와 drop-in, 영속 admission 데이터베이스를 보존했다. 운영 Beta·Production 설정, Main, 릴리스 핀은 변경하지 않았다.

[QA 상태 조회](raw/qa-readiness.json) · [브리지 RED](raw/gateway-red.txt) · [취소 RED](raw/gateway-stream-red.txt) · [브리지 GREEN](raw/gateway-green.txt) · [배치 형상 테스트](raw/gateway-deployed-profile.txt)

## 기존 Live 원인과 무결성

| 항목 | 결과 |
| --- | --- |
| G1 B1 첫 회 | 12,165 → 45,507 → 78,490 → 111,473 추정 토큰을 디스패치해 누적 247,635였다. 처음 세 번의 직접 읽기는 커서를 전진했지만, 원문 페이지가 후속 프롬프트에 다시 포함됐다. 읽기 범위 중복보다 컨텍스트 재전송이 주된 증가 요인이다. 당시 드라이버는 대화 바인딩을 수행하지 않아 Workspace 원문 영수증이 만들어지지 않았다. 정상 바인딩을 수행하는 Delta 드라이버와 라이브 재검증은 별도 상태로 유지한다. |
| B1 둘째 회 | 121,091 추정 토큰에서 73/80개를 답했다. 30,001ms에 종료된 요약 호출의 마지막 요청에는 완료 이유나 제공자 usage가 없었다. 누락된 74–80장 코드는 전부 확인하지 못한 `[135255, 149590)` 구간에 있다. 측정값은 토큰 절감 성공에서 제외한다. |
| B2 조기 완료 | 첫 Live가 6.33% Coverage·50/80개에서 완료로 끝난 결함을 기준 `49c6314`의 결정론적 테스트로 확인했다. 검색 발췌는 선언되지 않은 부분 원문 읽기를 targeted 완료로 승격할 수 없다. ADD02는 하위 요약 Deadline 조기 종료에도 `incomplete_read`를 명시하고, 이후 전체 구간이 확인될 경우 이 사유만 갱신한다. 실제 `tool_timeout` 사유는 보존한다. |
| Compaction 및 근거 | 반복 투영과 복원에서 구간, 원문 해시·revision, 복원 키와 커서를 확인했다. 압축 화면에서 원문이 빠져도 동일 바이트를 복원할 수 있었다. B1 둘째 회의 누락은 마지막 구간이 완료하기 전에 도구 Deadline이 닫힌 결과다. Live의 일반적인 의미 보존율은 미측정이다. |

LIVE G1 기준선은 460K이고 기준 목표는 동일 작업의 161K 이하이다. Dry-run 추정량은 이 비교에 합산하지 않는다. 30 RPM 대기 시간이 B1 전체 요약과 성공률에 미치는 영향도 다음 Live에 측정한다.

[이전 Live Trace 분석](raw/prior-trace-analysis.json) · [AGCore RED](raw/agcore-red.txt) · [Coverage 및 원문 복원 테스트](raw/agcore-focused.txt)

## 회귀와 재개 준비

- AGCore 전체 자동 회귀는 **1,265 passed / 76 failed / 177 skipped / 63 errors**다. 고정 WP-A 목록과 실패·오류 node ID 139개가 일치했다. 변경 집중 검증 17건을 통과했다. FE 변경은 없다.
- AGCore 기준은 `49c63140b8fc0a9f0c6389d764ea506192a3ae81`, 교정 형상은 `7d30875c70a3ff3315f7bb1b752d40a5a65109fa`다. QA 브리지 Server-HQ 형상은 `778f4f9d42454518d66a94359cb3b2296efd7958`이다.
- Sole AgentRunner, 승인과 접근 검증, Workspace 데이터 계약과 공용 Gateway 라우트 경계를 유지했다. 변경은 QA 브리지 디스패치 입장과 AGCore 문서 종료 사유에 한정했다.
- QA 제한 상태와 코드·증적 동기화를 확인했다. AGCore 교정 형상의 QA 실모델 검증, 미완료 G1–G8 및 H01–H12는 PO 승인 후 수행한다. 최종 릴리스 판정은 HOLD다.

[회귀 ID 비교](raw/agcore-regression.tsv) · [형상 및 메트릭](ADDENDUM02_METRICS.json)
