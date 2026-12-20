# WP-B Beta 제품 UAT

**Beta 전환 완료 · Live UAT 대기**

- 기존 Beta AGCore `9c0bad0`에서 승인 후보 `2368d38e9f44a10c06eef9d3d2c701350448db5c`로 전환했다. 서비스의 실행 디렉터리와 승인 소스 트리 SHA-256을 대조했다. Health에서 Gateway 연결을 확인했다.
- 기존 저장소를 같은 경로에서 사용한다. 전환 직전 Beta 서비스를 정지한 상태에서 저장 데이터를 백업했고, 백업 SQLite 8개에 대해 `quick_check`가 통과했다. 이전 릴리스와 기존 systemd 드롭인도 보존했다. 추가한 드롭인은 Beta AGCore의 실행 디렉터리만 지정한다.
- Public AGCore, Gateway, Beta AGTools, Nginx의 PID를 전환 전후 대조했다. 기존 NVIDIA 연결을 사용하도록 구성된 환경을 유지했다.
- Mac mini Chrome에 열려 있던 Beta 화면에서 워크스페이스 선택 오류가 발생했고 새로고침하면 기존 Chrome 세션이 로그인 페이지로 이동한다. 같은 Beta 세션을 복구한 뒤 B1부터 진행한다.
- B1은 독립 3회 각각 80/80, 누적 입력 161K 이하, 허위 완료 0건으로 판정한다. B1 통과 후 잔여 검증과 H01–H12를 진행한다. 현 시점 작업 성공률, 사용량, 사실 정확도, Coverage 및 429 발생 여부는 미측정이다.

## 증적

- [실행 형상과 스냅샷 검사](raw/activation.txt)
- [Chrome 제품 경로 관측](raw/browser-ingress.txt)
- [기록 시각 UTC](raw/recorded-at-utc.txt)
