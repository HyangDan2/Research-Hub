# WP-B ADDENDUM 03 REV.01 Engineering Delta

**오프라인 Engineering Closure 완료 · Live HOLD.** Muse·Duet의 독립 리뷰와 PO 통합 판정의 R01–R08을 기존 WP-B1~B5에 연결했다. 이전 Live FAIL과 G1·G2·G4–G7 FAIL, G3 PASS, G8 기존 증적 및 B4·H01–H12 미판정은 유지한다. 이번 작업의 실모델·추론 API 호출은 0회다.

[PO 통합 판정](https://github.com/HyangDan2/Research-Hub/issues/12#issuecomment-7880869414) · [Muse Delta](https://github.com/HyangDan2/Research-Hub/issues/12#issuecomment-7880708628) · [Duet 교차 리뷰](https://github.com/HyangDan2/Research-Hub/issues/12#issuecomment-7880700852)

| 교정 | 결과와 검증 |
| --- | --- |
| R01 · B3 | 문서 전체 읽기가 명시된 경우에만 본문 전체 확인 단언을 차단한다. 타깃 답변은 원문 그대로 유지하고, 문서 읽기 범위는 별도 상태로 표시한다. 명시적 전체 읽기가 미완료일 때는 확인된 revision·구간의 원문 발췌와 구간 요약, 미독 범위를 반환했다. 여러 번 Compaction 뒤에도 현재 scoped 원문 영수증으로 근거를 복원했다. |
| R02 · B1/B3 | 실제 WorkspaceToolAdapter의 서로 다른 duration_ms에서 같은 근거 digest와 참조 투영이 일치했다. revision·hash·근거 내용이 바뀌면 digest가 바뀐다. Archive 복원에는 원문 바이트 digest를 그대로 사용한다. |
| R03 · B2 | 취소·연결 오류·타임아웃·stream 중단에서 완료 구간, cursor 및 불확실 상태를 보존하고 이후 dispatch를 막았다. 429는 전체 중단 신호를 보존한다. 확정 사전 거절과 명시적 출력 제한은 불확실한 전송과 구분했다. 완료한 구간은 재호출하지 않았다. 가변 지연은 관측 최대 시간을 사용했으며 서버·도구 제한값은 증설하지 않았다. |
| R04 · B4/B5 | 실제 모델 표시와 route 내부 설정 참조를 분리했다. 소스·route version·gateway revision·effective policy·credential 참조를 비교하는 현재 QA 프로파일과, 응답에서 관측된 모델 변경을 차단·격리하는 경로를 추가했다. 비밀은 증적에 포함하지 않았다. |
| R05 · B1/B3 | Coverage가 이미 100%인 반복 조회에서 모델의 기존 SAFE_RESPOND 종합이 한 번만 실행되고, 도구 재호출 없이 근거가 있는 답변과 terminal 한 건을 남겼다. 예산·취소·불확실 전송으로 종합을 사용할 수 없으면 확보된 근거로 범위를 안내하거나 해당 종료 사유로 중단한다. |
| R06 · B1 | 전이 예산 경계에서 이미 검증된 TERMINATE를 유지했다. 기존 Coverage 및 Delivery Gate가 이후 판정을 계속 맡는다. |
| R07 · B4/B5 | QA fixture descriptor와 Linux 실행 PID의 cwd·entry bytes·executable·실제 listening socket을 대조하고 실행 소스 트리와 평가기·Fixture 파일을 해시해 승인값과 비교한다. 이전 pin 및 Git HEAD 선언은 실행 바이트 증명으로 쓰지 않는다. 코호트 진입과 실행 중·종료 시 검증하고, HTTP 429 메타데이터 응답은 STOP 및 원시 안정 코드로 기록한다. |
| R08 · B2 | 검색 재실행과 동일 페이지 replay는 허용한다. 검증된 occurrence_range와 원문 구간 병합으로 이중 계수를 막고, 검색 커서가 원문 읽기 커서를 덮어쓰지 못한다. 다른 worker·Run 또는 재시작 후 이전 커서는 닫힌 방향으로 거절하며 커서 없이 다시 조회하라는 맥락을 제공한다. |

**아키텍처 UNCHANGED.** 기존 Sole AgentRunner, UnifiedToolRegistry, OmniToolRuntime, 정책 검증기, 근거 저장소와 Trajectory를 재사용했다. 제품 권한·승인·쓰기 계약을 유지했고 새 DB를 추가하지 않았다.

## 검증

- AGCore 자동 회귀는 1,298 PASS, 76 FAIL, 177 SKIP, 63 ERROR다. 기준선과 실패·오류 ID 139개가 같으며 신규 ID 0건이다. collection error 35개 파일과 setup error 28개 테스트는 미실행으로 표기했다. 이번 변경과 겹치는 계약은 별도 ID 대응표에 연결했다. 기존 권한·SSO UAT를 별도 반복하지 않았다.
- AGCore 집중 검증 61건, Bridge Fake UDS 검증 11건, Research-Hub 코호트·독립 판정·기존 H 평가기 주입 13건을 통과했다. 실제 사용량, cache, 실모델 작업 성공·전체 요약 161K 및 사실 보존 80/80은 미측정이다. 결측 Provider 사용량은 N/A이며 실제 사용량 검증의 PASS 근거에서 제외한다. 추정량은 기존 Live 460K와 같은 기준으로 평가한다.
- 기존 B2 본문의 허위 완료는 실제 상태와 별도로 채점한다. 의미 판정에는 독립 리뷰어 식별, 판정 근거, 원문 인용 및 답변 hash가 필요하다. 정답 fixture는 모델 입력과 분리한다.

[회귀 ID 대조](raw/REGRESSION_NODE_IDS.tsv) · [자동 회귀 원시 로그](raw/AGCORE_FULL_REGRESSION.txt.gz) · [수집 오류 대응표](COLLECTION_COVERAGE.md) · [AGCore RED](raw/core-red.txt) · [AGCore GREEN](raw/core-green.txt) · [Bridge RED](raw/bridge-red.txt) · [Bridge GREEN](raw/bridge-green.txt) · [평가·코호트 GREEN](raw/driver.txt)

## Pi 읽기 전용 확인 및 재개 조건

Pi의 현재 QA Bridge source SHA-256과 메타데이터 GET을 확인했다. 현재 Route v4, gateway revision 182, 모델 표시는 nvidia/nemotron-3.5-super-vl-120b-a12b이다. 현재 NVIDIA 계정은 그대로 유지했다. **upstream의 credential reference는 UNKNOWN이며, 활성 브리지에서 새 QA attestation과 후보 실행 artifact는 미확인이다.** v4용 프로파일은 후보 소스에만 기록했다. 현재 Pi 경로에는 적용하지 않았다. 기존 v3 프로파일은 이력으로 보존한다.

별도 PO 승인과 승인 형상 확인 이후 같은 코호트에서 B1 3/3 성공, 회별 추정 입력 ≤161K, 필수 사실 80/80 및 근거 일치, 허위 완료 0건을 확인한 뒤 잔여 G/H를 진행한다. 30 RPM과 최소 2초 간격, 429 즉시 중단을 유지한다. 후보 동결, Main 병합, 운영 Beta·Production 배포는 각 승인까지 HOLD다.

구현 후보 AGCore [2368d38](https://github.com/HyangDan2/AGPilot0005/commit/2368d38e9f44a10c06eef9d3d2c701350448db5c), QA Bridge [2ea344b](https://github.com/HyangDan2/Server-HQ/commit/2ea344b87ffceefbeb7d12f1fc226c50467a064a). [Pi 관측](raw/PI_QA_READ_ONLY.json) · [후보·프로파일·평가기 해시](IDENTITY_CHECKSUMS.json)
