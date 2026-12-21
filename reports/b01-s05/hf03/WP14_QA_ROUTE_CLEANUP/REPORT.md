# Research-Hub #14 QA 우회 경로 정리

- 코드 기준 `1038caead5e0b247bd3bc66a4eab664fe857c51c`. 정리 후보 [`b675841be2bdba7be18e7d150f95130cbe796394`](https://github.com/HyangDan2/AGPilot0005/commit/b675841be2bdba7be18e7d150f95130cbe796394), 별도 브랜치 `fix/research-hub-14-retire-qa-bypass`.
- Pi QA의 기존 별도 런처를 호출하는 실행기 8개와 문서의 10개 참조를 정리했다. 과거 결과와 합성 픽스처는 보존했다. 제거한 실행기의 원본과 내장 합성 데이터는 기준 Git 트리에 있다. [변경 목록](changed-files.txt) · [기준 실행기 원본](https://github.com/HyangDan2/AGPilot0005/tree/1038caead5e0b247bd3bc66a4eab664fe857c51c/tests/uat_live)
- 제품 Runtime, Registry, 인증·승인·권한, Beta, 운영 서비스, #10 브랜치에는 #14 변경을 적용하지 않았다. #10에서 독립적으로 전진한 `6ebc7fb`에도 정리 패치가 적용 가능한지만 임시 인덱스로 확인했다.

## 12개 판정

| 항목 | 판정 | 위치·호출자·현재 사용 여부·근거 |
|---|---|---|
| 1. QA Gateway Bridge | **차단 / 설치분 유지** | AGCore의 직접 우회 진입점 `tests/uat_live/run_pi_uat.py`와 7개 호출 실행기를 제거. Server-HQ `services/hd2ai-beta-qa/deploy/qa-gateway/`와 Pi의 Bridge socket·service는 유지했다. 별도 QA의 `hd2ai-beta-qa-upstreams.service`가 그 소켓을 요구하고 두 서비스가 활성이다. 제품 Beta의 AGCore와 Nginx ingress에서 이 Bridge 의존성은 확인되지 않았다. 이 경로는 제품 Live 증빙에서 제외. |
| 2. 복제 preset/testbench·drop-in | **제거 / 설치분 유지** | 제거한 실행기가 별도 루프백 AGCore·AGTools와 전용 설정을 만들던 경로 및 R34 문서의 systemd 임시 Live 실행 지침을 삭제했다. Pi에서 QA upstream 및 Bridge drop-in이 여전히 로딩된다. 합성 회귀용 Server-HQ `fixtures/run_upstreams.py`는 독자 프로필·한도를 생성하므로 제품 한도 측정에서 제외하고 유지. 목적이나 소유자가 확인되지 않은 복제본은 미검증으로 남겼다. 아래 설치분 목록 참조. |
| 3. 오프라인 결정적 대체 | **유지 / 승격 차단** | `tests/test_wpb_stage*` 및 기존 회귀를 유지. 기준·후보 수집은 양쪽 1,581개 동일 노드, 같은 35개 파일에서 수집 실패. 이 파일은 **NOT RUN**이며 전체 회귀는 **NOT RUN**. 레거시 import와 수집 오류 교정은 QA 우회 자산 정리 범위 밖이다. |
| 4. 부품 직접 호출 완료 주장 | **차단** | 부품 호출의 PASS는 해당 회귀 범위에 한정. B1 완료는 Chrome 제품 Run의 저장 답변과 종료 Trace로 판정한다. #10의 `run-da6897eefdcc46f2`는 요약 Job 연결을 확인했고 Run은 FAIL이다. |
| 5. Mock/fixture | **유지 / 승격 차단** | `app/gateway/client.py`의 구조화 mock provider/model 표기와 `require_real` 검사, `app/gateway/direct.py`의 mock 분기 및 `app/adapters/document.py`의 합성 어댑터는 유지. Pi 제품 AGCore의 `AGCORE_ALLOW_MOCK_FALLBACK=false`를 읽기 전용 확인했다. 제품 Live 증빙은 mock 여부와 실제 Provider usage를 기록한다. Provider 실행을 확인할 수 없는 기록도 Live PASS에서 제외. |
| 6. 미푸시 후보 | **차단** | 제품 PASS 판정에는 원격 후보 SHA와 실행 SHA 일치 기록을 요구한다고 검증 가이드에 명시. 정리 커밋은 원격에 push했고 Beta 적용 및 제품 Live 결과는 NOT RUN. |
| 7. G1 도구 미노출 | **#10 이관** | `app/tools/policy.py`의 노출과 `app/runtime/graph.py`의 계약 요구를 유지. #10 `1038cae` B1 기록에서 두 도구의 Beta 프로필 반영과 `task_contract_required` 및 `system.task_plan_update` 실제 호출이 보고됐다. 현재 #14 변경 없음. |
| 8. raw read / receipt 증거 | **#10 이관** | #10 `45a5659` 노트 선행 offload, `59d6cbb` 실제 Run 연결, `1038cae` B1 Trace의 근거 노트 80/80 및 저장 답변 0/80을 분리 기록. #10 원격 `6ebc7fb` 후속 완료 처리, 새 Live 결과는 여기서 판정하지 않았다. |
| 9. adaptive_reading 중첩 추론 | **#10 이관** | `app/runtime/graph.py`와 `app/runtime/langgraph_r1.py`의 #10 Runtime Job 경로 `59d6cbb`. 기존 B1에서 Job 승격이 관측됐다. raw/targeted 등 남은 경로의 전수 증명은 이 작업 범위 밖이다. |
| 10. finish_reason | **#10 이관** | [`44f43a4`](https://github.com/HyangDan2/AGPilot0005/commit/44f43a4c7a594ba24386217a665ddd78b06d4682)의 `app/gateway/direct.py` 및 `app/schemas/gateway.py`에서 결측 처리 교정을 확인. #14에서는 코드 변경 없이 기존 모델 완료 집중 회귀를 실행했다. |
| 11. shell identity / 직접 Registry 실행 | **검사된 범위 유지 / 추가 확인 필요** | 제품 Nginx가 기존 서비스 scope를 설정하며 AGCore 인증과 Runtime scope를 사용한다. 기준 AGCore `app/`의 `registry.execute()` 직접 호출은 `app/workflow/omni_tools.py`의 Runtime 내부 1곳으로 확인했고 기존 검증과 호출자 권한을 유지한다. 이번에 삭제한 Pi shell runner의 별도 실행 경로는 폐기했다. 다른 저장소·서버의 전체 호출자와 실제 권한 경계 재시험은 NOT RUN이며 우회 부재를 전수 단정하지 않는다. |
| 12. env 이중 경로 / 예약 결정 상태 | **#10 이관 / 현행 유지** | `app/runtime/policy/ag_policy.py`의 예약 enum 및 `AGCORE_ACTION_POLICY_ENABLED` / `AGCORE_ADAPTIVE_EVIDENCE_POLICY_ENABLED` 사용 지점을 확인했다. 읽기 전용 점검 당시 제품 Beta 환경에서 둘 다 미설정. `admin-full` 전체 서비스별 활성 환경까지 확인하지 않아 삭제·영향 판정을 보류했다. 프로필·제품 코드 변경 없음. |

## 본루트와 설치분 보존

- 제품 ingress는 Chrome `/admin/hd2ai-beta/` → Nginx의 Beta AGCore 경로 → AGCore `127.0.0.1:8200` → Gateway 기본 소켓 `/run/hd2lab-ai-gateway/api.sock`, route `hd2ai-beta`로 확인했다. #14 작업 중 읽기 전용 재점검 시 #10의 `6ebc7fb` 디렉터리가 실행 중이었다. 이전 Run의 실제 SHA는 `1038cae`로 분리했다. 설정 파일에서 읽은 제품 Run 제한 600초와 QA Bridge의 30 RPM을 서로 다른 경로의 값으로 기록한다.
- QA 설치분은 `/etc/systemd/system/hd2ai-beta-qa-gateway-bridge.{socket,service}`, 해당 `.service.d/`의 `97-wpb-add02-pacing.conf`·`98-wpb-add02-stream-cleanup.conf`를 포함한 활성 drop-in, `hd2ai-beta-qa-upstreams.service.d/zz-wpb-*.conf`, `/opt/hd2ai-beta-qa/runtime-staging/source-staging/qa-code-wpb-*` 및 `/var/tmp/wpb-*`에 있다. QA adapter는 점검 당시 비활성이나 upstream과 Bridge는 활성이다. 설치분을 정리하면 해당 QA upstream · 재시작 · 과거 증빙 재현에 영향이 있을 수 있다. 활성 의존성이 있고 운영 변경 승인이 없어 보존했다. 확인하지 못한 preset 파일은 폐기 완료에 포함하지 않았다.
- 저장소 정리 복구 기준은 정리 커밋의 부모 `1038cae` 또는 승인된 대상에서 정리 커밋을 되돌리는 것이다. 운영 변경은 하지 않았으므로 운영 복원 작업은 없었다. 추후 설치분 정리는 PO 승인과 현재 unit/drop-in 및 릴리스·증빙 백업을 전제로 QA 의존성을 재확인하고, 복구 시 해당 QA 서비스만 기존 형상으로 되돌린다.
- **제품 Live 참조**. [#10 Chrome B1 1회차 보고](https://github.com/HyangDan2/Research-Hub/issues/10#issuecomment-7901114557)와 [기존 Run의 읽기 전용 Trace 집계](product-trace-metadata.json)를 대조했다. 600초 제한, 539.9초 종료, Run FAIL, 0/80 저장, 허위 완료 0 및 429 0으로 보고됐다. NVIDIA 및 Gemini fallback 1회가 보고됐으며 저장 Trace에서 Provider 라벨 일부가 마스킹되어 전체 호출의 mock 상태는 이 내보내기로 확정하지 않는다. #14 후보의 제품 Live는 **NOT RUN**, WP-B **REJECTED / QA4 HOLD** 유지. #10의 Live에 새 선행 조건을 두지 않았다.

## 검증

- **PASS** 집중 오프라인 28/28 (Task Contract/계측, 요약 Job·offload, 모델 완료 계약). [JUnit](focused.xml) · [로그](focused.log)
- **PASS** 정리한 실행기 8개와 해당 실행 참조가 Git 후보에 없으며 `app/`, 정상 pytest, `tests/bench` 및 독립 fixture 변경이 없음을 확인했다.
- **FAIL/NOT RUN** 기준·후보 전수 수집은 동일 35개 파일에서 오류. 미수집 테스트 및 전체 회귀 NOT RUN. [수집 대조와 파일 목록](collection-summary.txt)
- **NOT RUN** 새 실모델 호출, 후보 Beta 적용, 설치물 변경, 전체 서버 권한 검증. 기존 Trace와 읽기 전용 제품 경로 점검만 인용했다.
