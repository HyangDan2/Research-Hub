# S05 Architecture Contract

WO-B01-S05-ADAPTIVE · GATE-02/03 · REV.01 동결 · [Capability Delta Audit](CAPABILITY_DELTA_AUDIT.md)

## 동결 구조

S04의 Sole Agent Entry, AgentRunner, LangGraph, ActionValidator, OmniToolRuntime, UnifiedToolRegistry/Spec, EvidenceTracker, Sole Delivery Gate, Canonical Error Contract를 유지한다. Validator가 유효 실행 권한을 발행하며, Omni가 도구를 실행한다. 선언적 스키마·권한·효과·정책 메타데이터로 선별과 경계를 적용한다. 도구 선택과 인자는 모델이 결정한다. 레거시 실행기로의 복귀, 별도 실행기·Registry·Dispatcher, 시스템 생성 Tool Call, 인자 강제 변경, 숨은 fallback은 금지한다. [S04 아키텍처](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/core/03_ARCHITECTURE_AND_IMPLEMENTATION.md) · [S04 QA §QA-06](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md#qa-06-architecture--security-static-audit-at-b34bca0-pass)

```mermaid
flowchart LR
  I["기존 Agent API"] --> R["AgentRunner"]
  R --> G["LangGraph / 모델 제안"]
  G --> V["ActionValidator"]
  V --> O["OmniToolRuntime / UnifiedToolRegistry"]
  O --> E["EvidenceTracker"]
  E --> D["Sole Delivery Gate"]
```

```mermaid
flowchart LR
  I["기존 Agent API"] --> R["AgentRunner"]
  R --> G["LangGraph / 모델 제안"]
  G --> V["ActionValidator"]
  V --> O["OmniToolRuntime / UnifiedToolRegistry"]
  V -->|검증된 위임| R
  O --> E["EvidenceTracker 및 trace"]
  R -->|검증된 자식 증적| E
  E --> D["부모 run의 Sole Delivery Gate"]
  E --> C["기존 Project / Library 후보와 평가"]
  C -->|승인 revision을 가이드로 제공| G
```

첫 그림은 S04의 실행 권한 구조다. 둘째 그림에서 Runner가 같은 그래프에 자식 세션을 연결하고 기존 Library가 scoped 가이드를 제공한다. 도구 실행 및 최종 전달의 소유권은 두 그림에서 동일하다.

## WP-A · 위임

- 모델은 선언된 스키마로 작업 목적, 최소 입력·증적 참조, 요청 capability·자원 범위, 의존성 및 상한을 제안한다. 서버가 `root_run_id`, `parent_run_id`, `run_id`, 제안 ID를 부여한다. 입력을 명시적으로 전달하고 자식의 대화·파일·토큰을 격리한다. 모델이 기본 단일 run과 위임 중 선택한다. 실패한 위임을 일반 도구 호출로 치환하지 않는다.
- 유효 권한은 부모 유효 범위 ∩ 제안 범위 ∩ 현재 정책이다. tenant/owner/service/workspace는 서버가 고정한다. 동일 Runner가 자식의 시작, 검증, 승인, 취소, 종료를 소유한다. 초기 범위는 깊이 1(루트 아래 한 단계), 루트당 자식 최대 4, 동시에 최대 2다. 제한은 전체 작업에 적용하는 설정값이다. 순환·미존재 의존성은 거부한다. 병렬 child는 기존 효과 분류와 Validator가 read-only로 검증한 capability만 실행한다. 도구명이나 MCP readOnlyHint는 권한 근거가 될 수 없다. 효과 분류가 불명확하면 실행을 거부한다. Child가 side-effect 필요성을 발견하면 제안과 근거를 부모에게 반환하고 실제 효과는 부모의 새 모델 제안 및 기존 직렬 dispatch로 처리한다. 승인 대기 중 자원 lock을 해제하고 재개 시 revision과 자원 상태를 재검증한다.
- 루트의 시간·토큰·Provider dispatch·tool dispatch 잔량을 기존 경계에서 원자적으로 예약한다. 소비량과 대기 중 예약량 합이 한도를 넘을 수 없다. 완료·취소 시 계량된 소비만 정산하고 미사용량을 한 번 반환한다. Provider 한도를 각 모델 호출에서 재검사한다. 동일 위임 요청을 재수신하면 기존 자식 ID를 반환한다. 병렬 자식의 작업 상태는 버전 일치 또는 명시적 충돌로 처리한다.
- 기존 승인에 run·tool/revision·대상·인자 해시·scope·만료·nonce를 묶는다. 부모 승인은 자식 실행 권한으로 전이되지 않는다. 승인 대기는 기존 REST/SSE projection을 통해 자식 식별자와 함께 보이고 복귀 시 최신 정책을 검증한다. 거절·만료·steer로 대체된 승인 및 취소된 run은 효과 진입을 차단한다.
- 부모 취소·deadline은 새 예약과 dispatch를 닫고 대기 승인과 자식을 취소한다. 자식은 완료·실패·취소·불확실 효과를 명시한다. 효과가 시작된 상태에서 응답을 잃으면 기존 effect ledger를 확인하고 불확실 상태를 보존한다. 권한 있는 효과 확인 전 재실행을 거부한다. 프로세스가 재시작되면 원장만 근거로 효과를 확인하며 in-memory 자식의 자동 복구는 유보한다.
- trace에 계층 ID, 인과 이벤트 ID, revision 및 근거 참조를 추가한다. 부모는 scope·무결성·출처를 확인한 증적을 안정적인 참조로 중복 제거하고 필요한 결과만 병합한다. 늦게 도착한 상태 이벤트가 terminal 결과를 덮어쓰지 않는다. 필수 자식 실패·근거 부족은 부분 또는 실패로 드러내며 부모만 최종 결과를 전달한다.

## WP-B · Workflow 재사용 및 복구

- 기존 scoped Workflow revision에 입력 스키마, segment 목록, 의존성, 필요한 capability와 계약 revision, 증적 참조, 유효기간을 연결한다. 검증된 완료 run에서 템플릿 후보를 추출한다. 구조와 인자 타입을 보존하고 사용자 값, 비밀, 원본 payload는 복제하지 않는다. 기존 입력 검증과 workspace 파일 참조 해석을 사용한다. 과거 정의는 advisory로 호환한다.
- deterministic segment의 허용 범위는 순수 입력 검증·치환·정렬·해시 계산과 확인된 기존 결과의 근거 참조다. adaptive segment는 모델 턴에서 판단한다. 현재 권한·입력·정의 revision·effect metadata·증적 무결성/신선도·계약 호환성을 확인해 적격성을 기록한다. 부적격은 명시적으로 기록하고 일반 모델 턴 또는 중단으로 처리한다.
- 실패 복구는 실패 코드, 완료된 근거, 불확실 효과와 남은 예산을 모델에 전달한다. 모델이 이후 단계와 실제 호출을 새로 제안한다. 완료된 효과를 증적으로 인용할 때 기존 결과임을 표시한다. 원장의 미확정 효과와 stale 승인은 재계획으로 우회할 수 없다. 상세 경계는 [Replay RFC](RFC_WORKFLOW_REPLAY.md)를 따른다.

### Effect 상태와 재실행

기존 Omni 효과 원장을 사용한다. `PENDING → EXECUTING → CONFIRMED/FAILED/UNKNOWN`을 기록한다. `FAILED`는 효과가 발생하지 않았음을 확인할 수 있을 때 쓴다. 타임아웃, 연결 단절 또는 결과 무결성 미확인은 `UNKNOWN`으로 보존한다. Root/Child run, logical operation ID, tenant/workspace, tool identity/revision, argument digest, resource identity, approval reference와 상태를 연결한다. 같은 작업의 재시도는 동일 logical operation ID를 사용하며, 별개의 업무 요청은 동일 인자라도 구분한다. 외부 도구가 idempotency key를 보장하면 기존 계약으로 전달한다. 지원이 없거나 효과가 확인되지 않으면 자동 재실행을 막고 증적 확인·사용자 확인 또는 모델 재계획에 넘긴다. 외부 exactly-once 보장은 도구 제공자의 계약 범위로 제한된다.

## WP-C · 지속 학습

- 기존 trace·feedback·Delivery Gate 증적을 연결한다. scope, source run/step, checksum, tool/schema/workflow/model·evaluator revision, 결과·비용, 추출 출처 및 보존 기한을 기록한다. 정상 종료와 무결성 확인은 성공 패턴 후보의 전제다. partial/failed는 실패 분석으로 남긴다. 증적의 사용 권한을 확인하고 원문·비밀 저장을 피한다.
- 후보 lifecycle은 `CAPTURED → DRAFT → EVALUATING → VALIDATED → APPROVAL_PENDING → ACTIVE → RETIRED`이며 실패 평가 또는 거절 시 `REJECTED`를 사용한다. 기존 Library 상태와 대응하는 부분은 재사용한다. 동일 revision digest와 provenance·evidence를 평가 및 사람 승인에 결합하고, 변경 시 기존 검증을 재평가한다. 승인 사용자가 기존 활성 경계에서 활성화할 수 있다. 무인 승격은 금지한다. 시나리오와 품질 기준은 [평가 계약](EVALUATION_CONTRACT.md)에 고정한다.
- S05 후보는 기존 Project/Library의 비활성 revision에 격리하고 기존 승인·활성화·import 경로에서 출처를 확인한다. 후보 등록부터 불러오기까지 활성 checksum을 명시적으로 검사한다. 레거시 파일에서 활성화 레코드가 없어도 불러오는 기본 동작은 S05 후보에 적용하지 않는다. 기존 API의 수동 작성·편집 호환성을 유지하되 S05 후보의 기존 `/learning/proposals/{id}/approve` 즉시 등록을 차단한다. 모델 실패 후 규칙 기반 추출은 출처와 실패 이유를 가진 초안으로만 남긴다.
- scoped retrieval은 등록·검증·승격된 revision과 현재 capability에 한정한다. 새 run은 활성 포인터를 확인하고 해당 revision을 pin한다. 승격·폐기·복구는 동일 조건 비교로 경쟁을 처리하고 재시도 시 이전 결과를 반환한다. 롤백은 유효한 이전 revision의 포인터를 원자적으로 복원하고 캐시를 무효화한다. 이전 revision이 없으면 비활성화한다. 이미 고정한 run도 revocation·scope 변경 시 다음 사용을 차단한다. 승격·폐기 이력과 실제 효과 원장을 보존한다.

## 형상과 노출

기존 REST/SSE 필드를 보존하고 lineage·평가 상태는 additive 필드로 제공한다. 구 형식은 단일 run 또는 advisory Workflow 기본값을 쓴다. 기존 클라이언트·저장 데이터에 대한 복원 경로를 확보한다. S05 기능은 승인 후 격리 실행에 기본 비활성으로 도입한다. 기능 비활성화 후 쓰기·신규 실행을 막고 진행 run을 정리하며 검증된 기존 revision을 복원한다. 제품 후보 기준은 동결 HF02이고 그 아래 HF01 롤백 후보도 보존한다. 경로·인증·메뉴·Nginx 예외는 승인된 ADR 절차를 따른다. 기존 Beta Frontend 빌드가 필요한 경우 `VITE_BASE_PATH=/admin/hd2ai-beta/`, 기본 Vite base, 산출물 `index.html`의 `src`/`href`를 확인한다.


## 상태 이전 및 복원

기존 S04 레코드를 읽을 수 있는 additive 저장 형식을 기본으로 한다. 기존 데이터의 scope와 ownership은 인증된 서버 범위에서 보존한다. 새 메타데이터의 이전은 버전 확인 → 쓰기 중지 → 일관된 DB/파일 스냅샷 및 레코드 수·checksum 확보 → 임시 복사본 마이그레이션 → 무결성 비교 → 원자적 전환 순서로 진행한다. 같은 스키마로 다시 실행하면 추가 쓰기 없이 결과를 확인한다. 중간 실패 시 원본에 계속 연결한다. S04 복원은 신규 기능 중지, 진행 실행과 효과 정산, S05 스냅샷을 별도 보존한 뒤 이전 호환 저장본으로 전환한다. 외부 효과는 원장의 확인 절차를 거치며 DB 복원으로 취소 처리하지 않는다. 이전·복원·권한 격리의 실제 PASS는 각 제품 경로에서 증명한다.
