# Research-Hub #13 Workflow 조회 회귀 증빙

- AGPilot0005 기준 `398bbf69fc0f4d5e40cd848345a68c52cfd732c5`
- AGPilot0005 후보 `3d8d3046490a564857fe902d5d6782874e956121`, 로컬 브랜치 `fix/research-hub-13-workflow-library`
- 구조 변경 범위는 Workflow 목록 조회 의존성이다. Runtime과 API가 기존 `app/library`의 카탈로그 조회·검증·요약을 사용한다. [#13 최종 수렴 의견](https://github.com/HyangDan2/Research-Hub/issues/13#issuecomment-7896415145)

| 검증 | 기준 | 후보 |
|---|---|---|
| 집중 회귀 | PASS 11/11 | PASS 11/11 |
| HTTP 응답 9개 및 Runtime 카탈로그 3개 비교 | PASS | PASS, 기준과 바이트 일치 |
| `test_r33_api.py` | FAIL, 수집 중 `WorkflowService` import 오류 | FAIL, 동일 오류 |
| 전체 회귀, 실모델, Beta UAT | NOT RUN | NOT RUN |

HTTP 및 Runtime 캡처는 모두 로컬 합성 fixture를 사용했다. 동일한 테스트로 목록·상세 요약, 워크스페이스별 접근 범위와 공용 카탈로그, 비활성·무효 표시, 검증 오류, checksum을 대조했다. 두 캡처의 SHA-256은 `e88d3d2ba31befb8fafd509452c9d0141b9e8f27fd0d3f827740b5af9901660d`이다.

- [기준 캡처](baseline.json) · [후보 캡처](candidate.json)
- [기준 JUnit](wp13-baseline.xml) · [후보 JUnit](wp13-candidate.xml) · [테스트 선택자](test-selectors.txt) · [기존 수집 오류](r33-collection-error.txt)

## 변경 파일

- `app/api/commands.py`
- `app/api/customizations.py`
- `app/api/library.py`
- `app/api/workflows_library.py`
- `app/library/runtime.py`
- `app/library/workflows.py`
- `app/workflow/omni_tools.py`
- `tests/test_b01_s05_uat_hf03.py`
- `tests/test_b01_s05_uat_hf03_close03.py`
