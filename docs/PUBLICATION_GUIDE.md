# PUBLICATION GUIDE — Research Hub 데이터 발행 절차

대상: HDAI Testbench에서 나온 실험 산출물을 Research Hub에 공개하는 사람(또는 에이전트)
관련: `docs/DATA_CONTRACT.md`, `schemas/integrity.js`, `WO-RESEARCH-HUB-R100 §6 ARCH-04`

---

## 1. 파이프라인

```text
HDAI Desktop Testbench
        ↓  Benchmark Artifact Export
Schema Validation            (node scripts/validate-data.mjs)
        ↓
Evidence / Privacy Review    (사람 검토 — 자동화 금지 구간)
        ↓  Approved Research Dataset
GitHub Commit / Pull Request
        ↓
GitHub Actions               (typecheck → test → validate → build)
        ↓
Research Hub                 (GitHub Pages)
```

R1.0에서는 **정적 계약·검증 스크립트·발행 가이드**까지가 범위입니다. Testbench 자동 연동은 별도 작업입니다.

## 2. 발행 전 체크리스트

- [ ] 측정된 값만 넣었다. `null`을 0으로 바꾸지 않았다.
- [ ] 모든 Run에 조건 13개를 기록했다(값이 없으면 `null`).
- [ ] 완료 Run마다 Evidence Artifact가 있고, `sha256`이 실제 파일과 일치한다.
- [ ] Artifact는 민감 정보 제거 후 `sanitized: true`, 사람 검토 후 `verified`.
- [ ] 정규화 공식이 `research.json`의 `metrics[].normalization`에 정의되어 있다(점수를 공개할 때만).
- [ ] 실패한 실행을 삭제하지 않았다.
- [ ] `node scripts/validate-data.mjs` → `PASS — 0 error(s)`.
- [ ] `npm run test`, `npm run build` 통과.
- [ ] 공개 파일에 키·토큰·내부 경로·개인정보가 없다.

## 3. Benchmark 결과 발행

### 3.1 Run 추가

`public/data/research/R-001-HDAI/benchmarks/benchmark.json`의 `runs[]`에 추가합니다.

```json
{
  "id": "BR-001",
  "groupId": "agcore-full",
  "status": "completed",
  "startedAt": "2026-12-10T01:00:00Z",
  "completedAt": "2026-12-10T03:12:00Z",
  "condition": {
    "modelId": "…",
    "modelRevision": "…",
    "datasetId": "hdai-core-suite",
    "datasetRevision": "v0.1",
    "sampling": "temperature=0, top_p=1",
    "contextBudgetTokens": 32000,
    "tokenBudget": 64000,
    "toolAvailability": "same-as-control",
    "memoryAvailability": "persistent",
    "executionLimit": "10m/task",
    "evaluatorVersion": "eval-0.3.1",
    "trials": 5,
    "seed": 42
  },
  "metrics": { "reasoning": 72.4 },
  "evidenceIds": ["EV-001"],
  "notes": null
}
```

- `metrics`는 **정규화된 0–100 값**만 넣습니다. 원시 측정값은 Artifact에 두고, 정규화는 `normalization.formula`를 따른 결과만 기록합니다.
- 조건이 하나라도 `null`이면 그 Run은 비교 불가로 표시됩니다.
- `status: "completed"`인데 `metrics`가 비었거나 `evidenceIds`가 비면 검증 실패입니다.

### 3.2 집계값 갱신

`benchmark.metrics`(차원별 집계)는 **정규화 공식 + 완료 Run이 있을 때만** 값을 넣습니다. 그 전에는 전부 `null`로 둡니다.

`status`:

| 값 | 조건 |
| --- | --- |
| `pending` | Run 없음, 점수 없음 |
| `partial` | 일부 조건만 측정. 조건 차이를 함께 표시 |
| `complete` | 모든 Run 완료 + Evidence 연결 |
| `error` | 계약 위반. 수치를 표시하지 않음 |

## 4. Evidence 발행

### 4.1 Experiment 등록

`evidence.json`의 `experiments[]`에 실행 단위를 기록합니다. `benchmarkRunId`로 Run과 연결합니다.

### 4.2 Artifact 등록

```bash
sha256sum public/data/research/R-001-HDAI/evidence/trace-EV-001.json
```

