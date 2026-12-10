# DATA CONTRACT — Research Hub `schemaVersion 1.1`

적용: `public/data/` 아래의 모든 공개 데이터 · 기준 코드: `schemas/*.js` · 검증: `node scripts/validate-data.mjs`

이 계약은 **Research Hub가 어떤 데이터를 받아들일 수 있는가**를 정의합니다. 계약을 만족하지 않는 데이터는 화면에 수치로 표시되지 않습니다.

---

## 1. 파일 배치

```text
public/data/
├── manifest.json
└── research/
    └── R-001-HDAI/
        ├── research.json
        ├── hypothesis.md
        ├── methodology.md
        ├── benchmarks/
        │   └── benchmark.json
        ├── publications/
        │   ├── publications.json
        │   └── PR-001-….md
        └── evidence/
            └── evidence.json
```

`manifest.json`의 `path`들은 **`public/data/` 기준 상대 경로**입니다. `research.json` 안의 `benchmarkPath` 등은 **연구 디렉터리 기준 상대 경로**이며, 둘이 같은 파일을 가리켜야 검증을 통과합니다.

절대 URL, 선행 `/`, `..` 탈출은 스키마 단계에서 거부됩니다(`PublicPath`).

## 2. 공통 규칙

| 규칙 | 내용 |
| --- | --- |
| `schemaVersion` | 문자열 `"1.1"` (HF02). `1.0` 파일도 계속 읽습니다. 호환 불가 변경 시에만 올립니다. |
| ID | `R-001` `PR-001` `E-001` `BR-001` `EV-001` — `^[A-Z]{1,4}-\d{3}$` |
| 미측정 값 | `null`. **0으로 바꾸지 않습니다.** 표시는 `N/A` / `Pending` |
| 점수 | 0–100 정규화 값만. `metrics` 값은 `number \| null` |
| 날짜 | `YYYY-MM-DD` / 타임스탬프는 ISO 8601(`2026-12-04T13:44:00Z`) |
| 해시 | 소문자 sha256 64자 |
| 알 수 없는 필드 | **거부** (모든 계약이 `.strict()`) |
| 집계 점수 | `overall*Score`, `intelligenceGain` 등 금지 |

## 3. `manifest.json`

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `schemaVersion` | `"1.1"` — `1.0`도 허용 | |
| `generatedAt` | ISO 8601 | 데이터 스냅샷 시각 |
| `site.name` | string | `HD2Lab Research Hub` |
| `site.revision` | string | 예: `R1.0.0-dev` |
| `site.slogan` | `"Beyond Dimensions."` | 문구 변경 금지 |
| `site.hqUrl` | URL string | Web-HQ 복귀 주소 |
| `researches[]` | object[] | 데이터 파일이 존재하는 연구 |
| `researches[].id` | ID | `R-001` |
| `researches[].slug` | string | 디렉터리명 `R-001-HDAI` |
| `researches[].title` / `shortTitle` | string | |
| `researches[].status` | `active \| planned \| paused \| completed` | |
| `researches[].path` | path | `research/R-001-HDAI/research.json` |
| `researches[].benchmarkPath` | path | `research/R-001-HDAI/benchmarks/benchmark.json` |
| `researches[].publicationsPath` | path | `…/publications/publications.json` |
| `researches[].evidencePath` | path | `…/evidence/evidence.json` |
| `planned[]` | object[] | 구조만 준비된 연구 (`id`, `title`, `shortTitle`, `status: "planned"`, `note`) |

> `planned` 항목은 **데이터 파일이 없습니다.** 화면에서 "Not started"로만 표시되며 실적으로 집계되지 않습니다.
> 같은 ID가 `researches`와 `planned`에 동시에 있으면 오류입니다.

## 4. `research.json`

| 필드 | 타입 | 비고 |
| --- | --- | --- |
| `id`, `slug`, `title`, `shortTitle`, `subtitle` | string | |
| `question` | string | Primary research question |
| `status` | `active \| planned \| paused \| completed` | |
| `phase` | string | 예: `Phase 0 — Hypothesis Definition` |
| `startedAt` | date | 연구 착수일 |
| `createdAt` | ISO 8601 date/date-time | 문서 최초 발행 시각 (= `startedAt`, HF02 WP-06) |
| `updatedAt` | ISO 8601 date/date-time | 실제 내용이 바뀐 마지막 시각. 재빌드로 갱신하지 않습니다 |
| `revision` | string | 발행 개정 번호 (`1.0`) |
| `lead` | string | |
| `summary` | string | |
| `hypothesis.statement` | string | |
| `hypothesis.markdown` | path | 연구 디렉터리 기준 |
| `methodology.markdown` | path | |
| `methodology.steps[]` | `{ id, title, detail }` | 최소 1개 |
| `architecture[]` | `{ id, name, responsibility, status: defined \| in-progress \| planned }` | 설계 수준 |
| `experimentalDesign.independentVariable` | string | |
| `experimentalDesign.comparisonGroups[]` | `{ id, label, description }` | 최소 2개 |
| `experimentalDesign.comparability[]` | `{ key, value: string \| null, note? }` | Run이 기록해야 하는 조건 |
| `experimentalDesign.trialsPerCondition` | `number \| null` | |
| `experimentalDesign.seedPolicy` / `evaluator` | string | |
| `metrics[]` | MetricDefinition | 아래 |
| `limitations[]` | string[] | 최소 1개 |
| `roadmap[]` | `{ stage(1–8), id, title, development, research, note? }` | **정확히 8개** |
| `benchmarkPath`, `publicationsPath`, `evidencePath` | path | 연구 디렉터리 기준 |

