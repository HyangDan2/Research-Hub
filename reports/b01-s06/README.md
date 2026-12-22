# WO-HDAI-B01-S06-001 원본 증적 (RC1)

구현자 자체 검증이며 독립 QA가 아닙니다. 모델은 모두 Mock/스텁 기준입니다. 보고: https://github.com/HyangDan2/Research-Hub/issues/16

후보: AGPilot0005 `5097ace2084cb128fbffc03feb2c3e431703bd93`, AGPilot0011 `4c23f986078a2d06fea1ec683a31376904aa0fd8`, AGPilot0017 `f3403bc5f59ef693f14fd262c397ffc9ee23a615`

| 폴더 | 내용 |
|---|---|
| `tests/` | AGCore와 MCP 테스트 로그·JUnit. `base` = 비교 기준선, `p0`/`pa`/`pb` = Phase 0/A/B |
| `gates/` | 브라우저 Gate A·B 출력. `_rc` = 압축을 푼 RC1 설치본에서 실행 |
| `screenshots/` | 화면 캡처. `a_*` 탐색기, `b_*` MCP, `deny_*` 거부 표시, `gate0` Phase 0, `reg` 스텁 모델 지정 |
| `build/` | RC1 조립·패키징 로그와 요약 |
| `smoke-rollback/` | 제품 스모크(S06 RC1, S05 최종)와 S05↔S06 데이터 호환 확인 |
| `scripts/` | 위 결과를 만든 스크립트와 스텁 모델 |

읽을 때 주의할 점:

- `smoke-rollback/`은 #16 보고 뒤 로그를 남기려고 2026-12-22에 다시 실행한 것입니다. 결과는 보고한 것과 같습니다(두 패키지 모두 42/50에서 오류로 중단, 같은 8개 실패).
- `a_*`, `b_*` 캡처는 실행할 때마다 덮어써서 마지막 실행(RC1 설치본) 것만 남아 있습니다.
- `home_run.py`(UAT 가이드와 같은 폴더 배치 확인)는 출력 로그를 저장하지 않아 스크립트만 있습니다. RC1 확정 뒤 HDAI 테스트 63개 통과 결과도 원본 파일이 없습니다.
- 사용자 이름은 `USER`, 컴퓨터 이름은 `HOST`로 가렸습니다. 그 밖의 내용은 바꾸지 않았습니다. 로그의 `secret`·`sk-…` 값은 테스트용 가짜 값입니다.
- FE·HDAI 테스트 로그는 비공개 저장소의 코드 일부를 담고 있어 AGPilot0017의 `evidence/b01-s06-rc1` 브랜치에 있습니다.
