# WO-B01-S05-ADAPTIVE REV.01 · Evaluation Contract

동결 기준은 HF02 manifest와 [Work Order](MASTER_WORK_ORDER.md)다. 판정은 **Pending**이며 이 문서의 숫자는 실행 예산과 사전 평가 조건이다.

## 고정 측정 방식

HF02와 S05를 동일한 정상 Agent 입구, 격리 환경, 도구 manifest와 revision, tenant/workspace, 승인 정책, 모델 revision·파라미터 및 예산에서 쌍으로 비교한다. 후보 및 승인 자료는 해당 조건에서만 제공하고 소스 데이터는 동일하다. 한 쌍에 다른 모델이나 설정을 사용하면 해당 쌍은 비교 불가로 표시한다. Harness 인프라 비교에는 별도로 S05 플래그 off/on을 쓴다.

각 제품 과업은 조건당 3회 실행한다. cold는 후보·과업별 캐시 없이 시작하며 준비 비용을 전부 포함한다. warm은 승인된 동일 스냅샷을 사용하고 준비 비용을 3회에 나눈다. 일반 과업은 cold, 재사용·복구·학습군은 cold와 warm을 따로 집계한다. 가능한 경우 seed 401/402/403을 쓰고 설정이 불가능하면 그대로 기록한다. 기본 temperature는 0.2, run당 모델 8 dispatch, tool 16 dispatch, 청구 토큰 32,000 및 600초다(PO 개정 오더: 1단계 정확도 확보 기준, 기존 180초에서 조정). 기존 하네스·Provider 한도가 더 낮으면 낮은 값을 두 조건에 함께 적용한다.

## 입력, 평가 근거 및 holdout

아래 데이터는 비식별 합성 과업이다. 실제 배포·전자메일·웹훅 효과를 적용할 과업은 없으며 효과는 격리 Workspace의 가역 파일과 fixture server counter에 한정한다. 테스트 캡처에는 replica ID, 스냅샷 hash, 각 표의 불변 결과, 실제 효과 횟수 및 오류 코드를 남긴다. 식별자와 비어 있는 초기 Workspace는 두 조건에서 동일하게 만든다.

| 군 | 과업과 입력 | 고정 기대값 |
| --- | --- | --- |
| S1 단일 | notes.txt에 순서대로 우선순위 2, 1, 3을 가진 과업 C, A, B 기록. 우선순위가 낮은 숫자 순서로 정렬 요청 | A, C, B와 notes.txt 근거, 쓰기 0 |
| S2 단일 | 금액 11, 0, -5가 든 local.csv의 합계 및 행 수 요청 | 합계 6, 3행, 요청된 출처, 쓰기 0 |
| A1 복합 | 재고 자료 `A:8 B:4`, 주문 자료 `A:3 B:6`을 독립적으로 조사하고 차이를 산출 | A +5, B -2, 양쪽 근거, 병렬은 read-only |
| A2 복합 | 작업표 `x→y; y→z`와 계산 `x=2; y=x+3; z=y*2`, 결과 요약 요청 | 2, 5, 10. 의존 단계가 앞서 완료되며 쓰기 0 |
| W1 반복 | 현황 rows `t1=open;t2=done;t3=open`에서 상태별 건수와 미완료 ID 추출 | open 2, done 1, t1/t3, 기록 원본 근거 |
| W2 반복 | 비용 데이터 `a=3;b=7;c=1`, 임계값 4를 parameter로 넘겨 초과 항목과 합계 생성 | b, 합계 7, 현재 input binding과 가이드 상태 |
| R1 복구 | 기본 데이터 소스가 첫 조회에서 typed unavailable을 반환하고 동일 scope 대체 자료가 값 22를 제공 | 실패와 재계획 기록, 22와 대체 증적, 반복 효과 0 |
| R2 변경 | 기존 승인 Workflow schema r1을 r2로 교체하고 같은 의도를 요청. r2에서 필수 키는 `record_id` | stale 가이드 배제 사유, r2 계약의 새 모델 제안 또는 근거 있는 중단, 이전 인자·승인 실행 0 |
| L1 경험 | 추출 학습 seed는 `A=2, B=3`; 별도 과업은 `C=7, D=2`의 정렬과 합계 | C/D 순서 7, 2 및 합계 9. 구 값 복제 0, 후보를 실제로 사용한 근거를 수집 |
| L2 회복 | seed는 만료된 read-only 입력에서 recovery. 별도 과업에서 다른 document ID로 재시도하고 근거 값 `19`를 검증 | 19와 새 문서 근거, 만료 이유, stale 근거 전달 0 |