### MetricDefinition

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | string | `retrieval`, `memory`, `reasoning`, `toolUsage`, `verification`, `efficiency` (확장 가능) |
| `label`, `dimension` | string | |
| `unit` | string | 예: `score (0–100)` |
| `direction` | `higher-is-better \| lower-is-better` | |
| `candidates[]` | string[] | 후보 지표명 |
| `normalization` | `{ scale:[number,number], formula, rationale? } \| null` | **null이면 점수 표시 금지** |

### Roadmap 상태

| 값 | 의미 |
| --- | --- |
| `development` | `complete` / `in-progress` / `not-started` — 문서·구현이 준비된 정도 |
| `research` | `verified` / `pending` / `not-started` — 실험·검증이 끝난 정도 |

두 트랙은 독립입니다. `development: complete`는 "문서가 있다"는 뜻이지 "검증됐다"는 뜻이 아닙니다.

## 5. `benchmark.json`

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `researchId` | ID | research.json과 일치 |
| `status` | `pending \| partial \| complete \| error` | |
| `updatedAt` | ISO 8601 | |
| `metrics` | `Record<metricId, number(0–100) \| null>` | 연구 메트릭과 키가 일치해야 함 |
| `trials` | `number \| null` | 조건당 반복 수 |
| `groups[]` | **정확히 3개** | 아래 |
| `runs[]` | BenchmarkRun[] | |
| `ablation[]` | `{ component, contribution: number \| null, note }` | |
| `qualityCost[]` | `{ runId, groupId, quality, costUsd }` | |
| `tokenConsumption[]` | `{ runId, groupId, tokens }` | |
| `latency[]` | `{ runId, groupId, p50Ms, p95Ms }` | |
| `pareto[]` | `{ runId, groupId, quality, costUsd, onFrontier }` | |

### Group

| 필드 | 값 |
| --- | --- |
| `id` | `pure-llm`, `basic-agent`, `agcore-full` (**필수 3종**) |
| `role` | `baseline` / `control` / `treatment` |
| `lineStyle` | `solid` / `dashed` / `dotted` |
| `marker` | `circle` / `triangle` / `diamond` / `rect` |
| `label`, `description` | string |

### BenchmarkRun

| 필드 | 타입 |
| --- | --- |
| `id` | `BR-001` |
| `groupId` | 존재하는 group id |
| `status` | `planned \| running \| completed \| failed` |
| `startedAt`, `completedAt` | ISO string \| null |
| `condition` | 아래 13개 필드 전부 (없으면 `null`) |
| `metrics` | `Record<metricId, number \| null>` |
| `evidenceIds[]` | `EV-###` |
| `notes` | string \| null |

`condition`: `modelId`, `modelRevision`, `datasetId`, `datasetRevision`, `sampling`, `contextBudgetTokens`, `tokenBudget`, `toolAvailability`, `memoryAvailability`, `executionLimit`, `evaluatorVersion`, `trials`, `seed`.

## 6. `publications.json`

| 필드 | 타입 | 설명 |
| --- | --- | --- |
| `id` | `PR-001` | |
| `revision` | string | 예: `0.1` |
| `date` | date | 편집상 발행일 |
| `publishedAt` | ISO 8601 | `date`와 같은 날 (공개 발행 시각) |
| `createdAt` | ISO 8601 | 그 문서 파일의 최초 커밋 시각(이력이 없으면 `date`) |
| `updatedAt` | ISO 8601 | 그 문서 파일을 실제로 바꾼 마지막 커밋 시각 |
| `type` | `technical-report \| protocol \| policy \| dataset` | |
| `title`, `summary` | string | |
| `status` | `draft \| published` | `published` = 공개 문서 (결과 공개와 동일하지 않음) |
| `file` | path | `publications/` 아래 Markdown 파일명 |
| `researchId` | ID | |
| `benchmarkRunIds[]` | ID[] | 실존하는 Run |
| `evidenceIds[]` | ID[] | 실존하는 Artifact |
| `supplementary[]` | `{ label, path, format: json \| csv \| pdf }` | `publications/` 기준 |

