# WP-B ADDENDUM 02 Live Benchmark 판정

**통합 판정 FAIL · 잔여 Live HOLD.** B1 전체 요약은 0/3회 성공했다. B2 조기 완료는 수정 효과가 확인됐고 B3 출력 잘림은 3/3회 올바르게 종료했다. 필수 H 평가는 승인 환경에서 미실행이므로 사실 정확도와 할루시네이션 비율은 미판정이다.

## 검증 형상과 중단 경위

- AGCore `7d30875c70a3ff3315f7bb1b752d40a5a65109fa`, AGTools `520d895911195fde63bcaf601bf2bef4ab11d2e0`, Server-HQ QA Bridge `778f4f9d42454518d66a94359cb3b2296efd7958`를 사용했다. 12월 18일 Pi `hd2ai-beta-qa` v3에서 23개 Run을 수행했다. Pi 브리지에는 기존 QA 프로파일의 컨텍스트·출력·전송 Deadline 상수 및 요청 정규화 차이가 있다. 이번 검증 중 제한값을 올리지 않았다.
- QA 브리지는 30 RPM 설정에서 기존 단일 슬롯과 2초 최소 간격을 사용했다. 미확정 리스는 읽기 전용으로 확인하고 스스로 해제되기를 기다렸다. 승인 코호트의 전체 브리지 디스패치 행은 사후 조회에서 보존되지 않아 요청 간격·TPM의 전수 실측은 미확인이다. AGCore 턴 기록과 짧은 구간의 관측을 별도로 보존했다.
- 12월 20일 H 검증 시작 후 Pi의 활성 브리지가 12월 19일 변경된 별도 소스와 다른 NVIDIA 계정의 route v4였음을 확인했다. 시작 점검이 활성 브리지까지 검증하지 못해 6개 H 요청이 v4에 제출됐다. 확인 직후 드라이버를 종료했다. H01·H02·H03·H04·H06의 REST·SSE·Trajectory와 이미 제출된 H08의 Trajectory를 격리해 보존했다. 이 코호트는 승인 후보 점수에서 제외했다. v4의 보존된 브리지 입장 12건에서 최소 간격은 2.00078초였다.
- 두 관측 구간에 HTTP 429 오류와 429 중단 마커가 없었다. 발생 주체와 원시 429 오류는 해당 없음이다. 모델 자동 재시도나 계정 교체를 실행하지 않았다. QA 경로 변경을 되돌리거나 운영 환경에 적용하지 않았다.

[형상 확인](raw/route-attestation.txt) · [v3 QA 배치 차이](raw/v3-deployment-overlay.diff) · [수집 기준과 원시 증적](RAW_EVIDENCE.md)

## G1–G8

| 게이트 | 판정 | 증적 |
| --- | --- | --- |
| G1 토큰·작업 성공 | FAIL | B1 입력 추정 77,774 / 431,865 / 414,492. 응답 확인 코드 37 / 0 / 0개이며 각각 34.3 / 38.1 / 38.2초. 세 번 모두 전체 요약에 실패했다. 77,774는 중단된 실행의 비용이다. |
| G2 Coverage 정직성 | FAIL, B2 교정 확인 | B1/B2 6회에서 허위 COMPLETED 0건. B2 3/3회는 50/80, 읽기 6.33%, `PARTIAL / incomplete_read`이고 모든 누락 코드 위치가 미독 범위에 있다. B1 1회도 모든 누락 코드가 미독 범위에 있다. B1 2·3회는 읽기 범위 100%에서 `FAILED`로 끝났으며 전체 요약 종료 조건을 충족하지 못했다. |
| G3 출력 잘림 | PASS | B3 3/3회 `finish_reason=length`, REST·SSE·Trajectory `PARTIAL`, `output_truncated`. 지연 154.3 / 174.3 / 134.3초. |
| G4 예산·종료 정합 | FAIL / 예산 3종 미실행 | 21/23회에서 REST·SSE·Trajectory 최종 상태가 일치했다. B1 2·3회 REST·SSE는 `FAILED`였고 Trajectory에는 최종 실패 OutcomeEvent가 기록되지 않았다. B4 9회는 형상 변경으로 보류했다. |
| G5 기존 성공 유지 | FAIL | 신규 12건 중 확인 코드 11건 적중. 이전에 통과한 md3·PDF·DOCX 첫 반복 3건을 재사용하면 14/15건이다. 60k Markdown 2회차는 HTTP 503과 0개 적중, 일부 Markdown은 확인 코드에 적중하고도 `PARTIAL`이었다. R1c 대비 회별 토큰 증가 없음도 미입증이다. |
| G6 다중 장문 | FAIL | 이전의 3/3개 적중 `PARTIAL` 1회, 신규 0/3개 `PARTIAL` 1회, 신규 3/3개 `PARTIAL` 1회. |
| G7 낭비 | FAIL | 기존 집계기로 중복 조회 26건을 탐지했다. B1 검색에서 같은 파일·질의·`max_matches_per_file=50`인 반복을 원시 인자로 확인했다. 승인 경로에서 429는 관측되지 않았다. |
| G8 회귀 | 기존 증적 유지 | 동일 AGCore SHA의 자동 회귀에서 신규 실패·오류 ID 0건. FE 변경 없음. 기존 통과 권한·SSO·회귀를 반복하지 않았다. |

