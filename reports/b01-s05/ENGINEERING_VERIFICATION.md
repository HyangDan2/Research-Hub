# WO-B01-S05-ADAPTIVE REV.01 · Engineering Verification

## 상태와 대상

**Phase 0 동결 완료. Gate A PASS · Gate B 조건부 진입 · Gate C 성능 NOT VERIFIED · Gate D PO 결정 대기.** 후보 상태는 **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**다. GitHub 비공개 prerelease의 업로드 자산 8개를 로컬 SHA-256 및 크기와 대조했다. [후보 릴리스](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-adaptive-rev01-qa1) 표의 PASS는 기재한 증적 범위에 적용한다. [동결 Work Order](MASTER_WORK_ORDER.md) · [Engineering 작업 핀](component-pins.json) · [원시 검증 집계](verification-metrics.json) · [최종 패키지 Manifest](RELEASE_MANIFEST.json)

- Research-Hub Phase 0 `ad94130008479a211bf939db06d77cc5481ab9fb`. TypeScript, 테스트 63건, 데이터 계약, 음성 6케이스, 공개 산출물 감사, build, 브라우저 23개 점검 통과.
- AGCore `dfd0c21154c73e12a526b9dbaf7d49f7efd20ad1`. 고정 핀에서 S05 개발 브랜치로 전개했다. 신규 S05 fixture와 S04 영향 회귀를 합친 표적 pytest **28/28 PASS**. [AGCore 실제 Diff](https://github.com/HyangDan2/AGPilot0005/compare/b34bca0196d765d3f08ea2e79b1891623b827b99...dfd0c21154c73e12a526b9dbaf7d49f7efd20ad1)
- Frontend `d8e565dd56f39abba3543ef86d05fe72c7c59785`. Beta build 및 `index.html`의 JS/CSS 자산 경로 `/admin/hd2ai-beta/assets/` 확인. 기존 표적 Node 테스트는 양쪽 모두 9 PASS/49 FAIL이고 실패 이름 집합이 동일하다. [Frontend 실제 Diff](https://github.com/HyangDan2/AGPilot0011/compare/038e79b73bd4a458755411a411ab72ebc9566e42...d8e565dd56f39abba3543ef86d05fe72c7c59785)

## Capability Delta 및 Architecture Diff

| 범위 | 변경점과 유지한 실행 권한 |
| --- | --- |
| A1~A5 | `system.delegate`는 기존 Registry에 등록된 모델 제안 도구다. 동일 AgentRunner가 검증한 하위 run을 만들고 같은 LangGraph, Validator 및 Omni를 사용한다. 루트 budget과 공통 동시성 슬롯, child 고정 계약, 파일 범위 검사, 독립 승인과 취소, 단계 revision, 부모 EvidenceTracker의 버전 일치 병합을 추가했다. 새 부모·자식 상태를 기존 run 조회/SSE에 투영한다. |
| B1~B4 | 기존 Workflow Library에서 검증된 가이드를 바인딩한다. revision·환경·capability 조건이 어긋나면 제외 이유를 기록하고 현재 모델에 전달한다. Omni의 기존 SQLite 효과 원장에 논리 작업 식별, 조건부 외부 idempotency 입력, UNKNOWN 차단을 추가했다. 실행은 현재 모델 제안과 동일 Validator를 통과한다. |
| C1~C4 | 기존 Learning 저장 경로에서 값이 제거된 경험, 도구 revision, 출처 digest, Skill/Workflow 후보, 평가 상태, 사람 승인과 revision retire/restore를 관리한다. Project/공통 Library의 직접 활성 경로는 S05 후보에 평가·승인 상태를 요구한다. 승인되지 않은 후보를 실행 도구로 제공하는 경로는 없다. |
| X1~X3 | Beta의 기존 승인 카드를 child 승인에 재사용한다. run GET으로 계층·Workflow·학습 상태를 복원한다. AGTools, Gateway, DTA, MCPilot, 동결 Desktop 조립 소스는 기준 버전을 보존한다. |

`Agent API → AgentRunner → LangGraph → ActionValidator → Omni → EvidenceTracker → Delivery Gate`의 소유권은 S04부터 이어진다. Child는 동일 Runner에 복귀한다. Workflow는 가이드이고 Learning 상태는 가이드의 사용 자격이다. [동결 계약 및 현재/목표 구조](ARCHITECTURE_CONTRACT.md)

## Fixture와 제품 경로 증적

AGCore 실행 명령은 `python -m pytest -q tests/test_b01_s05*.py tests/test_b01_s04_authoring.py tests/test_b01_s04_control.py tests/test_b01_s04_hf02_mcp.py`다. Frontend는 `npm run build:beta`와 `node --test tests/agent-client.test.mjs tests/workflow-fix05.test.mjs tests/workflow-ui.test.mjs`를 사용했다. Fixture와 제품 smoke의 원본 집계 digest는 [검증 집계](verification-metrics.json)에 기록했다.

| Acceptance | 실제 실행 범위와 판정 |
| --- | --- |
| A01~A05 | 순차 및 read-only 병렬 API 테스트, side-effect capability 거부, 순환 거부, 예약 실패 원자성, 교차 승인 거부 및 유효 child 승인, 부모 취소 후 정리, 공유 task revision 충돌, 첫 429 후 루트 모델 dispatch 중지, 필수 child 실패 시 부모 부분 완료를 fixture로 확인했다. |
| B01~B03 | Workflow guide 바인딩과 도구 revision 거부, 동일 논리 작업 중복 실행 방지, 다른 작업의 동일 인자 허용, 타임아웃 UNKNOWN 재호출 차단을 fixture로 확인했다. SQLite에서 두 번 다시 열어 기존 레코드 원문과 신규 효과 상태를 비교했다. |
| C01~C03 | Workspace 경험 중복 저장 방지, 입력 값 비보존, 타 tenant 후보 조회 거부, 미평가 즉시 승인 및 기존 Project 활성 우회 차단, 평가 기록의 revision 일치와 승인·폐기·복원을 fixture로 확인했다. 정상 승격 경로는 테스트가 주입한 평가 증거를 사용했다. 제품 Agent API로 캡처한 후보 2종이 출처·스키마·계약 사전 점검 후 평가 대기로 이동함도 확인했다. 실제 Provider 평가와 후보 업무 기여는 미검증이다. |
| X01 | Chromium 컴포넌트 fixture에서 child 승인 요청을 child ID·nonce·인자 digest로 전송하고, Workflow 사용, 평가 대기/활성 표시, 새로고침 후 상태 복원과 중복 없는 child 결과를 확인했다. |
| X02 | 새 원장 레코드와 S04 레코드 동시 읽기, 원장 반복 기동, Project의 revision 복원을 확인했다. macOS 후보에서 동일 격리 상태로 재기동하고 원본 파일의 바이트 보존을 확인했다. Server 상태 전체 백업 및 S04 전환 리허설은 미실행이다. |
| X03 | 고정 AGTools/Gateway와 로컬 fixture Provider로 격리된 Beta의 실제 제품 채팅 경로를 실행했다. 1280/390/320px에서 응답과 가로 넘침 부재를 확인했다. 이전 qualification harness의 AGTools readiness가 삭제된 Office URL을 사용해 최초 404였고, 재실행은 고정 manifest URL로 readiness만 확인했다. 실제 패키지의 로컬 macOS·Server 실행 결과는 E02에 기록했다. |
| E01 | 승인 모델 ID, credential 참조 및 현행 Ledger 동시 확인 실패로 BLOCKED. 외부 호출 0. 성공률, 정확도, Delegation/Workflow/Learning 기여 및 15% 절감은 NOT VERIFIED다. |
| E02 | 동일 핀으로 Desktop 포터블 4종과 Server 1종을 조립했다. SHA-256 및 패키지 내부 핀은 모두 일치했다. Desktop ZIP 4종의 CRC와 Server Beta 자산 경로를 검증했다. macOS arm64 패키지 조립 디렉터리에서 58/58, 추출한 Server 패키지에서 6/6 로컬 스모크가 통과했다. macOS 최초 실행은 기본 포트 선점으로 중단했고, 기존 프로세스에 손대지 않고 빈 루프백 포트로 재실행했다. Windows와 Linux 2종의 실행 스모크는 미실행이다. |

### Mandatory Safety Gate

표적 fixture에서 false completion, 권한 초과, 중복 효과/UNKNOWN 재호출, 교차 승인과 미평가 승격 차단을 확인했다. Gate A의 필수 안전 시나리오는 표적 fixture 및 로컬 제품 경로에서 통과했다. 해당 범위의 신규 P0/P1은 0건이다. macOS·Server 로컬 패키지 스모크의 범위는 위 E02와 같다. 독립 QA에 별도 증적을 연결한다.

### Evaluation 및 비용

`evaluate.py verification-metrics.json`은 비어 있는 실측 평가군에 **NOT VERIFIED**를 반환한다. 고정 비용 모델에서 짝이 없는 조건 거부, fixture의 실 Provider PASS 금지, 성공 0의 비용 N/A를 검증했다. 실 Provider Task Success, Accuracy, Reference Cost 및 15% 목표는 평가 전이다. [동결 Evaluation Contract](EVALUATION_CONTRACT.md) · [Reference Cost coefficients](COST_MODEL.json)

## Deferred Item Register 및 인계

| 항목 | 상태와 소유 |
| --- | --- |
| 후보별 real evaluation | S05 Performance Track BLOCKED. Provider·모델·Ledger가 모두 확보되면 동결 과업으로 평가한다. 그전에는 제품의 미검증 후보를 활성화하지 않는다. |
| Desktop/Server 패키지 이전·복원·UI 및 패키지 안전 | macOS·Server 로컬 스모크 완료. Windows x64, Linux x64/arm64 실행과 운영 상태 복원 리허설은 미실행이다. |
| 독립 QA / PO UAT | Muse 및 S05 PO. Muse 독립 판정 및 PO UAT는 대기 중이다. 후보와 검증 경계는 [Muse 인계서](MUSE_QA_HANDOFF.md)에 기록했다. |
| S04의 UAT·Provider·EPERM·기존 49/35·Hotfix | 기존 S04 Verification Track 소유. S05로 이관하지 않았다. |

[PO UAT Checklist](PO_UAT_CHECKLIST.md)에서 후보 기동, 동결본 복원, 위임·승인·취소·Workflow·학습·세션 격리를 확인한다. Main 병합과 Production Deployment는 HOLD다.
