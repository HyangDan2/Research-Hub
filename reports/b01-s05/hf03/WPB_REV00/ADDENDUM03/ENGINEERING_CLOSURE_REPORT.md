# WP-B ADDENDUM 03 REV.00 Engineering 검증

WP-B1–B5 교정을 분리 커밋으로 원격 동기화했다. 기준은 AGCore `7d30875`, QA Bridge `778f4f9`, 이전 Live 증적 `16868f8`이다. 실모델·추론 API 호출 0회. 최종 보고 시점의 구현 후보는 AGCore `8bbbb62edb91454a2800de54252263e12102b656`, QA Bridge `78b967d148208ede415c2a7bc45c931b628f900e`다.

**오프라인 교정 검증 완료 · Live HOLD.** 이전 Live 통합 판정은 FAIL이다. G1/G2/G4/G5/G6/G7 FAIL, G3 PASS, G8 자동 회귀 증적 유지다. B4 실모델 예산 검증과 승인된 코호트의 H01–H12는 미판정이다. QA 배치 후 실제 upstream credential reference를 확인하고 승인 manifest에 결합해야 실모델 재개가 가능하다. 제공자가 reference를 노출하지 않으면 드라이버는 닫힌 상태로 중단한다. 현재 QA 경로는 변경하지 않았다.

[PO 통합 판정](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7880023056) · [Muse](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7879688362) · [Claude](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7879758756)

| 이슈 | 교정 및 검증 | 남은 검증 |
| --- | --- | --- |
| WP-B1 · AGPilot0005#15 | `da58619`부터 모델·도구 예산에 맞춰 전이 후 종료한다. 동일 인자·내용·Coverage의 반복은 명시적 PARTIAL로 끝낸다. 바뀐 revision 또는 결과는 허용한다. 그래프 밖 예외·timeout·취소의 REST·SSE·Trajectory 일치와 최종 OutcomeEvent 1건을 주입 테스트로 확인했다. | 장시간 운영 부하에서 저장 경합은 미실측이다. |
| WP-B2 · AGPilot0005#16 | `e7b3970`, `6469fc5`, `8bbbb62`로 raw·indexed 80건을 50+30으로 반환했다. 문서·revision·hash·검색 인자·scope가 바뀌거나 커서가 변조되면 거절한다. 동일 Run에서 3구간 후 안전한 경계에 멈춰 나머지 4구간을 재개했다. 성공 구간 재디스패치 0건. | 전송 종료를 확인할 수 없는 경우에는 Run에서 이후 디스패치를 막는다. 실제 Provider의 취소·슬롯 해제 지연은 미실측이다. |
| WP-B3 · AGPilot0005#17 | `c0b179a`, `2a2a711`, `6234a86`에서 원본이 있는 동일 조회만 참조로 바꾼다. 전체 읽기가 미확인된 경우 모델의 전체 확인 단언을 스트림과 최종 응답에 노출하지 않는다. 실패 진단·실제 HTTPX 직렬화 바이트·요약·합성 호출 계측을 추가했다. | 미독 전체 요약의 대체 응답은 확인 범위를 보수적으로 안내한다. 부분 답변의 사실 회수율, Provider cache, 161K 달성 여부는 Live 미측정이다. |
| WP-B4 · Server-HQ#12 | `18b6349`, `e3ab734`, `78b967d`에서 기존 v3 배치 차이를 버전 관리 프로파일로 옮기고 활성 소스·정책·route·credential reference를 측정한다. Fake UDS로 시동 불일치와 대기 후 변경 차단, 30 RPM·최소 2초·429 정책, SQLite 증적을 검증했다. | 정적 프로파일의 후보 해시는 고정했다. 실제 Pi 배치와 upstream이 제공하는 비밀 없는 credential reference 확인은 PO 재개 판단에 필요하다. |
| WP-B5 · Research-Hub#11 | 승인 manifest와 실제 identity를 대조하고 Run 전·폴링 중·종료 후 변동 시 코호트를 격리한다. 429 원시 응답 주입에서 추가 요청 0건을 확인했다. 독립 Coverage 평가와 기존 H01–H12 정상·결함 주입을 통과했다. | B1이 첫 승인 실행이다. B1 3/3 이후 남은 G·H 평가를 수행한다. [기존 Live B2 답변의 별도 판정](raw/B2_LIVE_PRIOR_ADJUDICATION.json)은 상태가 PARTIAL이어도 본문 과장이 3건임을 기록한다. |