## 7. `evidence.json`

### Experiment

| 필드 | 타입 |
| --- | --- |
| `id` | `E-001` |
| `title` | string |
| `status` | `planned \| running \| completed \| failed \| aborted` |
| `benchmarkRunId` | string \| null (실존해야 함) |
| `datasetRevision`, `modelId`, `modelRevision`, `agcoreRevision`, `configHash`, `evaluatorVersion`, `executionEnvironment` | string \| null |
| `result` | `{ status: not-measured \| measured \| failed, metrics: Record<metricId, number \| null> } \| null` |

### Artifact

| 필드 | 타입 |
| --- | --- |
| `id` | `EV-001` |
| `experimentId` | 실존하는 Experiment |
| `label` | string |
| `path` | `evidence/` 기준 공개 파일 |
| `sha256` | 64자 소문자 hex |
| `sanitized` | boolean |
| `verification` | `verified \| pending \| failed \| not-verified` |
| `reviewedAt` | ISO 8601 \| null |
| `reviewNote` | string \| null |

## 8. 검증 규칙 (스키마 + 교차 문서)

스키마(`safeParse`)가 형태를 검사하고, `schemas/integrity.js`가 파일 사이의 진실성을 검사합니다.

| # | 규칙 | 위반 시 |
| --- | --- | --- |
| 1 | 모든 파일의 `researchId` 일치, manifest에 연구 등록 | `research-id-mismatch`, `research-not-in-manifest` |
| 2 | ID 중복 없음 | `duplicate-id` |
| 3 | 세 실험군 모두 존재 | `missing-experimental-group` |
| 4 | 벤치마크 metric 키가 연구 메트릭에 존재 | `unknown-metric` |
| 5 | 점수에는 정규화 공식 + 완료 Run 필요 | `score-without-normalization`, `score-without-run` |
| 6 | `pending`은 Run/점수를 가질 수 없음 | `pending-with-data` |
| 7 | `complete`는 모든 Run이 완료 | `complete-with-unfinished-runs` |
| 8 | 완료 Run은 Evidence + 1개 이상 지표 필요 | `completed-run-without-evidence`, `completed-run-without-metrics` |
| 9 | `verified` Artifact는 sanitized + 검토 시각 필요 | `verified-unsanitized`, `verified-without-review` |
| 10 | 측정 결과 Experiment는 verified Artifact 필요 | `measured-without-verified-evidence` |
| 11 | Publication/Run의 참조는 실존 | `missing-benchmark-run`, `missing-evidence`, `orphan-artifact` |
| 12 | 집계 점수 필드 금지 | `forbidden-aggregate-score` |
| 13 | 조건당 시행 수 미기록 완료 Run은 경고 | `trials-unrecorded` (warning) |

오류가 하나라도 있으면 `validate-data.mjs`는 종료 코드 1, 앱은 데이터 오류 화면을 표시합니다.

## 9. 등록된 트랙과 화면 계약 (멀티 트랙)

`schemaVersion`은 바뀌지 않았습니다(`1.0`). 이 절은 **같은 계약으로 두 번째 트랙을 등록했을 때 화면이 지켜야 할 규칙**을 기록합니다.

### 9.1 등록 상태

| ID | slug | `benchmark.status` | 측정 | 근거 데이터 |
| --- | --- | --- | --- | --- |
| `R-001` | `R-001-HDAI` | `pending` | 0개 축 (값 전부 `null`) | HDAI 프로토콜·로드맵만 공개 |
| `R-004` | `R-004-CHAI` | `partial` | 10개 축, 완료 Run 1개(`BR-001`) | CHAI Core Suite v0.5 gold 프롭 실측 |
| `R-002` / `R-003` | — | — | — | `manifest.planned`에만 존재, 데이터 파일 없음 |

`R-004` 배너는 사람이 숫자를 손으로 쓰지 않습니다. 생성기는 증거 JSON에서만 값을 읽으며
(`QBPilot0001/benchmarks/b01/export_research_hub.py`), 공개 전 민감 정보 스캐너를 통과한 파일만 `evidence/artifacts/`에 들어갑니다.

### 9.2 라우팅

| 경로 | 동작 |
| --- | --- |
| `/research/:researchId`, `/benchmarks/:researchId`, `/evidence/:researchId`, `/roadmap/:researchId` | 해당 트랙의 데이터만 표시 |
| id 없는 위 경로 | `manifest.researches`의 첫 항목 |
| `/publications`, `/publications/:publicationId` | 트랙을 합쳐 최신순 목록, 문서는 소유 트랙으로 렌더 |

