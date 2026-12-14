# WO-B01-S05-ADAPTIVE REV.01 · Muse Independent QA Handoff (QA2)

후보 **`b01-s05-adaptive-rev01-qa2`** · **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**. Gate B 조건부 인계다. 독립 QA와 PO UAT는 **PENDING**이다.

- QA2 릴리스: [b01-s05-adaptive-rev01-qa2](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-adaptive-rev01-qa2) (`AGCore@744f18ad`, `Frontend@d8e565dd`, `Desktop@1e6e1999`)
- 이전 QA1 릴리스 (롤백 보존): [b01-s05-adaptive-rev01-qa1](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-adaptive-rev01-qa1)
- 기준 산출물: [Engineering Closure 보고](ENGINEERING_CLOSURE_REPORT.md) · [Finding Disposition](FINDING_DISPOSITION.md) · [Runtime Verification](RUNTIME_VERIFICATION.md) · [Migration/Rollback 보고](MIGRATION_ROLLBACK_REPORT.md) · [패키지 Manifest](RELEASE_MANIFEST.json) · [Provider 평가 가이드](PROVIDER_EVALUATION_GUIDE.md)

## 1. QA1 대비 변경점 (F-S05-01 ~ F-S05-04)

- **F-S05-04 (P1)**: `app/api/learning.py`에서 `WorkspaceFailure`를 표준 HTTP 오류(`404`/`403`)로 매핑하여 타 tenant의 `/api/v1/learning/experiences` 및 `/learning/proposals` 호출 시 500 대신 `404` 반환.
- **F-S05-01 (P2)**: `app/runtime/runner.py`에서 `_run_delegated_child()`의 대기 시간을 `parent.deadline.remaining_seconds()`로 제한하고 `resume_run()`에서 부모 종료/마감 만료 시 child 승인 재개 차단.
- **F-S05-02 (P2)**: `AgentRunSession.project_child()`가 terminal 상태(`completed`/`partial`/`failed`/`cancelled`)를 덮어쓰지 않도록 보호.
- **F-S05-03 (P2)**: `Budget.refund()`에서 반환된 child allocation을 0으로 초기화해 멱등성 보장.
- AGCore 표적 pytest **34/34 PASS** (기존 28 + 신규 hardening 6건), macOS ARM64 QA2 스모크 **58/58 PASS**, Server QA2 로컬 스모크 **6/6 PASS**, WP-03 S04↔S05 마이그레이션/롤백 리허설 **PASS**.

## 2. 독립 QA 검증 절차

1. 비공개 릴리스 `b01-s05-adaptive-rev01-qa2`에서 대상 아카이브와 `SHA256SUMS`를 내려받아 `RELEASE_MANIFEST.json` 및 `component-pins.json`과 대조한다.
2. 격리 상태 경로에서 `AGCORE_S05_ADAPTIVE_ENABLED=1`을 적용해 기동한다. 포터블 Desktop은 `<package>/<runtime_python> scripts/smoke_b01.py --app <package>/app --work <격리 작업 디렉터리> --out <결과 JSON>`, Server는 `smoke_server_candidate.py`로 검증한다.
3. [`ACCEPTANCE_MATRIX.md`](ACCEPTANCE_MATRIX.md) 및 `F-S05-01..04` 교정 경로를 독립 판정한다.
4. **미실행/BLOCKED 플랫폼**: Windows x64, Linux x64, Linux arm64는 아카이브 CRC·핀·SHA-256까지 검증되었으며, 런타임 실행은 CI `workflow` 스코프 및 로컬 타깃 OS 부재로 `BLOCKED` 상태다. 독립 QA 환경에서 해당 플랫폼 런타임 스모크를 수행한다.
5. **실 Provider 평가**: 외부 호출 0건 유지. PO 인증·모델·Ledger가 확보되면 [`PROVIDER_EVALUATION_GUIDE.md`](PROVIDER_EVALUATION_GUIDE.md) 및 `run_provider_eval.py`로 동결 48쌍을 실행하고 최초 HTTP 429에서 즉시 중지한다.
6. **롤백 경로**: 후보 중지 후 S05 상태와 `UNKNOWN` 효과 원장을 백업 보존하고, 이전 S04 HF02(`b01-s04-core-hf02-qa1`), S05 QA1(`b01-s05-adaptive-rev01-qa1`), 또는 S04 HF01(`b01-s04-core-hf01-qa1`)으로 복원한다.

실측 Task Success, Accuracy, 15% Reference Cost 절감, Formal Acceptance는 미판정이다. Main 병합과 운영 배포는 HOLD다.