## Runtime 아키텍처

**UNCHANGED**. Sole AgentRunner가 Run과 최종 이벤트를 소유하고, 기존 validator와 LangGraph가 모델·도구 전이를 맡는다. UnifiedToolRegistry와 OmniToolRuntime이 기존 권한·승인·부작용 경계를 유지한다. Workspace adapter가 검색 원본과 continuation을 검증한다. 문서 요약 체크포인트는 Run 범위에 있으며 기존 근거 보관소와 Trajectory 저장소를 사용한다. 별도 Runtime이나 DB가 없다. QA 프로파일·attestation·벤치마크 드라이버는 제품 Runtime 바깥에 있다.

```mermaid
flowchart LR
    AgentRunner --> LangGraph
    LangGraph --> Validator
    LangGraph --> OmniToolRuntime
    OmniToolRuntime --> UnifiedToolRegistry
    OmniToolRuntime --> WorkspaceAdapter
    AgentRunner --> TerminalOutcome
    LangGraph --> GatewayClient
    QAReportDriver --> QABridge
    GatewayClient --> QABridge
```

[기존 Runtime 아키텍처 감사](../../../../../docs/R36_PRE_STEP2_ARCHITECTURE_AUDIT.md)

## 검증과 증적

- AGCore 전체 자동 회귀는 최종 제품 트리와 동일한 `db76241`에서 **1,280 PASS / 76 FAIL / 177 SKIP / 63 ERROR**, 기준선 대비 신규 실패·오류 ID 0건이다. 최종 `8bbbb62`는 indexed 검색 테스트만 추가했으며 해당 파일 5건 PASS다. 명령 환경 차이에서 발생한 실패 두 건을 제외하고, 실제 검색 호환성 회귀 한 건은 수정한 뒤 동일 환경에서 재검증했다.
- collection 오류 35개 파일과 setup 오류 28개 테스트는 미실행이다. 이번 변경에 해당하는 이전 수집 오류의 경로는 현재 graph/REST/SSE/Trajectory, 승인·읽기 증적 및 토큰 계약의 집중 테스트로 확인했다. 기존 전체 권한·SSO UAT는 반복하지 않았다. FE 소스 변경 없음.
- AGCore 집중 43건, QA Bridge 10건, Research-Hub 코호트·Coverage·Grounding 평가 8건 PASS. Research-Hub 앱 테스트 63건과 Browser QA 23건 PASS. Node 26의 Web Storage 플래그를 끄고 브라우저 실행 파일을 설치해 동일한 체크를 수행했다.
- [턴별 Mock 전송 바이트](TOKEN_BREAKDOWN.csv)의 예시에서 실제 JSON 134바이트와 구성요소 합계가 일치했다. 로컬 wire 추정은 45토큰이고 Provider 실측은 결측이다. 기존 Dry-run 683,516과 기존 Live 460K는 별개다. 161K는 같은 작업을 성공적으로 완료한 각 Live 실행의 목표다.

[회귀 ID 대조](raw/REGRESSION_NODE_IDS.tsv) · [회귀 원시 로그](raw/AGCORE_FULL_REGRESSION.txt.gz) · [집중 테스트](raw/focused-final.txt) · [B1 RED](raw/B1-red.txt) · [B2 RED](raw/B2-red.txt) · [B3 RED](raw/B3-red.txt) · [B4 RED](raw/B4-red.txt) · [B4 GREEN](raw/B4-green.txt) · [평가기 테스트](raw/B5-green.txt) · [코드·프로파일·Fixture 해시](IDENTITY_CHECKSUMS.json)

## 재개 조건

승인된 QA 배치와 route version·gateway revision·provider/model·credential reference를 고정하고 PO의 별도 Live 승인을 받는다. 성공한 B1 3/3 실행에서 회별 ≤161K, 필수 사실 80/80과 근거 일치, 허위 완료·실행 0건을 확인한 뒤 잔여 G·H를 진행한다. QA Bridge에서 30 RPM 및 최소 2초 간격을 유지하고, HTTP 429 발생 즉시 전체 Live를 중단한다. Main 병합, 운영 Beta·Production 배포, 후보 동결은 보류한다.