```json
{
  "id": "EV-001",
  "experimentId": "E-003",
  "label": "Sanitized execution trace (BR-001)",
  "path": "trace-EV-001.json",
  "sha256": "…64자…",
  "sanitized": true,
  "verification": "verified",
  "reviewedAt": "2026-12-10T05:00:00Z",
  "reviewNote": "프롬프트 내 사내 URL 2건 제거 후 재해시"
}
```

- 원본 로그는 **비공개**로 보관합니다. `public/`에는 검토를 통과한 사본만 넣습니다.
- `verified`는 `sanitized: true` + `reviewedAt` + 사람 검토가 모두 있을 때만.
- 파일 경로는 Artifact JSON 기준 `evidence/` 디렉터리 상대 경로입니다.

## 5. 보고서(Publication) 발행

### 5.1 파일

`public/data/research/R-001-HDAI/publications/` 아래 Markdown 파일. 파일명 규칙:

```text
PR-<3자리>-<kebab-case-title>.md
예: PR-003-HDAI-Baseline-Measurement.md
```

### 5.2 `publications.json` 항목

```json
{
  "id": "PR-003",
  "revision": "1.0",
  "date": "2026-12-12",
  "type": "technical-report",
  "title": "HDAI Baseline Measurement — HDAI Core Suite v0.1",
  "summary": "세 실험군의 기준선 측정 결과와 조건 차이를 보고합니다.",
  "status": "published",
  "file": "PR-003-HDAI-Baseline-Measurement.md",
  "researchId": "R-001",
  "benchmarkRunIds": ["BR-001", "BR-002", "BR-003"],
  "evidenceIds": ["EV-001", "EV-002", "EV-003"],
  "supplementary": []
}
```

- **결과를 주장하는 기술 보고서**(`technical-report`, `dataset`)는 최소 1개의 Run 또는 Evidence를 연결해야 합니다(검증 시 warning).
- `protocol` / `policy` 문서는 결과가 없어도 됩니다.
- `published`는 "문서를 공개했다"는 뜻이며, 측정 결과의 검증 완료와 다릅니다.

## 6. Markdown 작성 규칙

- GFM 표·목록·코드 블록을 지원합니다.
- 수식: 인라인 `$...$`, 블록 `$$...$$`. 렌더러는 KaTeX(자체 번들).
- HTML은 Sanitizer를 통과합니다. `<script>`, `on*` 속성, `<iframe>`은 제거됩니다. 스타일을 넣지 마세요.
- 문서 첫 부분에 상태 블록을 둡니다.

```markdown
> **문서 유형**: Technical Report
> **연구**: R-001 — HDAI
> **리비전**: 1.0 · 2026-12-12
> **상태**: 측정 결과 포함 (Evidence: EV-001 …)
```

- 수식 예:

```markdown
$$
\tilde{m}_{i,r} = 100 \cdot \frac{m_{i,r} - L_i}{U_i - L_i}, \qquad U_i > L_i
$$
```

- 결과를 쓸 때는 항상 조건과 Evidence를 함께 적습니다: "BR-001(모델 · 데이터셋 · trials=5 · seed=42, EV-001)에서 …".
- 결측은 `N/A`로 적고, 0으로 적지 않습니다.

## 7. Supplementary Data

```json
"supplementary": [{ "label": "Per-task scores", "path": "PR-003-per-task-scores.csv", "format": "csv" }]
```

`path`는 `publications/` 기준이며 실제 파일이 있어야 검증을 통과합니다.

## 8. 자주 하는 실수

| 실수 | 결과 | 올바른 방법 |
| --- | --- | --- |
| 측정 전 예시 수치를 넣음 | 검증 실패 + 무결성 위반 | `null`, `pending` 유지 |
| 결측을 0으로 채움 | 평균 왜곡 | `null` 유지 |
| Evidence 없이 `completed` | 검증 실패 | Artifact 등록 후 Run 완료 |
| `verified`인데 `sanitized: false` | 검증 실패 | 검토 후 재해시 |
| Run에서 조건 일부 누락 | 비교 불가 | 13개 조건 전부 기록(모르면 `null`) |
| Publication에 없는 Run ID | 검증 실패 | 실제 Run ID만 연결 |
| 보고서에 `Overall Score` 추가 | 검증 실패 | 차원별 값만 |

## 9. 배포 전 확인

```bash
node scripts/validate-data.mjs
npx vitest run
npx tsc --noEmit
npm run build
```

모두 통과해야 커밋합니다. 실패 시 배포를 차단하는 것이 정상 동작입니다.
