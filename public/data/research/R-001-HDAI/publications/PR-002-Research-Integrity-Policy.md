# Research Integrity and Evidence Policy

> **문서 유형**: Policy
> **적용 범위**: HD2Lab Research Hub에 공개되는 모든 연구 데이터와 문서
> **리비전**: 1.0 · 2026-12-04

## 1. 원칙

Research Hub는 **측정된 것만, 근거가 있는 만큼만** 공개합니다. 화면이 비어 보이는 것은 결함이 아니라 정직한 상태입니다. 빈 격자와 `Benchmark Pending`은 "아직 재지 않았다"는 정보입니다.

## 2. 수치에 관한 규칙

1. 가상의 벤치마크 수치를 실측값으로 표시하지 않습니다.
2. 결측값을 0으로 변환하지 않습니다. 미측정은 `null`, 표시는 `N/A` 또는 `Pending`입니다.
3. 성공하지 않은 실험을 성공으로 표시하지 않습니다.
4. 임의의 Intelligence Gain이나 종합 Intelligence Score를 만들지 않습니다.
5. 서로 다른 실험 조건을 동일 조건으로 표시하지 않습니다.
6. 유리한 결과만 선택적으로 공개하지 않습니다.

## 3. Evidence Chain

모든 결과는 다음 사슬을 따라야 합니다.

```text
Benchmark Run  →  Experiment  →  Sanitized Artifact  →  Publication
```

- `BenchmarkRun.evidenceIds` 는 실제로 존재하는 Artifact를 가리켜야 합니다.
- 완료된 Run에 Evidence가 없으면 검증 완료로 표시할 수 없습니다.
- Artifact가 `verified` 이려면 `sanitized: true` 와 검토 시각이 있어야 합니다.
- 측정 결과를 공개하는 Experiment는 최소 하나의 `verified` Artifact를 가져야 합니다.

## 4. 공개 자료의 경계

GitHub Pages에 포함되는 모든 파일은 공개 자료로 취급합니다. 다음은 절대 포함하지 않습니다.

- API Key, Access Token, Credential
- 비공개 저장소의 소스·URL
- 내부 네트워크 주소, 개인 로컬 경로
- 민감한 프롬프트와 도구 출력 원문
- 승인되지 않은 원본 실행 로그
- 사내 기술 및 비공개 연구 자료

비공개 원본은 별도 보관하고, 공개용 Artifact는 사람이 검토한 뒤 커밋합니다.

## 5. 렌더링 보안

- Markdown은 HTML을 그대로 삽입하지 않고 Sanitizer를 통과시킵니다.
- 수식은 검증된 렌더러(KaTeX)로만 렌더링하며, 입력에서 생성된 HTML도 같은 Sanitizer를 통과시킵니다.
- 외부 CDN을 사용하지 않습니다. 모든 런타임 의존성은 자체 번들에 포함합니다.

## 6. 상태 표기

| 상태 | 의미 |
| --- | --- |
| `pending` | 측정 전. 수치를 표시하지 않음 |
| `partial` | 일부 조건만 측정. 조건 차이를 함께 표시 |
| `complete` | 모든 Run 완료 + Evidence 연결 |
| `error` | 데이터 계약 위반. 수치를 표시하지 않고 오류 상태 표시 |

## 7. 위반 시 처리

데이터 계약 검증(`node scripts/validate-data.mjs`)이 실패하면 배포를 차단합니다. 검증을 통과하지 못한 데이터는 화면에 수치로 표시되지 않습니다.
