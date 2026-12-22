# WO-HDAI-B01-S06-FINAL-001 원본 증적

구현자 자체 검증이며 독립 QA가 아닙니다. 모델은 모두 Mock/스텁 기준입니다. 보고: https://github.com/HyangDan2/Research-Hub/issues/18

후보: AGPilot0017 `0e5818fdf292afa9f6ae5afa5df0253fb394ee9c`, AGPilot0005 `35c273868994def7d8c7d1460a5e78084a5e4b85`, AGPilot0011 `ccf59a3b54aa0141566eb34284bd08118d5d4bd8`

| 위치 | 내용 |
|---|---|
| `S06-FINAL-VERDICT.md` | 항목별 판정 |
| `final_mac/` | 최종 macOS 패키지를 풀어 실행한 결과 |
| `native/` | macOS Native 창 시험. `*_lock` = 최종 구성, `ipc_rc2_before` = RC2에서 모든 명령이 거절된 기록 |
| `red/` | 고치기 전 재현 기록 |
| `tests/` | AGCore 전체 테스트(후보와 RC2 기준), AGTools 집중 테스트, 조립·패키징, 재다운로드 대조 |
| `scripts/` | 위 결과를 만든 스크립트와 스텁 모델 |

읽을 때 주의할 점:

- `final_mac/tools_sweep.log`의 FAIL 5건은 예상한 거절입니다(Vision 모델 없음 3, 없는 시트 1, 없는 파일 1).
- `red/gate_rc2_first_run_leftover_process.log`의 F-01 FAIL은 제품 실패가 아닙니다. 앞서 띄운 Native 시험 앱이 남아 있어 그 자식 프로세스가 잡혔습니다. 그 앱을 끄고 깨끗한 상태에서 다시 실행한 것이 `final_mac/`입니다. 첫 실행에서는 `formats`, `tgt`, `gate_b`도 시험 자료 누락과 스크립트의 개발 폴더 경로 때문에 실패했습니다.
- `native/share.log`와 `native/lan.log`는 최종 고정 전에 실행했습니다. 그 뒤 해당 코드는 바뀌지 않았습니다.
- 사용자 이름은 `USER`, 컴퓨터 이름은 `HOST`로 가렸습니다.
- FE와 HDAI 테스트 로그는 비공개 저장소의 코드 일부를 담고 있어 AGPilot0017의 `evidence/b01-s06-final` 브랜치에 있습니다.
