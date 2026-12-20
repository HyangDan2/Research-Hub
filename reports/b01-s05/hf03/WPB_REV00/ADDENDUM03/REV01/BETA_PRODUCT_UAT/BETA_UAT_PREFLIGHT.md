# WP-B REV.01 HD2AI Beta 제품 UAT 착수 판정

**배포 파일 준비 완료 · Beta 전환 및 Live UAT HOLD.** QA Bridge의 identity는 이번 제품 경로의 조건으로 사용하지 않았다. Beta 자체의 모델 호출 경로가 30 RPM을 유지하는지 조사했다.

| 항목 | 확인 결과 |
| --- | --- |
| WP-B 후보 | AGCore 2368d38을 Pi의 Beta용 별도 릴리스 디렉터리에 준비하고 파일 소스 트리 해시가 승인 아카이브와 일치함을 확인했다. 제품 요청은 아직 이 후보에 연결하지 않았다. |
| 활성 Beta 실행 형상 | Beta의 AGCore API는 기존 관리자·Beta 공유 AGCore 9c0bad0을 사용한다. 해당 프로세스를 교체하면 관리자 제품에도 영향이 간다. Public AGCore는 별도 프로세스다. |
| 실제 제품 입구 | 맥미니 Chrome의 기존 로그인된 HD2AI Beta 화면과 QA Workspace를 읽기 전용으로 확인했다. 권한·SSO 테스트는 수행하지 않았다. |
| 현재 Gateway 연결 | 현재 제품 route hd2ai-beta의 인증된 GET /limits HTTP 200. Route v6, Gateway revision 182, 모델 표시 nvidia/nemotron-3.5-super-vl-120b-a12b였다. 사용자 계정, 모델 설정 및 Gateway 연결을 변경하지 않았다. |
| 30 RPM | 활성 제품 Gateway의 정책 제한 항목은 concurrency, timeout_seconds와 keep_alive다. Beta /limits에 RPM 또는 최소 호출 간격이 없다. Pi에서 확인 가능한 30 RPM 설정은 별도 QA Bridge에만 있으며, 현 제품 route의 Agent·내부 요약 호출에는 적용되지 않는다. 외부 NVIDIA 계정에 걸린 실제 RPM은 확인하지 못했다. |
| 영향 범위 | Admin/Beta AGCore, Public AGCore, Beta AGTools, 공유 Gateway, 기존 QA Bridge, Nginx의 실행 PID가 모두 동일했다. 활성 라우팅과 Public·Production 백엔드를 변경하지 않았다. |

브라우저에서 Run 제출 속도를 제한해도 한 Run 내부의 여러 모델 디스패치에는 그 간격이 적용되지 않는다. 게이트를 유지하기 위해 이번에는 B1을 시작하지 않았다. 실제 모델 요청, 사용 토큰 및 UAT Trace는 모두 미발생이다. B1–B6와 H01–H12는 미실행이며 이전 Live 판정을 유지한다.

Beta 착수에는 현재 NVIDIA 계정의 30 RPM을 제품 호출 전체에 적용하는 경계, 또는 그 계정에 동일 제한이 적용된다는 확인 가능한 증적이 필요하다. Beta 전환은 Public·Production 및 관리자 공유 런타임을 바꾸지 않는 방식으로 해야 한다. 별도 QA Bridge 구축·교정은 수행하지 않았다.

[읽기 전용 메타데이터 및 후보 아카이브 원시 증적](raw/BETA_DEPLOYMENT_PREFLIGHT.json)
