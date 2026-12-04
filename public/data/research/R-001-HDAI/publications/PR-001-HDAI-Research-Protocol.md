# HDAI Research Protocol v0.1

> **문서 유형**: Protocol (측정 계약)
> **연구**: R-001 — HDAI, Intelligence Augmentation through Agent Orchestration
> **리비전**: 0.1 · 2026-12-04
> **상태**: 공개된 측정 결과 없음 — 이 문서는 계획만 정의합니다.

이 프로토콜은 "동일한 기반 LLM 위에 오케스트레이션을 얹었을 때의 증가분"을 어떤 절차와 규칙으로 측정하고 공개할지를 고정합니다. 수치가 아니라 **수치를 다루는 규칙**이 내용입니다.

## 1. 실험군

| ID | 이름 | 역할 |
| --- | --- | --- |
| `pure-llm` | Pure LLM | 기준선 |
| `basic-agent` | Basic Agent | 도구 접근을 맞춘 비교군 |
| `agcore-full` | AGCore Full Intelligence | 실험군 |

세 실험군은 동일 모델·리비전, 동일 데이터셋·리비전, 동일 샘플링 파라미터에서 실행합니다. 어느 하나라도 고정되지 않은 실행은 비교 대상에서 제외합니다.

## 2. 원시 측정값

과제 $j$ 의 실행 $r$ 에서 지표 $i$ 의 원시 측정값을 $m_{i,r}$ 이라 합니다. 측정되지 않은 값은 0이 아니라 `null`로 기록합니다.

$$
m_{i,r} = \text{measured value}, \qquad m_{i,r} = \texttt{null} \iff \text{not measured}
$$

결측을 0으로 바꾸는 순간 평균은 낮아지고, 그 낮아진 평균은 "성능이 낮다"는 잘못된 주장이 됩니다. 그래서 결측은 끝까지 결측입니다.

## 3. 정규화 (확정 전)

차원 점수는 0–100 스케일로 표시할 예정이며, 후보 공식은 다음과 같습니다. **아직 확정되지 않았으므로 현재 어떤 점수도 공개하지 않습니다.**

$$
\tilde{m}_{i,r} = 100 \cdot \frac{m_{i,r} - L_i}{U_i - L_i}, \qquad U_i > L_i
$$

- $L_i$: 지표 $i$ 의 하한
- $U_i$: 지표 $i$ 의 상한
- $U_i = L_i$ 인 지표는 정규화하지 않습니다 (0으로 나누지 않습니다).

정규화 공식이 정의되기 전에는 차원 점수, 레이더 폴리곤, 종합 점수를 생성하지 않습니다.

## 4. 과제 성공률

과제 성공률은 이진 성공 판정의 평균으로 정의합니다. 임계값 $\theta$ 는 채점기 버전과 함께 고정합니다.

$$
S = \frac{1}{N} \sum_{j=1}^{N} \mathbf{1}\!\left[\text{score}_j \ge \theta\right]
$$

## 5. 불확실성

반복 실행 $n$ 회의 평균 $\bar{x}$ 와 표준편차 $s$ 에 대해 다음 구간을 함께 보고합니다.

$$
\bar{x} \pm t_{1-\alpha/2,\,n-1} \cdot \frac{s}{\sqrt{n}}
$$

- $n = 1$ 인 실행은 불확실성을 보고할 수 없으므로 "단일 실행"으로 표시합니다.
- 신뢰구간이 겹치는 두 실험군의 차이는 우위로 보고하지 않습니다.

## 6. 비용 대비 성공

$$
C_{\text{success}} = \frac{\sum_{j} \text{cost}_j}{\sum_{j} \mathbf{1}\left[\text{success}_j\right]}, \qquad \sum_j \mathbf{1}\left[\text{success}_j\right] > 0
$$

성공이 하나도 없는 조건의 비용 대비 성공은 정의되지 않으므로 `N/A`로 표시합니다 (무한대로 표시하지 않습니다).

## 7. 재현성 요건

공개되는 모든 실행은 다음을 함께 공개해야 합니다.

1. Model ID / Revision
2. Dataset ID / Revision
3. Sampling 파라미터, Context Budget, Token Budget
4. Tool / Memory Availability
5. Evaluator Version
6. Number of Trials, Random Seed (지원 시)
7. Configuration Hash
8. Sanitized Execution Environment

위 항목 중 하나라도 없으면 해당 결과는 `not-comparable`로 표시하고, 순위·우위 주장에 사용하지 않습니다.

## 8. 공개 금지

- 측정하지 않은 값을 0 또는 추정치로 채우기
- 성공하지 않은 실험을 성공으로 표시하기
- 근거 없는 Overall Intelligence Score 또는 Intelligence Gain 만들기
- 서로 다른 조건을 같은 조건으로 표시하기
- 유리한 결과만 골라 공개하기

## 9. 변경 이력

| 리비전 | 날짜 | 내용 |
| --- | --- | --- |
| 0.1 | 2026-12-04 | 최초 작성. 실험군·지표·정규화 후보·불확실성 규칙 정의. 측정 결과 없음. |
