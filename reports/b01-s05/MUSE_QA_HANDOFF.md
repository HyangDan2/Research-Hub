# WO-B01-S05-UAT-HF01 · Muse Diff-focused Independent QA Handoff

최종 통합 후보 **`b01-s05-native-uat-hf01-qa1`** · **ENGINEERING VERIFIED / PERFORMANCE NOT VERIFIED**.

- 릴리스: [b01-s05-native-uat-hf01-qa1](https://github.com/HyangDan2/AGPilot0017/releases/tag/b01-s05-native-uat-hf01-qa1)
- 작업 브랜치: `fix/b01-s05-agentic-uat-hf01`
  - `AGPilot0005` (AGCore): `e1edf173ec5a2589ca233644f06e5bf1c5f29137`
  - `AGPilot0011` (Frontend): `9a87b1b21839e9866de44cad53f85c0971a37307`
  - `AGPilot0017` (Desktop): `4383f6c6df28fe31575d1d6dc45473879dc61c1a`
  - `AGPilot0006` (AGTools): `33561cd897ad87b6172cea2a35cbdd754cc6103c` (S04 Native QA3 보존)
  - `CDXPilot0007` (DTA): `ed8dfdc880b9818fadd744ee0b49c5afca055a3d` (S04 Native QA3 보존)
  - `AGPilot0010` (Gateway / Engine): `31b9de90` (FREEZE) / `70eb0c3c` (NO-TOUCH)
- 롤백 보존 릴리스: `b01-s04-native-hf01-qa3`, `b01-s05-adaptive-rev01-qa3`, `b01-s04-core-hf02-qa1`, `b01-s04-core-hf01-qa1`
- Lean SSoT 보고서: [`UAT_HF01_BASELINE_AND_ROOT_CAUSE.md`](UAT_HF01_BASELINE_AND_ROOT_CAUSE.md) · [`UAT_HF01_DESIGN_AND_ACCEPTANCE.md`](UAT_HF01_DESIGN_AND_ACCEPTANCE.md) · [`UAT_HF01_VERIFICATION_AND_CLOSURE.md`](UAT_HF01_VERIFICATION_AND_CLOSURE.md)

## Diff-focused 독립 감사 범위 (§19.3)

1. **S04 Native & DTA 회귀 복원 (`UAT-S05-007`, `UAT-S05-008`)**: Tauri v2 Native Host(`HDAI.exe`), `HostAdapter`, `openDtaSettings`, Vision Route(`ed8dfdc8`), `supervisor.py` `metadata_overlap` 교정(`4383f6c6`).
2. **Agentic UAT HF (`UAT-S05-001` ~ `006`)**: SQLite WAL Persistent Queue(`app/runtime/queue.py`), 7-state Transmission, Canonical Termination(`COMPLETED`/`PARTIAL`/`CANCELLED`/`INTERRUPTED`/`FAILED`), Strict Projection Allowlist(`app/runtime/projection.py`), Output Format Verifier(`app/runtime/output_format.py`, max-1 no-tool correction), Explicit Clarification(`POST /api/v1/agent/runs/{id}/clarify`).
3. **Rollback Guard 잔여 위험 교정 (§4.2/§16.3)**: `app/workflow/rollback_guard.py`의 누락/손상/스키마 불일치 Fail-closed 및 `execute_guarded_s04_rollback` 단일 진입점 + S04 Native HF01(`1c851cd1`) UNKNOWN 재실행 차단.
4. **Engineering Evidence (재사용·구분 필수)**: AGCore **47/47 PASS** (`4fe1a823...`), macOS ARM64 **58/58 PASS** (`2c1502dc...`), Server **6/6 PASS** (`6eb545ea...`), Windows x64/Linux 정적 무결성 PASS (런타임 `BLOCKED`), 실 Provider 호출 **0건** (`NOT VERIFIED`).

Main Merge 및 Production Deployment는 HOLD다.
