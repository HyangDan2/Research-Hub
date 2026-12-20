# WP-B ADDENDUM 03 REV.01 Pi QA 재개 판정

**Live HOLD · B1 미착수.** PO의 Live 재개 승인 조건인 활성 후보와 실행 identity 일치가 충족되지 않았다. 이번 착수에서 모델 요청은 0회다.

## 확인 결과

| 항목 | 관측 |
| --- | --- |
| AGCore 2368d38 | Pi QA 서비스에 적용했다. 실행 프로세스의 listening socket, cwd, entry 파일, Python 실행 파일을 확인했다. 실행 소스 트리 SHA-256이 승인 커밋의 독립 Git 아카이브와 일치했다. AGCore health HTTP 200 및 Gateway 연결을 확인했다. |
| AGTools 520d895 | 기존 핀을 유지했고, 실행 소스 트리 SHA-256이 독립 Git 아카이브와 일치했다. |
| QA Bridge 2ea344b | 정확한 커밋의 소스와 v4 후보 프로파일을 Pi에 배치 준비했다. 코드 SHA-256은 승인 커밋과 일치한다. 활성 Bridge에는 이전 코드가 유지된다. |
| Route·Provider | 현재 NVIDIA 계정과 hd2ai-beta-qa Route v4, Gateway revision 182를 유지했다. 응답의 모델명은 nvidia/nemotron-3.5-super-vl-120b-a12b다. |
| 활성 QA 정책 | 30 RPM과 최소 2.0초 간격을 확인했다. 기존 단일 슬롯 브리지 프로세스는 교체하지 않았으며 마지막 조회 기준 활성 0건이다. 공유 Gateway 프로세스도 유지했다. |

## 착수 차단 근거

현재 공유 Gateway의 실제 배치 코드와 QA의 인증된 GET /limits 응답을 읽기 전용으로 확인했다. 엔드포인트는 provider_id와 model_label을 반환하며, 승인 Bridge가 요구하는 credential_reference를 제공하지 않는다. 정확한 후보 코드로 프로파일 기동 검사를 수행했으며 승인된 자격 증명 참조 해시가 없다는 이유로 거절됐다. 기존 Bridge를 중단하거나 추정값을 사용해 검사를 통과시키지 않았다. 활성 Bridge가 승인 코드와 다르므로 벤치마크 코호트 승인 데이터를 생성하지 않았다.

QA Runtime의 새 데이터 디렉터리 권한이 초기 기동에서 거절돼 자동으로 이전 QA 실행으로 복구했다. QA 전용 0700 하위 디렉터리를 지정한 뒤 후보를 기동했다. 실행 소스에 생성되던 Workflow ledger는 기존 AGCore 설정을 사용해 QA 데이터 경로에 두었으며, 이전 후보 기동에서 생성된 ledger에는 행이 없음을 확인했다. 제품 코드나 운영 Gateway는 변경하지 않았다.

B1 우선 3회, 잔여 Benchmark, H01–H12는 모두 미실행이다. GET 메타데이터 조회에서 HTTP 429는 발생하지 않았다. 기존 Live FAIL 및 H 미판정을 유지한다. 다음 착수에는 현재 계정을 유지한 채 승인 Bridge가 실제 upstream credential reference를 확인할 수 있어야 하며, 그 후 승인 후보 Bridge를 Pi QA에서 활성화하고 실행 identity를 다시 대조해야 한다.

[실행 artifact·Route·기동 거절 원시 증적](raw/attestation.json) · [독립 아카이브 해시](raw/expected-artifact-digests.json) · [QA 전용 배치 변경](raw/QA_DEPLOYMENT.txt) · [기동 로그](raw/QA_STARTUP_JOURNAL.txt)