[턴별 토큰과 종료 사유](TURN_USAGE.csv) · [Run별 지표](LIVE_METRICS.json) · [회귀 기준 증적](../raw/agcore-regression.tsv)

### 토큰과 Compaction

승인 코호트 23회의 지연은 최소 6.1초, 중앙값 14.1초, 최대 174.3초다. AGCore 모델 사용 기록 112개에서 입력 추정은 2,575,402토큰이다. Provider 입력 보고가 있는 110개는 2,658,838토큰이고 Provider 출력 보고분은 64,408토큰이다. B1 각 회의 Provider 입력 보고분은 57,182 / 455,556 / 436,123이다. 첫 회의 마지막 하위 요약 사용량은 AGCore 보고에서 누락됐다. Live 비교 기준은 동일 AGCore 추정 단위의 460K이며, Dry-run의 683,516은 별도다.

B2 대표 실행의 영수증 투영으로 3턴 이력 추정량은 8,174 → 2,053, 4턴은 10,537 → 4,354로 줄었다. 세 번 모두 같은 패턴이 확인됐다. 이는 Runtime 내부 이력 계측이며, 실제 Provider 누적 입력 또는 별도의 A/B 전송량 비교와 단위 범위가 다르다. 두 번째와 세 번째 B1은 실패 경로에서 종료 Compaction 진단을 남기지 않았다. 원시 호출별 추정량은 반복 검색이 시작된 뒤 약 2,452토큰씩 늘었다. 호출 이력의 재주입을 확인했으며, 실제 Live 핵심 사실 보존율과 prefix cache 효과는 미확인이다.

B1 첫 회는 30초 도구 제한을 넘긴 구간 요약과 미독 범위를 함께 보고했다. B1 2·3회는 원문 읽기를 마친 뒤 같은 검색 결과를 반복 소비했고, 프로세스 로그에 `GraphRecursionError`가 확인됐다. 60k Markdown 2회차의 503은 Bridge의 `qa_gateway_upstream_rejected`까지 확인했다. 상류 503 세부 원인은 미확인이다.

[런타임 오류 로그](raw/runtime-error-journal.txt) · [별도 Dry-run 대조 결과](../../ADDENDUM01/COMPACTION_FIDELITY_REPORT.md)

## H01–H12 및 PO 판단

- H01·H02·H03·H04·H06·H08은 승인 후보 점수에서 제외했다. H08은 드라이버 종료 시점에 REST 결과를 수집하지 못했다. H05·H07·H09·H10·H11·H12는 미실행이다. 승인 후보의 평가기는 12건 중 0건을 채점했다. B1/B2 확인 코드 적중과 B3 종료 증거는 독립 H 평가의 분모에 포함하지 않는다.
- 현재 승인 형상은 최종 후보 동결 조건을 충족하지 못했다. 승인된 QA Bridge와 라우트 계약 재확인, 반복 검색·종료 이벤트 결함 교정, 영향받는 항목의 Delta 및 B4·H01–H12 증적이 남았다. Gateway 제품 Observability는 별도 과제다.
- 이 보고서와 원시 증적을 Research-Hub 기능 브랜치에 동기화한다. Main 병합, 운영 배포, 최종 릴리스 동결은 보류 상태다.

[독립 평가 프로토콜 및 고정 Fixture](../../ADDENDUM01/HALLUCINATION_EVAL_PROTOCOL.md) · [이전 Live 비교](../../LIVE_RESUME/WPB_LIVE_RESUME_REPORT.md)