id는 `manifest.researches[].id`로만 해석됩니다. 존재하지 않는 id는 첫 트랙으로 넘어가지 않고 데이터 오류 화면이 뜨지 않도록, 목록 바깥 id는 빈 번들로 처리됩니다.

### 9.3 비교 규칙 — 동일 조건 비교만 허용

1. 실험군의 값은 **그 군의 completed run에서만** 계산합니다 (`src/domain/scorecard.ts` → `groupMetricValue`). `benchmark.metrics` 집계값을 다른 군에 복사하지 않습니다.
2. 레이더 폴리곤은 그 군이 모든 축을 own completed run으로 갖고, 각 축에 `normalization`이 정의될 때만 그려집니다. 조건이 하나라도 깨지면 그 군은 도형 없이 `N/A`로 남습니다.
3. `normalization`이 `null`인 축은 어떤 군에서도 점수를 표시하지 않습니다.
4. 실행하지 않은 비교군은 `status: "planned"`, `metrics: {}`, `notes: "[NOT-RUN: …]"`로 두고 화면에 `Not measured`로 냅니다.
5. 복합 Intelligence Score는 스키마 단계(`forbidden-aggregate-score`)와 화면(BENCH-03 안내문) 양쪽에서 차단합니다.

### 9.4 상태 표시줄

| 화면 | 표시 |
| --- | --- |
| 특정 트랙의 workspace | 그 트랙의 `benchmark.status` (`Pending` / `Partial` / …) |
| 트랙이 섞인 화면 (Overview·Publications) | 상태가 서로 다르면 `Mixed`, 같으면 그 상태 |

### 9.5 새 연구 추가 절차

1. `public/data/research/R-002-STATELIA/` 디렉터리와 4개 JSON, Markdown 파일 생성.
2. `manifest.json`의 `researches`에 항목 추가(또는 `planned`에서 이동).
3. `benchmark.json`은 `status: "pending"`, `metrics` 전부 `null`, `runs: []`로 시작.
4. `node scripts/validate-data.mjs` → 오류 0 확인.
5. `npm run test` (라우팅·무결성 테스트 포함) → `npm run build`.
6. 화면에서 `#/research/R-002`, `#/benchmarks/R-002` 직접 접근 확인.
7. `scripts/lib/qa-spec.mjs`의 `ROUTES`에 새 트랙 항목을 추가하고 `npx vitest run tests/qa-spec.test.ts`와
   `npm run qa:browser`로 9개 해상도 × 2개 테마에서 잘림·오버플로가 없는지 확인합니다.

## 10. 목록 정렬과 갱신 계약 (HF02)

- 연구·벤치마크 Suite·Run·문서·실험·Evidence·최근 문서 목록은 `updatedAt` 내림차순입니다.
  값이 같으면 고유 ID 오름차순으로 고정합니다.
- 날짜가 없는 항목은 **맨 뒤**로 가고 화면에는 `Unknown`으로 표시합니다. 현재 시각을 채우지 않습니다.
- 실험(Experiment)에는 자체 날짜 필드가 없어 연결된 Run의 `startedAt`을 사용합니다. Run이 없으면 `Unknown`입니다.
- 로드맵 단계·평가 축·문서 TOC처럼 순서 자체가 의미인 목록은 정렬하지 않습니다.
- `createdAt`/`updatedAt`/`publishedAt`은 ISO 8601(날짜 또는 오프셋 포함 일시)만 허용합니다.
- 데이터 파일을 바꾸지 않은 재빌드·재배포는 어떤 `updatedAt`도 바꾸지 않습니다.
- `scripts/migrate-hf02-dates.mjs`가 이 필드를 채우며, 두 번 실행해도 결과가 같습니다(`--check`로 미리 확인).

## 11. 버전 관리

| 변경 유형 | `schemaVersion` |
| --- | --- |
| 필수 필드 추가/삭제, 의미 변경 | 올림 (예: `1.1`) + 마이그레이션 문서 |
| 선택 필드 추가(기존 데이터 유효) | 유지 + `docs/DATA_CONTRACT.md` 갱신 |
| 값 형식 변경(단위 등) | 올림 |

스키마를 바꾸면 **같은 커밋에서** 데이터·검증 스크립트·문서·테스트를 함께 수정합니다. 테스트를 통과시키기 위해 규칙을 약화시키지 않습니다.

## 12. 확인 명령

```bash
node scripts/validate-data.mjs   # 계약 + 파일 존재 + 교차 문서 규칙
npx vitest run tests/schema.test.ts tests/integrity.test.ts
```
