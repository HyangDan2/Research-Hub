# WO-B01-S05-ADAPTIVE REV.01 · Muse Independent QA Re-verification Handoff (QA3)

후보 **`b01-s05-adaptive-rev01-qa3`** · **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**. Muse REV.01 독립 QA 지적 사항(`F-QA-01..05`) 표적 교정 후 재검증 인계본이다.

- QA3 릴리스: [b01-s05-adaptive-rev01-qa3](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-adaptive-rev01-qa3) (`AGCore@6cd420cb`, `Frontend@d8e565dd`, `Desktop@179e6319`)
- 롤백 보존 릴리스: `b01-s05-adaptive-rev01-qa2`, `b01-s05-adaptive-rev01-qa1`, `b01-s04-core-hf02-qa1`, `b01-s04-core-hf01-qa1`
- SSoT 산출물: [`FINDING_DISPOSITION.md`](FINDING_DISPOSITION.md) · [`MIGRATION_ROLLBACK_REPORT.md`](MIGRATION_ROLLBACK_REPORT.md) · [`PROVIDER_EVALUATION_GUIDE.md`](PROVIDER_EVALUATION_GUIDE.md) · [`run_provider_eval.py`](run_provider_eval.py) · [`component-pins.json`](component-pins.json) · [`RELEASE_MANIFEST.json`](RELEASE_MANIFEST.json) · [`verification-metrics.json`](verification-metrics.json)

## QA2 → QA3 표적 교정 요약 (Muse 재검증 대상 Diff)

1. **F-QA-01 (P2 — 롤백 UNKNOWN 강제 차단)**: `AGPilot0005/app/workflow/rollback_guard.py` 신설. 기본 모드에서 미해결 S05 `UNKNOWN`/`claimed` 효과가 있으면 롤백을 차단(exit 2)하며, `--carry-forward-unknown` 시 복원 대상 S04 `workflow_ledger.db`에 S05 감사 레코드와 S04-strict `uncertain` fence 레코드를 원자적으로 병합. 실제 패키징된 S04 HF02(`b34bca01`) 바이너리에서 동일 논리 작업 재요청 시 `duplicate_side_effect_blocked` (`called=[]`, 재실행 0건) 직접 검증 완료.
2. **F-QA-02 (P2 — Provider Kit 계량 완료)** & **F-QA-05 (P3 — stdlib 무의존)**: `run_provider_eval.py`를 Python stdlib(`urllib.request`) 전용으로 전환하고 harness CPU(`time.process_time`), 증분 peak memory(`tracemalloc` MiB-s), Cold(100%)/Warm(÷3) 준비 비용 계량, 파일 업로드 포함 전 엔드포인트 HTTP 429 즉시 중단, Ledger JSON 스키마/잔량 검증, 결정론적 `accuracy`/`success` 채점 및 `--self-test`를 구현. Clean `/usr/bin/python3`에서 `evaluate.py` 전 8개 코호트/조건 그룹의 유한 `reference_cost_per_success` 산출 확인(실 Provider 호출 0건, `NOT VERIFIED` 유지).
3. **F-QA-03 (P3 — Cross-tenant 목록 404 정합)**: `GET /api/v1/learning/proposals`에도 `service.project.access(workspace_id, scope)`를 적용하여 `GET /learning/experiences`와 동일하게 표준 `404 workspace_not_found` 반환.
4. **F-QA-04 (P3 — `component-pins.json` 바이트 일치)**: Research-Hub SSoT와 QA3 릴리스/패키지 내부 `component-pins.json`을 1,947바이트·SHA-256 `92677a68b09846dc2aab489553b29748af26d535c9416a997dbbad4391c05ac5`로 완전 일치시킴.

## Engineering 회귀 검증 (QA3)

- AGCore 표적 pytest: **35/35 PASS** (JUnit SHA-256 `4723bf2a...`)
- macOS ARM64 Desktop QA3 스모크: **58/58 PASS** (SHA-256 `e435d1f6...`)
- Server QA3 로컬 스모크: **6/6 PASS** (`provider_requests: 0`, SHA-256 `6eb545ea...`)
- Windows x64 / Linux x64 / Linux ARM64 런타임: 환경 제약으로 `BLOCKED` 유지 (5종 아카이브 CRC/SHA-256 정적 무결성 PASS)
- 실 Provider 호출: **0건** · Performance: **NOT VERIFIED** · Main Merge / Production Deployment: **HOLD**
