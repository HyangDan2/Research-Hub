# WO-HDAI-B01-S06-001 REV.01 원본 증적 (RC2)

구현자 자체 검증이며 독립 QA가 아닙니다. 모델은 모두 Mock/스텁 기준입니다. 보고: https://github.com/HyangDan2/Research-Hub/issues/16

| 저장소 | RC1 | RC2 |
|---|---|---|
| AGPilot0005 | `5097ace2084cb128fbffc03feb2c3e431703bd93` | `a829bcad10a9571ca3d3a665f15dc0c8cf5cb5ea` |
| AGPilot0011 | `4c23f986078a2d06fea1ec683a31376904aa0fd8` | `24c285bc27ba5d74c9a4078c7e6dae67878dc8d9` |
| AGPilot0017 | `f3403bc5f59ef693f14fd262c397ffc9ee23a615` | `0dbb068d0e3eaa94650d6424921f929ad1993c8e` |

| 폴더 | 내용 |
|---|---|
| `red/` | 새 테스트를 **RC1 코드에서** 실행해 실패한 출력 |
| `green/` | RC2 코드의 S06 테스트 전체(`s06_tests_rc2`), AGCore 회귀(`agcore_rc2`), MCP 회귀(`mcp_rc2`) |
| `gates/` | 압축을 푼 macOS RC2 패키지에서 실행: 교정 항목 `gate_rc2`, Gate A·B, UAT 가이드 배치(`home_uat`), 샘플 OFF(`home_formal`), 되돌리기, 스모크 |
| `build/` | 조립·패키징 로그, DTA 후손 확인, 내려받은 Release 파일 대조(`asset_compare.log`) |
| `scripts/` | 위 결과를 만든 스크립트와 스텁 모델 |
| `screenshots/` | F-02 경고, MCP 승인, 파일 열기, 버전 불일치 |

읽을 때 주의할 점:

- `red/f03_red.log`의 실패 중 제품 동작의 실패는 413(50 MiB 제한)입니다. `downloads`, `open_download`, `download` 이름이 없다는 오류는 새 코드가 RC1에 없어서 난 것입니다. `red/f02_f05_f07_red.log`의 `last_writes`도 같습니다.
- AGCore 회귀의 실패 54건과 오류 47건은 RC1 기준선과 같은 항목입니다(새 실패 0). 통과로 치지 않습니다. `mcp_rc2`는 MCP 관련 파일만 골라 돌린 부분 실행입니다.
- `smoke_rc2.log`는 42/50에서 멈춥니다. S05 최종, RC1과 같은 8개 항목이며 통과가 아닙니다.
- `gate_rc2.py`는 통과할 때까지 네 번 다시 돌렸고 마지막 출력만 있습니다. 앞선 실패는 모두 스크립트 쪽 원인이었습니다(스텁 모델 미등록, 승인 단계 누락, 앞 실행이 남긴 폴더 연결, 도구가 제공되지 않을 때의 종료 상태를 너무 좁게 기대).
- 사용자 이름은 `USER`, 컴퓨터 이름은 `HOST`로 가렸습니다. 로그의 `sk-…` 값은 테스트용 가짜 값입니다.
- FE·HDAI 테스트 출력은 비공개 AGPilot0017의 `evidence/b01-s06-rc2` 브랜치에 있습니다.
