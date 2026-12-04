# HDAI Methodology

> 상태: 방법론 정의 완료 / 실행 전
> 연구: R-001 — HDAI

## 1. 개요

HDAI의 방법론은 **같은 조건에서 세 실험군을 비교하고, 측정되지 않은 값은 측정된 것처럼 보이지 않게 하는 것**을 최우선으로 합니다. 따라서 실험 실행보다 먼저 평가 계약(§6)과 데이터 계약(`docs/DATA_CONTRACT.md`)을 고정합니다.

## 2. 실험 절차

1. **Testbench Qualification** — 채점기와 하네스를 검증 세트로 먼저 검증합니다. 채점기 자체가 틀리면 이후 모든 수치는 무효입니다.
2. **Baseline Measurement** — Pure LLM과 Basic Agent를 실행합니다.
3. **Orchestration Evaluation** — AGCore Full Intelligence를 동일 조건에서 실행합니다.
4. **Ablation Study** — 구성 요소를 하나씩 제거합니다. 요소 간 상호작용이 존재할 수 있으므로 단일 제거 결과를 독립 기여도로 단정하지 않습니다.
5. **Statistical Validation** — 표본 수, 불확실성, 시드 정책을 함께 보고합니다.
6. **Evidence Publication** — 비공개 원본 로그에서 민감 정보를 제거한 뒤 Sanitized Artifact를 공개합니다.

## 3. 측정 축

| 차원 | 후보 지표 | 방향 |
| --- | --- | --- |
| Retrieval | Recall@K, MRR, Evidence Accuracy | 높을수록 좋음 |
| Memory | Recall Rate, Constraint Retention | 높을수록 좋음 |
| Reasoning | Problem-solving Accuracy, Task Success | 높을수록 좋음 |
| Tool Usage | Selection Accuracy, Execution Success | 높을수록 좋음 |
| Verification | Error Detection, Correction Success | 높을수록 좋음 |
| Efficiency | Tokens per Success, Latency, Cost per Success | 높을수록 좋음 (정규화 후) |

## 4. 조건 기록

모든 실행은 다음을 기록해야 합니다. 값이 없는 항목은 `null`이며, "같은 조건"으로 간주하지 않습니다.

- Model ID와 Revision
- Dataset ID와 Revision
- Sampling 파라미터
- Context Budget, Token Budget
- Tool Availability, Memory Availability
- Execution Limit
- Evaluator Version
- Number of Trials
- Random Seed (지원되는 경우)

## 5. 비교 가능성 규칙

- 조건이 다른 실행은 같은 표에 나란히 놓지 않습니다. 나란히 놓아야 하는 경우 조건 차이를 명시합니다.
- 조건이 기록되지 않은 실행은 비교 불가(`not-comparable`)로 표시합니다.
- 실패한 실행은 삭제하지 않고 실패로 남깁니다. 성공만 골라 보고하지 않습니다.

## 6. 평가 계약

정규화 공식, 점수 공개 조건, 불확실성 처리 방식은 `PR-001 HDAI Research Protocol`에 정의되어 있습니다. 계약이 바뀌면 리비전을 올리고 변경 이력을 남깁니다.
