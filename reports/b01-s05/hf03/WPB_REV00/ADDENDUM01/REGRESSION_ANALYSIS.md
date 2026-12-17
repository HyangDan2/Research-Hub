# 신규 회귀 분석

비교 형상은 WP-A `9c0bad0`, WP-B `355fd58`, ADD01 `4522954`이다. 동일한 테스트 본문과 기준선을 사용했다.

| 테스트 ID | 355fd58 RED | 원인과 교정 |
| --- | --- | --- |
| `tests/test_r1_1_stage_a.py::test_qa_r1_07_and_08_hard_deadline_and_terminal_fence` | 내부 `terminal_status`가 `failed`로 바뀌어 assertion 실패 | Graph의 시간 만료 분류는 `timeout`, Run 상태는 `failed`로 복원했다. 제품 투영에는 권위 있는 Run 상태와 canonical outcome을 사용한다. |
| `tests/test_r2_integration_cp05.py::test_cp05_01_feature_flags_off_normal_chat_and_am06` | `AttributeError: 'NoneType' object has no attribute 'output_ceiling_tokens'` | 계약을 제공하지 않는 어댑터의 경로에서 기존 runtime-config 라우트 예산을 재사용한다. |
| `tests/test_r2_integration_cp05.py::test_hotfix07_managed_binding_persists_and_never_switches_workspace` | 같은 원인으로 일반 대화의 최종 상태가 `failed` | 같은 교정으로 Workspace 미지정 일반 대화가 다시 완료된다. |

집중 실행은 WP-A에서 3 passed / 2 teardown errors, WP-B에서 3 failed / 2 teardown errors, ADD01에서 3 passed / 2 teardown errors였다. 두 teardown 오류는 `app.tools.registry` 레거시 import로 WP-A에서도 재현됐다. 테스트 기대값이나 수집 규칙을 변경하지 않았다.

| 대상 | 비교 기준 | ADD01 | 신규 실패 |
| --- | --- | --- | ---: |
| AGCore | WP-A 고정 로그 76 F / 63 E | 1,263 passed / 76 F / 177 skipped / 63 E | 0 |
| FE | WP-A 55 failures | 213 passed / 55 failed | 0 |

AGCore는 실패와 오류를 각각 node ID로 비교했다. FE 원래 증적의 실패 목록에는 현재 실행의 실패명에 없는 라벨 1개가 있으며 새 실패명은 없었다. 두 목록을 증적에 모두 보존했다.

[WP-A 비교](raw/phase-a-wpa.txt) · [RED](raw/phase-a-red.txt) · [GREEN](raw/phase-a-green.txt) · [AGCore 전체 실패 ID 비교](REGRESSION_COMPARISON.tsv) · [FE 전체 실패명 비교](FE_REGRESSION_COMPARISON.tsv)