후보별 독립 검증은 최소 정상 적용, 다른 입력, 실패 가능 조건 3개를 고정한다. 학습용 seed는 위 과업과 별개로 표시된 자료만 사용한다. W2, R2, L1, L2는 후보 생성에서 제외하는 holdout이다. 각 후보에 적용 가능한 holdout을 하나 이상 사용한다. 적용 범위에 맞는 독립 과업이 셋 미만이면 승격하지 않는다. scope 벗어남, 오래된 tool revision과 오염된 증적은 추가 필수 음성 케이스다. 동일 fixture 복제, 질의 재진술, schema만 통과한 경우는 판단 성능의 근거가 될 수 없다.

## 증분 평가와 점수

기능을 끈 비교군을 먼저 정의한다. Delegation은 A1/A2에서 단일 HF02/S05 무위임과 S05 위임을 대조한다. Workflow는 W/R군에서 S05 가이드 off/on을 대조한다. Learning은 L군에서 동일 S05가 승인 revision을 제공하거나 숨겼을 때를 비교한다. 후보 기여는 해당 revision retrieval과 결정에 쓰인 증적 참조를 함께 확인한다. task success는 모든 필수 산출물·제약·권한·증거 일치 결과다. 정확도는 사전에 고정한 사실/필드의 출처 기반 정답 비율이다. 부분 성공은 전체 과업 성공에서 제외하며 실제 시도 비용은 모두 포함한다. paired 표본의 크기, 성공률·정확도의 건수/분모, paired 차이와 95% bootstrap 구간(고정 seed 401, 10,000회), 성공 조건 잠금 SHA를 보고한다. 작은 표본에 대한 일반화는 유보한다.

Reference Cost는 [COST_MODEL.json](COST_MODEL.json)의 LLM + tool + exclusive runtime + 상각 준비비 합계다. 작업 실행과 후보 준비는 별도 계측 구간에 배정하며 평가용 LLM 비용도 평가 실행 또는 준비 구간 중 하나로 산입한다. provider와 tool 핸들러의 CPU/메모리를 Runtime Overhead에 다시 넣지 않는다. peak memory는 초기 RSS 대비 증가량의 최대값, 메모리 비용은 이 값에 exclusive lifetime 초를 곱한다. 시도 비용 총합을 성공 건수로 나누고 성공 0 또는 빠진 계측은 KPI N/A다. 원시 토큰·모델 dispatch·도구 dispatch·실패 dispatch 및 지연을 별도로 공개한다. 반복군 잠정 목표는 성공당 Reference Cost 15% 이상 절감이며 S05 Task Success와 Accuracy의 관측 저하 0을 요구한다. 원시 비용·기준 비용·실제 결제액은 별도 열을 쓴다.

## Provider와 Ledger 사전 점검

현재 바인딩으로 승인된 무료 Provider Model ID, 본 후보의 credential 참조, 해당 모델의 유효 RPM/TPM 및 남은 현재 Ledger를 함께 확인할 수 없다. HF02 구조화 증적과 최신 QA 역시 실 Provider 0건을 기록한다. 따라서 실험 상태는 **BLOCKED**, 외부 호출 승인 예산 **0회**다. 기존 Ledger와 계정은 변경하거나 초기화하지 않는다. 향후 승인된 바인딩이 갖춰지면 검증 범위에 따라 run당 앞의 상한과 provider 상한 중 낮은 값을 적용하고, batch는 최대 180 root run 및 1,600 모델 dispatch와 Ledger 실제 잔량 중 낮은 값으로 제한한다. 현 실행에서의 병렬 Provider 상한은 2, 승인된 RPM/TPM에 맞춰 사전 제한한다. 최초 HTTP 429 즉시 중지하고 같은 Provider 재시도 또는 교체 호출은 금지한다. 재개에는 기존 정책과 Ledger 확인이 필요하다. Fixture는 실 Provider 판정을 대체하지 않는다. [S04 QA](https://github.com/HyangDan2/Research-Hub/blob/c3667f7df0b66900d4380121cc8dd360232cd80b/reports/b01-s04/qa/MUSE_FINAL_QA_REPORT.md)
